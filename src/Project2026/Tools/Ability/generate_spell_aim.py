"""
Draws the spell aiming marker: a magic circle and a wand tapping an open book in its centre.

    python Tools/Ability/generate_spell_aim.py [preview_dir]

Writes the finished picture, K times larger than the numbers here, to Assets/Sources/My/Abilities:
    SpellAim.png (+ .meta)    SpellAimRing      plain ring, its rim is RIM pixels from the centre
                              SpellAimStar      hexagram and the faint fill of the area, same frame as the ring
                              SpellAimCast_0..7 the wand swings down on the book, 64x64, looping
                              SpellAimSpark     star that drifts off the ring, 16x16
and Tools/Ability/spell_aim_manifest.json (guid + sprite ids, used to fill the prefab).
With preview_dir also writes a contact sheet and a GIF.

The book and the wand are drawn in pixels and redrawn by hand like every effect (Tools/Repaint/effects.py). The lines of the
circle are strokes of a brush and the sparks are a few pixels large, so they are painted at the final size at once.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", folder) for folder in ("Projectile", "TowerAnim", "Repaint")]
import effects
from generate_fire_bolt import ROOT, grid, grow, stable_guid, stable_id, write_meta
from generate_fire_tower_anim import Painter, hoop, over, pressure, ribbon, to_image
from palette import MAGIC
from unity_meta import scale_png_meta

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Abilities")
MANIFEST = os.path.join(HERE, "spell_aim_manifest.json")
SHEET = "SpellAim.png"

K = 2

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

STROKE, SHADOW = (190, 150, 238), (74, 48, 112)      # lines of the circle; the shadow lies on their inner side
EDGE = (66, 42, 104)                                 # of a spark
DRAWN = {"line": ["#1c2338"], "hand": {"out": 0.05, "inside": 0.85, "line": 0.02, "wobble": 0.45}, "soft": 0.35}


def outlined(rgba):
    """One pixel dark outline around everything opaque."""
    solid = rgba[..., 3] == 255
    edge = grow(solid) & ~solid
    rgba[edge] = (*OUTLINE, 255)
    return rgba


def around(radius, wobble, seed):
    """A patch of paint with an uneven edge."""
    rng = np.random.RandomState(seed)
    a = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    r = radius * (1 - wobble * (1 + sum(0.5 * np.sin(a * n + rng.uniform(0, 6)) for n in (3, 5, 8))))
    return [*zip(S / 2 + np.cos(a) * r, S / 2 + np.sin(a) * r)]


def ring_frame():
    """A line along the edge of the spell area."""
    painter = Painter(K, size=(S, S))

    def draw(brush):
        for inner, color in ((0.95, SHADOW), (0, STROKE)):
            for line in hoop(S / 2, S / 2, RIM - inner, 2.2, seed=5):
                brush.polygon(line, color)

    painter.picture(1.0, draw)
    return to_image(painter.out)


def side(start, end, rng):
    """One line of the star: it runs a little past both corners and is not quite straight."""
    a, b = np.array(start), np.array(end)
    along = (b - a) / math.dist(a, b)
    t = np.linspace(0, 1, 24)
    bow = rng.uniform(-2, 2) * np.sin(np.pi * t) + 0.35 * np.sin(t * rng.uniform(5, 9) + rng.uniform(0, 6))
    line = a - along * 5 + t[:, None] * (b - a + along * 10) + bow[:, None] * np.array([-along[1], along[0]])
    return ribbon(line, 1.75 * pressure(rng, len(t), 0.25))


def star_frame():
    """Hexagram inscribed in the ring, drawn with the same brush, over a faint wash of the area, darker to its edge."""
    painter = Painter(K, size=(S, S))
    painter.picture(0.15, lambda brush: brush.polygon(around(RIM - 1.5, 0.006, 1), PURPLE))

    def band(brush):
        brush.polygon(around(RIM - 1.5, 0.006, 1), PURPLE)
        brush.wipe(around(RIM - 8, 0.045, 2))

    painter.picture(0.14, band)
    rng, tip = np.random.RandomState(21), RIM - 6.5
    corners = [(S / 2 + tip * math.cos(math.radians(a)), S / 2 + tip * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    sides = [side(corners[k], corners[(k + 2) % 6], rng) for k in (0, 2, 4, 1, 3, 5)]

    def draw(brush):
        for line in sides:
            brush.polygon(S / 2 + (line - S / 2) * 0.983, SHADOW)
        for line in sides:
            brush.polygon(line, STROKE)

    painter.picture(1.0, draw)
    return to_image(painter.out)


def twinkle(x, y, radius, rays=(1.0, 0.86, 1.05, 0.9), waist=0.3, turn=0.0):
    """Star with rays of uneven length, clockwise from the right one."""
    points, step = [], 360 / len(rays)
    for k, ray in enumerate(rays):
        for at, r in ((0, ray), (0.5, waist)):
            a = math.radians((k + at) * step + turn)
            points.append((x + math.cos(a) * r * radius, y + math.sin(a) * r * radius))
    return points


def spark(painter, x, y, radius, fill=PALE, core=WHITE, **shape):
    def draw(brush):
        brush.polygon(twinkle(x, y, radius + 1.7, **{**shape, "waist": shape.get("waist", 0.3) + 0.12}), EDGE)
        brush.polygon(twinkle(x, y, radius, **shape), fill)
        brush.polygon(twinkle(x, y, radius * 0.66, **shape), core)

    painter.picture(1.0, draw)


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
SPARKS = ((196, 1.0), (226, 0.86), (254, 1.0), (281, 0.84), (346, 0.66))    # where the stars fly, degrees and how far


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

    return outlined(np.array(image)), age


def cast_picture(index):
    """The same redrawn by hand, with the stars of the hit."""
    rgba, age = cast_frame(index)
    drawn = effects.draw(rgba, MAGIC, DRAWN, K).astype(np.float32) / 255
    drawn[..., :3] *= drawn[..., 3:]
    painter = Painter(K, ss=6, size=(CW, CW))
    if age is not None:
        hit = math.radians(CAST[4][0])
        px, py = HANDLE[0] + WAND * math.cos(hit), HANDLE[1] + WAND * math.sin(hit)
        if age == 0:                                                  # the flash of the hit
            spark(painter, px, py, 12.5, rays=(1, 0.42, 0.8, 0.5, 0.95, 0.44, 1.05, 0.5), waist=0.26, turn=4)
        for k, (direction, share) in enumerate(SPARKS):               # a few stars fly up and out
            d, far = math.radians(direction), (15, 20, 24, 27)[age] * share
            spark(painter, px + far * math.cos(d), py + far * math.sin(d), (3.0, 4.0, 3.2, 2.2)[age], turn=14 * (k % 3 - 1))
    return to_image(over(painter.out, drawn))


def spark_frame():
    """Four-pointed star that drifts off the ring."""
    painter = Painter(K, ss=6, size=(SW, SW))
    spark(painter, SW / 2, SW / 2, 5.6, waist=0.27)
    return to_image(painter.out)


def ring_sparks(canvas, star, time):
    """Preview of the stars the game lets off the ring (AbilityTargetingPreviewSystem.ApplySparks)."""
    radius = RIM * K
    for i in range(8):
        period = 0.9 + 0.5 * ((i * 0.618) % 1.0)
        tt = time / period + i * 0.37
        cycle, k = math.floor(tt), tt % 1.0
        angle = 2.0 * math.pi * ((i * 0.618 + cycle * 0.381) % 1.0)
        dist = radius * (1.0 + 0.22 * k)
        size = max(1, int(round(SW * K * math.sin(math.pi * k))))
        x = canvas.width / 2.0 + dist * math.cos(angle) - size / 2
        y = canvas.height / 2.0 - dist * math.sin(angle) - 0.12 * radius * k - size / 2
        canvas.alpha_composite(star.resize((size, size), Image.BICUBIC), (int(x), int(y)))


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)

    ring, star, drifting = ring_frame(), star_frame(), spark_frame()
    casts = [cast_picture(i) for i in range(CAST_FRAMES)]
    places = [("SpellAimRing", ring, (0, 0, S, S)), ("SpellAimStar", star, (S, 0, S, S))]
    places += [(f"SpellAimCast_{i}", image, (i * CW, S, CW, CW)) for i, image in enumerate(casts)]
    places.append(("SpellAimSpark", drifting, (2 * S, 0, SW, SW)))

    sheet = Image.new("RGBA", (CAST_FRAMES * CW * K, (S + CW) * K))
    for _, image, (x, y, _, _) in places:
        sheet.paste(image, (x * K, y * K))
    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, [(name, stable_id(name), rect, (0.5, 0.5)) for name, _, rect in places], S + CW)
    with open(path + ".meta", encoding="utf-8") as f:
        text = scale_png_meta(f.read(), K, sheet.size)
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    entry = {"guid": stable_guid(SHEET), "Cast": [stable_id(f"SpellAimCast_{i}") for i in range(CAST_FRAMES)]}
    entry |= {name: stable_id(name) for name in ("SpellAimRing", "SpellAimStar", "SpellAimSpark")}
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump({SHEET: entry}, f, indent=2)
        f.write("\n")
    print("written", path)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (126, 158, 62, 255)
        contact = Image.new("RGBA", sheet.size, grass)
        contact.alpha_composite(sheet)
        contact.save(os.path.join(preview_dir, "spell_aim_contact.png"))

        gif = []
        wide = (S + 48) * K                                           # room for the stars around the ring
        for i in range(CAST_FRAMES + 7):                              # the tap, then the rest the game adds
            canvas = Image.new("RGBA", (wide, wide), grass)
            for image in (star.rotate(-i * 3.75, Image.BICUBIC), ring.rotate(i * 2.25, Image.BICUBIC),
                          casts[i if i < CAST_FRAMES else 0]):
                canvas.alpha_composite(image, ((wide - image.width) // 2, (wide - image.height) // 2))
            ring_sparks(canvas, drifting, i * 0.125)
            gif.append(canvas.convert("RGB"))
        gif[0].save(os.path.join(preview_dir, "spell_aim.gif"), save_all=True, append_images=gif[1:],
                    duration=125, loop=0)


if __name__ == "__main__":
    main()
