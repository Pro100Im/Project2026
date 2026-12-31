"""
Draws the Polymorph spell of chaos magic: the puff in which a unit turns into a pig and back.
Same flat shapes as the lightning spells, in the greens of the chaos tower.

    python Tools/Ability/generate_polymorph.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    PolymorphPuff_Anim.png (+ .meta)  PolymorphPuff_0..6, 96x96, pivot in the middle
and Tools/Ability/polymorph_manifest.json (guid + sprite ids, used to fill the configs and prefabs).

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose PolymorphPuff
    python Tools/Repaint/repaint.py install PolymorphPuff
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

from generate_lightning import cut, disc, drop, paint, star
from generate_fire_bolt import stable_guid, stable_id, write_meta
from generate_freeze import OUT_DIR

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "polymorph_manifest.json")
ICON = "PolymorphIcon.png"
PUFF = "PolymorphPuff_Anim.png"

PS, PUFFS = 96, 7

# the greens of the chaos tower
DARK = (14, 84, 40)
GREEN = (44, 176, 48)
LIME = (142, 244, 66)
PALE = (232, 255, 176)


def swirl(cx, cy, outer, inner, turn, width, arms=2, sweep=1.5):
    """Arms that wind around the middle, thick in the middle of their length and sharp at both ends."""
    shapes = []
    for k in range(arms):
        start = turn + 2 * math.pi * k / arms
        left, right = [], []
        for t in np.linspace(0, 1, 22):
            a, r = start + sweep * math.pi * t, inner + (outer - inner) * (1 - t)
            half = width * math.sin(math.pi * min(1.0, t * 0.9 + 0.05)) / 2
            left.append((cx + math.cos(a) * (r + half), cy + math.sin(a) * (r + half)))
            right.append((cx + math.cos(a) * (r - half), cy + math.sin(a) * (r - half)))
        shapes.append(left + right[::-1])
    return shapes


def lumps(distance, radius, count, seed):
    """Balls of the cloud around the middle."""
    rng = np.random.RandomState(seed)
    c = (PS - 1) / 2
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / count
        r = distance * rng.uniform(0.85, 1.1)
        out.append(disc(c + math.cos(a) * r, c + math.sin(a) * r * 0.85, radius * rng.uniform(0.75, 1.1)))
    return out


def sparks(distance, length, width, count, seed):
    rng = np.random.RandomState(seed)
    c = (PS - 1) / 2
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / count
        r = distance * rng.uniform(0.85, 1.05)
        out.append(drop(c + math.cos(a) * r, c + math.sin(a) * r * 0.9, a, length, width * rng.uniform(0.7, 1.1)))
    return out


def puff_frame(index):
    rgba = np.zeros((PS, PS, 4), dtype=np.uint8)
    size, c = (PS, PS), (PS - 1) / 2
    if index == 0:
        paint(rgba, cut(size, [star(c, c, 24, 11, 8, 2, 1.0)]), (LIME, PALE))
    elif index == 1:
        paint(rgba, cut(size, [disc(c, c, 20)] + lumps(20, 13, 8, 3)), (DARK, GREEN, LIME))
        rgba[cut(size, [star(c, c, 21, 11, 8, 5, 1.0)])] = (*PALE, 255)
    elif index == 2:
        paint(rgba, cut(size, [disc(c, c, 24)] + lumps(26, 13, 9, 4)), (DARK, GREEN, LIME))
        rgba[cut(size, swirl(c, c, 24, 4, 0.4, 7))] = (*PALE, 255)
    elif index == 3:
        paint(rgba, cut(size, lumps(29, 11.5, 9, 4)), (DARK, GREEN, LIME))
        paint(rgba, cut(size, swirl(c, c, 27, 8, 1.6, 8)), (GREEN, LIME))
    elif index == 4:
        paint(rgba, cut(size, lumps(32, 8.0, 9, 4)), (DARK, GREEN, LIME))
        paint(rgba, cut(size, sparks(20, 9, 2.8, 6, 6)), (GREEN, LIME))
    elif index == 5:
        paint(rgba, cut(size, lumps(35, 5.2, 9, 4)), (DARK, GREEN))
    else:
        paint(rgba, cut(size, lumps(37, 2.8, 9, 4)), (DARK,))
    return Image.fromarray(rgba, "RGBA")


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None


    sheet = Image.new("RGBA", (PUFFS * PS, PS), (0, 0, 0, 0))
    sprites = []
    for i in range(PUFFS):
        sheet.paste(puff_frame(i), (i * PS, 0))
        name = f"PolymorphPuff_{i}"
        sprites.append((name, stable_id(name), (i * PS, 0, PS, PS), (0.5, 0.5)))
    path = os.path.join(OUT_DIR, PUFF)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    manifest = {ICON: {"guid": stable_guid(ICON)},
                PUFF: {"guid": stable_guid(PUFF), "Puff": [sprite[1] for sprite in sprites]}}
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        contact = Image.new("RGBA", (PUFFS * PS, PS + 72), (92, 152, 112, 255))
        contact.alpha_composite(sheet)
        contact.paste((38, 43, 66, 255), (0, PS, contact.width, contact.height))
        names = (ICON, "IceWallIcon.png", "ChainLightningIcon.png")
        for i, image in enumerate(Image.open(os.path.join(OUT_DIR, n)).convert("RGBA") for n in names):
            contact.alpha_composite(image, (4 + i * 72, PS + 4))
        contact.resize((contact.width * 2, contact.height * 2), Image.NEAREST).save(
            os.path.join(preview_dir, "polymorph_contact.png"))


if __name__ == "__main__":
    main()
