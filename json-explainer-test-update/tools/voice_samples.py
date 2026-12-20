#!/usr/bin/env python3
"""Make short audio samples of the offline male voices so you can pick one by ear.

    python3 tools/voice_samples.py                       # all voices at speed 1.1, pause 0.18
    python3 tools/voice_samples.py --speed 1.15 am_puck  # one voice, faster
Writes out/voice_samples/<voice>.mp3. Then set "kokoroVoice", "kokoroSpeed", "kokoroPause" in your topic JSON.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline_lib import tts  # noqa: E402

VOICES = ["am_puck", "am_michael", "am_fenrir", "am_liam", "am_eric", "am_adam"]
TEXT = ("Hey! Quick question. Why does one expired key take down your entire database? "
        "Let's find out, and fix it for good.")

ap = argparse.ArgumentParser()
ap.add_argument("voices", nargs="*", default=VOICES)
ap.add_argument("--speed", type=float, default=1.1)
ap.add_argument("--pause", type=float, default=0.18)
a = ap.parse_args()
out = os.path.join(ROOT, "out", "voice_samples")
os.makedirs(out, exist_ok=True)
for v in a.voices:
    wav = os.path.join(out, v + ".wav")
    tts.synth_kokoro(TEXT, v, a.speed, wav, a.pause)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-q:a", "3", os.path.join(out, v + ".mp3")], check=True)
    os.remove(wav)
    print("wrote", os.path.join(out, v + ".mp3"))
