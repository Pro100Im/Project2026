"""
Draws the shock the lightning tower leaves on an enemy: short discharges jumping around its body.

    python Tools/Ability/generate_shock.py [preview_dir]
    python Tools/Ability/generate_shock.py --preview preview_dir    only the previews, no asset is written

Writes to Assets/Sources/My/Debuffs:
    Shock_Anim.png (+ .meta)    Shock_Grow_0..1, Shock_Hold_0..7 (loops), Shock_Break_0..1, 64x64, pivot in the centre
and Tools/Ability/shock_manifest.json (guid + sprite ids, used to fill the configs).

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose Shock
    python Tools/Repaint/repaint.py install Shock
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Projectile"))
from generate_fire_bolt import ROOT, grow, stable_guid, stable_id, write_meta  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shock_manifest.json")
SHEET = "Shock_Anim.png"
S, SS = 64, 4
PHASES = (("Shock_Grow", 2), ("Shock_Hold", 8), ("Shock_Break", 2))
OUTLINE, YELLOW, WHITE = (110, 58, 30), (250, 190, 40), (255, 253, 226)


def line(points, width):
    img = Image.new("L", (S * SS, S * SS), 0)
    ImageDraw.Draw(img).line([(x * SS, y * SS) for x, y in points], fill=255, width=round(width * SS), joint="curve")
    return np.asarray(img.resize((S, S), Image.BOX)) > 127


def discharge(img, angle, size, seed):
    """A zigzag that hugs the body: it runs along the ellipse around it."""
    rng = np.random.default_rng(seed)
    points = []
    for j in range(5):
        a = angle + (j / 4 - 0.5) * 1.15 * size
        far = 1 + (0.17 if j % 2 else -0.13) * rng.uniform(0.7, 1.2)
        points.append((31.5 + 21 * far * math.cos(a), 31.5 + 19 * far * math.sin(a)))
    body = line(points, 2.6)
    img[grow(body)] = (*OUTLINE, 255)
    img[body] = (*YELLOW, 255)
    img[line(points, 1.3) & body] = (*WHITE, 255)


def frame(step, size):
    """Two discharges on opposite sides; each place is held for two frames, then they jump on."""
    img = np.zeros((S, S, 4), dtype=np.uint8)
    place = step // 2 % 4
    for k in range(2):
        discharge(img, 0.4 + place * 2.2 + k * math.pi, size * (1.0 if step % 2 == 0 else 0.72), place * 2 + k)
    return img


def frames():
    out = [("Shock_Grow", i, frame(6 + i, 0.55 + 0.25 * i)) for i in range(2)]
    out += [("Shock_Hold", i, frame(i, 1.0)) for i in range(8)]
    out += [("Shock_Break", i, frame(i, 0.6 - 0.25 * i)) for i in range(2)]
    return out


def main():
    dry = "--preview" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--preview"]
    drawn = frames()
    sheet = Image.new("RGBA", (S * len(drawn), S))
    sprites, entry = [], {"guid": stable_guid(SHEET)}
    for index, (phase, i, image) in enumerate(drawn):
        sheet.paste(Image.fromarray(image, "RGBA"), (index * S, 0))
        name = f"{phase}_{i}"
        sprites.append((name, stable_id(name), (index * S, 0, S, S), (0.5, 0.5)))
        entry.setdefault(phase, []).append(stable_id(name))
    if args:
        os.makedirs(args[0], exist_ok=True)
        sheet.save(os.path.join(args[0], "shock_sheet.png"))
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
