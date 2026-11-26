"""The Receiver (수신체) v3 — the first, failed reconstruction of maintenance tech 07.

Built from a joint skeleton with volumetric per-part shading (top-left key light, cold bounce, red rim from
its own chest coil). Every sheet has a matching *_glow sheet (eye + coil) that the game adds after lighting,
so in the dark only the hunched silhouette, the eye and the open chest are visible.

Sheets (3 patterns x 4 dirs, 56x88 frames):
  receiver        : lurching walk, head lolling, one arm dragging cables
  receiver_chase  : lunging, arms reaching, jaw unhinged
  receiver_still  : cutscene idle (head tilted, listening)
"""
from __future__ import annotations

import math
import random

import numpy as np

from px import Canvas, hexc, hstack, vstack

FW, FH = 56, 104
OFF = 16                 # v4: body drawn at its old coordinates, then lowered to make room for the neck + static head
CX, FOOT = 28, 85

OUT = hexc("0a080c")
SUIT = hexc("2e4654")
SUIT_D = hexc("22323e")
SUIT_F = hexc("1a252e")          # far side / in shadow
VEST = hexc("9a5228")
STRIPE = hexc("b8b8a8")
SKIN = hexc("aaa89a")
SKIN_D = hexc("7c786e")
SKIN_F = hexc("5e5a56")
BRUISE = hexc("5a4650")
FLESH = hexc("5a1418")
FLESH_D = hexc("320a0e")
BONE = hexc("d6d0bc")
METAL = hexc("625f5a")
METAL_D = hexc("43413e")
METAL_L = hexc("97938a")
CABLE = (hexc("26262a"), hexc("3a1616"), hexc("1e2c36"), hexc("4c4e50"))
TAG = hexc("b49038")
CLAW = hexc("2a2224")
EYE = hexc("ff3418")
EYE_C = hexc("ffe0c0")
COIL = hexc("e0301c")

YY, XX = np.mgrid[0:FH, 0:FW]


# ---------------------------------------------------------------- primitives (fast numpy masks)
def disk(c, x, y, r, col):
    m = (XX + 0.5 - x) ** 2 + (YY + 0.5 - y) ** 2 <= r * r
    c.a[m] = (*col[:3], 255)


def oval(c, x, y, rx, ry, col, ang=0.0, ring=None):
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = XX + 0.5 - x, YY + 0.5 - y
    u = (dx * ca + dy * sa) / max(rx, 0.3)
    v = (-dx * sa + dy * ca) / max(ry, 0.3)
    d = u * u + v * v
    m = d <= 1 if ring is None else (d <= 1) & (d >= ring)
    c.a[m] = (*col[:3], 255)


def capsule(c, p0, p1, r0, r1, col):
    (x0, y0), (x1, y1) = p0, p1
    n = int(math.hypot(x1 - x0, y1 - y0) * 2) + 2
    for i in range(n + 1):
        t = i / n
        disk(c, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t, col)


def chain(c, pts, radii, col):
    for i in range(len(pts) - 1):
        capsule(c, pts[i], pts[i + 1], radii[i], radii[i + 1], col)


def cable(c, p0, p1, sag, col, wob=0.0, seed=0):
    rng = random.Random(seed)
    (x0, y0), (x1, y1) = p0, p1
    n = int(math.hypot(x1 - x0, y1 - y0) * 1.5) + 2
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t + math.sin(t * math.pi) * sag + (rng.random() - 0.5) * wob
        y = y0 + (y1 - y0) * t + math.sin(t * math.pi) * abs(sag) * 0.3
        c.px(x, y, col)


def poly(c, pts, col):
    c.poly(pts, col)


# ---------------------------------------------------------------- shading
def _out(alpha, dx, dy):
    p = np.pad(alpha, 2)
    return ~p[2 + dy:2 + dy + FH, 2 + dx:2 + dx + FW]


def shade(layer: Canvas, hi=0.26, lo=0.42, rim=None):
    """Volumetric shading of one body part: highlight on top-left edges, two-step core shadow bottom-right."""
    a = layer.a[:, :, 3] > 0
    rgb = layer.a[:, :, :3].astype(float)
    hl = a & (_out(a, -1, 0) | _out(a, 0, -1))
    hl2 = a & ~hl & (_out(a, -2, 0) & _out(a, -1, -1))
    s1 = a & (_out(a, 1, 0) | _out(a, 0, 1))
    s2 = a & ~s1 & (_out(a, 2, 0) | _out(a, 0, 2) | _out(a, 1, 1))
    def lighten(m, k):
        rgb[m] = rgb[m] + (np.array([255, 248, 232]) - rgb[m]) * k
    def darken(m, k):
        rgb[m] = rgb[m] * np.array([1 - k, 1 - k * 0.95, 1 - k * 0.8])
    darken(s2, lo * 0.45)
    darken(s1, lo)
    lighten(hl2, hi * 0.4)
    lighten(hl, hi)
    if rim is not None:
        # red bounce from the chest coil on edges facing it
        rx, ry, rr = rim
        d = np.hypot(XX + 0.5 - rx, YY + 0.5 - ry)
        k = np.clip(1 - d / rr, 0, 1) * 0.55
        edge = a & (_out(a, 1, 0) | _out(a, -1, 0) | _out(a, 0, 1) | _out(a, 0, -1))
        kk = (k * edge)[..., None]
        rgb = rgb * (1 - kk) + np.array([210, 40, 26]) * kk
    layer.a[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)


def texture(layer: Canvas, seed, amount=7, density=0.35):
    layer.noise(0, 0, FW, FH, amount=amount, seed=abs(seed) + 1, density=density)


def composite(dst: Canvas, layers):
    for L in layers:
        m = L.a[:, :, 3] > 0
        dst.a[m] = L.a[m]


def finish(c: Canvas):
    # cold ambient: lower body sinks into darkness
    a = c.a[:, :, 3] > 0
    k = np.clip((YY - 50) / 40, 0, 1) * 0.35
    rgb = c.a[:, :, :3].astype(float) * (1 - k[..., None] * np.array([1, 0.95, 0.8]))
    c.a[:, :, :3] = np.where(a[..., None], rgb, c.a[:, :, :3]).astype(np.uint8)
    c.outline(OUT)
    c.selout(maxL=0.24, lit=-0.65, dark=-0.85)     # v3.2 selective outline


def glow_sheet(points):
    g = Canvas(FW, FH)
    acc = np.zeros((FH, FW, 3), float)
    for x, y, r, col, k in points:
        d = np.hypot(XX + 0.5 - x, YY + 0.5 - y)
        f = np.clip(1 - d / r, 0, 1) ** 1.6 * k
        acc += f[..., None] * np.array(col[:3], float)
    acc = np.clip(acc, 0, 255)
    g.a[:, :, :3] = acc.astype(np.uint8)
    g.a[:, :, 3] = (acc.max(axis=2) > 2).astype(np.uint8) * 255
    return g


# ---------------------------------------------------------------- body parts
def hand_claws(c, wx, wy, dirx, diry, length, spread, col, claw=CLAW, n=4, seed=0):
    """Long jointed fingers from the wrist along (dirx, diry)."""
    rng = random.Random(seed)
    nx, ny = -diry, dirx
    disk(c, wx, wy, 1.7, col)
    for f in range(n):
        o = (f - (n - 1) / 2) * spread
        L = length * (0.8 + 0.25 * ((f * 7 + seed) % 3) / 2)
        kx, ky = wx + dirx * L * 0.5 + nx * o, wy + diry * L * 0.5 + ny * o
        bend = rng.uniform(-0.6, 0.6)
        tx, ty = kx + (dirx + nx * bend * 0.4) * L * 0.5, ky + (diry + ny * bend * 0.4) * L * 0.5
        c.line(wx + nx * o * 0.4, wy + ny * o * 0.4, kx, ky, col)
        c.line(kx, ky, tx, ty, col)
        c.px(tx, ty, claw)
        c.px(tx + dirx, ty + diry, claw)


def dish(c, x, y, rx, ry, ang, face=True, eye_r=1.0, crack=True):
    """The receiver dish fused to the skull. face=False draws its back."""
    oval(c, x, y, rx + 0.8, ry + 0.8, METAL_D, ang)
    if not face:
        oval(c, x, y, rx, ry, METAL_D, ang)
        oval(c, x - 1, y - 1, rx * 0.6, ry * 0.6, METAL, ang)
        for k in range(4):                                         # rivets
            t = k * math.pi / 2 + 0.4
            c.px(x + math.cos(t) * rx * 0.75, y + math.sin(t) * ry * 0.75, METAL_L)
        return
    oval(c, x, y, rx, ry, METAL, ang)
    oval(c, x, y, rx, ry, METAL_L, ang, ring=0.82)
    oval(c, x + 0.4, y + 0.4, rx * 0.66, ry * 0.66, METAL_D, ang, ring=0.75)
    oval(c, x + 0.4, y + 0.4, rx * 0.36, ry * 0.36, hexc("2c2a28"), ang)
    if crack:
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(-0.9, 0.3), (-0.4, 0.1), (-0.1, 0.5), (0.3, 0.2), (0.6, 0.7)]
        prev = None
        for u, v in pts:
            px_ = x + (u * rx) * ca - (v * ry) * sa
            py_ = y + (u * rx) * sa + (v * ry) * ca
            if prev:
                c.line(prev[0], prev[1], px_, py_, OUT)
            prev = (px_, py_)
    # the eye
    disk(c, x + 0.4, y + 0.4, 1.3 * eye_r, hexc("5a0a06"))
    c.px(x, y, EYE)
    c.px(x + 1, y, EYE)
    c.px(x, y + 1, EYE)
    c.px(x, y - 0 if eye_r < 1.2 else y - 1, EYE_C)


def face_front(c, x, y, mouth, tilt, seed):
    """Pale sunken face of 07 hanging under the dish. mouth: 0 shut .. 1 unhinged."""
    oval(c, x, y, 4.3, 5.2, SKIN, tilt * 0.3)
    oval(c, x + 1.2, y + 1.5, 3.0, 3.6, SKIN_D, tilt * 0.3)        # sunken cheek on the shadow side
    # empty sockets
    for ex in (-1.8, 1.8):
        oval(c, x + ex + tilt, y - 0.6 + ex * tilt * 0.25, 1.1, 1.5, hexc("1a1214"))
    # unhinged jaw hanging past the chin
    jl = 2.5 + mouth * 4.5
    oval(c, x + tilt * 0.5, y + 2.6 + jl / 2, 1.5 + mouth * 0.5, jl / 2 + 0.6, hexc("140c0e"))
    for k in range(3):                                             # teeth
        c.px(x - 1 + k + tilt * 0.5, y + 2.4, BONE)
    if mouth > 0.4:
        c.px(x + tilt * 0.5, y + 2.6 + jl, BONE)
    # stitching wires across the jaw
    c.line(x - 3, y + 3, x + 3, y + 5 + mouth * 2, CABLE[3])


def coil(c, x, y, glow, big=False):
    """Open chest: torn suit, ribs, the receiving coil where the heart should be."""
    oval(c, x, y, 4.6, 6.6, FLESH)
    oval(c, x + 0.8, y + 1.2, 3.4, 5.0, FLESH_D)
    for k, yy in enumerate((y - 4.5, y - 2, y + 0.5, y + 3)):     # ribs, broken on one side
        w = 4.2 - abs(k - 1.5) * 0.5
        c.line(x - w, yy, x - 1.2, yy + 0.8, BONE)
        if k != 2:
            c.line(x + 1.2, yy + 0.8, x + w - (k % 2), yy, BONE)
    disk(c, x, y + 0.6, 2.3 if big else 1.9, hexc("6a1008"))
    oval(c, x, y + 0.6, 2.3 if big else 1.9, 1.5, COIL, ring=0.45)
    c.px(x, y + 0.6, EYE_C)
    glow.append((x, y + 0.6, 9 if big else 7, (255, 60, 30), 0.55 if big else 0.42))
    glow.append((x, y + 0.6, 2.6, (255, 190, 140), 0.9))



# ---------------------------------------------------------------- v4: the static head (잡음 인간)
STATIC_D = hexc("2a2a2e")
CORD = hexc("1c1c20")
HEADMASK: list = []      # per-frame head masks collected by front()/side(); drained by sheet()


def static_head(c, mask, x, y, rx, ry, seed, glow, chase=False, ang=0.0):
    """No face. Where the head should be there is only a ragged cloud of TV static.
    The base sprite carries a dark frozen noise; the game animates live static inside `mask` every frame."""
    rng = random.Random(seed)
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = XX + 0.5 - x, YY + 0.5 - y
    u = (dx * ca + dy * sa)
    v = (-dx * sa + dy * ca)
    th = np.arctan2(v / ry, u / rx)
    wob = np.zeros_like(th)
    for k in (3, 5, 7, 11):
        wob += rng.uniform(0.03, 0.09) * np.sin(k * th + rng.uniform(0, 6.3))
    r = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    m = r <= 1 + wob
    noise = np.array([rng.randint(24, 120) for _ in range(FW * FH)], dtype=np.uint8).reshape(FH, FW)
    scan = ((YY % 2) == 0) * 18
    val = np.clip(noise.astype(int) - scan, 10, 255).astype(np.uint8)
    c.a[m, 0] = val[m]
    c.a[m, 1] = val[m]
    c.a[m, 2] = np.clip(val[m].astype(int) + 8, 0, 255)
    c.a[m, 3] = 255
    mask.a[m] = (255, 255, 255, 255)
    # broken aerials sticking out of the top of the static
    for k in range(3):
        a0 = -math.pi / 2 + (k - 1) * 0.55 + rng.uniform(-0.15, 0.15) + ang
        L = rng.uniform(5, 9)
        x0, y0 = x + math.cos(a0) * rx * 0.8, y + math.sin(a0) * ry * 0.8
        x1, y1 = x0 + math.cos(a0) * L, y0 + math.sin(a0) * L
        c.line(x0, y0, x1, y1, METAL_D)
        c.px(x1, y1, METAL_L)
    # the faint cold light it gives off, red at the centre while it hunts
    glow.append((x, y, max(rx, ry) + 6, (150, 160, 175), 0.32 if not chase else 0.22))
    if chase:
        glow.append((x, y + 1, 7, (255, 40, 20), 0.55))


def head_pass(out, glow, hq):
    """Lower the finished body by OFF and grow the neck + static head above it."""
    out = out.shift(0, OFF)
    g = glow_sheet([(x, y + OFF, r, col, k) for x, y, r, col, k in glow])
    hg = []
    neck = Canvas(FW, FH)
    nx, ny = hq["neck"]
    hx, hy = hq["hx"], hq["hy"] + OFF
    capsule(neck, (nx, ny + OFF), (hx, hy + hq["ry"] * 0.6), 2.6, 1.7, SKIN_F if hq["back"] else SKIN_D)
    for k in range(4):                                            # cables wound round the neck
        t = 0.2 + k * 0.18
        neck.px(nx + (hx - nx) * t - 2, ny + OFF + (hy - ny - OFF) * t, CABLE[k])
        neck.px(nx + (hx - nx) * t + 2, ny + OFF + (hy - ny - OFF) * t + 1, CABLE[k])
    shade(neck, 0.25, 0.4)
    neck.outline(OUT)
    composite(out, [neck])
    head = Canvas(FW, FH)
    mask = Canvas(FW, FH)
    static_head(head, mask, hx, hy, hq["rx"], hq["ry"], hq["seed"], hg, hq["chase"], hq["ang"])
    if hq["cord"]:
        coiled_cord(head, hx - 1, hy + hq["ry"] - 1, hq["cord"][0], hq["cord"][1] + OFF, seed=hq["seed"])
    composite(out, [head])
    gh = glow_sheet(hg)
    g.a[:, :, :3] = np.clip(g.a[:, :, :3].astype(int) + gh.a[:, :, :3], 0, 255).astype(np.uint8)
    g.a[:, :, 3] = (g.a[:, :, :3].max(axis=2) > 2).astype(np.uint8) * 255
    HEADMASK.append(mask)
    return out, g


def coiled_cord(c, x0, y0, x1, y1, seed=0):
    """A telephone cord hanging out of the static where a mouth would be."""
    n = int(math.hypot(x1 - x0, y1 - y0) * 1.6) + 2
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t + math.sin(t * 22 + seed) * 1.1
        y = y0 + (y1 - y0) * t + math.cos(t * 22 + seed) * 0.6
        c.px(x, y, CORD if (i // 2) % 2 else CABLE[3])

# ---------------------------------------------------------------- views
def front(step, mode, phase, back=False):
    """Facing the camera (or, with back=True, seen from behind; caller mirrors)."""
    rng = random.Random(hash(("f", step, mode, phase, back)) & 0xFFFF)
    chase = mode == "chase"
    still = mode == "still"
    lurch = step
    bob = 0 if step == 0 else -1
    sway = math.sin(phase * 1.9 + step * 1.3)
    tilt = (-0.9 if still else 0.35 * step) + (0.5 if chase else 0) * (1 if phase % 2 else -1)
    glow = []
    shadow = Canvas(FW, FH)
    oval(shadow, CX, FOOT + 0.5, 14, 3.2, (0, 0, 0, 255))
    shadow.a[:, :, 3] = (shadow.a[:, :, 3] > 0) * 110

    lay_back, lay_legs, lay_torso, lay_arms, lay_head, pre, post = (Canvas(FW, FH) for _ in range(7))
    hy = 57 + bob

    # cables trailing from the back to the floor (seen beside the legs)
    for k, (sx, ex) in enumerate(((24, 18), (31, 39))):
        cable(pre, (sx + lurch, 36 + k * 4), (ex + sway, FOOT - k), (3 if ex > sx else -3), CABLE[k], 0.6, k + phase)

    # legs: viewer-left in the suit, viewer-right bare and too thin, knee bent the wrong way
    liftL = 3 if step == -1 else 0
    liftR = 3 if step == 1 else 0
    if chase:
        liftL, liftR = (4, 0) if step <= 0 else (0, 4)
    chain(lay_legs, [(24 + lurch, hy), (21, hy + 13 - liftL // 2), (21.5, FOOT - 2 - liftL)], [3.3, 2.5, 2.0], SUIT_D)
    oval(lay_legs, 21, FOOT - 1 - liftL, 2.8, 1.6, SKIN_D)
    chain(lay_legs, [(32 + lurch, hy), (36, hy + 14 - liftR // 2), (34.5, FOOT - 2 - liftR)], [2.6, 1.7, 1.5], SKIN_D)
    oval(lay_legs, 35, FOOT - 1 - liftR, 2.6, 1.5, SKIN_F)
    lay_legs.px(36, hy + 14 - liftR // 2, BONE)                  # knee cap through the skin
    capsule(lay_legs, (31 + lurch, hy - 1), (33 + lurch, hy + 6), 2.8, 2.2, SUIT_D)   # shredded trouser stump

    # torso: hunched, shoulders hiked above the head, asymmetric
    L = lurch
    sh_l = (13 + L, 31 - (2 if chase else 0))
    sh_r = (42 + L, 28 - (2 if chase else 0))
    poly(lay_torso, [(sh_l[0], sh_l[1]), (19 + L, 25), (25 + L, 27), (32 + L, 26), (38 + L, 23), (sh_r[0] + 1, sh_r[1]),
                     (41 + L, 38), (37 + L, 50), (34 + L, hy + 1), (23 + L, hy + 1), (19 + L, 49), (15 + L, 40)], SUIT)
    # shoulder blades / collar bones pushing out
    disk(lay_torso, 19 + L, 25.5, 2.2, SUIT)
    disk(lay_torso, 38 + L, 23.5, 2.4, SUIT)
    lay_torso.px(38 + L, 21, BONE)
    lay_torso.px(39 + L, 21, BONE)
    lay_torso.px(19 + L, 23, BONE)
    if not back:
        # vest remnants and reflective stripe, half torn off
        poly(lay_torso, [(15 + L, 31), (19 + L, 28), (21 + L, 45), (17 + L, 44)], VEST)
        poly(lay_torso, [(36 + L, 28), (39 + L, 27), (40 + L, 36), (37 + L, 37)], VEST)
        lay_torso.hline(22 + L, 30 + L, 51, STRIPE)
        lay_torso.hline(33 + L, 35 + L, 51, STRIPE)
        lay_torso.rect(35 + L, 30, 4, 2, TAG)                     # 07 name tag
        lay_torso.px(36 + L, 30, OUT)
        lay_torso.px(38 + L, 31, OUT)
        # bruised skin showing through tears
        for (tx, ty) in ((22, 48), (32, 46), (25, 54)):
            oval(lay_torso, tx + L, ty, 1.6, 1.0, BRUISE)
    else:
        # torn back: spine with cable sockets
        for k, yy in enumerate(range(29, hy - 2, 3)):
            disk(lay_torso, 28 + L + (k % 2) * 0.5, yy, 1.4, SKIN_D)
            lay_torso.px(28 + L, yy - 1, BONE)
            if k in (2, 5, 8):
                disk(lay_torso, 28 + L, yy, 1.2, METAL_D)
        lay_torso.hline(19 + L, 37 + L, 51, STRIPE)
        poly(lay_torso, [(20 + L, 30), (26 + L, 28), (25 + L, 42), (21 + L, 40)], SKIN_D)   # flayed shoulder blade

    # arms. viewer-left: far too long, dragging claws. viewer-right: snapped, cables spilling from the forearm
    if chase:
        la = [sh_l, (6 + L, 40), (12 + L, 50 + sway)]
        chain(lay_arms, la[:2], [3.0, 2.3], SUIT)
        capsule(lay_arms, la[1], la[2], 2.1, 1.7, SKIN)
        hand_claws(lay_arms, la[2][0], la[2][1], 0.45, 1, 10, 1.8, SKIN, seed=1)
        ra = [sh_r, (50 + L, 38), (44 + L, 49 - sway)]
        chain(lay_arms, ra[:2], [2.8, 2.1], SUIT_D)
        capsule(lay_arms, ra[1], ra[2], 1.9, 1.5, SKIN_D)
        lay_arms.px(50 + L, 37, BONE)
        hand_claws(lay_arms, ra[2][0], ra[2][1], -0.45, 1, 9, 1.7, SKIN_D, seed=2)
    else:
        el = (10 + L + sway * 0.5, 50)
        wr = (11 + L + sway, 69)
        chain(lay_arms, [sh_l, el], [3.0, 2.3], SUIT)
        capsule(lay_arms, el, wr, 2.0, 1.4, SKIN)
        lay_arms.px(el[0] - 1, el[1], BONE)
        hand_claws(lay_arms, wr[0], wr[1], 0.05, 1, 10, 1.3, SKIN, seed=3)
        er = (47 + L, 42)
        wr2 = (43 + L - sway * 0.5, 53)
        chain(lay_arms, [sh_r, er], [2.8, 2.0], SUIT_D)
        capsule(lay_arms, er, wr2, 1.7, 1.3, SKIN_D)
        lay_arms.px(er[0] + 1, er[1] - 1, BONE)
        lay_arms.px(er[0] + 2, er[1] - 2, BONE)
        hand_claws(lay_arms, wr2[0], wr2[1], -0.4, 0.9, 6, 1.0, SKIN_F, n=3, seed=4)
        for k in range(3):
            cable(post, (wr2[0] + k - 1, wr2[1]), (44 + L + k * 2 + sway, FOOT - 1 + k % 2), 1.5, CABLE[k + 1], 0.4, k)

    # v4: a long bare neck rising out of the hunched shoulders, topped by a cloud of static instead of a head
    hx = 28 + L + tilt * 2.2
    hyy = (2 if chase else 0) + (2 if still else 0)
    hq = dict(neck=(28 + L, 27), hx=hx, hy=hyy, rx=10.0 if chase else 9.0, ry=11.0 if chase else 10.0,
              seed=step * 7 + phase * 13 + (3 if back else 0), chase=chase, ang=tilt * 0.12, back=back,
              cord=None if back else (31 + L + sway, 44))
    shade(lay_back, 0.1, 0.3)
    shade(lay_legs, 0.18, 0.45)
    shade(lay_torso, 0.22, 0.42, rim=None if back else (28 + L, 40, 12))
    shade(lay_arms, 0.26, 0.42, rim=None if back else (28 + L, 40, 16))
    shade(lay_head, 0.3, 0.4)
    for i, Ly in enumerate((lay_legs, lay_torso, lay_arms)):
        texture(Ly, seed=i * 31 + phase + step * 7)

    c = Canvas(FW, FH)
    composite(c, [lay_back, lay_legs, lay_torso])
    if not back:
        coil(c, 28 + L, 40, glow, big=chase)
    composite(c, [lay_arms, lay_head])
    finish(c)
    out = Canvas(FW, FH)
    composite(out, [shadow, pre, c, post])
    return head_pass(out, glow, hq)


def side(step, mode, phase):
    """Facing right; LEFT is the mirror."""
    chase = mode == "chase"
    still = mode == "still"
    sway = math.sin(phase * 1.7 + step)
    glow = []
    shadow = Canvas(FW, FH)
    oval(shadow, CX, FOOT + 0.5, 13, 3, (0, 0, 0, 255))
    shadow.a[:, :, 3] = (shadow.a[:, :, 3] > 0) * 110
    far, back, legs, torso, arms, head, pre, post = (Canvas(FW, FH) for _ in range(8))
    bob = 0 if step == 0 else -1
    hp = (22, 57 + bob)
    s = step * (7 if chase else 5)
    lean = 6 if chase else 0

    # cables dragging behind
    for k in range(3):
        cable(pre, (24 - k, 38 + k * 4), (7 + k * 4 - abs(s) * 0.3, FOOT - k), -2 - k, CABLE[k], 0.6, k + phase)

    # far leg (bare, darker) and near leg (suit), knees forward
    chain(far, [hp, (hp[0] + 3 - s / 2, 70), (hp[0] - s * 0.8, FOOT - 2)], [2.3, 1.6, 1.4], SKIN_F)
    oval(far, hp[0] - s * 0.8 + 1.5, FOOT - 1, 2.8, 1.3, SKIN_F)
    lift = 3 if (step != 0) else 0
    chain(legs, [hp, (hp[0] + 4 + s / 2, 70 - lift), (hp[0] + s * 0.8, FOOT - 2 - lift)], [3.4, 2.5, 2.0], SUIT_D)
    oval(legs, hp[0] + s * 0.8 + 1.8, FOOT - 1 - lift, 3.0, 1.5, SKIN_D)

    # torso: a hump with the head hanging forward below the shoulder line
    shp = (33 + lean, 30 + lean // 2)
    poly(torso, [(hp[0] - 2, hp[1] + 1), (18, 47), (18, 38), (20, 30), (24, 25), (29, 24), (shp[0] + 1, shp[1] - 3),
                 (shp[0] + 2, shp[1] + 8), (30 + lean // 2, 46), (27, hp[1] + 1)], SUIT)
    for k, yy in enumerate(range(27, 50, 3)):                       # vertebrae ridge on the hump
        xx = 19 + abs(yy - 34) * 0.12 - (k % 2) * 0.4 - (1 if yy < 34 else 0) * (34 - yy) * 0.25 + 1
        disk(torso, xx, yy, 1.3, SKIN_D)
        torso.px(xx - 1, yy, BONE)
    poly(torso, [(28, 30), (31, 29), (32, 44), (29, 45)], VEST)
    torso.hline(20, 30, 51, STRIPE)
    # far arm: snapped, only cables and a stump visible behind the body
    capsule(far, (shp[0] - 3, shp[1] + 2), (shp[0] + 1, shp[1] + 12), 2.0, 1.5, SUIT_F)


    # v4: neck stretched up and forward, the static cloud where a head should be
    hx, hy = (shp[0] + 12, shp[1] - 20) if chase else (shp[0] + 6, shp[1] - 27 + (2 if still else 0))
    hq = dict(neck=(shp[0] - 1, shp[1] - 2), hx=hx, hy=hy, rx=9.0 if chase else 8.0, ry=10.0,
              seed=phase * 11 + step * 5 + 40, chase=chase, ang=0.35 if chase else 0.1, back=False,
              cord=(shp[0] + 5, shp[1] + 12))
    # coil light leaking through the ribs at the front of the chest
    torso.px(shp[0] + 2, shp[1] + 7, COIL)
    torso.px(shp[0] + 2, shp[1] + 9, COIL)
    glow.append((shp[0] + 2, shp[1] + 8, 8 if chase else 6, (255, 60, 30), 0.4))

    # near arm: hangs to the ankle, claws; reaching forward when chasing
    if chase:
        el, wr = (shp[0] + 8, shp[1] + 6), (shp[0] + 15, shp[1] + 8 + sway)
        chain(arms, [shp, el], [2.8, 2.2], SUIT)
        capsule(arms, el, wr, 1.9, 1.4, SKIN)
        hand_claws(arms, wr[0], wr[1], 1, 0.15, 9, 1.3, SKIN, seed=5)
        el2, wr2 = (shp[0] + 6, shp[1] + 11), (shp[0] + 13, shp[1] + 14 - sway)
        capsule(far, el2, wr2, 1.6, 1.2, SKIN_F)
        hand_claws(far, wr2[0], wr2[1], 1, 0.3, 8, 1.2, SKIN_F, seed=6)
    else:
        swing = -step * 3 + sway
        el, wr = (shp[0] + 2 + swing * 0.4, shp[1] + 18), (shp[0] + 4 + swing, shp[1] + 37)
        chain(arms, [shp, el], [2.8, 2.2], SUIT)
        capsule(arms, el, wr, 1.9, 1.3, SKIN)
        arms.px(el[0] + 1, el[1], BONE)
        hand_claws(arms, wr[0], wr[1], 0.35, 1, 10, 1.2, SKIN, seed=7)

    shade(back, 0.1, 0.3)
    shade(far, 0.08, 0.3)
    shade(legs, 0.18, 0.45)
    shade(torso, 0.24, 0.42)
    shade(arms, 0.26, 0.42)
    shade(head, 0.3, 0.4)
    for i, Ly in enumerate((legs, torso, arms)):
        texture(Ly, seed=i * 17 + phase + step * 5)
    c = Canvas(FW, FH)
    composite(c, [back, far, legs, torso, head, arms])
    finish(c)
    out = Canvas(FW, FH)
    composite(out, [shadow, pre, c, post])
    return head_pass(out, glow, hq)


def mirror(cg):
    c, g = cg
    HEADMASK[-1] = HEADMASK[-1].flip_h()
    return c.flip_h(), g.flip_h()


def frame(d, step, mode, phase):
    if d == "down":
        return front(step, mode, phase)
    if d == "up":
        return mirror(front(step, mode, phase, back=True))
    if d == "right":
        return side(step, mode, phase)
    return mirror(side(step, mode, phase))


def sheet(mode="walk", phase=0):
    rows, grows, mrows = [], [], []
    for d in ("down", "left", "right", "up"):
        fr, ms = [], []
        for i, s in enumerate((-1, 0, 1)):
            fr.append(frame(d, s, mode, phase + i))
            ms.append(HEADMASK.pop())
        rows.append(hstack([f[0] for f in fr]))
        grows.append(hstack([f[1] for f in fr]))
        mrows.append(hstack(ms))
    return vstack(rows), vstack(grows), vstack(mrows)


def main():
    for name, mode, ph in (("receiver", "walk", 0), ("receiver_chase", "chase", 0), ("receiver_still", "still", 5)):
        s, g, mk = sheet(mode, ph)
        s.save("chars/" + name)
        g.save("chars/" + name + "_glow")
        mk.save("chars/" + name + "_head")
    print("monster ok")


if __name__ == "__main__":
    main()
