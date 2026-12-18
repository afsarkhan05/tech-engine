"""Text-to-speech with per-scene caching, locked voice and word-level timings.

Providers: edge (online, word timings), kokoro (offline, estimated timings),
none (silent placeholder audio; for layout work and tests).
"""
import asyncio
import hashlib
import json
import os

from vidlib import captions
from vidlib.media import probe_duration, run

DEFAULT_VOICES = [
    "en-US-AndrewMultilingualNeural",
    "en-US-BrianNeural",
    "en-US-GuyNeural",
    "en-US-ChristopherNeural",
]
WORDS_PER_SECOND = 2.55


def _key(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16]


def _prep(text):
    return text.replace(". ", "... ")   # small pause between sentences


def resolve_provider(project, root, override=None):
    choice = override or project.get("tts", "auto")
    if choice == "auto":
        has_kokoro = os.path.exists(os.path.join(root, "kokoro-v1.0.onnx")) and \
            os.path.exists(os.path.join(root, "voices-v1.0.bin"))
        return "kokoro" if has_kokoro else "edge"
    return choice


# ------------------------------------------------------------------ providers
async def _edge_one(text, voice, rate, out_path):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", max_retries=4, retry_delay=2.0)
    words, part = [], out_path + ".part"
    with open(part, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = chunk["offset"] / 1e7
                words.append({"text": chunk["text"], "start": s, "end": s + chunk["duration"] / 1e7})
    if os.path.getsize(part) == 0:
        raise RuntimeError("empty audio")
    os.replace(part, out_path)
    return words


async def _edge_all(jobs, voice_state, requested, rate, log):
    """jobs: list of (sid, text, out_path). Locks the first voice that works for every scene."""
    from edge_tts.exceptions import IncompleteAudio, NoAudioReceived
    candidates = ([voice_state["chosen"]] if voice_state.get("chosen") else []) + \
                 ([requested] if requested else []) + DEFAULT_VOICES
    seen = set()
    candidates = [c for c in candidates if not (c in seen or seen.add(c))]
    results = {}
    for sid, text, out_path in jobs:
        voice = voice_state.get("chosen")
        order = [voice] if voice else candidates
        last_err = None
        for v in order:
            for attempt in range(3):
                try:
                    results[sid] = (await _edge_one(text, v, rate, out_path), v)
                    voice_state["chosen"] = v
                    break
                except (NoAudioReceived, IncompleteAudio, RuntimeError) as e:
                    last_err = e
                    log(f"[Warn] {sid}: voice {v} attempt {attempt + 1} failed ({e})")
                    await asyncio.sleep(2.0)
            if sid in results:
                break
        if sid not in results:
            raise RuntimeError(
                f"TTS failed for {sid} with voice(s) {order}: {last_err}. Already generated scenes are "
                f"cached, so just re-run the build to resume (the voice stays locked for consistency).")
        log(f"[Audio] {sid} done")
        await asyncio.sleep(1.0)
    return results


def _kokoro_one(kokoro, text, voice, speed, out_path):
    import soundfile as sf
    samples, sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    sf.write(out_path, samples, sr)


def _silent_one(text, out_path):
    dur = max(2.0, len(text.split()) / WORDS_PER_SECOND + 0.4)
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{dur:.2f}",
         "-c:a", "libmp3lame", "-q:a", "9", out_path])


# ------------------------------------------------------------------ entry point
def synthesize(scenes, build_dir, project, root, provider=None, force=False, log=print):
    """Returns {scene_id: {"file", "duration", "tokens"}} and writes timings.json."""
    provider = resolve_provider(project, root, provider)
    audio_dir = os.path.join(build_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    rate = project.get("speech_rate", "+5%")
    voice = project.get("voice", DEFAULT_VOICES[0])
    kspeed = project.get("kokoro_speed", 1.0)
    k_voice = voice if str(voice).startswith(("af_", "bf_", "am_", "bm_")) else "af_heart"
    ext = ".wav" if provider == "kokoro" else ".mp3"

    state_path = os.path.join(build_dir, "voice.json")
    state = {}
    if os.path.exists(state_path):
        with open(state_path) as f:
            state = json.load(f)
    if state.get("requested") != voice or state.get("rate") != rate:
        state = {"requested": voice, "rate": rate, "chosen": None}

    plan, pending = {}, []
    for idx, scene in enumerate(scenes, start=1):
        sid = f"scene_{idx}"
        text = _prep(scene["narration"])
        who = k_voice if provider == "kokoro" else voice
        key = _key(provider, who, rate, kspeed, text)
        out = os.path.join(audio_dir, f"{key}{ext}")
        meta = out + ".json"
        plan[sid] = (scene, out, meta)
        if force or not (os.path.exists(out) and os.path.exists(meta)):
            pending.append((sid, text, out))
        else:
            log(f"[Audio] {sid}: cached")

    raw_words = {}
    if pending and provider == "edge":
        res = asyncio.run(_edge_all(pending, state, voice, rate, log))
        for sid, (words, used_voice) in res.items():
            raw_words[sid] = words
    elif pending and provider == "kokoro":
        from kokoro_onnx import Kokoro
        kokoro = Kokoro(os.path.join(root, "kokoro-v1.0.onnx"), os.path.join(root, "voices-v1.0.bin"))
        for sid, text, out in pending:
            _kokoro_one(kokoro, text, k_voice, kspeed, out)
            raw_words[sid] = []
            log(f"[Audio - Kokoro] {sid} done")
    elif pending:
        for sid, text, out in pending:
            _silent_one(text, out)
            raw_words[sid] = []
            log(f"[Audio - silent placeholder] {sid}")

    with open(state_path, "w") as f:
        json.dump(state, f)

    result, timings = {}, {}
    for sid, (scene, out, meta) in plan.items():
        if sid in raw_words:
            dur = round(probe_duration(out), 3)
            with open(meta, "w") as f:
                json.dump({"duration": dur, "words": raw_words[sid]}, f)
        with open(meta) as f:
            info = json.load(f)
        tokens = captions.align_tokens(scene["narration"], info["words"], info["duration"])
        result[sid] = {"file": out, "duration": info["duration"], "tokens": tokens}
        timings[sid] = {"duration": info["duration"], "tokens": tokens}
    with open(os.path.join(build_dir, "timings.json"), "w") as f:
        json.dump(timings, f)
    return result, provider
