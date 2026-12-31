"""
Draws the frost bolts and their flight trail in the style of the ice towers (same rules as generate_fire_bolt.py).

    python Tools/Projectile/generate_frost_bolt.py [preview_dir]

Writes to Assets/Sources/My/Projectiles/Bolts:
    FrostBolt_Anim.png (+ .meta)    2 rows (FrostBolt, FrostBolt2) x 6 looping frames of 72x48,
                                    the shard flies towards +X, the pivot is its centre
    FrostBoltTrail.png (+ .meta)    8 frames of 24x24 (frost puff -> thinning mist) and a snow spark
and Tools/Projectile/frost_bolt_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet and a GIF.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose FrostBolt FrostBoltTrail
    python Tools/Repaint/repaint.py install FrostBolt FrostBoltTrail
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fire_bolt as fire
from generate_fire_bolt import (FRAMES, OUT_DIR, TRAIL_FRAMES, flame_heat, grid, grow, paint, stable_guid, stable_id,
                                write_meta)

FW, FH = 72, 48              # bolt frame (the frost bolts are half as large again as the fire ones)
HX, HY = 53.5, 23.5          # centre of the shard inside a frame
TW = 24                      # trail frame

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frost_bolt_manifest.json")

# Picked from the crystals of the ice towers.
OUTLINE = (46, 57, 80)
SHADE = (61, 136, 181)
MID = (76, 174, 199)
CYAN = (94, 223, 225)
PALE = (189, 235, 245)
WHITE = (232, 250, 255)
MIST_EDGE = (73, 119, 146)

# half height, front / back length of the shard; radius and length of the mist tail
BOLTS = {
    "FrostBolt": dict(half=6.9, front=12.0, back=9.0, mist=5.1, tail=22.5, wave=1.8, spikes=False),
    "FrostBolt2": dict(half=8.4, front=15.8, back=10.5, mist=6.4, tail=34.5, wave=2.7, spikes=True),
}


def diamond(dx, dy, half, front, back):
    """> 0 inside a rhombus with its long axis on X; 1 in the centre."""
    return 1.0 - (np.abs(dy) / half + np.where(dx >= 0, dx / front, -dx / back))


def shard(rgba, dx, dy, t, half, front, back, core):
    d = diamond(dx, dy, half, front, back)
    inside = d > 0
    rgba[grow(inside)] = (*OUTLINE, 255)
    # facets: lit from the top, the leading faces are the brightest
    rgba[inside] = (*SHADE, 255)
    rgba[inside & (dy < 0)] = (*MID, 255)
    rgba[inside & (dy < 0) & (dx > 0)] = (*CYAN, 255)
    rgba[inside & (dy >= 0) & (dx > 0)] = (*MID, 255)
    # the inner rhombus of the tower crystal and the ridge along the axis
    inner = diamond(dx, dy, half * 0.5, front * 0.5, back * 0.5) > 0
    rgba[inner] = (*PALE, 255)
    rgba[inside & (np.abs(dy) < 0.6) & (d > 0.12)] = (*PALE, 255)
    if core:
        rgba[diamond(dx, dy, half * 0.28, front * 0.3, back * 0.3) > 0] = (*WHITE, 255)
    # a glint runs over the facets from the tail to the tip
    sweep = -back + (front + back + 6.0) * t - 3.0
    rgba[inside & (np.abs(dx + 0.7 * dy - sweep) < 0.9)] = (*WHITE, 255)


def bolt_frame(name, index):
    p = BOLTS[name]
    t = index / FRAMES
    xs, ys = grid(FW, FH)
    dx, dy = xs - HX, ys - HY

    # frosty mist behind the shard
    # flame_heat is centred on the head of the fire frame
    heat = flame_heat(xs - (HX - fire.HX) + p["back"] * 0.4, ys - (HY - fire.HY), t,
                      p["mist"], p["tail"], p["wave"], 0.4)
    rgba = paint(heat, ((0.0, SHADE), (0.3, MID), (0.6, CYAN)), outline=OUTLINE)

    if p["spikes"]:
        # two small shards swept back from the body
        for sign in (-1.0, 1.0):
            a = sign * math.radians(152)
            ca, sa = math.cos(a), math.sin(a)
            px, py = dx + 3.0, dy - sign * 4.8
            ax, ay = px * ca + py * sa, -px * sa + py * ca
            shard(rgba, ax, ay, 2.0, 3.3, 9.0, 3.8, core=False)       # t = 2: no glint on the spikes

    shard(rgba, dx, dy, t, p["half"], p["front"], p["back"], core=p["spikes"])

    # snow pixels falling behind
    rng = np.random.RandomState(sum(map(ord, name)))
    for _ in range(6):
        phase, side = rng.rand(), rng.uniform(-1.0, 1.0)
        q = (phase + t) % 1.0
        x = int(round(HX - p["back"] - q * (p["tail"] - 2.0)))
        y = int(round(HY + side * (p["half"] + 3.0) * (0.5 + 0.5 * q)))
        if q < 0.85 and 0 <= x < FW and 0 <= y < FH and not rgba[y, x, 3]:
            rgba[y, x] = (*(WHITE if q < 0.45 else PALE), 255)

    return Image.fromarray(rgba, "RGBA")


def trail_frame(index):
    """Frost puff that thins out into mist."""
    xs, ys = grid(TW, TW)
    c = (TW - 1) / 2.0
    dx, dy = xs - c, ys - c
    k = index / (TRAIL_FRAMES - 1)
    radius = 7.2 - 3.3 * k
    ang = np.arctan2(dy, dx)
    lump = 1.0 + 0.16 * np.cos(3.0 * ang + 1.7 * index) + 0.08 * np.cos(5.0 * ang - 0.9 * index)
    heat = 1.0 - np.sqrt(dx ** 2 + dy ** 2) / (radius * lump)
    heat = heat + 0.12 * (-dx - dy) / radius * (heat > 0)

    if index <= 1:
        bands = ((0.0, CYAN), (0.3, PALE), (0.62, WHITE))
    elif index <= 3:
        bands = ((0.0, MID), (0.3, CYAN), (0.66, PALE))
    else:
        bands = ((0.0, MID), (0.45, CYAN))
    rgba = paint(heat, bands, outline=MIST_EDGE)
    alpha = (255, 255, 235, 205, 165, 125, 90, 55)[index]
    rgba[..., 3] = (rgba[..., 3].astype(np.float32) * alpha / 255.0).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def spark_frame():
    rgba = np.zeros((TW, TW, 4), dtype=np.uint8)
    c = TW // 2
    for x, y in ((c, c - 1), (c - 1, c), (c + 1, c), (c, c + 1)):
        rgba[y, x] = (*CYAN, 255)
    rgba[c, c] = (*WHITE, 255)
    return Image.fromarray(rgba, "RGBA")


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}

    bolt_sheet = Image.new("RGBA", (FRAMES * FW, len(BOLTS) * FH), (0, 0, 0, 0))
    sprites = []
    bolt_frames = {}
    pivot = ((HX + 0.5) / FW, (FH - HY - 0.5) / FH)
    manifest["FrostBolt_Anim.png"] = entry = {"guid": stable_guid("FrostBolt_Anim.png")}
    for row, name in enumerate(BOLTS):
        for i in range(FRAMES):
            image = bolt_frame(name, i)
            bolt_frames.setdefault(name, []).append(image)
            bolt_sheet.paste(image, (i * FW, row * FH))
            sprite_name = f"{name}_Fly_{i}"
            sprites.append((sprite_name, stable_id(sprite_name), (i * FW, row * FH, FW, FH), pivot))
            entry.setdefault(name, []).append(stable_id(sprite_name))
    path = os.path.join(OUT_DIR, "FrostBolt_Anim.png")
    bolt_sheet.save(path)
    write_meta(path, sprites, bolt_sheet.height)

    sheet = Image.new("RGBA", ((TRAIL_FRAMES + 1) * TW, TW), (0, 0, 0, 0))
    sprites = []
    manifest["FrostBoltTrail.png"] = entry = {"guid": stable_guid("FrostBoltTrail.png"), "Trail": []}
    for i in range(TRAIL_FRAMES):
        sheet.paste(trail_frame(i), (i * TW, 0))
        sprite_name = f"FrostBoltTrail_{i}"
        sprites.append((sprite_name, stable_id(sprite_name), (i * TW, 0, TW, TW), (0.5, 0.5)))
        entry["Trail"].append(stable_id(sprite_name))
    sheet.paste(spark_frame(), (TRAIL_FRAMES * TW, 0))
    sprites.append(("FrostBoltSpark", stable_id("FrostBoltSpark"), (TRAIL_FRAMES * TW, 0, TW, TW), (0.5, 0.5)))
    entry["Spark"] = stable_id("FrostBoltSpark")
    path = os.path.join(OUT_DIR, "FrostBoltTrail.png")
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (92, 122, 72, 255)
        contact = Image.new("RGBA", (bolt_sheet.width, bolt_sheet.height + TW + 4), grass)
        contact.alpha_composite(bolt_sheet)
        contact.alpha_composite(sheet, (0, bolt_sheet.height + 2))
        contact.resize((contact.width * 5, contact.height * 5), Image.NEAREST).save(
            os.path.join(preview_dir, "frost_bolt_contact.png"))

        gif = []
        for i in range(FRAMES):
            canvas = Image.new("RGBA", (FW, FH * len(BOLTS)), grass)
            for row, name in enumerate(BOLTS):
                canvas.alpha_composite(bolt_frames[name][i], (0, row * FH))
            gif.append(canvas.convert("RGB").resize((FW * 6, FH * len(BOLTS) * 6), Image.NEAREST))
        gif[0].save(os.path.join(preview_dir, "frost_bolt.gif"), save_all=True, append_images=gif[1:],
                    duration=100, loop=0)


if __name__ == "__main__":
    main()
