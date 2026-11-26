"""Generate floor/wall terrain textures + data/db/terrain.json."""
from __future__ import annotations

import json
import random

from px import Canvas, ROOT, hexc, shade, mix, hstack

T = 32
SPEC = {}


def floor(name, variants, weights=None):
    hstack(variants).save(f"terrain/{name}")
    SPEC[name] = {"kind": "floor", "img": f"terrain/{name}", "variants": len(variants)}
    if weights:
        SPEC[name]["weights"] = weights


def wall(name, faces, top, rim):
    hstack(faces).save(f"terrain/{name}_face")
    SPEC[name] = {"kind": "wall", "face": f"terrain/{name}_face", "top": list(top[:3]), "rim": list(rim[:3])}


# ----------------------------------------------------------------------
# floors
# ----------------------------------------------------------------------
def concrete(seed, base=hexc("4a4d52"), crack=False, stain=False, seam=True):
    c = Canvas(T, T, base)
    c.noise(0, 0, T, T, 6, seed)
    rng = random.Random(seed)
    # aggregate speckles
    c.speckle(0, 0, T, T, shade(base, -0.18), 26, seed)
    c.speckle(0, 0, T, T, shade(base, 0.12), 14, seed + 1)
    if seam:
        # slab seams on tile edge (2x2 slabs feel)
        c.hline(0, T - 1, T - 1, shade(base, -0.28))
        c.vline(T - 1, 0, T - 1, shade(base, -0.28))
        c.hline(0, T - 1, 0, shade(base, 0.06))
    if crack:
        x, y = rng.randrange(4, 28), 0
        col = shade(base, -0.45)
        while y < T:
            c.px(x, y, col)
            if rng.random() < 0.3:
                c.px(x + 1, y, shade(base, -0.25))
            y += 1
            x += rng.choice((-1, 0, 0, 1))
    if stain:
        cx, cy = rng.randrange(8, 24), rng.randrange(8, 24)
        for yy in range(T):
            for xx in range(T):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if d < 9 + rng.random() * 2:
                    c.blend(xx, yy, (20, 18, 14, int(60 * (1 - d / 11))))
    return c


def vinyl(seed, base=hexc("8d9294"), grout=hexc("62686b"), size=16, scuff=0):
    c = Canvas(T, T, base)
    rng = random.Random(seed)
    for ty in range(0, T, size):
        for tx in range(0, T, size):
            k = rng.uniform(-0.05, 0.05)
            c.rect(tx, ty, size, size, shade(base, k))
    c.noise(0, 0, T, T, 4, seed)
    for i in range(0, T, size):
        c.hline(0, T - 1, i, grout)
        c.vline(i, 0, T - 1, grout)
        c.hline(0, T - 1, i + 1, shade(base, 0.1))
        c.vline(i + 1, 0, T - 1, shade(base, 0.06))
    for _ in range(scuff):
        x, y = rng.randrange(T), rng.randrange(T)
        L = rng.randrange(3, 9)
        c.line(x, y, x + L, y + rng.randrange(-2, 3), shade(base, -0.22))
    return c


def grate(seed, base=hexc("3b3f45")):
    c = Canvas(T, T, shade(base, -0.6))
    # diamond plate frame + grating bars
    for y in range(0, T, 4):
        c.hline(0, T - 1, y, shade(base, 0.05))
        c.hline(0, T - 1, y + 1, shade(base, -0.25))
    for x in range(0, T, 8):
        c.vline(x, 0, T - 1, base)
        c.vline(x + 1, 0, T - 1, shade(base, 0.15))
    c.frame(0, 0, T, T, shade(base, -0.4))
    c.hline(1, T - 2, 1, shade(base, 0.25))
    c.noise(0, 0, T, T, 5, seed)
    rng = random.Random(seed)
    for _ in range(4):  # rust
        x, y = rng.randrange(T), rng.randrange(T)
        c.blend(x, y, (110, 60, 30, 120))
    return c


def carpet(seed, base=hexc("2f3a40")):
    c = Canvas(T, T, base)
    c.noise(0, 0, T, T, 4, seed)
    c.speckle(0, 0, T, T, shade(base, 0.12), 22, seed)
    c.speckle(0, 0, T, T, shade(base, -0.2), 22, seed + 3)
    for y in range(0, T, 2):
        for x in range((y // 2) % 2, T, 4):
            c.blend(x, y, (0, 0, 0, 22))
    return c


def tunnel(seed, base=hexc("3a3833"), wet=False):
    c = concrete(seed, base, crack=seed % 3 == 0, stain=seed % 2 == 0, seam=False)
    rng = random.Random(seed)
    for _ in range(18):
        x, y = rng.randrange(T), rng.randrange(T)
        c.px(x, y, shade(base, -0.4))
    if wet:
        cx, cy = rng.randrange(6, 26), rng.randrange(6, 26)
        for yy in range(T):
            for xx in range(T):
                d = (((xx - cx) / 1.6) ** 2 + (yy - cy) ** 2) ** 0.5
                if d < 6:
                    c.blend(xx, yy, (90, 110, 120, 60))
                    if d < 2 and rng.random() < 0.3:
                        c.blend(xx, yy, (200, 220, 230, 90))
    return c


def metal_panel(seed, base=hexc("34373e")):
    c = Canvas(T, T, base)
    c.noise(0, 0, T, T, 3, seed)
    c.frame(0, 0, T, T, shade(base, -0.45))
    c.hline(1, T - 2, 1, shade(base, 0.18))
    c.vline(1, 1, T - 2, shade(base, 0.12))
    for (x, y) in ((3, 3), (T - 4, 3), (3, T - 4), (T - 4, T - 4)):
        c.px(x, y, shade(base, 0.35))
        c.px(x + 1, y + 1, shade(base, -0.4))
    if seed % 2:
        c.hline(4, T - 5, T // 2, shade(base, -0.25))
        c.hline(4, T - 5, T // 2 + 1, shade(base, 0.1))
    return c


def wood(seed, base=hexc("4b3a2c")):
    c = Canvas(T, T, base)
    rng = random.Random(seed)
    for y in range(0, T, 8):
        k = rng.uniform(-0.08, 0.08)
        c.rect(0, y, T, 8, shade(base, k))
        c.hline(0, T - 1, y, shade(base, -0.35))
        off = rng.randrange(T)
        c.vline(off, y, y + 7, shade(base, -0.3))
        for _ in range(4):
            xx = rng.randrange(T)
            c.hline(xx, xx + rng.randrange(3, 10), y + rng.randrange(2, 7), shade(base, -0.12))
    c.noise(0, 0, T, T, 4, seed)
    return c


# ----------------------------------------------------------------------
# wall faces (32 x 64)
# ----------------------------------------------------------------------
def face_painted(seed, upper, lower, trim, base_board, variant=0):
    c = Canvas(T, 2 * T, upper)
    c.noise(0, 0, T, 2 * T, 4, seed)
    split = 38
    c.rect(0, split, T, 2 * T - split, lower)
    c.noise(0, split, T, 2 * T - split, 5, seed + 1)
    c.hline(0, T - 1, split - 1, shade(trim, 0.2))
    c.hline(0, T - 1, split, trim)
    c.hline(0, T - 1, split + 1, shade(trim, -0.3))
    c.rect(0, 2 * T - 5, T, 5, base_board)
    c.hline(0, T - 1, 2 * T - 5, shade(base_board, 0.25))
    c.hline(0, T - 1, 2 * T - 1, shade(base_board, -0.4))
    # top cornice shadow under ceiling
    for i in range(5):
        c.hline(0, T - 1, i, mix(shade(upper, -0.5), upper, i / 5))
    rng = random.Random(seed)
    if variant == 1:   # grime streaks
        for _ in range(3):
            x = rng.randrange(T)
            for y in range(6, rng.randrange(20, 50)):
                c.blend(x, y, (20, 18, 15, 40))
    if variant == 2:   # panel seam
        c.vline(T - 1, 5, 2 * T - 6, shade(upper, -0.25))
        c.vline(0, 5, 2 * T - 6, shade(upper, 0.08))
    if variant == 3:   # damage
        cx, cy = rng.randrange(8, 24), rng.randrange(14, 34)
        for yy in range(-5, 6):
            for xx in range(-6, 7):
                if xx * xx / 36 + yy * yy / 25 < 1 - rng.random() * 0.4:
                    c.px(cx + xx, cy + yy, shade(upper, -0.35 - rng.random() * 0.2))
    return c


def face_tiled(seed, tile, grout, band, size=8, variant=0):
    c = Canvas(T, 2 * T, tile)
    for y in range(0, 2 * T, size):
        for x in range(0, T, size):
            k = random.Random(seed * 99 + x * 7 + y).uniform(-0.05, 0.04)
            c.rect(x, y, size, size, shade(tile, k))
            c.hline(x, x + size - 1, y, grout)
            c.vline(x, y, y + size - 1, grout)
            c.px(x + 1, y + 1, shade(tile, 0.15))
    c.rect(0, 20, T, 3, band)
    c.hline(0, T - 1, 20, shade(band, 0.25))
    c.rect(0, 2 * T - 4, T, 4, shade(grout, -0.3))
    for i in range(5):
        c.hline(0, T - 1, i, mix(shade(tile, -0.55), shade(tile, -0.1), i / 5))
    c.noise(0, 0, T, 2 * T, 3, seed)
    if variant == 1:
        rng = random.Random(seed)
        for _ in range(4):
            x, y = rng.randrange(T), rng.randrange(24, 60)
            c.line(x, y, x + rng.randrange(-4, 5), y + rng.randrange(2, 8), shade(grout, -0.4))
    if variant == 2:
        rng = random.Random(seed)
        x = rng.randrange(4, 28)
        for y in range(26, 2 * T - 4):   # blood drip
            if rng.random() < 0.9:
                c.blend(x, y, (110, 14, 12, 170))
        c.blend(x + 1, 26, (110, 14, 12, 140))
    return c


def face_metal(seed, base, variant=0):
    c = Canvas(T, 2 * T, base)
    for x in range(0, T, 4):     # corrugation
        c.vline(x, 0, 2 * T - 1, shade(base, 0.12))
        c.vline(x + 2, 0, 2 * T - 1, shade(base, -0.18))
    c.noise(0, 0, T, 2 * T, 4, seed)
    for y in (10, 2 * T - 10):
        c.hline(0, T - 1, y, shade(base, -0.4))
        c.hline(0, T - 1, y + 1, shade(base, 0.2))
        for x in range(3, T, 8):
            c.px(x, y + 3, shade(base, 0.4))
            c.px(x, y + 4, shade(base, -0.5))
    c.rect(0, 2 * T - 4, T, 4, shade(base, -0.5))
    for i in range(5):
        c.hline(0, T - 1, i, mix(shade(base, -0.6), base, i / 5))
    rng = random.Random(seed)
    if variant >= 1:   # rust bleed
        for _ in range(6 * variant):
            x = rng.randrange(T)
            y0 = rng.randrange(8, 40)
            for y in range(y0, y0 + rng.randrange(4, 18)):
                c.blend(x, y, (120, 62, 30, 70))
    if variant == 2:   # horizontal pipe
        y = 26
        c.rect(0, y, T, 6, hexc("5a5048"))
        c.hline(0, T - 1, y, hexc("8a7c6c"))
        c.hline(0, T - 1, y + 5, hexc("2c2620"))
        c.rect(14, y - 1, 4, 8, hexc("6b5f52"))
    return c


def face_block(seed, base, variant=0):
    """Concrete block (cinder) wall for tunnels."""
    c = Canvas(T, 2 * T, base)
    rng = random.Random(seed)
    for row, y in enumerate(range(0, 2 * T, 8)):
        off = 0 if row % 2 else 8
        for x in range(-off, T, 16):
            k = rng.uniform(-0.08, 0.06)
            c.rect(x, y, 16, 8, shade(base, k))
            c.hline(x, x + 15, y, shade(base, -0.4))
            c.vline(x, y, y + 7, shade(base, -0.4))
            c.hline(x + 1, x + 14, y + 1, shade(base, 0.08))
    c.noise(0, 0, T, 2 * T, 6, seed)
    for i in range(5):
        c.hline(0, T - 1, i, mix(shade(base, -0.6), base, i / 5))
    if variant == 1:  # water seep
        x = rng.randrange(6, 26)
        for y in range(4, 2 * T):
            w = 1 + (y // 20)
            for dx in range(-w, w + 1):
                c.blend(x + dx, y, (30, 40, 44, 70))
    if variant == 2:  # moss/mold
        for _ in range(40):
            c.blend(rng.randrange(T), rng.randrange(40, 64), (50, 70, 40, 110))
    c.rect(0, 2 * T - 3, T, 3, shade(base, -0.45))
    return c


def face_core(seed, base, variant=0):
    c = Canvas(T, 2 * T, base)
    c.noise(0, 0, T, 2 * T, 3, seed)
    for y in (0, 21, 42):
        c.frame(1, y + 1, T - 2, 20, shade(base, -0.4))
        c.hline(2, T - 3, y + 2, shade(base, 0.2))
    for i in range(5):
        c.hline(0, T - 1, i, mix(shade(base, -0.6), base, i / 5))
    if variant == 1:  # cables
        for k, x in enumerate((6, 9, 23)):
            col = (hexc("1d1d22"), hexc("3a1414"), hexc("1d2630"))[k]
            for y in range(0, 2 * T):
                xx = x + int(2 * __import__("math").sin(y / 9 + k))
                c.px(xx, y, col)
                c.px(xx + 1, y, shade(col, 0.2))
    if variant == 2:  # indicator strip (dull; glow is added in engine)
        c.rect(4, 30, T - 8, 3, hexc("2a3a3c"))
        for x in range(5, T - 5, 4):
            c.px(x, 31, hexc("5c8a8e"))
    c.rect(0, 2 * T - 4, T, 4, shade(base, -0.5))
    return c


# ----------------------------------------------------------------------
def shadows():
    st = Canvas(T, T)
    for y in range(14):
        a = int(130 * (1 - y / 14) ** 1.6)
        st.rect(0, y, T, 1, (0, 0, 0, a))
    st.save("terrain/shadow_top")
    sl = Canvas(T, T)
    for x in range(9):
        a = int(90 * (1 - x / 9) ** 1.6)
        sl.rect(x, 0, 1, T, (0, 0, 0, a))
    sl.save("terrain/shadow_left")


def main():
    shadows()
    cb = hexc("4a4d52")
    floor("f_concrete", [concrete(i, cb, crack=i == 2, stain=i == 3) for i in range(6)], [6, 6, 1, 1, 6, 6])
    floor("f_concrete_dark", [concrete(i + 20, hexc("35373b"), crack=i == 1, stain=i == 2) for i in range(5)], [6, 1, 1, 6, 6])
    floor("f_lab", [vinyl(i, hexc("8b9093"), hexc("5f6567"), 16, scuff=i % 3) for i in range(4)])
    floor("f_lab_dark", [vinyl(i + 9, hexc("5b6063"), hexc("41464a"), 16, scuff=1 + i % 2) for i in range(4)])
    floor("f_med", [vinyl(i + 3, hexc("8fa39c"), hexc("667a73"), 8, scuff=i % 2) for i in range(4)])
    floor("f_checker", [checker(i) for i in range(3)])
    floor("f_grate", [grate(i) for i in range(3)])
    floor("f_carpet", [carpet(i) for i in range(3)])
    floor("f_carpet_red", [carpet(i + 5, hexc("4a2a2c")) for i in range(3)])
    floor("f_tunnel", [tunnel(i, wet=i == 4) for i in range(6)], [5, 5, 2, 2, 1, 5])
    floor("f_metal", [metal_panel(i) for i in range(2)])
    floor("f_wood", [wood(i) for i in range(3)])
    floor("f_core", [metal_panel(i + 4, hexc("24272d")) for i in range(2)])
    floor("f_outdoor", [concrete(i + 40, hexc("3c4044"), crack=i % 2 == 0, stain=i == 1, seam=False) for i in range(4)])

    wall("w_concrete", [face_painted(i, hexc("5c5f63"), hexc("3f4246"), hexc("6e5f3c"), hexc("2b2c2e"), i % 4) for i in range(4)],
         hexc("1a1b1e"), hexc("4b4e54"))
    wall("w_office", [face_painted(i + 10, hexc("6a6860"), hexc("47504f"), hexc("8a7a58"), hexc("2a2c2a"), (0, 2, 0, 1)[i]) for i in range(4)],
         hexc("1c1b1a"), hexc("55534c"))
    wall("w_lab", [face_painted(i + 20, hexc("9aa0a2"), hexc("6c7a7c"), hexc("3f7f86"), hexc("3a3f42"), (2, 0, 2, 1)[i]) for i in range(4)],
         hexc("1d2022"), hexc("6a7276"))
    wall("w_med", [face_tiled(i + 30, hexc("a6b8b0"), hexc("75877f"), hexc("4b7a6c"), 8, (0, 0, 1, 2)[i]) for i in range(4)],
         hexc("1b201e"), hexc("6d7d76"))
    wall("w_metal", [face_metal(i + 40, hexc("4a4e52"), (0, 1, 2, 0)[i]) for i in range(4)],
         hexc("16171a"), hexc("4a4e52"))
    wall("w_block", [face_block(i + 50, hexc("45433e"), (0, 1, 0, 2)[i]) for i in range(4)],
         hexc("151413"), hexc("45433e"))
    wall("w_core", [face_core(i + 60, hexc("2a2d34"), (0, 1, 2, 1)[i]) for i in range(4)],
         hexc("0f1013"), hexc("3a3f48"))
    SPEC["void"] = {"kind": "wall", "face": None, "top": [6, 6, 8], "rim": [6, 6, 8]}

    out = ROOT / "data" / "db" / "terrain.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(SPEC, indent=1), encoding="utf-8")
    print("terrain:", len(SPEC))


def checker(seed):
    c = Canvas(T, T)
    a, b = hexc("8a8a86"), hexc("3c3e40")
    for y in range(0, T, 16):
        for x in range(0, T, 16):
            c.rect(x, y, 16, 16, a if (x // 16 + y // 16) % 2 == 0 else b)
    c.noise(0, 0, T, T, 6, seed)
    c.speckle(0, 0, T, T, (30, 30, 30, 255), 6 + seed * 3, seed)
    return c


if __name__ == "__main__":
    main()
