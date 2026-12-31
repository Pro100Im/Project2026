"""
Draws the micro stun of the archer tower: a white flash of the blow, then a pale blue spiral turning over the head.

    python Tools/Ability/generate_micro_stun.py [preview_dir]
    python Tools/Ability/generate_micro_stun.py --preview preview_dir    only the previews, no asset is written

Writes to Assets/Sources/My/Debuffs:
    MicroStun_Anim.png (+ .meta)    MicroStun_Grow_0..1, MicroStun_Hold_0..7 (loops), MicroStun_Break_0..1,
                                    MicroStun_Icon_0 (research node), 64x64, pivot in the centre
and Tools/Ability/micro_stun_manifest.json (guid + sprite ids, used to fill the configs).

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose MicroStun
    python Tools/Repaint/repaint.py install MicroStun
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
from generate_blind import star  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Debuffs")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "micro_stun_manifest.json")
SHEET = "MicroStun_Anim.png"
S, SS, C = 64, 4, 31.5
HOLD = 8
OUTLINE, BLUE, WHITE = (38, 58, 96), (128, 200, 246), (246, 252, 255)


def spiral(turn, radius, flat, width, turns=1.9):
    """A flattened spiral lying over the head; the outer end is thicker than the inner one."""
    mask = Image.new("L", (S * SS, S * SS), 0)
    draw = ImageDraw.Draw(mask)
    steps = 160
    for j in range(steps + 1):
        q = j / steps
        a = turn + q * turns * 2 * math.pi
        r = radius * (0.08 + 0.92 * q)
        x, y = (C + 0.5 + r * math.cos(a)) * SS, (C + 0.5 + r * flat * math.sin(a)) * SS
        w = width * (0.75 + 0.25 * q) * SS / 2
        draw.ellipse((x - w, y - w, x + w, y + w), fill=255)
    body = np.asarray(mask.resize((S, S), Image.BOX)) > 120
    ys = np.mgrid[0:S, 0:S][0]
    img = np.zeros((S, S, 4), dtype=np.uint8)
    img[grow(body)] = (*OUTLINE, 255)
    img[body] = (*WHITE, 255)
    img[body & ~np.roll(body, -1, axis=0) & (ys > 0)] = (*BLUE, 255)     # the lower edge is shaded
    return img


def flash(radius, fat):
    d = np.maximum(star(S, S, C, C, radius, radius * fat, 4), star(S, S, C, C, radius * 0.62, radius * fat * 0.9, 4, math.pi / 4))
    img = np.zeros((S, S, 4), dtype=np.uint8)
    img[grow(d > 0)] = (*OUTLINE, 255)
    img[d > 0] = (*BLUE, 255)
    img[d > 0.2] = (*WHITE, 255)
    return img


def frames():
    out = [("MicroStun_Grow", 0, flash(15, 0.42)), ("MicroStun_Grow", 1, flash(23, 0.26))]
    for i in range(HOLD):
        out.append(("MicroStun_Hold", i, spiral(-2 * math.pi * i / HOLD, 15, 0.55, 2.6)))
    out.append(("MicroStun_Break", 0, spiral(-0.6, 11, 0.55, 2.0, 1.4)))
    out.append(("MicroStun_Break", 1, spiral(-1.2, 6, 0.55, 1.6, 0.9)))
    out.append(("MicroStun_Icon", 0, spiral(0.4, 26, 0.92, 5.2)))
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
        back = Image.new("RGBA", sheet.size, (96, 128, 72, 255))
        back.alpha_composite(sheet)
        back.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(args[0], "micro_stun_sheet.png"))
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
