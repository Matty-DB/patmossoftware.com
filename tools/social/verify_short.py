"""Check a Short before sending: pull five frames and lay them side by side.

Usage: python3 verify_short.py <video.mp4> [more.mp4 ...]
Writes <video>-check.png next to each video (or in $VERIFY_OUT if set) and prints the path.
Frames: 0 s (headline must be readable), 0.6 s (something must have moved), middle,
the solved board (2.4 s before the end) and the end card (0.5 s before the end).
Look at the image before sending anything.
"""
import os, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image


def ffmpeg():
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if (Path(d) / "ffmpeg").exists():
            return str(Path(d) / "ffmpeg")
    sys.exit("ffmpeg not found on PATH (brew install ffmpeg)")


FF = ffmpeg()


def check(video):
    video = Path(video)
    info = subprocess.run([FF, "-i", str(video)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if not m:
        sys.exit(f"can't read {video}")
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    times = [0, 0.6, dur / 2, max(0, dur - 2.4), max(0, dur - 0.5)]
    frames = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(times):
            out = Path(tmp) / f"{i}.png"
            subprocess.run([FF, "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
                            "-frames:v", "1", "-vf", "scale=270:-2", str(out)], check=True)
            frames.append(Image.open(out).convert("RGB"))
    sheet = Image.new("RGB", (sum(f.width for f in frames), max(f.height for f in frames)), "white")
    x = 0
    for f in frames:
        sheet.paste(f, (x, 0))
        x += f.width
    dest = Path(os.environ.get("VERIFY_OUT", video.parent)) / f"{video.stem}-check.png"
    sheet.save(dest)
    print(f"{dest}  ({dur:.1f}s; frames at " + ", ".join(f"{t:.1f}" for t in times) + ")")


for v in sys.argv[1:] or sys.exit(__doc__):
    check(v)
