"""v2.4 art: B-2 drainage level (water floor + shimmer, sluice gates, drain pumps, lever bank, stairs),
the echo trap (placed + pickup + icon), valve handle pickup. Merges into data/db/{terrain,props}.json.
"""
from __future__ import annotations

import json
import math
import random

import numpy as np

from px import Canvas, ROOT, hexc, shade, hstack
from terrain import concrete, tunnel

T = 32
OUT = hexc("121116")
PROPS: dict[str, dict] = {}


def save_prop(name, c, foot=(1, 1), solid=True, layer="ysort", glow=None, outline=True):
    if outline:
        c.bevel_regions(hi=0.16, lo=-0.18, spec=0.32, min_size=12, max_busy=0.22)
        c.outline(OUT)
        c.selout()
    elif name.startswith("item_"):
        c.bevel_regions()
        c.outline(OUT)
        c.selout(maxL=0.3)
    c.save(f"props/{name}")
    if glow is not None:
        glow.save(f"props/{name}_glow")
    PROPS[name] = {"foot": list(foot), "solid": solid, "layer": layer}


# ---------------------------------------------------------------- terrain
def water(seed):
    """Shallow murky water over the drain floor: floor shows through, darker at the bottom, scum lines."""
    base = tunnel(seed + 70, hexc("33322e"))
    a = base.a.astype(float)
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:T, 0:T]
    depth = 0.55 + 0.1 * np.sin((xx + seed * 7) / 5.0) * np.cos((yy + seed * 3) / 6.0)
    wc = np.array([22, 40, 46], float)
    a[..., :3] = a[..., :3] * (1 - depth[..., None]) + wc * depth[..., None]
    # ripple highlight streaks
    for _ in range(5):
        x0, y0 = rng.integers(0, T), rng.integers(0, T)
        L = rng.integers(4, 10)
        for k in range(L):
            x = (x0 + k) % T
            a[y0, x, :3] = a[y0, x, :3] * 0.5 + np.array([92, 128, 132]) * 0.5
    # floating scum / debris
    for _ in range(3):
        x, y = rng.integers(1, T - 1), rng.integers(1, T - 1)
        a[y, x, :3] = (70, 66, 50)
    c = Canvas(T, T)
    c.a = np.clip(a, 0, 255).astype(np.uint8)
    return c


def shimmer(frame):
    """Additive moving caustic highlights drawn over water tiles (4 frames, tileable)."""
    c = Canvas(T, T)
    yy, xx = np.mgrid[0:T, 0:T]
    ph = frame / 4 * math.tau
    v = (np.sin((xx * 0.55 + yy * 0.25) + ph) + np.sin((xx * -0.3 + yy * 0.6) * 1.3 - ph)
         + np.sin((xx + yy) * 0.9 + ph * 2) * 0.5)
    m = v > 1.55
    c.a[..., 0] = 60
    c.a[..., 1] = 92
    c.a[..., 2] = 96
    c.a[..., 3] = (m * 255).astype(np.uint8)
    return c


def terrain():
    tp = ROOT / "data" / "db" / "terrain.json"
    spec = json.loads(tp.read_text(encoding="utf-8"))
    hstack([water(i) for i in range(4)]).save("terrain/f_water")
    spec["f_water"] = {"kind": "floor", "img": "terrain/f_water", "variants": 4}
    hstack([shimmer(i) for i in range(4)]).save("terrain/water_shimmer")
    # dry drain walkway: tunnel concrete with moss/silt line
    var = []
    for i in range(4):
        c = tunnel(i + 90, hexc("3b3a34"), wet=i == 1)
        rng = random.Random(i)
        for _ in range(14):
            c.px(rng.randrange(T), rng.randrange(T), hexc("3c4630"))
        var.append(c)
    hstack(var).save("terrain/f_drain")
    spec["f_drain"] = {"kind": "floor", "img": "terrain/f_drain", "variants": 4}
    tp.write_text(json.dumps(spec, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- props
def contact_shadow(c, x, y, w, h=4, a=90):
    for i in range(h):
        c.rect(x + i, y + i, w - 2 * i, 1, (0, 0, 0, int(a * (1 - i / h))))


def trap(armed=True):
    """The echo trap: a clamp of salvaged capacitors around a cracked radio speaker."""
    c = Canvas(32, 32)
    g = Canvas(32, 32)
    contact_shadow(c, 6, 24, 20, 3, 80)
    c.ellipse(16, 20, 10, 5, hexc("2a2c2e"))
    c.ellipse(16, 19, 9, 4, hexc("4a4e52"))
    c.ellipse(16, 19, 6, 3, hexc("1a1c1e"))
    for k in range(6):                                     # speaker grille
        c.hline(12, 20, 17 + k % 3 + (k // 3), hexc("32363a"))
    for sx in (7, 23):                                     # capacitor cans
        c.box(sx - 2, 13, 5, 7, hexc("2f4f78"), 0.25, -0.4)
        c.rect(sx - 2, 12, 5, 1, hexc("9aa0a6"))
    c.line(8, 13, 14, 9, hexc("c03a2a"))                   # wires
    c.line(24, 13, 18, 9, hexc("d8b040"))
    c.rect(14, 8, 4, 3, hexc("5a5e60"))                    # antenna nub
    c.vline(16, 3, 8, hexc("8a8e90"))
    if armed:
        g.rect(15, 2, 3, 2, (90, 230, 210, 255))
        g.px(16, 19, (60, 160, 150, 255))
    return c, g


def item_trap():
    c = Canvas(32, 32)
    c.box(9, 14, 14, 10, hexc("3a3e44"), 0.2, -0.4)
    c.ellipse(16, 19, 4, 3, hexc("1a1c1e"))
    c.box(7, 12, 4, 7, hexc("2f4f78"), 0.25, -0.4)
    c.box(21, 12, 4, 7, hexc("2f4f78"), 0.25, -0.4)
    c.vline(16, 8, 13, hexc("8a8e90"))
    c.rect(15, 7, 3, 2, hexc("5ad6c8"))
    return c


def item_valve():
    from px import shaded_wheel
    c = Canvas(32, 32)
    c.ellipse(16, 27, 7, 2, (0, 0, 0, 90))
    shaded_wheel(c, 16, 19, 7, 4.6, hexc("c8a63c"), spokes=4, hub=hexc("5a5e60"))
    return c


def sluice(state="closed"):
    """2-wide flood gate set into the wall face."""
    c = Canvas(64, 64)
    c.box(0, 4, 64, 60, hexc("3a3c3a"), 0.12, -0.4)
    c.rect(4, 8, 4, 56, hexc("2a2c2a"))
    c.rect(56, 8, 4, 56, hexc("2a2c2a"))
    if state == "closed":
        c.rect(8, 10, 48, 54, hexc("5a4a30"))
        for y in range(12, 62, 6):
            c.hline(8, 55, y, hexc("3e3220"))
            c.hline(8, 55, y + 1, hexc("6e5a3a"))
        for x in range(10, 56, 9):
            for y in range(14, 62, 12):
                c.px(x, y, hexc("8a7a5a"))
        for x in range(8, 56):
            c.px(x, 62 + (x % 2), hexc("2a4a50"))
        c.poly([(24, 30), (40, 30), (32, 42)], hexc("c8a030"))
        c.rect(31, 33, 2, 5, hexc("2a2218"))
    else:
        c.rect(8, 10, 48, 8, hexc("5a4a30"))
        c.hline(8, 55, 17, hexc("3e3220"))
        c.rect(8, 18, 48, 46, hexc("0c0e10"))
        for x in range(8, 56, 2):
            c.px(x, 62, hexc("1c3236"))
    c.rect(26, 0, 12, 6, hexc("6a6e70"))
    return c


def drain_pump(state="off"):
    c = Canvas(64, 64)
    g = Canvas(64, 64)
    contact_shadow(c, 2, 58, 60)
    c.box(4, 40, 56, 18, hexc("2e3030"), 0.15, -0.4)
    body = hexc("5a6a3a")
    c.ellipse(26, 30, 18, 16, shade(body, -0.35))
    c.ellipse(25, 29, 17, 15, body)
    c.ellipse(21, 24, 9, 7, shade(body, 0.25))
    c.ellipse(26, 30, 8, 8, hexc("2a2e2a"))
    for k in range(6):
        ang = k / 6 * math.tau + (0.5 if state == "on" else 0)
        c.line(26, 30, 26 + math.cos(ang) * 7, 30 + math.sin(ang) * 7, hexc("8a9a6a"))
    c.box(44, 18, 16, 24, hexc("4a5056"), 0.2, -0.4)
    c.rect(47, 22, 10, 6, hexc("101418"))
    c.rect(8, 4, 8, 14, hexc("5a5e60"))
    c.rect(5, 2, 14, 4, hexc("6a6e70"))
    if state == "on":
        g.rect(48, 23, 8, 4, (90, 230, 120, 255))
    else:
        g.rect(48, 23, 3, 4, (230, 70, 50, 255))
    return c, g


def lever_bank(state="off"):
    c = Canvas(64, 48)
    g = Canvas(64, 48)
    contact_shadow(c, 2, 44, 60)
    c.box(2, 14, 60, 30, hexc("4a4e52"), 0.18, -0.4)
    c.rect(6, 6, 52, 10, hexc("2a2c30"))
    for i in range(5):
        x = 10 + i * 11
        c.rect(x, 24, 5, 14, hexc("1a1c1e"))
        up = (state == "on") or (i % 2 == 0)
        y = 24 if up else 32
        c.rect(x + 1, y - 6, 3, 8, hexc("9aa0a6"))
        c.rect(x, y - 8, 5, 3, hexc("c03a2a") if i != 2 else hexc("d8b040"))
        col = (90, 230, 120, 255) if state == "on" else (230, 120, 40, 255)
        g.rect(x + 1, 8, 3, 3, col)
    c.rect(8, 40, 48, 2, hexc("c8a030"))
    return c, g


def stairs():
    """Emergency stairwell going down, set into the floor (below layer, 2x2)."""
    c = Canvas(64, 64)
    c.rect(0, 0, 64, 64, hexc("1a1a1c"))
    for k in range(7):
        y = 6 + k * 8
        col = shade(hexc("4a4a48"), -k * 0.1)
        c.rect(4, y, 56, 6, col)
        c.hline(4, 59, y, shade(col, 0.3))
        c.rect(4, y + 6, 56, 2, hexc("0e0e10"))
    c.rect(0, 0, 4, 64, hexc("8a7a30"))
    c.rect(60, 0, 4, 64, hexc("8a7a30"))
    for y in range(0, 64, 8):
        c.rect(0, y, 4, 4, hexc("1a1a1c"))
        c.rect(60, y + 4, 4, 4, hexc("1a1a1c"))
    return c


def outlet():
    """Wall drain outlet with a dribble of water."""
    c = Canvas(32, 32)
    c.ellipse(16, 12, 9, 8, hexc("3a3c3a"))
    c.ellipse(16, 12, 6, 5, hexc("0c0e10"))
    for y in range(0, 6):
        c.hline(10, 22, 8 + y * 2, hexc("2a2c2a"))
    for y in range(17, 32):
        c.px(16 + (y % 3 == 0), y, hexc("4a6a72"))
    return c


def nest():
    """Tangle of magnetic tape and cable where the echoes rest."""
    c = Canvas(64, 32)
    rng = random.Random(4)
    for _ in range(60):
        x0, y0 = rng.uniform(6, 58), rng.uniform(10, 28)
        a = rng.uniform(0, math.tau)
        L = rng.uniform(4, 12)
        col = (hexc("2a221c"), hexc("4a3a2a"), hexc("1e2c36"), hexc("5a4a38"))[rng.randrange(4)]
        c.line(x0, y0, x0 + math.cos(a) * L, y0 + math.sin(a) * L * 0.5, col)
    for _ in range(8):
        c.px(rng.uniform(10, 54), rng.uniform(12, 26), hexc("8a7a60"))
    return c


def icons():
    def ic_trap(c):
        c.box(3, 6, 10, 7, hexc("3a3e44"), 0.2, -0.4)
        c.ellipse(8, 9, 2.5, 2, hexc("101214"))
        c.box(1, 4, 3, 6, hexc("2f4f78"), 0.25, -0.4)
        c.box(12, 4, 3, 6, hexc("2f4f78"), 0.25, -0.4)
        c.vline(8, 1, 5, hexc("8a8e90"))
        c.px(8, 1, hexc("5ad6c8"))

    def ic_wheel(c):
        from px import shaded_wheel
        shaded_wheel(c, 8, 8, 7, 4.6, hexc("c8a63c"), spokes=4, hub=hexc("5a5e60"))

    for name, fn in (("trap", ic_trap), ("wheel", ic_wheel)):
        c = Canvas(16, 16)
        fn(c)
        if name == "trap":
            c.bevel_regions()
        c.outline(OUT)
        c.selout(maxL=0.3)
        c.save(f"icons/{name}")


def main():
    terrain()
    s, g = trap(True)
    save_prop("trap", s, solid=False, layer="below", glow=g)
    save_prop("item_trap", item_trap(), solid=False, outline=False)
    save_prop("item_valve", item_valve(), solid=False, outline=False)
    save_prop("sluice", sluice("closed"), (2, 1), layer="below")
    save_prop("sluice_open", sluice("open"), (2, 1), layer="below")
    s, g = drain_pump("off"); save_prop("drain_pump", s, (2, 1), glow=g)
    s, g = drain_pump("on");  save_prop("drain_pump_on", s, (2, 1), glow=g)
    s, g = lever_bank("off"); save_prop("lever_bank", s, (2, 1), glow=g)
    s, g = lever_bank("on");  save_prop("lever_bank_on", s, (2, 1), glow=g)
    save_prop("stairs_down", stairs(), (2, 2), solid=False, layer="below", outline=False)
    save_prop("outlet", outlet(), (1, 1), solid=False, layer="below")
    save_prop("nest", nest(), (2, 1), solid=False, layer="below", outline=False)
    icons()
    pp = ROOT / "data" / "db" / "props.json"
    spec = json.loads(pp.read_text(encoding="utf-8"))
    spec.update(PROPS)
    pp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print("drain art ok", len(PROPS))


if __name__ == "__main__":
    main()
