"""Event CG illustrations (640x360) used in cutscenes."""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from px import Canvas, GFX, ROOT, hexc, shade, mix

W, H = 640, 360
FONT = str(ROOT / "assets" / "fonts" / "Galmuri14.ttf")
FONT_S = str(ROOT / "assets" / "fonts" / "Galmuri11.ttf")


def finish(c: Canvas, name, vignette=True, scan=True, texts=()):
    if vignette:
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        k = np.clip(1 - (d - 0.5) * 0.9, 0.25, 1)
        c.a[..., :3] = (c.a[..., :3] * k[..., None]).astype(np.uint8)
    if scan:
        c.a[::2, :, :3] = (c.a[::2, :, :3] * 0.86).astype(np.uint8)
    img = c.image()
    if texts:
        d = ImageDraw.Draw(img)
        for (x, y, s, col, size, fnt) in texts:
            f = ImageFont.truetype(fnt, size)
            d.text((x, y), s, font=f, fill=col)
    p = GFX / "pictures" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)


def fabric(c, base, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.integers(-10, 10, (H, W))
    weave = ((np.arange(W)[None, :] + np.arange(H)[:, None]) % 4 < 2) * 6
    for i in range(3):
        c.a[..., i] = np.clip(base[i] + n + weave, 0, 255).astype(np.uint8)
    c.a[..., 3] = 255


def cg_tag():
    c = Canvas(W, H)
    fabric(c, (40, 62, 76), 1)
    # vest strap + reflective stripe
    c.poly([(0, 0), (150, 0), (230, H), (60, H)], hexc("b4582a"))
    c.poly([(30, 0), (60, 0), (150, H), (115, H)], hexc("c86a2a"))
    c.rect(0, 250, W, 26, hexc("cfcfc2"))
    for x in range(0, W, 6):
        c.rect(x, 252, 3, 22, hexc("e8e8dc"))
    # stitched pocket
    for x in range(260, 600, 8):
        c.rect(x, 108, 4, 2, hexc("1e3040"))
    # name tag plate
    c.rect(300, 130, 250, 90, hexc("8a6a20"))
    c.rect(304, 134, 242, 82, hexc("c8a040"))
    c.rect(304, 134, 242, 6, hexc("e0c060"))
    for (x, y) in ((312, 142), (532, 142), (312, 202), (532, 202)):
        c.ellipse(x, y, 4, 4, hexc("6a5018"))
    # blood
    rng = random.Random(4)
    for _ in range(14):
        x, y = rng.randint(330, 560), rng.randint(110, 240)
        c.ellipse(x, y, rng.randint(4, 16), rng.randint(3, 10), (90, 10, 8, 200))
    for _ in range(6):
        x = rng.randint(340, 540)
        for y in range(200, 200 + rng.randint(30, 120)):
            c.blend(x + rng.choice((0, 0, 1)), y, (100, 12, 8, 190))
    # scorch
    for _ in range(300):
        c.blend(rng.randint(250, 640), rng.randint(60, 300), (10, 8, 6, 60))
    finish(c, "cg_tag", texts=[(330, 152, "정비 07", (60, 40, 10), 40, FONT),
                                (334, 192, "FACILITY MAINT.", (90, 64, 20), 14, FONT_S)])


def cg_radio():
    c = Canvas(W, H)
    rng = np.random.default_rng(2)
    base = rng.integers(28, 44, (H, W))
    for i, k in enumerate((1.0, 1.0, 1.05)):
        c.a[..., i] = (base * k).astype(np.uint8)
    c.a[..., 3] = 255
    for y in range(0, H, 40):          # floor tile seams
        c.rect(0, y, W, 2, hexc("1a1a1e"))
    for x in range(0, W, 40):
        c.rect(x, 0, 2, H, hexc("1a1a1e"))
    cx, cy = 330, 190
    c.poly([(cx - 90, cy + 120), (cx + 110, cy + 110), (cx + 90, cy - 110), (cx - 110, cy - 100)], hexc("26281f"))
    c.poly([(cx - 80, cy + 104), (cx + 96, cy + 96), (cx + 80, cy - 96), (cx - 96, cy - 88)], hexc("3a3c32"))
    c.rect(cx + 50, cy - 200, 16, 110, hexc("2a2c26"))       # antenna
    c.rect(cx - 60, cy - 70, 120, 60, hexc("161814"))       # speaker grille
    for y in range(cy - 64, cy - 14, 6):
        c.rect(cx - 54, y, 108, 2, hexc("2a2c26"))
    c.rect(cx - 50, cy + 4, 104, 34, hexc("2a4a2a"))       # display
    for x in range(cx - 44, cx + 50, 6):
        h = int(abs(math.sin(x * 0.37)) * 22) + 3
        c.rect(x, cy + 34 - h, 3, h, hexc("9ae07a"))
    c.ellipse(cx + 70, cy - 76, 7, 7, hexc("ff3a20"))
    c.ellipse(cx + 70, cy - 76, 3, 3, hexc("ffd0b0"))
    for _ in range(40):                                       # blood droplets near it
        x, y = int(rng.integers(120, 560)), int(rng.integers(220, 350))
        c.ellipse(x, y, int(rng.integers(2, 6)), int(rng.integers(2, 4)), (90, 10, 8, 200))
    finish(c, "cg_radio", texts=[(cx - 40, cy + 44, "CH 07  RX", (150, 220, 140), 14, FONT_S)])


def cg_transmit():
    c = Canvas(W, H, (8, 12, 12, 255))
    c.rect(60, 30, 520, 300, hexc("1c1f24"))
    c.rect(76, 46, 488, 268, hexc("06120f"))
    for y in range(46, 314, 3):
        c.rect(76, y, 488, 1, hexc("0a1a16"))
    glow = np.zeros((H, W))
    finish(c, "cg_transmit", texts=[
        (96, 64, "외부 전송 단말  /  LAST SIGNAL", (110, 220, 180), 14, FONT_S),
        (96, 104, "[1] 아직 말하지 않은 문장 ........ 전송 완료", (150, 230, 200), 14, FONT_S),
        (96, 128, "[2] 역전된 수신 시각 .............. 전송 완료", (150, 230, 200), 14, FONT_S),
        (96, 152, "[3] 격리 관찰 기록 ................ 전송 완료", (150, 230, 200), 14, FONT_S),
        (96, 176, "[4] 검증 기록 드라이브 (원본) ...... 전송 완료", (150, 230, 200), 14, FONT_S),
        (96, 222, "외부 수신기 응답:", (200, 200, 190), 14, FONT_S),
        (96, 252, "«수신 확인. 기록을 보존합니다.»", (240, 240, 230), 20, FONT),
        (96, 290, "응답 지연  +0.8 s", (240, 180, 90), 14, FONT_S),
    ])


def cg_dawn(name="cg_dawn", sky_top=(40, 50, 80), sky_bot=(220, 150, 110), sun=True):
    c = Canvas(W, H)
    for y in range(H):
        t = min(1, y / 230)
        col = mix((*sky_top, 255), (*sky_bot, 255), t ** 1.4)
        c.rect(0, y, W, 1, col)
    if sun:
        for r in range(60, 0, -2):
            c.ellipse(470, 228, r, r, (255, 220, 170, int(40 * (1 - r / 60)) + 10))
    # distant city line
    rng = random.Random(3)
    x = 0
    while x < W:
        w = rng.randint(14, 40)
        h = rng.randint(10, 46)
        c.rect(x, 230 - h, w, h, hexc("2a2830"))
        x += w + rng.randint(0, 6)
    # parking lot
    c.rect(0, 230, W, H - 230, hexc("2e3034"))
    for i in range(-6, 12):
        x0 = 320 + i * 70
        c.line(x0, H, 320 + i * 22, 236, hexc("8a8a80"))
    # facility exit block on the left
    c.rect(0, 120, 210, 150, hexc("1c1d22"))
    c.rect(120, 176, 46, 94, hexc("0c0c0e"))
    c.rect(124, 180, 38, 90, hexc("ffe8c0", 40))
    c.rect(20, 140, 70, 10, hexc("2a3a2a"))
    # the figure
    fx, fy = 300, 300
    c.rect(fx - 4, fy - 34, 8, 20, hexc("101014"))
    c.rect(fx - 4, fy - 14, 3, 14, hexc("101014"))
    c.rect(fx + 1, fy - 14, 3, 14, hexc("101014"))
    c.ellipse(fx, fy - 40, 5, 6, hexc("101014"))
    c.rect(fx + 4, fy - 30, 3, 14, hexc("101014"))
    c.ellipse(fx, fy + 1, 18, 3, (0, 0, 0, 90))
    finish(c, name)


def main():
    cg_tag()
    cg_radio()
    cg_transmit()
    cg_dawn()
    cg_dawn("cg_grey", (60, 64, 72), (150, 150, 156), sun=False)
    print("cg ok")


if __name__ == "__main__":
    main()
