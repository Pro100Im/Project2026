"""
Draws the burning (combustion) of a unit set on fire by the fire towers: tongues of flame in the style of the
fire bolts (generate_fire_bolt.py) on the upper half of the unit, from the waist up and over its head.
No flame stays in one place: each one catches on the body, stretches, climbs, tears off, cools and dies,
and the next one catches somewhere else.
The lower half stays free for the blizzard of the chill (generate_chill.py).

    python Tools/Ability/generate_combustion.py [preview_dir]

Writes Assets/Sources/My/Debuffs/Combustion_Anim.png (+ .meta):
    Combustion_Grow_0..2    the flames flare up, 48x84, pivot at the ground line
    Combustion_Hold_0..7    the flames stream upwards, loops
    Combustion_Break_0..2   they sink, darken and leave as smoke
and Tools/Ability/combustion_manifest.json (guid + sprite ids, used to fill the configs).
With preview_dir also writes a contact sheet and a GIF.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose Combustion
    python Tools/Repaint/repaint.py install Combustion
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Projectile"))
from generate_fire_bolt import (AMBER, DEEP, ORANGE, RED, ROOT, SMOKE, SMOKE_DARK, WHITE_HOT, YELLOW,
                                grid, paint, stable_guid, stable_id, write_meta)

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")
MANIFEST = os.path.join(HERE, "combustion_manifest.json")
SHEET = "Combustion_Anim.png"

W, H = 48, 84
BASE_Y = H - 3.0             # the ground line under the unit
CX = (W - 1) / 2.0
GROW, HOLD, BREAK = 3, 8, 3
TAU = 2.0 * math.pi

# x from the middle, height above the ground where it catches, full length, half width, sway, phase (0..1),
# lives per loop, how far it climbs. They catch from just below the waist (19) to the chest; the ones on the chest are
# small, so the unit stays visible. The phases are spread: flames of every age burn at any moment.
FLAMES = (
    (-10.0, 19.0, 22.0, 4.4, 2.6, 0.00, 1, 18.0),
    (9.0, 22.0, 19.0, 4.0, 2.4, 0.57, 1, 16.0),
    (-5.0, 33.0, 18.0, 3.6, 2.2, 0.29, 1, 20.0),
    (6.0, 35.0, 16.0, 3.4, 2.0, 0.86, 1, 18.0),
    (0.0, 24.0, 9.0, 2.6, 1.2, 0.43, 1, 12.0),
    (-11.0, 28.0, 17.0, 3.6, 2.4, 0.71, 1, 20.0),
    (11.0, 31.0, 16.0, 3.4, 2.2, 0.14, 1, 18.0),
)

SPARK_FROM, SPARK_RISE = 21.0, 42.0


def make_sparks():
    """Sparks that fly up through the flames and die above the head: x from the middle, phase, loops, drift."""
    rng = np.random.RandomState(3)
    return [(rng.uniform(-12.0, 12.0), (i + rng.uniform(0.0, 0.8)) / 8.0, 1 if i % 3 else 2, rng.uniform(-2.5, 2.5))
            for i in range(8)]


SPARKS = make_sparks()

HOT = ((0.0, RED), (0.28, ORANGE), (0.52, AMBER), (0.74, YELLOW))


def ramp(x, a, b):
    return min(max((x - a) / (b - a), 0.0), 1.0)


def heat_field(t, rise=0.0, born=(0.0, 1.0)):
    """
    1 in the hot core of a flame, 0 on its edge. t in [0, 1) loops.
    born: only flames whose age (0..1) is inside this range burn (the fire starting up or dying down).
    """
    xs, ys = grid(W, H)
    heat = np.full((H, W), -1.0, dtype=np.float32)
    core = np.zeros((H, W), dtype=bool)

    for x0, catch, full, half0, sway, phase, lives, climb in FLAMES:
        age = (phase + t * lives) % 1.0
        if age < born[0] or age > born[1] or age > 0.95:
            continue

        # catches small, stretches, then climbs off the body, thins, cools and dies
        length = full * (0.25 + 0.75 * ramp(age, 0.0, 0.3)) * (1.0 - 0.6 * ramp(age, 0.7, 0.95))
        half = half0 * (0.45 + 0.55 * ramp(age, 0.0, 0.18)) * (1.0 - 0.55 * ramp(age, 0.55, 0.95))
        cool = 1.0 - 0.62 * ramp(age, 0.5, 0.95)
        lift = climb * ramp(age, 0.2, 1.0) ** 1.3

        root_y = BASE_Y - catch - lift - rise
        u = (root_y - ys) / length                                   # 0 at the root, 1 at the tip

        uc = np.clip(u, 0.0, 1.0)
        centre = CX + x0 + sway * (0.8 * uc + 0.25 * ramp(age, 0.3, 1.0)) * np.sin(TAU * (1.2 * uc - 2.0 * age + phase))
        # bulges that run from the root to the tip
        bulge = 0.4 * (1.0 - 0.5 * ramp(age, 0.6, 1.0)) * np.clip(uc * 4.0, 0.0, 1.0) * np.sin(TAU * (1.6 * uc - 3.0 * age) + 7.0 * phase)
        width = half * (1.0 - uc) ** 0.85 * (1.0 + bulge)
        tongue = (1.0 - np.abs(xs - centre) / np.maximum(width, 0.35)) * (1.0 - 0.55 * uc)
        tongue = np.where((u >= 0.0) & (u < 1.0), tongue, -1.0)

        # rounded root
        root_x = CX + x0 + sway * 0.25 * ramp(age, 0.3, 1.0) * math.sin(TAU * (-2.0 * age + phase))
        bulb = 1.0 - np.sqrt((xs - root_x) ** 2 + ((ys - root_y) * 1.25) ** 2) / max(half, 0.5)
        bulb = np.where(u < 0.0, bulb, -1.0)

        one = np.maximum(tongue, bulb)
        heat = np.maximum(heat, np.where(one > 0.0, one * cool, one))
        if age < 0.45 and half > 3.0:
            core |= (one > 0.82) & (u < 0.22)
    return heat, core


def sparks(rgba, t):
    for x0, phase, loops, drift in SPARKS:
        p = (phase + t * loops) % 1.0
        if p > 0.9:
            continue
        x = int(round(CX + x0 * (1.0 - 0.25 * p) + drift * math.sin(TAU * (p + phase))))
        y = int(round(BASE_Y - SPARK_FROM - p * SPARK_RISE))
        colour = WHITE_HOT if p < 0.25 else YELLOW if p < 0.5 else ORANGE if p < 0.72 else RED
        for oy in ((0, 1) if p < 0.5 else (0,)):                      # two pixels long while it is young
            if 0 <= x < W and 0 <= y + oy < H:
                rgba[y + oy, x] = (*colour, 255)


def flame(t, bands=HOT, with_sparks=True, born=(0.0, 1.0)):
    heat, core = heat_field(t, born=born)
    rgba = paint(heat, bands)
    if bands is HOT:
        rgba[core] = (*WHITE_HOT, 255)
    if with_sparks:
        sparks(rgba, t)
    return Image.fromarray(rgba, "RGBA")


def grow_frame(index):
    # only the flames that have just caught: the fire starts young and low
    return flame((index - GROW) / HOLD, with_sparks=index > 0, born=(0.0, (0.3, 0.55, 0.8)[index]))


def hold_frame(index):
    return flame(index / HOLD)


def break_frame(index):
    t = index / HOLD                                                  # nothing new catches, the rest burns out
    if index == 0:
        return flame(t, ((0.0, RED), (0.3, ORANGE), (0.62, AMBER)), born=(0.25, 1.0))
    if index == 1:
        return flame(t, ((0.0, DEEP), (0.3, RED), (0.62, ORANGE)), born=(0.45, 1.0))
    heat, _ = heat_field(t, rise=4.0, born=(0.5, 1.0))                # what is left drifts up as smoke
    rgba = paint(heat, ((0.0, SMOKE_DARK), (0.4, SMOKE)), outline=SMOKE_DARK)
    rgba[..., 3] = (rgba[..., 3].astype(np.float32) * 0.6).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)

    phases = {
        "Grow": [grow_frame(i) for i in range(GROW)],
        "Hold": [hold_frame(i) for i in range(HOLD)],
        "Break": [break_frame(i) for i in range(BREAK)],
    }
    count = GROW + HOLD + BREAK
    sheet = Image.new("RGBA", (count * W, H), (0, 0, 0, 0))
    sprites = []
    entry = {"guid": stable_guid(SHEET)}
    pivot = (0.5, (H - BASE_Y - 0.5) / H)

    column = 0
    for phase, frames in phases.items():
        for i, image in enumerate(frames):
            sheet.paste(image, (column * W, 0))
            name = f"Combustion_{phase}_{i}"
            sprites.append((name, stable_id(name), (column * W, 0, W, H), pivot))
            entry.setdefault(phase, []).append(stable_id(name))
            column += 1

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump({SHEET: entry}, f, indent=2)
        f.write("\n")
    print("written", path)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (92, 152, 112, 255)
        unit = (int(CX) - 7, int(BASE_Y) - 48, int(CX) + 8, int(BASE_Y))      # stand-in for a unit

        def on_unit(image):
            canvas = Image.new("RGBA", (W, H), grass)
            ImageDraw.Draw(canvas).rectangle(unit, fill=(120, 90, 70, 255))
            canvas.alpha_composite(image)
            return canvas

        contact = Image.new("RGBA", (count * W, H), grass)
        for i, image in enumerate(phases["Grow"] + phases["Hold"] + phases["Break"]):
            contact.paste(on_unit(image), (i * W, 0))
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(
            os.path.join(preview_dir, "combustion_contact.png"))

        order = phases["Grow"] + phases["Hold"] * 3 + phases["Break"]
        gif = [on_unit(image).convert("RGB").resize((W * 5, H * 5), Image.NEAREST) for image in order]
        gif[0].save(os.path.join(preview_dir, "combustion.gif"), save_all=True, append_images=gif[1:],
                    duration=100, loop=0)


if __name__ == "__main__":
    main()
