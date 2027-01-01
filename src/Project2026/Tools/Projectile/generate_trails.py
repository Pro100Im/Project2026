"""
Draws the trails of what flies without magic bolts of its own.

    python Tools/Projectile/generate_trails.py

Writes to Assets/Sources/My/Projectiles/Bolts:
    DabTrail.png (+ .meta)        6 dabs of a brush of 16x16 that thin out, for arrows, bones and harpoons. The particles are
                                  stretched billboards: each dab lies along the flight, turned by half a turn, and they
                                  overlap to one stroke, so they have no outline
and to Tools/Repaint/source, the game shows it redrawn by hand:
    HexBoltTrail.png (+ .meta)    the trail of the fire bolts in the violet of the shaman's ball, 8 frames and a spark
        python Tools/Repaint/repaint.py compose HexBoltTrail
        python Tools/Repaint/repaint.py install HexBoltTrail
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", folder) for folder in ("TowerAnim", "Repaint")]
from generate_fire_bolt import OUT_DIR, ROOT, TRAIL_FRAMES, TW, spark_frame, stable_id, trail_frame, write_meta
from generate_fire_tower_anim import Painter, to_image
from unity_meta import scale_png_meta

K = 2
DABS = 6
CHALK, SHADE = (250, 245, 232), (190, 204, 218)
LENGTH, WIDTH, SHADED = 15, 4.8, 0.25                   # of a dab; the last one is a share of WIDTH

# shades of the ball the shaman throws
PINK, VIOLET, PLUM, DUSK = (243, 162, 243), (148, 100, 198), (114, 71, 163), (80, 52, 120)
HEX = (((0.0, VIOLET), (0.3, PINK), (0.66, (255, 255, 255))),
       ((0.0, VIOLET), (0.3, PINK), (0.7, (255, 255, 255))),
       ((0.0, VIOLET), (0.38, PINK)),
       ((0.0, PLUM), (0.3, VIOLET), (0.66, PINK)),
       ((0.0, DUSK), (0.34, PLUM), (0.7, VIOLET)))


def dab(index):
    """One touch of a brush with an uneven edge. Its shaded side is the upper one, the game turns it down."""
    along = np.linspace(0, 1, 15)
    body = np.sin(np.pi * along ** 0.8) ** 0.8 * WIDTH / 2
    middle = TW / 2 + 0.5 * np.sin(5 * along + 1.3 * index)
    upper = middle - body * (1 + 0.12 * np.sin(8 * along + 2.3 * index + 2))
    lower = middle + body * (1 + 0.12 * np.sin(9 * along + 1.7 * index))
    x = TW / 2 + LENGTH * (along - 0.5)
    painter = Painter(K, ss=6, size=(TW, TW))

    def draw(brush):
        for edge, color in ((upper, SHADE), (upper + SHADED * WIDTH * np.sin(np.pi * along), CHALK)):
            brush.polygon([*zip(x, edge), *zip(x[::-1], lower[::-1])], color)

    painter.picture(0.95 * (1 - 0.55 * index / (DABS - 1)), draw)
    return to_image(painter.out)


def write_sheet(path, frames, names, k, whole=False):
    """frames k times larger than TW. whole: the mesh of a sprite is its full square, as stretched particles need it."""
    sheet = Image.new("RGBA", (len(frames) * TW * k, TW * k))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * TW * k, 0))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    write_meta(path, [(name, stable_id(name), (i * TW, 0, TW, TW), (0.5, 0.5)) for i, name in enumerate(names)], TW)
    with open(path + ".meta", encoding="utf-8") as f:
        text = f.read()
    if k > 1:
        text = scale_png_meta(text, k, sheet.size)
    if whole:
        text = text.replace("  spriteMeshType: 1\n", "  spriteMeshType: 0\n")
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("written", path)


def main():
    write_sheet(os.path.join(OUT_DIR, "DabTrail.png"), [dab(i) for i in range(DABS)], [f"DabTrail_{i}" for i in range(DABS)], K, whole=True)

    path = os.path.join(ROOT, "Tools", "Repaint", "source", os.path.relpath(OUT_DIR, os.path.join(ROOT, "Assets", "Sources")), "HexBoltTrail.png")
    frames = [trail_frame(i, HEX, (DUSK, PLUM), DUSK) for i in range(TRAIL_FRAMES)] + [spark_frame(PINK, (255, 255, 255))]
    write_sheet(path, frames, [f"HexBoltTrail_{i}" for i in range(TRAIL_FRAMES)] + ["HexBoltSpark"], 1)
    os.replace(path + ".meta", path + ".meta.txt")


if __name__ == "__main__":
    main()
