#!/usr/bin/env python3
"""Build a video from a project JSON.

    python core/build_video.py configuration/<topic>.json            # final 1080p30
    python core/build_video.py configuration/<topic>.json --draft    # fast 480p
    python core/build_video.py configuration/<topic>.json --validate-only
    python core/build_video.py configuration/<topic>.json --draft --no-tts   # silent placeholder audio

Pipeline: validate -> TTS (cached, word timings) -> render each scene with Manim (parallel, cached)
-> measure real durations -> captions + chapters -> one final mux (voice, ducked music, loudnorm, subs).
"""
import argparse
import copy
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # the yt/ folder
sys.path.insert(0, HERE)

from vidlib import captions, schema, tts  # noqa: E402
from vidlib.media import probe_duration, run  # noqa: E402

OUTRO_TEXT = ("If this breakdown helped you, hit like, subscribe to {ch} for more deep dives, "
              "and share it with your engineering team.")


def log(msg):
    print(msg, flush=True)


def code_hash():
    h = hashlib.sha1()
    files = [os.path.join(HERE, "engine.py")] + sorted(glob.glob(os.path.join(HERE, "vidlib", "**", "*.py"), recursive=True))
    for f in files:
        if os.path.basename(f) in ("schema.py", "tts.py", "captions.py", "media.py"):
            continue  # not used while rendering
        with open(f, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:12]


def render_scene(idx, project, timing, build_dir, quality, pad, env_base, code_key, use_cache):
    sid = f"scene_{idx}"
    scene = project["scenes"][idx - 1]
    key = hashlib.sha1(json.dumps(
        [scene, timing, project.get("theme"), quality, idx, len(project["scenes"]), pad,
         project.get("subtitles", False), code_key], sort_keys=True).encode()).hexdigest()[:16]
    scenes_dir = os.path.join(build_dir, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)
    cached = os.path.join(scenes_dir, f"{sid}_{key}.mp4")
    if use_cache and os.path.exists(cached):
        return idx, cached, True, 0.0
    media_dir = os.path.join(build_dir, "media", sid)
    shutil.rmtree(media_dir, ignore_errors=True)
    env = dict(env_base, SCENE_INDEX=str(idx))
    t0 = time.time()
    cmd = [sys.executable, "-m", "manim", quality, "--fps", "30", "--media_dir", media_dir, "-o", sid,
           "--disable_caching", "--progress_bar", "none", "-v", "WARNING", os.path.join(HERE, "engine.py"), "GenericScene"]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=ROOT)
    out = glob.glob(os.path.join(media_dir, "videos", "engine", "*", f"{sid}.mp4"))
    if res.returncode != 0 or not out:
        tail = "\n".join((res.stdout + "\n" + res.stderr).strip().splitlines()[-40:])
        raise RuntimeError(f"Manim failed for {sid} ({scene.get('layout')}: {scene.get('title')}):\n{tail}")
    for old in glob.glob(os.path.join(scenes_dir, f"{sid}_*.mp4")):
        os.remove(old)
    shutil.move(out[0], cached)
    shutil.rmtree(media_dir, ignore_errors=True)
    for line in (res.stdout + res.stderr).splitlines():
        if "[Warn]" in line:
            log(line.strip())
    return idx, cached, False, time.time() - t0


def build_master_audio(audio_files, video_durs, out_path):
    """Pad every scene's audio to its video length, then join them into one track (no AAC seams)."""
    cmd, chains = ["ffmpeg", "-y"], []
    for i, (f, d) in enumerate(zip(audio_files, video_durs)):
        cmd += ["-i", f]
        chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={d:.3f},atrim=0:{d:.3f}[a{i}]")
    join = "".join(f"[a{i}]" for i in range(len(audio_files))) + f"concat=n={len(audio_files)}:v=0:a=1[voice]"
    cmd += ["-filter_complex", ";".join(chains + [join]), "-map", "[voice]", out_path]
    run(cmd)


def ff_escape(path):
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def final_mux(raw_video, voice_wav, srt_path, project, out_path, music_path):
    burn = bool(project.get("subtitles", False))
    cmd = ["ffmpeg", "-y", "-i", raw_video, "-i", voice_wav]
    fc = []
    if music_path:
        cmd += ["-stream_loop", "-1", "-i", music_path]
        fc += ["[1:a]asplit=2[v1][v2]",
               "[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.16[m]",
               "[m][v1]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[duck]",
               "[v2][duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix]"]
    else:
        fc += ["[1:a]anull[mix]"]
    fc += ["[mix]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]"]
    maps = ["-map", "[aout]"]
    if burn:
        style = ("FontName=DejaVu Sans,FontSize=16,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                 "BackColour=&H99000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=18")
        fc += [f"[0:v]subtitles=filename='{ff_escape(os.path.abspath(srt_path))}':force_style='{style}'[v]"]
        maps += ["-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]
    else:
        maps += ["-map", "0:v", "-c:v", "copy"]
    cmd += ["-filter_complex", ";".join(fc)] + maps + ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_path]
    run(cmd)


def write_description(project, chap, path):
    meta = project.get("meta", {})
    lines = []
    if meta.get("title"):
        lines += [f"TITLE: {meta['title']}", ""]
    if meta.get("description"):
        lines += [meta["description"], ""]
    if chap:
        lines += ["Chapters:"] + [f"{captions.fmt_chapter_time(t)} {title}" for t, title in chap] + [""]
    if meta.get("tags"):
        lines += ["Tags: " + ", ".join(meta["tags"])]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def build(project_path, draft=False, no_tts=False, jobs=None, use_cache=True, validate_only=False, skip_thumb=False):
    with open(project_path) as f:
        raw = json.load(f)

    errors, warnings, info = schema.validate_project(raw)
    for w in warnings:
        log(f"[Lint]  {w}")
    if errors:
        for e in errors:
            log(f"[ERROR] {e}")
        log(f"\n{len(errors)} validation error(s); nothing was rendered.")
        return 2
    est = info["estimated_seconds"]
    log(f"[Plan]  {len(raw['scenes'])} scenes, estimated length {int(est // 60)}:{int(est % 60):02d}")
    if validate_only:
        return 0

    project = copy.deepcopy(raw)
    ch = project.get("channel_name", "the channel")
    if project.get("include_outro", True):
        project["scenes"].append({
            "title": "Thanks for Watching!", "layout": "outro", "narration": OUTRO_TEXT.format(ch=ch),
            "footer": "Drop your next topic in the comments", "chapter": None,
        })
    for s in project["scenes"]:
        if s["layout"] in ("title", "outro"):
            s["channel_name"] = ch

    slug = project["video_name"]
    build_dir = os.path.join(ROOT, "build", slug)
    out_dir = os.path.join(ROOT, "video")
    os.makedirs(build_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    quality = "-ql" if draft else "-qh"
    pad = float(project.get("scene_pad", 0.6))

    audio, provider = tts.synthesize(project["scenes"], build_dir, project, ROOT,
                                     provider="none" if no_tts else None, force=not use_cache and False, log=log)
    log(f"[TTS]   provider: {provider}")
    resolved = os.path.join(build_dir, "resolved_project.json")
    with open(resolved, "w") as f:
        json.dump(project, f)
    with open(os.path.join(build_dir, "timings.json")) as f:
        timings = json.load(f)

    env_base = os.environ.copy()
    env_base.update(VIDEO_BUILD_DIR=build_dir, VIDEO_PROJECT_FILE=resolved, SCENE_PAD=str(pad))
    n = len(project["scenes"])
    jobs = jobs or max(1, min(4, (os.cpu_count() or 2) // 2))
    ck = code_hash()
    log(f"[Video] rendering {n} scenes ({'draft 480p' if draft else '1080p'}, {jobs} parallel)...")
    scene_files = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futs = [pool.submit(render_scene, i, project, timings[f"scene_{i}"], build_dir, quality, pad, env_base, ck, use_cache)
                for i in range(1, n + 1)]
        for fut in as_completed(futs):
            idx, path, cached, secs = fut.result()
            scene_files[idx] = path
            log(f"[Video] scene_{idx} {'cached' if cached else f'rendered in {secs:.0f}s'}")

    files = [scene_files[i] for i in range(1, n + 1)]
    vdurs = [probe_duration(p) for p in files]
    for i, vd in enumerate(vdurs, start=1):
        want = audio[f"scene_{i}"]["duration"] + pad
        if vd - want > 0.25:
            log(f"[Warn]  scene_{i} '{project['scenes'][i - 1]['title']}': animations overran narration by "
                f"{vd - want:.1f}s (consider fewer steps or longer narration)")

    concat = os.path.join(build_dir, "concat.txt")
    with open(concat, "w") as f:
        f.writelines(f"file '{p}'\n" for p in files)
    raw_video = os.path.join(build_dir, "raw_concat.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat, "-c", "copy", raw_video])

    voice_wav = os.path.join(build_dir, "voice.wav")
    build_master_audio([audio[f"scene_{i}"]["file"] for i in range(1, n + 1)], vdurs, voice_wav)

    starts, t = [], 0.0
    for d in vdurs:
        starts.append(t)
        t += d
    total = t
    cues = []
    for i in range(1, n + 1):
        cues += captions.caption_cues(audio[f"scene_{i}"]["tokens"], starts[i - 1])
    srt_path = os.path.join(out_dir, f"{slug}.srt")
    captions.write_srt(cues, srt_path)
    chap = captions.chapters(project["scenes"], starts, total)
    write_description(project, chap, os.path.join(out_dir, f"{slug}_description.txt"))

    music = project.get("bg_music")
    music = music if music and os.path.exists(os.path.join(ROOT, music)) else None
    if project.get("bg_music") and not music:
        log(f"[Warn]  bg_music '{project['bg_music']}' not found; building without music")
    final = os.path.join(out_dir, f"{slug}{'_draft' if draft else ''}.mp4")
    final_mux(raw_video, voice_wav, srt_path, project, final, os.path.join(ROOT, music) if music else None)

    thumb = os.path.join(HERE, "make_thumbnail.py")
    if not draft and not skip_thumb and os.path.exists(thumb):
        run([sys.executable, thumb, project_path])
    log(f"\nDone: {final}  ({int(total // 60)}:{int(total % 60):02d})")
    log(f"      captions: {srt_path}")
    if chap:
        log("      chapters: " + ", ".join(f"{captions.fmt_chapter_time(t)} {n_}" for t, n_ in chap))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="path to project JSON")
    ap.add_argument("--draft", action="store_true", help="fast 480p render")
    ap.add_argument("--no-tts", action="store_true", help="silent placeholder audio (layout work, no network)")
    ap.add_argument("--jobs", type=int, default=None, help="parallel Manim renders (default: min(4, cpus/2))")
    ap.add_argument("--no-cache", action="store_true", help="re-render every scene")
    ap.add_argument("--validate-only", action="store_true", help="only validate and estimate length")
    ap.add_argument("--skip-thumbnail", action="store_true")
    a = ap.parse_args()
    sys.exit(build(a.project, a.draft, a.no_tts, a.jobs, not a.no_cache, a.validate_only, a.skip_thumbnail))


if __name__ == "__main__":
    main()
