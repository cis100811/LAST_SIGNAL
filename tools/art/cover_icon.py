"""Desktop / exe cover icon.  usage: python tools/art/cover_icon.py

The static-head man standing at the end of a dark corridor under one failing light,
his head a boiling ball of TV static that leaks broken red signal arcs.
Painted at 4x and downsampled; 16/32px get their own simplified drawings so the
icon stays readable in the taskbar and Explorer list views.

Writes assets/gfx/ui/icon.png (256, used by the game window) and build/icon.ico (16..256).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SS = 4                      # supersample factor
RED = (255, 46, 30)


def _noise_disc(size, cx, cy, r, seed, ring=0.0):
    """RGBA layer: a disc of coarse b/w static with a soft edge and a red rim."""
    rng = np.random.default_rng(seed)
    cell = max(1, size // 96)
    n = rng.random((size // cell + 1, size // cell + 1))
    n = np.kron(n, np.ones((cell, cell)))[:size, :size]
    # horizontal tear bands like a lost channel
    for _ in range(5):
        y = int(rng.integers(int(cy - r), int(cy + r)))
        h = int(rng.integers(cell, cell * 4))
        n[y:y + h] = np.roll(n[y:y + h], int(rng.integers(-r // 3, r // 3)), axis=1)
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - cx) ** 2 + ((yy - cy) / 1.08) ** 2) / r
    lum = (n ** 1.6) * 235 + 10
    lum *= np.clip(1.25 - d * 0.55, 0, 1)
    a = np.clip((1.0 - d) * 6, 0, 1)
    # ragged edge: static spills outside the circle
    spill = (d < 1.0 + 0.18 * rng.random((size, size))) & (rng.random((size, size)) < 0.35) & (d >= 1.0)
    a = np.maximum(a, spill * 0.8)
    out = np.zeros((size, size, 4), np.float32)
    out[..., 0] = lum
    out[..., 1] = lum * 0.97
    out[..., 2] = lum * 1.02
    rim = np.clip(1 - np.abs(d - 0.96) * 9, 0, 1) * ring
    out[..., 0] = out[..., 0] * (1 - rim) + RED[0] * rim
    out[..., 1] = out[..., 1] * (1 - rim) + RED[1] * rim
    out[..., 2] = out[..., 2] * (1 - rim) + RED[2] * rim
    out[..., 3] = a * 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def _radial(size, cx, cy, rx, ry, color, power=2.0, strength=1.0):
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    g = np.clip(1 - d, 0, 1) ** power * strength
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = color
    out[..., 3] = (np.clip(g, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _arcs(size, cx, cy, radii, width, seed, gaps=True):
    """Broken red signal arcs fanning out to both sides of the head."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (size, size))
    dr = ImageDraw.Draw(layer)
    for i, r in enumerate(radii):
        alpha = int(255 * (1 - i / (len(radii) + 0.5)))
        for side in (0, 180):
            start, end = side - 38, side + 38
            if not gaps:
                dr.arc([cx - r, cy - r, cx + r, cy + r], start, end, fill=RED + (alpha,), width=width)
                continue
            a = start
            while a < end:
                seg = float(rng.uniform(8, 22))
                dr.arc([cx - r, cy - r, cx + r, cy + r], a, min(end, a + seg), fill=RED + (alpha,), width=width)
                a += seg + float(rng.uniform(3, 9))
    return layer


def _rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius, fill=255)
    return m


def big_icon(px=256):
    S = px * SS
    img = Image.new("RGBA", (S, S), (7, 7, 10, 255))
    dr = ImageDraw.Draw(img)
    vx, vy = S // 2, int(S * 0.52)
    hw, hh = int(S * 0.13), int(S * 0.17)            # far opening of the corridor
    # corridor planes
    dr.polygon([(0, 0), (S, 0), (vx + hw, vy - hh), (vx - hw, vy - hh)], fill=(14, 15, 19))
    dr.polygon([(0, 0), (vx - hw, vy - hh), (vx - hw, vy + hh), (0, S)], fill=(26, 28, 33))
    dr.polygon([(S, 0), (vx + hw, vy - hh), (vx + hw, vy + hh), (S, S)], fill=(21, 23, 28))
    dr.polygon([(0, S), (S, S), (vx + hw, vy + hh), (vx - hw, vy + hh)], fill=(34, 35, 40))
    dr.rectangle([vx - hw, vy - hh, vx + hw, vy + hh], fill=(5, 5, 7))
    # floor tile lines + wall doors
    for i in range(1, 9):
        t = (i / 9) ** 2.1
        y = int(vy + hh + (S - vy - hh) * t)
        x0 = int(vx - hw - (vx - hw) * t)
        dr.line([(x0, y), (S - x0, y)], fill=(33, 34, 39), width=max(1, int(SS * (0.5 + t))))
    for i in range(1, 4):
        t = (i / 4) ** 1.5
        x = int(vx - hw - (vx - hw) * t)
        top = int(vy - hh - (vy - hh) * t * 0.55)
        bot = int(vy + hh + (S - vy - hh) * t)
        w = int(S * 0.05 * t) + SS
        dr.polygon([(x, top), (x + w, top + w // 2), (x + w, bot - w // 3), (x, bot)], fill=(28, 30, 35))
        dr.polygon([(S - x, top), (S - x - w, top + w // 2), (S - x - w, bot - w // 3), (S - x, bot)], fill=(24, 26, 31))
    # failing ceiling light: fixture, cone, pool on the floor
    lx, ly = vx, int(S * 0.05)
    dr.rectangle([lx - S * 0.05, ly - SS * 3, lx + S * 0.05, ly], fill=(210, 205, 190))
    cone = Image.new("RGBA", (S, S))
    ImageDraw.Draw(cone).polygon([(lx - S * 0.05, ly), (lx + S * 0.05, ly), (lx + S * 0.3, S * 0.86),
                                  (lx - S * 0.3, S * 0.86)], fill=(190, 200, 205, 30))
    cone = cone.filter(ImageFilter.GaussianBlur(S * 0.02))
    img.alpha_composite(cone)
    img.alpha_composite(_radial(S, vx, S * 0.80, S * 0.30, S * 0.07, (170, 178, 185), 1.6, 0.55))
    img.alpha_composite(_radial(S, lx, ly, S * 0.16, S * 0.06, (220, 225, 230), 2.2, 0.5))
    # the figure: too tall, arms to the knees, bare neck
    K = (3, 3, 5, 255)
    fig = Image.new("RGBA", (S, S))
    fd = ImageDraw.Draw(fig)
    fx, fy = vx, int(S * 0.80)             # feet
    u = S / 256 * 0.74
    fd.polygon([(fx - 11 * u, fy), (fx - 6 * u, fy - 52 * u), (fx - 1 * u, fy - 52 * u), (fx - 4 * u, fy)], fill=K)
    fd.polygon([(fx + 3 * u, fy), (fx + 1 * u, fy - 52 * u), (fx + 6 * u, fy - 52 * u), (fx + 10 * u, fy)], fill=K)
    fd.polygon([(fx - 17 * u, fy - 112 * u), (fx + 16 * u, fy - 116 * u), (fx + 9 * u, fy - 50 * u), (fx - 9 * u, fy - 50 * u)], fill=K)
    fd.line([(fx - 16 * u, fy - 110 * u), (fx - 22 * u, fy - 40 * u), (fx - 25 * u, fy - 22 * u)], fill=K, width=int(5 * u))
    fd.line([(fx + 15 * u, fy - 114 * u), (fx + 22 * u, fy - 44 * u), (fx + 27 * u, fy - 26 * u)], fill=K, width=int(5 * u))
    for s, ox in ((-1, -25), (1, 27)):                  # long fingers
        for k in range(3):
            fd.line([(fx + ox * u, fy - (24 if s < 0 else 28) * u),
                     (fx + (ox + s * (k - 1) * 2) * u, fy - (12 - k * 2) * u)], fill=K, width=int(2 * u))
    fd.polygon([(fx - 3 * u, fy - 114 * u), (fx + 3 * u, fy - 115 * u), (fx + 2 * u, fy - 140 * u), (fx - 3 * u, fy - 140 * u)], fill=K)
    # rim light from above on the shoulders
    rim = Image.new("RGBA", (S, S))
    ImageDraw.Draw(rim).line([(fx - 17 * u, fy - 112 * u), (fx + 16 * u, fy - 116 * u)], fill=(150, 160, 170, 200), width=int(2 * u))
    img.alpha_composite(fig)
    img.alpha_composite(rim)
    # static head + red signal leaking out
    hx, hy, hr = fx, fy - 158 * u, 24 * u
    img.alpha_composite(_radial(S, hx, hy, hr * 3.2, hr * 3.2, RED, 2.0, 0.45))
    arcs = _arcs(S, hx, hy, [hr * k for k in (1.6, 2.15, 2.7, 3.25)], int(3 * u), seed=7)
    img.alpha_composite(arcs.filter(ImageFilter.GaussianBlur(3 * u)))
    img.alpha_composite(arcs)
    img.alpha_composite(_noise_disc(S, hx, hy, hr, seed=11, ring=0.85))
    # downsample, then screen effects at final res
    img = img.resize((px, px), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(5)
    a[..., :3] += rng.normal(0, 5, (px, px, 1))              # film grain
    a[1::2, :, :3] *= 0.86                                    # scanlines
    yy, xx = np.mgrid[0:px, 0:px]
    d = np.sqrt(((xx - px / 2) / (px / 2)) ** 2 + ((yy - px / 2) / (px / 2)) ** 2)
    a[..., :3] *= np.clip(1.15 - d * 0.55, 0.2, 1)[..., None]  # vignette
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    # chromatic fringe: red channel nudged right
    r, g, b, al = img.split()
    img = Image.merge("RGBA", (ImageChops.offset(r, 1, 0), g, b, al))
    # rounded tile with a thin red bezel
    bez = Image.new("RGBA", (px, px))
    ImageDraw.Draw(bez).rounded_rectangle([1, 1, px - 2, px - 2], px // 7, outline=(120, 22, 18, 255), width=max(1, px // 96))
    img.alpha_composite(bez)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), _rounded_mask(px, px // 7)))
    return img


def small_icon(px):
    """16/32/48: just the static head, its red arcs and a sliver of shoulders - readable at a glance."""
    S = px * 8
    img = Image.new("RGBA", (S, S), (8, 8, 11, 255))
    c = S / 2
    img.alpha_composite(_radial(S, c, c * 0.9, S * 0.55, S * 0.55, RED, 2.0, 0.35))
    dr = ImageDraw.Draw(img)
    dr.polygon([(c - S * 0.30, S), (c - S * 0.20, S * 0.80), (c + S * 0.20, S * 0.79), (c + S * 0.30, S)], fill=(2, 2, 4))
    dr.rectangle([c - S * 0.03, S * 0.62, c + S * 0.03, S * 0.82], fill=(2, 2, 4))
    hr = S * 0.20
    arcs = _arcs(S, c, c * 0.84, [hr * 1.55, hr * 2.15], int(S * 0.05), seed=3, gaps=False)
    img.alpha_composite(arcs)
    img.alpha_composite(_noise_disc(S, c, c * 0.84, hr, seed=11 + px, ring=0.9))
    img = img.resize((px, px), Image.LANCZOS)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), _rounded_mask(px, max(2, px // 6))))
    return img


def main():
    big = big_icon(256)
    sizes = {256: big, 128: big.resize((128, 128), Image.LANCZOS), 64: big.resize((64, 64), Image.LANCZOS),
             48: small_icon(48), 32: small_icon(32), 24: small_icon(24), 16: small_icon(16)}
    big.save(ROOT / "assets" / "gfx" / "ui" / "icon.png")
    ico = ROOT / "build" / "icon.ico"
    ico.parent.mkdir(exist_ok=True)
    big.save(ico, sizes=[(s, s) for s in sorted(sizes)], append_images=[sizes[s] for s in sorted(sizes) if s != 256])
    sheet = Image.new("RGBA", (256 + 128 + 64 + 48 + 32 + 24 + 16 + 80, 256), (40, 40, 44, 255))
    x = 0
    for s in sorted(sizes, reverse=True):
        sheet.alpha_composite(sizes[s], (x, 256 - s))
        x += s + 10
    (ROOT / "build").mkdir(exist_ok=True)
    sheet.save(ROOT / "build" / "icon_preview.png")
    print("icon ok", ico)


if __name__ == "__main__":
    main()
