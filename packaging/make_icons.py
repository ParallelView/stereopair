"""Draw the app icon: two overlapping views, red for the left eye and cyan for the right."""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

SCALE = 4
folder = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)


def draw(size, margin):
    """Draw a square icon. macOS icons need a transparent margin, and Windows icons do not."""
    big = size * SCALE
    mask = Image.new("L", (big, big), 0)
    inset = margin * big
    ImageDraw.Draw(mask).rounded_rectangle(
        (inset, inset, big - inset, big - inset), radius=0.225 * (big - 2 * inset), fill=255)
    layers = []
    for color, center in (("#ff5a4c", 0.385), ("#37c6d0", 0.615)):
        layer = Image.new("RGB", (big, big), "#1c1d1e")
        x, r = inset + center * (big - 2 * inset), 0.235 * (big - 2 * inset)
        ImageDraw.Draw(layer).ellipse((x - r, big / 2 - r, x + r, big / 2 + r), fill=color)
        layers.append(layer)
    icon = ImageChops.lighter(*layers)
    icon.putalpha(mask)
    return icon.resize((size, size), Image.LANCZOS)


draw(1024, 0.098).save(folder / "icon.png")
draw(256, 0).save(folder / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
