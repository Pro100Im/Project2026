"""
Draws the spark of a hit: a flash that breaks up into splinters, for arrows, blades and claws alike.

    python Tools/Ability/generate_metal_hit.py

Writes the first drawing and its .meta to Tools/Repaint/source/My/HitEffects/MetalHit, the game shows it redrawn by hand:
    python Tools/Repaint/repaint.py compose MetalHit
    python Tools/Repaint/repaint.py install MetalHit

The sprites keep the names, ids and sizes the sheet was bought with, only their places on it are new. The clip shows them in
the order of ORDER, but the prefab lives for 0.36 seconds: of the last frame that counts only a glimpse is seen, the three
after it never.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "Projectile"), os.path.join(HERE, "..", "Repaint")]
from generate_fire_bolt import ROOT
from generate_lightning import cut, paint, wedge
from unity_meta import scale_png_meta

PLACE = os.path.join("My", "HitEffects", "MetalHit", "MetalHit.png")
OUT = os.path.join(ROOT, "Tools", "Repaint", "source", PLACE)

# sprite: (x, y from the top, width, height); the finished sheet is twice as large
RECTS = {"MetalHit_0": (0, 0, 127, 106), "MetalHit_1": (128, 0, 127, 106), "MetalHit_2": (256, 0, 29, 31),
         "MetalHit_3": (0, 108, 122, 106), "MetalHit_4": (128, 108, 122, 106), "MetalHit_5": (256, 108, 122, 106),
         "MetalHit_6": (384, 108, 122, 106)}
SHEET = (512, 214)
ORDER = ("MetalHit_2", "MetalHit_0", "MetalHit_1", "MetalHit_3", "MetalHit_4", "MetalHit_5", "MetalHit_6")

EDGE, MIDDLE, WHITE = (146, 172, 190), (222, 234, 236), (255, 255, 250)      # bright steel

# spikes of the flash, clockwise from the right: (degrees, length as a share of the radius)
SPIKES = ((4, 1.0), (43, 0.68), (80, 0.88), (118, 0.62), (157, 0.95), (196, 0.70), (231, 0.92), (270, 0.66), (313, 1.0), (344, 0.60))
# splinters: angle in degrees, distance from the middle, length, half width; in shares of a full one
SPLINTERS = ((8, 1.00, 1.0, 1.0), (47, 0.86, 0.7, 0.8), (88, 0.95, 0.9, 1.0), (131, 0.90, 0.75, 0.85), (170, 1.05, 1.0, 1.0),
             (212, 0.84, 0.7, 0.8), (251, 1.00, 0.95, 0.95), (299, 0.92, 0.75, 0.85), (334, 1.02, 0.8, 0.8))


def flash(cx, cy, radius, valley, turn=0, flat=0.9):
    """Star with long and short spikes. valley: radius between them as a share."""
    out = []
    for (angle, length), (following, _) in zip(SPIKES, SPIKES[1:] + ((SPIKES[0][0] + 360, 0),)):
        for degrees, r in ((angle, length), ((angle + following) / 2, valley)):
            a = np.radians(degrees + turn)
            out.append((cx + np.cos(a) * r * radius, cy + np.sin(a) * r * radius * flat))
    return [out]


def splinters(cx, cy, distance, length, half):
    """Shards that fly away from the middle, seen a little from above."""
    out = []
    for angle, far, long, wide in SPLINTERS:
        a = np.radians(angle)
        dx, dy = np.cos(a), np.sin(a) * 0.86
        r0, r1 = distance * far - length * long / 2, distance * far + length * long / 2
        out.append(wedge(cx + dx * r0, cy + dy * r0, cx + dx * r1, cy + dy * r1, half * wide, half * wide * 0.5, half * wide * 1.9))
    return out


def frame(index, size):
    rgba = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    cx, cy = (size[0] - 1) / 2, (size[1] - 1) / 2
    if index == 0:
        paint(rgba, cut(size, flash(cx, cy, 13, 0.46, 20, 1.0)), (MIDDLE, WHITE))
    elif index == 1:
        for radius, valley, colour in ((33, 0.43, EDGE), (28, 0.42, MIDDLE), (19, 0.44, WHITE)):
            paint(rgba, cut(size, flash(cx, cy, radius, valley)), (colour,))
    elif index == 2:
        paint(rgba, cut(size, splinters(cx, cy, 28, 13, 4.9)), (EDGE, MIDDLE, WHITE))
    elif index == 3:
        paint(rgba, cut(size, splinters(cx, cy, 37, 7, 3.3)), (EDGE, MIDDLE))
    elif index == 4:
        paint(rgba, cut(size, splinters(cx, cy, 41, 6, 2.2)), (EDGE, MIDDLE))
    elif index == 5:
        paint(rgba, cut(size, splinters(cx, cy, 44, 4, 1.6)[::2]), (EDGE,))
    else:
        paint(rgba, cut(size, splinters(cx, cy, 46, 3, 1.3)[::3]), (EDGE,))
    return Image.fromarray(rgba, "RGBA")


def main():
    sheet = Image.new("RGBA", SHEET)
    for index, name in enumerate(ORDER):
        x, y, w, h = RECTS[name]
        sheet.paste(frame(index, (w, h)), (x, y))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    with open(os.path.join(ROOT, "Assets", "Sources", PLACE) + ".meta", encoding="utf-8") as f:
        meta = f.read()                                               # its sizes are those of the finished sheet
    rects = {name: (x, SHEET[1] - y - h, w, h) for name, (x, y, w, h) in RECTS.items()}
    with open(OUT + ".meta.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(scale_png_meta(meta, 0.5, SHEET, rects))
    print("written", OUT)


if __name__ == "__main__":
    main()
