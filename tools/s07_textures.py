"""Scene 7 textures (IT & programming room) → assets/textures/s07/ and blender/cache/s07/board/

    tools/py.sh tools/s07_textures.py [--static-only]

Text in scene 7 is a user decision (2026-12-09, CLAUDE.md exception): the smart-board code + output below, the
"</>" sign (3D text in the .blend), and the poster words "Python", "Web", "AI". Nothing else carries words: the
monitor UIs are abstract coloured syntax bars, the editor chrome has no labels, the clock has no numerals.

Static (assets/textures/s07/, committed):
  monitor_ui_0..3.png   dark code-editor UI with abstract coloured syntax lines (no words), 16:9
  poster_python.png     flat-vector terminal icon + "Python" (Montserrat Bold), 2:3, navy
  poster_web_ai.png     globe icon + "Web", node-network icon + "AI", 2:3, navy
  puddle.png            glowing "liquid code" puddle (RGBA): swirls in syntax colours + a few melted character fragments

Sequence (blender/cache/s07/board/####.png, git-ignored, film frames BOARD_F0..MELT_F1, RGBA 1920×1080):
  editor appears, the code is typed character by character (blinking cursor), the output panel slides up,
  then everything melts like butter (sag + drips + goo threshold + glossy highlight). Drips that leave the lower
  edge are written to blender/cache/s07/board/drops.json so the .blend continues them as 3D drops.
  Timing of every typed character → blender/cache/s07/board/typing.json (keyboard clicks, sound cues).
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "s07"
SEQ = ROOT / "blender" / "cache" / "s07" / "board"
OUT.mkdir(parents=True, exist_ok=True)
SEQ.mkdir(parents=True, exist_ok=True)
FONT_MONO = ROOT / "assets" / "fonts" / "jetbrainsmono" / "JetBrainsMonoNL-Medium.ttf"  # SIL OFL 1.1
FONT_MONO_B = ROOT / "assets" / "fonts" / "jetbrainsmono" / "JetBrainsMonoNL-Bold.ttf"
FONT_SANS = ROOT / "assets" / "fonts" / "montserrat-var" / "Montserrat.ttf"  # SIL OFL 1.1
TIMELINE = json.loads((ROOT / "blender" / "timeline.json").read_text(encoding="utf-8"))
S07 = next(s for s in TIMELINE["scenes"] if s["id"] == "s07_it")
F0 = S07["from"]  # 1350

# --------------------------------------------------------------------------- beats (film frames; local = f − F0)
BOARD_WAKE = F0 + 96  # 1446 gold edge glow (shader in the .blend)
BOARD_F0 = F0 + 98  # first frame of the board sequence: editor fades in
TYPE_F0 = F0 + 104  # first character
TYPE_F1 = F0 + 142  # last character typed by here
OUT_F0 = F0 + 145  # output panel slides up
OUT_F1 = F0 + 152  # … in place; "ting"
MELT_F0 = F0 + 162  # 1512
MELT_F1 = F0 + 210  # 1560
W, H = 1920, 1080

NAVY = (11, 31, 75)  # #0B1F4B
CYAN = (125, 211, 252)  # #7DD3FC
GOLD = (255, 201, 60)  # #FFC93C
WHITE = (236, 242, 250)
PUNCT = (169, 183, 208)
MUTED = (91, 107, 140)  # comments / line numbers: muted blue-grey

BRAND = "ZIYO YOG’DUSI"  # CLAUDE.md → BRAND (U+2019), user decision 2026-12-09 (replaces the brief's ASCII spelling)
K, S_, N, P_ = GOLD, CYAN, WHITE, PUNCT
CODE_TOKENS = [
    [("maktab", N), (" = ", P_), (f'"{BRAND}"', S_)],
    [("fanlar", N), (" = ", P_), ("[", P_), ('"Python"', S_), (", ", P_), ('"Web"', S_), (", ", P_), ('"AI"', S_), ("]", P_)],
    [],
    [("for", K), (" ", P_), ("fan", N), (" ", P_), ("in", K), (" ", P_), ("fanlar", N), (":", P_)],
    [("    ", P_), ("print", N), ("(", P_), ('f"', S_), ("{", K), ("maktab", N), ("}", K), (": ", S_), ("{", K), ("fan", N),
     ("}", K), (' ✓"', S_), (")", P_)],
]
CODE = "\n".join("".join(t for t, _ in line) for line in CODE_TOKENS)
assert CODE == (f'maktab = "{BRAND}"\nfanlar = ["Python", "Web", "AI"]\n\nfor fan in fanlar:\n'
                '    print(f"{maktab}: {fan} ✓")'), CODE
OUTPUT = [f"{BRAND}: {x} ✓" for x in ("Python", "Web", "AI")]
# The code really produces the output (checked here, not just claimed).
_ns: dict = {}
import contextlib  # noqa: E402
import io  # noqa: E402

_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    exec(compile(CODE, "<board>", "exec"), _ns)  # noqa: S102 — our own constant, verifies the shown output
assert _buf.getvalue().splitlines() == OUTPUT, _buf.getvalue()

rnd = random.Random(7)


def font(path, size):
    return ImageFont.truetype(str(path), size)


def lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------- static: monitor UIs (abstract, no words)


def monitor_ui(seed):
    r = random.Random(100 + seed)
    w, h = 1280, 720
    im = Image.new("RGB", (w, h), (14, 22, 44))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 40), fill=(20, 32, 62))
    for k in range(3):
        d.ellipse((18 + 26 * k, 13, 32 + 26 * k, 27), fill=(70, 84, 112))  # neutral dots (red/green are reserved)
    d.rectangle((0, 40, 210, h), fill=(17, 27, 52))  # file tree: abstract bars
    y = 70
    for k in range(14):
        ind = r.choice((0, 0, 18, 18, 36))
        d.rounded_rectangle((24 + ind, y, 24 + ind + r.randint(60, 140), y + 12), 6, fill=(60, 76, 108))
        y += 34
    d.rectangle((210, 40, 214, h), fill=(24, 38, 72))
    cols = [GOLD, CYAN, WHITE, PUNCT, CYAN, WHITE, MUTED]
    y = 72
    indent = 0
    for ln in range(17):
        d.rounded_rectangle((232, y + 2, 262, y + 12), 4, fill=(48, 62, 92))  # line-number stub
        if r.random() < 0.12:
            y += 36
            continue
        indent = max(0, min(3, indent + r.choice((-1, 0, 0, 1))))
        x = 300 + indent * 44
        for _ in range(r.randint(2, 6)):
            ln_w = r.randint(28, 150)
            d.rounded_rectangle((x, y, x + ln_w, y + 14), 7, fill=r.choice(cols))
            x += ln_w + r.randint(12, 22)
            if x > w - 200:
                break
        y += 36
    d.rectangle((w - 110, 40, w - 106, h), fill=(24, 38, 72))  # minimap
    for k in range(60):
        d.rectangle((w - 96, 50 + k * 11, w - 96 + r.randint(10, 80), 55 + k * 11), fill=lerp((30, 46, 82), r.choice(cols), 0.35))
    d.rectangle((0, h - 30, w, h), fill=(16, 50, 92))  # status bar (no text)
    im.save(OUT / f"monitor_ui_{seed}.png")


# --------------------------------------------------------------------------- static: posters


def poster_bg(w, h):
    im = Image.new("RGB", (w, h), NAVY)
    px = np.zeros((h, w, 3), np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    for i, (a, b) in enumerate(zip((11, 31, 75), (22, 52, 110))):
        px[..., i] = a + (b - a) * (1 - yy) * 0.8
    return Image.fromarray(px.clip(0, 255).astype(np.uint8))


def label(d, text, cx, y, size, fill):
    f = font(FONT_SANS, size)
    try:
        f.set_variation_by_axes([700])
    except Exception:  # noqa: BLE001
        pass
    bb = d.textbbox((0, 0), text, font=f)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y), text, font=f, fill=fill)


def poster_python():
    w, h = 1000, 1500
    im = poster_bg(w, h)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((180, 330, 820, 800), 40, outline=CYAN, width=18)  # terminal window (generic, not a logo)
    d.line((180, 430, 820, 430), fill=CYAN, width=14)
    for k in range(3):
        d.ellipse((230 + 50 * k, 365, 258 + 50 * k, 393), fill=GOLD)
    d.line((290, 520, 400, 600, 290, 680), fill=GOLD, width=26, joint="curve")  # prompt chevron
    d.rounded_rectangle((440, 660, 620, 688), 12, fill=WHITE)  # cursor underscore
    label(d, "Python", w / 2, 960, 170, WHITE)
    d.rounded_rectangle((380, 1220, 620, 1236), 8, fill=CYAN)
    im.save(OUT / "poster_python.png")


def poster_web_ai():
    w, h = 1000, 1500
    im = poster_bg(w, h)
    d = ImageDraw.Draw(im)
    cx, cy, r = 500, 330, 175  # globe
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=CYAN, width=16)
    d.ellipse((cx - r * 0.45, cy - r, cx + r * 0.45, cy + r), outline=CYAN, width=12)
    d.line((cx, cy - r, cx, cy + r), fill=CYAN, width=12)
    for dy in (-0.5, 0.0, 0.5):
        hw = r * math.sqrt(1 - dy * dy)
        d.line((cx - hw, cy + dy * r, cx + hw, cy + dy * r), fill=CYAN, width=12)
    label(d, "Web", w / 2, 540, 140, WHITE)
    d.line((200, 760, 800, 760), fill=(40, 62, 110), width=6)
    pts = [(330, 930), (500, 870), (670, 930), (400, 1060), (600, 1060), (500, 1000)]  # node network
    for a, b in ((0, 1), (1, 2), (0, 3), (2, 4), (3, 5), (4, 5), (1, 5), (0, 5), (2, 5)):
        d.line((pts[a], pts[b]), fill=(120, 140, 190), width=8)
    for k, (x, y) in enumerate(pts):
        rr = 30 if k == 5 else 22
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=GOLD if k == 5 else CYAN)
    label(d, "AI", w / 2, 1150, 160, WHITE)
    im.save(OUT / "poster_web_ai.png")


# --------------------------------------------------------------------------- static: puddle


def puddle():
    s = 1024
    r = random.Random(77)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / s - 0.5
    rad = np.hypot(xx * 1.0, yy * 1.35)
    ang = np.arctan2(yy, xx)
    edge = 0.40 + 0.035 * np.sin(ang * 5 + 1.3) + 0.02 * np.sin(ang * 11 + 0.4)
    alpha = np.clip((edge - rad) / 0.025, 0, 1)
    base = np.zeros((s, s, 3), np.float32)
    noise = gaussian_filter(np.random.default_rng(5).random((s, s)).astype(np.float32), 22)
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    swirl = np.sin(ang * 2 + rad * 14 + noise * 4)
    t = np.clip((swirl - 0.35) / 0.65, 0, 1) ** 1.5  # thin flowing bands of colour on deep glossy navy
    mixc = np.clip((noise - 0.4) / 0.2, 0, 1)
    for i in range(3):
        c_cyan, c_gold, c_navy = CYAN[i] / 255, GOLD[i] / 255, NAVY[i] / 255 * 1.4
        band = c_gold * (1 - mixc) + c_cyan * mixc
        base[..., i] = c_navy * (1 - t) + band * t
    im = Image.fromarray((np.dstack([base, alpha]) * 255).clip(0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    f = font(FONT_MONO_B, 96)
    for txt, col, (x, y), rot in (("fan", WHITE, (330, 420), -12), ("✓", CYAN, (600, 520), 8), ("AI", GOLD, (600, 660), 12),
                                  ("{", GOLD, (640, 380), -20), ("Web", CYAN, (280, 560), 18)):
        layer = Image.new("RGBA", (300, 160), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((20, 20), txt, font=f, fill=col + (235,))
        a = np.asarray(layer).astype(np.float32)  # melted: stretched downward
        stretch = np.repeat(np.arange(160)[:, None], 300, 1)
        src = (stretch / (1 + 0.25 * np.sin(np.arange(300)[None, :] / 23.0) ** 2)).astype(int).clip(0, 159)
        a = a[src, np.arange(300)[None, :]]
        layer = Image.fromarray(a.astype(np.uint8), "RGBA").rotate(rot, resample=Image.BICUBIC, expand=True)
        im.alpha_composite(layer, (x - layer.width // 2 + 150, y - layer.height // 2 + 40))
    out = np.asarray(im).astype(np.float32)
    out[..., 3] = np.minimum(out[..., 3], alpha * 255)
    Image.fromarray(out.astype(np.uint8), "RGBA").save(OUT / "puddle.png")
    _ = r


# --------------------------------------------------------------------------- the board sequence

FS = 60  # code font size (px on the 1920-wide board) → ≈ 36 px per character at 1080p full board width
LH = 88
X0, Y0 = 170, 120  # code origin (after the gutter)
OFS = 60  # output font size
OLH = 84
OUT_TOP = 640  # output panel top when in place


def schedule():
    """Frame (float) each character of CODE appears; auto-indent appears with the newline. Seeded human rhythm."""
    r = random.Random(71)
    typed = []  # (char index in CODE, frame)
    chars = [(i, c) for i, c in enumerate(CODE)]
    # Count keystrokes (no keystroke for auto-indent spaces at the start of line 5).
    auto = set()
    line_start = 0
    for li, line in enumerate(CODE.split("\n")):
        for j, c in enumerate(line):
            if c == " " and line[:j + 1].strip() == "":
                auto.add(line_start + j)
        line_start += len(line) + 1
    keys = [i for i, c in chars if i not in auto]
    n = len(keys)
    span = TYPE_F1 - TYPE_F0
    w = []
    for i in keys:
        c = CODE[i]
        w.append(2.2 if c == "\n" else 1.0 + 0.35 * r.random())
    tot = sum(w)
    t = float(TYPE_F0)
    times = {}
    for i, wi in zip(keys, w):
        times[i] = t
        t += span * wi / tot
    for i in sorted(auto):  # auto-indent appears together with the preceding newline
        nl = CODE.rfind("\n", 0, i)
        times[i] = times[nl]
    return times, keys


TIMES, KEYS = schedule()


def draw_editor(d, appear):
    """Editor chrome on the board (no labels): background, gutter, title strip, minimap."""
    a = int(255 * appear)
    d.rectangle((0, 0, W, H), fill=(10, 18, 40, a))
    d.rectangle((0, 0, W, 56), fill=(18, 30, 62, a))
    for k in range(3):
        d.ellipse((28 + 34 * k, 18, 48 + 34 * k, 38), fill=(70, 84, 112, a))
    d.rectangle((0, 56, 120, H), fill=(13, 23, 50, a))
    d.rectangle((W - 150, 56, W - 146, H), fill=(22, 36, 70, a))
    for k in range(5):
        d.rectangle((W - 130, 90 + 14 * k, W - 130 + (60, 90, 0, 50, 85)[k], 98 + 14 * k), fill=(40, 58, 100, a))


def text_layer(f, cursor=True):
    """RGBA of the code (+ output panel text) at frame f, and the output panel background separately."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fm = font(FONT_MONO, FS)
    adv = fm.getlength("M")
    ln_font = font(FONT_MONO, 40)
    idx = 0
    last = None
    for li, line in enumerate(CODE_TOKENS):
        y = Y0 + li * LH
        line_vis = any(TIMES.get(idx + j, 1e9) <= f for j in range(max(1, sum(len(t) for t, _ in line)))) or (li == 0) or \
            TIMES.get(idx - 1, 1e9) <= f
        if line_vis:
            num = str(li + 1)
            d.text((96 - ln_font.getlength(num), y + 12), num, font=ln_font, fill=MUTED + (255,))
        col = 0
        for tok, colr in line:
            for c in tok:
                if TIMES[idx] <= f:
                    d.text((X0 + col * adv, y), c, font=fm, fill=colr + (255,))
                    last = (li, col + 1)
                idx += 1
                col += 1
        if li == 0 and last is None:
            last = (0, 0)
        if idx < len(CODE) and TIMES[idx] <= f:  # the newline itself
            last = (li + 1, 0)
        idx += 1
    if cursor and last is not None:
        typing = TYPE_F0 <= f <= TYPE_F1 + 2
        on = typing or (int(f) // 8) % 2 == 0
        if on:
            li, col = last
            x = X0 + col * adv
            y = Y0 + li * LH
            d.rectangle((x + 2, y + 6, x + 8, y + 70), fill=WHITE + (255,))
    return im


def output_panel(f):
    """(panel background RGBA, panel text RGBA) — slides up OUT_F0 → OUT_F1, lines appear one after another."""
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if f < OUT_F0:
        return bg, tx
    u = ss((f - OUT_F0) / (OUT_F1 - OUT_F0))
    top = int(H + (OUT_TOP - H) * (1 - (1 - u) ** 3))
    d = ImageDraw.Draw(bg)
    d.rectangle((0, top, W - 150, H), fill=(16, 28, 58, 255))
    d.rectangle((0, top, W - 150, top + 5), fill=CYAN + (255,))
    d.text((40, top + 34), ">", font=font(FONT_MONO_B, 48), fill=GOLD + (255,))  # prompt glyph (no words)
    fo = font(FONT_MONO, OFS)
    dt = ImageDraw.Draw(tx)
    for k, line in enumerate(OUTPUT):
        if f >= OUT_F0 + 3 + 2 * k:
            y = top + 100 + k * OLH
            head, tick = line[:-1], line[-1]
            dt.text((X0, y), head, font=fo, fill=WHITE + (255,))
            dt.text((X0 + fo.getlength(head), y), tick, font=fo, fill=CYAN + (255,))
    return bg, tx


def noise1d(n, scale, seed):
    g = np.random.default_rng(seed).random(n + 2 * scale).astype(np.float32)
    g = gaussian_filter1d(g, scale / 2.5)[scale:-scale]
    return (g - g.min()) / (g.max() - g.min() + 1e-6)


SAG = noise1d(W, 90, 3)
DRIPS = []
_r = random.Random(73)


def _ink_columns(img):
    a = np.asarray(img)[..., 3].astype(np.float32)
    return a.sum(0)


def melt(src: np.ndarray, f: float):
    """src: premultiplied float RGBA (H, W, 4) of the text. Returns the melted RGBA (premultiplied)."""
    m = (f - MELT_F0) / (MELT_F1 - MELT_F0)
    if m <= 0:
        return src
    m = min(1.0, m)
    e = m * m
    # 1) sag + stretch: every column slides down by its own amount (smooth noise), lower parts a little more;
    #    content near the lower edge moves less (it pools on the bezel instead of vanishing).
    yy = np.arange(H, dtype=np.float32)[:, None]
    Bx = (e * H * 0.24 * (0.35 + 0.65 * SAG))[None, :]
    near_edge = np.clip((H - yy) / 380.0, 0.25, 1.0)
    shift = Bx * (0.75 + 0.35 * yy / H) * near_edge
    ysrc = np.clip(yy - shift, 0, H - 1)
    y0 = np.floor(ysrc).astype(np.int32)
    y1 = np.minimum(y0 + 1, H - 1)
    fy = (ysrc - y0)[..., None]
    xi = np.arange(W)[None, :]
    warped = src[y0, xi] * (1 - fy) + src[y1, xi] * fy
    warped[yy < shift] = 0.0
    # 2) droop: the bottoms of the glyphs hang down a little (short smear, tapering)
    out = warped.copy()
    droop = (e * 46.0 * (0.4 + 0.6 * SAG)).astype(np.float32)
    for s in range(2, int(droop.max()) + 1, 2):
        keep = np.clip(1.0 - s / np.maximum(droop, 1e-3), 0, 1).astype(np.float32) ** 0.8
        sh = np.zeros_like(warped)
        sh[s:] = warped[: H - s]
        np.maximum(out, sh * keep[None, :, None], out=out)
    # 3) drips: narrow channels that run down from the glyphs, tapering, with a rounded tip
    for d in DRIPS:
        tt = max(0.0, (f - d["t0"]) / (MELT_F1 - d["t0"]))
        Lk = (tt ** 2) * d["len"]
        if Lk < 4:
            continue
        x0 = max(0, int(d["x"] - 3 * d["w"]))
        x1 = min(W, int(d["x"] + 3 * d["w"]) + 1)
        prof = np.exp(-0.5 * ((np.arange(x0, x1) - d["x"]) / d["w"]) ** 2).astype(np.float32)
        sub = out[:, x0:x1].copy()
        acc = sub.copy()
        for s in range(2, int(Lk) + 1, 2):
            if s >= H:
                break
            u = s / Lk
            keep = (0.55 + 0.45 * (1 - u)) * prof  # the trail narrows toward its tip (after the threshold)
            sh = np.zeros_like(sub)
            sh[s:] = sub[: H - s]
            np.maximum(acc, sh * keep[None, :, None], out=acc)
        out[:, x0:x1] = acc
    # 4) goo: soften + threshold → rounded, liquid edges (thresholds centred, so strokes keep their width)
    sig = 0.9 + 2.6 * m
    a = gaussian_filter(out[..., 3], sig)
    rgb = np.stack([gaussian_filter(out[..., i], sig) for i in range(3)], -1)
    A = np.clip((a - 0.36) / 0.2, 0, 1)
    A = A * A * (3 - 2 * A)
    col = rgb / np.maximum(a[..., None], 1e-4)
    # glossy highlight from the blurred alpha gradient (light from top-left), keeps the syntax colours
    gy, gx = np.gradient(gaussian_filter(a, sig + 1.0))
    hl = np.clip(-(gy * 0.9 + gx * 0.4) * 9.0, 0, 1) ** 1.6 * min(1.0, m * 3)
    shade = np.clip((gy * 0.9 + gx * 0.4) * 5.0, 0, 1) * 0.35  # darker lower rims: thickness
    col = col * (1 - shade[..., None]) + hl[..., None] * 0.8
    res = np.concatenate([np.clip(col, 0, 1) * A[..., None], A[..., None]], -1)
    blend = min(1.0, m * 8)  # first frames: cross-fade from the crisp text into the liquid
    return src * (1 - blend) + res * blend


def board_sequence():
    global DRIPS
    final_txt = text_layer(TYPE_F1 + 20, cursor=False)
    bg_full, out_txt = output_panel(OUT_F1 + 10)
    final_txt.alpha_composite(out_txt)
    ink = _ink_columns(final_txt)
    # drips: where there is ink, seeded; start staggered, lengths reach past the lower edge
    cand = [x for x in range(140, W - 200, 7) if ink[x] > 255 * 30]
    _r.shuffle(cand)
    picked = []
    for x in cand:
        if all(abs(x - p) > 70 for p in picked):
            picked.append(x)
        if len(picked) >= 14:
            break
    DRIPS = [dict(x=float(x), w=_r.uniform(5, 11), t0=MELT_F0 + _r.uniform(0, 22), len=_r.uniform(700, 1300)) for x in sorted(picked)]
    drops = []
    prev_bottom = {}
    for f in range(BOARD_F0, MELT_F1 + 1):
        appear = ss((f - BOARD_F0) / 6)
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_editor(ImageDraw.Draw(base), appear)
        bg, otx = output_panel(f)
        if f >= MELT_F0:  # the output panel background fades as its text drains away
            bg = Image.fromarray((np.asarray(bg).astype(np.float32) * (1 - 0.6 * ss((f - MELT_F0) / 40))).astype(np.uint8), "RGBA")
        base.alpha_composite(bg)
        txt = text_layer(f, cursor=f < MELT_F0)
        txt.alpha_composite(otx)
        a = np.asarray(txt).astype(np.float32) / 255
        pm = np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], -1)
        pm = melt(pm, f)
        if f >= MELT_F0:  # which drip tips crossed the lower edge this frame → 3D drops in the .blend
            for k, d in enumerate(DRIPS):
                xs = slice(int(d["x"] - d["w"]), int(d["x"] + d["w"]) + 1)
                bottom = pm[H - 3, xs, 3].max()
                was = prev_bottom.get(k, 0.0)
                if bottom > 0.35 and was <= 0.35:
                    c = pm[H - 3, xs, :3].sum(0) / max(1e-4, pm[H - 3, xs, 3].sum())
                    drops.append(dict(frame=f, u=d["x"] / W, rgb=[round(float(v), 3) for v in np.clip(c, 0, 1)]))
                prev_bottom[k] = bottom
        top = Image.fromarray((np.clip(np.concatenate([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3:4]], -1), 0, 1) * 255)
                              .astype(np.uint8), "RGBA")
        base.alpha_composite(top)
        base.save(SEQ / f"{f:04d}.png", compress_level=3)
        if f % 10 == 0:
            print("board", f, flush=True)
    (SEQ / "drops.json").write_text(json.dumps(dict(drops=drops, drips=DRIPS), indent=1), encoding="utf-8")
    (SEQ / "typing.json").write_text(json.dumps(dict(
        first=BOARD_F0, last=MELT_F1, wake=BOARD_WAKE, type=[TYPE_F0, TYPE_F1], output=[OUT_F0, OUT_F1], melt=[MELT_F0, MELT_F1],
        keys=[dict(frame=round(TIMES[i], 2), char=CODE[i]) for i in KEYS],
        code=CODE, output_lines=OUTPUT), ensure_ascii=False, indent=1), encoding="utf-8")
    print("drops", len(drops), [d["frame"] for d in drops])


if __name__ == "__main__":
    for k in range(4):
        monitor_ui(k)
    poster_python()
    poster_web_ai()
    puddle()
    print("static done")
    if "--static-only" not in sys.argv:
        board_sequence()
