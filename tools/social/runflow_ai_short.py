"""RunFlow Short: AI plan import (1080x1920, 30 fps, about 10 s).

Hook on frame 0, a chat bubble types a request, the AI reply becomes a plan card, the week fills in.
Usage: python3 runflow_ai_short.py <out.mp4>
"""
import math, struct, subprocess, sys, tempfile, wave
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import shikaku_posts as sp
import runflow_short as rs  # reuses BG, grad_text, end_card (module import renders nothing: guarded below)

W, H, FPS, SR = 1080, 1920, 30, 44100
OUT = Path(sys.argv[1])
PINK, PURPLE, GREEN = rs.PINK, rs.PURPLE, rs.GREEN

ASK = "Write me a 10K plan, 3 runs a week, I can run 5K now."
T_TYPE0, T_TYPE1 = 0.3, 2.6          # request types out
T_REPLY = 3.0                         # AI reply bubble
T_IMPORT = 4.4                        # plan card slides in
DAYS = [("Mon", "Easy 5K"), ("Wed", "Intervals 6×400m"), ("Sat", "Long run 7K")]
T_DAY0, T_DAYSTEP = 5.2, 0.7
T_DONE = T_DAY0 + len(DAYS) * T_DAYSTEP + 0.2
T_END = T_DONE + 1.3
T_TOTAL = T_END + 2.4


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if d.textlength(nxt, font=f) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    return lines


def headline(img):
    d = ImageDraw.Draw(img)
    f = sp.font(96, "Black")
    a, b = "Got a plan from AI?", "RunFlow runs it."
    rs.grad_text(img, ((W - d.textlength(a, font=f)) / 2, 200), a, f)
    d = ImageDraw.Draw(img)
    d.text(((W - d.textlength(b, font=f)) / 2, 318), b, font=f, fill=sp.INK_DARK)


def bubble(d, x0, y0, x1, lines, f, fill, fg, right):
    lh = f.size + 14
    h = len(lines) * lh + 52
    d.rounded_rectangle([x0, y0 + 8, x1, y0 + h + 8], 40, fill=(213, 205, 238))
    d.rounded_rectangle([x0, y0, x1, y0 + h], 40, fill=fill)
    for i, ln in enumerate(lines):
        d.text((x0 + 38, y0 + 26 + i * lh), ln, font=f, fill=fg)
    return y0 + h


def scene(t):
    img = rs.BG.copy()
    headline(img)
    d = ImageDraw.Draw(img)
    f = sp.font(46, "Bold")
    # request bubble (right, pink) types out
    n = int(len(ASK) * max(0.0, min(1.0, (t - T_TYPE0) / (T_TYPE1 - T_TYPE0))))
    shown = ASK[:max(1, n)]
    lines = wrap(d, ASK, f, 640)
    # type into the wrapped layout so bubble size stays fixed
    out, left = [], len(shown)
    for ln in lines:
        out.append(ln[:left])
        left = max(0, left - len(ln) - 1)
    y = bubble(d, 260, 520, 1000, out, f, PINK, (255, 255, 255), True)
    # AI reply (left, white)
    if t >= T_REPLY:
        k = ease((t - T_REPLY) / 0.3)
        f2 = sp.font(44, "Bold")
        rl = ["Here's your plan: 6 weeks,", "Mon, Wed, Sat…"]
        bubble(d, 80 - round(40 * (1 - k)), y + 40, 760 - round(40 * (1 - k)), rl, f2, (255, 255, 255), sp.INK_DARK, False)
    # plan card slides up over the chat
    if t >= T_IMPORT:
        k = ease((t - T_IMPORT) / 0.45)
        top = round(1900 - (1900 - 900) * k)
        d.rounded_rectangle([80, top + 14, 1000, top + 640], 48, fill=(213, 205, 238))
        d.rounded_rectangle([80, top, 1000, top + 626], 48, fill=(255, 255, 255))
        d.text((130, top + 44), "Imported to RunFlow", font=sp.font(40, "Heavy"), fill=sp.INK)
        d.text((130, top + 100), "10K in 6 weeks", font=sp.font(72, "Black"), fill=sp.INK_DARK)
        for i, (day, what) in enumerate(DAYS):
            yy = top + 230 + i * 120
            kk = ease((t - (T_DAY0 + i * T_DAYSTEP)) / 0.25)
            col = GREEN if kk >= 1 else (240, 237, 255)
            r = 36
            d.ellipse([130, yy, 130 + 2 * r, yy + 2 * r], fill=col)
            if kk >= 1:
                d.line([(150, yy + 37), (162, yy + 49), (185, yy + 24)], fill=(255, 255, 255), width=9)
            d.text((230, yy + 8), day, font=sp.font(50, "Black"), fill=sp.INK_DARK if kk > 0 else (190, 184, 214))
            d.text((380, yy + 12), what, font=sp.font(46, "Bold"), fill=sp.INK if kk > 0 else (205, 200, 226))
    sp.mark(ImageDraw.Draw(img), 1640, "app")
    return img


def audio(path):
    total = int(T_TOTAL * SR)
    buf = [0.0] * total

    def tone(at, freq, dur, vol, decay):
        s0 = int(at * SR)
        for j in range(int(dur * SR)):
            if s0 + j >= total:
                break
            tt = j / SR
            env = math.exp(-tt * decay) * min(1.0, tt * 400)
            buf[s0 + j] += vol * env * math.sin(2 * math.pi * freq * tt)

    for i in range(int((T_TYPE1 - T_TYPE0) / 0.09)):           # soft key ticks
        tone(T_TYPE0 + i * 0.09, 1800 + (i % 3) * 120, 0.03, 0.06, 120)
    tone(T_REPLY, 660, 0.25, 0.25, 18)
    tone(T_IMPORT + 0.3, 523, 0.3, 0.3, 14)
    for i in range(len(DAYS)):
        tone(T_DAY0 + i * T_DAYSTEP + 0.2, 523 * 2 ** ([4, 7, 12][i] / 12), 0.25, 0.32, 20)
    for fq in (784, 988, 1175, 1568):
        tone(T_DONE, fq, 1.0, 0.13, 4)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(v * 32767)))) for v in buf))


with tempfile.TemporaryDirectory() as tmp:
    for fno in range(round(T_TOTAL * FPS)):
        t = fno / FPS
        if t >= T_END:
            img = rs.end_card(t - T_END)
            sp.mark(ImageDraw.Draw(img), 1640, "app")
        else:
            img = scene(t)
        img.save(f"{tmp}/f{fno:04d}.png", compress_level=1)
    audio(f"{tmp}/a.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.png",
                    "-i", f"{tmp}/a.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT, f"{T_TOTAL:.1f}s")
