"""The flag of the main menu: blue swallow-tailed cloth with a light stripe on a wooden pole. The crest (crest.py) and the
background (redraw.py) use this one drawing, so that all flags of the menu are the same flag.

paint() is the brush both share: a shape with soft paint becomes a drawn one, with the tools of Tools/Repaint/drawn.py.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "Repaint")]
import compose as M                                                                     # noqa: E402
import drawn as D                                                                       # noqa: E402


def rgb(text):
    return np.array([int(text[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


# The flags on the background: the place of each in pixels of the old art (1376 x 768), ink and wood in pixels of the new picture,
# strength of its motion, and the outline of the old flag that has to go.
MENU = [
    dict(tip=(1123, 10), foot=(1123, 37), near=2.5, far=14.5, length=27, ink=3.6, thick=4.0, phase=0.10, motion=0.5,
         gone=[(1118, 8), (1156, 8), (1156, 33), (1126.5, 33), (1126.5, 35), (1119.5, 35)]),
    dict(tip=(1058.7, 52), foot=(1058.7, 72), near=2, far=11.5, length=20, ink=3.2, thick=3.0, phase=0.45, motion=0.5,
         gone=[(1054, 51), (1081, 51), (1081, 68), (1061.5, 68), (1061.5, 69.5), (1056.5, 69.5)]),
    dict(tip=(1195, 69), foot=(1195, 90), near=2, far=11.5, length=20, ink=3.2, thick=3.0, phase=0.75, motion=0.5,
         gone=[(1191, 68), (1217, 68), (1217, 85), (1198.5, 85), (1198.5, 87), (1191, 87)]),
    dict(tip=(1294.8, 453), foot=(1267.4, 588), near=25, far=72, length=78, ink=5.0, thick=11.0, phase=0.2, motion=1.0, old=True,
         gone=[(1283, 449), (1302, 449), (1303, 474), (1336, 484), (1376, 498), (1376, 524), (1363, 536), (1355, 550), (1318, 547),
               (1284, 530), (1283, 541), (1269, 541), (1274, 524), (1283, 472)]),
]
BLUE, CREAM = rgb("447ca6"), rgb("ecdfb8")                                              # the roofs and the walls of the castle
GOLD, OLD_GOLD = rgb("e0a53c"), rgb("a08a5a")
WOOD, STEEL = rgb("8a5a38"), rgb("aebbc4")
OLD_BLUE, OLD_CREAM = rgb("557d97"), rgb("b9b08c")
SS = 3                                                                                  # everything is drawn so much larger


# ------------------------------------------------------------------ brush ---
def curve(points, n=14):
    """A smooth line through the points; a point given as (x, y, 1) is a corner."""
    out = []
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        p = a if len(a) > 2 or i == 0 else points[i - 1]
        q = b if len(b) > 2 or i + 2 >= len(points) else points[i + 2]
        p, a, b, q = (np.array(v[:2], float) for v in (p, a, b, q))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * a + (b - p) * t + (2 * p - 5 * a + 4 * b - q) * t ** 2 + (3 * a - p - 3 * b + q) * t ** 3))
    return np.concatenate([*out, [points[-1][:2]]])


def area(h, w, points):
    im = Image.new("L", (w, h))
    ImageDraw.Draw(im).polygon([tuple(p) for p in points], fill=255)
    return np.asarray(im).astype(np.float32) / 255


def stroke(h, w, points, width):
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    points = [tuple(map(float, p[:2])) for p in points]
    d.line(points, fill=255, width=max(round(width), 1), joint="curve")
    r = width / 2
    for x, y in points:
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return np.asarray(im).astype(np.float32) / 255


def mix(tone, color, mask):
    return tone + (color - tone) * (mask[..., None] if np.ndim(mask) == 2 else mask)


def paint(solid, tone, line, k, seed, tones=12, strokes=1.0, wobble=0.5):
    """Soft paint inside of solid -> drawn, premultiplied RGBA. k: thickness of the ink in pixels / 2.3."""
    s = D.settings("strong", tones=tones, cracks=0)
    s["strokes"] *= strokes
    s["wobble"] *= wobble
    h, w = solid.shape
    spots = D.lattice(h, w, 9 * k, np.random.default_rng(seed + 7)) * 0.05               # uneven paint: gives the patches
    tone = np.clip(tone * (1 + spots[..., None]), 0, 1)
    color, body = D.finish(tone, solid, line, k, s, D.make_maps(h, w, k, s, seed), follow=False, seed=seed)
    return np.concatenate([color * body[..., None], body[..., None]], -1).astype(np.float32)


def hem(solid, width):
    """The border of a shape on its inner side, so many pixels wide."""
    return np.clip((0.8413 - M.blur(solid, width)) * width * 1.2 + 0.5, 0, 1)


def over(low, high):
    return high + low * (1 - high[..., 3:])


def shrink(a, n=SS):
    h, w = a.shape[0] // n, a.shape[1] // n
    return a[:h * n, :w * n].reshape(h, n, w, n, -1).mean((1, 3))


def picture(a):
    """Premultiplied floats -> an RGBA picture."""
    flat = np.where(a[..., 3:] > 1e-4, a[..., :3] / np.maximum(a[..., 3:], 1e-4), 0)
    return Image.fromarray((np.clip(np.concatenate([flat, a[..., 3:]], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ flag ---
def flag(w, h, tip, foot, near, far, length, ink, phase=0.0, old=False, pole=True, seed=5, wave=0.1, thick=None):
    """w x h pixels, premultiplied. The cloth flies to the right. tip, foot: ends of the pole; near, far: where the cloth is
    tied to it, as distance from the tip; length of the cloth; ink: width of the outline; phase: 0..1 of the wave;
    thick: width of the wood."""
    k = ink * SS / 2.3
    W, H = w * SS, h * SS
    tip, foot = (np.array(p, float) * SS for p in (tip, foot))
    way = (foot - tip) / np.hypot(*(foot - tip))
    a, b, length = tip + way * near * SS, tip + way * far * SS, length * SS
    high = (far - near) * SS
    at = lambda t, v: a + (b - a) * v + np.array([length * t, high * (0.10 * t + 0.10 * t * (0.5 - v))])
    if old:
        end = [(0.97, 0.03, 1), (0.90, 0.17, 1), (0.94, 0.25, 1), (0.74, 0.44, 1), (0.79, 0.52, 1), (0.70, 0.6, 1), (0.86, 0.78, 1), (0.82, 0.86, 1), (0.9, 1, 1)]
    else:
        end = [(1, -0.02, 1), (0.72, 0.5, 1), (1, 1.02, 1)]
    to = lambda t, v, *corner: (*at(t, v), *corner)
    top, low = curve([to(0, 0), to(0.33, -0.02), to(0.66, 0.01), to(*end[0][:2])]), curve([to(*end[-1][:2]), to(0.6, 0.99), to(0.3, 1.02), to(0, 1)])
    solid = area(H, W, np.concatenate([top, np.array([to(*p[:2]) for p in end[1:-1]]), low]))
    if old:
        hole = at(0.52, 0.72)
        r = high * 0.085
        solid *= 1 - area(H, W, [hole + r * np.array([np.cos(q) * 1.3, np.sin(q)]) * f for q, f in zip(np.linspace(0, 2 * np.pi, 9)[:-1], (1.5, .8, .7, .9, 1.4, 1.0, .75, .9))])

    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    pole_x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
    t = np.clip((x - pole_x) / length, 0, 1.1)
    v = (y - a[1] - high * 0.1 * t) / high
    main, trim = (OLD_BLUE, OLD_GOLD) if old else (BLUE, GOLD)
    tone = np.broadcast_to(main, (H, W, 3)) * (1.1 - 0.22 * np.clip(v, 0, 1))[..., None]
    turn = 2 * np.pi * (1.05 * t + 0.10 * v - phase)
    tone = mix(tone, trim, hem(solid, high * 0.035 + 1.0 * k) * np.clip((t - 0.03) * 60, 0, 1))
    tone = tone * (1 + 0.27 * np.tanh(2.4 * np.cos(turn)) * np.clip(t * 3.5, 0.15, 1) - 0.28 * np.clip(1 - t * 9, 0, 1))[..., None]
    drawn = paint(solid, tone, np.zeros((H, W), np.float32), k, seed, tones=9, strokes=0.6)
    lift = wave * length * np.clip(t, 0, 1) ** 0.8 * np.sin(2 * np.pi * (1.05 * t - phase))  # 0 at the pole, the same after a whole turn
    drawn = D.warp(drawn, -lift.astype(np.float32), np.zeros_like(x))
    if pole:
        drawn = over(drawn, draw_pole(H, W, tip, foot, way, (near * SS, far * SS), (thick * SS if thick else 3.6 * k), k, seed, WOOD * [0.72, 0.78, 0.86] if old else WOOD))
    return shrink(drawn)


def draw_pole(H, W, tip, foot, way, ties, thick, k, seed, wood=WOOD):
    side = np.array([-way[1], way[0]])
    at = lambda s, d=0: tip + way * s + side * d
    solid = stroke(H, W, [at(thick * 1.2), foot], thick)
    tone = np.broadcast_to(wood, (H, W, 3)).copy()
    tone = mix(tone, wood * 1.35, stroke(H, W, [at(thick * 1.5, thick * 0.22), foot + side * thick * 0.22], thick * 0.3))
    for s in ties:
        knot = stroke(H, W, [at(s, -thick * 0.55), at(s, thick * 0.55)], thick * 0.5)
        solid, tone = np.maximum(solid, knot), mix(tone, wood * 0.62, knot)
    blade = area(H, W, [at(-thick * 2.2), at(-thick * 0.4, thick * 1.05), at(thick * 1.1, thick * 0.45), at(thick * 1.1, -thick * 0.45), at(-thick * 0.4, -thick * 1.05)])
    solid, tone = np.maximum(solid, blade), mix(tone, STEEL, blade)
    tone = mix(tone, STEEL * 0.68, blade * area(H, W, [at(-thick * 2.2), at(thick * 1.1), at(thick * 1.1, -thick), at(-thick * 0.4, -thick * 1.1)]))
    return paint(solid, tone, np.zeros((H, W), np.float32), k * 0.8, seed + 1, tones=6, strokes=0)


# ------------------------------------------------------------------ background ---
def erase(art):
    """The old art without its flags: sky and woods grow over their places."""
    a = np.asarray(art).astype(np.float32) / 255
    gone = np.maximum.reduce([area(*a.shape[:2], f["gone"]) for f in MENU]) > 0
    a = M.fill_from(a, ~gone, 90)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def place(f, scale, pole=True):
    """A flag of the background, scale: pixels for one of the old art. Returns it and its left top corner, in such pixels."""
    x0, y0 = int(min(f["tip"][0], f["foot"][0])) - 8, int(f["tip"][1]) - 12
    w, h = int(f["tip"][0] + f["length"] * 1.15) + 6 - x0, int(max(f["foot"][1], f["tip"][1] + f["far"] * 1.5)) + 8 - y0
    at = lambda p: ((p[0] - x0) * scale, (p[1] - y0) * scale)
    a = flag(w * scale, h * scale, at(f["tip"]), at(f["foot"]), f["near"] * scale, f["far"] * scale, f["length"] * scale, f["ink"] * scale / 2,
             f["phase"], f.get("old", False), pole, 11 + x0, 0.07, f["thick"] * scale / 2)
    return a, x0 * scale, y0 * scale


def stamp(art, scale, origin=(0, 0)):
    """The new flags on the drawn background, origin: its left top corner in the old art."""
    out = np.asarray(art).astype(np.float32) / 255
    for f in MENU:
        a, x, y = place(f, scale)
        x, y = x - origin[0] * scale, y - origin[1] * scale
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + a.shape[1], out.shape[1]), min(y + a.shape[0], out.shape[0])
        if x1 > x0 and y1 > y0:
            b = a[y0 - y:y1 - y, x0 - x:x1 - x]
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - b[..., 3:]) + b[..., :3]
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
