"""Make a scaled contact sheet of PNGs for visual review.

usage: python preview.py OUT.png SCALE glob [glob...]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from px import GFX


def main():
    out, scale, *globs = sys.argv[1:]
    scale = int(scale)
    files = []
    for g in globs:
        files += sorted(GFX.glob(g))
    imgs = [(f, Image.open(f).convert("RGBA")) for f in files]
    pad = 6
    maxw = 1400
    x = y = pad
    rowh = 0
    pos = []
    for f, im in imgs:
        w, h = im.width * scale, im.height * scale
        if x + w > maxw and x > pad:
            x = pad
            y += rowh + 14
            rowh = 0
        pos.append((f, im, x, y))
        x += w + pad
        rowh = max(rowh, h)
    H = y + rowh + 14
    sheet = Image.new("RGBA", (maxw, H), (40, 40, 48, 255))
    d = ImageDraw.Draw(sheet)
    for f, im, x, y in pos:
        big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        sheet.alpha_composite(big, (x, y + 12))
        d.text((x, y), f.stem[:22], fill=(200, 200, 200, 255))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
