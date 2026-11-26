"""Jumpscare close-up of the Receiver v3 (matches tools/art/monster.py), painted at 160x90 then scaled x4.

07's own face hangs under the fused dish: empty sockets, the jaw torn loose, wires stitched through the cheeks,
long fingers reaching for the camera.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from px import GFX, hexc

W, H = 160, 90
YY, XX = np.mgrid[0:H, 0:W]


class P:
    def __init__(self):
        self.a = np.zeros((H, W, 3), float)

    def mask_oval(self, x, y, rx, ry, ang=0.0):
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy = XX + 0.5 - x, YY + 0.5 - y
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        return u * u + v * v

    def fill(self, m, col):
        self.a[m] = np.array(col[:3], float)

    def shade_oval(self, x, y, rx, ry, base, ang=0.0, light=(-0.6, -0.8), k=0.55):
        d = self.mask_oval(x, y, rx, ry, ang)
        m = d <= 1
        nx = (XX + 0.5 - x) / rx
        ny = (YY + 0.5 - y) / ry
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        lx, ly = light
        lz = 0.6
        ln = math.sqrt(lx * lx + ly * ly + lz * lz)
        lam = np.clip((nx * lx + ny * ly + nz * lz) / ln, 0, 1)
        col = np.array(base[:3], float)
        shaded = col[None, None, :] * (1 - k + k * 1.25 * lam[..., None])
        # posterize into pixel-art bands with ordered dither
        bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5
        q = 5
        t = shaded / 255 * q + bayer[YY % 4, XX % 4][..., None] * 0.45
        shaded = np.clip(np.round(t) / q * 255, 0, 255)
        self.a[m] = shaded[m]
        return m

    def line(self, x0, y0, x1, y1, col, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for k in range(w):
                xi, yi = int(x + k), int(y)
                if 0 <= xi < W and 0 <= yi < H:
                    self.a[yi, xi] = col[:3]


def main():
    rng = random.Random(4)
    p = P()
    # background: dark red static
    n = np.random.default_rng(2).integers(0, 22, (H, W))
    p.a[..., 0] = 10 + n
    p.a[..., 1] = n * 0.25
    p.a[..., 2] = n * 0.3

    # shoulders / torn suit hunched up into frame
    p.shade_oval(14, 104, 50, 34, hexc("1a252e"), ang=0.5, light=(-0.3, -0.9))
    p.shade_oval(150, 102, 48, 36, hexc("141c22"), ang=-0.5, light=(-0.3, -0.9))

    # cables from the dish into the scalp (behind the head)
    for k in range(9):
        x0, y0 = 96 + k * 4, 26
        x1, y1 = 70 + k * 6 + rng.randint(-4, 4), 40 + rng.randint(-6, 6)
        col = (hexc("26262a"), hexc("3a1616"), hexc("1e2c36"), hexc("4c4e50"))[k % 4]
        p.line(x0, y0, x1, y1, col, 2)

    # the face: 07's, hanging, tilted
    tilt = -0.18
    face = p.shade_oval(78, 50, 27, 33, hexc("aaa89a"), ang=tilt)
    # bruised hollow cheeks
    for cxp, cyp in ((63, 60), (93, 57)):
        m = (p.mask_oval(cxp, cyp, 8, 10, tilt) <= 1) & face
        p.a[m] = p.a[m] * np.array([0.72, 0.66, 0.7])
    # empty eye sockets
    for (ex, ey) in ((67, 44), (90, 41)):
        p.shade_oval(ex, ey, 7, 8, hexc("3a2a2c"), ang=tilt, light=(0.6, 0.8), k=0.8)
        m = p.mask_oval(ex + 0.5, ey + 1, 4.2, 5.4, tilt) <= 1
        p.fill(m, hexc("0a0608"))
    p.a[42, 68] = (200, 40, 30)                    # a pinprick of red deep in one socket
    # torn jaw hanging open past the chin
    mouth = p.mask_oval(80, 76, 11, 18, tilt * 0.6) <= 1
    p.fill(mouth, hexc("140a0c"))
    inner = p.mask_oval(81, 80, 7, 13, tilt * 0.6) <= 1
    p.fill(inner, hexc("2a0a0e"))
    for k in range(6):                             # upper teeth, uneven
        tx = 72 + k * 3 + (k % 2)
        p.line(tx, 61 + (k % 3 == 0), tx, 64 + (k % 2), hexc("d6d0bc"))
    for k in range(4):                             # lower teeth on the dislocated jaw
        tx = 75 + k * 3
        p.line(tx + 3, 91 - (k % 2) * 2, tx + 3, 88, hexc("bcb6a2"))
    # stitched wires across the cheeks
    for (x0, y0, x1, y1) in ((52, 64, 70, 72), (106, 60, 90, 72)):
        p.line(x0, y0, x1, y1, hexc("4c4e50"))
        for t in range(1, 6):
            sx = x0 + (x1 - x0) * t / 6
            sy = y0 + (y1 - y0) * t / 6
            p.line(sx - 1, sy - 2, sx + 1, sy + 2, hexc("2a2224"))

    # the dish fused into the skull, top right
    dang = -0.45
    p.shade_oval(116, 18, 36, 21, hexc("625f5a"), ang=dang, light=(-0.7, -0.7))
    ring = p.mask_oval(116, 18, 36, 21, dang)
    p.fill((ring <= 1) & (ring >= 0.86), hexc("97938a"))
    for r in (0.62, 0.4):
        rr = p.mask_oval(117, 19, 36 * r, 21 * r, dang)
        p.fill((rr <= 1) & (rr >= 0.8), hexc("43413e"))
    x, y = 84, 22
    while x < 128:                                   # crack
        nx_, ny_ = x + rng.randint(4, 8), y + rng.randint(-5, 3)
        p.line(x, y, nx_, ny_, hexc("0a080c"), 1)
        x, y = nx_, ny_

    # the eye: red bloom
    ex, ey = 118, 19
    d = np.hypot(XX + 0.5 - ex, YY + 0.5 - ey)
    bloom = np.clip(1 - d / 26, 0, 1) ** 2
    p.a[..., 0] = np.clip(p.a[..., 0] + bloom * 230, 0, 255)
    p.a[..., 1] = np.clip(p.a[..., 1] + bloom * 40, 0, 255)
    p.a[..., 2] = np.clip(p.a[..., 2] + bloom * 20, 0, 255)
    p.fill(d <= 5.5, hexc("ff3418"))
    p.fill(d <= 2.6, hexc("ffe0c0"))
    p.fill((np.abs(XX + 0.5 - ex) < 0.8) & (np.abs(YY + 0.5 - ey) < 2.2), hexc("000000"))

    # hands reaching for the camera from the bottom corners
    for side, base in ((-1, (16, 92)), (1, (146, 92))):
        bx, by = base
        for f in range(4):
            ang = -math.pi / 2 + side * (0.35 + f * 0.17)
            L = 34 + f * 4
            kx, ky = bx + math.cos(ang) * L * 0.55, by + math.sin(ang) * L * 0.55
            tx, ty = kx + math.cos(ang - side * 0.5) * L * 0.5, ky + math.sin(ang - side * 0.5) * L * 0.5
            p.line(bx + f * side * 3, by, kx, ky, hexc("5e5a56"), 3)
            p.line(kx, ky, tx, ty, hexc("8c887e"), 2)
            p.line(tx, ty, tx + math.cos(ang) * 3, ty + math.sin(ang) * 3, hexc("1a1214"), 2)

    # darkness: vignette, and the face lit mostly by the eye's red glow from the upper right
    vd = np.hypot((XX - 80) / 95, (YY - 42) / 60)
    p.a *= np.clip(1.15 - vd ** 1.6, 0.15, 1)[..., None]
    red = np.clip(1 - np.hypot(XX - 118, YY - 19) / 70, 0, 1) ** 1.5
    p.a[..., 0] += red * 50
    p.a[..., 1:] *= (1 - red * 0.35)[..., None]
    img = np.clip(p.a, 0, 255).astype(np.uint8)
    big = np.array(Image.fromarray(img, "RGB").resize((W * 4, H * 4), Image.NEAREST)).astype(float)
    # chromatic tear + scanlines
    big[:, 3:, 0] = np.maximum(big[:, 3:, 0], big[:, :-3, 0] * 0.8)
    big[1::2] *= 0.74
    rgba = np.dstack([np.clip(big, 0, 255).astype(np.uint8), np.full((H * 4, W * 4), 255, np.uint8)])
    path = GFX / "pictures" / "jumpscare.png"
    Image.fromarray(rgba, "RGBA").save(path)
    print("scare ok", path)


if __name__ == "__main__":
    main()
