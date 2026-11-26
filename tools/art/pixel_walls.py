"""v3.2 wall faces, redrawn with deliberate pixel clusters (32x64 per variant, 4 variants per strip).

Light comes from above: every ledge has a lit top row and a cast shadow below it, recesses (grout, seams,
mortar) are dark with a lit lower lip, and grime is drawn as a few hand-shaped streak clusters rather than noise.
Runs after terrain.main() and before pixel_tiles.wall_details() (which stamps vents, outlets, pipes, signs).
"""
from __future__ import annotations

import random

from px import BAYER4, Canvas, hexc, mix, shade
import terrain

T = 32
H = 64


def ramp(base, n=6, lo=-0.55, hi=0.32):
    return [shade(base, lo + (hi - lo) * i / (n - 1)) for i in range(n)]


def dband(c, x0, x1, y0, y1, col_a, col_b, t0=0.0, t1=1.0, soft=0.5):
    """Vertical two-colour blend using a 4x4 ordered pattern (clean pixel-art dither, not noise).
    soft pulls the second colour towards the first so the pattern stays quiet."""
    if len(col_b) == 4 and col_b[3] == 255 and len(col_a) == 4 and col_a[3] == 255:
        col_b = mix(col_a, col_b, soft)
    for y in range(y0, y1):
        t = t0 + (t1 - t0) * (y - y0) / max(1, y1 - y0 - 1)
        for x in range(x0, x1):
            c.px(x, y, col_b if BAYER4[y % 4][x % 4] / 16 < t else col_a)


def streak(c, x, y, length, col, tip, w=1):
    """A drip of grime: a column that narrows and ends in a darker bead."""
    for i in range(length):
        ww = w if i < length * 0.6 else 1
        for k in range(ww):
            c.px(x + k, y + i, col)
    c.px(x, y + length, tip)


def crown(c, base, y=0):
    r = ramp(base)
    c.hline(0, T - 1, y, r[0])
    c.hline(0, T - 1, y + 1, r[5])
    c.hline(0, T - 1, y + 2, r[3])
    c.hline(0, T - 1, y + 3, r[1])
    c.hline(0, T - 1, y + 4, mix(r[1], r[2], 0.5))


def baseboard(c, col, y=58):
    r = ramp(col)
    c.hline(0, T - 1, y, r[4])
    c.rect(0, y + 1, T, 3, r[2])
    c.hline(0, T - 1, y + 4, r[1])
    c.hline(0, T - 1, y + 5, r[0])
    for x in range(0, T, 8):                                    # scuffs on the board
        if (x * 7) % 3 == 0:
            c.hline(x + 2, x + 4, y + 2, r[1])


def face_painted(seed, upper, lower, rail, board, wear):
    rng = random.Random(seed)
    c = Canvas(T, H)
    U = ramp(upper)
    L = ramp(lower)
    Rr = ramp(rail)
    # upper paint: lit near the ceiling, darker towards the rail
    c.rect(0, 0, T, 40, U[3])
    dband(c, 0, T, 5, 16, U[4], U[3], 0.0, 0.45)
    dband(c, 0, T, 28, 40, U[3], U[2], 0.15, 0.7)
    crown(c, upper)
    # panel seam at the tile edge: dark groove with a lit right lip
    c.vline(T - 1, 5, 39, U[1])
    c.vline(0, 5, 39, U[4])
    # dado rail
    c.hline(0, T - 1, 40, Rr[5])
    c.hline(0, T - 1, 41, Rr[3])
    c.hline(0, T - 1, 42, Rr[2])
    c.hline(0, T - 1, 43, Rr[0])
    # lower wainscot
    c.rect(0, 44, T, 14, L[2])
    c.hline(0, T - 1, 44, L[0])                                  # cast shadow under the rail
    dband(c, 0, T, 45, 49, L[1], L[2], 0.0, 1.0)
    dband(c, 0, T, 52, 58, L[2], L[1], 0.0, 0.8)
    c.vline(T - 1, 45, 57, L[0])
    c.vline(0, 45, 57, L[3])
    baseboard(c, board)
    # wear: grime streaks from the crown / rail, a scuff band and a chipped corner on the rail
    if wear >= 1:
        for _ in range(1 + wear):
            x = rng.randrange(3, T - 4)
            streak(c, x, 5, rng.randrange(6, 16), U[2], U[1], w=2 if rng.random() < 0.5 else 1)
    if wear >= 2:
        x = rng.randrange(4, T - 10)
        for k in range(rng.randrange(4, 8)):
            c.px(x + k, 50 + (k % 3 == 0), L[1])
        c.px(x, 41, Rr[1]); c.px(x + 1, 41, Rr[1]); c.px(x + 1, 42, Rr[0])
    if wear == 2:
        x = rng.randrange(6, T - 8)
        for k in range(5):
            c.px(x + k, 46 + (k // 2), L[0])
    return c


def face_tiled(seed, base, grout_c, band_c, size, wear):
    rng = random.Random(seed)
    c = Canvas(T, H)
    B = ramp(base)
    G = ramp(grout_c)
    K = ramp(band_c)
    crown(c, shade(base, -0.25))
    for ty in range(5, 58, size):
        for tx in range(0, T, size):
            band = 21 <= ty < 21 + size
            R = K if band else B
            tint = rng.choice((0, 0, 0, 1, -1)) if not band else 0
            face = R[min(5, max(0, 3 + tint))]
            hgt = min(size, 58 - ty)
            c.rect(tx, ty, size, hgt, face)
            c.hline(tx, tx + size - 1, ty, G[1])                  # grout top
            c.vline(tx, ty, ty + hgt - 1, G[1])                   # grout left
            c.hline(tx + 1, tx + size - 2, ty + 1, mix(face, R[5], 0.6))   # glazed lit edge
            c.hline(tx + 1, tx + size - 1, ty + hgt - 1, mix(face, R[2], 0.6))  # bottom shade
            if not band and rng.random() < 0.06:                   # glare pixel on the glaze
                c.px(tx + 2, ty + 2, mix(face, R[5], 0.8))
    # damage: a cracked tile and a missing one with the dark backing showing
    if wear >= 1:
        tx, ty = rng.randrange(0, T // size) * size, 37
        x, y = tx + 2, ty + 1
        for _ in range(6):
            c.px(x, y, G[0])
            x += rng.choice((0, 1))
            y += 1
    if wear >= 2:
        tx, ty = rng.randrange(0, T // size) * size, 45
        c.rect(tx + 1, ty + 1, size - 1, size - 1, G[0])
        c.hline(tx + 1, tx + size - 1, ty + size - 1, G[2])
    # dampness creeping up from the floor
    for y in range(50, 58):
        for x in range(T):
            if BAYER4[y % 4][x % 4] / 16 < (y - 50) / 9:
                c.px(x, y, shade(c.get(x, y), -0.1))
    baseboard(c, shade(base, -0.45))
    return c


def face_metal(seed, base, wear):
    """Corrugated steel sheets: 4-px ribs lit on the left, riveted seams, rust bleeding from the rivets."""
    rng = random.Random(seed)
    c = Canvas(T, H)
    M = ramp(base, 7)
    rib = (M[4], M[3], M[3], M[2], M[1], M[2])
    for y in range(5, 58):
        for x in range(T):
            c.px(x, y, rib[x % 6])
    # light falls off downwards
    for y in range(40, 58):
        for x in range(T):
            if BAYER4[y % 4][x % 4] / 16 < (y - 40) / 22 and x % 6 in (3, 4):
                c.px(x, y, shade(c.get(x, y), -0.12))
    crown(c, base)
    for sy in (6, 56):                                            # seams with rivets
        c.hline(0, T - 1, sy, M[0])
        c.hline(0, T - 1, sy + 1, M[5])
        for x in range(3, T, 8):
            c.px(x, sy - 2 if sy > 6 else sy + 3, M[6])
            c.px(x + 1, sy - 2 if sy > 6 else sy + 3, M[2])
            c.px(x, sy - 1 if sy > 6 else sy + 4, M[2])
            c.px(x + 1, sy - 1 if sy > 6 else sy + 4, M[0])
    rust = ramp(hexc("5e4a3a"), 5)
    for _ in range(wear):
        x = rng.randrange(3, T, 8)
        streak(c, x, 11, rng.randrange(8, 26), rust[1], rust[0], w=2)
        c.px(x, 11, rust[3])
    if wear == 2:
        x = rng.randrange(4, T - 8)
        y = rng.randrange(20, 40)
        for k in range(6):                                        # a dent: dark crescent with a lit rim
            c.px(x + k, y + (1 if 1 <= k <= 4 else 0), M[0])
            c.px(x + k, y + (2 if 1 <= k <= 4 else 1), M[5])
    baseboard(c, shade(base, -0.4))
    return c


def face_block(seed, base, wear):
    """Concrete block wall: 16x8 blocks in running bond, lit top-left bevels, recessed mortar, damp base."""
    rng = random.Random(seed)
    c = Canvas(T, H)
    B = ramp(base, 7)
    mortar = B[0]
    c.rect(0, 0, T, H, mortar)
    for row, y in enumerate(range(5, 58, 8)):
        off = 8 if row % 2 else 0
        for bx in range(-16 + off, T, 16):
            tint = rng.choice((0, 0, 1, -1, 0))
            face = B[3 + tint]
            x0, x1 = bx + 1, bx + 15
            y0, y1 = y + 1, min(y + 7, 57)
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    c.px(xx, yy, face)
            c.hline(x0, x1, y0, B[5 + (tint > 0)] if 5 + (tint > 0) < 7 else B[6])
            c.vline(x0, y0, y1, B[4 + tint])
            c.hline(x0, x1, y1, B[2 + tint])
            c.vline(x1, y0 + 1, y1, B[2 + tint])
            if rng.random() < 0.35:                                # pores / chips as tiny clusters
                px_, py_ = rng.randrange(x0 + 2, x1 - 2), rng.randrange(y0 + 2, y1)
                c.px(px_, py_, B[1 + tint])
                c.px(px_ + 1, py_, B[2 + tint])
            if rng.random() < 0.15:
                px_ = rng.randrange(x0 + 3, x1 - 3)
                c.px(px_, y0, B[2])
                c.px(px_ + 1, y0, B[2])
                c.px(px_, y0 + 1, B[5])
    crown(c, shade(base, 0.1))
    # damp rising from the floor and a moss line on the lowest course
    moss = ramp(hexc("4a5a2a"), 5)
    for x in range(T):
        h = 3 + int(2 * abs(((x * 5 + seed) % 7) - 3) / 3)
        for y in range(57 - h, 58):
            if BAYER4[y % 4][x % 4] / 16 < (y - (57 - h)) / h:
                c.px(x, y, shade(c.get(x, y), -0.25))
    if wear >= 1:
        for x in range(rng.randrange(0, 10), T, rng.randrange(5, 9)):
            c.px(x, 56, moss[1])
            c.px(x + 1, 56, moss[2])
            c.px(x, 55, moss[1])
    if wear >= 2:
        x = rng.randrange(6, T - 6)
        streak(c, x, 6, 18, B[1], B[0], w=2)
    baseboard(c, shade(base, -0.35))
    return c


def main():
    terrain.wall("w_concrete", [face_painted(i, hexc("5c5f63"), hexc("3f4246"), hexc("6e5f3c"), hexc("2b2c2e"),
                                             (0, 1, 2, 1)[i]) for i in range(4)],
                 *_tops("w_concrete"))
    terrain.wall("w_office", [face_painted(i + 10, hexc("6e6a5e"), hexc("47504f"), hexc("8a7a58"), hexc("2a2c2a"),
                                           (0, 2, 0, 1)[i]) for i in range(4)], *_tops("w_office"))
    terrain.wall("w_lab", [face_painted(i + 20, hexc("9aa0a2"), hexc("6c7a7c"), hexc("3f7f86"), hexc("3a3f42"),
                                        (2, 0, 1, 1)[i]) for i in range(4)], *_tops("w_lab"))
    terrain.wall("w_med", [face_tiled(i + 30, hexc("a6b8b0"), hexc("5f6f68"), hexc("4b7a6c"), 8, (0, 1, 0, 2)[i])
                           for i in range(4)], *_tops("w_med"))
    terrain.wall("w_metal", [face_metal(i + 40, hexc("4a4e52"), (0, 1, 2, 0)[i]) for i in range(4)],
                 *_tops("w_metal"))
    terrain.wall("w_block", [face_block(i + 50, hexc("4a4740"), (0, 1, 0, 2)[i]) for i in range(4)],
                 *_tops("w_block"))
    print("pixel walls ok")


def _tops(name):
    s = terrain.SPEC[name]
    return tuple(s["top"]) + (255,), tuple(s["rim"]) + (255,)


if __name__ == "__main__":
    terrain.main()
    main()
