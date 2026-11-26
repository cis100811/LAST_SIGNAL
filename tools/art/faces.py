"""Message-window portraits (76x76)."""
from __future__ import annotations

import math
import random

from px import Canvas, hexc, shade, mix

S = 76


def background(c: Canvas, top=hexc("1c2a30"), bot=hexc("0a0e12")):
    c.gradient_v(0, 0, S, S, top, bot)
    for y in range(0, S, 2):
        c.hline(0, S - 1, y, (0, 0, 0, 40))


def bust(c: Canvas, look: dict, expr: str):
    skin = look["skin"]
    hair = look["hair"]
    suit = look["suit"]
    cx = 38
    # shoulders
    c.poly([(6, S), (14, 60), (28, 54), (48, 54), (62, 60), (70, S)], suit)
    c.poly([(6, S), (14, 60), (20, 58), (14, S)], shade(suit, 0.12))
    c.poly([(62, 60), (70, S), (62, S), (56, 58)], shade(suit, -0.25))
    if look.get("vest"):
        v = look["vest"]
        c.poly([(18, S), (22, 58), (28, 56), (26, S)], v)
        c.poly([(50, S), (48, 56), (54, 58), (58, S)], shade(v, -0.15))
        c.rect(19, 68, 8, 2, hexc("e0e0d0"))
        c.rect(50, 68, 8, 2, hexc("d0d0c0"))
    if look.get("coat"):
        co = look["coat"]
        c.poly([(6, S), (14, 60), (30, 56), (32, S)], co)
        c.poly([(70, S), (62, 60), (46, 56), (44, S)], shade(co, -0.15))
    if look.get("tag"):
        c.rect(50, 63, 8, 4, look["tag"])
        c.hline(51, 56, 64, shade(look["tag"], -0.4))
    # collar
    c.poly([(28, 54), (38, 62), (48, 54), (44, 52), (38, 57), (32, 52)], shade(suit, 0.2))
    # neck
    c.poly([(31, 44), (45, 44), (44, 56), (38, 59), (32, 56)], shade(skin, -0.18))
    c.hline(32, 44, 46, shade(skin, -0.3))
    # head
    head = [(22, 22), (24, 12), (38, 6), (52, 12), (54, 22), (53, 34), (49, 44), (42, 50), (34, 50), (27, 44), (23, 34)]
    c.poly(head, skin)
    # shading right side, light left
    for y in range(8, 50):
        for x in range(38, 56):
            if c.get(x, y)[:3] == skin[:3] and x > 44 + (y - 30) * 0.15:
                c.px(x, y, shade(skin, -0.12))
    for y in range(14, 40):
        c.px(24, y, shade(skin, 0.08))
    # ears
    c.ellipse(22, 30, 2.5, 4, shade(skin, -0.1))
    c.ellipse(54, 30, 2.5, 4, shade(skin, -0.22))
    # jaw shadow
    c.hline(30, 46, 49, shade(skin, -0.25))

    # eyes & brows
    ey = 30
    eye_dark = look.get("iris", hexc("2a2226"))
    lx, rx = 30, 46
    if expr == "blank":
        for ex in (lx, rx):
            c.ellipse(ex, ey, 4, 2.5, hexc("d8d4cc"))
            c.hline(ex - 4, ex + 4, ey - 2, shade(skin, -0.45))
        c.hline(lx - 4, lx + 4, ey - 6, shade(hair, 0.1))
        c.hline(rx - 4, rx + 4, ey - 6, shade(hair, 0.1))
        for ex in (lx, rx):
            c.vline(ex - 1, ey + 3, ey + 8, (60, 40, 40, 90))
    elif expr == "closed":
        for ex in (lx, rx):
            c.hline(ex - 4, ex + 3, ey + 1, shade(skin, -0.5))
            c.px(ex - 4, ey, shade(skin, -0.4))
    else:
        open_h = {"normal": 3, "worried": 4, "shocked": 5, "determined": 3, "hurt": 3, "sad": 3}.get(expr, 3)
        for i, ex in enumerate((lx, rx)):
            if expr == "hurt" and i == 1:
                c.hline(ex - 4, ex + 3, ey + 1, shade(skin, -0.5))
                c.line(ex - 4, ey - 1, ex + 3, ey + 2, shade(skin, -0.45))
                continue
            c.rect(ex - 4, ey - open_h // 2, 8, open_h + 1, hexc("ece8e0"))
            iris_w = 2 if expr == "shocked" else 4
            c.rect(ex - iris_w // 2, ey - open_h // 2, iris_w, open_h + 1, eye_dark)
            c.px(ex - iris_w // 2, ey - open_h // 2, hexc("ffffff"))
            c.hline(ex - 5, ex + 4, ey - open_h // 2 - 1, shade(skin, -0.6))     # upper lid line
            if expr in ("normal", "sad"):
                c.hline(ex - 4, ex + 3, ey - open_h // 2, shade(skin, -0.25))     # tired lid
            c.px(ex + 4, ey - open_h // 2, shade(skin, -0.5))
            # under-eye bags
            c.hline(ex - 3, ex + 2, ey + open_h // 2 + 2, shade(skin, -0.12))
        # brows
        bcol = shade(hair, 0.05)
        if expr in ("worried", "sad", "hurt"):
            c.line(lx - 5, ey - 6, lx + 3, ey - 8, bcol)
            c.line(rx - 3, ey - 8, rx + 5, ey - 6, bcol)
        elif expr == "determined":
            c.line(lx - 5, ey - 8, lx + 4, ey - 5, bcol)
            c.line(rx - 4, ey - 5, rx + 5, ey - 8, bcol)
        elif expr == "shocked":
            c.line(lx - 5, ey - 8, lx + 3, ey - 9, bcol)
            c.line(rx - 3, ey - 9, rx + 5, ey - 8, bcol)
        else:
            c.hline(lx - 5, lx + 3, ey - 7, bcol)
            c.hline(rx - 3, rx + 5, ey - 7, bcol)
    # nose
    c.vline(39, 33, 37, shade(skin, -0.22))
    c.px(38, 38, shade(skin, -0.3))
    # mouth
    my = 43
    mc = shade(skin, -0.45)
    if expr == "shocked":
        c.ellipse(38, my, 2.5, 2, hexc("3a1a1a"))
    elif expr in ("worried", "sad", "hurt"):
        c.hline(35, 41, my, mc)
        c.px(34, my + 1, mc)
        c.px(42, my + 1, mc)
    elif expr == "determined":
        c.hline(34, 42, my, mc)
    elif expr == "blank":
        c.hline(36, 40, my, shade(skin, -0.3))
    else:
        c.hline(35, 41, my, mc)
    # hair
    style = look.get("hair_style", "short")
    hl = shade(hair, 0.25)
    c.poly([(20, 26), (21, 12), (30, 4), (44, 3), (54, 9), (57, 24), (54, 22), (51, 14), (40, 12), (28, 16), (23, 26)], hair)
    # fringe strands
    for (x0, x1, y1) in ((27, 24, 26), (32, 30, 24), (37, 36, 22), (42, 43, 23), (47, 50, 25), (51, 54, 27)):
        c.poly([(x0 - 3, 12), (x0 + 4, 12), (x1, y1)], hair)
    if style == "long":
        c.poly([(20, 22), (24, 22), (26, 58), (18, 62), (16, 40)], hair)
        c.poly([(52, 22), (57, 22), (62, 40), (60, 62), (51, 56)], shade(hair, -0.15))
    c.line(28, 8, 36, 6, hl)
    c.line(30, 10, 34, 9, hl)
    c.line(44, 6, 49, 9, shade(hair, 0.12))
    if look.get("glasses"):
        g = hexc("2a2a30")
        for ex in (lx, rx):
            c.frame(ex - 6, ey - 4, 12, 9, g)
        c.hline(lx + 6, rx - 6, ey - 2, g)
    if look.get("headset"):
        c.poly([(18, 18), (22, 10), (24, 12), (21, 20)], hexc("2a2a2e"))
        c.ellipse(21, 30, 4, 6, hexc("2a2a2e"))
        c.line(21, 36, 33, 45, hexc("2a2a2e"))
    # extras
    if look.get("sweat") or expr in ("shocked", "hurt"):
        c.poly([(53, 16), (55, 21), (53, 23), (51, 21)], hexc("bcd8e8"))
        c.px(52, 20, hexc("ffffff"))
    if expr == "hurt":
        c.line(26, 18, 30, 26, hexc("8a1a14"))
        c.line(27, 18, 31, 26, hexc("a02a20"))
        c.ellipse(46, 40, 3, 1.5, (140, 30, 24, 160))
    if look.get("dirt"):
        rng = random.Random(4)
        for _ in range(16):
            c.blend(rng.randrange(24, 52), rng.randrange(14, 48), (40, 30, 24, 70))


def portrait(look, expr, bg=None):
    c = Canvas(S, S)
    background(c, *(bg or (hexc("1c2a30"), hexc("0a0e12"))))
    bust(c, look, expr)
    # subtle film noise + darken edges
    c.noise(0, 0, S, S, 6, hash(expr) & 0xFF)
    for i in range(6):
        a = int(110 * (1 - i / 6))
        c.frame(i, i, S - 2 * i, S - 2 * i, (0, 0, 0, a))
    return c


def device(kind):
    c = Canvas(S, S)
    background(c, hexc("16181c"), hexc("060708"))
    if kind == "radio":
        c.box(22, 14, 32, 52, hexc("33362e"), 0.2, -0.4)
        c.rect(26, 20, 24, 16, hexc("1a1d18"))
        for y in range(22, 35, 3):
            c.hline(27, 48, y, hexc("2e322a"))
        c.rect(27, 40, 22, 8, hexc("4a6a3a"))
        for x in range(28, 48, 3):
            c.vline(x, 41, 41 + (x * 7) % 6, hexc("a8e080"))
        c.rect(28, 52, 6, 6, hexc("5a5c52"))
        c.rect(42, 52, 6, 6, hexc("5a5c52"))
        c.box(44, 2, 4, 14, hexc("2a2c28"), 0.2, -0.3)
    elif kind == "broadcast":
        c.box(14, 16, 48, 44, hexc("54564e"), 0.2, -0.4)
        c.ellipse(38, 38, 17, 17, hexc("2a2c28"))
        for r in range(15, 2, -4):
            c.ellipse(38, 38, r, r, hexc("3a3c36"), fill=False)
        c.ellipse(38, 38, 4, 4, hexc("1a1a18"))
        c.rect(34, 8, 8, 8, hexc("3a3a38"))
    elif kind == "unknown":
        rng = random.Random(7)
        for y in range(S):
            for x in range(S):
                v = rng.randrange(10, 70)
                c.px(x, y, (v, v, v + 6, 255))
        for y in range(0, S, 3):
            c.hline(0, S - 1, y, (0, 0, 0, 90))
        c.ellipse(38, 34, 14, 18, (10, 10, 12, 200))
        c.rect(36, 32, 3, 3, hexc("ff2a1a"))
    elif kind == "terminal":
        c.box(10, 12, 56, 44, hexc("2a2d32"), 0.2, -0.4)
        c.rect(14, 16, 48, 34, hexc("0e1c1a"))
        for i, y in enumerate(range(20, 46, 5)):
            c.hline(17, 17 + (i * 13) % 34 + 8, y, hexc("6adcb8"))
        c.rect(30, 56, 16, 6, hexc("2a2d32"))
    elif kind == "system":
        c.rect(14, 14, 48, 48, hexc("1a1214"))
        c.frame(14, 14, 48, 48, hexc("8a2a24"))
        c.poly([(38, 22), (54, 52), (22, 52)], hexc("c0302a"))
        c.rect(37, 32, 3, 11, hexc("1a1214"))
        c.rect(37, 46, 3, 3, hexc("1a1214"))
    for i in range(6):
        c.frame(i, i, S - 2 * i, S - 2 * i, (0, 0, 0, int(110 * (1 - i / 6))))
    return c


HERO = {"skin": hexc("d6b8a0"), "hair": hexc("2a2224"), "suit": hexc("34505e"), "vest": hexc("c86a2a"),
        "tag": hexc("c8a040"), "dirt": True}
RESEARCHER = {"skin": hexc("dcc4ac"), "hair": hexc("5a4030"), "suit": hexc("8a9aa0"), "coat": hexc("dcdcd4"),
              "hair_style": "long", "glasses": True, "tag": hexc("4a8ac0")}
CONTROLLER = {"skin": hexc("e0c4ac"), "hair": hexc("6a5a50"), "suit": hexc("4a4a52"), "headset": True, "tag": hexc("c03030")}


def main():
    import faces_pro           # v3.2: portraits are painted by faces_pro (this module is kept for reference)
    faces_pro.main()


def main_v31():
    for e in ("normal", "worried", "shocked", "determined", "hurt", "sad", "closed", "blank"):
        portrait(HERO, e).save(f"faces/hero_{e}")
    for e in ("normal", "worried", "sad"):
        portrait(RESEARCHER, e, (hexc("22262a"), hexc("0c0e10"))).save(f"faces/researcher_{e}")
    for e in ("normal", "worried", "determined"):
        portrait(CONTROLLER, e, (hexc("2a2020"), hexc("0e0a0a"))).save(f"faces/controller_{e}")
    for k in ("radio", "broadcast", "unknown", "terminal", "system"):
        device(k).save(f"faces/{k}")
    print("faces ok")


if __name__ == "__main__":
    main()
