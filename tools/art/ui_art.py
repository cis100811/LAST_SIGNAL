"""UI images, item icons, balloons, decals, pictures (jump scare, title)."""
from __future__ import annotations

import math
import random

import numpy as np

from px import Canvas, hexc, shade, mix

W, H = 640, 360
OUT = hexc("121116")


def vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    d = np.sqrt(dx ** 2 * 0.9 + dy ** 2 * 1.1)
    a = np.clip((d - 0.55) / 0.75, 0, 1) ** 1.6 * 200
    c = Canvas(W, H)
    c.a[..., :3] = 0
    c.a[..., 3] = a.astype(np.uint8)
    c.save("ui/vignette")


def grain():
    rng = np.random.default_rng(3)
    for i in range(4):
        c = Canvas(W, H)
        n = rng.random((H, W))
        mask = n < 0.06
        val = rng.integers(0, 2, (H, W)) * 255
        c.a[..., 0] = val
        c.a[..., 1] = val
        c.a[..., 2] = val
        c.a[..., 3] = (mask * rng.integers(8, 22, (H, W))).astype(np.uint8)
        # occasional scratch line
        x = int(rng.integers(0, W))
        c.a[:, x, :3] = 200
        c.a[:, x, 3] = np.where(rng.random(H) < 0.7, 14, 0)
        c.save(f"ui/grain{i}")


def blood_edge():
    rng = random.Random(5)
    c = Canvas(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    dx = np.minimum(xx, W - 1 - xx) / 60
    dy = np.minimum(yy, H - 1 - yy) / 50
    d = np.minimum(dx, dy)
    noise = np.random.default_rng(2).random((H, W)) * 0.35
    a = np.clip(1 - d - noise * (d < 1), 0, 1) ** 1.3 * 210
    c.a[..., 0] = 110
    c.a[..., 1] = 6
    c.a[..., 2] = 4
    c.a[..., 3] = a.astype(np.uint8)
    c.save("ui/blood_edge")


def interact():
    c = Canvas(13, 13)
    c.poly([(6, 0), (12, 6), (6, 12), (0, 6)], hexc("e8e2d0"))
    c.poly([(6, 2), (10, 6), (6, 10), (2, 6)], hexc("2a2a30"))
    c.rect(6, 4, 1, 3, hexc("e8e2d0"))
    c.px(6, 8, hexc("e8e2d0"))
    c.save("ui/interact")


def hud_battery():
    c = Canvas(32, 16)
    c.frame(2, 2, 28, 12, hexc("c8c4b8"))
    c.rect(30, 5, 2, 6, hexc("c8c4b8"))
    c.save("ui/hud_battery")


def balloons():
    """8 kinds x 8 frames (24x24). Frames 0-3 pop-in, 4-7 loop."""
    sheet = Canvas(24 * 8, 24 * 8)
    for row in range(8):
        for f in range(8):
            c = Canvas(24, 24)
            k = min(1.0, (f + 1) / 4) if f < 4 else 1.0
            rx, ry = 10 * k, 8 * k
            if rx < 2:
                continue
            c.ellipse(12, 10, rx, ry, hexc("f0ece4"))
            if k >= 1:
                c.poly([(9, 16), (14, 16), (10, 22)], hexc("f0ece4"))
            c.outline(hexc("1a1a1e"))
            if k >= 1:
                col = hexc("1a1a1e")
                wob = (f % 2)
                if row == 0:     # !
                    c.rect(11, 4 - wob, 3, 8, hexc("c03028"))
                    c.rect(11, 13 - wob, 3, 2, hexc("c03028"))
                elif row == 1:   # ?
                    c.hline(9, 14, 4, col); c.vline(15, 5, 7, col); c.hline(12, 14, 8, col)
                    c.vline(12, 9, 10, col); c.px(12, 13, col)
                elif row == 2:   # ...
                    for i in range(3):
                        if f >= 4 + i or f == 7:
                            c.rect(6 + i * 5, 10, 2, 2, col)
                elif row == 3:   # heart
                    c.ellipse(9, 8, 3, 3, hexc("c03040")); c.ellipse(15, 8, 3, 3, hexc("c03040"))
                    c.poly([(6, 9), (18, 9), (12, 15)], hexc("c03040"))
                elif row == 4:   # anger
                    for (x, y) in ((8, 6), (15, 6), (8, 13), (15, 13)):
                        c.line(x, y, x + 2, y + 2, hexc("c03028"))
                elif row == 5:   # sweat
                    c.poly([(12, 3), (15, 10), (12, 13), (9, 10)], hexc("70a8d8"))
                elif row == 6:   # silence
                    c.hline(7, 17, 10, col)
                elif row == 7:   # music / static
                    for x in range(6, 19, 2):
                        c.vline(x, 10 - (x * 3 + f) % 5, 10 + (x + f) % 4, col)
            sheet.paste(c, f * 24, row * 24)
    sheet.save("ui/balloons")


ICON_DRAW = {}


def icon(name):
    def deco(fn):
        ICON_DRAW[name] = fn
        return fn
    return deco


@icon("key")
def _key(c):
    c.ellipse(5, 8, 3.5, 3.5, hexc("d8b848")); c.rect(4, 7, 2, 2, (0, 0, 0, 0))
    c.a[7:9, 4:6] = 0
    c.rect(8, 7, 7, 2, hexc("d8b848")); c.rect(12, 9, 2, 3, hexc("d8b848")); c.rect(14, 9, 1, 2, hexc("d8b848"))


@icon("fuse")
def _fuse(c):
    c.box(4, 5, 8, 6, hexc("e0d8c0"), 0.2, -0.3); c.rect(2, 6, 2, 4, hexc("b0b4b8")); c.rect(12, 6, 2, 4, hexc("b0b4b8"))
    c.rect(6, 6, 4, 4, hexc("c03a2a"))


@icon("fuel")
def _fuel(c):
    c.box(4, 4, 9, 11, hexc("b03a2a"), 0.2, -0.35); c.rect(5, 2, 3, 2, hexc("2a2a2a")); c.rect(5, 8, 7, 3, hexc("e0c040"))


@icon("battery")
def _bat(c):
    c.box(5, 3, 6, 12, hexc("2a3a4a"), 0.25, -0.35); c.rect(6, 1, 4, 2, hexc("c0c4c8")); c.rect(5, 7, 6, 3, hexc("d8b848"))


@icon("medicine")
def _med(c):
    c.box(3, 3, 10, 10, hexc("e8eae4"), 0.1, -0.3); c.rect(7, 4, 2, 8, hexc("c83030")); c.rect(4, 7, 8, 2, hexc("c83030"))


@icon("document")
def _doc(c):
    c.rect(3, 2, 10, 12, hexc("e8e2d0")); c.rect(10, 2, 3, 3, hexc("b0a890"))
    for y in (5, 7, 9, 11):
        c.hline(5, 11, y, hexc("8a8478"))


@icon("card")
def _card(c):
    c.box(1, 4, 14, 9, hexc("e0e4e8"), 0.1, -0.3); c.rect(1, 6, 14, 2, hexc("3a6aa0")); c.rect(3, 9, 4, 3, hexc("d0a840"))


@icon("drive")
def _drive(c):
    c.box(2, 4, 11, 8, hexc("3a3e44"), 0.25, -0.4); c.rect(4, 6, 4, 2, hexc("7a9ab0")); c.rect(13, 6, 2, 4, hexc("9a9ea4"))


@icon("coil")
def _coil(c):
    c.rect(4, 4, 8, 10, hexc("a06a30"))
    for y in range(4, 14, 2):
        c.hline(4, 11, y, hexc("d08a40"))
    c.rect(6, 1, 4, 3, hexc("7a7e80"))


@icon("tools")
def _tools(c):
    c.box(2, 6, 12, 8, hexc("a83a2a"), 0.2, -0.35); c.rect(5, 3, 6, 3, hexc("3a3a3a")); c.a[4:6, 6:10] = 0


@icon("flashlight")
def _fl(c):
    c.rect(2, 6, 9, 5, hexc("2a2c30")); c.hline(2, 10, 6, hexc("5a5e64")); c.rect(11, 4, 3, 9, hexc("5a5e64")); c.vline(13, 5, 11, hexc("f0f0c8"))


@icon("radio")
def _radio(c):
    c.box(4, 4, 8, 11, hexc("3a3c34"), 0.2, -0.4); c.rect(5, 5, 6, 4, hexc("1a1c18")); c.vline(10, 0, 4, hexc("9a9a90")); c.px(6, 11, hexc("8ae070"))


@icon("valve")
def _valve(c):
    from px import shaded_wheel
    shaded_wheel(c, 8, 8, 7, 4.6, hexc("b0402e"), spokes=4)


@icon("chart")
def _chart(c):
    c.rect(2, 2, 12, 12, hexc("d0d4cc")); c.line(3, 12, 6, 8, hexc("c03030")); c.line(6, 8, 9, 10, hexc("c03030")); c.line(9, 10, 13, 4, hexc("c03030"))


def icons():
    for name, fn in ICON_DRAW.items():
        c = Canvas(16, 16)
        fn(c)
        c.bevel_regions()
        c.outline(OUT)
        c.selout(maxL=0.3)
        c.save(f"icons/{name}")


def decals():
    rng = random.Random(1)
    import numpy as np
    dried, base_c, wet, gloss = (58, 8, 12), (104, 14, 16), (122, 20, 20), (214, 112, 100)

    def shade_pool(c, alpha=232):
        m = c.a[:, :, 3] > 0
        pad = np.pad(m, 2)
        h, w = m.shape
        d1 = m & ~(pad[1:-3, 2:-2] & pad[3:-1, 2:-2] & pad[2:-2, 1:-3] & pad[2:-2, 3:-1])
        d2 = m & ~d1 & ~(pad[:-4, 2:-2] & pad[4:, 2:-2] & pad[2:-2, :-4] & pad[2:-2, 4:])
        for y, x in zip(*np.nonzero(m)):
            col = dried if d1[y, x] else (base_c if d2[y, x] else wet)
            c.a[y, x] = (*col, alpha)
        # gloss: a short arc of highlight inside the upper-left of each larger body
        core = m & ~d1 & ~d2
        for y, x in zip(*np.nonzero(core)):
            if (not core[y - 1, x] and core[y + 1, x] and x % 3 != 0) or (not core[y, x - 1] and y % 3 == 0):
                if core[y + 1, x] and core[y, x + 1]:
                    c.a[y, x] = (*gloss, alpha)

    for i in range(4):  # blood splats: dried rim, wet core, gloss, satellite drops
        c = Canvas(32, 32)
        cx, cy = 16, 16
        for _ in range(4 + i * 2):
            r = rng.uniform(2, 6)
            ox, oy = rng.uniform(-6, 6), rng.uniform(-6, 6)
            c.ellipse(cx + ox, cy + oy, r * 1.2, r, (*base_c, 255))
        shade_pool(c)
        for _ in range(12):
            a = rng.uniform(0, math.tau)
            L = rng.uniform(9, 15)
            x, y = cx + math.cos(a) * L, cy + math.sin(a) * L
            c.px(x, y, (*dried, 220))
            if rng.random() < 0.4:
                c.px(x + math.cos(a), y + math.sin(a), (*base_c, 220))
        c.save(f"decals/blood{i}")
    c = Canvas(96, 32)    # drag trail: smeared strokes with dried edges, thinning out
    for k, off in enumerate((-4, -1, 2, 5)):
        end = rng.randrange(60, 92)
        for x in range(4, end):
            wv = 2 + int(1.6 * math.sin(x / (6 + k) + k) + 1.0) - int(2.5 * x / end)
            y0 = 16 + off + int(3 * math.sin(x / 13))
            for y in range(y0, y0 + max(1, wv)):
                c.px(x, y, (*base_c, 255))
    shade_pool(c, 215)
    c.save("decals/blood_trail")
    c = Canvas(32, 32)    # hand print
    c.ellipse(16, 20, 5, 6, (100, 12, 10, 200))
    for k, (x, y) in enumerate(((10, 10), (13, 8), (17, 8), (21, 10), (23, 16))):
        c.line(16, 18, x, y, (100, 12, 10, 200))
        c.ellipse(x, y, 1.5, 1.5, (100, 12, 10, 200))
    c.save("decals/handprint")
    for i in range(3):   # papers
        c = Canvas(32, 32)
        for _ in range(3 + i):
            x, y = rng.randrange(2, 20), rng.randrange(4, 22)
            col = shade(hexc("d8d2c0"), -rng.random() * 0.2)
            c.rect(x, y, 10, 8, col)
            c.hline(x + 2, x + 7, y + 3, hexc("8a8478"))
            c.frame(x, y, 10, 8, shade(col, -0.25))
        c.save(f"decals/papers{i}")
    for i in range(2):   # puddles
        c = Canvas(64, 32)
        c.ellipse(32, 16, 26, 9, (40, 50, 56, 120))
        c.ellipse(28, 14, 12, 3, (120, 140, 150, 70))
        c.save(f"decals/puddle{i}")
    c = Canvas(32, 32)   # footprints
    for k in range(4):
        x = 8 + (k % 2) * 10
        y = 26 - k * 7
        c.ellipse(x, y, 2, 3, (60, 16, 12, 150))
    c.save("decals/footprints")
    c = Canvas(64, 32)   # hazard stripes on floor
    for x in range(0, 64):
        for y in range(10, 22):
            col = hexc("b8952e") if ((x + y) // 6) % 2 == 0 else hexc("1d1e22")
            c.px(x, y, (*col[:3], 200))
    c.save("decals/hazard")
    c = Canvas(32, 32)   # floor crack
    x, y = 4, 16
    while x < 30:
        nx, ny = x + rng.randrange(2, 5), y + rng.randrange(-3, 4)
        c.line(x, y, nx, ny, (20, 20, 22, 200))
        x, y = nx, ny
    c.save("decals/crack")
    c = Canvas(32, 32)   # chalk / tape circle
    c.ellipse(16, 16, 12, 9, (220, 220, 210, 150), fill=False)
    c.save("decals/tape_circle")
    c = Canvas(32, 32)   # arrow marker
    c.poly([(8, 12), (18, 12), (18, 8), (26, 16), (18, 24), (18, 20), (8, 20)], (200, 170, 60, 160))
    c.save("decals/arrow")


def jumpscare():
    """Full-screen close-up of the Receiver's dish head (matches the v2 sprite)."""
    c = Canvas(W, H, (6, 3, 4, 255))
    rng = random.Random(9)
    cx, cy = W // 2 + 10, H // 2 + 6
    arr = np.random.default_rng(1).integers(0, 34, (H, W))
    c.a[..., 0] = arr + 8
    c.a[..., 1] = arr // 3
    c.a[..., 2] = arr // 3
    # torn collar / vest at the bottom
    c.poly([(60, H), (150, 290), (260, 275), (cx, 300), (420, 275), (540, 290), (620, H)], hexc("1e2e38"))
    c.poly([(150, H), (190, 292), (230, 288), (215, H)], hexc("b4582a"))
    c.poly([(470, H), (450, 290), (500, 296), (520, H)], hexc("8a4420"))
    c.rect(430, 318, 46, 18, hexc("c8a040"))
    c.rect(434, 322, 38, 10, hexc("8a6a20"))
    for i, ch in enumerate((0, 1)):
        c.rect(440 + i * 14, 324, 8, 6, hexc("2a2010"))
    # wires from the neck
    for k in range(9):
        x0 = cx - 60 + k * 15
        col = (hexc("2a2a2e"), hexc("4a1414"), hexc("1d2a34"))[k % 3]
        pts = [(x0, 300)]
        for j in range(5):
            pts.append((pts[-1][0] + rng.randint(-8, 8), pts[-1][1] + 14))
        for (a1, b1), (a2, b2) in zip(pts, pts[1:]):
            for t in range(3):
                c.line(a1 + t, b1, a2 + t, b2, col)
    # skull behind + dish
    c.ellipse(cx + 14, cy - 6, 172, 160, hexc("23211f"))
    for r in range(158, 0, -2):
        k = r / 158
        c.ellipse(cx, cy, r * 1.06, r, mix(hexc("6a6662"), hexc("1e1c1a"), k ** 1.4))
    for rr in (150, 118, 86, 56):
        for a in np.linspace(0, math.tau, int(rr * 2.2)):
            c.px(cx + math.cos(a) * rr * 1.06, cy + math.sin(a) * rr, hexc("2a2826"))
            c.px(cx + math.cos(a) * rr * 1.06, cy + math.sin(a) * rr + 1, hexc("7a7672"))
    # crack
    x, y = cx - 150, cy + 40
    while x < cx + 40:
        nx, ny = x + rng.randint(8, 16), y + rng.randint(-14, 6)
        for t in range(3):
            c.line(x, y + t, nx, ny + t, hexc("0c0a0a"))
        x, y = nx, ny
    # speaker-grille mouth
    for k in range(6):
        c.rect(cx - 52, cy + 72 + k * 9, 104, 4, hexc("0e0c0c"))
    # antenna wires behind
    for _ in range(22):
        a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
        x0, y0 = cx + math.cos(a) * 150, cy + math.sin(a) * 140
        L = rng.uniform(70, 200)
        bend = rng.uniform(-0.6, 0.6)
        x1, y1 = x0 + math.cos(a) * L * 0.5, y0 + math.sin(a) * L * 0.5
        x2, y2 = x1 + math.cos(a + bend) * L * 0.5, y1 + math.sin(a + bend) * L * 0.5
        for t in range(3):
            col = hexc("2a2a2e") if t else hexc("6a6e72")
            c.line(x0 + t, y0, x1 + t, y1, col)
            c.line(x1 + t, y1, x2 + t, y2, col)
    # the eye
    for r in range(54, 0, -1):
        k = r / 54
        c.ellipse(cx, cy - 6, r, r, mix(hexc("ff7a50"), hexc("1a0404"), k ** 0.55))
    c.ellipse(cx, cy - 6, 10, 10, hexc("ffeede"))
    c.ellipse(cx, cy - 6, 4, 6, hexc("000000"))
    for y in range(0, H, 2):
        c.a[y, :, :3] = (c.a[y, :, :3] * 0.72).astype(np.uint8)
    c.save("pictures/jumpscare")


def title_bg():
    """Title background: corridor perspective with a distant figure under a light."""
    c = Canvas(W, H, (6, 6, 8, 255))
    vx, vy = W // 2, H // 2 - 10
    for y in range(H):
        for x in range(0, W, 1):
            pass
    # floor & walls perspective
    c.poly([(0, H), (W, H), (vx + 40, vy + 20), (vx - 40, vy + 20)], hexc("1c1e22"))
    c.poly([(0, 0), (vx - 40, vy - 30), (vx - 40, vy + 20), (0, H)], hexc("14161a"))
    c.poly([(W, 0), (vx + 40, vy - 30), (vx + 40, vy + 20), (W, H)], hexc("111317"))
    c.poly([(0, 0), (W, 0), (vx + 40, vy - 30), (vx - 40, vy - 30)], hexc("0b0c0e"))
    c.rect(vx - 40, vy - 30, 80, 50, hexc("08090b"))
    # floor lines
    for i in range(1, 12):
        t = (i / 12) ** 2
        y = int(vy + 20 + (H - vy - 20) * t)
        c.hline(int(vx - 40 - (vx - 40) * t), int(vx + 40 + (W - vx - 40) * t), y, hexc("22252a"))
    # door frames along walls
    for i in range(1, 5):
        t = (i / 5) ** 1.6
        x = int(vx - 40 - (vx - 40) * t)
        h = int(50 + (H - 50) * t * 0.9)
        c.rect(x, int(vy + 20 - h * 0.62), max(2, int(14 * t)), int(h * 0.62), hexc("1e2126"))
        x2 = W - x
        c.rect(x2 - max(2, int(14 * t)), int(vy + 20 - h * 0.62), max(2, int(14 * t)), int(h * 0.62), hexc("1a1d22"))
    # light pool at the end
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - vx) / 90) ** 2 + ((yy - (vy + 18)) / 30) ** 2)
    glow = np.clip(1 - d, 0, 1) ** 2
    for i, k in enumerate((150, 120, 90)):
        c.a[..., i] = np.clip(c.a[..., i] + glow * k, 0, 255).astype(np.uint8)
    # figure: the static man - too tall, a long bare neck, no head (the title scene boils live static there)
    fx, fy = vx, vy + 18
    K = hexc("050506")
    c.rect(fx - 3, fy - 16, 2, 16, K)                    # legs
    c.rect(fx + 1, fy - 16, 2, 16, K)
    c.poly([(fx - 6, fy - 34), (fx + 6, fy - 36), (fx + 4, fy - 15), (fx - 4, fy - 15)], K)   # hunched torso
    c.line(fx - 6, fy - 33, fx - 8, fy - 8, K)          # arms hanging to the knees
    c.line(fx + 6, fy - 35, fx + 8, fy - 6, K)
    c.line(fx - 8, fy - 8, fx - 9, fy - 4, K)
    c.line(fx + 8, fy - 6, fx + 10, fy - 2, K)
    c.rect(fx, fy - 52, 2, 18, K)                        # the neck
    # noise and vignette baked
    c.noise(0, 0, W, H, 6, 4)
    c.save("pictures/title_bg")


def app_icon():
    c = Canvas(32, 32, (10, 10, 12, 255))
    c.ellipse(16, 16, 12, 12, hexc("3a3836"))
    c.ellipse(16, 16, 5, 5, hexc("ff3020"))
    c.ellipse(16, 16, 2, 2, hexc("ffe0d0"))
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.45
        c.line(16, 6, 16 + math.cos(a) * 10, 6 + math.sin(a) * 6, hexc("8a8e92"))
    c.save("ui/icon")


def main():
    vignette(); grain(); blood_edge(); interact(); hud_battery(); balloons(); icons(); decals()
    title_bg(); app_icon()      # jumpscare: tools/art/scare_v4.py
    print("ui ok")


if __name__ == "__main__":
    main()
