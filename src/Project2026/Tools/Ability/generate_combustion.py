"""
Draws the burning (combustion) of a unit set on fire by the fire towers: tongues of flame in the style of the
fire bolts (generate_fire_bolt.py) on the upper half of the unit, from the waist up and over its head.
The lower half stays free for the blizzard of the chill (generate_chill.py).

    python Tools/Ability/generate_combustion.py [preview_dir]

Writes Assets/Sources/My/Debuffs/Combustion_Anim.png (+ .meta):
    Combustion_Grow_0..2    the flames flare up, 48x64, pivot at the ground line
    Combustion_Hold_0..7    they burn, loops
    Combustion_Break_0..2   they sink, darken and leave as smoke
and Tools/Ability/combustion_manifest.json (guid + sprite ids, used to fill the configs).
With preview_dir also writes a contact sheet and a GIF.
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

W, H = 48, 64
BASE_Y = H - 3.0             # the ground line under the unit
CX = (W - 1) / 2.0
GROW, HOLD, BREAK = 3, 8, 3
TAU = 2.0 * math.pi

# x from the middle, height of the root and of the tip above the ground, half width, sway, phase (0..1),
# waves per loop. Roots from the waist (24) up; the chest in the middle stays mostly open.
TONGUES = (
    (-10.0, 24.0, 50.0, 4.6, 2.6, 0.00, 1),
    (10.0, 26.0, 46.0, 4.2, 2.4, 0.45, 1),
    (-4.5, 38.0, 59.0, 3.8, 2.2, 0.70, 2),
    (5.0, 40.0, 55.0, 3.5, 2.0, 0.20, 1),
    (0.5, 28.0, 37.0, 2.8, 1.2, 0.55, 2),
)

# sparks above the flames: x from the middle, phase, loops, drift
SPARKS = ((-9, 0.0, 1, 2.0), (-2, 0.35, 2, -1.5), (4, 0.6, 1, 1.5), (10, 0.15, 1, -2.0), (-6, 0.8, 2, 1.0), (7, 0.5, 2, 2.0))

HOT = ((0.0, RED), (0.28, ORANGE), (0.52, AMBER), (0.74, YELLOW))


def heat_field(t, size=1.0, rise=0.0):
    """1 in the hot core of a tongue, 0 on its edge. t in [0, 1) loops; size scales the flames."""
    xs, ys = grid(W, H)
    heat = np.full((H, W), -1.0, dtype=np.float32)
    core = np.zeros((H, W), dtype=bool)

    for x0, root, tip, half, sway, phase, waves in TONGUES:
        length = (tip - root) * size * (1.0 + 0.08 * math.sin(TAU * (t * waves + phase)))
        half = half * (0.6 + 0.4 * size)
        root_y = BASE_Y - root - rise
        u = (root_y - ys) / length                                   # 0 at the root, 1 at the tip

        uc = np.clip(u, 0.0, 1.0)
        centre = CX + x0 + sway * uc * np.sin(TAU * (1.2 * uc - t * waves + phase))
        width = half * (1.0 - uc) ** 0.85 * (1.0 + 0.22 * uc * np.sin(TAU * (2.0 * uc - t * waves) + 7.0 * phase))
        tongue = (1.0 - np.abs(xs - centre) / np.maximum(width, 0.35)) * (1.0 - 0.55 * uc)
        tongue = np.where((u >= 0.0) & (u < 1.0), tongue, -1.0)

        # rounded root
        bulb = 1.0 - np.sqrt((xs - CX - x0) ** 2 + ((ys - root_y) * 1.25) ** 2) / half
        bulb = np.where(u < 0.0, bulb, -1.0)

        one = np.maximum(tongue, bulb)
        heat = np.maximum(heat, one)
        core |= (one > 0.82) & (u < 0.22) & (half > 3.0)
    return heat, core


def sparks(rgba, t):
    for x0, phase, loops, drift in SPARKS:
        p = (phase + t * loops) % 1.0
        if p > 0.85:
            continue
        x = int(round(CX + x0 + drift * math.sin(TAU * (p + phase))))
        y = int(round(BASE_Y - 44.0 - p * 15.0))
        if 0 <= x < W and 0 <= y < H and not rgba[y, x, 3]:
            rgba[y, x] = (*(YELLOW if p < 0.3 else ORANGE if p < 0.6 else RED), 255)


def flame(t, size=1.0, bands=HOT, with_sparks=True):
    heat, core = heat_field(t, size)
    rgba = paint(heat, bands)
    if bands is HOT:
        rgba[core] = (*WHITE_HOT, 255)
    if with_sparks:
        sparks(rgba, t)
    return Image.fromarray(rgba, "RGBA")


def grow_frame(index):
    return flame((index - GROW) / HOLD, size=(0.35, 0.65, 0.9)[index], with_sparks=index == 2)


def hold_frame(index):
    return flame(index / HOLD)


def break_frame(index):
    t = index / HOLD
    if index == 0:
        return flame(t, 0.7, ((0.0, RED), (0.3, ORANGE), (0.62, AMBER)), with_sparks=False)
    if index == 1:
        return flame(t, 0.45, ((0.0, DEEP), (0.3, RED), (0.62, ORANGE)), with_sparks=False)
    heat, _ = heat_field(t, 0.4, rise=5.0)                            # what is left drifts up as smoke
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
