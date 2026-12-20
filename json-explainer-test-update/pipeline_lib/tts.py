"""Text-to-speech providers: kokoro (offline), edge (online, unofficial), none (silent placeholder)."""
import asyncio
import os
import re
import subprocess

KOKORO_MODEL = "kokoro-v1.0.onnx"
KOKORO_VOICES = "voices-v1.0.bin"
DEFAULT_KOKORO_VOICE = "am_puck"
DEFAULT_EDGE_VOICE = "en-US-GuyNeural"
WORDS_PER_SECOND = 2.6


def models_dir():
    return os.environ.get("KOKORO_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"))


def kokoro_available():
    d = models_dir()
    return os.path.exists(os.path.join(d, KOKORO_MODEL)) and os.path.exists(os.path.join(d, KOKORO_VOICES))


def resolve(choice):
    if choice in (None, "auto"):
        return "kokoro" if kokoro_available() else "edge"
    return choice


def split_sentences(text):
    return [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p]


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


_kokoro = None


def _kokoro_engine():
    global _kokoro
    if _kokoro is None:
        if not kokoro_available():
            raise RuntimeError("Offline voice model not found. Run:  python3 setup_offline_voice.py")
        from kokoro_onnx import Kokoro
        d = models_dir()
        _kokoro = Kokoro(os.path.join(d, KOKORO_MODEL), os.path.join(d, KOKORO_VOICES))
    return _kokoro


def synth_kokoro(text, voice, speed, out_path, pause=0.28):
    """Sentence by sentence with fixed pauses, written as a 24 kHz wav."""
    import numpy as np
    import soundfile as sf
    k = _kokoro_engine()
    sr, parts = 24000, []
    for i, sentence in enumerate(split_sentences(text)):
        samples, sr = k.create(sentence, voice=voice, speed=speed, lang="en-us")
        if i:
            parts.append(np.zeros(int(pause * sr), dtype=np.float32))
        parts.append(samples.astype(np.float32))
    audio = np.concatenate([np.zeros(int(0.1 * sr), dtype=np.float32), *parts, np.zeros(int(0.15 * sr), dtype=np.float32)])
    sf.write(out_path, audio, sr)


def synth_edge(text, voice, out_path, speed=1.0):
    import edge_tts
    rate = f"{round((speed - 1) * 100):+d}%"

    async def go():
        await edge_tts.Communicate(text, voice, rate=rate).save(out_path)

    asyncio.run(go())


def synth_none(text, out_path):
    dur = max(2.0, len(text.split()) / WORDS_PER_SECOND + 0.4)
    _ffmpeg("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{dur:.2f}", out_path)


def extension(provider):
    return ".wav" if provider in ("kokoro", "none") else ".mp3"


def synthesize(provider, text, voice, speed, out_path, pause=0.28):
    if provider == "kokoro":
        synth_kokoro(text, voice, speed, out_path, pause)
    elif provider == "edge":
        synth_edge(text, voice, out_path, speed)
    elif provider == "none":
        synth_none(text, out_path)
    else:
        raise ValueError(f"unknown tts provider '{provider}'")
