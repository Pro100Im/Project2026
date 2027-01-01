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

The flakes are finer than a pixel of the first drawings, so they are painted at their final size at once, as on the tower,
and do not pass through Tools/Repaint.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", folder) for folder in ("Projectile", "TowerAnim", "Repaint")]
from generate_fire_bolt import ROOT, stable_guid, stable_id, write_meta
from generate_fire_tower_anim import to_image
from generate_ice_tower_anim import SECTOR, Flakes, SnowPainter
from unity_meta import scale_png_meta

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")

K = 2                        # the sheet is so many times larger than the numbers here, with as many more pixels per unit
W, H = 64, 44
BASE_Y = H - 8.0             # the ground line under the unit
GROW, HOLD, BREAK = 3, 8, 3

# one sector of the swirl: radius of the flakes, heights of their orbits above the ground, from there up to the waist
SIZES = (2.75, 1.6, 1.9, 2.85, 1.6, 1.8)
HEIGHTS = (13, 5, 19, 9, 23, 3)
SNOW = Flakes(SIZES, HEIGHTS, rx=19.0, ry=5.0, wave=1.6)     # the orbit, seen from above at an angle


def blizzard(phase, alpha=1.0, **how):
    """phase: rotation, one SECTOR is a seamless loop. See Flakes.swirl for the rest."""
    painter = SnowPainter(K, size=(W, H))
    back, front = SNOW.swirl(phase, reach=(11, 29), open_=0.55, lift=7, **how)
    painter.snow(W / 2, BASE_Y + 0.5, back, 0.62 * alpha)
    painter.snow(W / 2, BASE_Y + 0.5, front, alpha)
    return to_image(painter.out)


def grow_frame(index):
    p = (index + 1) / (GROW + 1.0)                                    # settles on the orbit at Hold_0
    return blizzard(-(1 - p) * SECTOR * 0.75, pull=1.3 - 0.3 * p, alpha=min(1.0, 0.35 + p), gathered=min(1.0, p * 1.4))


def hold_frame(index):
    return blizzard(SECTOR * index / HOLD)


def break_frame(index):
    return blizzard(index * 0.12, alpha=(0.8, 0.5, 0.25)[index], burst=(0.3, 0.65, 1.0)[index])


def write_effect(sheet_name, manifest, name, phases, size, base_y):
    """One row of frames with its .meta, and the guid and ids for the configs. phases: {phase: pictures}; size: of a frame,
    base_y: the ground line in it, both before the enlargement by K."""
    w, h = size
    frames = [(f"{name}_{phase}_{i}", phase, image) for phase, images in phases.items() for i, image in enumerate(images)]
    sheet = Image.new("RGBA", (len(frames) * w * K, h * K))
    entry, sprites = {"guid": stable_guid(sheet_name)}, []
    for column, (sprite, phase, image) in enumerate(frames):
        sheet.paste(image, (column * w * K, 0))
        sprites.append((sprite, stable_id(sprite), (column * w, 0, w, h), (0.5, (h - base_y - 0.5) / h)))
        entry.setdefault(phase, []).append(stable_id(sprite))

    path = os.path.join(OUT_DIR, sheet_name)
    sheet.save(path)
    write_meta(path, sprites, h)
    with open(path + ".meta", "r+", encoding="utf-8", newline="") as f:
        text = scale_png_meta(f.read(), K, sheet.size)
        f.seek(0)
        f.write(text)
        f.truncate()
    with open(os.path.join(HERE, manifest), "w", encoding="utf-8", newline="\n") as f:
        json.dump({sheet_name: entry}, f, indent=2)
        f.write("\n")
    print("written", path)


def write_preview(folder, name, phases, size, base_y, milliseconds, top=0):
    """Contact sheet and GIF on a stand-in unit. top: room over the frame for its upper half."""
    os.makedirs(folder, exist_ok=True)
    w, h = size[0] * K, (size[1] + top) * K

    def on_unit(image):
        canvas = Image.new("RGBA", (w, h), (92, 152, 112, 255))
        ImageDraw.Draw(canvas).rectangle([w / 2 - 7.5 * K, (base_y - 48 + top) * K, w / 2 + 7.5 * K, (base_y + top) * K],
                                         fill=(120, 90, 70, 255))
        canvas.alpha_composite(image, (0, top * K))
        return canvas.convert("RGB").resize((w * 2, h * 2), Image.BICUBIC)

    frames = {phase: [on_unit(image) for image in images] for phase, images in phases.items()}
    every = [image for images in frames.values() for image in images]
    contact = Image.new("RGB", (len(every) * w * 2, h * 2))
    for i, image in enumerate(every):
        contact.paste(image, (i * w * 2, 0))
    contact.save(os.path.join(folder, name + "_contact.png"))
    gif = frames["Grow"] + frames["Hold"] * 3 + frames["Break"]
    gif[0].save(os.path.join(folder, name + ".gif"), save_all=True, append_images=gif[1:], duration=milliseconds, loop=0)


def main():
    phases = {
        "Grow": [grow_frame(i) for i in range(GROW)],
        "Hold": [hold_frame(i) for i in range(HOLD)],
        "Break": [break_frame(i) for i in range(BREAK)],
    }
    write_effect("Chill_Anim.png", "chill_manifest.json", "ChillSwirl", phases, (W, H), BASE_Y)
    if len(sys.argv) > 1:
        write_preview(sys.argv[1], "chill", phases, (W, H), BASE_Y, 125, top=12)


if __name__ == "__main__":
    main()
