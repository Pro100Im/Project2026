"""
Draws the fire spells: the meteor that falls, its explosion and the flash of a burn set off by Ignite.
Same flat shapes as the lightning spells, in the colours of the fire towers.

    python Tools/Ability/generate_meteor.py [preview_dir]

Writes the first drawings with their .meta to Tools/Repaint/source/My/Abilities:
    MeteorFall_Anim.png (+ .meta)   MeteorFall_0..17, 160x320, pivot at the point it hits; 18 frames at 20 fps = 0.9 s
    MeteorBurst_Anim.png (+ .meta)  MeteorBurst_0..8, 192x176, pivot at the point it hits
    IgniteBurst_Anim.png (+ .meta)  IgniteBurst_0..6, 96x96, pivot in the middle
and Tools/Ability/meteor_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
The area of the spells is 0.8 units = 80 pixels in radius.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run
    python Tools/Repaint/repaint.py compose MeteorFall MeteorBurst IgniteBurst
    python Tools/Repaint/repaint.py install MeteorFall MeteorBurst IgniteBurst
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

from generate_lightning import cut, disc, drop, paint, star
from generate_fire_bolt import (AMBER, DEEP, ORANGE, RED, ROCK, ROCK_DARK, ROCK_LIGHT, ROOT, SMOKE, WHITE_HOT,
                                YELLOW, grow, stable_guid, stable_id, write_meta)
from generate_fire_tower_anim import pressure, ribbon

OUT_DIR = os.path.join(ROOT, "Tools", "Repaint", "source", "My", "Abilities")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "meteor_manifest.json")
OUTLINE = (74, 20, 22)
SMOKE_LIT, SMOKE_PALE = (140, 128, 134), (186, 176, 180)
AREA = 80

FW, FH, FALLS = 160, 320, 18
FX, FY = 79.5, 231.5
BW, BH, BURSTS = 192, 176, 9
BX, BY = 95.5, 103.5
IS, IGNITES = 96, 7


# glowing cracks of the rock before it turns: points and half widths; they never meet in one place like spokes
CRACKS = (((-13, -5), (-7, -2), (-3, -5), (2, 0), (7, -2), (13, 3)), ((-3, -5), (-1, -9), (2, -14)),
          ((2, 0), (0, 6), (3, 9), (1, 14)), ((-7, -2), (-9, 4)), ((7, -2), (9, -8)))
CRACK_HALF = (1.9, 1.3, 1.4, 1.0, 1.0)


def dashes(turn, inner=0.0):
    """Strokes of a brush along the edge of the area, all of different length and weight."""
    out = []
    for k in range(12):
        rng = np.random.RandomState(40 + k)
        half, width = math.pi / 24 * rng.uniform(0.8, 1.35), 1.9 * rng.uniform(0.8, 1.3)
        a = 2 * math.pi * (k + 0.5 + rng.uniform(-0.14, 0.14)) / 12 + turn + np.linspace(-half, half, 12)
        wide = width * pressure(rng, len(a), 0.35)
        r = AREA - 1 - inner - wide * 1.16 - np.linspace(0, rng.uniform(-1.5, 1.5), 12).clip(0)
        out.append(ribbon(np.stack([FX + np.cos(a) * r, FY + np.sin(a) * r], 1), wide))
    return out


def patch(x, y, radius, flat, seed):
    """Disc with an uneven edge."""
    rng = np.random.RandomState(seed)
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    r = radius * (1 - 0.035 * (1 + sum(np.sin(a * n + rng.uniform(0, 6)) for n in (2, 3, 5)) / 1.5))
    return [*zip(x + np.cos(a) * r, y + np.sin(a) * r * flat)]


def fall_frame(index):
    rgba = np.zeros((FH, FW, 4), dtype=np.uint8)
    size = (FW, FH)
    t = index / (FALLS - 1)

    # the shadow grows on the ground, the strokes around it show the area from the start
    turn = -index * 0.15 * math.pi / 12
    rgba[cut(size, dashes(turn, 1.3))] = (*RED, 200)
    rgba[cut(size, dashes(turn))] = (*ORANGE, 200)
    rgba[cut(size, [patch(FX, FY, 10 + 34 * t, 0.6, 6)])] = (*ROCK_DARK, int(60 + 90 * t))

    # it comes from the top right and speeds up
    away = 1 - t ** 1.6
    x, y = FX + 48 * away, FY - 8 - 205 * away
    back = math.atan2(-205, 48)
    dx, dy = math.cos(back), math.sin(back)
    nx, ny = -dy, dx
    flames = []
    for k, (side, length) in enumerate(((-0.62, 50), (0.0, 78), (0.6, 56))):
        length *= 0.85 + 0.15 * math.sin(index * 2.1 + k * 2)
        length = min(length, max(12.0, y - 6))
        px, py = x + nx * side * 15, y + ny * side * 15
        sway = 4 * math.sin(index * 1.7 + k)
        flames.append([(px - nx * 11, py - ny * 11), (px + nx * 11, py + ny * 11),
                       (px + dx * length * 0.5 + nx * (6 + sway), py + dy * length * 0.5 + ny * (6 + sway)),
                       (px + dx * length, py + dy * length),
                       (px + dx * length * 0.5 - nx * (6 - sway), py + dy * length * 0.5 - ny * (6 - sway))])
    flames.append(disc(x, y, 21))
    body = cut(size, flames)
    rgba[grow(body)] = (*OUTLINE, 255)
    paint(rgba, body, (RED, ORANGE, AMBER, YELLOW), (0, -1))

    # the rock turns as it falls
    turn = index * 0.35
    rock = cut(size, [[(x + math.cos(turn + a) * r, y + math.sin(turn + a) * r)
                       for a, r in zip(np.linspace(0, 2 * math.pi, 9)[:-1], (16, 14, 16.5, 13.5, 16, 15, 13.5, 16))]])
    rgba[grow(rock)] = (*OUTLINE, 255)
    paint(rgba, rock, (ROCK_DARK, ROCK, ROCK_LIGHT))
    ca, sa = math.cos(turn), math.sin(turn)
    for extra, colour in ((0.9, ORANGE), (0, YELLOW)):
        lines = []
        for points, half in zip(CRACKS, CRACK_HALF):
            line = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in points]
            swell = np.sin(np.linspace(0.35, math.pi if half > 1.5 else 2.8, len(line)))
            lines.append(ribbon(line, half * swell + extra * 0.6))
        rgba[cut(size, lines) & rock] = (*colour, 255)
    return Image.fromarray(rgba, "RGBA")


def lumps(cx, cy, distance, radius, count, seed, flat=0.85, lift=0.0):
    """Places and sizes of the clouds of the explosion; the same seed keeps them together while they drift."""
    rng = np.random.RandomState(seed)
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / count
        r = distance * rng.uniform(0.85, 1.08)
        out.append((cx + math.cos(a) * r, cy + math.sin(a) * r * flat - lift, radius * rng.uniform(0.75, 1.1)))
    return out


def curls(size, places, seed):
    """Mask of puffs of smoke that curl up: a thick body, a horn on each side of a bite, like the dust of the game."""
    bodies, bites = [], []
    for k, (x, y, radius) in enumerate(places):
        rng = np.random.RandomState(100 * seed + k)
        bite, way, squeeze = rng.uniform(0, 2 * math.pi), rng.choice((-1, 1)), rng.uniform(0.78, 0.92)

        def at(angle, distance):
            return x + math.cos(angle) * distance * radius, y + math.sin(angle) * distance * radius * squeeze

        bodies.append(disc(*at(bite + math.pi, 0.1), radius * 0.92, squeeze))
        bodies.append(disc(*at(bite + way * 1.15, 0.92), radius * 0.36))                # the longer horn
        bites.append(disc(*at(bite - way * 0.12, 0.86), radius * 0.5))
    return cut(size, bodies) & ~cut(size, bites)


def sparks(cx, cy, distance, length, width, count, seed, flat=0.85, lift=0.0):
    rng = np.random.RandomState(seed)
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / count
        r = distance * rng.uniform(0.85, 1.05)
        out.append(drop(cx + math.cos(a) * r, cy + math.sin(a) * r * flat - lift, a, length, width * rng.uniform(0.7, 1.1)))
    return out


def burst_frame(index):
    rgba = np.zeros((BH, BW, 4), dtype=np.uint8)
    size, c = (BW, BH), (BX, BY)
    fire, embers = (RED, ORANGE, AMBER, YELLOW), (OUTLINE, DEEP, RED)

    def put(shapes, colours):
        paint(rgba, cut(size, shapes), colours)

    def cloud(distance, radius, count, seed):
        return [disc(*place) for place in lumps(*c, distance, radius, count, seed)]

    def smoke(far, large, near, small, lift, colours):
        paint(rgba, curls(size, lumps(*c, far, large, 12, 4, lift=lift), 4) | curls(size, lumps(*c, near, small, 7, 5, lift=lift), 5), colours)

    if index == 0:
        put([star(*c, 62, 32, 10, 2, 0.85)], (ORANGE, YELLOW, WHITE_HOT))
    elif index == 1:
        put([disc(*c, 50, 0.85)] + cloud(48, 22, 10, 3), fire)
        put([star(*c, 46, 26, 9, 5, 0.85)], (YELLOW, WHITE_HOT))
        put(sparks(*c, 74, 14, 3.4, 9, 4), (ORANGE, YELLOW))
    elif index == 2:
        put([disc(*c, 52, 0.85)] + cloud(56, 23, 11, 4), fire)
        put([star(*c, 36, 20, 8, 6, 0.85)], (YELLOW, WHITE_HOT))
    elif index == 3:
        smoke(60, 25, 34, 23, 0, (DEEP, RED, ORANGE, AMBER))
    elif index == 4:
        smoke(63, 21, 36, 18.5, 3, (OUTLINE, DEEP, RED, ORANGE))
        put(sparks(*c, 48, 13, 3.4, 9, 8, lift=8), (ORANGE, YELLOW))
    elif index == 5:
        smoke(65, 18, 38, 15.5, 6, (SMOKE, SMOKE_LIT, SMOKE_PALE))
        put(sparks(*c, 54, 10, 2.8, 9, 8, lift=14), (RED, ORANGE))
    elif index == 6:
        smoke(67, 14, 40, 11.5, 10, (SMOKE, SMOKE_LIT, SMOKE_PALE))
        put(sparks(*c, 58, 7, 2.2, 9, 8, lift=18), embers[1:])
    elif index == 7:
        smoke(69, 9.5, 42, 7.5, 14, (SMOKE, SMOKE_LIT))
    else:
        paint(rgba, curls(size, lumps(*c, 70, 5.5, 12, 4, lift=17), 4), (SMOKE_LIT,))
    return Image.fromarray(rgba, "RGBA")


def ignite_frame(index):
    rgba = np.zeros((IS, IS, 4), dtype=np.uint8)
    size, c = (IS, IS), (47.5, 47.5)

    def put(shapes, colours):
        paint(rgba, cut(size, shapes), colours)

    if index == 0:
        put([star(*c, 24, 10, 8, 2, 1.0)], (YELLOW, WHITE_HOT))
    elif index == 1:
        put([star(*c, 40, 18, 9, 3, 1.0)], (RED, ORANGE, YELLOW))
        put([star(*c, 22, 11, 8, 5, 1.0)], (WHITE_HOT,))
    elif index == 2:
        put([star(*c, 45, 23, 10, 4, 1.0)], (RED, ORANGE, AMBER))
        put([star(*c, 26, 13, 8, 6, 1.0)], (YELLOW, WHITE_HOT))
    elif index == 3:
        put(sparks(*c, 29, 21, 6.6, 9, 7, 1.0), (RED, ORANGE, YELLOW))
    elif index == 4:
        put(sparks(*c, 34, 16, 5.0, 9, 7, 1.0), (DEEP, RED, ORANGE))
    elif index == 5:
        put(sparks(*c, 38, 10, 3.4, 9, 7, 1.0), (DEEP, RED))
    else:
        put(sparks(*c, 41, 6, 2.0, 9, 7, 1.0), (DEEP,))
    return Image.fromarray(rgba, "RGBA")


def write_sheet(name, draw, count, w, h, pivot, manifest, row=None):
    row = row or count
    rows = -(-count // row)
    sheet = Image.new("RGBA", (row * w, rows * h), (0, 0, 0, 0))
    sprites, ids = [], []
    for i in range(count):
        x, y = i % row * w, i // row * h
        sheet.paste(draw(i), (x, y))
        sprite = f"{name}_{i}"
        sprites.append((sprite, stable_id(sprite), (x, y, w, h), pivot))
        ids.append(stable_id(sprite))
    file = f"{name}_Anim.png"
    path = os.path.join(OUT_DIR, file)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)
    os.replace(path + ".meta", path + ".meta.txt")
    manifest[file] = {"guid": stable_guid(file), "Frames": ids}
    return sheet


def main():
    manifest = {name: {"guid": stable_guid(name)} for name in ("MeteorIcon.png", "IgniteIcon.png")}
    sheets = [
        # two rows: a single one would be wider than the 2048 pixels a texture may have
        write_sheet("MeteorFall", fall_frame, FALLS, FW, FH, ((FX + 0.5) / FW, (FH - FY - 0.5) / FH), manifest, 9),
        write_sheet("MeteorBurst", burst_frame, BURSTS, BW, BH, ((BX + 0.5) / BW, (BH - BY - 0.5) / BH), manifest),
        write_sheet("IgniteBurst", ignite_frame, IGNITES, IS, IS, (0.5, 0.5), manifest)]
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True)
        contact = Image.new("RGBA", (max(s.width for s in sheets), sum(s.height for s in sheets)), (92, 152, 112, 255))
        y = 0
        for sheet in sheets:
            contact.alpha_composite(sheet, (0, y))
            y += sheet.height
        contact.save(os.path.join(sys.argv[1], "meteor_contact.png"))


if __name__ == "__main__":
    main()
