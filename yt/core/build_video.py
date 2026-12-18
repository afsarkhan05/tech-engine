import asyncio
import json
import os
import subprocess
import sys
import edge_tts

DEFAULT_VOICE = "en-US-BrianNeural"
DEFAULT_RATE = "+5%"

def get_audio_duration(filepath: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", filepath
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return float(result.stdout.strip())

async def synthesize_text(text: str, out_path: str, voice: str, rate: str):
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(out_path)

async def prepare_audio_and_timings(config: dict, temp_dir: str):
    os.makedirs(temp_dir, exist_ok=True)
    voice = config.get("voice", DEFAULT_VOICE)
    rate = config.get("rate", DEFAULT_RATE)
    srt_entries = []
    current_time = 0.0

    for s_idx, scene in enumerate(config["scenes"]):
        beats = scene.get("beats")
        if not beats:
            beats = [{"narration": scene.get("narration", ""), "action": "idle"}]
            scene["beats"] = beats

        scene_audio_files = []
        for b_idx, beat in enumerate(beats):
            text = beat["narration"].strip()
            audio_file = os.path.join(temp_dir, f"s{s_idx}_b{b_idx}.mp3")
            await synthesize_text(text, audio_file, voice, rate)

            dur = get_audio_duration(audio_file) + 0.25  # natural breath padding
            beat["duration"] = dur
            scene_audio_files.append(audio_file)

            start_str = format_srt_time(current_time)
            end_str = format_srt_time(current_time + dur)
            srt_entries.append(f"{len(srt_entries)+1}\n{start_str} --> {end_str}\n{text}\n")
            current_time += dur

        # Concatenate beat audio into one clean scene audio track
        concat_list = os.path.join(temp_dir, f"s{s_idx}_list.txt")
        with open(concat_list, "w") as f:
            for af in scene_audio_files:
                f.write(f"file '{os.path.abspath(af)}'\n")

        scene_wav = os.path.join(temp_dir, f"scene_{s_idx}.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", concat_list, "-c", "copy", scene_wav
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        scene["audio_path"] = scene_wav

    return srt_entries

def format_srt_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hrs:02}:{mins:02}:{secs:02},{millis:03}"

def main():
    if len(sys.argv) < 2:
        print("Usage: python build_video.py <path_to_config.json>")
        sys.exit(1)

    config_path = sys.argv[1]
    with open(config_path, "r") as f:
        config = json.load(f)

    temp_dir = "build_temp"
    srt_entries = asyncio.run(prepare_audio_and_timings(config, temp_dir))

    hydrated_json = os.path.join(temp_dir, "hydrated_scene.json")
    with open(hydrated_json, "w") as f:
        json.dump(config, f, indent=2)

    os.makedirs("video", exist_ok=True)
    base_name = os.path.splitext(os.path.basename(config_path))[0]
    with open(f"video/{base_name}.srt", "w") as f:
        f.write("\n".join(srt_entries))

    # 1. Removed '-p' so Manim doesn't auto-open the silent preview in VLC
    env = os.environ.copy()
    env["SCENE_CONFIG"] = hydrated_json
    subprocess.run([
        "manim", "-qh", "--fps", "30", "core/engine.py", "MasterScene"
    ], env=env, check=True)

    # 2. Re-encode concatenated beat audio cleanly to WAV to avoid MP3 header/timing glitches
    rendered_mp4 = "media/videos/engine/1080p30/MasterScene.mp4"
    full_audio = os.path.join(temp_dir, "full_narration.wav")
    all_list = os.path.join(temp_dir, "all_scenes.txt")
    with open(all_list, "w") as f:
        for s in config["scenes"]:
            f.write(f"file '{os.path.abspath(s['audio_path'])}'\n")

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", all_list, "-ar", "44100", "-ac", "2", full_audio
    ], check=True)

    # 3. Mux video + WAV audio into final MP4 with AAC audio
    final_out = f"video/{base_name}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", rendered_mp4, "-i", full_audio,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", final_out
    ], check=True)

    print(f"\nDone! Final video WITH audio saved to: {final_out}")


if __name__ == "__main__":
    main()
