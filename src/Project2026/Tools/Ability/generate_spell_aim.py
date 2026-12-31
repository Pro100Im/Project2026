"""
Draws the spell aiming marker: a magic circle and a wand tapping an open book in its centre.

    python Tools/Ability/generate_spell_aim.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    SpellAim.png (+ .meta)    SpellAimRing      plain ring, its rim is RIM pixels from the centre
                              SpellAimStar      hexagram and the faint fill of the area, same frame as the ring
                              SpellAimCast_0..7 the wand swings down on the book, 64x64, looping
                              SpellAimSpark     star that drifts off the ring, 16x16
and Tools/Ability/spell_aim_manifest.json (guid + sprite ids, used to fill the prefab).
With preview_dir also writes a contact sheet and a GIF.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose SpellAim
    python Tools/Repaint/repaint.py install SpellAim
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Projectile"))
from generate_fire_bolt import ROOT, grid, grow, stable_guid, stable_id, write_meta

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Abilities")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spell_aim_manifest.json")
SHEET = "SpellAim.png"

S = 164                      # ring and star frame
RIM = 80.0                   # radius of the rim: the edge of the spell area
CW = 64                      # cast frame
CAST_FRAMES = 8
SW = 16                      # ring spark frame

# The purples of the magic slot socket (Sock116Purple).
OUTLINE = (28, 35, 56)
PURPLE = (125, 90, 168)
LIGHT = (176, 140, 224)
PALE = (226, 206, 255)
WHITE = (255, 250, 255)

PAGE = (247, 236, 205)
PAGE_SHADE = (214, 194, 160)
PAGE_LEFT = (236, 222, 188)
LEAF = (176, 152, 130)
DEEP = (89, 61, 129)

LINE = 1.25                  # half width of the circle lines


def outlined(rgba):
    """One pixel dark outline around everything opaque."""
    solid = rgba[..., 3] == 255
    edge = grow(solid) & ~solid
    rgba[edge] = (*OUTLINE, 255)
    return rgba


def polar():
    xs, ys = grid(S, S)
    c = (S - 1) / 2.0
    dx, dy = xs - c, ys - c
    return dx, dy, np.sqrt(dx ** 2 + dy ** 2)


def ring_frame():
    """One plain line along the edge of the spell area."""
    dx, dy, r = polar()
    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[np.abs(r - (RIM - LINE)) < LINE] = (*LIGHT, 255)
    return Image.fromarray(rgba, "RGBA")


def segment_distance(dx, dy, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((dx - ax) * vx + (dy - ay) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return np.sqrt((dx - ax - t * vx) ** 2 + (dy - ay - t * vy) ** 2)


def star_frame():
    """Hexagram inscribed in the ring, the same plain lines, over a faint fill of the area."""
    dx, dy, r = polar()
    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[r < RIM - LINE] = (*PURPLE, 40)

    tip = RIM - 2.0 * LINE
    points = [(tip * math.cos(math.radians(a)), tip * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    for start in (0, 1):
        tri = points[start::2]
        for k in range(3):
            (ax, ay), (bx, by) = tri[k], tri[(k + 1) % 3]
            rgba[segment_distance(dx, dy, ax, ay, bx, by) < LINE] = (*LIGHT, 255)
    return Image.fromarray(rgba, "RGBA")


# wand angle (degrees, from the handle to the tip), spark age (None = no sparks)
CAST = (
    (172, None),             # rest: the wand is held up, the game waits on this frame between the taps
    (177, None),
    (168, None),
    (150, None),
    (127, 0),
    (130, 1),
    (146, 2),
    (162, 3),
)
HANDLE = (61.0, 3.0)
WAND = 34.0
GEM = 4                      # radius of the gem on the tip
SPARKS = (205, 240, 268, 300, 335)   # directions the stars fly, degrees


def sparkle(draw, x, y, size, colour):
    x, y = int(round(x)), int(round(y))
    draw.line((x - size, y, x + size, y), fill=colour)
    draw.line((x, y - size, x, y + size), fill=colour)


def book(rgba, drop):
    """
    Fat open spell book lying flat, seen a little from above: two puffy pages arch away from the spine and
    settle on the edges, the leaves under them fan out at the sides and along the front, a wide cover below.
    """
    xs, ys = grid(CW, CW)
    cx = (CW - 1) / 2.0
    u = np.abs(xs - cx)                                               # distance from the spine
    half = 27.0
    k = np.clip(u / half, 0.0, 1.0)
    top = 30.0 - 9.0 * np.clip(np.sin(math.pi * k ** 0.8), 0.0, 1.0) ** 0.9 + 2.5 * k + drop
    bottom = 37.0 + 3.0 * (1.0 - k) ** 1.5 + drop                     # the front edge sags towards the spine
    y = ys
    depth = y - top

    cover = (u <= half + 3.0) & (y >= top + 3.0) & (y <= bottom + 4.5)
    block = (u <= half) & (depth >= 0) & (y <= bottom)
    # the top page is narrower than the leaves under it: they step out at the sides
    surface = block & (u < half - 6.0 + np.minimum(6.0, depth * 0.9)) & (y <= bottom - 4.0)
    leaves = block & ~surface
    rgba[cover] = (*PURPLE, 255)
    rgba[cover & (y > bottom + 3.0)] = (*DEEP, 255)
    rgba[leaves] = (*PAGE_SHADE, 255)
    rgba[leaves & (y > bottom - 4.0) & (np.floor(bottom - y) % 2 == 1)] = (*LEAF, 255)       # front edges
    rgba[leaves & (y <= bottom - 4.0) & (np.floor(half - u) % 2 == 1)] = (*LEAF, 255)        # side fan
    rgba[surface] = (*PAGE, 255)
    rgba[surface & (xs < cx)] = (*PAGE_LEFT, 255)                     # the left page is in the shade
    rgba[surface & (depth < 2.0)] = (*WHITE, 255)                     # light on the top of the arches
    rgba[surface & (u < 1.0)] = (*LEAF, 255)                          # the gutter


def cast_frame(index):
    """Cartoon open book and a light wand with a round gem; the wand taps the page and stars fly out."""
    angle, age = CAST[index]
    rgba = np.zeros((CW, CW, 4), dtype=np.uint8)
    book(rgba, 1.0 if age == 0 else 0.0)                              # the book dips under the hit
    image = Image.fromarray(rgba, "RGBA")
    draw = ImageDraw.Draw(image)

    # wand: a light stick with a round gem on the tip
    a = math.radians(angle)
    hx, hy = HANDLE
    tx, ty = hx + WAND * math.cos(a), hy + WAND * math.sin(a)
    draw.line((hx, hy, tx, ty), fill=(*PALE, 255), width=3)
    gx, gy = int(round(tx)), int(round(ty))
    draw.ellipse((gx - GEM, gy - GEM, gx + GEM, gy + GEM), fill=(*LIGHT, 255))
    draw.ellipse((gx - GEM + 1, gy - GEM + 1, gx + 1, gy + 1), fill=(*PALE, 255))
    draw.rectangle((gx - 2, gy - 2, gx - 1, gy - 1), fill=(*WHITE, 255))

    if age is not None:
        hit = math.radians(CAST[4][0])
        px, py = hx + WAND * math.cos(hit), hy + WAND * math.sin(hit)
        if age == 0:                                                  # four-pointed flash of the hit
            sparkle(draw, px, py, 11, (*WHITE, 255))
            sparkle(draw, px + 1, py + 1, 6, (*WHITE, 255))
        for k, direction in enumerate(SPARKS):                        # a few stars fly up and out
            d = math.radians(direction)
            dist = (6.0 + (k % 2) * 2.0) * (age + 0.7) + GEM
            size = (3, 3, 2, 1)[age]
            sparkle(draw, px + dist * math.cos(d), py + dist * math.sin(d), size, (*(WHITE if age < 2 else PALE), 255))

    rgba = outlined(np.array(image))
    return Image.fromarray(rgba, "RGBA")


def spark_frame():
    """Four-pointed star that drifts off the ring."""
    xs, ys = grid(SW, SW)
    c = (SW - 1) / 2.0
    dx, dy = np.abs(xs - c) / (SW / 2.0), np.abs(ys - c) / (SW / 2.0)
    shape = dx ** 0.55 + dy ** 0.55
    rgba = np.zeros((SW, SW, 4), dtype=np.uint8)
    rgba[shape < 1.0] = (*PALE, 255)
    rgba[shape < 0.78] = (*WHITE, 255)
    return Image.fromarray(rgba, "RGBA")


def ring_sparks(canvas, spark, time, radius):
    """Preview of the stars the game lets off the ring (AbilityTargetingPreviewSystem.ApplySparks)."""
    for i in range(8):
        period = 0.9 + 0.5 * ((i * 0.618) % 1.0)
        tt = time / period + i * 0.37
        cycle, k = math.floor(tt), tt % 1.0
        angle = 2.0 * math.pi * ((i * 0.618 + cycle * 0.381) % 1.0)
        dist = radius * (1.0 + 0.22 * k)
        x = S / 2.0 + dist * math.cos(angle)
        y = S / 2.0 - dist * math.sin(angle) - 0.12 * radius * k
        size = max(1, int(round(SW * math.sin(math.pi * k))))
        star = spark.resize((size, size), Image.NEAREST)
        canvas.alpha_composite(star, (int(x - size / 2), int(y - size / 2)))


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)

    sheet = Image.new("RGBA", (CAST_FRAMES * CW, S + CW), (0, 0, 0, 0))
    sprites = []
    manifest = {SHEET: {"guid": stable_guid(SHEET), "Cast": []}}
    entry = manifest[SHEET]

    ring, star = ring_frame(), star_frame()
    for i, (name, image) in enumerate((("SpellAimRing", ring), ("SpellAimStar", star))):
        sheet.paste(image, (i * S, 0))
        sprites.append((name, stable_id(name), (i * S, 0, S, S), (0.5, 0.5)))
        entry[name] = stable_id(name)

    casts = [cast_frame(i) for i in range(CAST_FRAMES)]
    for i, image in enumerate(casts):
        sheet.paste(image, (i * CW, S))
        name = f"SpellAimCast_{i}"
        sprites.append((name, stable_id(name), (i * CW, S, CW, CW), (0.5, 0.5)))
        entry["Cast"].append(stable_id(name))

    spark = spark_frame()
    sheet.paste(spark, (2 * S, 0))
    sprites.append(("SpellAimSpark", stable_id("SpellAimSpark"), (2 * S, 0, SW, SW), (0.5, 0.5)))
    entry["SpellAimSpark"] = stable_id("SpellAimSpark")

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (92, 152, 112, 255)
        contact = Image.new("RGBA", sheet.size, grass)
        contact.alpha_composite(sheet)
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(
            os.path.join(preview_dir, "spell_aim_contact.png"))

        gif = []
        steps = CAST_FRAMES + 7                                       # the tap, then the rest the game adds
        pad = 24                                                      # room for the stars around the ring
        for i in range(steps):
            canvas = Image.new("RGBA", (S, S), grass)
            canvas.alpha_composite(star.rotate(-i * 3.75, Image.BICUBIC))
            canvas.alpha_composite(ring.rotate(i * 2.25, Image.BICUBIC))
            canvas.alpha_composite(casts[i if i < CAST_FRAMES else 0], ((S - CW) // 2, (S - CW) // 2))
            wide = Image.new("RGBA", (S + 2 * pad, S + 2 * pad), grass)
            wide.alpha_composite(canvas, (pad, pad))
            shifted = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            ring_sparks(shifted, spark, i * 0.125, RIM * S / (S + 2.0 * pad))
            wide.alpha_composite(shifted.resize(wide.size, Image.NEAREST))
            gif.append(wide.convert("RGB").resize((wide.width * 3, wide.height * 3), Image.NEAREST))
        gif[0].save(os.path.join(preview_dir, "spell_aim.gif"), save_all=True, append_images=gif[1:],
                    duration=125, loop=0)
        gif[4].save(os.path.join(preview_dir, "spell_aim_hit.png"))


if __name__ == "__main__":
    main()
