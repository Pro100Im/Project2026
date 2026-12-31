"""
Draws the slow (chill) of the ice towers on a unit: the blizzard that circles the crystal of the tower
(IceTower.blizzard in Tools/TowerAnim/generate_ice_tower_anim.py), here wrapped around the unit from the ground
up to its waist. Nothing in it lies on the ground, so it can travel with the unit.

    python Tools/Ability/generate_chill.py [preview_dir]

Writes Assets/Sources/My/Debuffs/Chill_Anim.png (+ .meta):
    ChillSwirl_Grow_0..2    the snow comes in from wide out and gathers, 64x44, pivot at the ground line
    ChillSwirl_Hold_0..7    the blizzard circles, loops
    ChillSwirl_Break_0..2   the snow is thrown outwards and fades
and Tools/Ability/chill_manifest.json (guid + sprite ids, used to fill the configs).
With preview_dir also writes a contact sheet and a GIF.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose Chill
    python Tools/Repaint/repaint.py install Chill
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Projectile"))
sys.path.insert(0, os.path.join(HERE, "..", "TowerAnim"))
from generate_fire_bolt import ROOT, stable_guid, stable_id, write_meta
from generate_ice_tower_anim import SNOW, SNOW_TAIL

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")
MANIFEST = os.path.join(HERE, "chill_manifest.json")
SHEET = "Chill_Anim.png"

W, H = 64, 44
BASE_Y = H - 8.0             # the ground line under the unit
CX = (W - 1) / 2.0
RX, RY = 19.0, 5.0           # the orbit, seen from above at an angle
WAIST = 24.0                 # the snow fills the unit from the ground up to here
GROW, HOLD, BREAK = 3, 8, 3
SS = 4                       # supersampling of the snow

SYMMETRY = 3                 # the swirl repeats every 120 degrees, so a third of a turn is a loop
SECTOR = 2 * math.pi / SYMMETRY
PER_SECTOR = 7
TAIL_STEP = 0.13             # angle between the links of a tail (radians)


def make_flakes():
    """One sector of the swirl: (angle, radius factor, height above the ground, size, turns per loop, tail length)."""
    rng = np.random.RandomState(7)
    heights = (np.arange(PER_SECTOR) + rng.uniform(0.2, 0.8, PER_SECTOR)) / PER_SECTOR * (WAIST - 3.0) + 3.0
    heights = heights[[3, 0, 5, 2, 6, 1, 4]]                          # neighbours on the orbit differ in height
    flakes = []
    for j in range(PER_SECTOR):
        flakes.append((
            (j + rng.uniform(0.1, 0.9)) / PER_SECTOR * SECTOR,
            rng.uniform(0.75, 1.2),
            float(heights[j]),
            rng.uniform(1.3, 2.2),
            1 if j % 3 else 2,
            9 if j % 3 == 0 else 5))
    return flakes


FLAKES = make_flakes()


def dots(image, group, colour, alpha):
    """Many soft circles (x, y, r) as one layer over the image."""
    if not group or alpha <= 0:
        return
    mask = Image.new("L", (W * SS, H * SS), 0)
    draw = ImageDraw.Draw(mask)
    for x, y, r in group:
        r = max(r, 0.4)
        draw.ellipse([(x - r + 0.5) * SS, (y - r + 0.5) * SS, (x + r + 0.5) * SS, (y + r + 0.5) * SS], fill=255)
    mask = np.asarray(mask.resize((W, H), Image.LANCZOS), dtype=np.float32) * alpha
    layer = np.zeros((H, W, 4), dtype=np.uint8)
    layer[..., :3] = colour
    layer[..., 3] = np.clip(mask, 0, 255).astype(np.uint8)
    image.alpha_composite(Image.fromarray(layer, "RGBA"))


def blizzard(phase, pull=1.0, alpha=1.0, gathered=1.0, burst=0.0):
    """
    phase: rotation, one SECTOR is a seamless loop. pull: orbit radius factor.
    gathered: 0..1, how much of the snow is there. burst: 0..1, thrown outwards from the orbit.
    """
    back = {"head": [], "tail": [], "far": []}
    front = {"head": [], "tail": [], "far": []}
    total = PER_SECTOR * SYMMETRY

    for sector in range(SYMMETRY):
        for j, (a0, rf, height, size, turns, tail_len) in enumerate(FLAKES):
            appear = ((j * 5 + sector * 3) % total) / total
            k = min(max((gathered - appear * 0.8) / 0.2, 0.0), 1.0)
            if k <= 0:
                continue

            a = a0 + sector * SECTOR + phase * turns
            target = front if math.sin(a) > 0 else back

            if burst > 0:
                # thrown out: the flat orbit opens up, the tails point back at the unit
                reach = min(RX * rf * pull + burst * 11.0, 29.0)
                flat = RY / RX + (0.6 - RY / RX) * min(burst * 1.5, 1.0)
                cy = BASE_Y - height - burst * 4.0
                dx, dy = math.cos(a) * reach, math.sin(a) * reach * flat
                norm = math.hypot(dx, dy) or 1.0
                for t in range(min(tail_len, 5)):
                    d = t * 1.7
                    bucket = "head" if t == 0 else ("tail" if t < 3 else "far")
                    front[bucket].append((CX + dx - dx / norm * d, cy + dy - dy / norm * d, size * k * (1 - t * 0.09)))
                continue

            for t in range(tail_len):
                at = a - t * TAIL_STEP * turns
                x = CX + math.cos(at) * RX * rf * pull
                y = BASE_Y - height + math.sin(at) * RY * rf * pull
                depth = 1.0 if math.sin(at) > 0 else 0.8              # the far side is a little smaller
                bucket = "head" if t == 0 else ("tail" if t < 3 else "far")
                target[bucket].append((x, y, size * k * depth * (1 - t * 0.085)))

    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for groups, dim in ((back, 0.7), (front, 1.0)):
        dots(image, groups["far"], SNOW_TAIL, 0.3 * alpha * dim)
        dots(image, groups["tail"], SNOW_TAIL, 0.6 * alpha * dim)
        dots(image, groups["head"], SNOW, alpha * dim)
    return image


def grow_frame(index):
    p = (index + 1) / (GROW + 1.0)                                    # settles on the orbit at Hold_0
    return blizzard(-(1 - p) * SECTOR * 0.75, pull=1.3 - 0.3 * p, alpha=min(1.0, 0.35 + p), gathered=min(1.0, p * 1.4))


def hold_frame(index):
    return blizzard(SECTOR * index / HOLD)


def break_frame(index):
    return blizzard(index * 0.12, alpha=(0.8, 0.5, 0.25)[index], burst=(0.3, 0.65, 1.0)[index])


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
            name = f"ChillSwirl_{phase}_{i}"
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
        top = 12                                                      # room for the upper half of the stand-in unit
        unit = (int(CX) - 7, int(BASE_Y) - 48 + top, int(CX) + 8, int(BASE_Y) + top)

        def on_unit(image):
            canvas = Image.new("RGBA", (W, H + top), grass)
            ImageDraw.Draw(canvas).rectangle(unit, fill=(120, 90, 70, 255))
            canvas.alpha_composite(image, (0, top))
            return canvas

        contact = Image.new("RGBA", (count * W, H + top), grass)
        frames = phases["Grow"] + phases["Hold"] + phases["Break"]
        for i, image in enumerate(frames):
            contact.paste(on_unit(image), (i * W, 0))
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(
            os.path.join(preview_dir, "chill_contact.png"))

        order = phases["Grow"] + phases["Hold"] * 3 + phases["Break"]
        gif = [on_unit(image).convert("RGB").resize((W * 5, (H + top) * 5), Image.NEAREST) for image in order]
        gif[0].save(os.path.join(preview_dir, "chill.gif"), save_all=True, append_images=gif[1:], duration=125, loop=0)


if __name__ == "__main__":
    main()
