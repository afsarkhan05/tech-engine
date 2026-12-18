"""End-to-end render of tests/layouts_smoke.json at draft quality with silent audio (slow: ~1 min).
Run with:  RUN_SLOW=1 pytest tests/test_build_smoke.py"""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not os.environ.get("RUN_SLOW"), reason="set RUN_SLOW=1 to render")
def test_smoke_build():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "core", "build_video.py"),
                          os.path.join(ROOT, "tests", "layouts_smoke.json"), "--draft", "--no-tts"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    assert os.path.exists(os.path.join(ROOT, "video", "layout_smoke_draft.mp4"))
