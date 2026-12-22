#!/usr/bin/env python3
"""Compile a topic JSON into build/compiled.json + public/voiceover.mp3 for the Remotion composition.

    python3 pipeline.py topics/kafka-example.json                 # offline Kokoro voice when the model is installed
    python3 pipeline.py topics/kafka-example.json --tts recorded   # only YOUR recordings in voice/<name>/<scene id>.mp3
    python3 pipeline.py topics/kafka-example.json --validate-only
    python3 pipeline.py topics/kafka-example.json --tts none --no-whisper    # silent placeholder, no models, instant

What it does
  1. validates the JSON (unknown node ids, bad highlight lines, unmatched triggers, estimated length ...)
  2. uses YOUR recording for a scene when one exists (voice/<name>/<scene id>.mp3 or the scene's "audio"), otherwise
     synthesises the narration (cached by text + voice) with Kokoro (offline), edge-tts or silence
  3. gets word timings with Whisper and aligns them to the SCRIPT's own words (so "OrderService" still matches)
  4. turns every step.trigger phrase into a time (atSec), builds captions, SRT, chapters and a description
  5. builds ONE master audio track, loudness-normalised, with exact scene lengths (also for silent scenes)
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

from pipeline_lib import align, tts as ttslib, validate as val, voice as voicelib

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTRO_TEXT = ("If this breakdown helped you, hit like, subscribe to {ch} for more deep dives, "
              "and share it with your engineering team.")
PAUSE_SEC = 0.4
SILENT_SCENE_SEC = 3.0
TRIGGER_LEAD = 0.12      # a step starts slightly before the trigger phrase is spoken


def sha(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16]


def probe_duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=noprint_wrappers=1:nokey=1", path])
    return float(out.decode().strip())


def image_size(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height", "-of", "csv=p=0", path]).decode().strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def load_samples(path, sr=16000):
    import numpy as np
    raw = subprocess.check_output(["ffmpeg", "-nostdin", "-i", path, "-f", "f32le", "-ac", "1",
                                   "-acodec", "pcm_f32le", "-ar", str(sr), "-"], stderr=subprocess.DEVNULL)
    return np.frombuffer(raw, np.float32)


_whisper = None


def whisper_words(audio_path, narration, model_name):
    """Word timings of the generated speech. The script is passed as a prompt so technical spellings
    ("OrderService", "p99") are recognised; the result is cached next to the audio."""
    global _whisper
    cache = audio_path + f".{model_name}.words.json"
    if os.path.exists(cache):
        with open(cache) as f:
            return json.load(f)
    if _whisper is None:
        from faster_whisper import WhisperModel
        print(f"Loading Whisper '{model_name}' (word-level alignment)...")
        _whisper = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = _whisper.transcribe(load_samples(audio_path), word_timestamps=True, language="en",
                                      initial_prompt=narration)
    words = [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for seg in segments for w in (seg.words or [])]
    with open(cache, "w") as f:
        json.dump(words, f)
    return words


def build_master_audio(entries, out_path, music=None):
    """entries: [(audio_path or None, seconds)]. Exact lengths, silence for scenes without narration."""
    cmd, chains, n = ["ffmpeg", "-y", "-v", "error"], [], len(entries)
    for i, (path, secs) in enumerate(entries):
        if path:
            cmd += ["-i", path]
            chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={secs:.3f},atrim=0:{secs:.3f}[a{i}]")
        else:
            cmd += ["-f", "lavfi", "-t", f"{secs:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            chains.append(f"[{i}:a]anull[a{i}]")
    join = "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[voice]"
    tail = []
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        tail = ["[voice]asplit=2[v1][v2]",
                f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.16[m]",
                "[m][v1]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[duck]",
                "[v2][duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix]"]
        last = "mix"
    else:
        last = "voice"
    tail.append(f"[{last}]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    cmd += ["-filter_complex", ";".join(chains + [join] + tail), "-map", "[aout]",
            "-c:a", "libmp3lame", "-q:a", "2", out_path]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", help="path to the topic JSON")
    ap.add_argument("--tts", choices=["auto", "kokoro", "edge", "none", "recorded"],
                    help="override the topic's tts setting; 'recorded' = your own recordings only, every scene needs one")
    ap.add_argument("--no-whisper", action="store_true", help="skip word alignment (even spread inside each scene)")
    ap.add_argument("--whisper-model", default="base", help="faster-whisper model size (tiny, base, small ...)")
    ap.add_argument("--no-cache", action="store_true", help="regenerate all audio")
    ap.add_argument("--out-dir", help="folder for the .srt and description (default: out/<topic file name>)")
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args()

    with open(a.topic) as f:
        project = json.load(f)
    errors, warnings = val.validate(project, ROOT)
    for w in warnings:
        print(f"[Lint]  {w}")
    if errors:
        for e in errors:
            print(f"[ERROR] {e}")
        sys.exit(f"\n{len(errors)} validation error(s); nothing was generated.")
    est = val.estimated_seconds(project)
    print(f"[Plan]  {len(project['scenes'])} scenes, estimated length {int(est // 60)}:{int(est % 60):02d}")
    if a.validate_only:
        return

    if project.get("includeOutro", True) and project["scenes"][-1].get("layout") != "outro":
        project["scenes"].append({
            "id": "outro", "chapterId": project["scenes"][-1]["chapterId"], "layout": "outro",
            "title": "Thanks for watching", "footer": "Drop your next topic in the comments",
            "narration": OUTRO_TEXT.format(ch=project.get("channelName", "the channel"))})

    provider = ttslib.resolve(a.tts or project.get("tts", "auto"))
    kvoice = project.get("kokoroVoice", ttslib.DEFAULT_KOKORO_VOICE)
    evoice = project.get("voice", ttslib.DEFAULT_EDGE_VOICE)
    speed = project.get("kokoroSpeed", 1.0)
    pause = project.get("kokoroPause", 0.28)
    who = kvoice if provider == "kokoro" else evoice
    slug = os.path.splitext(os.path.basename(a.topic))[0]
    trim, normalize = project.get("voiceTrim", True), project.get("voiceNormalize", True)
    denoise = project.get("voiceDenoise", voicelib.DEFAULT_DENOISE_DB)

    # your own recordings, found up front so a missing file fails before any slow work
    recordings, missing = {}, []
    for scene in project["scenes"]:
        try:
            rec = voicelib.find_recording(scene, slug, ROOT)
        except ValueError as e:
            sys.exit(f"[ERROR] {e}")
        if rec:
            recordings[scene["id"]] = rec
        elif scene.get("narration", "").strip():
            missing.append(scene["id"])
    if provider == "recorded" and missing:
        sys.exit(f"[ERROR] tts is 'recorded' but these scenes have no recording: {', '.join(missing)}\n"
                 f"        save them as voice/{slug}/<scene id>.mp3 (python3 tools/recording_sheet.py {a.topic} lists them)")
    use_whisper = not a.no_whisper and (provider != "none" or bool(recordings))
    if provider == "recorded":
        print(f"[Voice] your recordings for all {len(recordings)} narrated scenes; word alignment: "
              f"{'whisper ' + a.whisper_model if use_whisper else 'off (even spread)'}")
    else:
        print(f"[TTS]   provider: {provider} ({who}); word alignment: {'whisper ' + a.whisper_model if use_whisper else 'off (even spread)'}")
        if recordings:
            print(f"[Voice] {len(recordings)} scene(s) use your recordings, the other {len(missing)} use {provider}")

    audio_dir = os.path.join(ROOT, "public", "audio")
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)

    cursor, entries, captions = 0.0, [], []
    for idx, scene in enumerate(project["scenes"], start=1):
        narration = scene.get("narration", "").strip()
        label = f"[{idx}/{len(project['scenes'])}] {scene['id']}"
        scene["startSec"] = round(cursor, 2)
        if not narration:
            dur = float(scene.get("durationSec", SILENT_SCENE_SEC))
            entries.append((None, dur))
            cursor += dur
            scene["endSec"] = round(cursor, 2)
            print(f"{label}: silent {dur:.1f}s")
            continue

        rec = recordings.get(scene["id"])
        if rec:
            path = os.path.join(audio_dir, voicelib.cache_name(rec, trim, normalize, denoise))
            if a.no_cache or not os.path.exists(path):
                print(f"{label}: processing your recording ({os.path.relpath(rec, ROOT)}) ...")
                raw_lufs = voicelib.prepare(rec, path, trim, normalize, denoise)
                with open(path + ".lufs", "w") as f:
                    f.write("" if raw_lufs is None else str(raw_lufs))
            else:
                print(f"{label}: your recording (cached)")
                try:
                    raw_lufs = float(open(path + ".lufs").read())
                except (OSError, ValueError):
                    raw_lufs = None
            lw = voicelib.level_warning(scene["id"], raw_lufs)
            if lw:
                print(f"        [Warn] {lw}")
        else:
            path = os.path.join(audio_dir, sha(provider, who, speed, pause, narration) + ttslib.extension(provider))
            if a.no_cache or not os.path.exists(path):
                print(f"{label}: synthesising ...")
                ttslib.synthesize(provider, narration, kvoice if provider == "kokoro" else evoice, speed, path, pause)
            else:
                print(f"{label}: cached audio")
        dur = probe_duration(path)
        if rec:
            w = voicelib.length_warning(scene["id"], dur, narration, ttslib.WORDS_PER_SECOND)
            if w:
                print(f"        [Warn] {w}")
        scene_whisper = not a.no_whisper and (rec is not None or provider != "none")
        words = whisper_words(path, narration, a.whisper_model) if scene_whisper else []
        tokens = align.align_tokens(narration, words, dur)

        # steps: trigger phrase -> time inside the scene
        steps = scene.get("steps") or []
        prev_tok, prev_at = 0, 0.0
        for si, st in enumerate(steps):
            if "atSec" in st:
                continue
            pos = align.find_phrase(tokens, st.get("trigger", ""), prev_tok) if st.get("trigger") else None
            if pos is None:
                at = round(dur / max(1, len(steps)) * si, 2)
                print(f"        [Warn] step {si + 1} of '{scene['id']}': trigger not found, spaced evenly at {at}s")
            else:
                at = round(max(0.0, tokens[pos]["s"] - TRIGGER_LEAD), 2)
                prev_tok = pos
            st["atSec"] = max(at, prev_at)
            prev_at = st["atSec"]

        # every other list of revealed items (matrix rows, stats, bars, messages, bullets, events, ...)
        warns = []
        if scene.get("points"):
            scene["points"] = align.to_items(scene["points"])
        if scene.get("terminal"):
            scene["terminal"] = align.to_items(scene["terminal"])
        for col in scene.get("columns") or []:
            col["items"] = align.to_items(col.get("items", []))
        img = scene.get("image")
        if img and not img.startswith("http"):
            scene["imageWidth"], scene["imageHeight"] = image_size(os.path.join(ROOT, "public", img))
            if scene["imageWidth"] < 1280:
                print(f"        [Warn] '{scene['id']}': {img} is only {scene['imageWidth']}px wide and will look soft; use 1920px or more")
        lists = [("callouts", 0.05, 0.95), ("matrixRows", 0.1, 0.9), ("stats", 0.0, 0.85), ("bars", 0.0, 0.9), ("series", 0.05, 0.9),
                 ("messages", 0.08, 0.95), ("points", 0.0, 0.92), ("events", 0.05, 0.95),
                 ("terminal", 0.05, 0.95)]
        for key, lo, hi in lists:
            if scene.get(key):
                warns += align.assign_times(scene[key], tokens, lo, hi, label=f"{key} ")
        if scene.get("columns"):      # comparison: reveal row by row across the columns
            flat = []
            for r in range(max(len(c["items"]) for c in scene["columns"])):
                flat += [c["items"][r] for c in scene["columns"] if r < len(c["items"])]
            warns += align.assign_times(flat, tokens, 0.1, 0.95, label="columns ")
        if scene.get("footer"):
            fp = align.find_phrase(tokens, scene.get("footerTrigger", "")) if scene.get("footerTrigger") else None
            fp = fp if fp is not None else int(0.72 * (len(tokens) - 1))
            scene["footerAtSec"] = round(max(0.0, tokens[fp]["s"] - TRIGGER_LEAD), 2)
        for w in warns:
            print(f"        [Warn] '{scene['id']}': {w}")

        captions += align.caption_segments(tokens, cursor)
        entries.append((path, dur + PAUSE_SEC))
        cursor += dur + PAUSE_SEC
        scene["endSec"] = round(cursor, 2)

    music = project.get("bgMusic")
    music_path = os.path.join(ROOT, "public", music) if music else None
    if music and not os.path.exists(music_path):
        print(f"[Warn]  bgMusic '{music}' not found in public/; building without music")
        music_path = None
    print("Building master audio ...")
    build_master_audio(entries, os.path.join(ROOT, "public", "voiceover.mp3"), music_path)

    project["audioFile"] = "voiceover.mp3"
    project["durationSec"] = round(cursor + 0.3, 2)
    project["captions"] = captions
    project.setdefault("fps", 30)
    with open(os.path.join(ROOT, "build", "compiled.json"), "w") as f:
        json.dump(project, f, indent=2)

    out_dir = os.path.join(ROOT, a.out_dir or os.path.join("out", slug))
    os.makedirs(out_dir, exist_ok=True)
    align.write_srt(captions, os.path.join(out_dir, f"{slug}.srt"))
    chap = align.chapter_marks(project)
    meta = project.get("meta", {})
    lines = ([f"TITLE: {meta['title']}", ""] if meta.get("title") else []) + ([meta["description"], ""] if meta.get("description") else [])
    if chap:
        lines += ["Chapters:"] + [f"{align.fmt_time(t)} {title}" for t, title in chap] + [""]
    if meta.get("tags"):
        lines.append("Tags: " + ", ".join(meta["tags"]))
    with open(os.path.join(out_dir, f"{slug}_description.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Compiled build/compiled.json ({project['durationSec']}s), public/voiceover.mp3, {os.path.relpath(out_dir, ROOT)}/{slug}.srt")


if __name__ == "__main__":
    main()
