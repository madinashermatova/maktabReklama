"""Scene 7 textures (IT & programming room) → assets/textures/s07/ and blender/cache/s07/board/

    tools/py.sh tools/s07_textures.py [--static-only] [--frames A..B]

Text in scene 7 is a user decision (2026-12-09, CLAUDE.md exception): the smart-board code + output below, the
"</>" sign (3D text in the .blend), and the poster words "Python", "Web", "AI"; since the revision of 2026-12-10 (user)
also the two status chips "AI" and "Python" on the board. Nothing else carries words: the monitor UIs are abstract
coloured syntax bars, the AI interface is drawn shapes only, the clock has no numerals.

Static (assets/textures/s07/, committed):
  monitor_ui_0..3.png    dark code-editor UI with abstract coloured syntax lines (no words), 16:9
  poster_python.png      flat-vector terminal icon + "Python" (Montserrat Bold), 2:3, navy
  poster_web_ai.png      globe icon + "Web", node-network icon + "AI", 2:3, navy
  board_halo.png         soft glow spill around the board on the wall (RGBA)

Sequences (blender/cache/s07/board/, git-ignored; film frames):
  ####.png        BOARD_F0..SEQ_F1, RGB 1920×1080: the smart board as a glowing AI screen behind the code (glass gradient
                  navy edges → blue-cyan centre, grid + soft scanlines, a slow shimmer, cyan edge light, orb, neural-network
                  graph, waveform, thinking dots, chips, bars). No code: the code is the skin below.
  skin/####.png   BOARD_F0..SKIN_F1 (= MELT_F0), RGBA 4096×2304: the "code skin" (revision v3, user 2026-12-10) —
                  deep navy #0A1630 code + output panels with crisp syntax-coloured JetBrains Mono text (typed, the
                  output panel slides up). It sits on its own dense mesh in front of the glass; the .blend melts THAT
                  mesh (soften → slump and slide with folds and a rolling bulge → overflow in thick ropes and blobs).
  skin/skin_soft.png  the same final skin, softened (glyphs swollen, rounded and smeared downward) for the melt.
  melt.json       layout in metres + melt phases + the rope / wall-slide plan (shared with scene_07_it.py).
  typing.json     every typed character's frame (keyboard clicks, sound cues).
  assets/textures/s07/puddle_fragments.png  a few still-readable melted code fragments for the puddle surface.
  assets/textures/s07/circuit_traces.png    thin PCB traces for the acoustic panels of the front wall (cyan glow).
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "s07"
SEQ = ROOT / "blender" / "cache" / "s07" / "board"
SKIN = SEQ / "skin"
OUT.mkdir(parents=True, exist_ok=True)
SEQ.mkdir(parents=True, exist_ok=True)
FONT_MONO = ROOT / "assets" / "fonts" / "jetbrainsmono" / "JetBrainsMonoNL-Medium.ttf"  # SIL OFL 1.1
FONT_MONO_B = ROOT / "assets" / "fonts" / "jetbrainsmono" / "JetBrainsMonoNL-Bold.ttf"
FONT_SANS = ROOT / "assets" / "fonts" / "montserrat-var" / "Montserrat.ttf"  # SIL OFL 1.1
TIMELINE = json.loads((ROOT / "blender" / "timeline.json").read_text(encoding="utf-8"))
S07 = next(s for s in TIMELINE["scenes"] if s["id"] == "s07_it")
F0 = S07["from"]  # 1350
SEQ_F1 = S07["end"]  # 1604: the AI screen keeps living through the turn and the dive

# --------------------------------------------------------------------------- beats (film frames; local = f − F0)
BOARD_WAKE = F0 + 96  # 1446 gold edge glow (shader in the .blend)
BOARD_F0 = F0 + 98  # 1448 first frame of the board sequence: the AI screen boots
TYPE_F0 = F0 + 104  # first character
TYPE_F1 = F0 + 142  # last character typed by here
OUT_F0 = F0 + 145  # output panel slides up
OUT_F1 = F0 + 152  # … in place; "ting"
MELT_F0 = F0 + 156  # 1506 (revision v3: 4 more frames from the hold before the melt; the turn is unchanged)
SOFT_F1 = MELT_F0 + 10  # 1516  phase 1 soften ≈ 0.35 s
SLUMP_F1 = SOFT_F1 + 34  # 1550  phase 2 slump and slide ≈ 1.1 s (slow start: heavy)
MELT_F1 = SLUMP_F1 + 13  # 1563  phase 3 overflow and drop (the ropes start during the slump; the turn starts at 1560)
W, H = 1920, 1080

# Physical board (must match scene_07_it.py: BOARD_W 3.1 m, bezel lip 0.035 m, board bottom edge 1.0 m above the floor)
BOARD_W_M, LIP_M, BOARD_Z0_M = 3.1, 0.035, 1.0

NAVY = (11, 31, 75)  # #0B1F4B
CYAN = (125, 211, 252)  # #7DD3FC
GOLD = (255, 201, 60)  # #FFC93C
WHITE = (234, 242, 255)  # #EAF2FF names + punctuation
PUNCT = WHITE
MUTED = (91, 107, 140)  # line numbers: muted blue-grey
CYANf = np.array(CYAN, np.float32) / 255
GOLDf = np.array(GOLD, np.float32) / 255

BRAND = "ZIYO YOG’DUSI"  # CLAUDE.md → BRAND (U+2019), user decision 2026-12-09, confirmed 2026-12-10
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
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    exec(compile(CODE, "<board>", "exec"), _ns)  # noqa: S102 — our own constant, verifies the shown output
assert _buf.getvalue().splitlines() == OUTPUT, _buf.getvalue()
CHIPS = ("AI", "Python")  # status chips (user, 2026-12-10)


def font(path, size):
    return ImageFont.truetype(str(path), size)


def lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ssv(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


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


def board_halo():
    """Glow spill on the wall around the board: 1.9 × the board size, zero inside the board, soft falloff outside."""
    w, h = 1024, 576
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # board occupies the central 1/1.9 of the card
    bx, by = w / 1.9 / 2, h / 1.9 / 2
    dx = np.maximum(np.abs(xx - w / 2) - bx, 0)
    dy = np.maximum(np.abs(yy - h / 2) - by, 0)
    d = np.hypot(dx, dy) / (h * 0.22)
    a = np.exp(-d * 2.4) * (1 - ssv(0.85, 1.0, np.maximum(np.abs(xx - w / 2) / (w / 2), np.abs(yy - h / 2) / (h / 2))))
    rgb = np.ones((h, w, 3), np.float32) * np.array([0.42, 0.72, 1.0], np.float32)
    out = np.dstack([rgb, a])
    Image.fromarray((out * 255).clip(0, 255).astype(np.uint8), "RGBA").save(OUT / "board_halo.png")



def premul_arrays(img: Image.Image):
    a = np.asarray(img).astype(np.float32) / 255
    return a[..., 3].copy(), a[..., :3] * a[..., 3:4]


# --------------------------------------------------------------------------- layout of the board (coordinates on the 1920-wide board canvas)
# Revision v3 (user, 2026-12-10): larger, crisper code (each code line ≥ 3.5 % of the 1080p frame height), a deep navy
# #0A1630 panel behind the text, syntax colours keywords gold / strings cyan / names + punctuation near-white /
# line numbers muted blue-grey. The code + output panels are no longer painted into the board: they are a separate
# 4096 px "code skin" texture on its own mesh in front of the glass (it melts in 3D, scene_07_it.py).
FS = 62  # code font size (px on the 1920-wide board) → line pitch 92 px ≈ 3.7 % of the frame height at 1080p
LH = 92
X0, Y0 = 128, 110  # code origin (after the gutter)
OFS = 58  # output font size
OLH = 82
CODE_PANEL = (52, 60, 1340, 568)
OUT_TOP = 600  # output panel top when in place
OUT_PANEL_BOTTOM = 1010
PANEL_RGB = (10, 22, 48)  # #0A1630
PANEL_RIM = (38, 74, 128)
SW, SH = 4096, 2304  # code-skin texture (the whole board, 16:9)
S = SW / W


def schedule():
    """Frame (float) each character of CODE appears; auto-indent appears with the newline. Seeded human rhythm."""
    r = random.Random(71)
    chars = [(i, c) for i, c in enumerate(CODE)]
    auto = set()
    line_start = 0
    for li, line in enumerate(CODE.split("\n")):
        for j, c in enumerate(line):
            if c == " " and line[:j + 1].strip() == "":
                auto.add(line_start + j)
        line_start += len(line) + 1
    keys = [i for i, c in chars if i not in auto]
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
_fm = font(FONT_MONO, round(FS * S))
assert X0 * S + max(len(l) for l in CODE.split("\n")) * _fm.getlength("M") <= (CODE_PANEL[2] - 24) * S, "code line too long"


def text_layer(f, cursor=True):
    """RGBA (4096 px) of the code at frame f (line numbers in the gutter, blinking cursor)."""
    im = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fm = _fm
    adv = fm.getlength("M")
    ln_font = font(FONT_MONO, round(36 * S))
    idx = 0
    last = None
    for li, line in enumerate(CODE_TOKENS):
        y = (Y0 + li * LH) * S
        line_vis = any(TIMES.get(idx + j, 1e9) <= f for j in range(max(1, sum(len(t) for t, _ in line)))) or (li == 0) or \
            TIMES.get(idx - 1, 1e9) <= f
        if line_vis and f >= TYPE_F0 - 1:
            num = str(li + 1)
            d.text((104 * S - ln_font.getlength(num), y + 14 * S), num, font=ln_font, fill=MUTED + (255,))
        col = 0
        for tok, colr in line:
            for c in tok:
                if TIMES[idx] <= f:
                    d.text((X0 * S + col * adv, y), c, font=fm, fill=colr + (255,))
                    last = (li, col + 1)
                idx += 1
                col += 1
        if li == 0 and last is None:
            last = (0, 0)
        if idx < len(CODE) and TIMES[idx] <= f:  # the newline itself
            last = (li + 1, 0)
        idx += 1
    if cursor and last is not None and f >= TYPE_F0 - 3:
        typing = TYPE_F0 <= f <= TYPE_F1 + 2
        on = typing or (int(f) // 8) % 2 == 0
        if on:
            li, col = last
            x = X0 * S + col * adv
            y = (Y0 + li * LH) * S
            d.rectangle((x + 2 * S, y + 8 * S, x + 8 * S, y + 74 * S), fill=WHITE + (255,))
    return im


def out_top(f):
    if f < OUT_F0:
        return None
    u = ss((f - OUT_F0) / (OUT_F1 - OUT_F0))
    return int(H + (OUT_TOP - H) * (1 - (1 - u) ** 3))


def output_text(f):
    tx = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    top = out_top(f)
    if top is None:
        return tx
    dt = ImageDraw.Draw(tx)
    dt.text((84 * S, (top + 26) * S), ">", font=font(FONT_MONO_B, round(44 * S)), fill=GOLD + (255,))  # prompt glyph (no words)
    fo = font(FONT_MONO, round(OFS * S))
    for k, line in enumerate(OUTPUT):
        if f >= OUT_F0 + 3 + 2 * k:
            y = (top + 92 + k * OLH) * S
            head, tick = line[:-1], line[-1]
            dt.text((X0 * S, y), head, font=fo, fill=WHITE + (255,))
            dt.text((X0 * S + fo.getlength(head), y), tick, font=fo, fill=CYAN + (255,))
    return tx


def panels(f):
    """Panel coverage (L, 4096 px): the code panel fades in with the boot, the output panel slides up from below."""
    k = f - BOARD_F0
    a = ss((k - 3) / 5.0)
    im = Image.new("L", (SW, SH), 0)
    d = ImageDraw.Draw(im)
    if a > 0:
        d.rounded_rectangle(tuple(v * S for v in CODE_PANEL), 26 * S, fill=int(255 * a))
    top = out_top(f)
    if top is not None:
        d.rounded_rectangle((CODE_PANEL[0] * S, top * S, CODE_PANEL[2] * S, max(top + 10, OUT_PANEL_BOTTOM) * S), 26 * S, fill=255)
    return np.asarray(im).astype(np.float32) / 255, top


def skin_rgba(f, cursor=True, soft=False):
    """The code skin: deep navy panels + crisp syntax-coloured text (straight alpha, RGBA float, 4096 × 2304)."""
    pa, top = panels(f)
    txt = text_layer(f, cursor=cursor)
    txt.alpha_composite(output_text(f))
    ta, tc = premul_arrays(txt)
    if soft:  # softened butter: glyphs swell (dilate), round off and smear downward a little
        ta = maximum_filter(ta, size=5)
        tc = np.stack([maximum_filter(tc[..., i], size=5) for i in range(3)], -1)
        ta = gaussian_filter(ta, (9, 4))
        tc = np.stack([gaussian_filter(tc[..., i], (9, 4)) for i in range(3)], -1)
        pa = gaussian_filter(pa, 5)
    ta = np.minimum(ta, 1.0) * (pa > 0.02)
    # rim: a slightly lighter navy edge line, lit from above (gives the panel a body)
    inner = gaussian_filter(pa, 3 * S)
    rim = np.clip(pa - inner, 0, 1) * 2.2
    base = np.array(PANEL_RGB, np.float32) / 255
    col = base[None, None, :] * (1 - rim[..., None]) + (np.array(PANEL_RIM, np.float32) / 255)[None, None, :] * rim[..., None]
    tstraight = tc / np.maximum(ta[..., None], 1e-4)
    col = col * (1 - ta[..., None]) + np.clip(tstraight, 0, 1) * ta[..., None]
    return np.dstack([col, pa])


def save_rgba(arr, path):
    Image.fromarray((arr * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA").save(path, compress_level=4)


# --------------------------------------------------------------------------- the AI screen (background + interface)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
_dx = (XX - W * 0.47) / (W * 0.60)
_dy = (YY - H * 0.46) / (H * 0.74)
R_GLASS = np.clip(np.hypot(_dx, _dy) / 1.28, 0, 1) ** 1.15
_grid = np.zeros((H, W), np.float32)
_grid[:, (np.arange(W) % 64) < 2] = 1
_grid[(np.arange(H) % 64) < 2, :] = 1
GRID = gaussian_filter(_grid, 0.7)
_edge = np.zeros((H, W), np.float32)
_e = 10
_edge[_e:_e + 3, _e:W - _e] = 1
_edge[H - _e - 3:H - _e, _e:W - _e] = 1
_edge[_e:H - _e, _e:_e + 3] = 1
_edge[_e:H - _e, W - _e - 3:W - _e] = 1
EDGE = np.clip(_edge + gaussian_filter(_edge, 9) * 6.0, 0, 1.6)
C_CENTRE = np.array([0.22, 0.54, 0.80], np.float32)
C_EDGE = np.array([0.020, 0.060, 0.170], np.float32)


def rr_mask(box, radius):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).rounded_rectangle(box, radius, fill=255)
    return np.asarray(im).astype(np.float32) / 255


CODE_MASK = gaussian_filter(rr_mask(CODE_PANEL, 26), 0.8)
_cp_edge = rr_mask(CODE_PANEL, 26) - rr_mask((CODE_PANEL[0] + 2, CODE_PANEL[1] + 2, CODE_PANEL[2] - 2, CODE_PANEL[3] - 2), 24)


def glass_bg(f):
    """The glass: deep navy edges → blue-cyan centre, grid + soft scanlines, a slow shimmer, cyan edge light."""
    k = f - BOARD_F0
    t = R_GLASS[..., None]
    col = C_CENTRE * (1 - t) + C_EDGE * t
    col = col * (1 + 0.035 * math.sin(2 * math.pi * k / 75))  # slow breathing of the inner glow
    col = col + GRID[..., None] * np.array([0.045, 0.10, 0.15], np.float32) * (1 - 0.55 * t)
    scan = 1 - 0.03 * (0.5 + 0.5 * np.sin(2 * math.pi * (YY + 0.7 * k) / 12.0))
    col = col * scan[..., None]
    s = XX * 0.82 + YY * 0.57
    c = -450 + (k * 15.0) % 3300  # the shimmer crosses the glass in ≈ 7 s
    band = np.exp(-0.5 * ((s - c) / 130.0) ** 2)
    col = col + band[..., None] * np.array([0.09, 0.15, 0.19], np.float32)
    col = col + EDGE[..., None] * CYANf * 0.55
    return col


def frost(col, mask, strength):
    """Frosted glass panel: blurred, darkened, cool tint, light rim."""
    sm = np.stack([gaussian_filter(col[..., i], 22) for i in range(3)], -1)
    fr = sm * 0.48 + np.array([0.020, 0.050, 0.120], np.float32)
    m = (mask * strength)[..., None]
    return col * (1 - m) + fr * m


def draw_ai_interface(f, appear):
    """RGBA (premultiplied float) of the AI interface in the right column; drawn shapes only + the two chips."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = f - BOARD_F0
    if appear <= 0:
        return np.zeros((H, W, 4), np.float32)
    d = ImageDraw.Draw(im, "RGBA")

    def A(x, stagger=0.0):
        return int(255 * x * clamp01((appear - stagger) / (1 - stagger + 1e-6)))

    # orb (top right): pulsing core + an expanding ring every 1.2 s
    ox, oy, orr = 1790, 136, 40
    ph = (k % 36) / 36.0
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * k / 36)
    rr = orr * (1 + 0.08 * pulse)
    for j in range(14, 0, -1):
        q = j / 14
        rad = rr * (0.25 + 1.6 * q)
        c = lerp(WHITE, CYAN, min(1, q * 1.4))
        d.ellipse((ox - rad, oy - rad, ox + rad, oy + rad), fill=c + (A((1 - q) ** 1.6 * (0.55 + 0.35 * pulse)),))
    ring = orr * (1.1 + 1.5 * ph)
    d.ellipse((ox - ring, oy - ring, ox + ring, oy + ring), outline=CYAN + (A(0.7 * (1 - ph) ** 1.5),), width=3)
    d.ellipse((ox - orr * 1.05, oy - orr * 1.05, ox + orr * 1.05, oy + orr * 1.05), outline=CYAN + (A(0.65),), width=2)

    # neural-network graph: 4 layers, the signal runs left → right and lights the edges it passes
    layers = [(1400, (300, 380, 460, 540)), (1530, (260, 340, 420, 500, 580)), (1660, (300, 380, 460, 540)), (1790, (380, 460))]
    front = ((k * 0.045) % 1.5) - 0.2  # 0 … 1 across the layers, ≈ 1.1 s per pass
    er = random.Random(1000 + int(k * 0.045 / 1.5))
    lit_edges = []
    for li in range(3):
        xa, ya = layers[li]
        xb, yb = layers[li + 1]
        for y1 in ya:
            for y2 in yb:
                lit = er.random() < 0.45
                xm = (li + 0.5) / 3
                g = math.exp(-((xm - front) / 0.12) ** 2) if lit else 0.0
                d.line((xa, y1, xb, y2), fill=CYAN + (A(0.22, 0.3),), width=2)
                if g > 0.02:
                    lit_edges.append((xa, y1, xb, y2, g))
    for xa, y1, xb, y2, g in lit_edges:
        d.line((xa, y1, xb, y2), fill=lerp(CYAN, GOLD, 0.5) + (A(min(1, g)),), width=3)
    for li, (x, ys) in enumerate(layers):
        g = math.exp(-((li / 3 - front) / 0.1) ** 2)
        for y in ys:
            d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=lerp((16, 40, 84), CYAN, g) + (A(1.0, 0.4),),
                      outline=CYAN + (A(0.9, 0.4),), width=3)

    # waveform ("listening/thinking") + three thinking dots
    pts = []
    env = 0.55 + 0.45 * math.sin(2 * math.pi * k / 50)
    for x in range(1380, 1872, 4):
        u = (x - 1380) / 492
        taper = math.sin(math.pi * u)
        y = 668 + taper * env * (22 * math.sin(u * 19 + k * 0.42) + 11 * math.sin(u * 41 - k * 0.27) + 6 * math.sin(u * 73 + k * 0.9))
        pts.append((x, y))
    d.line(pts, fill=CYAN + (A(0.95, 0.5),), width=4, joint="curve")
    for j in range(3):
        g = 0.35 + 0.65 * max(0.0, math.sin(2 * math.pi * (k / 24 - j * 0.18))) ** 2
        x = 1588 + j * 40
        d.ellipse((x - 9, 742 - 9, x + 9, 742 + 9), fill=lerp(MUTED, WHITE, g) + (A(1.0, 0.55),))

    # status chips (user 2026-12-10): "AI" (gold) and "Python" (cyan)
    fc = font(FONT_MONO_B, 36)
    x = 1392
    for txt, colr in zip(CHIPS, (GOLD, CYAN)):
        tw = fc.getlength(txt)
        box = (x, 812, x + tw + 74, 868)
        d.rounded_rectangle(box, 28, fill=(14, 32, 70, A(0.85, 0.6)), outline=colr + (A(1.0, 0.6),), width=3)
        dot = 0.5 + 0.5 * math.sin(2 * math.pi * k / 30 + (0 if txt == "AI" else 1.7))
        d.ellipse((x + 20, 832, x + 36, 848), fill=lerp(colr, WHITE, 0.3 * dot) + (A(0.6 + 0.4 * dot, 0.6),))
        d.text((x + 48, 818), txt, font=fc, fill=colr + (A(1.0, 0.6),))
        x = box[2] + 22

    # three abstract confidence bars (no words)
    for j, (base, sp) in enumerate(((0.82, 0.9), (0.64, 1.3), (0.9, 0.7))):
        y = 912 + j * 30
        fill = base * (0.9 + 0.1 * math.sin(k * 0.08 * sp + j))
        d.rounded_rectangle((1392, y, 1860, y + 10), 5, fill=(30, 56, 104, A(0.9, 0.7)))
        d.rounded_rectangle((1392, y, 1392 + 468 * fill * clamp01((appear - 0.7) / 0.3), y + 10), 5,
                            fill=(GOLD if j == 1 else CYAN) + (A(0.95, 0.7),))
    a = np.asarray(im).astype(np.float32) / 255
    return np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], -1)



# --------------------------------------------------------------------------- the melt plan (revision v3, 2026-12-10): shared with scene_07_it.py
# The code skin itself melts in 3D (a dense mesh in front of the glass, deformed per frame and baked to a point cache
# by the .blend build): soften → slump and slide (folds, a rolling bulge at the lower edge) → overflow: a few THICK
# ropes from the bulge, heavy blobs, some of the mass sliding down the wall, a thick creamy puddle on the floor.
# x = metres from the board's left edge; frames are film frames.
ROPES = [dict(x=0.42, t0=1536, blobs=2, w=0.050), dict(x=0.94, t0=1540, blobs=1, w=0.044),
         dict(x=1.42, t0=1534, blobs=2, w=0.056), dict(x=1.93, t0=1542, blobs=1, w=0.046)]
WALL_SLIDES = [dict(x=0.68, t0=1539, w=0.075), dict(x=1.68, t0=1544, w=0.065)]


def puddle_fragments():
    """Still-readable melted code fragments for the puddle tops (floor texture, 2048×512 over 3.3 m × 0.8 m from
    0.1 m left of the board; image top = the wall side). v3 fix (user 2026-12-10): the fragments face the camera — they are
    drawn upright in screen space at the camera of frame 1561 (blender/cache/s07/board/cam_puddle.json, exported from the
    built scene) and back-projected onto the pool tops, so from the lens they read like flat upright type, not smeared."""
    import json
    w, h = 2048, 512
    X0F, Y0F = 2.95 - 0.1, 8.96 - 0.8  # floor origin of the texture (bx0 − 0.1, WALL_Y − 0.8)
    cam = json.loads((ROOT / "blender/cache/s07/board/cam_puddle.json").read_text())
    M = np.array(cam["mw"])
    Minv = np.linalg.inv(M)
    RW, RH = cam["res"]
    fpx = cam["lens"] / cam["sw"] * RW
    ZTOP = 0.03  # top of the pool (m)

    def proj(xw, yw):
        pc = Minv @ np.stack([xw, yw, np.full_like(xw, ZTOP), np.ones_like(xw)])
        return RW / 2 + pc[0] / -pc[2] * fpx, RH / 2 - pc[1] / -pc[2] * fpx

    screen = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
    pools = [(3.379, 8.801, "AI", GOLD), (4.37, 8.805, "fan", WHITE), (3.894, 8.80, "Web", CYAN), (4.87, 8.799, "✓", CYAN)]
    r = random.Random(4242)
    for (px, py, txt, colr) in pools:
        cx, cy = proj(np.array([px]), np.array([py - 0.03]))
        lx, _ = proj(np.array([px - 0.13]), np.array([py - 0.02]))
        rx, _ = proj(np.array([px + 0.13]), np.array([py - 0.02]))
        width = float(rx[0] - lx[0]) * 0.92  # the fragment spans ≤ 24 cm of the pool …
        _, ty = proj(np.array([px]), np.array([py - 0.13]))
        _, by = proj(np.array([px]), np.array([py + 0.07]))
        height = abs(float(ty[0] - by[0]))  # … and ≤ 20 cm of its depth (seen from the lens)
        size = 8
        while size < 200:
            bb_ = font(FONT_MONO_B, size + 1).getbbox(txt)
            if bb_[2] - bb_[0] > width or bb_[3] - bb_[1] > height:
                break
            size += 1
        fnt = font(FONT_MONO_B, size)
        bb = fnt.getbbox(txt)
        layer = Image.new("RGBA", (bb[2] + 16, bb[3] + 16), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((8, 8), txt, font=fnt, fill=colr + (250,))
        arr = np.asarray(layer).astype(np.float32)
        hh, ww = arr.shape[:2]
        yy_, xx_ = np.mgrid[0:hh, 0:ww].astype(np.float32)
        sag = 0.06 * hh * np.sin(xx_ / (0.35 * hh) + r.uniform(0, 6)) * (yy_ / hh) ** 2  # melted: lower parts sag a little
        arr = np.stack([map_coordinates(arr[..., i], [yy_ - sag, xx_], order=1) for i in range(4)], -1)
        layer = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA").rotate(r.uniform(-5, 5), resample=Image.BICUBIC, expand=True)
        screen.alpha_composite(layer, (int(cx[0] - layer.width / 2), int(cy[0] - layer.height / 2)))
    sc = np.asarray(screen).astype(np.float32)
    # back-project: every floor texel looks up the screen image where the camera sees it
    jj, ii = np.mgrid[0:h, 0:w].astype(np.float64)
    xw = X0F + (ii + 0.5) / w * 3.3
    yw = Y0F + 0.8 - (jj + 0.5) / h * 0.8
    sx, sy = proj(xw.ravel(), yw.ravel())
    out = np.stack([map_coordinates(sc[..., c], [sy - 0.5, sx - 0.5], order=1, cval=0) for c in range(4)], -1).reshape(h, w, 4)
    out[..., 3] = gaussian_filter(out[..., 3], 0.6)
    Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA").save(OUT / "puddle_fragments.png")


def circuit_traces():
    """Thin PCB-style traces for the acoustic panels of the front wall (9 m × 3.2 m → 4096 × 1456, L = trace).
    Orthogonal runs with 45° bends, pads and vias; kept off the board, its halo, the posters and the clock."""
    w, h = 4096, 1456
    ppm = w / 9.0
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    r = random.Random(2026)
    keep_out = [(2.55, 0.75, 6.45, 3.0), (6.75, 1.2, 8.7, 2.3), (1.2, 2.05, 1.75, 2.55), (6.7, 2.25, 7.7, 2.85)]  # m: board+halo, posters, clock, sign

    def free(xm, zm):
        return 0.1 < xm < 8.9 and 0.2 < zm < 3.0 and not any(a <= xm <= c and b <= zm <= e for a, b, c, e in keep_out)

    def P(xm, zm):
        return (xm * ppm, h - zm * ppm)

    # parallel "bus" runs (2–4 traces, 3 cm apart), orthogonal with 45° chamfered corners, pads at both ends
    TURN = {(1, 0): (0, 1), (0, 1): (1, 0), (-1, 0): (0, -1), (0, -1): (-1, 0)}  # chamfer direction keeps the offsets parallel
    regions = [(0.2, 0.3, 2.4, 1.95, 9), (6.6, 0.3, 8.8, 1.1, 5), (0.2, 2.62, 2.4, 2.95, 2), (6.5, 2.92, 8.8, 2.98, 0)]
    for (xa, za, xb, zb, nb_) in regions:
        made, tries = 0, 0
        while made < nb_ and tries < 400:
            tries += 1
            x, z = r.uniform(xa, xb), r.uniform(za, zb)
            dirn = r.choice([(1, 0), (0, 1), (-1, 0), (0, -1)])
            pts = [(x, z)]
            for seg in range(r.randint(2, 4)):
                ln = r.uniform(0.18, 0.55)
                x, z = x + dirn[0] * ln, z + dirn[1] * ln
                pts.append((x, z))
                if seg < 3 and r.random() < 0.7:
                    d2 = TURN[dirn] if r.random() < 0.5 else tuple(-v for v in TURN[tuple(-v for v in dirn)])
                    c = 0.06
                    x, z = x + (dirn[0] + d2[0]) * c, z + (dirn[1] + d2[1]) * c
                    pts.append((x, z))
                    dirn = d2
            n_l, sp = r.randint(2, 4), 0.03
            lines = [[(px + k * sp, pz - k * sp) for px, pz in pts] for k in range(n_l)]
            ok = all(free(px + t * (qx - px), pz + t * (qz - pz)) and xa - 0.3 < px < xb + 0.3
                     for ln_ in lines for (px, pz), (qx, qz) in zip(ln_, ln_[1:]) for t in (0, 0.25, 0.5, 0.75, 1))
            if not ok:
                continue
            made += 1
            for ln_ in lines:
                d.line([P(*q) for q in ln_], fill=255, width=3, joint="curve")
                for q in (ln_[0], ln_[-1]):
                    cx, cy = P(*q)
                    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline=255, width=3)
    arr = gaussian_filter(np.asarray(im).astype(np.float32) / 255, 0.6)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "L").save(OUT / "circuit_traces.png")


# --------------------------------------------------------------------------- the board sequence
def compose_board(f):
    """The AI screen behind the code skin (1920 × 1080): glass, boot, interface. No code (that is the skin)."""
    k = f - BOARD_F0
    col = glass_bg(f)
    rad = 1.9 * ss(k / 9.0)  # boot: the glow opens from the centre
    boot = ssv(rad, rad - 0.35, np.hypot(_dx, _dy)) if rad < 1.9 else 1.0
    col = col * (np.asarray(boot, np.float32)[..., None] if not np.isscalar(boot) else boot)
    ui = draw_ai_interface(f, clamp01((k - 6) / 10.0))
    ui_glow = np.stack([gaussian_filter(ui[..., i], 6) for i in range(3)], -1)
    col = col * (1 - ui[..., 3:4]) + ui[..., :3] + ui_glow * 0.55
    return np.clip(col, 0, 1)


SKIN_F1 = MELT_F0  # the skin texture is frozen from here (the mesh carries the motion)


def board_sequence(frames=None, skin=True):
    SKIN.mkdir(parents=True, exist_ok=True)
    m_per_px = BOARD_W_M / W
    layout = dict(board_w_m=BOARD_W_M, board_h_m=BOARD_W_M * 9 / 16, board_z0_m=BOARD_Z0_M, lip_m=LIP_M,
                  code_panel_m=[round(v * m_per_px, 4) for v in CODE_PANEL], out_panel_bottom_m=round(OUT_PANEL_BOTTOM * m_per_px, 4),
                  skin_px=[SW, SH])
    (SEQ / "melt.json").write_text(json.dumps(dict(
        layout=layout, phases=dict(soften=[MELT_F0, SOFT_F1], slump=[SOFT_F1, SLUMP_F1], overflow=[SLUMP_F1, MELT_F1]),
        ropes=ROPES, wall_slides=WALL_SLIDES), indent=1), encoding="utf-8")
    (SEQ / "typing.json").write_text(json.dumps(dict(
        first=BOARD_F0, last=SEQ_F1, skin_last=SKIN_F1, wake=BOARD_WAKE, type=[TYPE_F0, TYPE_F1], output=[OUT_F0, OUT_F1],
        melt=[MELT_F0, MELT_F1], melt_phases=dict(soften=[MELT_F0, SOFT_F1], slump=[SOFT_F1, SLUMP_F1], overflow=[SLUMP_F1, MELT_F1]),
        keys=[dict(frame=round(TIMES[i], 2), char=CODE[i]) for i in KEYS],
        code=CODE, output_lines=OUTPUT, chips=list(CHIPS)), ensure_ascii=False, indent=1), encoding="utf-8")
    puddle_fragments()
    if skin:
        save_rgba(skin_rgba(SKIN_F1, cursor=False, soft=True), SKIN / "skin_soft.png")
    for f in (frames or range(BOARD_F0, SEQ_F1 + 1)):
        col = compose_board(f)
        Image.fromarray((col * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGB").save(SEQ / f"{f:04d}.png", compress_level=3)
        if skin and f <= SKIN_F1:
            save_rgba(skin_rgba(f, cursor=f < MELT_F0), SKIN / f"{f:04d}.png")
        if f % 10 == 0:
            print("board", f, flush=True)


if __name__ == "__main__":
    fr = None
    if "--frames" in sys.argv:
        spec = sys.argv[sys.argv.index("--frames") + 1]  # "A..B" or "A,B,C"
        if ".." in spec:
            a_, b_ = spec.split("..")
            fr = list(range(int(a_), int(b_) + 1))
        else:
            fr = [int(v) for v in spec.split(",")]
    if fr is None:
        for k in range(4):
            monitor_ui(k)
        poster_python()
        poster_web_ai()
        board_halo()
        circuit_traces()
        print("static done")
    if "--static-only" not in sys.argv:
        board_sequence(fr)
