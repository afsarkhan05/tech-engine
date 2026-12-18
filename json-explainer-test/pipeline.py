import asyncio
import json
import os
import subprocess
import sys
import edge_tts
import numpy as np
from faster_whisper import WhisperModel

INPUT_JSON = sys.argv[1]
OUTPUT_JSON = "build/compiled.json"
AUDIO_DIR = "public/audio"
FINAL_AUDIO = "public/voiceover.mp3"
PAUSE_SEC = 0.4

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs("build", exist_ok=True)

with open(INPUT_JSON, "r") as f:
    project = json.load(f)

voice = project.get("voice", "en-GB-RyanNeural")

# Generate a 0.4s silent spacer mp3 for smooth pacing between scenes
silence_path = os.path.join(AUDIO_DIR, "silence.mp3")
subprocess.run(
    [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", str(PAUSE_SEC), "-q:a", "9", "-acodec", "libmp3lame", silence_path
    ],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
)

async def generate_scene_audio(text: str, out_path: str):
    comm = edge_tts.Communicate(text, voice)
    await comm.save(out_path)

def get_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path
        ]
    )
    return float(out.decode().strip())

def load_audio_ffmpeg(path: str, sr: int = 16000) -> np.ndarray:
    raw = subprocess.check_output(
        [
            "ffmpeg", "-nostdin", "-threads", "0", "-i", path,
            "-f", "f32le", "-ac", "1", "-acodec", "pcm_f32le",
            "-ar", str(sr), "-"
        ],
        stderr=subprocess.DEVNULL,
    )
    return np.frombuffer(raw, np.float32)

print("Loading Whisper model for word-level alignment...")
whisper = WhisperModel("base", device="cpu", compute_type="int8")

concat_files = []
all_captions = []
cursor_sec = 0.0

for idx, scene in enumerate(project["scenes"]):
    narration = scene.get("narration", "").strip()
    scene_mp3 = os.path.join(AUDIO_DIR, f"scene_{idx}.mp3")

    if narration:
        print(f"[{idx+1}/{len(project['scenes'])}] Generating TTS for scene '{scene['id']}'...")
        asyncio.run(generate_scene_audio(narration, scene_mp3))
        dur = get_duration(scene_mp3)

        audio_samples = load_audio_ffmpeg(scene_mp3)
        segments, _ = whisper.transcribe(audio_samples, word_timestamps=True)
        scene_words = []
        for seg in segments:
            seg_words = []
            for w in seg.words:
                w_obj = {
                    "text": w.word.strip(),
                    "start": round(cursor_sec + w.start, 2),
                    "end": round(cursor_sec + w.end, 2),
                    "relStart": round(w.start, 2),
                }
                seg_words.append({"text": w_obj["text"], "start": w_obj["start"], "end": w_obj["end"]})
                scene_words.append(w_obj)
            if seg_words:
                all_captions.append({
                    "startSec": round(cursor_sec + seg.start, 2),
                    "endSec": round(cursor_sec + seg.end, 2),
                    "words": seg_words,
                })

        # Auto-match step.trigger phrases against spoken words
        transcript_words = [w["text"].lower().strip(".,!?") for w in scene_words]
        for s_idx, step in enumerate(scene.get("steps", [])):
            if "atSec" in step:
                continue
            trigger = step.get("trigger", "").lower().strip()
            matched_sec = None
            if trigger:
                trig_parts = [t.strip(".,!?") for t in trigger.split()]
                for i in range(len(transcript_words) - len(trig_parts) + 1):
                    if transcript_words[i : i + len(trig_parts)] == trig_parts:
                        matched_sec = scene_words[i]["relStart"]
                        break
            if matched_sec is None:
                total_steps = max(1, len(scene.get("steps", [])))
                matched_sec = round((dur / total_steps) * s_idx, 2)
            step["atSec"] = matched_sec

        scene["startSec"] = round(cursor_sec, 2)
        scene["endSec"] = round(cursor_sec + dur + PAUSE_SEC, 2)
        cursor_sec += dur + PAUSE_SEC

        concat_files.append(os.path.abspath(scene_mp3))
        concat_files.append(os.path.abspath(silence_path))
    else:
        scene["startSec"] = round(cursor_sec, 2)
        scene["endSec"] = round(cursor_sec + 3.0, 2)
        cursor_sec += 3.0

concat_list = os.path.join(AUDIO_DIR, "concat.txt")
with open(concat_list, "w") as f:
    for p in concat_files:
        f.write(f"file '{p}'\n")

subprocess.run(
    [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
        "-c:a", "libmp3lame", "-q:a", "2", FINAL_AUDIO
    ],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
)

project["audioFile"] = "voiceover.mp3"
project["durationSec"] = round(cursor_sec + 0.3, 2)
project["captions"] = all_captions

with open(OUTPUT_JSON, "w") as f:
    json.dump(project, f, indent=2)

print(f"Compiled {OUTPUT_JSON} ({project['durationSec']}s) + {FINAL_AUDIO}")
