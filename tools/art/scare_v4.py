"""v4 jumpscare: the static man (잡음 인간) lunges into the camera.

Six frames painted at 320x180 and scaled x2 (pictures/jumpscare_0..5), played in sequence by the catch script:
  0-1  the static head fills the screen from below, the neck and the reaching hands still visible
  2-4  close-up: inside the snow 07's own face surfaces for a few frames, screaming, a red point for an eye
  5    pure red-tinted snow (cut to game over)
Also rewrites pictures/jumpscare.png (frame 3) for anything that still shows the single still.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from px import GFX

W, H = 320, 180
YY, XX = np.mgrid[0:H, 0:W]


def snow(rng, k=1.0, scan=True):
    v = rng.integers(0, 255, (H, W)).astype(float) * k
    if scan:
        v[1::2] *= 0.55
    for _ in range(rng.integers(2, 6)):                      # rolling bright bands
        y = rng.integers(0, H)
        h = rng.integers(1, 5)
        v[y:y + h] = np.clip(v[y:y + h] * 1.7 + 40, 0, 255)
    return v


def blob_mask(cx, cy, rx, ry, rng, rough=0.12):
    th = np.arctan2((YY - cy) / ry, (XX - cx) / rx)
    wob = np.zeros_like(th)
    for f in (3, 5, 8, 13, 21):
        wob += rng.uniform(0.3, 1.0) * rough / (f ** 0.35) * np.sin(f * th + rng.uniform(0, 6.3))
    r = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
    return r, r <= 1 + wob


def face(img, cx, cy, s, rng, amount):
    """07's face, half-formed out of the snow: hollow eyes, the jaw hanging open."""
    def oval(x, y, rx, ry):
        return ((XX - x) / rx) ** 2 + ((YY - y) / ry) ** 2 <= 1
    skin = oval(cx, cy, 34 * s, 44 * s)
    shade = np.clip(1 - ((XX - cx + 10 * s) / (40 * s)) ** 2 - ((YY - cy + 12 * s) / (60 * s)) ** 2, 0, 1)
    base = np.stack([150 + 60 * shade, 146 + 56 * shade, 140 + 50 * shade], -1)
    a = skin[..., None] * amount
    img[:] = img * (1 - a) + base * a
    for ex in (-13, 13):
        m = oval(cx + ex * s, cy - 6 * s, 8 * s, 10 * s)
        img[m] = img[m] * (1 - amount) + np.array([8, 4, 6]) * amount
    # the red point in the left socket
    m = oval(cx - 13 * s, cy - 5 * s, 2.4 * s, 2.4 * s)
    img[m] = np.array([255, 50, 30])
    m = oval(cx - 13 * s, cy - 5 * s, 1.0 * s, 1.0 * s)
    img[m] = np.array([255, 220, 200])
    # jaw torn open, far too long
    m = oval(cx + 2 * s, cy + 24 * s, 12 * s, 22 * s)
    img[m] = img[m] * (1 - amount) + np.array([18, 4, 6]) * amount
    for k in range(5):
        tx = cx + (-8 + k * 4) * s
        m = oval(tx, cy + 7 * s, 1.4 * s, 2.4 * s)
        img[m] = img[m] * (1 - amount) + np.array([214, 206, 186]) * amount


def cord(img, x0, y0, x1, y1, seed):
    n = int(math.hypot(x1 - x0, y1 - y0) * 2)
    for i in range(n):
        t = i / n
        x = int(x0 + (x1 - x0) * t + math.sin(t * 40 + seed) * 4)
        y = int(y0 + (y1 - y0) * t + math.cos(t * 40 + seed) * 2)
        if 0 <= x < W - 1 and 0 <= y < H - 1:
            img[y:y + 2, x:x + 2] = (28, 26, 30) if (i // 3) % 2 else (70, 70, 74)


def hands(img, rng, reach):
    """Long grey fingers reaching in from the lower corners."""
    for side in (-1, 1):
        wx, wy = W / 2 + side * (150 - reach * 40), H + 10
        for f in range(4):
            ang = -math.pi / 2 + side * (0.55 - f * 0.14) - side * reach * 0.2
            L = 70 + f * 8 + reach * 30
            pts = []
            x, y = wx + side * f * 7, wy
            for j in range(3):
                nx_ = x + math.cos(ang) * L / 3
                ny_ = y + math.sin(ang) * L / 3
                pts.append((x, y, nx_, ny_))
                x, y = nx_, ny_
                ang -= side * 0.25
            for (x0, y0, x1, y1) in pts:
                n = int(math.hypot(x1 - x0, y1 - y0)) + 1
                for i in range(n):
                    t = i / n
                    px_, py_ = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
                    if 0 <= px_ < W - 3 and 0 <= py_ < H - 3:
                        img[py_:py_ + 3, px_:px_ + 3] = (120, 116, 108)
                        img[py_ + 2, px_:px_ + 3] = (60, 56, 52)
            img[int(max(0, min(H - 2, y))), int(max(0, min(W - 2, x)))] = (30, 20, 22)


def frame(i):
    rng = np.random.default_rng(100 + i)
    prng = random.Random(i)
    img = np.zeros((H, W, 3), float)
    bg = snow(rng, 0.10)
    img[:] = np.stack([bg * 0.9, bg * 0.6, bg * 0.6], -1)
    if i == 5:
        v = snow(rng, 1.0)
        img[:] = np.stack([v, v * 0.35, v * 0.3], -1)
        return img
    scale = (0.55, 0.85, 1.25, 1.4, 1.55)[i]
    cx = W / 2 + prng.randint(-4, 4)
    cy = (H * 0.62, H * 0.52, H * 0.46, H * 0.48, H * 0.5)[i]
    rx, ry = 95 * scale, 82 * scale
    if i < 2:
        # the neck and shoulders below the head
        nm = ((XX - cx) / (16 * scale)) ** 2 <= 1
        nm &= YY > cy
        img[nm] = (78, 74, 70)
        sh = ((XX - cx) / (150 * scale)) ** 2 + ((YY - H - 30) / (60 * scale)) ** 2 <= 1
        img[sh] = (34, 52, 62)
    r, m = blob_mask(cx, cy, rx, ry, rng)
    v = snow(rng, 1.0)
    edge = np.clip((1.05 - r) * 4, 0, 1)
    head = np.stack([v, v, np.clip(v + 10, 0, 255)], -1) * (0.75 + 0.25 * edge[..., None])
    img[m] = head[m]
    if i >= 2:
        face(img, cx, cy + 4, scale * 1.05, prng, (0.0, 0.0, 0.55, 0.8, 0.35)[i])
        # the face is made of the same snow: break it up again
        nz = snow(rng, 1.0)
        k = (m * 0.35)[..., None]
        img[:] = img * (1 - k) + np.stack([nz, nz, nz], -1) * k
    if i < 4:
        cord(img, cx - 5, cy + ry * 0.85, cx + 30, H + 20, i)
        hands(img, rng, (0.0, 0.4, 0.8, 1.0, 1.0)[i])
    # red pulse + vignette
    img[..., 0] = np.clip(img[..., 0] * 1.12 + 18, 0, 255)
    vig = np.clip(1.25 - np.hypot((XX - W / 2) / (W * 0.6), (YY - H / 2) / (H * 0.6)), 0.25, 1)
    img *= vig[..., None]
    # horizontal tear
    for _ in range(3 + i):
        y = rng.integers(0, H - 4)
        h = rng.integers(1, 4)
        img[y:y + h] = np.roll(img[y:y + h], rng.integers(-18, 18), axis=1)
    return img


def main():
    for i in range(6):
        a = np.clip(frame(i), 0, 255).astype(np.uint8)
        im = Image.fromarray(a, "RGB").resize((W * 2, H * 2), Image.NEAREST)
        im.save(GFX / "pictures" / f"jumpscare_{i}.png")
        if i == 3:
            im.save(GFX / "pictures" / "jumpscare.png")
    print("scare v4 ok")


if __name__ == "__main__":
    main()
