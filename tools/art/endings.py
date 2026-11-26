"""Ending illustrations: three dawn scenes outside the emergency exit, painted as parallax layers.

Each ending gets pictures/end_<id>_<layer>.png (380x180 painted, saved x2 = 760x360):
  sky   : gradient, sun, clouds          (slowest)
  far   : ridge, pylons, haze
  mid   : exit building, fence, asphalt, puddles
  near  : the subject (figure / empty suit / investigators)
  glow  : additive emissive bits (radio LED, door light, light bars)  - pulsed by the engine
  ghost : (witness) the static outline of where I stood                 - faded by the engine
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from px import GFX

LW, LH = 380, 180
HOR = 122                     # horizon line
VP = (236, HOR)               # vanishing point of the parking lot
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5
YY, XX = np.mgrid[0:LH, 0:LW]


# ---------------------------------------------------------------- helpers
def layer():
    return np.zeros((LH, LW, 4), float)


def stops(y, pts):
    """Piecewise-linear colour over y. pts: [(y, (r,g,b)), ...]"""
    ys = [p[0] for p in pts]
    out = np.zeros((len(y), 3))
    for c in range(3):
        out[:, c] = np.interp(y, ys, [p[1][c] for p in pts])
    return out


def noise1(n, seed, octaves=5, base=24):
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    amp, step = 1.0, base
    for _ in range(octaves):
        k = n // step + 2
        pts = rng.random(k)
        xs = np.arange(n) / step
        i = xs.astype(int)
        f = xs - i
        f = f * f * (3 - 2 * f)
        out += (pts[i] * (1 - f) + pts[i + 1] * f) * amp
        amp *= 0.5
        step = max(1, step // 2)
    return out / 1.9


def noise2(seed, sx=40, sy=12, octaves=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((LH, LW))
    amp = 1.0
    for o in range(octaves):
        gx, gy = LW // sx + 2, LH // sy + 2
        g = rng.random((gy, gx))
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((gx * sx, gy * sy), Image.BICUBIC)
        out += np.asarray(img, float)[:LH, :LW] / 255 * amp
        amp *= 0.5
        sx, sy = max(2, sx // 2), max(2, sy // 2)
    return out / 1.9


def paint(L, mask, rgb, a=255):
    rgb = np.asarray(rgb, float)
    if rgb.ndim == 1:
        L[mask, :3] = rgb
    else:
        L[mask, :3] = rgb[mask]
    L[mask, 3] = a


def draw(L, fn):
    """Run a PIL ImageDraw function on a scratch mask and return it as a bool array."""
    im = Image.new("L", (LW, LH), 0)
    fn(ImageDraw.Draw(im))
    return np.asarray(im) > 0


def rim(mask, dx, dy):
    """Pixels of mask whose neighbour toward (dx,dy) is empty (lit edge)."""
    sh = np.zeros_like(mask)
    ys, ye = max(0, dy), LH + min(0, dy)
    xs, xe = max(0, dx), LW + min(0, dx)
    sh[ys - dy:ye - dy, xs - dx:xe - dx] = mask[ys:ye, xs:xe]
    return mask & ~sh


def haze(L, col, k):
    m = L[..., 3] > 0
    L[m, :3] = L[m, :3] * (1 - k) + np.asarray(col, float) * k


def quantize(L, step=10):
    rgb = L[..., :3] / step + BAYER[YY % 4, XX % 4][..., None] * 0.85
    L[..., :3] = np.clip(np.round(rgb) * step, 0, 255)


def save(L, name):
    if name.endswith(("_near", "_glow", "_ghost")):
        L = np.roll(L, -10, axis=0)          # keep the subject clear of the cinematic letterbox
        L[-10:] = 0
    quantize(L)
    a = np.clip(L, 0, 255).astype(np.uint8)
    im = Image.fromarray(a, "RGBA").resize((LW * 2, LH * 2), Image.NEAREST)
    path = GFX / "pictures" / f"{name}.png"
    im.save(path)
    return path


# ---------------------------------------------------------------- shared pieces
def sky(pal, sun=None, clouds=0.5, seed=1):
    L = layer()
    col = stops(np.arange(LH), pal)
    L[..., :3] = col[:, None, :]
    L[..., 3] = 255
    if sun:
        sx, sy, r, scol = sun
        d = np.hypot(XX - sx, (YY - sy) * 1.15)
        glow = np.clip(1 - d / (r * 9), 0, 1) ** 2.2
        L[..., :3] += glow[..., None] * np.asarray(scol, float) * 0.55
        L[d <= r, :3] = np.minimum(255, np.asarray(scol, float) + 40)
    if clouds:
        n = noise2(seed, 64, 6)
        band = np.clip((n - (1 - clouds * 0.55)) * 3, 0, 1)
        band *= np.clip(1 - YY / (HOR + 4), 0, 1) ** 0.6
        lit = stops(np.arange(LH), [(0, pal[0][1]), (HOR, (255, 255, 255))])
        under = np.clip((n - 0.55) * 4, 0, 1)[..., None]
        ccol = np.asarray(pal[0][1], float) * 0.6 + lit[:, None, :] * 0.25 + under * 30
        L[..., :3] = L[..., :3] * (1 - band[..., None] * 0.7) + ccol * band[..., None] * 0.7
    return L


def ridge(L, base_y, amp, col, seed, haze_col, k):
    h = noise1(LW, seed, 5, 60)
    top = (base_y - h * amp).astype(int)
    m = YY >= top[None, :]
    m &= YY <= HOR + 2
    paint(L, m, col)
    # haze toward the bottom of each ridge
    hk = np.clip((YY - top[None, :]) / 22, 0, 1) * k
    L[m, :3] = L[m, :3] * (1 - hk[m, None]) + np.asarray(haze_col, float) * hk[m, None]
    return top


def far_layer(pal_far, haze_col, rim_col=None, pylons=True, lights=True, seed=3):
    L = layer()
    ridge(L, HOR - 6, 34, pal_far[0], seed, haze_col, 0.5)
    top2 = ridge(L, HOR + 1, 18, pal_far[1], seed + 5, haze_col, 0.35)
    if rim_col is not None:
        m = L[..., 3] > 0
        r = rim(m, 0, -1)
        L[r, :3] = L[r, :3] * 0.4 + np.asarray(rim_col, float) * 0.6
    if pylons:
        xs = [40, 118, 196, 274, 352]
        tops = []
        for i, x in enumerate(xs):
            hgt = 30 - i * 2
            base = HOR + 1
            m = draw(L, lambda d, x=x, h=hgt, b=base: (
                d.line([(x - 5, b), (x, b - h)], fill=255), d.line([(x + 5, b), (x, b - h)], fill=255),
                d.line([(x - 7, b - h + 7), (x + 7, b - h + 7)], fill=255),
                d.line([(x - 5, b - h + 12), (x + 5, b - h + 12)], fill=255),
                d.line([(x - 3, b - h // 2), (x + 3, b - h // 2 + 6)], fill=255)))
            paint(L, m, pal_far[2])
            tops.append((x, base - hgt + 7))
        for (x0, y0), (x1, y1) in zip(tops, tops[1:]):
            for side in (-7, 7):
                pts = []
                for i in range(41):
                    t = i / 40
                    pts.append((x0 + side + (x1 - x0) * t, y0 + (y1 - y0) * t + math.sin(t * math.pi) * 5))
                m = draw(L, lambda d, p=pts: d.line(p, fill=255))
                paint(L, m, pal_far[2], 200)
    if lights:
        rng = random.Random(seed)
        for _ in range(9):
            x = rng.randrange(150, LW)
            y = HOR - rng.randrange(0, 6)
            L[y, x, :3] = (255, 210, 150)
            L[y, x, 3] = 255
    return L


def lot_and_building(door_light, sign=True, wet=0.6, sky_ref=None, ash=0.0, seed=5, footprints=None):
    """Mid layer: exit block on the left, fence, the parking lot in perspective, puddles mirroring the sky."""
    L = layer()
    # asphalt
    m = YY >= HOR + 2
    asp = stops(np.arange(LH), [(HOR + 2, (52, 54, 60)), (LH, (22, 22, 26))])
    n = noise2(seed, 6, 3)
    paint(L, m, asp[:, None, :] * (0.88 + 0.24 * n[..., None]))
    # puddles reflecting the sky
    if sky_ref is not None and wet:
        pn = noise2(seed + 1, 30, 4)
        pm = m & (pn > 1 - wet * 0.45) & (YY > HOR + 8)
        flip = sky_ref[np.clip(2 * HOR - YY, 0, LH - 1), XX, :3]
        L[pm, :3] = flip[pm] * 0.4 + L[pm, :3] * 0.45
        edge = rim(pm, 0, -1)
        L[edge, :3] = L[edge, :3] * 0.6 + 80
    # parking lines converging on the vanishing point
    for i in range(-5, 9):
        xb = VP[0] + i * 70
        lm = draw(L, lambda d, xb=xb: d.line([(VP[0] + (xb - VP[0]) * 0.18, HOR + 6), (xb, LH)], fill=255))
        lm &= m
        L[lm, :3] = L[lm, :3] * 0.72 + np.array([150, 150, 140]) * 0.28
    if ash:
        rng = np.random.default_rng(seed + 9)
        sp = (rng.random((LH, LW)) < ash * np.clip((YY - HOR) / 60, 0, 1)) & m
        L[sp, :3] = L[sp, :3] * 0.3 + np.array([170, 170, 172]) * 0.7
    if footprints:
        for (x, y) in footprints:
            fm = draw(L, lambda d, x=x, y=y: d.ellipse([x - 1.5, y - 0.8, x + 1.5, y + 0.8], fill=255))
            L[fm, :3] *= 0.3
    # fence along the horizon
    for x in range(118, LW, 13):
        pm = (XX == x) & (YY >= HOR - 14) & (YY <= HOR + 3)
        paint(L, pm, (40, 42, 48))
    mesh = (YY >= HOR - 13) & (YY <= HOR + 2) & (XX >= 118) & (((XX + YY) % 4 == 0) | ((XX - YY) % 4 == 0))
    L[mesh, :3] = np.where(L[mesh, 3:4] > 0, L[mesh, :3] * 0.6 + 20, 46)
    L[mesh, 3] = np.maximum(L[mesh, 3], 150)
    paint(L, (YY == HOR - 14) & (XX >= 116), (60, 62, 68))
    # the exit block
    bm = (XX < 116) & (YY >= 58) & (YY <= HOR + 22) & (YY >= 58 + np.maximum(0, XX - 104) * 2)
    paint(L, bm, (38, 40, 46))
    for yy in range(66, HOR + 22, 9):
        paint(L, bm & (YY == yy), (30, 32, 37))
    for xx in range(8, 112, 24):
        paint(L, bm & (XX == xx), (32, 34, 40))
    paint(L, rim(bm, 0, -1), (74, 76, 84))
    paint(L, bm & (YY >= HOR + 18), (24, 25, 28))                    # base shadow
    # door
    dm = (XX >= 60) & (XX <= 84) & (YY >= 84) & (YY <= HOR + 20)
    paint(L, dm, door_light)
    paint(L, (XX >= 57) & (XX <= 87) & (YY == 82), (60, 62, 68))
    paint(L, ((XX == 58) | (XX == 86)) & (YY >= 82) & (YY <= HOR + 20), (60, 62, 68))
    door_open = (XX >= 84) & (XX <= 96) & (YY >= 84 + (XX - 84) // 3) & (YY <= HOR + 20 - (XX - 84) // 4)
    paint(L, door_open, (54, 56, 62))
    # light spilling from the door onto the lot
    spill = (YY > HOR + 20) & (np.abs(XX - 72 - (YY - HOR - 20) * 0.6) < 12 + (YY - HOR - 20) * 0.8)
    k = np.clip(1 - (YY - HOR - 20) / 40, 0, 1) * 0.35
    L[spill, :3] = L[spill, :3] * (1 - k[spill, None]) + np.asarray(door_light, float) * k[spill, None]
    if sign:
        paint(L, (XX >= 64) & (XX <= 80) & (YY >= 74) & (YY <= 78), (40, 160, 90))
    return L


def figure_back(L, x, foot, rim_col, rim_dir=(1, -1), led=None, glow=None):
    """07 seen from behind, small and still. Backlit silhouette with a rim of light."""
    body = (20, 22, 30)
    m = draw(L, lambda d: (
        d.ellipse([x - 4, foot - 41, x + 4, foot - 32], fill=255),             # head
        d.polygon([(x - 6, foot - 31), (x + 6, foot - 31), (x + 7, foot - 16), (x - 7, foot - 16)], fill=255),
        d.rectangle([x - 6, foot - 16, x - 2, foot], fill=255),                 # legs
        d.rectangle([x + 1, foot - 16, x + 5, foot], fill=255),
        d.polygon([(x - 7, foot - 30), (x - 9, foot - 17), (x - 7, foot - 16), (x - 5, foot - 29)], fill=255),
        d.polygon([(x + 7, foot - 30), (x + 9, foot - 17), (x + 7, foot - 16), (x + 5, foot - 29)], fill=255)))
    paint(L, m, body)
    paint(L, m & (YY == foot - 22), (60, 46, 34))                            # vest stripe in shadow
    r = rim(m, rim_dir[0], 0) | rim(m, 0, rim_dir[1])
    L[r, :3] = L[r, :3] * 0.25 + np.asarray(rim_col, float) * 0.75
    hair = m & (YY <= foot - 38)
    L[hair, :3] = L[hair, :3] * 0.7
    if led is not None:
        L[foot - 19, x + 6, :3] = led
        L[foot - 19, x + 6, 3] = 255
        if glow is not None:
            glow_dot(glow, x + 6, foot - 19, 5, led)


def long_shadow(L, x, foot, dx, length, alpha=0.55):
    pts = [(x - 6, foot), (x + 6, foot), (x + 6 + dx * length, foot + length), (x - 6 + dx * length * 0.9, foot + length)]
    m = draw(L, lambda d: d.polygon(pts, fill=255))
    L[m, :3] *= (1 - alpha)
    L[m, 3] = np.maximum(L[m, 3], 1)


def glow_dot(G, x, y, r, col, k=1.0):
    d = np.hypot(XX - x, YY - y)
    f = np.clip(1 - d / r, 0, 1) ** 1.8 * k
    G[..., :3] = np.minimum(255, G[..., :3] + f[..., None] * np.asarray(col, float))
    G[..., 3] = np.maximum(G[..., 3], (f > 0.01) * 255)


# ---------------------------------------------------------------- the three endings
def escape():
    pal = [(0, (34, 30, 62)), (50, (92, 60, 98)), (95, (214, 116, 92)), (HOR, (255, 196, 128)), (LH, (255, 196, 128))]
    S = sky(pal, sun=(262, HOR - 3, 9, (255, 220, 160)), clouds=0.75, seed=11)
    save(S, "end_escape_sky")
    F = far_layer([(70, 50, 78), (52, 38, 60), (36, 28, 44)], (196, 120, 110), rim_col=(255, 170, 120), seed=4)
    save(F, "end_escape_far")
    M = lot_and_building((255, 214, 150), sky_ref=S, wet=0.7, seed=6)
    save(M, "end_escape_mid")
    N = layer()
    G = layer()
    long_shadow(N, 232, 166, -0.35, 14)
    figure_back(N, 232, 166, (255, 186, 120), led=(90, 255, 140), glow=G)
    # foreground weeds and a fallen cone
    rng = random.Random(2)
    for _ in range(46):
        x = rng.randrange(0, LW)
        h = rng.randrange(3, 9)
        m = draw(N, lambda d, x=x, h=h: d.line([(x, LH), (x + rng.choice((-2, -1, 1, 2)), LH - h)], fill=255))
        paint(N, m, (24, 22, 26))
    cm = draw(N, lambda d: d.polygon([(312, 170), (330, 166), (332, 172), (314, 176)], fill=255))
    paint(N, cm, (200, 92, 40))
    paint(N, rim(cm, 0, -1), (255, 170, 110))
    save(N, "end_escape_near")
    glow_dot(G, 72, 100, 26, (120, 90, 50), 0.5)                       # light from the open door
    glow_dot(G, 72, 76, 9, (40, 200, 110), 0.6)                         # exit sign
    save(G, "end_escape_glow")


def shutdown():
    pal = [(0, (70, 74, 84)), (70, (110, 114, 122)), (HOR, (160, 162, 166)), (LH, (160, 162, 166))]
    S = sky(pal, sun=None, clouds=0.9, seed=21)
    save(S, "end_shutdown_sky")
    F = far_layer([(96, 98, 106), (80, 82, 90), (66, 68, 74)], (150, 152, 158), seed=8, lights=False)
    save(F, "end_shutdown_far")
    steps = []
    for i in range(9):                                                  # footprints in the ash that stop
        t = i / 8
        x = 92 + (196 - 92) * t + (2 if i % 2 else -2)
        y = HOR + 22 + (158 - HOR - 22) * t
        steps.append((x, y))
    M = lot_and_building((30, 32, 36), sign=False, sky_ref=S, wet=0.35, ash=0.035, seed=9, footprints=steps)
    save(M, "end_shutdown_mid")
    N = layer()
    G = layer()
    # the empty work suit, collapsed where it stood; the radio beside it
    suit = (40, 60, 72)
    sm = draw(N, lambda d: (
        d.polygon([(196, 164), (214, 158), (232, 162), (236, 170), (220, 174), (200, 172)], fill=255),
        d.polygon([(214, 158), (222, 150), (226, 152), (222, 160)], fill=255),       # sleeve
        d.polygon([(232, 164), (246, 168), (244, 172), (234, 170)], fill=255)))
    paint(N, sm, suit)
    paint(N, rim(sm, 0, -1), (90, 112, 122))
    vm = draw(N, lambda d: d.polygon([(204, 164), (212, 161), (214, 170), (206, 171)], fill=255))
    paint(N, vm, (150, 84, 44))
    paint(N, (YY == 167) & (XX >= 214) & (XX <= 228), (170, 170, 160))       # reflective stripe
    N[163, 220, :3] = (210, 170, 70)                                        # 07 tag
    N[163, 220, 3] = 255
    N[163, 221, :3] = (210, 170, 70)
    N[163, 221, 3] = 255
    rm = draw(N, lambda d: d.rectangle([252, 166, 258, 175], fill=255))
    paint(N, rm, (34, 36, 38))
    paint(N, (XX >= 253) & (XX <= 257) & (YY >= 167) & (YY <= 169), (44, 60, 52))   # dead screen
    paint(N, (XX == 255) & (YY >= 160) & (YY <= 165), (30, 30, 32))                    # antenna
    rng = np.random.default_rng(4)
    sp = (rng.random((LH, LW)) < 0.006) & (YY > HOR + 10)
    paint(N, sp, (190, 190, 194), 200)
    save(N, "end_shutdown_near")
    glow_dot(G, 255, 168, 4, (60, 90, 70), 0.0)
    save(G, "end_shutdown_glow")


def stamp_canvas(L, c, x, y):
    """Paste a px.Canvas sprite into a float layer (alpha-over)."""
    a = c.a.astype(float)
    h, w = a.shape[:2]
    for yy in range(h):
        ty = y + yy
        if not 0 <= ty < LH:
            continue
        for xx in range(w):
            tx = x + xx
            if 0 <= tx < LW and a[yy, xx, 3] > 0:
                k = a[yy, xx, 3] / 255
                L[ty, tx, :3] = L[ty, tx, :3] * (1 - k) * (L[ty, tx, 3] > 0) + a[yy, xx, :3] * k
                L[ty, tx, 3] = max(L[ty, tx, 3], a[yy, xx, 3])


def van_sprite(w, h):
    """Side view of a white investigation van facing left: roof light bar, glass, stripe, arches, wheels."""
    from px import Canvas, shade, hexc
    c = Canvas(w, h)
    white = hexc("d6d8dc")
    R = [shade(white, k) for k in (-0.55, -0.35, -0.18, 0, 0.18)]
    glass = [hexc("1c2634"), hexc("2c3c50"), hexc("5a7690")]
    body_top, body_bot = 4, h - 5
    nose = 9
    # silhouette: a box with a sloped bonnet/windscreen at the front (left)
    for y in range(body_top, body_bot + 1):
        x_start = max(0, nose - (y - body_top)) if y < body_top + nose else 0
        for x in range(x_start, w):
            c.px(x, y, R[3])
    c.hline(nose, w - 1, body_top, R[4])                        # roof lit edge
    c.hline(nose, w - 1, body_top + 1, R[4])
    for y in range(body_top, body_top + nose):                   # windscreen
        x0 = max(0, nose - (y - body_top))
        c.hline(x0 + 1, x0 + 3, y + 1, glass[1] if y > body_top + 2 else glass[2])
    for wx in range(nose + 5, w - 6, 9):                         # side windows
        c.rect(wx, body_top + 3, 7, 4, glass[0])
        c.hline(wx, wx + 6, body_top + 3, glass[1])
        c.px(wx + 1, body_top + 4, glass[2])
    c.rect(0, body_top + nose - 1, w, 1, R[2])                   # belt line shadow
    mid = (body_top + body_bot) // 2 + 2
    c.hline(1, w - 2, mid, hexc("2f5aa0"))                       # livery stripe
    c.hline(1, w - 2, mid + 1, hexc("1c3a70"))
    for y in range(body_bot - 3, body_bot + 1):                  # lower body falls into shade
        c.hline(0, w - 1, y, R[1] if y > body_bot - 2 else R[2])
    c.vline(w - 1, body_top, body_bot, R[1])
    c.vline(nose + 14, body_top + 8, body_bot - 2, R[2])         # door seam
    c.px(nose + 16, mid - 2, R[0])                               # handle
    c.rect(0, mid - 3, 2, 2, hexc("f2e8b0"))                     # headlight
    c.rect(w - 2, mid - 3, 2, 3, hexc("b02a24"))                 # tail light
    c.rect(nose + 6, 1, 12, 3, hexc("2a2a30"))                   # light bar
    c.rect(nose + 7, 1, 4, 2, hexc("e03a30"))
    c.rect(nose + 13, 1, 4, 2, hexc("3a6ae0"))
    for wx in (6, w - 9):                                        # arches and wheels
        c.ellipse(wx + 0.5, body_bot + 0.5, 5, 4.5, R[0])
        c.ellipse(wx + 0.5, body_bot + 1.5, 4, 4, hexc("16161a"))
        c.ellipse(wx + 0.5, body_bot + 1.5, 1.8, 1.8, hexc("8a8e94"))
        c.px(wx, body_bot + 1, hexc("c8ccd0"))
    for x in range(-1, w + 1):                                   # contact shadow
        c.blend(x, h - 1, (0, 0, 0, 120))
    c.outline(hexc("16161c"))
    c.selout()
    return c


def witness():
    pal = [(0, (110, 150, 196)), (70, (178, 196, 214)), (HOR, (244, 232, 210)), (LH, (244, 232, 210))]
    S = sky(pal, sun=(300, 56, 8, (255, 250, 230)), clouds=0.55, seed=31)
    save(S, "end_witness_sky")
    F = far_layer([(132, 150, 170), (110, 126, 146), (90, 100, 116)], (200, 210, 220), seed=12, lights=False)
    save(F, "end_witness_far")
    M = lot_and_building((200, 200, 190), sky_ref=S, wet=0.5, seed=13)
    save(M, "end_witness_mid")
    N = layer()
    G = layer()
    # two investigation vans (v3.2: hand-structured pixel sprites) and two investigators (the in-game sprites)
    for (x0, y0, w, h) in ((262, 138, 58, 24), (322, 132, 50, 21)):
        stamp_canvas(N, van_sprite(w + 8, h + 5), x0 - 8, y0 - 4)
        glow_dot(G, x0 + 17, y0 - 2, 9, (255, 40, 40), 0.9)
        glow_dot(G, x0 + 23, y0 - 2, 9, (40, 90, 255), 0.9)
    import pixel_chars as pc
    agent1 = {**pc.GUARD, "top": (40, 46, 60, 255), "pants": (34, 38, 48, 255), "cap": False, "headset": False}
    agent2 = {**pc.RESEARCHER, "coat": (120, 104, 84, 255), "top": (70, 66, 60, 255), "hair": (40, 34, 30, 255),
              "hair_style": "short", "accent": (200, 190, 160, 255)}
    for (x, foot, look) in ((246, 166, agent1), (288, 168, agent2)):
        fr = pc.frame(look, "left", 0)
        stamp_canvas(N, fr, x - 16, foot - 46)
    rec = draw(N, lambda d: d.rectangle([254, 140, 262, 145], fill=255))      # recorder held up
    paint(N, rec, (30, 30, 34))
    N[141, 256, :3] = (255, 60, 40)
    glow_dot(G, 256, 141, 4, (255, 60, 40), 0.8)
    save(N, "end_witness_near")
    save(G, "end_witness_glow")
    # the ghost: where I stood a moment ago
    Gh = layer()
    figure_back(Gh, 200, 166, (170, 255, 240), rim_dir=(-1, -1))
    m = Gh[..., 3] > 0
    rng = np.random.default_rng(7)
    keep = rng.random((LH, LW)) < 0.55
    Gh[m, :3] = np.array([110, 220, 210])
    Gh[m, 3] = 120
    Gh[m & ~keep, 3] = 0
    for y in range(LH):
        if m[y].any() and rng.random() < 0.3:
            Gh[y] = np.roll(Gh[y], rng.integers(-3, 4), axis=0)
    save(Gh, "end_witness_ghost")


def main():
    escape()
    shutdown()
    witness()
    print("endings ok")


if __name__ == "__main__":
    main()
