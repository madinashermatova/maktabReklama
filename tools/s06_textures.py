"""Scene 6 textures (no text, no logos) → assets/textures/s06/

    tools/py.sh tools/s06_textures.py

  pitch_lines.png   white line-marking mask for the artificial-turf carpet (grayscale, 1 cm / px, 2200 × 4200 px).
                    Turf = 22 × 42 m (x −11…11, y −21…21 in the scene, 1 m run-off around the 20 × 40 m pitch).
                    UV: u = (x + 11) / 22, v = (y + 21) / 42 → image column c = 100·(x + 11), row r = 100·(21 − y).
                    Futsal-size markings (generic, no text): touchlines + goal lines, halfway line, centre circle
                    r 3 m + centre mark, penalty areas = quarter circles r 6 m centred on the outside of each post
                    joined by a 3.16 m line, penalty marks at 6 m and 10 m, corner arcs r 0.25 m. Lines 8 cm.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "s06"
OUT.mkdir(parents=True, exist_ok=True)

TURF_W, TURF_L = 22.0, 42.0
PITCH_W, PITCH_L = 20.0, 40.0
LINE = 0.08
PPM = 100  # pixels per metre in the output
SS = 2  # supersampling


def pitch_lines(path):
    k = PPM * SS
    W, H = int(TURF_W * k), int(TURF_L * k)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)

    def px(x, y):
        return ((x + TURF_W / 2) * k, (TURF_L / 2 - y) * k)

    def seg(x0, y0, x1, y1):
        # line of width LINE whose OUTER edge lies on the given boundary is the convention; we centre the
        # touch/goal lines inside the pitch (outer edge on the boundary) by passing already-offset coordinates.
        d.line([px(x0, y0), px(x1, y1)], fill=255, width=max(1, int(round(LINE * k))))

    def arc(cx, cy, r, a0, a1, n=360):
        pts = [px(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        d.line(pts, fill=255, width=max(1, int(round(LINE * k))), joint="curve")

    def dot(cx, cy, r):
        x, y = px(cx, cy)
        d.ellipse([x - r * k, y - r * k, x + r * k, y + r * k], fill=255)

    hx, hy, h = PITCH_W / 2, PITCH_L / 2, LINE / 2
    # boundary (line inside the field of play: outer edge on the boundary)
    seg(-hx + h, -hy + h, hx - h, -hy + h)
    seg(-hx + h, hy - h, hx - h, hy - h)
    seg(-hx + h, -hy, -hx + h, hy)
    seg(hx - h, -hy, hx - h, hy)
    seg(-hx, 0, hx, 0)  # halfway line
    arc(0, 0, 3.0, 0, 360)  # centre circle
    dot(0, 0, 0.06)
    post_out = 1.5 + LINE  # outside of each goalpost (goal 3 m between the inner faces)
    for sgn in (-1, 1):
        gy = sgn * (hy - h)  # goal line (centre of the painted line)
        inward = -sgn
        # quarter circles r 6 m centred on the outside of each post, joined by a 3.16 m line
        if sgn > 0:
            arc(-post_out, gy, 6.0, 180, 270)
            arc(post_out, gy, 6.0, 270, 360)
        else:
            arc(-post_out, gy, 6.0, 90, 180)
            arc(post_out, gy, 6.0, 0, 90)
        seg(-post_out, gy + inward * 6.0, post_out, gy + inward * 6.0)
        dot(0, sgn * hy + inward * 6.0, 0.06)  # penalty mark (6 m)
        dot(0, sgn * hy + inward * 10.0, 0.06)  # second penalty mark (10 m)
        for sx in (-1, 1):  # corner arcs r 0.25 m
            cx, cy = sx * hx, sgn * hy
            a0 = {(-1, 1): 270, (1, 1): 180, (-1, -1): 0, (1, -1): 90}[(sx, sgn)]
            arc(cx, cy, 0.25, a0, a0 + 90, n=40)
    im = im.resize((int(TURF_W * PPM), int(TURF_L * PPM)), Image.LANCZOS)
    im.save(path, optimize=True)
    print("wrote", path, im.size)


if __name__ == "__main__":
    pitch_lines(OUT / "pitch_lines.png")
