"""
Draws the healing of the monk. The arc that sweeps round the unit is the one of the pack, redrawn by hand like every effect
(Tools/Repaint/effects.py). The little lights that rise around it are only a few pixels large in the pack and became dots
when they were redrawn: here each of them is a cross or a leaf, at the same place and for the same time.

    python Tools/Ability/generate_heal.py

Reads the picture of the pack kept in Tools/Repaint/source and writes the finished Heal_Effect.png with its .meta to Assets.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", folder) for folder in ("Repaint", "TowerAnim")]
import effects
import repaint
from compose import grow
from generate_fire_tower_anim import Painter, over, to_image
from palette import HEALING
from shapes import pieces
from sheets import load
from unity_meta import scale_png_meta

PLACE = os.path.join("NotMy", *["Tiny Swords (Free Pack)"] * 2, "Units", "Blue Units", "Monk", "Heal_Effect.png")
K, SIZE = 2, 192

INK, WHITE, BRIGHT = "#385655", (255, 255, 255), (184, 255, 0)        # colours of the pack
EDGE, CREAM, SHADE = (47, 95, 58), (255, 252, 240), (204, 230, 170)
LIME, GREEN = (200, 241, 52), (122, 190, 56)
ARC = {"line": [INK], "ink": tuple(v / 255 for v in EDGE), "hand": {"out": 0.05, "inside": 0.85, "line": 0.02}, "soft": 0.6}


class Light:
    """One little light. steps: {frame: (x, y, its size in the pack)}"""

    def __init__(self, white):
        self.white, self.steps = white, {}

    def follows(self, i, x, y):
        """Whether the light of the frame before can be here now: it sways and rises a few pixels a frame."""
        last = self.steps.get(i - 1)
        return last is not None and i not in self.steps and abs(last[0] - x) < 3.5 and -1 <= last[1] - y <= 6.2


def bright(frame):
    """The white and the green pixels without the outline."""
    white = (frame[..., :3] == WHITE).all(-1) & (frame[..., 3] > 0)
    return white, (frame[..., 1] > 150) & (frame[..., 3] > 0) & ~white


def find_lights(frames):
    """What is there for one or two frames only is a splinter of the arc, a narrow bar near it is one of its rays."""
    found = []
    for i, frame in enumerate(frames):
        for white, mask in zip((True, False), bright(frame)):
            for ys, xs in pieces(mask):
                x, y, w, h = xs.mean(), ys.mean(), np.ptp(xs) + 1, np.ptp(ys) + 1
                if max(w, h) > 8 or not white and y > 70 and w <= 3 and (w, h) != (2, 2):
                    continue
                light = next((known for known in found if known.white == white and known.follows(i, x, y)), None)
                if light is None:
                    light = Light(white)
                    found.append(light)
                light.steps[i] = x, y, max(w, h)
    return [light for light in found if len(light.steps) > 2]


def find_rays(frame):
    """Narrow upright bars that have left the arc: [(x, y, height)]."""
    out = []
    for ys, xs in pieces(bright(frame)[1]):
        w, h = np.ptp(xs) + 1, np.ptp(ys) + 1
        if w <= 3 and h >= w and ys.mean() > 70 and (w, h) != (2, 2) and (frame[ys, xs, :3] == BRIGHT).all():
            out.append((xs.mean(), ys.mean(), h))
    return out


def without(frame, spots):
    """The frame after the lights and rays at these places and their outlines are wiped out."""
    masks = bright(frame)
    gone = np.zeros(frame.shape[:2], bool)
    for ys, xs in (piece for mask in masks for piece in pieces(mask)):
        if any(math.dist(spot, (xs.mean(), ys.mean())) < 0.1 for spot in spots):
            gone[ys, xs] = True
    out = frame.copy()
    out[gone | grow(gone, 2) & ~grow((masks[0] | masks[1]) & ~gone, 2)] = 0
    return out


def turned(points, x, y, angle):
    a = math.radians(angle)
    return [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in points]


def cross(size, edge=0.0):
    """Arms of uneven length, a little wider at the end. edge: so much larger all around."""
    half, points = 0.17 * size + 0.3 + edge, []
    for k, share in enumerate((1.0, 0.9, 1.06, 0.94)):
        reach = size / 2 * share + edge
        points += turned([(half, -half), (reach, -half * 1.12), (reach + half * 0.16, 0), (reach, half * 1.12)], 0, 0, 90 * k)
    return points


def leaf(size, edge=0.0, side=0):
    """Pointed at both ends, fuller at the stem. side: only the half above (-1) or below the middle line."""
    s = np.linspace(0, math.pi, 13)
    along, across = -np.cos(s) * (size * 0.58 + edge * 1.7), np.sin(s) * (1 - 0.3 * np.cos(s + 0.5)) * (size * 0.25 + 0.3 + edge)
    upper, lower = [*zip(along, -across)], [*zip(along[::-1], across[::-1])]
    return upper + lower if side == 0 else upper if side < 0 else lower


def ray(length, edge=0.0):
    s = np.linspace(0, math.pi, 13)
    along, across = -np.cos(s) * (length / 2 + edge * 1.7), np.sin(s) ** 0.7 * (min(1.7, length * 0.3) + edge)
    return [*zip(across, along), *zip(-across[::-1], along[::-1])]


def draw_light(painter, number, light, i):
    x, y, size = light.steps[i]
    size, age = size + 2.4, i - min(light.steps)
    shape = leaf if not light.white and number % 2 == 0 else cross
    way = 1 if number % 4 < 2 else -1
    angle = way * (-38 + 24 * math.sin(age * 1.5)) if shape is leaf else 7 * way + 5 * math.sin(age * 1.5)

    def draw(brush):
        at = x + 0.5, y + 0.5, angle
        brush.polygon(turned(shape(size, 1.15), *at), EDGE)
        if shape is leaf:
            brush.polygon(turned(leaf(size), *at), GREEN)
            brush.polygon(turned(leaf(size, side=-1), *at), LIME)
        else:
            full, top = (SHADE, CREAM) if light.white else (GREEN, LIME)
            brush.polygon(turned(cross(size), *at), full)
            brush.polygon(turned(cross(size * 0.88), at[0] - 0.05 * size, at[1] - 0.06 * size, angle), top)

    painter.picture(1.0, draw)


def main():
    kept = os.path.join(repaint.SOURCE, PLACE)
    frames = repaint.cells(load(kept), SIZE, SIZE)
    lights = find_lights(frames)
    sheet = Image.new("RGBA", (len(frames) * SIZE * K, SIZE * K))
    for i, frame in enumerate(frames):
        rays = find_rays(frame)
        spots = [light.steps[i][:2] for light in lights if i in light.steps] + [(x, y) for x, y, _ in rays]
        arc = effects.draw(without(frame, spots), HEALING, ARC, K)
        painter = Painter(K, ss=6, size=(SIZE, SIZE))
        for x, y, height in rays:
            for edge, color in ((1.15, EDGE), (0, LIME)):
                painter.picture(1.0, lambda brush: brush.polygon(turned(ray(height + 2, edge), x + 0.5, y + 0.5, 0), color))
        for number, light in enumerate(lights):
            if i in light.steps:
                draw_light(painter, number, light, i)
        pm = arc.astype(np.float32) / 255
        pm[..., :3] *= pm[..., 3:]
        sheet.paste(to_image(over(painter.out, pm)), (i * SIZE * K, 0))

    path = os.path.join(repaint.ROOT, "Assets", "Sources", PLACE)
    sheet.save(path)
    with open(kept + ".meta.txt", encoding="utf-8") as f:
        text = scale_png_meta(f.read(), K, sheet.size)
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("written", path, "lights:", len(lights))


if __name__ == "__main__":
    main()
