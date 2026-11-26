"""v3.1 hand-designed floor tiles and wall details (pixel art pass).

The old floors were flat colour + per-pixel random noise, which reads as "TV static on a rectangle".
Pixel-art floors read through *structure*: each slab/tile has a light top-left bevel and a dark bottom-right
edge, tone changes are ordered-dithered (Bayer 4x4) instead of random, and the wear is made of hand-drawn
stamps (cracks, drains, bolts, oil, chips, scuffs, puddles) placed per variant.
Run after terrain.py (terrain.main() is called first, then the floors below replace their old versions).
"""
from __future__ import annotations

import json
import math
import random

import terrain
from px import ROOT, Canvas, hexc, mix, shade

T = 32
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither_field(c, x0, y0, w, h, base, seed, k=0.07, scale=9.0, levels=(-1, 0, 1)):
    """Low-frequency mottling quantised to 3 tones with ordered dithering (no per-pixel noise)."""
    rng = random.Random(seed)
    waves = [(rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0.6, 1.4)) for _ in range(3)]
    for y in range(h):
        for x in range(w):
            v = 0.0
            for (px_, py_, f) in waves:
                v += math.sin((x + x0) / scale * f + px_) * math.cos((y + y0) / scale * f * 1.1 + py_)
            v /= len(waves)                                   # -1..1
            t = (BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5
            q = v * 1.6 + t
            lvl = levels[0] if q < -0.45 else (levels[2] if q > 0.45 else levels[1])
            if lvl:
                c.px(x0 + x, y0 + y, shade(base, k * lvl))


def bevel(c, x, y, w, h, base, hi=0.14, lo=-0.3, seam=-0.45):
    c.hline(x, x + w - 1, y, shade(base, hi))
    c.vline(x, y, y + h - 1, shade(base, hi * 0.7))
    c.hline(x, x + w - 1, y + h - 1, shade(base, lo))
    c.vline(x + w - 1, y, y + h - 1, shade(base, lo))
    c.px(x + w - 1, y + h - 1, shade(base, seam))


def stamp(c, art, x0, y0, pal):
    for y, row in enumerate(art.strip("\n").split("\n")):
        for x, ch in enumerate(row):
            if ch != "." and ch in pal:
                col = pal[ch]
                if len(col) == 4 and col[3] < 255:
                    c.blend(x0 + x, y0 + y, col)
                else:
                    c.px(x0 + x, y0 + y, col)


# ------------------------------------------------------------------ hand-drawn stamps
CRACK = """
...d................
...dd...............
....d...............
....dl..............
.....d..............
.....dd.............
......d.....d.......
......dd...dd.......
.......d..dd........
.......dddd.........
........d...........
........dd..........
.........d..........
.........dl.........
..........d.........
..........dd........
...........d..dd....
...........ddd......
............d.......
............d.......
"""
DRAIN = """
.kkkkkkkkkk.
kmmmmmmmmmmk
kmkmkmkmkmlk
kmkmkmkmkmlk
kmkmkmkmkmlk
kmkmkmkmkmlk
kmkmkmkmkmlk
kmkmkmkmkmlk
kmlllllllllk
.kkkkkkkkkk.
"""
BOLT = """
.l.
lmd
.d.
"""
CHIPS = """
l........
.d...l...
.....d...
d........
...l.....
..d....d.
"""
SCUFF = """
dd.......
..ddd....
.....dd..
.......d.
"""
DIAMOND = """
.l......
..ld....
...d....
........
....d...
.....ld.
......d.
........
"""


def concrete(seed, base=hexc("4a4d52"), detail=None):
    c = Canvas(T, T, base)
    dither_field(c, 0, 0, T, T, base, seed, k=0.06)
    bevel(c, 0, 0, T, T, base, hi=0.08, lo=-0.18, seam=-0.3)
    pal = {"d": shade(base, -0.42), "l": shade(base, 0.16), "k": shade(base, -0.6), "m": shade(base, -0.3)}
    rng = random.Random(seed)
    if detail == "crack":
        stamp(c, CRACK, rng.randrange(2, 12), rng.randrange(1, 12), pal)
    elif detail == "drain":
        stamp(c, DRAIN, 10, 11, {**pal, "m": shade(base, -0.75), "l": shade(base, 0.05)})
    elif detail == "chips":
        stamp(c, CHIPS, rng.randrange(3, 20), rng.randrange(3, 22), pal)
    elif detail == "oil":
        cx, cy = rng.randrange(10, 22), rng.randrange(10, 22)
        for yy in range(T):
            for xx in range(T):
                d = math.hypot((xx - cx) / 1.3, yy - cy)
                t = (BAYER[yy % 4][xx % 4] + 0.5) / 16
                if d < 6:
                    c.px(xx, yy, shade(base, -0.32))
                elif d < 9 and t > (d - 6) / 3:
                    c.px(xx, yy, shade(base, -0.2))
        c.px(cx - 2, cy - 2, shade(base, 0.1))
    elif detail == "paint":
        for y in range(T):
            for x in range(27, 31):
                if (x + y) % 8 < 4:
                    c.px(x, y, mix(hexc("b8962c"), base, 0.35 if (x + y * 3) % 5 == 0 else 0.0))
    return c


def vinyl(seed, base, grout, size=16, wear=0):
    c = Canvas(T, T, grout)
    rng = random.Random(seed)
    for ty in range(0, T, size):
        for tx in range(0, T, size):
            b = shade(base, rng.choice((-0.03, 0, 0, 0.03)))
            c.rect(tx, ty, size, size, b)
            dither_field(c, tx, ty, size, size, b, seed + tx + ty * 3, k=0.04, scale=6)
            bevel(c, tx, ty, size, size, b, hi=0.12, lo=-0.2, seam=-0.3)
            c.hline(tx, tx + size - 1, ty + size - 1, grout)
            c.vline(tx + size - 1, ty, ty + size - 1, grout)
    pal = {"d": shade(base, -0.24), "l": shade(base, 0.12)}
    for _ in range(wear):
        stamp(c, SCUFF, rng.randrange(2, 22), rng.randrange(3, 26), pal)
    if wear >= 2:
        # a chipped corner showing the screed underneath
        x, y = rng.choice(((size - 4, size - 4), (T - 5, T - 5)))
        for yy in range(3):
            for xx in range(3 - yy):
                c.px(x + 2 - xx, y + 2 - yy + 0, shade(grout, -0.15))
    return c


def diamond_plate(seed, base=hexc("3a3e45"), rust=0):
    c = Canvas(T, T, base)
    dither_field(c, 0, 0, T, T, base, seed, k=0.05, scale=12)
    pal = {"l": shade(base, 0.3), "d": shade(base, -0.38)}
    for y in range(0, T, 8):
        for x in range(0, T, 8):
            stamp(c, DIAMOND, x, y, pal)
    bevel(c, 0, 0, T, T, base, hi=0.2, lo=-0.45, seam=-0.6)
    bp = {"l": shade(base, 0.45), "m": shade(base, -0.1), "d": shade(base, -0.55)}
    for (x, y) in ((2, 2), (T - 5, 2), (2, T - 5), (T - 5, T - 5)):
        stamp(c, BOLT, x, y, bp)
    rng = random.Random(seed)
    for _ in range(rust):
        cx, cy = rng.randrange(4, 28), rng.randrange(4, 28)
        for yy in range(-3, 4):
            for xx in range(-4, 5):
                if xx * xx / 16 + yy * yy / 9 < 1 and BAYER[(cy + yy) % 4][(cx + xx) % 4] < 9:
                    c.px(cx + xx, cy + yy, mix(shade(base, -0.1), hexc("6a3a20"), 0.55))
    return c


def core_panel(seed, base=hexc("24272d")):
    """Core floor: heavy panels with a cable trench and glowing seam on some."""
    c = Canvas(T, T, base)
    dither_field(c, 0, 0, T, T, base, seed, k=0.05, scale=10)
    bevel(c, 0, 0, T, T, base, hi=0.22, lo=-0.5, seam=-0.7)
    bevel(c, 3, 3, T - 6, T - 6, base, hi=-0.25, lo=0.12, seam=0.15)      # inset panel (inverted bevel)
    bp = {"l": shade(base, 0.5), "m": shade(base, 0.05), "d": shade(base, -0.6)}
    for (x, y) in ((1, 1), (T - 4, 1), (1, T - 4), (T - 4, T - 4)):
        stamp(c, BOLT, x, y, bp)
    if seed % 2:
        c.hline(6, T - 7, T // 2, shade(base, -0.55))
        for x in range(6, T - 6, 3):
            c.px(x, T // 2, hexc("3a6a74"))
    return c


def tunnel(seed, base=hexc("3a3833"), detail=None):
    c = Canvas(T, T, base)
    dither_field(c, 0, 0, T, T, base, seed, k=0.08, scale=6)
    rng = random.Random(seed)
    pal = {"d": shade(base, -0.4), "l": shade(base, 0.15)}
    # embedded gravel: tiny lit-top pebbles
    for _ in range(9):
        x, y = rng.randrange(1, 30), rng.randrange(1, 30)
        c.px(x, y, shade(base, 0.18))
        c.px(x, y + 1, shade(base, -0.35))
    if detail == "crack":
        stamp(c, CRACK, rng.randrange(2, 12), rng.randrange(1, 12), pal)
    elif detail == "wet":
        cx, cy = rng.randrange(8, 24), rng.randrange(8, 24)
        for yy in range(T):
            for xx in range(T):
                d = math.hypot((xx - cx) / 1.7, yy - cy)
                if d < 5.5:
                    c.px(xx, yy, mix(shade(base, -0.25), hexc("405a66"), 0.45))
        c.hline(cx - 4, cx - 1, cy - 2, hexc("8aa6b2"))
        c.px(cx + 3, cy + 1, hexc("6e8a96"))
    return c


def med_tile(seed):
    return vinyl(seed, hexc("94aaa2"), hexc("62766f"), size=8, wear=seed % 3)


VENT = """
kkkkkkkkkkkk
kllllllllllk
kmdddddddddk
kmlllllllldk
kmdddddddddk
kmlllllllldk
kmdddddddddk
kmmmmmmmmmmk
kkkkkkkkkkkk
"""
OUTLET = """
kkkkk
kllmk
kdldk
kllmk
kdldk
kmmmk
kkkkk
"""
SIGN_B3 = """
kkkkkkkkkkkkkk
kyyyyyyyyyyyyk
kykkyyykkkyyyk
kykykyyyykyyyk
kykkyyyykkyyyk
kykykyyyykyyyk
kykkyyykkkyyyk
kyyyyyyyyyyyyk
kkkkkkkkkkkkkk
"""


def wall_details(name, base):
    """Re-open a generated wall face strip and stamp hand-drawn details per variant (32x64 faces)."""
    from PIL import Image
    import numpy as np
    path = terrain.ROOT / "assets" / "gfx" / "terrain" / f"{name}_face.png"
    im = np.array(Image.open(path).convert("RGBA"))
    n = im.shape[1] // T
    faces = []
    for v in range(n):
        c = Canvas(T, 2 * T)
        c.a[:] = im[:, v * T:(v + 1) * T]
        faces.append(c)
    pal = {"k": shade(base, -0.6), "l": shade(base, 0.25), "m": shade(base, -0.15), "d": shade(base, -0.4),
           "y": hexc("b89a3a")}
    if name in ("w_concrete", "w_office", "w_lab"):
        stamp(faces[0], VENT, 10, 12, pal)
        stamp(faces[3 % n], OUTLET, 22, 46, pal)
    if name in ("w_metal", "w_block", "w_concrete"):
        # a pipe run along the top of every face so it continues from tile to tile
        pp = {"P": shade(base, 0.05), "L": shade(base, 0.35), "D": shade(base, -0.45)}
        for c in faces:
            c.hline(0, T - 1, 8, pp["L"]); c.hline(0, T - 1, 9, pp["P"]); c.hline(0, T - 1, 10, pp["P"])
            c.hline(0, T - 1, 11, pp["D"])
        stamp(faces[1 % n], "kk|kk|kk|kk".replace("|", chr(10)), 15, 7, pal)        # pipe bracket
    # (v3.2: the B-3 sign was dropped from the block face - repeated on every 4th tile it read as wallpaper)
    terrain.hstack(faces).save(f"terrain/{name}_face")


def main():
    terrain.main()
    import pixel_walls
    pixel_walls.main()          # v3.2: hand-structured wall faces (details are stamped on top below)
    wall_details("w_concrete", hexc("5c5f63"))
    wall_details("w_office", hexc("6a6860"))
    wall_details("w_lab", hexc("9aa0a2"))
    wall_details("w_metal", hexc("4a4e52"))
    wall_details("w_block", hexc("4a4740"))
    cb = hexc("4a4d52")
    terrain.floor("f_concrete", [concrete(1, cb), concrete(2, cb), concrete(3, cb, "crack"), concrete(4, cb, "oil"),
                                 concrete(5, cb, "chips"), concrete(6, cb, "drain")], [8, 8, 1, 0.6, 3, 0.25])
    cd = hexc("35373b")
    terrain.floor("f_concrete_dark", [concrete(21, cd), concrete(22, cd, "crack"), concrete(23, cd, "oil"),
                                      concrete(24, cd, "chips"), concrete(25, cd)], [6, 1, 1, 3, 6])
    terrain.floor("f_lab", [vinyl(i, hexc("8b9093"), hexc("5d6366"), 16, wear=(0, 1, 0, 2)[i]) for i in range(4)])
    terrain.floor("f_lab_dark", [vinyl(i + 9, hexc("5b6063"), hexc("3f4447"), 16, wear=(1, 0, 2, 1)[i]) for i in range(4)])
    terrain.floor("f_med", [med_tile(i + 3) for i in range(4)])
    terrain.floor("f_metal", [diamond_plate(i, hexc("3a3e45"), rust=(0, 1)[i]) for i in range(2)])
    terrain.floor("f_core", [core_panel(i + 4) for i in range(2)])
    tb = hexc("3a3833")
    terrain.floor("f_tunnel", [tunnel(1, tb), tunnel(2, tb), tunnel(3, tb, "crack"), tunnel(4, tb, "crack"),
                               tunnel(5, tb, "wet"), tunnel(6, tb)], [5, 5, 2, 2, 1, 5])
    terrain.floor("f_outdoor", [concrete(i + 40, hexc("3c4044"), ("crack", None, "chips", None)[i]) for i in range(4)])
    out = ROOT / "data" / "db" / "terrain.json"
    out.write_text(json.dumps(terrain.SPEC, indent=1), encoding="utf-8")
    print("pixel tiles ok")


if __name__ == "__main__":
    main()
