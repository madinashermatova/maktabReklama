"""Scene 5 textures (no text, no people, no faces) → assets/textures/s05/

    tools/py.sh tools/s05_textures.py

  birch_painting.png   a generic painterly birch-forest landscape (oil-painting look): white birch trunks with dark
                       lenticels in a sunlit grove, golden-green foliage, a soft path; 4:3
  matryoshka.png       cylindrical paint wrap for the matryoshka dolls (u = around, v = up; front at u = 0.5):
                       red body, cream apron with a big rose and leaves, gold ornament bands, red headscarf with polka
                       dots; the face area carries a golden flower medallion instead of a face (CLAUDE.md: no faces)
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "s05"
OUT.mkdir(parents=True, exist_ok=True)
SS = 2


def lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# --------------------------------------------------------------------------- birch painting


def birch_painting(path, w=1600, h=1200, seed=5):
    rnd = random.Random(seed)
    W, H = w * SS, h * SS
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    # sky / far foliage gradient: pale warm sky → golden-green canopy
    for y in range(H):
        t = y / H
        if t < 0.45:
            c = lerp((222, 226, 205), (176, 186, 120), t / 0.45)
        else:
            c = lerp((150, 160, 82), (92, 108, 50), (t - 0.45) / 0.55)
        d.line([(0, y), (W, y)], fill=c)
    # far, soft foliage dabs and distant pale trunks
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for _ in range(1400):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H * 0.62)
        r = rnd.uniform(14, 46) * SS
        c = rnd.choice([(196, 182, 92), (168, 170, 80), (210, 196, 120), (140, 152, 70), (226, 210, 140)])
        ld.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=c + (rnd.randint(60, 130),))
    for _ in range(26):
        x = rnd.uniform(0, W)
        tw = rnd.uniform(5, 11) * SS
        ld.rectangle([x - tw, 0, x + tw, H * 0.72], fill=(222, 222, 210, 120))
    layer = layer.filter(ImageFilter.GaussianBlur(5 * SS))
    im.paste(layer, (0, 0), layer)
    # ground: grass with a soft sunlit path
    d = ImageDraw.Draw(im)
    for y in range(int(H * 0.70), H):
        t = (y - H * 0.70) / (H * 0.30)
        d.line([(0, y), (W, y)], fill=lerp((120, 132, 58), (78, 92, 40), t))
    path_pts = [(W * 0.44, H * 0.72), (W * 0.52, H * 0.72), (W * 0.78, H), (W * 0.18, H)]
    d.polygon(path_pts, fill=(196, 176, 120))
    grass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grass)
    for _ in range(5200):
        x, y = rnd.uniform(0, W), rnd.uniform(H * 0.68, H)
        L = rnd.uniform(8, 26) * SS
        c = rnd.choice([(150, 160, 70), (110, 126, 52), (186, 180, 96), (90, 104, 44)])
        gd.line([(x, y), (x + rnd.uniform(-4, 4) * SS, y - L)], fill=c + (170,), width=2 * SS)
    im.paste(grass, (0, 0), grass)
    # birch trunks (near ones larger), white bark with dark lenticels and a shaded side
    trunks = sorted(([rnd.uniform(0.02, 0.98) * W, rnd.uniform(14, 44) * SS] for _ in range(11)), key=lambda t: t[1])
    for x, tw in trunks:
        base = H * rnd.uniform(0.80, 0.98)
        lean = rnd.uniform(-0.035, 0.035)
        tr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tr)
        top_x = x + lean * base
        td.polygon([(top_x - tw * 0.8, 0), (top_x + tw * 0.8, 0), (x + tw, base), (x - tw, base)], fill=(238, 236, 226, 255))
        td.polygon([(top_x + tw * 0.25, 0), (top_x + tw * 0.8, 0), (x + tw, base), (x + tw * 0.3, base)], fill=(196, 196, 186, 255))
        y = rnd.uniform(0, 40) * SS
        while y < base:
            fx = x + lean * (base - y) / base * base - lean * base + lean * base  # trunk centre at y
            fx = top_x + (x - top_x) * (y / base)
            mw = tw * rnd.uniform(0.5, 1.7)
            mh = rnd.uniform(3, 9) * SS
            off = rnd.uniform(-0.6, 0.6) * tw
            td.ellipse([fx + off - mw / 2, y, fx + off + mw / 2, y + mh], fill=(40, 38, 34, 235))
            y += rnd.uniform(14, 60) * SS
        tr = tr.filter(ImageFilter.GaussianBlur(1.2 * SS))
        im.paste(tr, (0, 0), tr)
    # near foliage hanging into the top, and painterly dabs over everything
    fol = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fol)
    for _ in range(2600):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H * 0.40) ** 1.0
        r = rnd.uniform(5, 15) * SS
        c = rnd.choice([(214, 190, 70), (182, 176, 64), (232, 214, 110), (150, 156, 58), (200, 160, 60)])
        fd.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=c + (rnd.randint(140, 230),))
    fol = fol.filter(ImageFilter.GaussianBlur(1.0 * SS))
    im.paste(fol, (0, 0), fol)
    im = im.filter(ImageFilter.SMOOTH_MORE)
    # canvas weave
    weave = Image.new("L", (W, H), 128)
    wd = ImageDraw.Draw(weave)
    for x in range(0, W, 3 * SS):
        wd.line([(x, 0), (x, H)], fill=118)
    for y in range(0, H, 3 * SS):
        wd.line([(0, y), (W, y)], fill=138)
    im = Image.blend(im, Image.merge("RGB", (weave, weave, weave)), 0.05)
    im.resize((w, h), Image.LANCZOS).save(path)


# --------------------------------------------------------------------------- matryoshka wrap


def rose(d, cx, cy, r, base=(176, 22, 34), light=(226, 70, 70)):
    for k in range(5, 0, -1):
        rr = r * k / 5
        d.ellipse([cx - rr, cy - rr * 0.9, cx + rr, cy + rr * 0.9], fill=lerp(base, light, (5 - k) / 5))
    for k in range(6):
        a = k * math.pi / 3
        d.arc([cx - r * 0.7, cy - r * 0.6, cx + r * 0.7, cy + r * 0.6], math.degrees(a), math.degrees(a) + 70,
              fill=(120, 10, 20), width=max(1, int(r * 0.08)))


def leaf(d, cx, cy, ang, L, col=(46, 110, 48)):
    pts = []
    for i in range(13):
        t = i / 12
        wdt = math.sin(t * math.pi) * L * 0.28
        pts.append((t * L, wdt))
    pts += [(t * L, -math.sin(t * math.pi) * L * 0.28) for t in [i / 12 for i in range(12, -1, -1)]]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=col)


def matryoshka_wrap(path, w=1024, h=1024, seed=9):
    """v: 0 (bottom, image row h) … 1 (top). Body below the waist line, head above."""
    rnd = random.Random(seed)
    W, H = w * SS, h * SS
    im = Image.new("RGB", (W, H), (182, 24, 32))
    d = ImageDraw.Draw(im)
    vy = lambda v: H * (1 - v)  # noqa: E731
    # body base red, darker lacquer toward the bottom
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=lerp((196, 34, 38), (150, 18, 26), t))
    # head scarf (v > 0.62): red with white polka dots; scarf edge band gold
    for _ in range(260):
        x, y = rnd.uniform(0, W), rnd.uniform(0, vy(0.64))
        r = rnd.uniform(5, 9) * SS
        d.ellipse([x - r, y - r, x + r, y + r], fill=(246, 236, 220))
    # face area → golden medallion with a flower (no face)
    cx, cy = W * 0.5, vy(0.80)
    d.ellipse([cx - W * 0.13, cy - H * 0.12, cx + W * 0.13, cy + H * 0.12], fill=(236, 200, 110))
    d.ellipse([cx - W * 0.115, cy - H * 0.105, cx + W * 0.115, cy + H * 0.105], fill=(250, 232, 178))
    for k in range(8):
        a = k * math.pi / 4
        px, py = cx + math.cos(a) * W * 0.06, cy + math.sin(a) * H * 0.055
        d.ellipse([px - W * 0.03, py - H * 0.03, px + W * 0.03, py + H * 0.03], fill=(214, 56, 60))
    d.ellipse([cx - W * 0.028, cy - H * 0.028, cx + W * 0.028, cy + H * 0.028], fill=(232, 176, 40))
    # gold bands: scarf knot line / waist / hem
    for v0, v1 in ((0.615, 0.635), (0.58, 0.59), (0.035, 0.06)):
        d.rectangle([0, vy(v1), W, vy(v0)], fill=(214, 168, 62))
        for x in range(0, W, 18 * SS):
            d.ellipse([x, vy(v1) + 2, x + 8 * SS, vy(v0) - 2], fill=(240, 206, 110))
    # apron (front): cream oval with a big rose and leaves
    ax, ay = W * 0.5, vy(0.32)
    d.ellipse([ax - W * 0.17, ay - H * 0.25, ax + W * 0.17, ay + H * 0.25], fill=(214, 168, 62))
    d.ellipse([ax - W * 0.155, ay - H * 0.235, ax + W * 0.155, ay + H * 0.235], fill=(248, 238, 214))
    # one upright bouquet (asymmetric, nothing that pairs up like eyes): a stem, leaves along it, rose on top, buds below
    d.line([(ax, ay + H * 0.19), (ax + W * 0.01, ay - H * 0.05)], fill=(46, 110, 48), width=int(W * 0.012))
    for ang, dx, dy, L in ((-2.6, -0.005, 0.15, 0.08), (-0.4, 0.008, 0.10, 0.075), (-2.9, 0.0, 0.04, 0.06), (-0.2, 0.01, 0.01, 0.055)):
        leaf(d, ax + dx * W, ay + dy * H, ang, W * L)
    rose(d, ax + W * 0.01, ay - H * 0.08, W * 0.07)
    for dx, dy, rr in ((-0.055, 0.115, 0.022), (0.05, 0.165, 0.018)):
        rose(d, ax + dx * W, ay + dy * H, W * rr, base=(214, 120, 30), light=(246, 196, 80))
    # sleeves / back: small gold flowers scattered on the red body
    for _ in range(70):
        x, y = rnd.uniform(0, W), rnd.uniform(vy(0.57), vy(0.08))
        if abs(x - ax) < W * 0.2:
            continue
        r = rnd.uniform(6, 11) * SS
        for k in range(5):
            a = k * 2 * math.pi / 5
            d.ellipse([x + math.cos(a) * r - r * 0.5, y + math.sin(a) * r - r * 0.5, x + math.cos(a) * r + r * 0.5,
                       y + math.sin(a) * r + r * 0.5], fill=(238, 196, 90))
        d.ellipse([x - r * 0.4, y - r * 0.4, x + r * 0.4, y + r * 0.4], fill=(150, 30, 20))
    im.filter(ImageFilter.SMOOTH).resize((w, h), Image.LANCZOS).save(path)


if __name__ == "__main__":
    birch_painting(OUT / "birch_painting.png")
    matryoshka_wrap(OUT / "matryoshka.png")
    print("wrote", sorted(p.name for p in OUT.iterdir()))
