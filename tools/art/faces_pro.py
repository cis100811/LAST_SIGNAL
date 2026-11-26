"""v3.2 message-window portraits (76x76), painted the way a pixel artist does it.

Each region (skin, hair, cloth...) is a crisp supersampled shape. Lighting comes from the upper left; every pixel
gets a light value from a simple 3D form (head ellipsoid, neck cylinder, hair cap) and is cel-shaded into a
hue-shifted ramp with clean bands - no noise. Region borders get coloured lines (sel-out), and eyes, brows and
mouths are hand-placed pixel grids per expression.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from px import Canvas, hexc, shade, mix, BAYER4

S = 76
SS = 4                                   # supersampling for smooth shapes
LIGHT = np.array([-0.55, -0.62, 0.56])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def ramp5(base, spread=1.0, light=None):
    """dark2, dark1, base, light1, light2 - hue shifted."""
    lt = spread if light is None else light
    return [shade(base, -0.52 * spread), shade(base, -0.27 * spread), tuple(base), shade(base, 0.2 * lt),
            shade(base, 0.42 * lt)]


# ---------------------------------------------------------------------- masks
class Mask:
    def __init__(self):
        self.im = Image.new("L", (S * SS, S * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, v=255):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=v)
        return self

    def ellipse(self, cx, cy, rx, ry, v=255):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=v)
        return self

    def rect(self, x, y, w, h, v=255):
        self.d.rectangle([x * SS, y * SS, (x + w) * SS - 1, (y + h) * SS - 1], fill=v)
        return self

    def arr(self, thr=0.5):
        a = np.asarray(self.im.resize((S, S), Image.BOX), dtype=np.float64) / 255
        return a >= thr


def ellipsoid_light(cx, cy, rx, ry, flat=1.0):
    ys, xs = np.mgrid[0:S, 0:S] + 0.5
    nx = (xs - cx) / rx
    ny = (ys - cy) / ry
    r2 = np.clip(nx * nx + ny * ny, 0, 0.98)
    nz = np.sqrt(1 - r2) * flat
    n = np.stack([nx, ny, nz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n @ LIGHT)


def cylinder_light(cx, rx):
    ys, xs = np.mgrid[0:S, 0:S] + 0.5
    nx = np.clip((xs - cx) / rx, -0.98, 0.98)
    nz = np.sqrt(1 - nx * nx)
    n = np.stack([nx, np.zeros_like(nx) - 0.1, nz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n @ LIGHT


class Painter:
    def __init__(self):
        self.c = Canvas(S, S)
        self.region = np.full((S, S), -1, dtype=np.int32)
        self.names = []

    def fill(self, mask, light, ramp, bands=(0.05, 0.32, 0.6, 0.82), dither_edge=False, name="x"):
        rid = len(self.names)
        self.names.append((name, ramp))
        ys, xs = np.nonzero(mask)
        for y, x in zip(ys, xs):
            v = light[y, x] if np.ndim(light) else light
            if dither_edge:
                v += (BAYER4[y % 4][x % 4] - 7.5) / 16 * 0.07
            k = sum(v > b for b in bands)
            self.c.a[y, x] = ramp[k]
            self.region[y, x] = rid
        return rid

    def lines(self, outer_k=-0.7, inner=True, skip=()):
        """Sel-out: silhouette pixels become the dark of their own ramp; borders between regions get the
        darker region's dark tone on the darker side."""
        a = self.c.a
        reg = self.region
        new = a.copy()
        for y in range(S):
            for x in range(S):
                r = reg[y, x]
                if r < 0 or self.names[r][0] in skip:
                    continue
                ramp = self.names[r][1]
                nbs = [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)]
                out = [reg[yy, xx] if 0 <= xx < S and 0 <= yy < S else -1 for xx, yy in nbs]
                if any(o == -1 for o in out):
                    lit = out[0] == -1 or out[1] == -1
                    new[y, x] = shade(ramp[0], -0.35) if not lit else ramp[0]
                elif inner:
                    for o in out:
                        if o != r and o >= 0 and self.names[o][0] not in skip:
                            # the region that is "behind" draws the line: compare base lightness
                            mine = sum(ramp[2][:3])
                            theirs = sum(self.names[o][1][2][:3])
                            if mine < theirs or (mine == theirs and r < o):
                                new[y, x] = ramp[0]
                            break
        self.c.a = new


# ---------------------------------------------------------------------- hand-placed features
# eye grids are for the LEFT eye on screen (character's right); the right eye is mirrored.
# k lash/line  w sclera  W sclera shadow  i iris dark  j iris  h highlight  s lid shadow (skin dark)  . skip
EYES = {
    "normal": [
        "..kkkkkk.",
        ".kkWjjiWk",
        ".Wwjhiiw.",
        "..wjjjw..",
        "...sss...",
    ],
    "tired": [
        "..........",
        ".kkkkkkkk.",
        ".kWjjiiWk.",
        "..wjhiiw..",
        "...ssss...",
    ],
    "worried": [
        "....kkkk.",
        ".kkkWjiWk",
        ".Wwjhiiw.",
        "..wjjjw..",
        "...sss...",
    ],
    "shocked": [
        ".kkkkkkk.",
        "kWwwjwwWk",
        "kwwjhjwwk",
        ".wwjijww.",
        "..wwwww..",
        "...sss...",
    ],
    "determined": [
        ".kkk.....",
        ".skkkkkk.",
        ".kWjjiWk.",
        "..wjhiw..",
        "...sss...",
    ],
    "closed": [
        ".........",
        ".........",
        ".kkkkkkk.",
        "..sssss..",
        ".........",
    ],
    "blank": [
        "..kkkkkk.",
        ".kWWWWWWk",
        ".WwwwwwW.",
        "..wwwww..",
        "...sss...",
    ],
}
# brows: list of (dx, dy) offsets for a 2px-thick brow relative to eye centre (left eye)
BROWS = {
    "normal": [(-4, -5), (-3, -6), (-2, -6), (-1, -6), (0, -6), (1, -6), (2, -6), (3, -5)],
    "worried": [(-4, -5), (-3, -5), (-2, -5), (-1, -6), (0, -6), (1, -7), (2, -7), (3, -8)],
    "shocked": [(-4, -7), (-3, -8), (-2, -8), (-1, -9), (0, -9), (1, -9), (2, -8), (3, -8)],
    "determined": [(-4, -8), (-3, -8), (-2, -7), (-1, -7), (0, -6), (1, -6), (2, -5), (3, -4)],
    "sad": [(-4, -5), (-3, -5), (-2, -6), (-1, -6), (0, -6), (1, -7), (2, -7), (3, -8)],
    "flat": [(-4, -6), (-3, -6), (-2, -6), (-1, -6), (0, -6), (1, -6), (2, -6), (3, -6)],
}
# mouths relative to (cx, my): m line dark, n lip shade, r inside red, t teeth
MOUTHS = {
    "normal": ["mmmmm", ".nnn."],
    "flat": ["mmmmmm", "..nn.."],
    "worried": [".mmmm.", "m....m", ".nnnn."],
    "sad": ["..mm..", ".m..m.", "m....m"],
    "shocked": [".mmm.", "mrrrm", "mrrrm", ".mmm."],
    "determined": ["mmmmmm", ".nnnn."],
    "hurt": ["mmm...", "...mmm", ".nnnn."],
    "blank": ["..mm..", "......"],
}


def stamp(c, grid, ox, oy, pal, mirror=False):
    for yy, row in enumerate(grid):
        if mirror:
            row = row[::-1]
        for xx, ch in enumerate(row):
            if ch in pal and pal[ch] is not None:
                c.px(ox + xx, oy + yy, pal[ch])


# ---------------------------------------------------------------------- the bust
def bust(look: dict, expr: str, bg=(hexc("23323a"), hexc("0b0f14"))) -> Canvas:
    P = Painter()
    c = P.c
    # background: dark vertical gradient + soft rim light patch behind the head, bands not noise
    top, bot = bg
    for y in range(S):
        for x in range(S):
            t = y / (S - 1)
            d = math.hypot((x - 30) / 34, (y - 26) / 30)
            glow = max(0.0, 1 - d) * 0.5
            tt = t - glow * 0.6 + (BAYER4[y % 4][x % 4] - 7.5) / 16 * 0.09
            c.a[y, x] = mix(top, bot, max(0.0, min(1.0, tt)))
    skinR = ramp5(look["skin"], 0.85)
    hairR = ramp5(look["hair"], 0.9, look.get("hair_light", 0.55))
    suitR = ramp5(look["suit"])
    cx = 38

    # ---- torso / clothes
    body = Mask().poly([(4, 76), (8, 64), (16, 58), (29, 54), (47, 54), (60, 58), (68, 64), (72, 76)])
    sl = cylinder_light(38, 40) + 0.05
    ys, xs = np.mgrid[0:S, 0:S]
    sl = sl - np.clip((ys - 60) / 40, 0, 1) * 0.25
    # fold shadows
    sl = sl - 0.35 * ((np.abs(xs - 24 + (ys - 60) * 0.4) < 1.2) & (ys > 62))
    sl = sl - 0.35 * ((np.abs(xs - 53 - (ys - 60) * 0.4) < 1.2) & (ys > 62))
    P.fill(body.arr(), sl, suitR, name="suit")
    if look.get("coat"):
        coR = ramp5(look["coat"], 0.9)
        cm = Mask().poly([(4, 76), (8, 64), (16, 58), (29, 54), (31, 60), (33, 76)]).poly(
            [(72, 76), (68, 64), (60, 58), (47, 54), (45, 60), (43, 76)])
        P.fill(cm.arr(), sl + 0.15, coR, name="coat")
        lap = Mask().poly([(29, 54), (34, 66), (31, 60)]).poly([(47, 54), (42, 66), (45, 60)])
        P.fill(lap.arr(), 0.2, coR, name="lapel")
    if look.get("vest"):
        vR = ramp5(look["vest"], 0.9)
        vm = Mask().poly([(14, 76), (17, 60), (24, 56), (29, 55), (26, 76)]).poly(
            [(62, 76), (59, 60), (52, 56), (47, 55), (50, 76)])
        P.fill(vm.arr(), cylinder_light(38, 40) + 0.1 - np.clip((ys - 60) / 40, 0, 1) * 0.25, vR, name="vest")
        refl = Mask().rect(15, 68, 11, 2).rect(51, 68, 11, 2)
        P.fill(refl.arr(), sl + 0.25, ramp5(hexc("d8dccc"), 0.7), name="reflect")
    # collar
    col = Mask().poly([(29, 53), (38, 61), (47, 53), (44, 51), (38, 56), (32, 51)])
    P.fill(col.arr(), 0.62, ramp5(shade(look["suit"], 0.12)), name="collar")
    if look.get("tag"):
        tR = ramp5(look["tag"])
        P.fill(Mask().rect(51, 61, 8, 5).arr(), 0.62, tR, name="tag")

    # ---- neck
    neck = Mask().poly([(32, 42), (44, 42), (44, 54), (38, 58), (32, 54)])
    nl = cylinder_light(38, 9) - 0.25
    nl = nl - 0.45 * (ys < 49)                      # jaw cast shadow
    P.fill(neck.arr(), nl, skinR, name="neck")

    # ---- head
    jaw = look.get("jaw", 0)
    head = Mask().ellipse(cx, 27, 15.5, 18).poly([(23.5, 30), (52.5, 30), (50, 42 + jaw), (44, 49 + jaw), (38, 51 + jaw),
                                                  (32, 49 + jaw), (26, 42 + jaw)])
    hm = head.arr()
    hl = ellipsoid_light(cx - 1, 26, 17, 21, 1.15)
    # cheekbone plane on the light side, eye sockets, nose shadow, under-lip, chin
    hl = hl + 0.08 * (((xs - 29) ** 2 / 20 + (ys - 37) ** 2 / 10) < 1)
    hl = hl - 0.12 * (((xs - 31) ** 2 / 14 + (ys - 29) ** 2 / 6) < 1) - 0.12 * (((xs - 45) ** 2 / 14 + (ys - 29) ** 2 / 6) < 1)
    P.fill(hm, hl + 0.2, skinR, bands=(-0.02, 0.3, 0.62, 0.9), name="skin")
    # ears
    ear = Mask().ellipse(22.8, 31, 2.6, 4.6).ellipse(53.2, 31, 2.6, 4.6)
    em = ear.arr() & ~hm
    P.fill(em, np.where(xs < cx, 0.4, -0.1), skinR, name="ear")

    # ---- hair
    style = look.get("hair_style", "short")
    hair = Mask()
    if style == "long":
        hair.poly([(19, 30), (19, 15), (26, 6), (38, 3), (50, 6), (57, 15), (58, 30), (61, 46), (64, 62), (60, 66),
                   (53, 62), (51, 46), (52, 32), (51, 20), (25, 20), (24, 32), (25, 46), (23, 62), (16, 66),
                   (12, 62), (15, 46)])
    else:
        hair.poly([(20, 31), (19, 17), (25, 7), (34, 3), (45, 3), (53, 8), (57, 17), (56, 31), (53, 24), (51, 18),
                   (25, 18), (23, 24)])
    # fringe tufts: (root x, tip x, tip y)
    tufts = look.get("tufts", [(24, 22, 27), (28, 27, 25), (33, 31, 23), (38, 37, 24), (43, 44, 22), (48, 50, 25),
                               (52, 54, 28)])
    for (rx_, tx_, ty_) in tufts:
        hair.poly([(rx_ - 3.4, 12), (rx_ + 3.4, 12), (tx_ + 0.5, ty_), (tx_ - 0.5, ty_)])
    hmk = hair.arr()
    hlit = ellipsoid_light(cx - 1, 19, 20, 19, 1.0)
    # strands: break the light into combed clusters, plus the 'angel ring' highlight
    strand = np.sin((xs - cx) * 1.05 + (ys - 6) * 0.35 * np.sign(xs - cx + 0.1)) * 0.11
    ring = 0.28 * (np.abs(np.hypot((xs - 34) / 14, (ys - 15) / 9) - 1) < 0.14) * (xs < 46)
    tuft_shade = np.zeros((S, S))
    for (rx_, tx_, ty_) in tufts:
        tuft_shade -= 0.16 * ((xs > tx_) & (xs < rx_ + 3) & (ys > 16) & (ys < ty_))
    side = np.where(ys > 28, cylinder_light(38, 26) * 0.8 + 0.15, 0) * (style == "long")
    hl_all = np.where((ys > 28) & (style == "long"), side + strand, hlit + strand + ring + tuft_shade)
    P.fill(hmk, hl_all, hairR, bands=(0.0, 0.25, 0.55, 0.8), name="hair")
    # hair casts a soft shadow band onto the forehead
    shadow = np.zeros((S, S), bool)
    for y in range(S - 2):
        shadow[y + 1] |= hmk[y] & ~hmk[y + 1] & hm[y + 1]
        shadow[y + 2] |= hmk[y] & ~hmk[y + 2] & hm[y + 2] & ~hmk[y + 1]
    for y, x in zip(*np.nonzero(shadow & ~hmk)):
        if P.names[P.region[y, x]][0] == "skin":
            c.a[y, x] = skinR[1] if x < cx + 6 else skinR[0]

    P.lines(skip=("reflect",))

    # ---- face features (after lines so they sit on top)
    eye_y = look.get("eye_y", 29)
    lx, rx = cx - 8, cx + 7
    iris = look.get("iris", hexc("3a2a2a"))
    iR = ramp5(iris)
    ink = shade(look["hair"], -0.6) if sum(look["hair"][:3]) > 150 else hexc("140f14")
    pal = {"k": ink, "w": hexc("e6e2da"), "W": hexc("a8a8b4"), "i": iR[0], "j": iR[2], "h": hexc("fffaf0"),
           "s": skinR[1]}
    ekind = {"normal": "tired" if look.get("tired") else "normal", "sad": "tired", "hurt": "normal"}.get(expr, expr)
    eg = EYES.get(ekind, EYES["normal"])
    w = len(eg[0])
    stamp(c, eg, lx - w // 2, eye_y - 2, pal)
    if expr == "hurt":
        stamp(c, EYES["closed"], rx - w // 2 + 1, eye_y - 2, pal, mirror=True)
    else:
        stamp(c, eg, rx - w // 2 + 1, eye_y - 2, pal, mirror=True)
    # brows
    bk = {"normal": "flat" if look.get("tired") else "normal", "worried": "worried", "shocked": "shocked",
          "determined": "determined", "sad": "sad", "hurt": "worried", "closed": "sad", "blank": "flat"}[expr]
    bcol = hairR[0]
    bcol2 = hairR[1]
    for i, (dx, dy) in enumerate(BROWS[bk]):
        c.px(lx + dx, eye_y + dy, bcol)
        c.px(lx + dx, eye_y + dy + 1, bcol2 if i < 5 else None or bcol2)
        c.px(rx - dx + 1, eye_y + dy, bcol)
        c.px(rx - dx + 1, eye_y + dy + 1, bcol2)
    # nose: lit bridge, shadow on the far side and under the tip
    ny = eye_y + 5
    c.px(cx + 1, ny, skinR[1])
    c.px(cx + 1, ny + 1, skinR[1])
    c.px(cx + 1, ny + 2, skinR[1])
    c.px(cx, ny + 3, skinR[0])
    c.px(cx + 1, ny + 3, skinR[0])
    c.px(cx - 1, ny + 3, skinR[1])
    c.px(cx - 1, ny + 1, skinR[3])
    # mouth
    mg = MOUTHS.get(expr if expr in MOUTHS else ("flat" if look.get("tired") else "normal"))
    mpal = {"m": shade(skinR[0], -0.25), "n": skinR[1], "r": hexc("4a1820"), "t": hexc("e0dcd0")}
    my = eye_y + 12
    stamp(c, mg, cx - len(mg[0]) // 2, my, mpal)
    # cheek warmth
    for (bx, by) in ((lx - 1, eye_y + 6), (rx + 1, eye_y + 6)):
        for dx in range(-1, 2):
            c.blend(bx + dx, by, (*shade(look["skin"], -0.1)[:3], 0) if False else (200, 90, 80, 40))

    # ---- accessories
    if look.get("glasses"):
        g = hexc("1e1c24")
        gl = hexc("8fa8b8")
        for ex in (lx, rx + 1):
            c.frame(ex - 6, eye_y - 4, 12, 9, g)
            c.hline(ex - 4, ex - 2, eye_y - 3, gl)             # lens glint
            c.px(ex - 5, eye_y - 2, gl)
        c.hline(lx + 6, rx - 5, eye_y - 2, g)
        c.hline(lx - 9, lx - 7, eye_y - 3, g)
        c.hline(rx + 8, rx + 10, eye_y - 3, g)
    if look.get("headset"):
        dk = ramp5(hexc("34343c"))
        c.ellipse(21.5, 31, 4.2, 6.2, dk[0])
        c.ellipse(21.5, 31, 3.2, 5.2, dk[2])
        c.ellipse(20.8, 30, 1.6, 2.6, dk[3])
        for i, (x0, y0) in enumerate([(22, 22), (21, 18), (22, 14), (25, 9), (29, 6)]):
            c.px(x0, y0, dk[0])
            c.px(x0 + 1, y0, dk[3])
        c.line(22, 37, 31, 45, dk[0])
        c.line(23, 37, 32, 45, dk[2])
        c.rect(32, 44, 3, 3, dk[1])
        c.px(32, 44, hexc("e04030"))
    if look.get("dirt"):
        for (dx, dy) in ((46, 40), (47, 41), (27, 19 + 20), (52, 36)):
            c.blend(dx, dy, (60, 44, 40, 90))
    if expr in ("shocked", "hurt"):
        drop = ["..d..", ".dDd.", "dDhDd", "dDDDd", ".ddd."]
        stamp(c, drop, 53, 15, {"d": hexc("6a8aa8"), "D": hexc("a8cce0"), "h": hexc("ffffff")})
    if expr == "hurt":
        cut = [(27, 19), (28, 20), (28, 21), (29, 22), (29, 23), (30, 24)]
        for (x0, y0) in cut:
            c.px(x0, y0, hexc("8a1a20"))
            c.px(x0 + 1, y0, hexc("c03a2a"))
        c.px(30, 25, hexc("8a1a20"))
        for dx in range(-2, 3):
            c.blend(rx + dx, eye_y + 8, (150, 40, 40, 90))
    if expr == "blank":
        for ex in (lx, rx + 1):
            c.blend(ex - 1, eye_y + 4, (40, 30, 50, 80))
            c.blend(ex - 1, eye_y + 5, (40, 30, 50, 60))

    # ---- frame: soft vignette with ordered steps
    for i in range(5):
        a_ = int(150 * (1 - i / 5) ** 1.5)
        c.frame(i, i, S - 2 * i, S - 2 * i, (6, 4, 10, a_))
    return c


# ---------------------------------------------------------------------- devices (non-human speakers)
def device(kind):
    c = Canvas(S, S)
    for y in range(S):
        for x in range(S):
            t = y / (S - 1) + (BAYER4[y % 4][x % 4] - 7.5) / 16 * 0.08
            c.a[y, x] = mix(hexc("1c1e24"), hexc("07080a"), max(0, min(1, t)))
    if kind == "radio":
        body = ramp5(hexc("3e4436"))
        c.box(22, 16, 32, 50, body[2], 0.2, -0.4)
        c.hline(23, 52, 17, body[4])
        c.rect(26, 21, 24, 15, body[0])
        for y in range(23, 35, 2):
            for x in range(28, 49, 2):
                c.px(x + (y // 2) % 2, y, body[1])
        scr = ramp5(hexc("5a8a40"))
        c.rect(27, 40, 22, 8, scr[1])
        for i, x in enumerate(range(28, 48)):
            hgt = int(3 + 2.5 * math.sin(x * 0.9) * math.cos(x * 0.37))
            c.vline(x, 44 - hgt // 2, 44 + hgt // 2, scr[4])
        for kx in (30, 45):
            c.ellipse(kx, 55, 3.5, 3.5, body[0])
            c.ellipse(kx, 55, 2.5, 2.5, body[3])
            c.px(kx - 1, 54, body[4])
        c.box(45, 2, 4, 15, body[1], 0.2, -0.3)
        c.px(46, 3, hexc("e04030"))
        c.outline(hexc("0c0c10"))
    elif kind == "broadcast":
        body = ramp5(hexc("5a5c54"))
        c.box(14, 16, 48, 46, body[2], 0.2, -0.4)
        c.ellipse(38, 39, 18, 18, body[0])
        for r in range(16, 2, -3):
            c.ellipse(38, 39, r, r, body[1] if (r // 3) % 2 else body[0], fill=False)
        c.ellipse(36, 37, 6, 6, body[1])
        c.ellipse(38, 39, 3.5, 3.5, hexc("101012"))
        c.rect(34, 8, 8, 8, body[1])
        c.hline(34, 41, 8, body[3])
        c.outline(hexc("0c0c10"))
    elif kind == "unknown":
        for y in range(S):
            for x in range(S):
                v = int(18 + 40 * ((math.sin(x * 2.1 + y * 0.3) * math.sin(y * 1.7 - x * 0.2)) * 0.5 + 0.5))
                c.a[y, x] = (v, v - 2, v + 6, 255)
        for y in range(0, S, 3):
            c.hline(0, S - 1, y, (0, 0, 0, 110))
        head = Mask().ellipse(38, 32, 13, 16).poly([(22, 76), (26, 52), (38, 48), (50, 52), (54, 76)]).arr()
        for y, x in zip(*np.nonzero(head)):
            c.a[y, x] = (8, 7, 11, 255)
        c.rect(32, 30, 3, 2, hexc("ff2a1a"))
        c.rect(42, 30, 3, 2, hexc("ff2a1a"))
        c.px(32, 30, hexc("ffb090"))
        c.px(42, 30, hexc("ffb090"))
    elif kind == "terminal":
        body = ramp5(hexc("2e3238"))
        c.box(10, 12, 56, 46, body[2], 0.2, -0.4)
        c.hline(11, 64, 13, body[4])
        c.rect(14, 16, 48, 34, hexc("0c1a18"))
        txt = ramp5(hexc("4ac8a0"))
        for i, y in enumerate(range(19, 46, 4)):
            ln = (i * 13) % 30 + 8
            for x in range(17, 17 + ln):
                if (x * 7 + i * 3) % 9 != 0:
                    c.px(x, y, txt[3] if i < 6 else txt[4])
        c.rect(17 + 9, 43, 3, 2, txt[4])
        for y in range(16, 50, 2):
            c.hline(14, 61, y, (0, 0, 0, 50))
        c.rect(30, 58, 16, 6, body[1])
        c.outline(hexc("0c0c10"))
    elif kind == "system":
        rr = ramp5(hexc("b02a24"))
        c.rect(12, 12, 52, 52, hexc("1c1216"))
        c.frame(12, 12, 52, 52, rr[1])
        c.frame(13, 13, 50, 50, rr[0])
        tri = Mask().poly([(38, 20), (56, 54), (20, 54)]).arr()
        for y, x in zip(*np.nonzero(tri)):
            c.a[y, x] = rr[3] if x + y < 72 else rr[2]
        c.rect(37, 31, 3, 12, hexc("1c1216"))
        c.rect(37, 46, 3, 3, hexc("1c1216"))
    for i in range(5):
        c.frame(i, i, S - 2 * i, S - 2 * i, (6, 4, 10, int(150 * (1 - i / 5) ** 1.5)))
    return c


HERO = {"skin": hexc("d9b49a"), "hair": hexc("2c2430"), "suit": hexc("2f4a5a"), "vest": hexc("d0662a"),
        "tag": hexc("c8a040"), "dirt": True, "tired": True, "iris": hexc("4a3428")}
RESEARCHER = {"skin": hexc("e0c2a8"), "hair": hexc("5e3e2c"), "suit": hexc("7a8c96"), "coat": hexc("dedcd4"),
              "hair_style": "long", "glasses": True, "tag": hexc("4a8ac0"), "iris": hexc("5a4030"),
              "tufts": [(25, 24, 22), (30, 29, 21), (35, 34, 19), (41, 43, 20), (47, 49, 22), (52, 53, 26)]}
CONTROLLER = {"skin": hexc("dcbca2"), "hair": hexc("6a5a52"), "suit": hexc("44444e"), "headset": True,
              "tag": hexc("c03030"), "jaw": 1, "iris": hexc("40342c"),
              "tufts": [(25, 23, 24), (30, 29, 22), (36, 36, 21), (42, 43, 21), (48, 50, 23), (53, 55, 26)]}


def main():
    for e in ("normal", "worried", "shocked", "determined", "hurt", "sad", "closed", "blank"):
        bust(HERO, e).save(f"faces/hero_{e}")
    for e in ("normal", "worried", "sad"):
        bust(RESEARCHER, e, (hexc("2a2c34"), hexc("0c0d12"))).save(f"faces/researcher_{e}")
    for e in ("normal", "worried", "determined"):
        bust(CONTROLLER, e, (hexc("34262a"), hexc("0f0a0c"))).save(f"faces/controller_{e}")
    for k in ("radio", "broadcast", "unknown", "terminal", "system"):
        device(k).save(f"faces/{k}")
    print("faces_pro ok")


if __name__ == "__main__":
    main()
