"""Small ffmpeg/ffprobe helpers."""
import subprocess


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return float(out)


def run(cmd, quiet=True):
    """Run a command, surfacing stderr only if it fails."""
    res = subprocess.run(cmd, capture_output=quiet, text=True)
    if res.returncode != 0:
        tail = "\n".join((res.stderr or "").splitlines()[-25:])
        raise RuntimeError(f"command failed ({res.returncode}): {' '.join(map(str, cmd[:6]))} ...\n{tail}")
    return res
