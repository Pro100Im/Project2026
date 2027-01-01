"""
Draws what the ray of the light tower leaves on an enemy: the star of the hit and the stars circling over a blinded head.

    python Tools/Ability/generate_blind.py [preview_dir]
    python Tools/Ability/generate_blind.py --preview preview_dir    only the previews, no asset is written

Writes to Assets/Sources/My/Debuffs:
    Blind_Anim.png (+ .meta)    Blind_Grow_0..2, Blind_Hold_0..7 (loops), Blind_Break_0..2, 48x32, pivot in the centre
                                LightHit_0..5, 64x64, pivot in the centre
and Tools/Ability/blind_manifest.json (guid + sprite ids, used to fill the configs).

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose Blind
    python Tools/Repaint/repaint.py install Blind
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Projectile"))
from generate_fire_bolt import ROOT, grid, grow, stable_guid, stable_id, write_meta  # noqa: E402
from generate_lightning import cut, wedge  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blind_manifest.json")
SHEET = "Blind_Anim.png"

W, H = 48, 32
S = 64
GROW, HOLD, BREAK, HIT = 3, 8, 3, 6

OUTLINE = (96, 60, 34)
GOLD = (242, 184, 70)
LIGHT = (255, 232, 140)
WHITE = (255, 253, 236)


def star(w, h, cx, cy, r_out, r_in, points, rot=0.0):
    """> 0 inside a straight-edged star, 1 in the centre."""
    xs, ys = grid(w, h)
    dx, dy = xs - cx, ys - cy
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx) + math.pi / 2 - rot
    step = math.pi / points
    a = np.abs((a + step) % (2 * step) - step)            # 0 on a tip, step in a notch
    x, y = r * np.cos(a), r * np.sin(a)
    nx, ny = r_in * math.cos(step), r_in * math.sin(step)
    # distance to the edge tip -> notch
    edge = (r_out - x) * ny - y * (r_out - nx)
    return edge / (r_out * ny)


def stars(turn, reach, size):
    """Three stars on a flat ring; those in front are larger and drawn last."""
    img = np.zeros((H, W, 4), dtype=np.uint8)
    spots = []
    for k in range(3):
        a = turn + 2 * math.pi * k / 3
        spots.append((math.sin(a), math.cos(a)))
    for depth, side in sorted(spots):
        r = size * (5.4 + 1.5 * depth)
        if r < 1.5:
            continue
        cx, cy = round(23.5 + side * 15 * reach) , round(15.5 + depth * 5 * reach)
        d = star(W, H, cx, cy, r, r * 0.46, 5)
        body = d > 0
        img[grow(body)] = (*OUTLINE, 255)
        img[body] = (*(GOLD if depth < -0.3 else LIGHT), 255)
        img[body & (d > 0.45)] = (*(LIGHT if depth < -0.3 else WHITE), 255)
    return img


# the flash of the hit: length of its rays, clockwise from the upper one; the long ones stand upright and lie flat
RAYS = (1.0, 0.5, 0.88, 0.56, 0.94, 0.46, 0.97, 0.6)
# sparks that fly off between the rays: angle, distance from the middle, size
SPARKS = ((-66, 1.0, 1.0), (-28, 0.84, 0.75), (21, 0.97, 0.9), (63, 0.88, 0.7), (112, 1.0, 1.0), (151, 0.82, 0.75),
          (203, 0.95, 0.85), (246, 0.86, 0.7))


def flash(radius, waist, turn=0.0):
    """Star with long and short rays; waist: how far from the middle two rays meet."""
    points = []
    for k, ray in enumerate(RAYS):
        for step, r in ((0, ray * radius), (0.5, waist)):
            a = math.radians(45 * (k + step) - 90 + turn)
            points.append((31.5 + math.cos(a) * r, 31.5 + math.sin(a) * r))
    return [points]


def hit(i):
    """A flash that opens at once, thins out and breaks up into sparks."""
    img = np.zeros((S, S, 4), dtype=np.uint8)
    size = (S, S)
    shapes = []
    radius, waist = ((19, 9.5), (30, 10.5), (26, 7.5), (14, 5.5), (0, 0), (0, 0))[i]
    if radius:
        shapes.append((cut(size, flash(radius, waist)), GOLD))
        shapes.append((cut(size, flash(radius * 0.84, waist * 0.8)), LIGHT))
        shapes.append((cut(size, flash(radius * 0.58, waist * 0.58)), WHITE))
    if i > 1:
        far, long, half = ((23, 7, 2.4), (27, 6, 2.1), (29, 5, 1.7), (30, 3, 1.2))[i - 2]
        flying = []
        for angle, distance, share in SPARKS:
            a = math.radians(angle)
            dx, dy, q, w = math.cos(a), math.sin(a), far * distance, half * share
            r0, r1 = q - long * share / 2, q + long * share / 2
            flying.append(wedge(31.5 + dx * r0, 31.5 + dy * r0, 31.5 + dx * r1, 31.5 + dy * r1, w, w * 0.6, w * 1.6))
        mask = cut(size, flying)
        shapes[:0] = [(mask, GOLD if i == 5 else LIGHT)]
        if i < 5:
            shapes[1:1] = [(mask & ~grow(~mask), WHITE if i < 4 else LIGHT)]
    for mask, _ in shapes:
        img[grow(mask)] = (*OUTLINE, 255)
    for mask, colour in shapes:
        img[mask] = (*colour, 255)
    return img


def frames():
    out = []
    step = 2 * math.pi / 3 / HOLD                          # a third of a turn is a loop
    for i in range(GROW):
        q = (i + 1) / (GROW + 1)
        out.append(("Blind_Grow", i, stars(step * (i - GROW) * 2, q, 0.45 + 0.5 * q)))
    for i in range(HOLD):
        out.append(("Blind_Hold", i, stars(step * i, 1.0, 1.0)))
    for i in range(BREAK):
        q = (i + 1) / BREAK
        out.append(("Blind_Break", i, stars(step * i * 2, 1 + 0.12 * q, 0.85 - 0.62 * q)))
    for i in range(HIT):
        out.append(("LightHit", i, hit(i)))
    return out


def main():
    dry = "--preview" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--preview"]
    top = GROW + HOLD + BREAK
    sheet = Image.new("RGBA", (W * top, H + S))
    sprites, entry = [], {"guid": stable_guid(SHEET)}

    for index, (phase, i, image) in enumerate(frames()):
        x, y = (index * W, 0) if index < top else ((index - top) * S, H)
        h, w = image.shape[:2]
        sheet.paste(Image.fromarray(image, "RGBA"), (x, y))
        name = f"{phase}_{i}"
        sprites.append((name, stable_id(name), (x, y, w, h), (0.5, 0.5)))
        entry.setdefault(phase, []).append(stable_id(name))

    if args:
        os.makedirs(args[0], exist_ok=True)
        sheet.save(os.path.join(args[0], "blind_sheet.png"))
    if dry:
        return

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump({SHEET: entry}, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
