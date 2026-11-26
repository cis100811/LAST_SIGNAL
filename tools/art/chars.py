"""Character sprite sheets (3 patterns x 4 directions), paper-doll style.

Row order: down, left, right, up.  Column: step-A, stand, step-B.
"""
from __future__ import annotations

import math
import random

from px import Canvas, hexc, shade, mix, hstack, vstack

OUT = hexc("141218")
DOWN, LEFT, RIGHT, UP = "down", "left", "right", "up"


def human(look: dict, d: str, step: int, fw=32, fh=48) -> Canvas:
    """step: -1 / 0 / 1."""
    c = Canvas(fw, fh)
    cx = fw // 2
    foot = fh - 3
    skin = look["skin"]
    hair = look["hair"]
    top = look["top"]
    pants = look.get("pants", shade(top, -0.15))
    shoes = look.get("shoes", hexc("26221e"))
    bob = -1 if step != 0 else 0
    # shadow
    c.ellipse(cx, foot + 1, 8, 2.5, (0, 0, 0, 80))

    # ---------------- legs
    leg_top = foot - 11
    if d in (DOWN, UP):
        for side in (-1, 1):
            lx = cx - 5 if side < 0 else cx + 1
            lift = 0
            if step != 0 and side == step:
                lift = 3
            h = 11 - lift
            c.rect(lx, leg_top + bob, 4, h, pants)
            c.vline(lx, leg_top + bob, leg_top + bob + h - 1, shade(pants, 0.12))
            c.vline(lx + 3, leg_top + bob, leg_top + bob + h - 1, shade(pants, -0.25))
            c.rect(lx - (1 if side < 0 else 0), leg_top + bob + h - 2, 5, 3, shoes)
            c.hline(lx - (1 if side < 0 else 0), lx + 3, leg_top + bob + h - 2, shade(shoes, 0.25))
    else:
        sgn = -1 if d == LEFT else 1
        offs = {-1: (-4, 3), 0: (0, 0), 1: (4, -3)}[step]
        for i, o in enumerate(offs):
            lx = cx - 2 + o * sgn * (1 if i == 0 else 1)
            col = pants if i == 0 else shade(pants, -0.2)
            h = 11 if o == 0 else 10
            c.rect(lx, leg_top + bob, 4, h, col)
            c.rect(lx + (sgn if sgn > 0 else -1) * 1, leg_top + bob + h - 2, 5, 3, shoes if i == 0 else shade(shoes, -0.2))

    # ---------------- torso
    t_y = foot - 23 + bob
    tw = 14 if d in (DOWN, UP) else 10
    tx = cx - tw // 2
    c.rect(tx, t_y, tw, 13, top)
    for yy in range(13):
        c.px(tx, t_y + yy, shade(top, 0.15))
        c.px(tx + tw - 1, t_y + yy, shade(top, -0.3))
    c.hline(tx, tx + tw - 1, t_y + 12, shade(top, -0.35))
    acc = look.get("accent")
    if look.get("vest") and d != UP:
        v = look["vest"]
        c.rect(tx + 1, t_y + 1, 3 if d == DOWN else 4, 11, v)
        if d == DOWN:
            c.rect(tx + tw - 4, t_y + 1, 3, 11, v)
        c.hline(tx + 1, tx + tw - 2, t_y + 7, hexc("d8d8c8"))
    elif look.get("vest") and d == UP:
        c.hline(tx, tx + tw - 1, t_y + 7, hexc("d8d8c8"))
        c.rect(tx + 2, t_y + 1, tw - 4, 5, shade(look["vest"], -0.1))
    if look.get("coat") and d != UP:
        c.rect(tx - 1, t_y + 2, 2, 13, look["coat"])
        c.rect(tx + tw - 1, t_y + 2, 2, 13, look["coat"])
        if d == DOWN:
            c.vline(cx, t_y + 2, t_y + 12, shade(look["coat"], -0.3))
    if acc and d == DOWN:
        c.rect(tx + tw - 5, t_y + 3, 3, 2, acc)       # name tag / badge
    if look.get("belt"):
        c.hline(tx, tx + tw - 1, t_y + 11, look["belt"])
        c.hline(tx, tx + tw - 1, t_y + 12, shade(look["belt"], -0.3))

    # ---------------- arms
    swing = {-1: 2, 0: 0, 1: -2}[step]
    arm = look.get("sleeve", shade(top, -0.06))
    if d in (DOWN, UP):
        for side in (-1, 1):
            ax = tx - 3 if side < 0 else tx + tw
            sy = swing * side * (1 if d == DOWN else -1)
            c.rect(ax, t_y + 1 + max(0, -sy) // 2, 3, 10 + sy // 2, arm)
            c.vline(ax if side < 0 else ax + 2, t_y + 1, t_y + 10, shade(arm, -0.25 if side > 0 else 0.1))
            c.rect(ax, t_y + 10 + sy // 2, 3, 3, skin)
    else:
        sgn = -1 if d == LEFT else 1
        # near arm swings from the shoulder: forward when the far leg is forward
        sw_ = -step * sgn * 3
        sx0, sy0 = cx - sgn, t_y + 2
        hx_, hy_ = sx0 + sw_, t_y + 11 - abs(step)
        for k in range(3):
            c.line(sx0 + k - 1, sy0, hx_ + k - 1, hy_, arm)
        c.vline(sx0 - 1 if sgn > 0 else sx0 + 1, sy0, sy0 + 3, shade(arm, 0.12))
        c.rect(hx_ - 1, hy_, 3, 3, skin)
        if look.get("carry_light"):
            c.rect(hx_ + sgn * 2, hy_, 4, 2, hexc("2a2c30"))

    # ---------------- head
    hy = t_y - 15
    hw, hh = 16, 15
    hx = cx - hw // 2
    # neck
    c.rect(cx - 2, t_y - 2, 4, 3, shade(skin, -0.2))
    if d == UP:
        c.ellipse(cx, hy + 7.5, 8, 7.8, hair)
        c.ellipse(cx - 2, hy + 4, 4, 3, shade(hair, 0.18))
        c.hline(cx - 5, cx + 5, hy + 14, shade(hair, -0.25))
    else:
        c.ellipse(cx, hy + 8, 7.5, 7.5, skin)
        # cheek shade
        if d == DOWN:
            c.vline(hx + 14, hy + 6, hy + 12, shade(skin, -0.18))
            c.vline(hx + 1, hy + 7, hy + 11, shade(skin, 0.06))
        style = look.get("hair_style", "short")
        if d == DOWN:
            c.ellipse(cx, hy + 5, 8, 5.5, hair)
            c.rect(hx + 1, hy + 4, 3, 7 if style != "long" else 13, hair)
            c.rect(hx + 12, hy + 4, 3, 7 if style != "long" else 13, hair)
            # fringe
            for x in range(hx + 3, hx + 13):
                if (x * 7) % 5 < 3:
                    c.px(x, hy + 7, hair)
            c.hline(hx + 4, hx + 9, hy + 2, shade(hair, 0.22))
            # eyes
            ey = hy + 9
            eyes = look.get("eyes", "normal")
            if eyes == "glow":
                c.rect(cx - 4, ey, 2, 2, hexc("ff3020"))
                c.rect(cx + 2, ey, 2, 2, hexc("ff3020"))
            elif eyes == "none":
                c.hline(cx - 4, cx + 3, ey + 1, shade(skin, -0.35))
            else:
                c.rect(cx - 4, ey, 2, 3, hexc("1a1618"))
                c.rect(cx + 2, ey, 2, 3, hexc("1a1618"))
                c.px(cx - 4, ey, hexc("e8e8e8"))
                c.px(cx + 2, ey, hexc("e8e8e8"))
            c.hline(cx - 1, cx, hy + 13, shade(skin, -0.3))
        else:
            sgn = -1 if d == LEFT else 1
            # skull cap of hair over the top and the back half; the face (front half) stays bare
            c.ellipse(cx - sgn * 2, hy + 4.5, 7.5, 4.6, hair)
            back = cx - sgn * 7 if sgn > 0 else cx + 4
            c.rect(back, hy + 4, 4, 7 if style != "long" else 14, hair)
            c.rect(cx - sgn * 4 - (1 if sgn > 0 else 0), hy + 8, 2, 4, hair)       # sideburn behind the ear
            for k in range(4):                                                      # fringe over the brow
                c.px(cx + sgn * (2 + k), hy + 6 + (k % 2), hair)
            c.hline(cx - 4, cx + 1, hy + 2, shade(hair, 0.22))
            # ear, eye, nose bump, mouth
            c.rect(cx - sgn * 1 - (1 if sgn > 0 else 0), hy + 9, 2, 3, shade(skin, -0.16))
            ex = cx + sgn * 4 - (1 if sgn < 0 else 0)
            if look.get("eyes") == "glow":
                c.rect(ex, hy + 9, 2, 2, hexc("ff3020"))
            elif look.get("eyes") != "none":
                c.rect(ex, hy + 9, 2, 3, hexc("1a1618"))
                c.px(ex + (1 if sgn < 0 else 0), hy + 9, hexc("e8e8e8"))
            else:
                c.hline(ex - 1, ex + 1, hy + 10, shade(skin, -0.35))
            c.px(cx + sgn * 8, hy + 10, skin)                                       # nose sticks out
            c.px(cx + sgn * 8, hy + 11, shade(skin, -0.2))
            c.px(cx + sgn * 6, hy + 13, shade(skin, -0.3))                          # mouth
            c.px(cx - sgn * 3, hy + 13, shade(skin, -0.22))                         # jaw shadow
        if look.get("cap"):
            cap = look["cap"]
            c.ellipse(cx, hy + 3, 8.5, 4, cap)
            if d == DOWN:
                c.hline(hx + 2, hx + 13, hy + 6, shade(cap, -0.3))
                c.hline(hx + 3, hx + 12, hy + 7, shade(cap, -0.45))
            elif d in (LEFT, RIGHT):
                sgn = -1 if d == LEFT else 1
                c.hline(cx, cx + sgn * 10, hy + 6, shade(cap, -0.35))
    if look.get("cap") and d == UP:
        c.ellipse(cx, hy + 4, 8.5, 5, look["cap"])
    if look.get("headset") and d != UP:
        c.rect(cx - 9 if d != RIGHT else cx + 6, hy + 7, 3, 5, hexc("2a2a2e"))
    c.outline(OUT)
    return c


def sheet(look, fw=32, fh=48):
    rows = []
    for d in (DOWN, LEFT, RIGHT, UP):
        rows.append(hstack([human(look, d, s, fw, fh) for s in (-1, 0, 1)]))
    return vstack(rows)


# ----------------------------------------------------------------------
# The Receiver (수신체): an elongated double in the hero's jumpsuit, head replaced by a receiver mass.
# ----------------------------------------------------------------------
def receiver(d: str, step: int, phase=0) -> Canvas:
    fw, fh = 48, 72
    c = Canvas(fw, fh)
    cx = fw // 2
    foot = fh - 3
    suit = hexc("2f4652")
    skin = hexc("8c8c88")
    rng = random.Random(phase * 13 + step * 3 + hash(d) % 7)
    c.ellipse(cx, foot + 1, 11, 3, (0, 0, 0, 100))
    bob = -1 if step else 0
    # legs (too long, bent)
    for side in (-1, 1):
        lift = 3 if step == side else 0
        lx = cx - 6 if side < 0 else cx + 2
        if d in (LEFT, RIGHT):
            sgn = -1 if d == LEFT else 1
            lx = cx - 2 + side * step * 3 * sgn
        top_y = foot - 22 + bob
        c.rect(lx, top_y, 4, 22 - lift, shade(suit, -0.15 if side > 0 else 0))
        c.rect(lx - 1, foot - 2 - lift, 6, 3, hexc("1a1816"))
    # torso: thin, hunched
    t_y = foot - 42 + bob
    tw = 14 if d in (DOWN, UP) else 10
    tx = cx - tw // 2
    c.rect(tx, t_y, tw, 21, suit)
    for yy in range(21):
        c.px(tx, t_y + yy, shade(suit, 0.15))
        c.px(tx + tw - 1, t_y + yy, shade(suit, -0.35))
    # ribs showing through torn suit
    if d == DOWN:
        for yy in range(t_y + 6, t_y + 15, 3):
            c.hline(tx + 3, tx + tw - 4, yy, skin)
            c.hline(tx + 3, tx + tw - 4, yy + 1, shade(skin, -0.4))
        c.rect(tx + tw - 5, t_y + 3, 3, 2, hexc("c8a040"))   # the same name tag as the hero
        c.hline(tx, tx + tw - 1, t_y + 17, hexc("d8d8c8"))  # reflective stripe remnant
    # long arms reaching to knees, swaying
    sway = int(2 * math.sin(phase + step))
    if d in (DOWN, UP):
        for side in (-1, 1):
            ax = tx - 4 if side < 0 else tx + tw + 1
            c.rect(ax, t_y + 2, 3, 26, shade(suit, -0.05))
            c.rect(ax, t_y + 28, 3, 9 + sway * side, skin)
            for f in range(3):
                c.px(ax + f, t_y + 37 + sway * side + (f % 2), shade(skin, -0.2))
    else:
        sgn = -1 if d == LEFT else 1
        ax = cx + sgn * 3
        c.line(ax, t_y + 2, ax + sgn * 8, t_y + 26, suit)
        c.line(ax + 1, t_y + 2, ax + sgn * 8 + 1, t_y + 26, suit)
        c.line(ax + sgn * 8, t_y + 26, ax + sgn * 12, t_y + 36 + sway, skin)
        c.line(ax + sgn * 8 + 1, t_y + 26, ax + sgn * 12 + 1, t_y + 36 + sway, skin)
    # head: receiver mass — tangled antenna wires, a cracked dish and a single red point
    hy = t_y - 16
    c.rect(cx - 2, t_y - 4, 4, 5, shade(skin, -0.3))
    c.ellipse(cx, hy + 8, 8, 8, hexc("3a3836"))
    c.ellipse(cx - 1, hy + 7, 6, 6, hexc("5a5652"))
    if d != UP:
        c.ellipse(cx + (0 if d == DOWN else (3 if d == RIGHT else -3)), hy + 8, 4, 4, hexc("1a1214"))
        c.px(cx + (0 if d == DOWN else (3 if d == RIGHT else -3)), hy + 8, hexc("ff2a1a"))
        c.px(cx + (1 if d == DOWN else (4 if d == RIGHT else -2)), hy + 8, hexc("ff8a6a"))
        c.line(cx - 6, hy + 4, cx - 2, hy + 12, hexc("2a2826"))   # crack
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.45 + rng.uniform(-0.15, 0.15)
        L = 9 + (k * 5) % 7
        x1, y1 = cx + math.cos(a) * L, hy + 4 + math.sin(a) * L
        c.line(cx, hy + 3, x1, y1, hexc("6a6e72") if k % 2 else hexc("2a2a2e"))
        c.px(x1, y1, hexc("a0a4a8"))
    c.outline(OUT)
    return c


def receiver_sheet(phase=0):
    rows = []
    for d in (DOWN, LEFT, RIGHT, UP):
        rows.append(hstack([receiver(d, s, phase) for s in (-1, 0, 1)]))
    return vstack(rows)


def apparition_sheet(look):
    """Semi-transparent ghostly variant of a look."""
    return tint_apparition(sheet(look))


def tint_apparition(s):
    a = s.a.astype(int)
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.5 + a[..., 2] * 0.2)
    a[..., 0] = (lum * 0.7).astype(int)
    a[..., 1] = (lum * 0.95 + 20).clip(0, 255).astype(int)
    a[..., 2] = (lum * 1.05 + 30).clip(0, 255).astype(int)
    a[..., 3] = (a[..., 3] * 0.6).astype(int)
    for y in range(0, s.h, 2):
        a[y, :, 3] = (a[y, :, 3] * 0.6).astype(int)
    s.a = a.clip(0, 255).astype("uint8")
    return s


HERO = {
    "skin": hexc("d6b8a0"), "hair": hexc("2a2224"), "top": hexc("34505e"), "pants": hexc("2c4250"),
    "vest": hexc("c86a2a"), "accent": hexc("c8a040"), "belt": hexc("3a2e22"), "hair_style": "short",
}
RESEARCHER = {"skin": hexc("d8c0a8"), "hair": hexc("5a4030"), "top": hexc("8a9aa0"), "pants": hexc("3a3e48"),
              "coat": hexc("dcdcd4"), "accent": hexc("4a8ac0"), "hair_style": "long"}
GUARD = {"skin": hexc("c8a890"), "hair": hexc("1e1c1c"), "top": hexc("2a3038"), "pants": hexc("22262c"),
         "cap": hexc("1e2228"), "accent": hexc("c0c4c8"), "belt": hexc("1a1a1a"), "headset": True}
CONTROLLER = {"skin": hexc("e0c4ac"), "hair": hexc("6a5a50"), "top": hexc("4a4a52"), "pants": hexc("2e2e34"),
              "accent": hexc("c03030"), "headset": True, "hair_style": "short"}
NURSE = {"skin": hexc("d8bca4"), "hair": hexc("3a2a22"), "top": hexc("7aa6a0"), "pants": hexc("6a968e"),
         "hair_style": "long", "accent": hexc("e0e0e0")}
HOLLOW = {**HERO, "eyes": "none", "skin": hexc("a8a49c")}


def main():
    sheet(HERO).save("chars/hero")
    sheet({**HERO, "eyes": "none"}).save("chars/hero_blank")
    for i in range(3):
        receiver_sheet(i).save(f"chars/receiver{'' if i == 0 else i}")
    sheet(RESEARCHER).save("chars/researcher")
    sheet(GUARD).save("chars/guard")
    sheet(CONTROLLER).save("chars/controller")
    sheet(NURSE).save("chars/nurse")
    apparition_sheet(RESEARCHER).save("chars/ghost_researcher")
    apparition_sheet(HERO).save("chars/ghost_hero")
    apparition_sheet(CONTROLLER).save("chars/ghost_controller")
    apparition_sheet(NURSE).save("chars/ghost_nurse")
    sheet(HOLLOW).save("chars/hollow")
    print("chars ok")
    # v3.1: the human cast is hand-drawn now (pixel_chars.py) and replaces the paper-doll sheets above
    import pixel_chars
    pixel_chars.main()


if __name__ == "__main__":
    main()
