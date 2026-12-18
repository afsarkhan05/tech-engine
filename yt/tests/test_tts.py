import asyncio
import json
import os
import subprocess

REAL_SLEEP = asyncio.sleep

from vidlib import tts

WORDS = [{"text": "hello", "start": 0.1, "end": 0.4}, {"text": "world", "start": 0.5, "end": 0.9}]


def silent(path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "1.5",
                    "-c:a", "libmp3lame", "-q:a", "9", path], check=True)


def scenes(n=3):
    return [{"narration": f"Hello world number {i}. This is a test narration."} for i in range(n)]


def project():
    return {"tts": "edge", "voice": "en-US-AndrewMultilingualNeural", "speech_rate": "+5%"}


def test_edge_provider_caches_and_resumes(tmp_path, monkeypatch):
    calls = []

    async def fake(text, voice, rate, out):
        calls.append(text)
        silent(out)
        return WORDS

    monkeypatch.setattr(tts, "_edge_one", fake)
    monkeypatch.setattr(asyncio, "sleep", lambda *_a, **_k: REAL_SLEEP(0))  # no real waiting
    bd = str(tmp_path / "b")
    res, provider = tts.synthesize(scenes(), bd, project(), str(tmp_path), log=lambda *_: None)
    assert provider == "edge" and len(calls) == 3
    assert res["scene_1"]["duration"] > 1.0 and res["scene_1"]["tokens"][0]["w"] == "Hello"
    assert os.path.exists(os.path.join(bd, "timings.json"))
    # second run: everything cached, no engine calls
    tts.synthesize(scenes(), bd, project(), str(tmp_path), log=lambda *_: None)
    assert len(calls) == 3
    # editing one scene regenerates only that scene
    sc = scenes()
    sc[1]["narration"] = "A brand new narration for the second scene."
    tts.synthesize(sc, bd, project(), str(tmp_path), log=lambda *_: None)
    assert len(calls) == 4


def test_voice_is_locked_after_first_success(tmp_path, monkeypatch):
    used = []

    async def fake(text, voice, rate, out):
        used.append(voice)
        if voice == "en-US-AndrewMultilingualNeural":
            raise RuntimeError("empty audio")
        silent(out)
        return WORDS

    monkeypatch.setattr(tts, "_edge_one", fake)
    monkeypatch.setattr(asyncio, "sleep", lambda *_a, **_k: REAL_SLEEP(0))
    bd = str(tmp_path / "b")
    tts.synthesize(scenes(3), bd, project(), str(tmp_path), log=lambda *_: None)
    good = [v for v in used if v != "en-US-AndrewMultilingualNeural"]
    assert len(set(good)) == 1                       # every scene used the same fallback voice
    assert json.load(open(os.path.join(bd, "voice.json")))["chosen"] == good[0]


def test_silent_provider_needs_no_network(tmp_path):
    p = dict(project(), tts="none")
    res, provider = tts.synthesize(scenes(2), str(tmp_path / "b"), p, str(tmp_path), log=lambda *_: None)
    assert provider == "none" and res["scene_2"]["duration"] >= 2.0
