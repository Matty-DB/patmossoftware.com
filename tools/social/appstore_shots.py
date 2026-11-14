"""Captioned App Store screenshots for Shikaku in the Patmos style.

Usage: python3 appstore_shots.py <raw screenshot dir> <out dir> <width> <height>
Raw dir holds the simulator captures from shikaku-game/Tools/screenshots.sh.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import shikaku_posts as sp

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
W, H = int(sys.argv[3]), int(sys.argv[4])
OUT.mkdir(parents=True, exist_ok=True)
sp.W = W

SHOTS = [
    ("03-board-slate.png", "Split the grid.", "Every number is its\nrectangle's size."),
    ("02-solved.png", "One answer.", "Every board is checked,\nso you never guess."),
    ("05-home.png", "A new Daily,\nevery day.", "Keep your streak and\nclimb the weekly league."),
    ("01-board-midnight.png", "Stuck? Get a hint.", "From easy all the\nway to Grandmaster."),
    ("04-board-forest.png", "Your colours.", "Pick the theme\nthat suits you."),
]


def bg():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(round(sp.BG_TOP[i] + (sp.BG_BOTTOM[i] - sp.BG_TOP[i]) * t) for i in range(3)))
    return img


def render(raw, title, sub, path):
    img = bg()
    d = ImageDraw.Draw(img)
    k = W / 1320
    tf, sf = sp.font(round(150 * k), "Black"), sp.font(round(70 * k), "Heavy")
    y = round(170 * k)
    for line in title.split("\n"):
        tw = d.textlength(line, font=tf)
        sp.gradient_text(img, ((W - tw) / 2, y), line, tf)
        d = ImageDraw.Draw(img)
        y += round(170 * k)
    y += round(20 * k)
    for line in sub.split("\n"):
        sp.centered(d, y, line, sf, sp.INK_DARK)
        y += round(88 * k)
    # phone screenshot card, bleeding off the bottom edge
    shot = Image.open(raw).convert("RGB")
    sw = round(W * 0.80)
    sh = round(shot.height * sw / shot.width)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    x0 = (W - sw) // 2
    y0 = max(y + round(60 * k), round(H * 0.33))
    r = round(70 * k)
    border = round(16 * k)
    d.rounded_rectangle([x0 - border, y0 - border + round(22 * k), x0 + sw + border, y0 + sh + border + round(22 * k)],
                        r + border, fill=(213, 205, 238))
    d.rounded_rectangle([x0 - border, y0 - border, x0 + sw + border, y0 + sh + border], r + border, fill=(255, 255, 255))
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], r, fill=255)
    img.paste(shot, (x0, y0), mask)
    img.save(path, "PNG", optimize=True)


for i, (fn, title, sub) in enumerate(SHOTS, 1):
    render(RAW / fn, title, sub, OUT / f"{i:02d}-{fn.split('-', 1)[1]}")
    print(OUT / f"{i:02d}-{fn.split('-', 1)[1]}")
