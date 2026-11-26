"""The Echoes (메아리) — audio-only reconstructions of 07, kept in the B-2 drainage level.

The coil rebuilt them from his voice alone, before it had the rest of his signal: no eyes ever formed.
Someone wound magnetic recording tape over the empty faces. They listen with a throat speaker that clicks.

Sheets (3 patterns x 4 dirs, 40x72 frames):
  echo        : slow hunched walk, head cocked, long arms hanging
  echo_alert  : head snapped up, jaw open, arms raised toward the sound
  (+ *_glow   : the throat speaker LED)
"""
from __future__ import annotations

import math
import random

import numpy as np

from px import Canvas, hexc, hstack, vstack

FW, FH = 40, 72
CX, FOOT = 20, 69
YY, XX = np.mgrid[0:FH, 0:FW]

OUT = hexc("0a0a0c")
SKIN = hexc("b4b6ae")
SKIN_D = hexc("878a84")
SUIT = hexc("4e5c54")
SUIT_D = hexc("37433d")
SUIT_F = hexc("27302b")
VEST = hexc("7c5a34")
TAPE = hexc("2a221c")
TAPE_L = hexc("7a6650")
FLESH = hexc("4c1a1c")
BONE = hexc("d0cab6")
SPK = hexc("3a3e42")


def disk(c, x, y, r, col):
    m = (XX + 0.5 - x) ** 2 + (YY + 0.5 - y) ** 2 <= r * r
    c.a[m] = (*col[:3], 255)


def oval(c, x, y, rx, ry, col, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = XX + 0.5 - x, YY + 0.5 - y
    u = (dx * ca + dy * sa) / max(rx, 0.3)
    v = (-dx * sa + dy * ca) / max(ry, 0.3)
    c.a[u * u + v * v <= 1] = (*col[:3], 255)


def capsule(c, p0, p1, r0, r1, col):
    (x0, y0), (x1, y1) = p0, p1
    n = int(math.hypot(x1 - x0, y1 - y0) * 2) + 2
    for i in range(n + 1):
        t = i / n
        disk(c, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t, col)


def chain(c, pts, radii, col):
    for i in range(len(pts) - 1):
        capsule(c, pts[i], pts[i + 1], radii[i], radii[i + 1], col)


def _out(alpha, dx, dy):
    p = np.pad(alpha, 2)
    return ~p[2 + dy:2 + dy + FH, 2 + dx:2 + dx + FW]


def shade(layer, hi=0.24, lo=0.42):
    a = layer.a[:, :, 3] > 0
    rgb = layer.a[:, :, :3].astype(float)
    hl = a & (_out(a, -1, 0) | _out(a, 0, -1))
    s1 = a & (_out(a, 1, 0) | _out(a, 0, 1))
    s2 = a & ~s1 & (_out(a, 2, 0) | _out(a, 0, 2) | _out(a, 1, 1))
    rgb[s2] *= np.array([1 - lo * 0.45, 1 - lo * 0.43, 1 - lo * 0.36])
    rgb[s1] *= np.array([1 - lo, 1 - lo * 0.95, 1 - lo * 0.8])
    rgb[hl] += (np.array([240, 248, 255]) - rgb[hl]) * hi
    layer.a[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)


def composite(dst, layers):
    for L in layers:
        m = L.a[:, :, 3] > 0
        dst.a[m] = L.a[m]


def fingers(c, wx, wy, dx, dy, L, col, n=4, spread=1.0, seed=0):
    rng = random.Random(seed)
    nx, ny = -dy, dx
    disk(c, wx, wy, 1.2, col)
    for f in range(n):
        o = (f - (n - 1) / 2) * spread
        l = L * (0.8 + 0.2 * ((f + seed) % 3) / 2)
        b = rng.uniform(-0.4, 0.4)
        kx, ky = wx + dx * l * 0.55 + nx * o, wy + dy * l * 0.55 + ny * o
        tx, ty = kx + (dx + nx * b) * l * 0.45, ky + (dy + ny * b) * l * 0.45
        c.line(wx, wy, kx, ky, col)
        c.line(kx, ky, tx, ty, col)
        c.px(tx, ty, OUT)


def head_front(c, x, y, mouth, tilt, glow):
    oval(c, x, y, 4.2, 5.6, SKIN, tilt)
    oval(c, x + 1.3, y + 1.2, 2.8, 4.2, SKIN_D, tilt)
    # tape wound over where the eyes never formed: three bands, uneven
    for k, (oy, th) in enumerate(((-2.2, 1.3), (-0.6, 1.1), (-3.6, 0.8))):
        ca, sa = math.cos(tilt), math.sin(tilt)
        for u in np.linspace(-4.6, 4.6, 26):
            px_ = x + u * ca - oy * sa
            py_ = y + u * sa + oy * ca + math.sin(u * 1.3 + k) * 0.3
            for w in range(int(th + 0.6)):
                c.px(px_, py_ + w, TAPE)
        c.px(x - 2 + k, y + oy - 0.3, TAPE_L)
    c.px(x + 4 + tilt * 2, y - 1, TAPE)                     # loose end
    c.px(x + 5 + tilt * 2, y, TAPE)
    c.px(x + 5 + tilt * 2, y + 1, TAPE_L)
    jl = 2.0 + mouth * 4.0
    oval(c, x + tilt * 1.5, y + 2.5 + jl / 2, 1.1 + mouth * 0.6, jl / 2 + 0.4, hexc("100809"))
    if mouth > 0.4:
        c.px(x - 1 + tilt * 1.5, y + 3, BONE)
        c.px(x + 1 + tilt * 1.5, y + 3, BONE)


def throat(c, x, y, glow, alert):
    disk(c, x, y, 1.6, SPK)
    c.px(x - 1, y, hexc("1a1c1e"))
    c.px(x + 1, y, hexc("1a1c1e"))
    c.px(x, y - 1, hexc("1a1c1e"))
    glow.append((x, y, 6 if alert else 4.5, (80, 220, 210), 0.65 if alert else 0.45))
    glow.append((x, y, 1.6, (200, 255, 250), 0.9))


def glow_canvas(points):
    g = Canvas(FW, FH)
    acc = np.zeros((FH, FW, 3), float)
    for x, y, r, col, k in points:
        d = np.hypot(XX + 0.5 - x, YY + 0.5 - y)
        acc += (np.clip(1 - d / r, 0, 1) ** 1.6 * k)[..., None] * np.array(col, float)
    acc = np.clip(acc, 0, 255)
    g.a[:, :, :3] = acc.astype(np.uint8)
    g.a[:, :, 3] = (acc.max(axis=2) > 2).astype(np.uint8) * 255
    return g


def finish(c):
    a = c.a[:, :, 3] > 0
    k = np.clip((YY - 40) / 32, 0, 1) * 0.35
    rgb = c.a[:, :, :3].astype(float) * (1 - k[..., None] * np.array([1, 0.95, 0.85]))
    c.a[:, :, :3] = np.where(a[..., None], rgb, c.a[:, :, :3]).astype(np.uint8)
    c.outline(OUT)
    c.selout(maxL=0.24)


def front(step, alert, phase, back=False):
    glow = []
    bob = 0 if step == 0 else -1
    tilt = (0.0 if alert else 0.42) + 0.08 * step
    hy = 15 + bob - (2 if alert else 0)
    sy = 25 + bob                    # shoulders (the left one hitched higher)
    hip = 43 + bob
    sh = Canvas(FW, FH)
    oval(sh, CX, FOOT + 0.5, 9, 2.2, (0, 0, 0))
    sh.a[:, :, 3] = (sh.a[:, :, 3] > 0) * 100
    legs, torso, arms, arm_far, head = (Canvas(FW, FH) for _ in range(5))
    # legs: thin, knees bent, bare pale feet
    for side, s in ((-1, step), (1, -step)):
        kx = CX + side * 3 + s * 0.5
        fx = CX + side * 3.5 + s * 1.2
        lift = 2 if s > 0 else 0
        chain(legs, [(CX + side * 2.5, hip), (kx, 56 - lift * 0.5), (fx, FOOT - 2 - lift)], [2.2, 1.7, 1.4], SUIT_D)
        oval(legs, fx + side * 0.6, FOOT - 1 - lift, 2.0, 1.1, SKIN_D)
    # torso: narrow, hunched, torn open on one side
    chain(torso, [(CX, sy + 1), (CX + 0.5, 34 + bob), (CX, hip)], [5.6, 5.0, 4.4], SUIT)
    if not back:
        oval(torso, CX + 2.2, 33 + bob, 1.6, 3.4, FLESH)
        torso.line(CX + 1.4, 31.5 + bob, CX + 3.2, 32 + bob, BONE)
        torso.line(CX + 1.4, 34.5 + bob, CX + 3.0, 35 + bob, BONE)
        for k in range(4):                                  # torn hem, patches
            torso.px(CX - 4 + k * 2.5, hip + 1 + (k % 2), SUIT_F)
        oval(torso, CX - 2.5, 29 + bob, 1.4, 2.0, SUIT_D)
        torso.line(CX - 4, 38 + bob, CX + 4, 38 + bob, VEST)
        throat(torso, CX + tilt * 1.5, sy - 1, glow, alert)
    else:
        for k in range(6):                                  # spine ridge
            torso.px(CX, sy + 1 + k * 3, shade_c(SUIT, 0.25))
            torso.px(CX, sy + 2 + k * 3, SKIN_D)
    # arms: far too long, hanging to the knees (alert: raised toward the sound)
    for side, lay in ((-1, arms), (1, arm_far if back else arms)):
        swing = -step * side * 1.2
        if alert:
            # reaching toward the sound (toward the viewer): forearms foreshortened, splayed hands at chest height
            el = (CX + side * 8.5, sy + 7)
            wr = (CX + side * 6.5 + side * (phase % 2) * 0.6, sy + 11)
            chain(lay, [(CX + side * 5, sy + 1 - (side < 0)), el, wr], [1.9, 1.7, 1.5], SUIT_D)
            disk(lay, wr[0], wr[1] + 1, 2.0, SKIN)
            fingers(lay, wr[0], wr[1] + 1.5, side * 0.55, 0.8, 7, SKIN, n=4, spread=1.5, seed=side + 3)
        else:
            el = (CX + side * 7, sy + 11 + swing * 0.3)
            wr = (CX + side * 7.5 + swing * 0.4, sy + 24)
            chain(lay, [(CX + side * 5, sy + 1 - (side < 0)), el, wr], [1.9, 1.5, 1.2], SUIT_D)
            capsule(lay, wr, (wr[0] + swing * 0.2, wr[1] + 3), 1.1, 1.0, SKIN)
            fingers(lay, wr[0], wr[1] + 3, 0.1 * side, 1, 8, SKIN, spread=0.9, seed=side + 7)
    # head
    if back:
        oval(head, CX, hy, 4.2, 5.6, SKIN_D, tilt)
        for k in range(3):
            head.line(CX - 4, hy - 3 + k * 1.5, CX + 4, hy - 2 + k * 1.5, TAPE)
        head.px(CX + 1, hy - 1, TAPE_L)
        head.line(CX + 1, hy, CX + 3, hy + 6, TAPE)         # the knot's tail
    else:
        head_front(head, CX + tilt * 3, hy, 1.0 if alert else 0.25, tilt if not alert else -0.25, glow)
    capsule(head, (CX, sy - 1), (CX + tilt * 2, hy + 4), 1.6, 1.5, SKIN_D)
    for L in (legs, torso, arms, arm_far, head):
        shade(L)
    c = Canvas(FW, FH)
    composite(c, [sh, arm_far, legs, torso, arms, head])
    finish(c)
    return c, glow_canvas(glow if not back else [])


def shade_c(col, k):
    return tuple(int(max(0, min(255, v + (255 - v) * k if k > 0 else v * (1 + k)))) for v in col[:3])


def side(step, alert, phase):
    """Facing right."""
    glow = []
    bob = 0 if step == 0 else -1
    lean = 3.5 if not alert else 1.0
    sy = 25 + bob
    hip = 43 + bob
    hx = CX + lean + 3
    hy = 15 + bob - (2 if alert else 0)
    sh = Canvas(FW, FH)
    oval(sh, CX, FOOT + 0.5, 8, 2.2, (0, 0, 0))
    sh.a[:, :, 3] = (sh.a[:, :, 3] > 0) * 100
    far, legs, torso, near, head = (Canvas(FW, FH) for _ in range(5))
    for lay, s, col in ((far, -step, SUIT_F), (legs, step, SUIT_D)):
        kx = CX + 1.5 + s * 2.5
        fx = CX + s * 4.0
        chain(lay, [(CX, hip), (kx, 56), (fx, FOOT - 2)], [2.1, 1.6, 1.4], col)
        oval(lay, fx + 1.2, FOOT - 1, 2.2, 1.0, SKIN_D if lay is legs else hexc("5e605a"))
    chain(torso, [(CX + lean, sy), (CX + lean * 0.5, 34 + bob), (CX, hip)], [4.6, 4.4, 4.0], SUIT)
    torso.line(CX + lean * 0.5 - 3, 38 + bob, CX + lean * 0.5 + 3, 38 + bob, VEST)
    for lay, s, col in ((far, step, SUIT_F), (near, -step, SUIT_D)):
        if alert:
            el = (CX + lean + 6, sy + 1)
            wr = (CX + lean + 12, sy - 4 + (phase % 2))
            chain(lay, [(CX + lean, sy + 1), el, wr], [1.8, 1.5, 1.2], col)
            fingers(lay, wr[0], wr[1], 1, -0.3, 7, SKIN if lay is near else SKIN_D, spread=1.0, seed=2)
        else:
            el = (CX + lean + 1 + s * 1.5, sy + 11)
            wr = (CX + lean + 2 + s * 2.5, sy + 23)
            chain(lay, [(CX + lean, sy + 1), el, wr], [1.8, 1.5, 1.2], col)
            fingers(lay, wr[0], wr[1] + 2, 0.25, 1, 8, SKIN if lay is near else SKIN_D, spread=0.8, seed=5)
    capsule(head, (CX + lean, sy - 1), (hx - 1, hy + 4), 1.6, 1.5, SKIN_D)
    oval(head, hx, hy, 4.0, 5.4, SKIN, 0.35 if not alert else -0.1)
    oval(head, hx - 1.2, hy + 1.2, 2.6, 3.8, SKIN_D, 0.35)
    for k, oy in enumerate((-2.2, -0.6, -3.6)):
        head.line(hx - 4, hy + oy - 0.5, hx + 4.3, hy + oy + 0.8, TAPE)
    head.px(hx + 4.5, hy - 1, TAPE_L)
    head.line(hx - 4, hy - 2, hx - 6, hy + 4, TAPE)        # tail
    jl = 2.0 + (4.0 if alert else 1.0)
    oval(head, hx + 2.2, hy + 2.8 + jl / 2, 1.0, jl / 2 + 0.3, hexc("100809"))
    throat(head, CX + lean + 2.2, sy - 1, glow, alert)
    for L in (far, legs, torso, near, head):
        shade(L)
    c = Canvas(FW, FH)
    composite(c, [sh, far, legs, torso, near, head])
    finish(c)
    return c, glow_canvas(glow)


def frame(d, step, alert, phase):
    if d == "down":
        return front(step, alert, phase)
    if d == "up":
        c, g = front(step, alert, phase, back=True)
        return c.flip_h(), g.flip_h()
    if d == "right":
        return side(step, alert, phase)
    c, g = side(step, alert, phase)
    return c.flip_h(), g.flip_h()


def sheet(alert):
    rows, grows = [], []
    for d in ("down", "left", "right", "up"):
        fr = [frame(d, s, alert, i) for i, s in enumerate((-1, 0, 1))]
        rows.append(hstack([f[0] for f in fr]))
        grows.append(hstack([f[1] for f in fr]))
    return vstack(rows), vstack(grows)


def main():
    for name, alert in (("echo", False), ("echo_alert", True)):
        s, g = sheet(alert)
        s.save("chars/" + name)
        g.save("chars/" + name + "_glow")
    print("echo ok")


if __name__ == "__main__":
    main()
