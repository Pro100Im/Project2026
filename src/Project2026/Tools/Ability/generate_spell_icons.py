"""
Draws the icons of all spells as one set, in the look of the Tiny Swords icons: one big shape, a few flat colours,
light from the top left and the two pixel outline of the pack.

    python Tools/Ability/generate_spell_icons.py [preview_dir]

Writes to Assets/Sources/My/Abilities, each 64x64 and one sprite (+ .meta):
    FreezeIcon.png, IceWallIcon.png, LightningIcon.png, ChainLightningIcon.png, PolymorphIcon.png,
    MeteorIcon.png, IgniteIcon.png
The sockets of the spells are round, so everything stays inside a circle of RADIUS pixels around the middle.
With preview_dir also writes a contact sheet: the icons in the sockets, at the sizes of the game.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose SpellIcons
    python Tools/Repaint/repaint.py install SpellIcons
    python Tools/Repaint/repaint.py icons
"""
import math
import os
import sys

import numpy as np
from PIL import Image

from generate_lightning import IS, ORANGE, OUTLINE, WHITE, YELLOW, cut, disc, move, shrink
from generate_fire_bolt import RED, ROCK, ROCK_DARK, ROCK_LIGHT, ROOT, WHITE_HOT, grow
from generate_fire_bolt import ORANGE as FLAME, YELLOW as HOT
from generate_freeze import CYAN, MID, OUT_DIR, PALE, SHADE, write_icon_meta
from generate_freeze import WHITE as ICE_WHITE
from generate_polymorph import DARK, GREEN, LIME, swirl

RADIUS = 25.0
C = (IS - 1) / 2
SIZE = (IS, IS)

# the enemy pig
PINK = (219, 133, 148)
PINK_LIT = (240, 170, 176)
PINK_SHADE = (167, 104, 131)
NOSTRIL = (92, 58, 92)


def blank():
    return np.zeros((IS, IS, 4), dtype=np.uint8)


def fill(rgba, mask, colour):
    rgba[mask] = (*colour, 255)


def solid(rgba, mask, base, shade, lit, depth=2):
    """A flat shape with its outline, lit from the top left."""
    fill(rgba, grow(grow(mask)), OUTLINE)
    fill(rgba, mask, base)
    fill(rgba, mask & ~move(mask, -depth, -depth), shade)
    fill(rgba, mask & ~move(mask, 1, 1), lit)


def bar(ax, ay, bx, by, wa, wb):
    """Straight bar, wa wide at a and wb wide at b."""
    length = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / length / 2, (bx - ax) / length / 2
    return [(ax + nx * wa, ay + ny * wa), (bx + nx * wb, by + ny * wb), (bx - nx * wb, by - ny * wb), (ax - nx * wa, ay - ny * wa)]


def freeze():
    shapes, veins = [], []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        dx, dy = math.cos(a), math.sin(a)
        shapes.append(bar(C, C, C + dx * 23, C + dy * 23, 6, 6))
        veins.append(bar(C, C, C + dx * 20, C + dy * 20, 2, 2))
        for side in (-1, 1):
            b = a + side * math.radians(50)
            x, y = C + dx * 13.5, C + dy * 13.5
            shapes.append(bar(x, y, x + math.cos(b) * 7.5, y + math.sin(b) * 7.5, 4, 4))
    rgba = blank()
    body = cut(SIZE, shapes)
    solid(rgba, body, CYAN, MID, PALE)
    fill(rgba, cut(SIZE, veins) & shrink(body), ICE_WHITE)
    core = cut(SIZE, [[(C + math.cos(math.radians(60 * k)) * 7.5, C + math.sin(math.radians(60 * k)) * 7.5) for k in range(6)]])
    fill(rgba, core, MID)
    fill(rgba, shrink(core), ICE_WHITE)
    return rgba


def gem(rgba, x, top, bottom, half, tilt):
    """Crystal of three facets: lit, middle and dark; tilt moves its tip sideways."""
    tip, shoulder = (x + tilt, top), top + half * 1.25
    left, right = (x - half + tilt * 0.7, shoulder), (x + half + tilt * 0.7, shoulder)
    foot = [(x + half * 0.72, bottom - 3), (x, bottom), (x - half * 0.72, bottom - 3)]
    edge = (x - half * 0.15 + tilt * 0.7, shoulder + 3)
    body = cut(SIZE, [[tip, right, *foot, left]])
    fill(rgba, grow(grow(body)), OUTLINE)
    fill(rgba, body, CYAN)
    fill(rgba, cut(SIZE, [[tip, right, foot[0], foot[1], edge]]) & body, MID)
    fill(rgba, cut(SIZE, [[right, foot[0], foot[1], (x + half * 0.5, shoulder + 5)]]) & body, SHADE)
    fill(rgba, cut(SIZE, [[tip, edge, left]]) & body, ICE_WHITE)


def ice_wall():
    rgba = blank()
    gem(rgba, 17.5, 21, 48, 7, -1.5)
    gem(rgba, 45.5, 21, 48, 7, 1.5)
    gem(rgba, C, 9, 54, 9.5, 0)
    return rgba


def lightning():
    rgba = blank()
    solid(rgba, cut(SIZE, [[(26, 10), (44, 11), (38, 25), (50, 25), (25, 54), (29, 38), (15, 38)]]), YELLOW, ORANGE, WHITE, 3)
    return rgba


def chain_lightning():
    nodes = [(20, 19, 6.0), (46.5, 27, 6.0), (24, 46.5, 6.0)]
    arcs = []
    for (ax, ay, _), (bx, by, _) in zip(nodes, nodes[1:]):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        nx, ny = -dy / length * 5, dx / length * 5
        points = [(ax, ay), (ax + dx * 0.58 + nx, ay + dy * 0.58 + ny), (ax + dx * 0.42 - nx, ay + dy * 0.42 - ny), (bx, by)]
        arcs += [bar(*p, *q, 5, 5) for p, q in zip(points, points[1:])]
    rgba = blank()
    arc = cut(SIZE, arcs)
    solid(rgba, arc | cut(SIZE, [disc(x, y, r) for x, y, r in nodes]), YELLOW, ORANGE, YELLOW)
    fill(rgba, shrink(arc), WHITE)
    fill(rgba, cut(SIZE, [disc(x - 0.5, y - 0.5, r * 0.6) for x, y, r in nodes]), WHITE)
    return rgba


def polymorph():
    rgba = blank()
    arms = cut(SIZE, swirl(C, C, 20.5, 12, -2.9, 8.5, sweep=1.45))
    solid(rgba, arms, GREEN, DARK, LIME)
    snout = cut(SIZE, [disc(C, C, 12.5, 0.85)])
    solid(rgba, snout, PINK, PINK_SHADE, PINK_LIT, 3)
    fill(rgba, cut(SIZE, [disc(C - 4.5, C + 0.3, 2.6, 1.6), disc(C + 4.5, C + 0.3, 2.6, 1.6)]), NOSTRIL)
    return rgba


def meteor():
    rgba = blank()
    x, y = 25, 39
    tails = [[(x - 11, y - 8), (x + 1, y + 2), (46, 13)], [(x - 9, y - 9), (x + 4, y - 2), (35, 9)],
             [(x + 2, y - 4), (x + 9, y + 9), (52, 25)], disc(x, y, 14)]
    flame = cut(SIZE, tails)
    solid(rgba, flame, FLAME, RED, HOT)
    fill(rgba, shrink(flame, 4), HOT)
    rock = cut(SIZE, [[(x + math.cos(a) * r, y + math.sin(a) * r)
                       for a, r in zip(np.linspace(0, 2 * math.pi, 9)[:-1], (11, 10, 11.5, 9.5, 11, 10.5, 9.5, 11))]])
    fill(rgba, grow(rock), OUTLINE)
    fill(rgba, rock, ROCK)
    fill(rgba, rock & ~move(rock, -3, -3), ROCK_DARK)
    fill(rgba, rock & ~move(rock, 2, 2), ROCK_LIGHT)
    fill(rgba, cut(SIZE, [bar(x - 5, y - 4, x + 1, y + 1, 1.5, 3), bar(x + 1, y + 1, x - 2, y + 7, 3, 1.5),
                          bar(x + 1, y + 1, x + 7, y - 1, 3, 1.5)]) & rock, HOT)
    return rgba


def curve(*points, steps=10):
    """Outline through quadratic curves: on, control, on, control, ..., on."""
    out = []
    for (ax, ay), (bx, by), (cx, cy) in zip(points[::2], points[1::2], points[2::2]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(((1 - t) ** 2 * ax + 2 * t * (1 - t) * bx + t * t * cx, (1 - t) ** 2 * ay + 2 * t * (1 - t) * by + t * t * cy))
    return out


def ignite():
    """One big fire with three tongues, flaring up in sparks."""
    rgba = blank()
    fire = cut(SIZE, [curve((31, 54), (14, 54), (13, 39), (12.5, 31), (17, 23), (19, 29), (23, 31), (22, 18), (34, 9),
                            (33, 18), (39, 24), (42, 28), (42, 31), (45, 29), (46, 24), (51, 32), (50, 40), (48, 54), (31, 54))])
    solid(rgba, fire, RED, (160, 35, 20), FLAME)
    fill(rgba, cut(SIZE, [curve((31, 52), (18, 52), (18, 41), (18, 36), (20, 33), (23, 37), (26, 36), (26, 25), (32, 18),
                                (32, 26), (37, 31), (40, 35), (41, 38), (44, 36), (45, 34), (47, 39), (45, 44), (42, 52), (31, 52))]), FLAME)
    fill(rgba, cut(SIZE, [curve((31, 51), (22, 51), (22, 44), (22, 41), (24, 40), (28, 40), (31, 29),
                                (32, 36), (36, 39), (41, 43), (39, 47), (37, 51), (31, 51))]), HOT)
    fill(rgba, cut(SIZE, [curve((31, 50), (26, 50), (26, 46), (27, 43), (31, 38), (32, 42), (35, 45), (36, 50), (31, 50))]), WHITE_HOT)
    ys, xs = np.mgrid[0:IS, 0:IS]
    sparks = (abs(xs - 20) + abs(ys - 14) <= 2) | (abs(xs - 45) + abs(ys - 16) <= 2)
    fill(rgba, grow(sparks), OUTLINE)
    fill(rgba, sparks, HOT)
    return rgba


ICONS = {"FreezeIcon.png": freeze, "IceWallIcon.png": ice_wall, "LightningIcon.png": lightning,
         "ChainLightningIcon.png": chain_lightning, "PolymorphIcon.png": polymorph,
         "MeteorIcon.png": meteor, "IgniteIcon.png": ignite}


def check(name, rgba):
    ys, xs = np.nonzero(rgba[..., 3])
    reach = np.hypot(xs - C, ys - C).max()
    print(f"{name}: {xs.max() - xs.min() + 1}x{ys.max() - ys.min() + 1}, reaches {reach:.1f} px")
    if reach > RADIUS + 0.75:                                         # the middle of a pixel on the circle
        raise ValueError(f"{name} leaves the round socket")


def write_preview(preview_dir, icons):
    """Rows: sockets of the battle (icon 76) and of the equipment (78), the picker (66), the research tree (48), the pack."""
    paper = os.path.join(ROOT, "Assets", "Sources", "My", "UI", "Paper")
    pack = os.path.join(ROOT, "Assets", "Sources", "NotMy", *["Tiny Swords (Free Pack)"] * 2, "UI Elements", "UI Elements", "Icons")
    contact = Image.new("RGBA", (200 * len(icons), 620), (92, 152, 112, 255))
    for i, icon in enumerate(icons):
        for name, x, y, size in (("Sock116Purple.png", i * 200, 0, 76), ("SockBigPurple.png", i * 200 - 20, 170, 78)):
            socket = Image.open(os.path.join(paper, name)).convert("RGBA")
            well = np.all(np.array(socket)[..., :3] == (38, 43, 66), axis=-1)
            ys, xs = np.nonzero(well)
            contact.paste(socket, (max(x, 0), y), socket)
            scaled = icon.resize((size, size), Image.BILINEAR)
            contact.alpha_composite(scaled, (max(x, 0) + int(xs.min() + xs.max() + 1 - size) // 2, y + int(ys.min() + ys.max() + 1 - size) // 2))
        contact.paste((38, 43, 66, 255), (i * 200, 410, i * 200 + 190, 490))
        contact.alpha_composite(icon.resize((66, 66), Image.BILINEAR), (i * 200 + 10, 417))
        contact.alpha_composite(icon.resize((48, 48), Image.BILINEAR), (i * 200 + 110, 426))
        contact.alpha_composite(icon, (i * 70 + 10, 520))
    for i, number in enumerate((3, 5, 6, 7, 9)):
        contact.alpha_composite(Image.open(os.path.join(pack, f"Icon_{number:02}.png")).convert("RGBA"), (70 * len(icons) + 50 + i * 70, 520))
    os.makedirs(preview_dir, exist_ok=True)
    contact.save(os.path.join(preview_dir, "spell_icons.png"))
    strip = Image.new("RGBA", (IS * len(icons), IS), (38, 43, 66, 255))
    for i, icon in enumerate(icons):
        strip.alpha_composite(icon, (i * IS, 0))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(os.path.join(preview_dir, "spell_icons_zoom.png"))


def main():
    drawn = {name: draw() for name, draw in ICONS.items()}
    for name, rgba in drawn.items():
        check(name, rgba)
    icons = [Image.fromarray(rgba, "RGBA") for rgba in drawn.values()]
    if len(sys.argv) > 1:
        write_preview(sys.argv[1], icons)
    for name, icon in zip(drawn, icons):
        path = os.path.join(OUT_DIR, name)
        icon.save(path)
        write_icon_meta(path)
    print("written", OUT_DIR)


if __name__ == "__main__":
    main()
