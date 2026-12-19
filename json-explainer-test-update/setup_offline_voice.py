#!/usr/bin/env python3
"""Download the offline Kokoro voice model (about 350 MB) into ./models.

    pip install -r requirements.txt
    python3 setup_offline_voice.py

Then use  "tts": "kokoro"  (or leave "auto") in the topic JSON. Model: Kokoro-82M via kokoro-onnx.
"""
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "models")
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": 300_000_000, "voices-v1.0.bin": 20_000_000}   # rough minimum sizes


def main():
    os.makedirs(DEST, exist_ok=True)
    for name, min_size in FILES.items():
        path = os.path.join(DEST, name)
        if os.path.exists(path) and os.path.getsize(path) > min_size:
            print(f"[ok] {name} already present")
            continue
        print(f"[download] {name} ...")
        part = path + ".part"
        urllib.request.urlretrieve(BASE + name, part)
        if os.path.getsize(part) < min_size:
            os.remove(part)
            sys.exit(f"Download of {name} looks incomplete; try again.")
        os.replace(part, path)
    print("Ready. Offline voice enabled (\"tts\": \"auto\" or \"kokoro\").")


if __name__ == "__main__":
    main()
