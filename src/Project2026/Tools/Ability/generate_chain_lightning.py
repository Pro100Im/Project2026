"""
Draws the Chain Lightning spell: its icon, the arc between two units and the flash on a unit the arc reaches.
Same look and helpers as the Lightning Strike (generate_lightning.py).

    python Tools/Ability/generate_chain_lightning.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    ChainLightningIcon.png (+ .meta)       64x64, one sprite
    ChainLightningArc.png (+ .meta)        128x256, 4 shapes of the bolt in rows, seamless along U (the texture repeats)
    ChainLightningHit_Anim.png (+ .meta)   ChainLightningHit_0..5, 96x96, pivot in the middle
and Tools/Ability/chain_lightning_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

from generate_lightning import (BROWN, CX, GROUND, IS, ORANGE, OUTLINE, SOOT, WHITE, YELLOW, blade, cut, drop, move,
                                paint, ring_drops, shrink, star)
from generate_fire_bolt import grow, stable_guid, stable_id, write_meta
from generate_freeze import OUT_DIR, write_icon_meta

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain_lightning_manifest.json")
ICON = "ChainLightningIcon.png"
ARC = "ChainLightningArc.png"
HIT = "ChainLightningHit_Anim.png"

TW, TH = 128, 64             # one tile of the arc
HS = 96                      # hit frame
HITS = 6

# kinks of a tile as (x, y from the middle); the first one repeats at the start of the next tile
ARCS = [
    [(0, -9), (27, 12), (46, -6), (82, 10), (103, -12)],
    [(0, 8), (22, -11), (55, 9), (78, -8), (108, 12)],
    [(0, -6), (34, 9), (60, -12), (88, 11), (110, -3)],
    [(0, 11), (30, -7), (50, 11), (86, -12), (106, 5)],
]


def chain(points, width):
    """Blades along the points and the white strokes inside them. The shoulders stick out at the kinks."""
    blades, glints = [], []
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        blades.append(blade(ax, ay, bx, by, width, 1 if by > ay else -1))
        length = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / length, (bx - ax) / length
        w = width * 0.32
        x0, y0, x1, y1 = ax + (bx - ax) * 0.05, ay + (by - ay) * 0.05, ax + (bx - ax) * 0.85, ay + (by - ay) * 0.85
        glints.append([(x0 + nx * w, y0 + ny * w), (x1, y1), (x0 - nx * w, y0 - ny * w)])
    return blades, glints


def arc_tile(kinks):
    """Three tiles in a row are drawn and the middle one is cut out, so the ends meet."""
    points = [(x + TW * k, y + TH / 2) for k in range(-1, 5) for x, y in kinks]
    size = (TW * 3, TH)
    blades, glints = chain(points, 6.0)
    rgba = np.zeros((TH, TW * 3, 4), dtype=np.uint8)
    body = cut(size, blades)
    paint(rgba, body, (BROWN, ORANGE, YELLOW))
    rgba[cut(size, glints) & shrink(body, 2)] = (*WHITE, 255)
    return Image.fromarray(rgba[:, TW:TW * 2], "RGBA")


def drops(*args, **kwargs):
    """ring_drops around the middle of the hit frame."""
    middle = (HS - 1) / 2
    return [[(x - CX + middle, y - GROUND + middle) for x, y in polygon] for polygon in ring_drops(*args, **kwargs)]


def hit_frame(index):
    rgba = np.zeros((HS, HS, 4), dtype=np.uint8)
    size, c = (HS, HS), (HS - 1) / 2
    if index == 0:
        paint(rgba, cut(size, [star(c, c, 24, 9, 7, 1, 1.0)]), (YELLOW, WHITE))
    elif index == 1:
        paint(rgba, cut(size, [star(c, c, 38, 15, 9, 4, 0.95)]), (BROWN, ORANGE, YELLOW))
        rgba[cut(size, [star(c, c, 19, 9, 7, 6, 0.95)])] = (*WHITE, 255)
    elif index == 2:
        paint(rgba, cut(size, [star(c, c, 30, 12, 9, 8, 0.95)]), (BROWN, ORANGE, YELLOW))
        paint(rgba, cut(size, drops(37, 12, 3.6, 8, 5, 0.95)), (BROWN, ORANGE, YELLOW))
        rgba[cut(size, [star(c, c, 11, 5, 6, 6, 0.95)])] = (*WHITE, 255)
    elif index == 3:
        paint(rgba, cut(size, drops(24, 15, 5.0, 8, 7, 0.95)), (BROWN, ORANGE, YELLOW))
        paint(rgba, cut(size, drops(40, 8, 2.6, 8, 5, 0.95)), (BROWN, ORANGE))
    elif index == 4:
        paint(rgba, cut(size, drops(31, 11, 3.6, 8, 7, 0.95)), (SOOT, BROWN))
    else:
        paint(rgba, cut(size, drops(36, 6, 2.0, 8, 7, 0.95)), (SOOT,))
    return Image.fromarray(rgba, "RGBA")


def icon_frame():
    """The bolt jumps between three flashes."""
    size = (IS, IS)
    rgba = np.zeros((IS, IS, 4), dtype=np.uint8)
    nodes = [(13, 15, 10.5), (49, 26, 11.5), (21, 49, 12.5)]
    links = []
    for (ax, ay, _), (bx, by, _) in zip(nodes, nodes[1:]):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        nx, ny = -dy / length * 5, dx / length * 5
        points = [(ax, ay), (ax + dx * 0.55 + nx, ay + dy * 0.55 + ny), (ax + dx * 0.42 - nx, ay + dy * 0.42 - ny), (bx, by)]
        for (px, py), (qx, qy), w in zip(points, points[1:], (3.6, 3.0, 3.6)):
            links.append(blade(px, py, qx, qy, w, 1))
    body = cut(size, links)
    flashes = cut(size, [star(x, y, r, r * 0.55, 7, 3 + i, 1.0) for i, (x, y, r) in enumerate(nodes)])
    bits = cut(size, [drop(51, 46, math.radians(40), 9, 2.8), drop(33, 7, math.radians(-35), 7, 2.2)])

    def solid(mask, base, shade, lit):
        rgba[grow(grow(mask))] = (*OUTLINE, 255)
        rgba[mask] = (*base, 255)
        rgba[mask & ~move(mask, -2, -2)] = (*shade, 255)
        rgba[mask & ~move(mask, 1, 1)] = (*lit, 255)

    solid(bits, YELLOW, ORANGE, YELLOW)
    solid(body | flashes, YELLOW, ORANGE, YELLOW)
    rgba[shrink(body, 2)] = (*WHITE, 255)
    rgba[cut(size, [star(x, y, r * 0.62, r * 0.36, 7, 3 + i, 1.0) for i, (x, y, r) in enumerate(nodes)])] = (*WHITE, 255)
    return Image.fromarray(rgba, "RGBA")


def write_repeating_meta(path):
    """The arc is a plain texture that repeats along U: the settings of the tower beam texture with our guid."""
    template = os.path.join(OUT_DIR, "..", "Towers", "ChaosTower", "chaos_beam.png.meta")
    with open(template, encoding="utf-8") as f:
        text = f.read()
    a = text.index("guid: ")
    text = text[:a] + "guid: " + stable_guid(os.path.basename(path)) + text[text.index("\n", a):]
    assert "    wrapU: 0\n" in text
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None

    icon = icon_frame()
    path = os.path.join(OUT_DIR, ICON)
    icon.save(path)
    write_icon_meta(path)

    arc = Image.new("RGBA", (TW, TH * len(ARCS)), (0, 0, 0, 0))
    for i, kinks in enumerate(ARCS):
        arc.paste(arc_tile(kinks), (0, i * TH))
    path = os.path.join(OUT_DIR, ARC)
    arc.save(path)
    write_repeating_meta(path)

    sheet = Image.new("RGBA", (HITS * HS, HS), (0, 0, 0, 0))
    sprites = []
    for i in range(HITS):
        sheet.paste(hit_frame(i), (i * HS, 0))
        name = f"ChainLightningHit_{i}"
        sprites.append((name, stable_id(name), (i * HS, 0, HS, HS), (0.5, 0.5)))
    path = os.path.join(OUT_DIR, HIT)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    manifest = {ICON: {"guid": stable_guid(ICON)}, ARC: {"guid": stable_guid(ARC)},
                HIT: {"guid": stable_guid(HIT), "Hit": [sprite[1] for sprite in sprites]}}
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        contact = Image.new("RGBA", (HITS * HS, HS + TH * 4 + 72), (92, 152, 112, 255))
        contact.alpha_composite(sheet)
        for k in range(3):
            contact.alpha_composite(arc, (k * TW, HS))
        contact.alpha_composite(icon, (4, HS + TH * 4 + 4))
        contact.alpha_composite(Image.open(os.path.join(OUT_DIR, "LightningIcon.png")).convert("RGBA"), (80, HS + TH * 4 + 4))
        contact.resize((contact.width * 2, contact.height * 2), Image.NEAREST).save(
            os.path.join(preview_dir, "chain_contact.png"))


if __name__ == "__main__":
    main()
