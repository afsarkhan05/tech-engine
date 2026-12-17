import asyncio
import json
import os
import subprocess
import sys
import re

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds) % 60
    m = (int(seconds) // 60) % 60
    h = int(seconds) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def generate_srt(scenes, durations, scene_pad, srt_path):
    entries = []
    cursor = 0.0
    idx = 1
    for s_idx, scene in enumerate(scenes, start=1):
        sid = f"scene_{s_idx}"
        audio_dur = durations.get(sid, 5.0)
        total_scene_dur = audio_dur + float(scene_pad)
        narration = scene.get("narration", "").strip()
        chunks = [c.strip() for c in re.split(r'(?<=[.!?])\s+', narration) if c.strip()]
        if not chunks:
            chunks = [narration] if narration else []

        total_chars = sum(len(c) for c in chunks) or 1
        t = cursor
        for chunk in chunks:
            seg_dur = audio_dur * (len(chunk) / total_chars)
            start_ts = format_srt_time(t)
            end_ts = format_srt_time(t + seg_dur)
            entries.append(f"{idx}\n{start_ts} --> {end_ts}\n{chunk}\n")
            t += seg_dur
            idx += 1
        cursor += total_scene_dur

    with open(srt_path, "w", encoding="utf-8") as sf:
        sf.write("\n".join(entries))
    print(f"[Captions] Exported YouTube SEO subtitles to {srt_path}")

import edge_tts
from edge_tts.exceptions import IncompleteAudio, NoAudioReceived
from mutagen.mp3 import MP3

DEFAULT_VOICES = [
    "en-US-BrianNeural",
    "en-US-AndrewMultilingualNeural",
    "en-US-GuyNeural",
    "en-US-ChristopherNeural",
]

async def generate_audio_edge(scenes, build_dir, speech_rate="+5%", custom_voice=None):
    durations = {}
    voices = [custom_voice] + DEFAULT_VOICES if custom_voice else DEFAULT_VOICES
    for idx, scene in enumerate(scenes, start=1):
        sid = f"scene_{idx}"
        mp3_path = os.path.join(build_dir, f"{sid}.mp3")
        success = False
        narration = scene["narration"].replace(". ", "... ")
        for voice in voices:
            try:
                communicate = edge_tts.Communicate(
                    narration, voice, rate=speech_rate, max_retries=4, retry_delay=2.0
                )
                await communicate.save(mp3_path)
                success = True
                break
            except (NoAudioReceived, IncompleteAudio) as e:
                print(f"[Warn] Voice {voice} dropped ({e}). Trying next...")
                await asyncio.sleep(2.0)
        if not success:
            raise RuntimeError(f"All Edge-TTS voices failed for {sid}.")
        durations[sid] = round(MP3(mp3_path).info.length, 2)
        print(f"[Audio] {sid}: {durations[sid]}s")
        await asyncio.sleep(1.2)
    return durations, ".mp3"

def generate_audio_kokoro(scenes, build_dir, speed=1.0, voice="af_heart"):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    kokoro = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    durations = {}
    for idx, scene in enumerate(scenes, start=1):
        sid = f"scene_{idx}"
        wav_path = os.path.join(build_dir, f"{sid}.wav")
        narration = scene["narration"].replace(". ", "... ")
        samples, sample_rate = kokoro.create(narration, voice=voice, speed=speed, lang="en-us")
        sf.write(wav_path, samples, sample_rate)
        durations[sid] = round(len(samples) / sample_rate, 2)
        print(f"[Audio - Kokoro] {sid}: {durations[sid]}s")
    return durations, ".wav"

def generate_audio(scenes, build_dir, speech_rate="+5%", kokoro_speed=1.0, custom_voice=None):
    os.makedirs(build_dir, exist_ok=True)
    if os.path.exists("kokoro-v1.0.onnx") and os.path.exists("voices-v1.0.bin"):
        k_voice = custom_voice if custom_voice and custom_voice.startswith(("af_", "bf_")) else "af_heart"
        durations, ext = generate_audio_kokoro(scenes, build_dir, speed=kokoro_speed, voice=k_voice)
    else:
        durations, ext = asyncio.run(
            generate_audio_edge(scenes, build_dir, speech_rate=speech_rate, custom_voice=custom_voice)
        )
    with open(os.path.join(build_dir, "durations.json"), "w") as f:
        json.dump(durations, f)
    return durations, ext

def build(project_path, quality="-qh"):
    with open(project_path) as f:
        project = json.load(f)

    if project.get("include_outro", True):
        ch_name = project.get("channel_name", "the channel")
        project["scenes"].append({
            "title": "Thanks for Watching!",
            "layout": "outro",
            "channel_name": ch_name,
            "narration": f"If this architecture breakdown helped you, hit like, subscribe to {ch_name} for more deep dives, and share it with your engineering team.",
            "footer": "Drop your next system design topic in the comments!"
        })

    slug = project.get("video_name", "output_video")
    speech_rate = project.get("speech_rate", "+5%")
    kokoro_speed = project.get("kokoro_speed", 1.0)
    scene_pad = str(project.get("scene_pad", 0.6))
    custom_voice = project.get("voice")

    build_dir = os.path.join("build", slug)
    os.makedirs(build_dir, exist_ok=True)
    os.makedirs("video", exist_ok=True)

    _, audio_ext = generate_audio(
        project["scenes"], build_dir, speech_rate=speech_rate, kokoro_speed=kokoro_speed, custom_voice=custom_voice
    )

    resolved_project = os.path.join(build_dir, "resolved_project.json")
    with open(resolved_project, "w") as rf:
        json.dump(project, rf)

    engine_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine.py")
    quality_folder = "480p30" if quality == "-ql" else "1080p30"
    concat_lines = list()

    for idx in range(1, len(project["scenes"]) + 1):
        sid = f"scene_{idx}"
        env = os.environ.copy()
        env["VIDEO_BUILD_DIR"] = os.path.abspath(build_dir)
        env["VIDEO_PROJECT_FILE"] = os.path.abspath(resolved_project)
        env["SCENE_INDEX"] = str(idx)
        env["SCENE_PAD"] = scene_pad

        print(f"[Video] Rendering {sid}...")
        subprocess.run(
            ["manim", quality, "--fps", "30", "--media_dir", os.path.join(build_dir, "media"), engine_path, "GenericScene"],
            env=env, check=True
        )

        raw_mp4 = os.path.join(build_dir, "media", "videos", "engine", quality_folder, "GenericScene.mp4")
        audio_path = os.path.join(build_dir, f"{sid}{audio_ext}")
        merged_mp4 = os.path.join(build_dir, f"{sid}_merged.mp4")

        subprocess.run(
            ["ffmpeg", "-y", "-i", raw_mp4, "-i", audio_path, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", merged_mp4],
            check=True
        )
        concat_lines.append(f"file '{sid}_merged.mp4'\n")

    concat_file = os.path.join(build_dir, "concat.txt")
    with open(concat_file, "w") as f:
        f.writelines(concat_lines)

    with open(os.path.join(build_dir, "durations.json")) as df:
        durations = json.load(df)

    srt_output = os.path.join("video", f"{slug}.srt")
    generate_srt(project["scenes"], durations, scene_pad, srt_output)

    raw_concat = os.path.join(build_dir, "raw_concat.mp4")
    final_output = os.path.join("video", f"{slug}.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", raw_concat],
        check=True
    )

    burn_subs = project.get("subtitles", False)
    srt_escaped = srt_output.replace("\\", "/").replace(":", "\\:")
    sub_style = "FontName=DejaVu Sans,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H990F172A,BorderStyle=4,Outline=1,Shadow=0,MarginV=18"
    vf_filter = f"subtitles='{srt_escaped}':force_style='{sub_style}'" if burn_subs else None

    music_file = project.get("bg_music", "bg_music.mp3")
    has_music = os.path.exists(music_file)

    if has_music and vf_filter:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", raw_concat, "-stream_loop", "-1", "-i", music_file,
                "-vf", vf_filter,
                "-filter_complex", "[1:a]volume=0.09[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]", "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                "-c:a", "aac", "-b:a", "192k", final_output
            ],
            check=True
        )
    elif vf_filter:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", raw_concat,
                "-vf", vf_filter,
                "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                "-c:a", "copy", final_output
            ],
            check=True
        )
    elif has_music:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", raw_concat, "-stream_loop", "-1", "-i", music_file,
                "-filter_complex", "[1:a]volume=0.09[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", final_output
            ],
            check=True
        )
    else:
        os.replace(raw_concat, final_output)

    thumb_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_thumbnail.py")
    if os.path.exists(thumb_script):
        subprocess.run([sys.executable, thumb_script, project_path], check=True)

    print(f"\nDone! Video saved to {final_output}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python core/build_video.py configuration/<project>.json [--draft]")
        sys.exit(1)
    q_flag = "-ql" if "--draft" in sys.argv else "-qh"
    build(sys.argv[1], quality=q_flag)
