"""
Draws the Ice Wall spell with the gems of the ice towers: its icon and the crystal that stands on one cell.

    python Tools/Ability/generate_ice_wall.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    IceWallIcon.png (+ .meta)    64x64, one sprite
    IceWall_Anim.png (+ .meta)   IceWall_Grow_0..3    the crystal shoots out of the ground, 48x60, pivot in the middle of the cell
                                 IceWall_Whole_0      it stands
                                 IceWall_Cracked_0    after the first hit
                                 IceWall_Break_0..3   it falls apart
and Tools/Ability/ice_wall_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

from generate_freeze import (CYAN, IS, OUT_DIR, OUTLINE, PALE, WHITE, crystal, outlined, spark, write_icon_meta)
from generate_fire_bolt import grid, stable_guid, stable_id, write_meta

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ice_wall_manifest.json")
ICON = "IceWallIcon.png"
SHEET = "IceWall_Anim.png"

W, H = 48, 60
BASE_Y = H - 6.0             # ground line of the crystals
PIVOT_UP = 10.0              # the middle of the cell is this far above the ground line
CX = (W - 1) / 2.0

# root x, length, half width, tilt, lift, delay of the growth; back to front (see generate_freeze.crystal)
CRYSTALS = (
    (CX - 9.0, 35.0, 8.0, -13.0, 5.0, 0.1),
    (CX + 9.0, 31.0, 8.0, 14.0, 5.0, 0.15),
    (CX, 49.0, 11.5, 2.0, 1.0, 0.0),
    (CX - 11.0, 18.0, 6.0, -20.0, -1.0, 0.25),
    (CX + 11.0, 21.0, 6.5, 17.0, -1.0, 0.3),
    (CX + 1.0, 12.0, 5.0, -6.0, -2.0, 0.35),
)
CRACKS = (((23, 12), (26, 21), (21, 28), (27, 36), (23, 44)), ((26, 21), (32, 25)), ((21, 28), (15, 31), (13, 38)),
          ((27, 36), (34, 40), (36, 47)))
# start x, start height above the ground, direction (degrees), size
SHARDS = ((14, 26, 150, 5), (20, 42, 115, 4), (27, 38, 65, 5), (34, 24, 30, 5), (10, 10, 170, 4), (38, 9, 10, 4),
          (24, 22, 90, 4), (18, 12, 125, 3), (30, 13, 55, 3))


def ice(scale=1.0, growth=None):
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for rx, length, half, tilt, lift, delay in CRYSTALS:
        k = scale
        if growth is not None:
            raw = (growth - delay) / 0.6
            if raw <= 0.05:
                continue
            k = raw if raw < 1.0 else (1.06 if raw < 1.2 else 1.0)
        crystal(draw, rx, length * k, half * (0.6 + 0.4 * min(k, 1.0)), tilt, BASE_Y - lift)
    return image


def ground(amount):
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    xs, ys = grid(W, H)
    d = np.minimum(((xs - CX) / (19.0 * amount)) ** 2 + ((ys - BASE_Y) / 3.4) ** 2,
                   ((xs - CX + 6) / (12.0 * amount)) ** 2 + ((ys - BASE_Y - 1.5) / 2.6) ** 2)
    rgba[d < 1.0] = (*PALE, 255)
    rgba[d < 0.4] = (*WHITE, 255)
    return Image.fromarray(rgba, "RGBA")


def finish(image):
    return Image.fromarray(outlined(np.array(image)), "RGBA")


def grow_frame(index):
    image = ground(min(1.0, 0.5 + 0.2 * index))
    image.alpha_composite(ice(growth=(0.25, 0.5, 0.75, 1.0)[index]))
    return finish(image)


def whole_frame():
    image = ground(1.0)
    image.alpha_composite(ice())
    return finish(image)


def cracked_frame():
    image = ground(1.0)
    image.alpha_composite(ice())
    rgba = np.array(image)
    rgba[:9] = 0                                                      # the tip is gone
    image = Image.fromarray(rgba, "RGBA")
    draw = ImageDraw.Draw(image)
    draw.polygon([(19, 9), (22, 11), (25, 8), (28, 12), (29, 6), (18, 6)], fill=(0, 0, 0, 0))
    for points in CRACKS:
        draw.line([(x + 1, y) for x, y in points], fill=(*WHITE, 255))
        draw.line(points, fill=(*OUTLINE, 255))
    return finish(image)


def break_frame(index):
    image = ground((1.0, 0.85, 0.65, 0.4)[index])
    if index < 2:
        image.alpha_composite(ice((0.6, 0.3)[index]))
    draw = ImageDraw.Draw(image)
    for sx, sh, direction, size in SHARDS:
        d = math.radians(direction)
        dist = 2.0 + 5.0 * index
        x = sx + math.cos(d) * dist
        y = min(BASE_Y + 2, BASE_Y - sh - math.sin(d) * dist + 3.2 * index * index)
        s = max(1.2, size - 0.9 * index)
        colour = (CYAN, PALE, WHITE)[(sx + index) % 3]
        draw.polygon([(x, y - s), (x + s * 0.7, y), (x, y + s), (x - s * 0.7, y)], fill=(*colour, 255))
    rgba = np.array(finish(image))
    if index == 3:
        rgba[..., 3] = (rgba[..., 3] * 0.55).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def icon_frame():
    image = Image.new("RGBA", (IS, IS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for rx, length, half, tilt, y in ((13.0, 36.0, 8.0, -7.0, 53.0), (50.0, 34.0, 8.0, 7.0, 53.0), (22.5, 46.0, 9.5, -3.0, 56.0),
                                      (42.0, 43.0, 9.5, 4.0, 56.0), (32.0, 53.0, 11.0, 0.0, 59.0)):
        crystal(draw, rx, length, half, tilt, y)
    rgba = np.array(image)
    spark(rgba, 8, 12, 2)
    spark(rgba, 55, 10, 1)
    return Image.fromarray(outlined(rgba), "RGBA")


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    icon = icon_frame()
    path = os.path.join(OUT_DIR, ICON)
    icon.save(path)
    write_icon_meta(path)

    phases = {"Grow": [grow_frame(i) for i in range(4)], "Whole": [whole_frame()], "Cracked": [cracked_frame()],
              "Break": [break_frame(i) for i in range(4)]}
    sheet = Image.new("RGBA", (W * 10, H), (0, 0, 0, 0))
    manifest = {ICON: {"guid": stable_guid(ICON)}, SHEET: {"guid": stable_guid(SHEET)}}
    pivot = (0.5, (H - BASE_Y + PIVOT_UP) / H)
    sprites = []
    for phase, frames in phases.items():
        for i, image in enumerate(frames):
            x = len(sprites) * W
            sheet.paste(image, (x, 0))
            name = f"IceWall_{phase}_{i}"
            sprites.append((name, stable_id(name), (x, 0, W, H), pivot))
            manifest[SHEET].setdefault(phase, []).append(stable_id(name))
    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        contact = Image.new("RGBA", (sheet.width, H * 3 + 60), (92, 152, 112, 255))
        contact.alpha_composite(sheet)
        for i in range(5):                                            # a wall as it stands in the game, cells of 40 px
            contact.alpha_composite(phases["Cracked" if i == 3 else "Whole"][0], (10 + i * 40, H + 10))
        for i in range(4):
            contact.alpha_composite(phases["Whole"][0], (260, H - 10 + i * 40 if i < 3 else H - 10))
        contact.alpha_composite(icon, (380, H + 20))
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(os.path.join(preview_dir, "ice_wall.png"))


if __name__ == "__main__":
    main()
