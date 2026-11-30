"""Scene 4 textures (no readable text anywhere) → assets/textures/s04/

    tools/py.sh tools/s04_textures.py

  flag_uk.png, flag_us.png, flag_ca.png, flag_au.png   national flags for the bunting (official proportions drawn
                                                       into a 2:1 canvas — UK, Canada, Australia are 1:2; the US
                                                       flag 10:19 is drawn at its own ratio, centred, white margin 0)
  poster_bigben.png, poster_bus.png, poster_liberty.png  generic flat illustrations of iconic places (silhouettes,
                                                       no lettering, no brands)
  page_atlas.png                                       4 × 2 printed-page layouts: grey word-dash lines (unreadable,
                                                       no glyphs) plus pictures, maps, diagrams; slightly off-white
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "s04"
OUT.mkdir(parents=True, exist_ok=True)
SS = 2  # supersampling

# --------------------------------------------------------------------------- flags


def star_pts(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = r_out if k % 2 == 0 else r_in
        a = rot + k * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def union_jack(w, h):
    """Union Flag at 1:2 (60 × 30 units): St Andrew's saltire with the counterchanged St Patrick's, St George's cross."""
    BLUE, RED, WHITE = (1, 33, 105), (200, 16, 46), (255, 255, 255)
    im = Image.new("RGB", (w, h), BLUE)
    d = ImageDraw.Draw(im)
    u = w / 60.0

    def P(x, y):
        return (x * u, y * u)

    # white saltire (6 units wide)
    for (x0, y0, x1, y1) in ((0, 0, 60, 30), (0, 30, 60, 0)):
        d.line([P(x0, y0), P(x1, y1)], fill=WHITE, width=int(6 * u))
    # red saltire (2 units), counterchanged (pinwheel): on every arm from the centre to a corner the red band lies
    # on the counter-clockwise side, adjacent to the diagonal (broad white 3 | red 2 | narrow white 1)
    cxy = (30.0, 15.0)
    for corner in ((0, 0), (60, 0), (60, 30), (0, 30)):
        ax, ay = corner[0] - cxy[0], corner[1] - cxy[1]
        L = math.hypot(ax, ay)
        mx, my = ay / L, -ax / L  # counter-clockwise side (screen coordinates, y down)
        poly = [cxy, corner, (corner[0] + 2 * mx, corner[1] + 2 * my), (cxy[0] + 2 * mx, cxy[1] + 2 * my)]
        d.polygon([P(*q) for q in poly], fill=RED)
    # white cross 10 units, red cross 6 units
    d.rectangle([P(25, 0), P(35, 30)], fill=WHITE)
    d.rectangle([P(0, 10), P(60, 20)], fill=WHITE)
    d.rectangle([P(27, 0), P(33, 30)], fill=RED)
    d.rectangle([P(0, 12), P(60, 18)], fill=RED)
    return im


def flag_uk(w, h):
    return union_jack(w, h)


def flag_us(w, h):
    """US flag, 10:19, 13 stripes, canton 7 stripes high × 0.76 h wide, 50 stars in 9 rows (6/5)."""
    RED, WHITE, BLUE = (178, 34, 52), (255, 255, 255), (60, 59, 110)
    fh = h
    fw = int(round(h * 1.9))
    im = Image.new("RGB", (fw, fh), WHITE)
    d = ImageDraw.Draw(im)
    sh = fh / 13
    for k in range(13):
        if k % 2 == 0:
            d.rectangle([0, k * sh, fw, (k + 1) * sh], fill=RED)
    cw, ch = 0.76 * fh, 7 * sh
    d.rectangle([0, 0, cw, ch], fill=BLUE)
    E, F, G, H = 0.054 * fh, 0.054 * fh, 0.063 * fh, 0.063 * fh
    K = 0.0616 * fh / 2
    for row in range(9):
        n = 6 if row % 2 == 0 else 5
        for col in range(n):
            x = G + (2 * col + (0 if row % 2 == 0 else 1)) * H
            y = E + row * F
            d.polygon(star_pts(x, y, K, K * 0.382), fill=WHITE)
    canvas = Image.new("RGB", (w, h), WHITE)
    im = im.resize((w, h), Image.LANCZOS) if abs(fw - w) > 2 else im
    canvas.paste(im, (0, 0))
    return canvas


def maple_leaf(cx, cy, s):
    """Canadian maple leaf (11 points), unit outline (approximation of the official geometry), scaled by s."""
    pts = [
        (0.0, -0.500), (0.060, -0.390), (0.140, -0.420), (0.115, -0.170), (0.240, -0.300), (0.270, -0.235),
        (0.395, -0.260), (0.355, -0.135), (0.415, -0.105), (0.225, 0.050), (0.255, 0.130), (0.030, 0.105),
        (0.035, 0.330), (-0.035, 0.330), (-0.030, 0.105), (-0.255, 0.130), (-0.225, 0.050), (-0.415, -0.105),
        (-0.355, -0.135), (-0.395, -0.260), (-0.270, -0.235), (-0.240, -0.300), (-0.115, -0.170), (-0.140, -0.420),
        (-0.060, -0.390),
    ]
    return [(cx + x * s, cy + y * s) for x, y in pts]


def flag_ca(w, h):
    RED, WHITE = (216, 6, 33), (255, 255, 255)
    im = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w / 4, h], fill=RED)
    d.rectangle([3 * w / 4, 0, w, h], fill=RED)
    d.polygon(maple_leaf(w / 2, h * 0.53, h * 0.95), fill=RED)
    return im


def flag_au(w, h):
    """Australian flag 1:2: Union Flag canton, Commonwealth Star (7 points), Southern Cross (4 × 7-point, 1 × 5-point)."""
    BLUE, WHITE = (1, 33, 105), (255, 255, 255)
    im = Image.new("RGB", (w, h), BLUE)
    im.paste(union_jack(w // 2, h // 2), (0, 0))
    d = ImageDraw.Draw(im)
    d.polygon(star_pts(w / 4, h * 0.75, h * 3 / 20, h * 3 / 20 * 0.4495, n=7), fill=WHITE)
    # Southern Cross positions (fractions of the fly half width/height measured from the fly half's top-left)
    sc = [(0.75, 0.8333, 1 / 14), (0.6, 0.4083, 1 / 14), (0.75, 0.1667, 1 / 14), (0.8833, 0.3708, 1 / 14)]
    for fx, fy, d_ in sc:
        d.polygon(star_pts(fx * w, fy * h, d_ * h, d_ * h * 0.4495, n=7), fill=WHITE)
    d.polygon(star_pts(0.8167 * w, 0.5167 * h, h / 24, h / 24 * 0.382, n=5), fill=WHITE)
    return im


def save_flag(fn, name):
    w, h = 1200 * SS, 600 * SS
    im = fn(w, h).resize((w // SS, h // SS), Image.LANCZOS)
    im.save(OUT / f"flag_{name}.png")


# --------------------------------------------------------------------------- posters (generic silhouettes, no text)


def poster_base(w, h, top, bottom):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return im, d


def poster_bigben(w, h):
    im, d = poster_base(w, h, (250, 206, 150), (236, 130, 92))  # warm sunset sky
    d.ellipse([w * 0.62, h * 0.18, w * 0.86, h * 0.18 + w * 0.24], fill=(255, 236, 196))  # sun
    ink = (52, 46, 64)
    cx = w * 0.42
    tw = w * 0.16
    # shaft
    d.rectangle([cx - tw / 2, h * 0.36, cx + tw / 2, h * 0.92], fill=ink)
    for k in range(9):  # vertical panel lines
        x = cx - tw / 2 + tw * (k + 0.5) / 9
        d.line([(x, h * 0.48), (x, h * 0.9)], fill=(70, 64, 84), width=max(1, int(w * 0.004)))
    # clock stage
    d.rectangle([cx - tw * 0.62, h * 0.27, cx + tw * 0.62, h * 0.38], fill=ink)
    d.ellipse([cx - tw * 0.42, h * 0.285, cx + tw * 0.42, h * 0.285 + tw * 0.84], fill=(250, 238, 205))
    c0 = (cx, h * 0.285 + tw * 0.42)
    d.line([c0, (c0[0], c0[1] - tw * 0.3)], fill=ink, width=max(2, int(w * 0.008)))
    d.line([c0, (c0[0] + tw * 0.22, c0[1] + tw * 0.06)], fill=ink, width=max(2, int(w * 0.008)))
    # belfry + spire
    d.rectangle([cx - tw * 0.5, h * 0.21, cx + tw * 0.5, h * 0.27], fill=ink)
    d.polygon([(cx - tw * 0.55, h * 0.21), (cx + tw * 0.55, h * 0.21), (cx, h * 0.07)], fill=ink)
    d.line([(cx, h * 0.07), (cx, h * 0.035)], fill=ink, width=max(2, int(w * 0.006)))
    # parliament roofline + river
    base = h * 0.80
    x = 0
    rnd = random.Random(3)
    while x < w:
        ww = rnd.uniform(0.04, 0.09) * w
        hh = rnd.uniform(0.05, 0.11) * h
        d.rectangle([x, base - hh, x + ww, h * 0.92], fill=(78, 66, 86))
        d.polygon([(x, base - hh), (x + ww / 2, base - hh - 0.04 * h), (x + ww, base - hh)], fill=(78, 66, 86))
        x += ww
    d.rectangle([cx - tw / 2, h * 0.36, cx + tw / 2, h * 0.92], fill=ink)
    d.rectangle([0, h * 0.9, w, h], fill=(64, 92, 128))
    for k in range(14):
        y = h * (0.915 + 0.006 * k)
        d.line([(w * rnd.uniform(0, 0.5), y), (w * rnd.uniform(0.5, 1), y)], fill=(236, 168, 120), width=1)
    return im


def poster_bus(w, h):
    im, d = poster_base(w, h, (178, 216, 232), (226, 238, 240))  # pale sky
    rnd = random.Random(5)
    for k in range(7):  # terraced houses behind
        x0 = k * w / 7
        col = rnd.choice([(214, 196, 170), (196, 172, 150), (226, 214, 196)])
        top = h * rnd.uniform(0.18, 0.28)
        d.rectangle([x0, top, x0 + w / 7, h * 0.72], fill=col)
        for r in range(3):
            for c in range(2):
                wx = x0 + w / 7 * (0.2 + 0.4 * c)
                wy = top + h * (0.06 + 0.13 * r)
                d.rectangle([wx, wy, wx + w / 7 * 0.22, wy + h * 0.07], fill=(120, 140, 160))
    d.rectangle([0, h * 0.72, w, h], fill=(120, 120, 124))  # road
    d.rectangle([0, h * 0.70, w, h * 0.72], fill=(190, 186, 180))  # kerb
    RED, DARK, WIN = (196, 30, 36), (40, 36, 40), (60, 76, 96)
    x0, x1 = w * 0.1, w * 0.9
    yt, yb = h * 0.30, h * 0.80
    d.rounded_rectangle([x0, yt, x1, yb], radius=int(w * 0.04), fill=RED)  # double-decker body
    for row, (a, b) in enumerate(((0.35, 0.48), (0.56, 0.68))):
        n = 5
        for k in range(n):
            wx0 = x0 + (x1 - x0) * (0.06 + k * 0.18)
            d.rounded_rectangle([wx0, h * a, wx0 + (x1 - x0) * 0.15, h * b], radius=int(w * 0.01), fill=WIN)
    d.rectangle([x0, h * 0.505, x1, h * 0.525], fill=(232, 226, 210))  # cream band between decks
    d.rectangle([x1 - (x1 - x0) * 0.12, h * 0.56, x1 - (x1 - x0) * 0.03, h * 0.78], fill=DARK)  # platform door
    for wx in (x0 + (x1 - x0) * 0.2, x0 + (x1 - x0) * 0.78):
        d.ellipse([wx - w * 0.06, h * 0.74, wx + w * 0.06, h * 0.74 + w * 0.12], fill=DARK)
        d.ellipse([wx - w * 0.03, h * 0.74 + w * 0.03, wx + w * 0.03, h * 0.74 + w * 0.09], fill=(150, 150, 150))
    return im


def poster_liberty(w, h):
    im, d = poster_base(w, h, (112, 178, 196), (196, 228, 222))  # harbour sky
    ink = (46, 110, 104)  # verdigris
    cx = w * 0.5
    d.rectangle([0, h * 0.86, w, h], fill=(56, 108, 140))  # water
    # pedestal
    d.polygon([(cx - w * 0.16, h * 0.86), (cx + w * 0.16, h * 0.86), (cx + w * 0.11, h * 0.62), (cx - w * 0.11, h * 0.62)],
              fill=(150, 138, 120))
    d.rectangle([cx - w * 0.12, h * 0.6, cx + w * 0.12, h * 0.63], fill=(130, 120, 104))
    # robe (tapering body)
    d.polygon([(cx - w * 0.09, h * 0.6), (cx + w * 0.08, h * 0.6), (cx + w * 0.06, h * 0.33), (cx - w * 0.05, h * 0.3)], fill=ink)
    # head + crown rays
    hc = (cx + w * 0.005, h * 0.27)
    d.ellipse([hc[0] - w * 0.035, hc[1] - w * 0.035, hc[0] + w * 0.035, hc[1] + w * 0.035], fill=ink)
    for k in range(7):
        a = math.radians(-160 + k * 23)
        d.polygon([(hc[0] + math.cos(a - 0.12) * w * 0.03, hc[1] + math.sin(a - 0.12) * w * 0.03),
                   (hc[0] + math.cos(a) * w * 0.085, hc[1] + math.sin(a) * w * 0.085),
                   (hc[0] + math.cos(a + 0.12) * w * 0.03, hc[1] + math.sin(a + 0.12) * w * 0.03)], fill=ink)
    # raised right arm + torch
    d.polygon([(cx + w * 0.03, h * 0.33), (cx + w * 0.07, h * 0.34), (cx + w * 0.10, h * 0.13), (cx + w * 0.075, h * 0.125)], fill=ink)
    d.polygon([(cx + w * 0.065, h * 0.125), (cx + w * 0.115, h * 0.125), (cx + w * 0.105, h * 0.10), (cx + w * 0.075, h * 0.10)], fill=ink)
    d.ellipse([cx + w * 0.07, h * 0.055, cx + w * 0.11, h * 0.105], fill=(240, 186, 70))  # flame
    # tablet in the left arm
    d.polygon([(cx - w * 0.09, h * 0.36), (cx - w * 0.04, h * 0.35), (cx - w * 0.035, h * 0.47), (cx - w * 0.085, h * 0.48)], fill=(36, 92, 88))
    # distant skyline
    rnd = random.Random(9)
    x = 0
    while x < w:
        ww = rnd.uniform(0.03, 0.06) * w
        hh = rnd.uniform(0.04, 0.14) * h
        if abs(x + ww / 2 - cx) > w * 0.2:
            d.rectangle([x, h * 0.86 - hh, x + ww, h * 0.86], fill=(132, 164, 176))
        x += ww
    return im


def save_poster(fn, name, w=800, h=1100):
    im = fn(w * SS, h * SS).resize((w, h), Image.LANCZOS)
    im.save(OUT / f"poster_{name}.png")


# --------------------------------------------------------------------------- printed pages (no glyphs)

PAPER = (241, 236, 224)
INK = (88, 86, 84)


def word_line(d, x0, x1, y, hgt, rnd, ink=INK):
    x = x0
    while x < x1:
        wl = rnd.choice((2, 3, 3, 4, 5, 5, 6, 7, 8, 9)) * hgt * 0.55
        if x + wl > x1:
            break
        d.rounded_rectangle([x, y, x + wl, y + hgt], radius=hgt * 0.3, fill=ink)
        x += wl + hgt * 0.6


def text_block(d, x0, x1, y0, y1, rnd, lh=22, hgt=9, last_short=True):
    y = y0
    while y + hgt < y1:
        end = x1 if (not last_short or rnd.random() > 0.12) else x0 + (x1 - x0) * rnd.uniform(0.3, 0.7)
        word_line(d, x0, end, y, hgt, rnd)
        y += lh
    return y


def pic_landscape(im, box, rnd):
    x0, y0, x1, y1 = box
    sub = Image.new("RGB", (x1 - x0, y1 - y0))
    sd = ImageDraw.Draw(sub)
    w, h = sub.size
    for y in range(h):
        t = y / h
        sd.line([(0, y), (w, y)], fill=(int(150 + 70 * t), int(196 + 30 * t), int(226 - 10 * t)))
    sd.ellipse([w * 0.7, h * 0.12, w * 0.85, h * 0.12 + w * 0.15], fill=(255, 228, 150))
    for k, col in enumerate(((112, 150, 96), (86, 128, 80), (64, 104, 66))):
        pts = [(0, h)]
        base = h * (0.5 + 0.12 * k)
        for i in range(0, w + 20, 20):
            pts.append((i, base - h * 0.12 * math.sin(i / w * (3 + k) + k * 2 + rnd.random() * 0.3)))
        pts.append((w, h))
        sd.polygon(pts, fill=col)
    im.paste(sub, (x0, y0))


def pic_map(im, box, rnd):
    x0, y0, x1, y1 = box
    sub = Image.new("RGB", (x1 - x0, y1 - y0), (176, 212, 222))
    sd = ImageDraw.Draw(sub)
    w, h = sub.size
    for k in range(3):
        cx, cy = rnd.uniform(0.2, 0.8) * w, rnd.uniform(0.25, 0.75) * h
        pts = []
        R = rnd.uniform(0.18, 0.3) * min(w, h)
        for i in range(28):
            a = i / 28 * 2 * math.pi
            r = R * (1 + 0.35 * math.sin(3 * a + k) + 0.15 * math.sin(7 * a + 2 * k) + rnd.uniform(-0.08, 0.08))
            pts.append((cx + r * math.cos(a) * 1.4, cy + r * math.sin(a)))
        sd.polygon(pts, fill=(226, 214, 176), outline=(150, 132, 100))
    for i in range(1, 6):
        sd.line([(w * i / 6, 0), (w * i / 6, h)], fill=(150, 186, 200), width=1)
        sd.line([(0, h * i / 6), (w, h * i / 6)], fill=(150, 186, 200), width=1)
    sd.rectangle([0, 0, w - 1, h - 1], outline=(120, 110, 96), width=2)
    im.paste(sub, (x0, y0))


def pic_diagram(im, box, rnd):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    d.rectangle(box, fill=(234, 228, 214))
    cols = [(214, 96, 76), (66, 120, 160), (226, 170, 64), (90, 150, 100)]
    n = 5
    bw = (x1 - x0) / (n * 1.6)
    for k in range(n):
        hh = (y1 - y0) * rnd.uniform(0.25, 0.85)
        bx = x0 + (x1 - x0) * 0.1 + k * bw * 1.6
        d.rectangle([bx, y1 - 8 - hh, bx + bw, y1 - 8], fill=cols[k % 4])
    d.line([(x0 + 6, y1 - 8), (x1 - 6, y1 - 8)], fill=INK, width=2)


def pic_apple_tree(im, box, rnd):
    """Simple children's-book picture: a tree, a house, a sun."""
    x0, y0, x1, y1 = box
    sub = Image.new("RGB", (x1 - x0, y1 - y0), (250, 238, 214))
    sd = ImageDraw.Draw(sub)
    w, h = sub.size
    sd.rectangle([0, h * 0.75, w, h], fill=(150, 196, 110))
    sd.rectangle([w * 0.18, h * 0.5, w * 0.24, h * 0.8], fill=(120, 84, 56))
    sd.ellipse([w * 0.05, h * 0.15, w * 0.38, h * 0.6], fill=(84, 150, 84))
    for k in range(6):
        ax, ay = w * rnd.uniform(0.1, 0.33), h * rnd.uniform(0.22, 0.52)
        sd.ellipse([ax - 6, ay - 6, ax + 6, ay + 6], fill=(214, 50, 46))
    sd.rectangle([w * 0.52, h * 0.45, w * 0.86, h * 0.8], fill=(236, 200, 140))
    sd.polygon([(w * 0.48, h * 0.47), (w * 0.9, h * 0.47), (w * 0.69, h * 0.24)], fill=(190, 76, 60))
    sd.rectangle([w * 0.64, h * 0.6, w * 0.73, h * 0.8], fill=(110, 80, 60))
    sd.ellipse([w * 0.8, h * 0.06, w * 0.95, h * 0.06 + w * 0.15], fill=(250, 200, 80))
    im.paste(sub, (x0, y0))


PICS = [pic_landscape, pic_map, pic_diagram, pic_apple_tree]


def page_layout(k, W=1024, H=1400):
    rnd = random.Random(100 + k)
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    mx, my = int(W * 0.11), int(H * 0.08)
    x0, x1 = mx, W - mx
    y = my
    # chapter-ish heading bar (a thicker dash, still no glyphs) on some pages
    if k % 3 == 0:
        d.rounded_rectangle([x0, y, x0 + (x1 - x0) * 0.45, y + 22], radius=8, fill=(70, 66, 64))
        y += 60
    layout = k % 4
    if layout == 0:  # picture on top, text below
        ph = int(H * 0.32)
        PICS[k % 4](im, (x0, y, x1, y + ph), rnd)
        y += ph + 36
        text_block(d, x0, x1, y, H - my, rnd)
    elif layout == 1:  # text, picture right, text
        y = text_block(d, x0, x1, y, y + 300, rnd)
        pw = int((x1 - x0) * 0.48)
        PICS[(k + 1) % 4](im, (x1 - pw, y + 10, x1, y + 10 + int(pw * 0.8)), rnd)
        text_block(d, x0, x1 - pw - 26, y + 10, y + 10 + int(pw * 0.8), rnd, last_short=False)
        text_block(d, x0, x1, y + 40 + int(pw * 0.8), H - my, rnd)
    elif layout == 2:  # two columns of text with a small picture
        cx = (x0 + x1) // 2
        text_block(d, x0, cx - 18, y, H - my, rnd, lh=20, hgt=8)
        yy = text_block(d, cx + 18, x1, y, y + 420, rnd, lh=20, hgt=8)
        PICS[(k + 2) % 4](im, (cx + 18, yy + 16, x1, yy + 16 + int((x1 - cx) * 0.75)), rnd)
        text_block(d, cx + 18, x1, yy + 40 + int((x1 - cx) * 0.75), H - my, rnd, lh=20, hgt=8)
    else:  # vocabulary page: picture tiles with short dash captions
        tw = (x1 - x0 - 40) // 3
        for r in range(3):
            for c in range(3):
                bx, by = x0 + c * (tw + 20), y + r * (tw + 70)
                PICS[(r * 3 + c + k) % 4](im, (bx, by, bx + tw, by + tw), rnd)
                d.rounded_rectangle([bx + tw * 0.2, by + tw + 16, bx + tw * 0.8, by + tw + 28], radius=5, fill=INK)
        text_block(d, x0, x1, y + 3 * (tw + 70), H - my, rnd)
    # page number dot + light paper grain
    d.ellipse([W / 2 - 6, H - my / 2 - 6, W / 2 + 6, H - my / 2 + 6], fill=(140, 136, 130))
    noise = Image.effect_noise((W, H), 10).convert("L").filter(ImageFilter.GaussianBlur(0.6))
    im = Image.blend(im, Image.merge("RGB", (noise, noise, noise)), 0.035)
    return im


def page_atlas():
    W, H = 1024, 1400
    atlas = Image.new("RGB", (W * 4, H * 2), PAPER)
    for k in range(8):
        atlas.paste(page_layout(k, W, H), ((k % 4) * W, (k // 4) * H))
    atlas = atlas.resize((W * 2, H), Image.LANCZOS)  # 2048 × 1400: 512 × 700 per page
    atlas.save(OUT / "page_atlas.png")


if __name__ == "__main__":
    for fn, nm in ((flag_uk, "uk"), (flag_us, "us"), (flag_ca, "ca"), (flag_au, "au")):
        save_flag(fn, nm)
    for fn, nm in ((poster_bigben, "bigben"), (poster_bus, "bus"), (poster_liberty, "liberty")):
        save_poster(fn, nm)
    page_atlas()
    print("written", sorted(p.name for p in OUT.iterdir()))
