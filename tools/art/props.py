"""Generate prop sprites (3/4 top-down) + data/db/props.json.

Light comes from the top-left. Each prop is drawn so its bottom edge sits on the bottom of its
footprint. Emissive parts are written to a separate *_glow.png that the engine adds after lighting.
"""
from __future__ import annotations

import json
import math
import random

from px import Canvas, ROOT, hexc, shade, mix

T = 32
SPEC: dict[str, dict] = {}
OUT = hexc("121116")

# palette
STEEL = hexc("6b7178")
STEEL_D = hexc("464b52")
GRAYP = hexc("7d7f80")
BEIGE = hexc("a39a86")
WOOD = hexc("6a4c34")
WOOD_D = hexc("4a3324")
GREENM = hexc("4f6a5e")
BLUEM = hexc("3f5568")
REDM = hexc("7a2e2a")
YEL = hexc("b8952e")
BLACK = hexc("1d1e22")
SCREEN = hexc("1b2a2c")
GLOW_C = hexc("7fd6c8")
GLOW_G = hexc("8cff9a")
GLOW_R = hexc("ff5a48")
GLOW_A = hexc("ffbf5a")
WHITE = hexc("cfd2cc")


BEVEL = True


def save(name, c: Canvas, foot=(1, 1), solid=True, layer="ysort", glow: Canvas | None = None, outline=True):
    if BEVEL and outline:
        c.bevel_regions(hi=0.16, lo=-0.18, spec=0.32, min_size=12, max_busy=0.22)
    if outline:
        c.outline(OUT)
    c.selout()
    c.save(f"props/{name}")
    if glow is not None:
        glow.save(f"props/{name}_glow")
    SPEC[name] = {"foot": list(foot), "solid": solid, "layer": layer}


def block3(c, x, y, w, top_h, front_h, top, front, edge=True):
    """3/4 box: top face (top_h tall) above a front face (front_h tall)."""
    c.rect(x, y, w, top_h, top)
    c.rect(x, y + top_h, w, front_h, front)
    if edge:
        c.hline(x, x + w - 1, y, shade(top, 0.22))
        c.vline(x, y, y + top_h - 1, shade(top, 0.12))
        c.hline(x, x + w - 1, y + top_h, shade(front, 0.18))
        c.hline(x, x + w - 1, y + top_h + front_h - 1, shade(front, -0.45))
        c.vline(x + w - 1, y + top_h, y + top_h + front_h - 1, shade(front, -0.3))
        c.vline(x, y + top_h, y + top_h + front_h - 1, shade(front, 0.08))


def contact_shadow(c, x, y, w, h=4, a=90):
    for i in range(h):
        c.rect(x + i, y + i, w - 2 * i, 1, (0, 0, 0, int(a * (1 - i / h))))


# ----------------------------------------------------------------------
# office
# ----------------------------------------------------------------------
def desk(variant="plain"):
    c = Canvas(64, 52)
    contact_shadow(c, 2, 47, 60)
    block3(c, 1, 14, 62, 16, 20, hexc("7b6a55"), hexc("5a4a3a"))
    # drawers
    for dx in (4, 42):
        c.box(dx, 33, 18, 7, hexc("63523f"), 0.15, -0.3)
        c.hline(dx + 6, dx + 11, 36, hexc("b0a080"))
    c.rect(24, 31, 16, 16, hexc("2a221a"))        # knee space
    c.rect(1, 46, 3, 5, hexc("3a2e22"))
    c.rect(60, 46, 3, 5, hexc("3a2e22"))
    glow = None
    if variant in ("pc", "pc_off", "pc_err"):
        # monitor
        c.box(22, 0, 22, 17, hexc("3a3c40"), 0.2, -0.4)
        c.rect(24, 2, 18, 12, SCREEN)
        c.rect(30, 17, 6, 3, hexc("2c2e32"))
        c.rect(26, 19, 14, 2, hexc("2c2e32"))
        # keyboard + mouse
        c.box(20, 22, 22, 5, hexc("4a4c50"), 0.25, -0.3)
        for k in range(22, 40, 2):
            c.px(k, 24, hexc("2a2c30"))
        c.ellipse(48, 24, 2, 1.5, hexc("4a4c50"))
        glow = Canvas(64, 52)
        if variant == "pc":
            glow.rect(24, 2, 18, 12, (40, 90, 84, 255))
            for ly in range(4, 13, 2):
                glow.hline(26, 26 + random.Random(ly).randrange(6, 14), ly, (110, 200, 180, 255))
        elif variant == "pc_err":
            glow.rect(24, 2, 18, 12, (90, 20, 16, 255))
            glow.hline(26, 39, 7, (255, 110, 90, 255))
            glow.hline(26, 34, 9, (200, 80, 70, 255))
        else:
            glow = None
            c.px(27, 4, hexc("3a4a4c"))
            c.hline(26, 30, 3, hexc("2a3a3c"))
        # papers
        c.rect(6, 16, 10, 7, WHITE)
        c.rect(8, 18, 10, 7, shade(WHITE, -0.08))
        c.hline(10, 16, 20, hexc("8a8c88"))
        c.hline(10, 15, 22, hexc("8a8c88"))
    elif variant == "papers":
        rng = random.Random(4)
        for i in range(6):
            x, y = rng.randrange(4, 50), rng.randrange(15, 25)
            c.rect(x, y, 10, 7, shade(WHITE, -rng.random() * 0.15))
            c.hline(x + 2, x + 7, y + 2, hexc("8a8c88"))
        c.box(48, 8, 10, 14, hexc("2d3a54"), 0.2, -0.3)  # binder
    elif variant == "radio":
        c.box(18, 6, 26, 14, hexc("3a3c34"), 0.2, -0.4)
        c.rect(22, 9, 8, 7, hexc("1a1c18"))
        for yy in range(10, 16, 2):
            c.hline(23, 29, yy, hexc("2c2e28"))
        c.rect(33, 10, 7, 3, hexc("5a6a4a"))
        c.vline(42, 0, 6, hexc("9a9a90"))
        glow = Canvas(64, 52)
        glow.rect(33, 10, 7, 3, (120, 160, 80, 255))
        glow.px(36, 15, (255, 80, 60, 255))
    return c, glow


def chair(facing="up"):
    c = Canvas(32, 40)
    contact_shadow(c, 8, 36, 18, 3)
    base = hexc("2b2d33")
    if facing == "up":     # seen from behind (chair back toward camera)
        c.box(8, 8, 16, 18, hexc("343844"), 0.18, -0.35)
        c.rect(10, 26, 12, 4, hexc("26282e"))
        c.rect(15, 30, 2, 5, base)
        c.hline(9, 23, 35, base)
    else:
        c.box(9, 4, 14, 10, hexc("343844"), 0.18, -0.35)
        c.box(8, 16, 16, 10, hexc("3c4050"), 0.2, -0.35)
        c.rect(15, 26, 2, 8, base)
        c.hline(9, 23, 34, base)
    return c


def locker(state="closed", tint=hexc("5f6b74")):
    c = Canvas(32, 68)
    contact_shadow(c, 1, 64, 30)
    block3(c, 1, 2, 30, 5, 60, shade(tint, 0.1), tint)
    if state == "open":
        c.rect(4, 9, 24, 55, hexc("17181b"))
        c.rect(4, 9, 24, 3, hexc("0d0d10"))
        c.hline(5, 26, 16, hexc("3a3d42"))             # shelf
        c.rect(26, 7, 4, 58, shade(tint, -0.2))          # door edge swung
        c.rect(9, 20, 8, 22, hexc("3d3427"))            # hanging coat
    else:
        c.vline(16, 8, 63, shade(tint, -0.4))
        for dx in (3, 18):
            for vy in range(12, 22, 3):
                c.hline(dx + 2, dx + 9, vy, shade(tint, -0.35))
                c.hline(dx + 2, dx + 9, vy + 1, shade(tint, 0.15))
            c.rect(dx + 9, 34, 2, 7, hexc("c0c4c6"))
            c.px(dx + 9, 34, hexc("eaeaea"))
        c.noise(2, 8, 28, 56, 5, 3)
    return c


def filing():
    c = Canvas(32, 56)
    contact_shadow(c, 1, 52, 30)
    block3(c, 2, 4, 28, 6, 46, hexc("8d8f88"), hexc("6e706b"))
    for i in range(4):
        y = 12 + i * 11
        c.box(5, y, 22, 9, hexc("74766f"), 0.15, -0.35)
        c.rect(12, y + 3, 8, 2, hexc("c7c4b8"))
        c.rect(14, y + 5, 4, 1, hexc("3a3b38"))
    c.noise(2, 4, 28, 46, 4, 7)
    return c


def shelf(fill=True, seed=1):
    c = Canvas(64, 70)
    contact_shadow(c, 1, 66, 62)
    rng = random.Random(seed)
    post = hexc("5a5f66")
    for x in (2, 60):
        c.rect(x, 2, 3, 64, post)
        c.vline(x, 2, 65, shade(post, 0.25))
    for y in (4, 22, 40, 58):
        block3(c, 2, y, 61, 3, 3, shade(post, 0.1), shade(post, -0.15))
        if fill and y < 58:
            x = 6
            while x < 56:
                kind = rng.random()
                w = rng.randrange(8, 15)
                h = rng.randrange(8, 14)
                if x + w > 58:
                    break
                if kind < 0.55:
                    col = mix(hexc("8a6e4c"), hexc("a08860"), rng.random())
                    c.box(x, y + 18 - h, w, h, col, 0.2, -0.3)
                    c.hline(x + 1, x + w - 2, y + 18 - h + h // 2, shade(col, -0.15))
                elif kind < 0.8:
                    col = rng.choice([hexc("3c5a74"), hexc("6a2e2c"), hexc("3a5a3a"), hexc("5a5a5e")])
                    for b in range(0, w - 2, 3):
                        c.box(x + b, y + 18 - h, 3, h, shade(col, rng.uniform(-0.15, 0.15)), 0.2, -0.3)
                else:
                    col = hexc("b8b4a8")
                    c.box(x, y + 18 - 7, w, 7, col, 0.2, -0.3)
                x += w + rng.randrange(1, 4)
    return c


def crate(stack=False, seed=0):
    h = 58 if stack else 38
    c = Canvas(32, h)
    contact_shadow(c, 1, h - 4, 30)
    col = hexc("7a6446")

    def one(y, w=28, x=2):
        block3(c, x, y, w, 8, 22, shade(col, 0.15), col)
        c.frame(x + 2, y + 10, w - 4, 18, shade(col, -0.3))
        c.line(x + 3, y + 11, x + w - 4, y + 27, shade(col, -0.25))
        c.noise(x, y, w, 30, 6, seed + y)
    if stack:
        one(h - 32)
        one(h - 52, 24, 4)
    else:
        one(h - 32)
    return c


def drum(col=hexc("2f4f78"), seed=0):
    c = Canvas(32, 44)
    contact_shadow(c, 3, 40, 26)
    c.rect(5, 10, 22, 30, col)
    for x in range(5, 27):
        k = (x - 5) / 22
        c.vline(x, 10, 39, shade(col, 0.25 - k * 0.6 if k > 0.3 else 0.1 + k * 0.4))
    c.ellipse(16, 10, 11, 5, shade(col, 0.15))
    c.ellipse(16, 10, 9, 3.5, shade(col, -0.1))
    c.ellipse(12, 9, 2, 1, hexc("2a2a2a"))
    for y in (18, 30):
        c.hline(5, 26, y, shade(col, -0.4))
        c.hline(5, 26, y + 1, shade(col, 0.2))
    c.rect(10, 22, 12, 6, hexc("c8b040"))
    c.rect(12, 23, 8, 4, hexc("1a1a1a"))
    c.noise(5, 6, 22, 34, 6, seed)
    return c


def sofa():
    c = Canvas(64, 44)
    contact_shadow(c, 2, 40, 60)
    col = hexc("4c3c3e")
    c.box(2, 4, 60, 16, shade(col, -0.05), 0.15, -0.3)     # back
    c.box(2, 18, 60, 18, col, 0.18, -0.3)                  # seat
    c.box(1, 10, 8, 28, shade(col, -0.08), 0.15, -0.35)    # arms
    c.box(55, 10, 8, 28, shade(col, -0.08), 0.15, -0.35)
    c.vline(32, 19, 34, shade(col, -0.3))
    c.blend(40, 24, (90, 20, 18, 160))
    c.rect(2, 36, 3, 4, hexc("2a2020"))
    c.rect(59, 36, 3, 4, hexc("2a2020"))
    c.noise(1, 4, 62, 34, 4, 9)
    return c


def table(w=64):
    c = Canvas(w, 40)
    contact_shadow(c, 3, 36, w - 6)
    block3(c, 1, 8, w - 2, 16, 4, hexc("8a8a84"), hexc("5a5a56"))
    for x in (4, w - 7):
        c.rect(x, 28, 3, 9, hexc("3a3a3c"))
    return c


def vending():
    c = Canvas(32, 70)
    contact_shadow(c, 1, 66, 30)
    block3(c, 1, 2, 30, 5, 62, hexc("6a2c2a"), hexc("8a3430"))
    c.rect(4, 10, 18, 34, hexc("1c2226"))
    for row in range(4):
        for col_ in range(3):
            c.rect(6 + col_ * 5, 12 + row * 8, 4, 6, [hexc("c0a040"), hexc("4080b0"), hexc("b04040"), hexc("50a050")][(row + col_) % 4])
    c.rect(24, 12, 5, 12, hexc("2a2a2e"))
    c.rect(4, 50, 22, 8, hexc("141414"))
    glow = Canvas(32, 70)
    glow.rect(4, 10, 18, 34, (30, 50, 60, 255))
    glow.rect(25, 13, 3, 3, (60, 220, 120, 255))
    return c, glow


def cooler():
    c = Canvas(32, 52)
    contact_shadow(c, 6, 48, 20)
    c.box(8, 22, 16, 26, hexc("c4c6c0"), 0.15, -0.3)
    c.ellipse(16, 12, 8, 10, hexc("6a9ab8"))
    c.ellipse(13, 9, 3, 5, hexc("a8d0e6"))
    c.rect(11, 20, 10, 3, hexc("8a8a86"))
    c.rect(14, 30, 4, 3, hexc("3a3a3a"))
    return c


def plant():
    c = Canvas(32, 48)
    contact_shadow(c, 8, 44, 16)
    c.poly([(9, 32), (23, 32), (21, 44), (11, 44)], hexc("7a5a40"))
    c.hline(9, 22, 32, hexc("9a7a5a"))
    rng = random.Random(3)
    for i in range(9):
        a = -math.pi / 2 + rng.uniform(-1.2, 1.2)
        L = rng.randrange(10, 22)
        x0, y0 = 16, 32
        x1, y1 = x0 + math.cos(a) * L, y0 + math.sin(a) * L
        c.line(x0, y0, x1, y1, hexc("5a5034"))
        c.line(x1, y1, x1 + rng.choice((-3, 3)), y1 + 4, hexc("6a5c3a"))
    return c


def trash():
    c = Canvas(32, 34)
    contact_shadow(c, 8, 30, 16)
    c.poly([(9, 10), (23, 10), (22, 30), (10, 30)], hexc("4a4e50"))
    c.ellipse(16, 10, 7, 3, hexc("2a2c2e"))
    c.hline(9, 23, 9, hexc("6a6e70"))
    c.rect(12, 6, 6, 4, WHITE)
    return c


# ----------------------------------------------------------------------
# medical
# ----------------------------------------------------------------------
def bed(state="empty"):
    c = Canvas(32, 72)
    contact_shadow(c, 2, 68, 28)
    frame = hexc("9ea4a6")
    c.box(2, 2, 28, 10, shade(frame, -0.1), 0.2, -0.35)        # headboard
    block3(c, 3, 10, 26, 46, 8, hexc("cfd4d0"), hexc("7d8482"))
    c.box(6, 12, 20, 9, hexc("e6e8e2"), 0.1, -0.15)            # pillow
    if state == "body":
        c.poly([(7, 22), (25, 22), (27, 54), (5, 54)], hexc("b8bdb6"))
        c.ellipse(16, 17, 5, 4, hexc("a8aaa0"))
        for y in range(30, 54, 5):
            c.hline(7, 25, y, shade(hexc("b8bdb6"), -0.12))
        c.blend(16, 34, (120, 20, 16, 200))
        c.ellipse(18, 38, 5, 3, (110, 18, 14, 150))
    elif state == "messy":
        c.poly([(5, 26), (27, 30), (27, 56), (5, 56)], hexc("aab0ac"))
        c.ellipse(20, 44, 6, 4, (100, 20, 16, 120))
    else:
        c.rect(5, 26, 22, 30, hexc("b8c2c4"))
        c.hline(5, 26, 26, hexc("dfe4e2"))
    c.rect(4, 64, 3, 6, hexc("5a5e60"))
    c.rect(25, 64, 3, 6, hexc("5a5e60"))
    return c


def iv_stand():
    c = Canvas(32, 60)
    contact_shadow(c, 8, 56, 16, 3)
    c.vline(16, 4, 54, hexc("a0a4a6"))
    c.vline(17, 4, 54, hexc("6a6e70"))
    c.hline(10, 22, 4, hexc("a0a4a6"))
    c.box(18, 6, 7, 12, hexc("bcd8d8"), 0.2, -0.2)
    c.vline(21, 18, 34, hexc("c0c8c8"))
    c.hline(10, 22, 55, hexc("5a5e60"))
    return c


def wheelchair():
    c = Canvas(32, 40)
    contact_shadow(c, 4, 36, 24)
    c.box(9, 8, 14, 12, hexc("2a3a4a"), 0.2, -0.3)
    c.box(9, 18, 14, 8, hexc("34485a"), 0.2, -0.3)
    c.ellipse(7, 28, 3, 8, hexc("2a2a2c"), fill=False)
    c.ellipse(25, 28, 3, 8, hexc("2a2a2c"), fill=False)
    c.vline(7, 20, 36, hexc("8a8e90"))
    c.vline(25, 20, 36, hexc("8a8e90"))
    return c


def med_cabinet():
    c = Canvas(32, 64)
    contact_shadow(c, 1, 60, 30)
    block3(c, 1, 2, 30, 5, 56, hexc("d6d8d2"), hexc("b8bcb6"))
    c.rect(4, 10, 24, 30, hexc("6e8a8e"))
    c.vline(16, 10, 39, hexc("b8bcb6"))
    rng = random.Random(5)
    for sy in (12, 22, 32):
        c.hline(4, 27, sy + 7, hexc("8aa0a2"))
        for x in range(5, 27, 4):
            if rng.random() < 0.7:
                col = rng.choice([hexc("c0a050"), hexc("e0e0d8"), hexc("7a4a3a"), hexc("5a8aa0")])
                c.rect(x, sy + 2, 3, 5, col)
    c.line(5, 11, 12, 18, hexc("a8c4c6"))
    c.box(4, 43, 24, 13, hexc("c6cac4"), 0.15, -0.3)
    c.rect(14, 48, 4, 2, hexc("6a6e6a"))
    c.rect(13, 4, 6, 2, hexc("c03030"))
    return c


def op_table():
    c = Canvas(64, 48)
    contact_shadow(c, 8, 44, 48)
    c.rect(28, 28, 8, 14, hexc("6a6e70"))
    c.hline(18, 46, 42, hexc("5a5e60"))
    block3(c, 4, 8, 56, 14, 6, hexc("4f6f6a"), hexc("37504c"))
    c.blend(30, 14, (110, 20, 16, 200))
    c.ellipse(34, 15, 7, 3, (100, 18, 14, 140))
    # tray
    c.box(50, 2, 12, 6, hexc("b0b4b6"), 0.2, -0.3)
    c.hline(52, 58, 4, hexc("e0e0e0"))
    return c


def curtain():
    c = Canvas(32, 64)
    for x in range(2, 30):
        k = math.sin(x / 2.2)
        col = shade(hexc("8aa8a0"), 0.1 * k)
        c.vline(x, 4, 60 - int(2 * abs(k)), col)
    c.hline(0, 31, 2, hexc("9a9e9e"))
    c.hline(0, 31, 3, hexc("6a6e6e"))
    c.blend(10, 50, (90, 20, 16, 160))
    c.blend(11, 52, (90, 20, 16, 140))
    return c


# ----------------------------------------------------------------------
# tech / research
# ----------------------------------------------------------------------
def server_rack(seed=0):
    c = Canvas(32, 70)
    contact_shadow(c, 1, 66, 30)
    block3(c, 1, 2, 30, 5, 62, hexc("2e3036"), hexc("1f2126"))
    glow = Canvas(32, 70)
    rng = random.Random(seed)
    for y in range(10, 60, 6):
        c.box(4, y, 24, 5, hexc("2c2f36"), 0.15, -0.4)
        for x in range(6, 14, 2):
            if rng.random() < 0.6:
                col = rng.choice([(80, 255, 120, 255), (255, 180, 60, 255), (90, 200, 255, 255)])
                c.px(x, y + 2, shade(col, -0.5))
                glow.px(x, y + 2, col)
        c.hline(16, 26, y + 2, hexc("17181c"))
    return c, glow


def console(w=64, seed=0, state="on"):
    c = Canvas(w, 52)
    contact_shadow(c, 2, 48, w - 4)
    block3(c, 1, 14, w - 2, 14, 22, hexc("50555c"), hexc("3a3e44"))
    glow = Canvas(w, 52)
    # angled screens
    for i, x in enumerate(range(4, w - 16, 20)):
        c.box(x, 0, 18, 16, hexc("2c2f34"), 0.2, -0.4)
        c.rect(x + 2, 2, 14, 11, SCREEN)
        if state == "on":
            col = [(70, 180, 160, 255), (200, 160, 70, 255), (90, 140, 210, 255)][(i + seed) % 3]
            glow.rect(x + 2, 2, 14, 11, shade(col, -0.65))
            rng = random.Random(seed + i)
            for ly in range(4, 12, 2):
                glow.hline(x + 3, x + 3 + rng.randrange(4, 12), ly, col)
        elif state == "red":
            glow.rect(x + 2, 2, 14, 11, (80, 10, 10, 255))
            glow.hline(x + 4, x + 13, 7, (255, 80, 60, 255))
    # buttons
    rng = random.Random(seed * 3)
    for x in range(5, w - 5, 4):
        for y in (18, 22):
            col = rng.choice([hexc("c04030"), hexc("30a050"), hexc("c0a030"), hexc("6a6e74")])
            c.px(x, y, col)
            if state != "off" and rng.random() < 0.3:
                glow.px(x, y, shade(col, 0.4))
    c.box(w // 2 - 8, 31, 16, 6, hexc("2c2f34"), 0.2, -0.3)
    return c, (glow if state != "off" else None)


def terminal(state="on"):
    c = Canvas(32, 54)
    contact_shadow(c, 3, 50, 26)
    block3(c, 3, 20, 26, 6, 24, hexc("4a4e54"), hexc("363a40"))
    c.box(5, 0, 22, 20, hexc("2a2d32"), 0.2, -0.4)
    c.rect(7, 2, 18, 14, SCREEN)
    glow = None
    if state in ("on", "red"):
        glow = Canvas(32, 54)
        col = (90, 220, 170, 255) if state == "on" else (255, 90, 70, 255)
        glow.rect(7, 2, 18, 14, shade(col, -0.7))
        for ly in range(4, 15, 2):
            glow.hline(8, 8 + random.Random(ly).randrange(5, 15), ly, col)
    c.box(8, 28, 16, 4, hexc("2a2d32"), 0.2, -0.3)
    return c, glow


def lab_table(seed=0):
    c = Canvas(64, 44)
    contact_shadow(c, 2, 40, 60)
    block3(c, 1, 12, 62, 14, 14, hexc("d0d4d0"), hexc("5a6a6e"))
    for x in (3, 58):
        c.rect(x, 40, 3, 3, hexc("3a3a3c"))
    rng = random.Random(seed)
    glow = Canvas(64, 44)
    x = 4
    while x < 56:
        k = rng.random()
        if k < 0.35:   # beaker
            col = rng.choice([(90, 200, 120), (200, 80, 70), (90, 150, 210)])
            c.rect(x, 4, 6, 10, hexc("b8d0d4", 160))
            c.rect(x + 1, 9, 4, 5, (*col, 255))
            glow.rect(x + 1, 9, 4, 3, (col[0] // 3, col[1] // 3, col[2] // 3, 255))
            x += 8
        elif k < 0.6:  # microscope
            c.rect(x + 2, 2, 3, 10, hexc("3a3c40"))
            c.rect(x, 10, 8, 3, hexc("2a2c30"))
            c.rect(x + 3, 0, 4, 3, hexc("5a5c60"))
            x += 10
        elif k < 0.8:  # papers
            c.rect(x, 13, 9, 7, WHITE)
            x += 11
        else:
            x += 6
    return c, glow


def tank(state="full"):
    c = Canvas(32, 74)
    contact_shadow(c, 2, 70, 28)
    c.box(3, 60, 26, 10, hexc("3a3e44"), 0.2, -0.4)
    c.box(3, 2, 26, 8, hexc("3a3e44"), 0.2, -0.4)
    glow = Canvas(32, 74)
    if state == "broken":
        c.rect(5, 10, 22, 50, hexc("1a2a28"))
        c.poly([(5, 10), (12, 10), (8, 30), (5, 24)], hexc("8ab0b0", 120))
        c.poly([(27, 60), (27, 40), (22, 50)], hexc("8ab0b0", 120))
        for i in range(10):
            c.px(6 + i * 2, 59, hexc("a8d0d0"))
    else:
        c.rect(5, 10, 22, 50, hexc("1f4a40"))
        for y in range(10, 60):
            glow.hline(5, 26, y, (20, 70 + (y % 7) * 3, 55, 255))
        # silhouette inside
        c.ellipse(16, 22, 4, 5, hexc("0f2620"))
        c.rect(13, 26, 7, 18, hexc("0f2620"))
        c.line(13, 28, 9, 40, hexc("0f2620"))
        c.line(19, 28, 23, 42, hexc("0f2620"))
        c.rect(14, 44, 2, 12, hexc("0f2620"))
        c.rect(17, 44, 2, 12, hexc("0f2620"))
        for b in range(5):
            c.px(8 + b * 4, 50 - b * 7, hexc("8ad0b0"))
        c.vline(7, 12, 58, hexc("6aa898", 120))
    return c, glow


def obs_chair():
    c = Canvas(32, 48)
    contact_shadow(c, 4, 44, 24)
    c.box(8, 2, 16, 22, hexc("3a3e44"), 0.2, -0.4)
    c.box(6, 22, 20, 10, hexc("44484e"), 0.2, -0.4)
    c.rect(14, 32, 4, 10, hexc("2a2c30"))
    c.hline(8, 24, 42, hexc("2a2c30"))
    # restraints + head cage with wires
    c.rect(6, 25, 3, 3, hexc("6a4a2a"))
    c.rect(23, 25, 3, 3, hexc("6a4a2a"))
    c.ellipse(16, 4, 9, 5, hexc("8a8e92"), fill=False)
    for x in (9, 16, 23):
        c.line(x, 2, x - 6 + (x - 9), -6, hexc("2a2a2e"))
    return c


def speaker():
    """Wall-mounted broadcast speaker (place on wall face, layer below)."""
    c = Canvas(32, 32)
    c.box(6, 6, 20, 18, hexc("5a5c58"), 0.2, -0.4)
    for y in range(9, 22, 3):
        c.hline(9, 22, y, hexc("2a2a28"))
    c.rect(14, 2, 4, 4, hexc("3a3a3a"))
    return c


# ----------------------------------------------------------------------
# industrial
# ----------------------------------------------------------------------
def generator(state="off"):
    c = Canvas(96, 84)
    contact_shadow(c, 2, 80, 92, 5)
    body = hexc("5a6650")
    block3(c, 2, 10, 92, 18, 48, shade(body, 0.05), body)
    c.box(4, 60, 88, 18, hexc("2e3030"), 0.15, -0.4)       # skid base
    # engine block detail
    c.box(8, 30, 34, 26, shade(body, -0.1), 0.2, -0.35)
    for y in range(33, 54, 3):
        c.hline(11, 38, y, shade(body, -0.35))
    c.ellipse(64, 40, 14, 14, hexc("3a3e3c"))
    c.ellipse(64, 40, 11, 11, hexc("4c524e"))
    for a in range(0, 360, 30):
        r = math.radians(a)
        c.line(64, 40, 64 + math.cos(r) * 10, 40 + math.sin(r) * 10, hexc("2a2e2c"))
    c.ellipse(64, 40, 3, 3, hexc("8a8e88"))
    # exhaust stack
    c.box(80, 0, 10, 20, hexc("4a4a48"), 0.2, -0.35)
    c.rect(82, 0, 6, 3, hexc("1a1a1a"))
    # control box
    c.box(44, 14, 14, 12, hexc("3a3e44"), 0.2, -0.4)
    glow = Canvas(96, 84)
    c.px(48, 18, hexc("602020"))
    c.px(52, 18, hexc("206020"))
    if state == "on":
        glow.px(52, 18, (90, 255, 120, 255))
        glow.rect(46, 21, 10, 3, (120, 200, 90, 255))
    else:
        glow.px(48, 18, (255, 70, 50, 255))
    c.rect(10, 62, 76, 2, YEL)
    for x in range(10, 86, 6):
        c.rect(x, 62, 3, 2, BLACK)
    c.noise(2, 10, 92, 68, 5, 12)
    return c, glow


def fuel_tank():
    c = Canvas(64, 48)
    contact_shadow(c, 2, 44, 60)
    col = hexc("8a6a2a")
    c.rect(4, 10, 56, 28, col)
    for y in range(10, 38):
        k = (y - 10) / 28
        c.hline(4, 59, y, shade(col, 0.3 - k * 0.7))
    c.ellipse(4, 24, 3, 14, shade(col, -0.2))
    c.ellipse(60, 24, 3, 14, shade(col, -0.4))
    c.rect(10, 38, 4, 8, hexc("3a3a3a"))
    c.rect(50, 38, 4, 8, hexc("3a3a3a"))
    c.rect(22, 18, 20, 8, hexc("c03a2a"))
    c.hline(24, 39, 21, hexc("e0d0b0"))
    c.hline(24, 34, 23, hexc("e0d0b0"))
    return c


def valve(col=hexc("a03a2a")):
    c = Canvas(32, 44)
    contact_shadow(c, 6, 40, 20)
    c.rect(13, 20, 6, 20, hexc("5a5e60"))
    c.vline(13, 20, 39, hexc("8a8e90"))
    c.rect(4, 32, 24, 7, hexc("4a4e50"))
    c.hline(4, 27, 32, hexc("7a7e80"))
    c.ellipse(16, 14, 11, 8, col, fill=False)
    c.ellipse(16, 14, 10, 7, col, fill=False)
    c.line(6, 14, 26, 14, col)
    c.line(16, 7, 16, 21, col)
    c.ellipse(16, 14, 2, 2, shade(col, 0.3))
    return c


def pump(state="off"):
    c = Canvas(64, 56)
    contact_shadow(c, 2, 52, 60)
    c.box(2, 38, 60, 14, hexc("2e3030"), 0.15, -0.4)
    c.rect(6, 14, 30, 26, hexc("3a5a7a"))
    for y in range(14, 40):
        c.hline(6, 35, y, shade(hexc("3a5a7a"), 0.25 - (y - 14) / 26 * 0.6))
    c.ellipse(6, 27, 3, 13, hexc("2a4a6a"))
    c.box(38, 18, 20, 20, hexc("4a5056"), 0.2, -0.4)
    c.ellipse(48, 28, 7, 7, hexc("1e2226"))
    c.ellipse(48, 28, 6, 6, hexc("d0d0c8"))
    glow = Canvas(64, 56)
    needle = -2.2 if state == "off" else -0.9
    c.line(48, 28, 48 + math.cos(needle) * 5, 28 + math.sin(needle) * 5, hexc("c03020"))
    c.rect(18, 4, 6, 10, hexc("5a5e60"))
    c.rect(14, 2, 14, 4, hexc("6a6e70"))
    if state == "on":
        glow.rect(40, 20, 4, 2, (90, 255, 120, 255))
    else:
        glow.rect(40, 20, 4, 2, (255, 80, 60, 255))
    return c, glow


def panel_wall(state="off"):
    """Wall electrical panel (on face)."""
    c = Canvas(32, 40)
    c.box(4, 4, 24, 32, hexc("7a7c70"), 0.2, -0.4)
    c.rect(7, 8, 18, 22, hexc("5a5c52"))
    for y in range(10, 28, 5):
        c.rect(9, y, 4, 3, hexc("2a2a28"))
        c.rect(15, y, 8, 3, hexc("e0dcc8"))
    c.poly([(16, 31), (20, 31), (18, 35)], YEL)
    glow = Canvas(32, 40)
    col = (90, 255, 120, 255) if state == "on" else (255, 70, 50, 255)
    glow.px(25, 7, col)
    glow.px(26, 7, col)
    return c, glow


def pipes_h():
    c = Canvas(32, 32)
    for y0, col in ((6, hexc("6a5a48")), (16, hexc("4a5a68"))):
        c.rect(0, y0, 32, 7, col)
        c.hline(0, 31, y0, shade(col, 0.3))
        c.hline(0, 31, y0 + 1, shade(col, 0.15))
        c.hline(0, 31, y0 + 6, shade(col, -0.45))
    c.rect(12, 4, 5, 11, hexc("7a6a58"))
    return c


def cable_floor(seed=0):
    c = Canvas(32, 32)
    rng = random.Random(seed)
    for k in range(3):
        y = rng.randrange(8, 24)
        col = [hexc("1a1a1e"), hexc("2a1414"), hexc("14202a")][k]
        pts = []
        for x in range(0, 33, 4):
            y += rng.choice((-1, 0, 1))
            pts.append((x, y))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            c.line(x0, y0, x1, y1, col)
            c.line(x0, y0 + 1, x1, y1 + 1, shade(col, 0.2))
    return c


# ----------------------------------------------------------------------
# doors / structural (used as event images)
# ----------------------------------------------------------------------
def door(kind="metal", state="closed"):
    c = Canvas(32, 64)
    frame = {"metal": hexc("4a4e54"), "office": hexc("5a4a38"), "lab": hexc("8a9496"),
             "med": hexc("9aaaa4"), "security": hexc("3a3e44"), "heavy": hexc("3e4246")}[kind]
    leaf = {"metal": hexc("6a7078"), "office": hexc("7a5e40"), "lab": hexc("b0b8ba"),
            "med": hexc("c0ccc6"), "security": hexc("54606a"), "heavy": hexc("5c5a4e")}[kind]
    c.rect(2, 6, 28, 58, frame)
    c.vline(2, 6, 63, shade(frame, 0.2))
    c.hline(2, 29, 6, shade(frame, 0.25))
    if state == "open":
        c.rect(5, 9, 22, 55, hexc("0a0a0c"))
        c.rect(5, 9, 22, 6, hexc("050506"))
        c.rect(5, 9, 3, 55, shade(leaf, -0.3))
    else:
        c.rect(5, 9, 22, 55, leaf)
        c.vline(5, 9, 63, shade(leaf, 0.18))
        c.vline(26, 9, 63, shade(leaf, -0.3))
        if kind in ("lab", "med"):
            c.vline(16, 9, 63, shade(leaf, -0.35))
            c.rect(8, 16, 6, 14, hexc("3a4a50"))
            c.rect(18, 16, 6, 14, hexc("3a4a50"))
            c.hline(8, 13, 16, hexc("8aa0a8"))
            c.hline(18, 23, 16, hexc("8aa0a8"))
        elif kind == "heavy":
            for y in range(14, 60, 8):
                c.hline(6, 25, y, shade(leaf, -0.3))
                c.hline(6, 25, y + 1, shade(leaf, 0.15))
            c.rect(6, 34, 20, 4, YEL)
            for x in range(6, 26, 4):
                c.rect(x, 34, 2, 4, BLACK)
        else:
            c.rect(9, 14, 14, 10, shade(leaf, -0.12))
            c.frame(9, 14, 14, 10, shade(leaf, -0.3))
            c.rect(22, 38, 3, 6, hexc("c8c8c0"))
            c.px(22, 38, hexc("f0f0e8"))
        c.noise(5, 9, 22, 55, 4, 3)
    c.rect(2, 62, 28, 2, shade(frame, -0.5))
    return c


def elevator(state="closed"):
    c = Canvas(64, 64)
    frame = hexc("5a5e64")
    c.rect(2, 4, 60, 60, frame)
    c.hline(2, 61, 4, shade(frame, 0.3))
    c.rect(6, 4, 52, 6, hexc("2a2c30"))
    if state == "open":
        c.rect(8, 12, 48, 52, hexc("1c1a18"))
        c.rect(8, 12, 48, 4, hexc("c0b890"))
        c.rect(10, 18, 44, 44, hexc("3a3630"))
        c.rect(8, 12, 4, 52, hexc("8a8e94"))
        c.rect(52, 12, 4, 52, hexc("8a8e94"))
    else:
        c.rect(8, 12, 48, 52, hexc("8a8e94"))
        c.vline(32, 12, 63, hexc("4a4e54"))
        c.vline(33, 12, 63, hexc("b0b4ba"))
        for x in range(10, 56, 6):
            c.vline(x, 14, 62, shade(hexc("8a8e94"), 0.08 if x % 12 else -0.06))
        c.noise(8, 12, 48, 52, 4, 1)
    c.rect(28, 5, 8, 4, hexc("111111"))
    return c


def hide_locker(state):
    return locker(state, hexc("566270"))


# ----------------------------------------------------------------------
# signal / horror
# ----------------------------------------------------------------------
def pod(state="sealed"):
    c = Canvas(64, 88)
    contact_shadow(c, 4, 84, 56)
    c.ellipse(32, 78, 28, 8, hexc("2a2e34"))
    c.ellipse(32, 76, 26, 6, hexc("3a3e46"))
    glow = Canvas(64, 88)
    if state == "broken":
        c.rect(10, 18, 44, 58, hexc("0e1416"))
        c.poly([(10, 18), (22, 18), (14, 40)], hexc("9ab8c0", 120))
        c.poly([(54, 76), (54, 48), (44, 66)], hexc("9ab8c0", 120))
        for i in range(12):
            c.px(12 + i * 3, 75 - (i % 3), hexc("b0d0d8"))
        c.ellipse(32, 70, 12, 3, (120, 20, 16, 150))
    else:
        c.rect(10, 18, 44, 58, hexc("1a3036"))
        for y in range(18, 76):
            glow.hline(10, 53, y, (10, 30 + (y % 9) * 3, 40, 255))
        c.vline(14, 20, 74, hexc("8ab8c0", 130))
    c.ellipse(32, 16, 24, 8, hexc("4a4e56"))
    c.ellipse(32, 14, 20, 5, hexc("5a5e66"))
    for x in (8, 56):
        c.rect(x - 2, 14, 4, 64, hexc("5a5e66"))
    return c, glow


def core():
    c = Canvas(96, 112)
    contact_shadow(c, 4, 106, 88, 6)
    c.box(4, 84, 88, 22, hexc("24272d"), 0.15, -0.4)
    glow = Canvas(96, 112)
    # pillars
    for x in (10, 74):
        c.box(x, 10, 12, 76, hexc("30343c"), 0.18, -0.4)
        for y in range(16, 82, 8):
            c.px(x + 6, y, hexc("5a3030"))
            glow.px(x + 6, y, (255, 70, 60, 255))
    # central coil
    for i, y in enumerate(range(18, 84, 5)):
        w = 22 + int(6 * math.sin(i / 2))
        c.ellipse(48, y, w, 3, hexc("6a4a2a"))
        c.ellipse(48, y - 1, w - 2, 2, hexc("a07a40"))
    c.ellipse(48, 14, 18, 10, hexc("1a1c22"))
    c.ellipse(48, 13, 14, 7, hexc("2e3a40"))
    for r in range(14, 2, -2):
        glow.ellipse(48, 13, r, r * 0.5, (40 + (14 - r) * 12, 90 + (14 - r) * 10, 100 + (14 - r) * 10, 255))
    # antenna
    c.vline(48, 0, 6, hexc("8a8e94"))
    c.px(48, 0, hexc("ff5040"))
    glow.px(48, 0, (255, 90, 70, 255))
    return c, glow


def corpse(variant=0):
    c = Canvas(48, 32)
    suit = [hexc("3a4a5a"), hexc("d0d4cc"), hexc("4a5a3a")][variant % 3]
    skin = hexc("a89a88")
    # body lying horizontally
    c.ellipse(24, 26, 20, 4, (90, 14, 10, 160))
    c.rect(12, 16, 22, 10, suit)
    c.hline(12, 33, 16, shade(suit, 0.2))
    c.rect(34, 18, 10, 4, suit)
    c.rect(34, 22, 10, 4, shade(suit, -0.15))
    c.ellipse(8, 20, 5, 5, skin)
    c.ellipse(7, 18, 4, 3, hexc("3a2e24"))
    c.rect(14, 26, 6, 3, skin)
    c.line(20, 14, 26, 9, suit)
    c.px(27, 8, skin)
    return c, None


def bodybag():
    c = Canvas(48, 24)
    c.ellipse(24, 14, 21, 7, hexc("1e2024"))
    c.ellipse(23, 12, 19, 5, hexc("2c2e34"))
    c.hline(8, 40, 12, hexc("5a5c62"))
    return c


def radio_floor():
    c = Canvas(32, 32)
    c.box(9, 14, 14, 12, hexc("3a3c34"), 0.2, -0.4)
    c.rect(11, 16, 6, 6, hexc("1a1c18"))
    c.vline(21, 6, 14, hexc("9a9a90"))
    c.px(19, 18, hexc("5a6a4a"))
    glow = Canvas(32, 32)
    glow.px(19, 18, (140, 255, 120, 255))
    glow.px(19, 19, (60, 140, 60, 255))
    return c, glow


def pickup(kind):
    """Small floor item sparkle sprites (16-ish px centered in 32)."""
    c = Canvas(32, 32)
    if kind == "key":
        c.ellipse(12, 18, 4, 4, hexc("c8a848"))
        c.a[17:20, 11:14] = 0
        c.rect(15, 17, 10, 2, hexc("c8a848"))
        c.rect(21, 19, 2, 3, hexc("c8a848"))
        c.rect(24, 19, 1, 2, hexc("c8a848"))
    elif kind == "fuse":
        c.box(10, 14, 12, 8, hexc("d8d0b8"), 0.2, -0.3)
        c.rect(8, 16, 2, 4, hexc("b0b4b8"))
        c.rect(22, 16, 2, 4, hexc("b0b4b8"))
        c.rect(13, 16, 6, 4, hexc("c03a2a"))
    elif kind == "fuel":
        c.box(10, 10, 12, 16, hexc("b03a2a"), 0.2, -0.35)
        c.rect(12, 7, 4, 3, hexc("2a2a2a"))
        c.rect(17, 7, 4, 2, hexc("8a8a8a"))
        c.rect(12, 15, 8, 5, hexc("e0c040"))
    elif kind == "battery":
        c.box(12, 12, 8, 14, hexc("2a3a4a"), 0.2, -0.35)
        c.rect(14, 10, 4, 2, hexc("b0b4b8"))
        c.rect(12, 16, 8, 3, hexc("c8a848"))
    elif kind == "medicine":
        c.box(10, 12, 12, 12, hexc("e0e2dc"), 0.15, -0.3)
        c.rect(15, 14, 2, 8, hexc("c03030"))
        c.rect(12, 17, 8, 2, hexc("c03030"))
    elif kind == "document":
        c.rect(9, 11, 14, 17, hexc("d8d2c0"))
        c.rect(11, 9, 14, 17, hexc("e8e2d0"))
        for y in range(12, 24, 3):
            c.hline(13, 22, y, hexc("8a8478"))
    elif kind == "card":
        c.box(9, 14, 16, 10, hexc("e0e4e8"), 0.1, -0.3)
        c.rect(9, 16, 16, 2, hexc("3a6aa0"))
        c.rect(11, 19, 5, 3, hexc("c0a040"))
    elif kind == "drive":
        c.box(10, 13, 13, 10, hexc("3a3e44"), 0.2, -0.4)
        c.rect(12, 15, 4, 2, hexc("6a8aa0"))
        c.rect(23, 16, 2, 4, hexc("8a8e94"))
    elif kind == "coil":
        c.rect(10, 12, 12, 14, hexc("a06a30"))
        for y in range(12, 26, 2):
            c.hline(10, 21, y, hexc("c88a40"))
        c.rect(14, 8, 4, 4, hexc("6a6e70"))
    elif kind == "flashlight":
        c.rect(8, 15, 14, 6, hexc("2a2c30"))
        c.hline(8, 21, 15, hexc("4a4e54"))
        c.rect(22, 13, 4, 10, hexc("4a4e54"))
        c.rect(25, 14, 1, 8, hexc("e0e0c0"))
    elif kind == "tools":
        c.box(8, 14, 16, 10, hexc("a03a2a"), 0.2, -0.35)
        c.rect(13, 11, 6, 3, hexc("3a3a3a"))
    c.bevel_regions()
    c.outline(OUT)
    c.selout(maxL=0.3)
    return c


# ----------------------------------------------------------------------
# wall decor (layer below, placed on wall face cells)
# ----------------------------------------------------------------------
def wall_sign(text_color, bg, glyph="exit"):
    c = Canvas(32, 32)
    c.box(4, 10, 24, 12, bg, 0.2, -0.4)
    glow = Canvas(32, 32)
    if glyph == "exit":
        glow.rect(5, 11, 22, 10, (20, 90, 40, 255))
        for x in (8, 12, 16, 20, 24):
            glow.vline(x, 13, 19, (90, 255, 130, 255))
        glow.hline(7, 25, 13, (90, 255, 130, 255))
    return c, glow


def poster(seed=0):
    c = Canvas(32, 32)
    rng = random.Random(seed)
    col = rng.choice([hexc("b8b0a0"), hexc("a8b8b0"), hexc("c0a890")])
    c.rect(7, 4, 18, 24, col)
    c.rect(9, 7, 14, 8, shade(col, -0.3))
    for y in range(18, 26, 2):
        c.hline(9, 9 + rng.randrange(6, 14), y, shade(col, -0.45))
    c.px(7, 4, hexc("c03030"))
    if seed % 2:
        c.a[4:10, 22:25] = 0
    return c


def clock():
    c = Canvas(32, 32)
    c.ellipse(16, 14, 9, 9, hexc("2a2c30"))
    c.ellipse(16, 14, 8, 8, hexc("d8d6cc"))
    c.line(16, 14, 16, 8, hexc("1a1a1a"))
    c.line(16, 14, 21, 16, hexc("1a1a1a"))
    c.px(16, 14, hexc("c03030"))
    return c


def vent():
    c = Canvas(32, 32)
    c.box(5, 8, 22, 16, hexc("6a6e72"), 0.2, -0.4)
    for y in range(11, 22, 3):
        c.hline(7, 24, y, hexc("2a2c30"))
        c.hline(7, 24, y + 1, hexc("8a8e92"))
    return c


def extinguisher():
    c = Canvas(32, 32)
    c.rect(12, 8, 8, 20, hexc("b02a22"))
    c.vline(13, 9, 27, hexc("e05a4a"))
    c.rect(13, 4, 6, 4, hexc("2a2a2a"))
    c.line(19, 6, 23, 14, hexc("2a2a2a"))
    c.rect(13, 14, 6, 5, hexc("e0e0d8"))
    return c


def emergency_light():
    c = Canvas(32, 32)
    c.box(8, 6, 16, 8, hexc("5a5e60"), 0.2, -0.4)
    c.rect(10, 8, 12, 4, hexc("6a2a24"))
    glow = Canvas(32, 32)
    glow.rect(10, 8, 12, 4, (255, 70, 50, 255))
    return c, glow


def window_obs():
    """Observation window on wall (2 tiles wide), dark glass."""
    c = Canvas(64, 32)
    c.box(2, 2, 60, 26, hexc("5a5e64"), 0.25, -0.4)
    c.rect(5, 5, 54, 20, hexc("0e1418"))
    c.line(8, 6, 18, 22, hexc("2a3a44"))
    c.line(12, 6, 22, 22, hexc("1e2a32"))
    c.vline(32, 5, 24, hexc("5a5e64"))
    return c


def board():
    c = Canvas(64, 32)
    c.box(4, 4, 56, 24, hexc("6a5a40"), 0.2, -0.4)
    c.rect(7, 7, 50, 18, hexc("9a8a6a"))
    rng = random.Random(9)
    for i in range(7):
        x, y = rng.randrange(8, 48), rng.randrange(8, 18)
        c.rect(x, y, 8, 7, shade(WHITE, -rng.random() * 0.2))
        c.px(x + 3, y, hexc("c03030"))
    c.line(20, 12, 44, 18, hexc("a02020"))
    return c


def camera_cctv():
    c = Canvas(32, 32)
    c.rect(8, 6, 4, 6, hexc("4a4e52"))
    c.box(10, 10, 14, 7, hexc("d0d2cc"), 0.2, -0.35)
    c.rect(22, 11, 3, 5, hexc("1a1a1a"))
    glow = Canvas(32, 32)
    glow.px(13, 12, (255, 60, 40, 255))
    return c, glow


def blood_writing():
    c = Canvas(64, 32)
    rng = random.Random(11)
    # scrawled "11" and tally marks
    for x0 in (10, 18):
        for y in range(6, 24):
            c.blend(x0 + rng.choice((0, 0, 1)), y, (120, 14, 10, 220))
    for i in range(5):
        x = 30 + i * 5
        c.line(x, 8, x + 1, 22, (110, 14, 10, 200))
    c.line(28, 18, 54, 10, (110, 14, 10, 200))
    for _ in range(10):
        x = rng.randrange(8, 56)
        for y in range(22, 22 + rng.randrange(2, 9)):
            c.blend(x, y, (100, 12, 8, 160))
    return c


# ----------------------------------------------------------------------
def main():
    random.seed(1)
    d, g = desk("pc");          save("desk_pc", d, (2, 1), glow=g)
    d, g = desk("pc_off");      save("desk_pc_off", d, (2, 1))
    d, g = desk("pc_err");      save("desk_pc_err", d, (2, 1), glow=g)
    d, g = desk("papers");      save("desk_papers", d, (2, 1))
    d, g = desk("radio");       save("desk_radio", d, (2, 1), glow=g)
    d, g = desk("plain");       save("desk", d, (2, 1))
    save("chair_up", chair("up"), (1, 1), solid=False)
    save("chair_down", chair("down"), (1, 1), solid=False)
    save("locker", locker(), (1, 1))
    save("locker_open", locker("open"), (1, 1))
    save("filing", filing(), (1, 1))
    save("shelf", shelf(True, 1), (2, 1))
    save("shelf_b", shelf(True, 7), (2, 1))
    save("shelf_empty", shelf(False), (2, 1))
    save("crate", crate(False, 1), (1, 1))
    save("crate_stack", crate(True, 2), (1, 1))
    save("drum_blue", drum(hexc("2f4f78"), 1), (1, 1))
    save("drum_red", drum(hexc("7a2a24"), 2), (1, 1))
    save("drum_yellow", drum(hexc("9a7a22"), 3), (1, 1))
    save("sofa", sofa(), (2, 1))
    save("table", table(64), (2, 1))
    save("table_small", table(32), (1, 1))
    v, g = vending();           save("vending", v, (1, 1), glow=g)
    save("cooler", cooler(), (1, 1))
    save("plant", plant(), (1, 1))
    save("trash", trash(), (1, 1))
    save("bed", bed("empty"), (1, 2))
    save("bed_messy", bed("messy"), (1, 2))
    save("bed_body", bed("body"), (1, 2))
    save("iv_stand", iv_stand(), (1, 1))
    save("wheelchair", wheelchair(), (1, 1))
    save("med_cabinet", med_cabinet(), (1, 1))
    save("op_table", op_table(), (2, 1))
    save("curtain", curtain(), (1, 1), solid=True)
    for i in range(3):
        s, g = server_rack(i);  save(f"server{i}", s, (1, 1), glow=g)
    s, g = console(64, 0, "on");   save("console", s, (2, 1), glow=g)
    s, g = console(64, 1, "off");  save("console_off", s, (2, 1))
    s, g = console(96, 2, "on");   save("console_wide", s, (3, 1), glow=g)
    s, g = console(96, 3, "red");  save("console_red", s, (3, 1), glow=g)
    s, g = terminal("on");         save("terminal", s, (1, 1), glow=g)
    s, g = terminal("off");        save("terminal_off", s, (1, 1))
    s, g = terminal("red");        save("terminal_red", s, (1, 1), glow=g)
    for i in range(2):
        s, g = lab_table(i);    save(f"lab_table{i}", s, (2, 1), glow=g)
    s, g = tank("full");        save("tank", s, (1, 1), glow=g)
    s, g = tank("broken");      save("tank_broken", s, (1, 1))
    save("obs_chair", obs_chair(), (1, 1))
    save("speaker", speaker(), (1, 1), solid=False, layer="below")
    s, g = generator("off");    save("generator", s, (3, 2), glow=g)
    s, g = generator("on");     save("generator_on", s, (3, 2), glow=g)
    save("fuel_tank", fuel_tank(), (2, 1))
    save("valve_red", valve(hexc("a03a2a")), (1, 1))
    save("valve_blue", valve(hexc("2a5aa0")), (1, 1))
    s, g = pump("off");         save("pump", s, (2, 1), glow=g)
    s, g = pump("on");          save("pump_on", s, (2, 1), glow=g)
    s, g = panel_wall("off");   save("panel_wall", s, (1, 1), solid=False, layer="below", glow=g)
    s, g = panel_wall("on");    save("panel_wall_on", s, (1, 1), solid=False, layer="below", glow=g)
    save("pipes_h", pipes_h(), (1, 1), solid=False, layer="below", outline=False)
    for i in range(3):
        save(f"cable{i}", cable_floor(i), (1, 1), solid=False, layer="below", outline=False)
    for k in ("metal", "office", "lab", "med", "security", "heavy"):
        save(f"door_{k}", door(k, "closed"), (1, 1), layer="below")
        save(f"door_{k}_open", door(k, "open"), (1, 1), layer="below")
    save("elevator", elevator("closed"), (2, 1), layer="below")
    save("elevator_open", elevator("open"), (2, 1), layer="below")
    s, g = pod("sealed");       save("pod", s, (2, 1), glow=g)
    s, g = pod("broken");       save("pod_broken", s, (2, 1))
    s, g = core();              save("core", s, (3, 2), glow=g)
    for i in range(3):
        s, _ = corpse(i);       save(f"corpse{i}", s, (2, 1), solid=False, layer="below")
    save("bodybag", bodybag(), (2, 1), solid=False, layer="below")
    s, g = radio_floor();       save("radio_floor", s, (1, 1), solid=False, glow=g)
    for k in ("key", "fuse", "fuel", "battery", "medicine", "document", "card", "drive", "coil", "flashlight", "tools"):
        save(f"item_{k}", pickup(k), (1, 1), solid=False, outline=False)
    s, g = wall_sign((0, 0, 0), hexc("1e3a28"));  save("sign_exit", s, (1, 1), solid=False, layer="below", glow=g)
    for i in range(3):
        save(f"poster{i}", poster(i), (1, 1), solid=False, layer="below")
    save("clock", clock(), (1, 1), solid=False, layer="below")
    save("vent", vent(), (1, 1), solid=False, layer="below")
    save("extinguisher", extinguisher(), (1, 1), solid=False, layer="below")
    s, g = emergency_light();   save("emergency_light", s, (1, 1), solid=False, layer="below", glow=g)
    save("window_obs", window_obs(), (2, 1), solid=False, layer="below")
    save("board", board(), (2, 1), solid=False, layer="below")
    s, g = camera_cctv();       save("cctv", s, (1, 1), solid=False, layer="below", glow=g)
    save("blood_writing", blood_writing(), (2, 1), solid=False, layer="below", outline=False)
    out = ROOT / "data" / "db" / "props.json"
    out.write_text(json.dumps(SPEC, indent=1), encoding="utf-8")
    print("props:", len(SPEC))


if __name__ == "__main__":
    main()
