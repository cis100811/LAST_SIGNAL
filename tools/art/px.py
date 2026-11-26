"""Tiny pixel-art toolkit on top of numpy RGBA arrays.

Canvas arrays are uint8 (h, w, 4). Coordinates are (x, y). All helpers clip safely.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GFX = ROOT / "assets" / "gfx"


# ----------------------------------------------------------------------
# colour helpers
# ----------------------------------------------------------------------
def hexc(h: str, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _lab(r, g, b):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = lin(r), lin(g), lin(b)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _rgb(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    out = []
    for c in (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
              -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
              -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s):
        c = max(0.0, min(1.0, c))
        c = c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        out.append(int(round(c * 255)))
    return out


_SHADE = {}


def shade(c, k: float):
    """Hue-shifted shading. k<0 darkens towards cool violet, k>0 lightens towards warm yellow
    (the classic pixel-art ramp: shadows are not just darker, they turn bluer)."""
    key = (tuple(c), round(k, 4))
    hit = _SHADE.get(key)
    if hit:
        return hit
    r, g, b = c[:3]
    a = c[3] if len(c) > 3 else 255
    L, A, B = _lab(r, g, b)
    C = math.hypot(A, B)
    h = math.atan2(B, A)
    if k >= 0:
        L2 = L + (0.97 - L) * k * 0.92
        target, rot = math.radians(85), 0.55 * k
        C2 = C * (1 - 0.35 * k) + 0.018 * k
    else:
        kk = -k
        L2 = L * (1 - kk * 0.82)
        target, rot = math.radians(290), 0.45 * kk
        C2 = C * (1 + 0.15 * kk) * (1 - 0.5 * kk * kk) + 0.022 * kk
    if C < 0.012:
        h = target
    d = (target - h + math.pi) % (2 * math.pi) - math.pi
    h2 = h + d * min(1.0, rot)
    out = (*_rgb(L2, C2 * math.cos(h2), C2 * math.sin(h2)), a)
    _SHADE[key] = out
    return out


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def ramp(base, n=5, lo=-0.55, hi=0.35):
    return [shade(base, lo + (hi - lo) * i / (n - 1)) for i in range(n)]


# ----------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), dtype=np.uint8)
        if fill[3]:
            self.a[:, :] = fill

    # primitives ---------------------------------------------------------
    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if len(c) == 4 and c[3] < 255:
                self.blend(x, y, c)
            else:
                self.a[y, x] = (*c[:3], 255)

    def blend(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            a = c[3] / 255
            dst = self.a[y, x].astype(float)
            out_a = a + dst[3] / 255 * (1 - a)
            if out_a <= 0:
                return
            rgb = (np.array(c[:3]) * a + dst[:3] * dst[3] / 255 * (1 - a)) / out_a
            self.a[y, x] = (*rgb.astype(np.uint8), int(out_a * 255))

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return tuple(int(v) for v in self.a[y, x])
        return (0, 0, 0, 0)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        if len(c) == 4 and c[3] < 255:
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    self.blend(xx, yy, c)
        else:
            self.a[y0:y1, x0:x1] = (*c[:3], 255)

    def frame(self, x, y, w, h, c):
        self.hline(x, x + w - 1, y, c)
        self.hline(x, x + w - 1, y + h - 1, c)
        self.vline(x, y, y + h - 1, c)
        self.vline(x + w - 1, y, y + h - 1, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1):
            self.px(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(int(min(y0, y1)), int(max(y0, y1)) + 1):
            self.px(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                d = ((x + 0.5 - cx) / max(rx, 0.1)) ** 2 + ((y + 0.5 - cy) / max(ry, 0.1)) ** 2
                if fill and d <= 1:
                    self.px(x, y, c)
                elif not fill and 0.7 <= d <= 1.15:
                    self.px(x, y, c)

    def poly(self, pts, c):
        """Scanline polygon fill."""
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y + 0.5 < y1) or (y1 <= y + 0.5 < y0):
                    xs.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[i])), int(round(xs[i + 1]))):
                    self.px(x, y, c)

    # shaded shapes ------------------------------------------------------
    def box(self, x, y, w, h, base, light=0.18, dark=-0.35, outline=None, bevel=1):
        """Rectangle with top-left highlight and bottom-right shadow."""
        self.rect(x, y, w, h, base)
        hi, lo = shade(base, light), shade(base, dark)
        for i in range(bevel):
            self.hline(x + i, x + w - 1 - i, y + i, hi)
            self.vline(x + i, y + i, y + h - 1 - i, hi)
            self.hline(x + i, x + w - 1 - i, y + h - 1 - i, lo)
            self.vline(x + w - 1 - i, y + i, y + h - 1 - i, lo)
        if outline:
            self.frame(x - 1, y - 1, w + 2, h + 2, outline)

    def gradient_v(self, x, y, w, h, c_top, c_bot, dither=True):
        for yy in range(h):
            t = yy / max(1, h - 1)
            for xx in range(w):
                tt = t
                if dither:
                    tt += (BAYER4[yy % 4][xx % 4] - 7.5) / 16 / max(4, h / 2)
                self.px(x + xx, y + yy, mix(c_top, c_bot, max(0, min(1, tt))))

    # texture -----------------------------------------------------------
    def noise(self, x, y, w, h, amount=10, seed=0, mono=True, density=1.0):
        """Clustered material grain: smooth blotches quantised to 3 bands (no per-pixel TV static).
        Full-screen pictures keep fine film grain instead (clusters read as blotches at that scale)."""
        rng = np.random.default_rng(seed)
        if self.w * self.h > 160 * 160:
            return self._film_grain(x, y, w, h, amount, rng, mono, density)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        hh, ww = y1 - y0, x1 - x0
        low = rng.random((hh // 3 + 3, ww // 3 + 3))
        up = low.repeat(3, 0).repeat(3, 1)
        off = rng.integers(0, 3, 2)
        up = up[off[0]:off[0] + hh + 2, off[1]:off[1] + ww + 2]
        sm = sum(up[dy:dy + hh, dx:dx + ww] for dy in range(3) for dx in range(3)) / 9
        sm = sm + (rng.random((hh, ww)) - 0.5) * 0.12
        band = 0.17 * min(1.0, density * 1.6)
        q = np.where(sm > 0.5 + 0.12 - band * 0.0 + (0.17 - band), 1, np.where(sm < 0.5 - 0.12 - (0.17 - band), -1, 0))
        n = (q * max(2, int(amount * 0.75)))[..., None]
        reg = self.a[y0:y1, x0:x1, :3].astype(int)
        mask = self.a[y0:y1, x0:x1, 3] > 0
        reg = np.clip(reg + n, 0, 255)
        self.a[y0:y1, x0:x1, :3] = np.where(mask[..., None], reg, self.a[y0:y1, x0:x1, :3])

    def _film_grain(self, x, y, w, h, amount, rng, mono, density):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        reg = self.a[y0:y1, x0:x1, :3].astype(int)
        mask = self.a[y0:y1, x0:x1, 3] > 0
        if mono:
            n = rng.integers(-amount, amount + 1, size=reg.shape[:2])[..., None]
        else:
            n = rng.integers(-amount, amount + 1, size=reg.shape)
        if density < 1:
            n = n * (rng.random(reg.shape[:2]) < density)[..., None]
        reg = np.clip(reg + n, 0, 255)
        self.a[y0:y1, x0:x1, :3] = np.where(mask[..., None], reg, self.a[y0:y1, x0:x1, :3])

    def speckle(self, x, y, w, h, c, count, seed=0):
        rng = random.Random(seed)
        for _ in range(count):
            self.px(x + rng.randrange(w), y + rng.randrange(h), c)

    def outline(self, c=(16, 14, 18, 255), only_outer=True):
        """Add 1px outline around opaque pixels (in transparent neighbours)."""
        alpha = self.a[:, :, 3] > 0
        pad = np.pad(alpha, 1)
        neigh = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
        edge = neigh & ~alpha
        self.a[edge] = c

    def bevel_regions(self, hi=0.24, lo=-0.26, spec=0.5, min_size=5, skip_dark=40, max_busy=1.0):
        """Material shading for flat-colour art: every flat colour region gets a lit top-left inner edge,
        a shaded bottom-right inner edge and one specular pixel - light from the upper left."""
        a = self.a
        h, w = a.shape[:2]
        solid = a[:, :, 3] >= 200
        key = (a[:, :, 0].astype(np.int64) << 16) | (a[:, :, 1].astype(np.int64) << 8) | a[:, :, 2]
        key = np.where(solid, key, -1)
        lum = a[:, :, 0] * 0.3 + a[:, :, 1] * 0.55 + a[:, :, 2] * 0.15
        kp = np.pad(key, 1, constant_values=-1)
        diff = ((kp[:-2, 1:-1] != key).astype(int) + (kp[2:, 1:-1] != key) + (kp[1:-1, :-2] != key) +
                (kp[1:-1, 2:] != key))
        if solid.sum() and ((diff >= 2) & solid).sum() / solid.sum() > max_busy:
            return          # textured surface: bevelling every grain would only add noise
        seen = np.zeros((h, w), bool)
        new = a.copy()
        for y0 in range(h):
            for x0 in range(w):
                if seen[y0, x0] or key[y0, x0] < 0:
                    continue
                k0 = key[y0, x0]
                stack = [(x0, y0)]
                seen[y0, x0] = True
                region = []
                while stack:
                    x, y = stack.pop()
                    region.append((x, y))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < w and 0 <= yy < h and not seen[yy, xx] and key[yy, xx] == k0:
                            seen[yy, xx] = True
                            stack.append((xx, yy))
                if len(region) < min_size or lum[y0, x0] < skip_dark:
                    continue
                base = tuple(int(v) for v in a[y0, x0])
                c_hi, c_lo = shade(base, hi), shade(base, lo)
                rs = set(region)
                best = None
                for x, y in region:
                    up = (x, y - 1) not in rs
                    lf = (x - 1, y) not in rs
                    dn = (x, y + 1) not in rs
                    rt = (x + 1, y) not in rs
                    if (dn or rt) and not (up or lf):
                        new[y, x] = c_lo
                    elif (up or lf) and not (dn or rt):
                        new[y, x] = c_hi
                    if up and lf and (best is None or x + y < best[0] + best[1]):
                        best = (x, y)
                if best and len(region) >= 10 and spec:
                    bx, by = best
                    if (bx + 1, by + 1) in rs:
                        new[by + 1, bx + 1] = shade(base, spec)
        self.a = new

    def selout(self, maxL=0.30, lit=-0.62, dark=-0.78):
        """Selective outline: recolour the 1px dark rim by the colour it encloses (bottom/right darker)."""
        a = self.a
        solid = a[:, :, 3] >= 200
        h, w = solid.shape
        pad = np.pad(solid, 1)
        t_up, t_dn, t_lf, t_rt = ~pad[:-2, 1:-1], ~pad[2:, 1:-1], ~pad[1:-1, :-2], ~pad[1:-1, 2:]
        edge = solid & (t_up | t_dn | t_lf | t_rt)
        lum = a[:, :, 0] * 0.3 + a[:, :, 1] * 0.55 + a[:, :, 2] * 0.15
        rim = edge & (lum < 48)
        inner = solid & ~rim
        new = a.copy()
        for y, x in zip(*np.nonzero(rim)):
            best = None
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and inner[yy, xx]:
                    l = lum[yy, xx]
                    if best is None or l > best[0]:
                        best = (l, tuple(int(v) for v in a[yy, xx]))
            if best is None or best[0] < 30:
                continue
            k = lit if (t_up[y, x] or t_lf[y, x]) and not (t_dn[y, x] or t_rt[y, x]) else dark
            col = shade(best[1], k)
            Lc = _lab(*col[:3])[0]
            while Lc > maxL and k > -0.97:
                k -= 0.06
                col = shade(best[1], k)
                Lc = _lab(*col[:3])[0]
            new[y, x] = (*col[:3], a[y, x, 3])
        self.a = new

    def inner_outline(self, c, threshold=0):
        """Darken opaque pixels touching transparency (selective outline look)."""
        alpha = self.a[:, :, 3] > threshold
        pad = np.pad(alpha, 1)
        neigh_t = ~pad[:-2, 1:-1] | ~pad[2:, 1:-1] | ~pad[1:-1, :-2] | ~pad[1:-1, 2:]
        edge = neigh_t & alpha
        self.a[edge] = c

    def paste(self, other: "Canvas", x, y):
        for yy in range(other.h):
            ty = y + yy
            if not 0 <= ty < self.h:
                continue
            for xx in range(other.w):
                tx = x + xx
                if not 0 <= tx < self.w:
                    continue
                c = other.a[yy, xx]
                if c[3] == 255:
                    self.a[ty, tx] = c
                elif c[3] > 0:
                    self.blend(tx, ty, tuple(int(v) for v in c))

    def flip_h(self) -> "Canvas":
        c = Canvas(self.w, self.h)
        c.a = self.a[:, ::-1].copy()
        return c

    def shift(self, dx, dy) -> "Canvas":
        c = Canvas(self.w, self.h)
        c.paste(self, dx, dy)
        return c

    def save(self, rel: str):
        path = GFX / f"{rel}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(self.a, "RGBA").save(path)
        return path

    def image(self):
        return Image.fromarray(self.a, "RGBA")


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def hstack(canvases):
    w = sum(c.w for c in canvases)
    h = max(c.h for c in canvases)
    out = Canvas(w, h)
    x = 0
    for c in canvases:
        out.a[: c.h, x: x + c.w] = c.a
        x += c.w
    return out


def vstack(canvases):
    h = sum(c.h for c in canvases)
    w = max(c.w for c in canvases)
    out = Canvas(w, h)
    y = 0
    for c in canvases:
        out.a[y: y + c.h, : c.w] = c.a
        y += c.h
    return out


def shaded_wheel(c: "Canvas", cx, cy, r_out, r_in, base, spokes=4, hub=None):
    """A lit metal hand-wheel: ring shaded by angle to an upper-left light, spokes and a hub."""
    hi2, hi, lo, lo2 = shade(base, 0.42), shade(base, 0.2), shade(base, -0.3), shade(base, -0.5)
    for y in range(int(cy - r_out - 1), int(cy + r_out + 2)):
        for x in range(int(cx - r_out - 1), int(cx + r_out + 2)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if r_in <= d <= r_out:
                lit = -(dx * -0.7 + dy * -0.7) / max(d, 0.01)      # 1 = facing the light
                rr = (d - r_in) / max(0.01, r_out - r_in)
                v = -lit * 0.8 + (0.35 - rr) * 0.6
                col = hi2 if v > 0.55 else hi if v > 0.15 else base if v > -0.35 else lo if v > -0.7 else lo2
                c.px(x, y, col)
    for i in range(spokes):
        ang = math.pi / 4 + i * 2 * math.pi / spokes
        for t in range(int(r_in) + 1):
            x = cx + math.cos(ang) * t - 0.5
            y = cy + math.sin(ang) * t - 0.5
            c.px(round(x), round(y), base if math.sin(ang) + math.cos(ang) > 0 else hi)
    hc = hub or shade(base, -0.4)
    c.rect(int(cx) - 1, int(cy) - 1, 2, 2, hc)
    c.px(int(cx) - 1, int(cy) - 1, shade(hc, 0.5))
