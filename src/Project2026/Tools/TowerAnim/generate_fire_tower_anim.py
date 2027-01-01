"""
Builds the fire tower animation sheets from the static tower sprites.

    python Tools/TowerAnim/generate_fire_tower_anim.py [preview_dir]

For every source sprite (128x256) writes next to it:
    <name>_Anim.png        8x3 grid of 160x288 frames
    <name>_Anim.png.meta   sliced as 21 sprites, pivot on the old sprite centre
and Tools/TowerAnim/fire_tower_anim_manifest.json (guid + sprite ids per phase, used to fill the tower configs).
With preview_dir also writes a contact sheet and a GIF per tower.

Frames, in sheet order: Idle x6, Windup x4, Shot x3, Recharge x8.
Ids and guids are derived from names, so a re-run keeps every reference valid.

Tools/Repaint makes the sprites k times larger. Crystals, lava and windows are still looked for in the first drawing (kept
in Tools/Repaint/source) and then laid over the picture of today, see Drawing. All numbers below are in the pixels of the
128x256 sprite and the 160x288 frame.
"""
import hashlib
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Towers", "FireTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fire_tower_anim_manifest.json")

SW, SH = 128, 256            # source sprite
FW, FH = 160, 288            # frame: room for the burst and the stretch
OX, OY = 16, 32              # source position inside a frame
COLS = 8
BASE_Y = 228                 # squash / stretch anchor (tower foot), source px

PHASES = (("Idle", 6), ("Windup", 4), ("Shot", 3), ("Recharge", 8))

# crystal search box (x0, y0, x1, y1) in source px. inked: the painted crystal has an outline without gaps
TOWERS = {
    "FireTowerLvl1": dict(box=(40, 18, 86, 92), inked=True),
    "FireTowerLvl2": dict(box=(40, 18, 86, 92), inked=True),
    "FireTowerLvl2.1": dict(box=(34, 12, 92, 92)),
}

LAVA_COLD = np.array([0.50, 0.36, 0.38])
CRYSTAL_COLD = np.array([0.56, 0.52, 0.66])
WHITE_HOT = np.array([1.0, 0.97, 0.72])
GLOW = np.array([1.0, 0.55, 0.12])
INK = (28, 35, 56)           # outline of the interface and of the effects, see Tools/Repaint
FLASH = ((1, (255, 122, 24)), (0.8, (255, 204, 62)), (0.5, (255, 250, 224)))    # share of the radius, colour
EMBER = ((222, 92, 24), (255, 204, 62))
SINGED = (132, 46, 18)       # edge of the sparks
SMOKE = ((124, 117, 136), (160, 152, 170), (201, 194, 206))                     # shade, body, light


REPAINT = os.path.join(ROOT, "Tools", "Repaint")


# ---------------------------------------------------------------- helpers

def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def blur(a, radius):
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L")
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def dilate(mask, size=3):
    img = Image.fromarray(mask.astype(np.uint8) * 255, "L")
    return np.asarray(img.filter(ImageFilter.MaxFilter(size))) > 127


def components(mask):
    """8-connected labels, 0 = background."""
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    sizes = [0]
    for y0, x0 in zip(*np.nonzero(mask)):
        if labels[y0, x0]:
            continue
        label = len(sizes)
        stack = [(y0, x0)]
        labels[y0, x0] = label
        count = 0
        while stack:
            y, x = stack.pop()
            count += 1
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not labels[ny, nx]:
                        labels[ny, nx] = label
                        stack.append((ny, nx))
        sizes.append(count)
    return labels, sizes


def fill_holes(mask):
    h, w = mask.shape
    padded = np.zeros((h + 2, w + 2), dtype=bool)
    padded[1:-1, 1:-1] = mask
    labels, _ = components(~padded)
    return ~(labels == labels[0, 0])[1:-1, 1:-1]


def over(top, bottom):
    """Premultiplied 'over'."""
    return top + bottom * (1.0 - top[..., 3:4])


def premul(rgb, alpha):
    return np.dstack([rgb * alpha[..., None], alpha]).astype(np.float32)


def to_image(pm):
    a = pm[..., 3:4]
    rgb = np.where(a > 1e-4, pm[..., :3] / np.maximum(a, 1e-4), 0.0)
    out = np.dstack([rgb, a[..., 0]])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def scale_about(pm, sx, sy, ax, ay):
    """Scale a premultiplied layer around (ax, ay)."""
    if abs(sx - 1) < 1e-4 and abs(sy - 1) < 1e-4:
        return pm
    h, w = pm.shape[:2]
    img = Image.fromarray((np.clip(pm, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    img = img.transform((w, h), Image.AFFINE,
                        (1 / sx, 0, ax - ax / sx, 0, 1 / sy, ay - ay / sy), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def ribbon(points, half):
    """Outline of a line through the points, `half` wide to both sides; half may differ from point to point."""
    p = np.asarray(points, dtype=np.float64)
    along = np.gradient(p, axis=0)
    side = np.stack([-along[:, 1], along[:, 0]], 1) / np.maximum(np.hypot(*along.T), 1e-6)[:, None]
    half = np.broadcast_to(half, len(p))[:, None]
    return np.concatenate([p + side * half, (p - side * half)[::-1]])


def stroke(points, half):
    """Outline of one stroke of a brush along the points: `half` wide to both sides at the first one, a tip at the last."""
    return ribbon(points, half * np.linspace(1, 0, len(points)) ** 0.75)


def pressure(rng, count, thin=0.18):
    """Width of a stroke of a brush from end to end: thin at both, full in between and never even."""
    t = np.linspace(0, 1, count)
    full = np.sin(np.pi * t ** rng.uniform(0.7, 1.3)) ** 0.6
    return (thin + (1 - thin) * full) * (1 + 0.16 * np.sin(t * rng.uniform(6, 10) + rng.uniform(0, 6)))


def hoop(x, y, radius, half, seed, strokes=4, overlap=0.36, stray=1.8):
    """A circle drawn with a few strokes of a brush, as polygons. Each runs `overlap` (radians) past the start of the next one
    and ends up to `stray` closer to the centre; nothing lies outside the radius."""
    rng = np.random.RandomState(seed)
    lengths = rng.uniform(0.7, 1.3, strokes)
    lengths *= 2 * math.pi / lengths.sum()
    start, out = rng.uniform(0, 2 * math.pi), []
    for length in lengths:
        t = np.linspace(0, 1, 48)
        a = start - overlap / 2 + (length + overlap) * t
        wide = half * pressure(rng, len(t))
        r = radius - wide * 1.16 - stray * (0.9 * t ** 3 + 0.2 * (1 - t) ** 4) \
            - 0.35 * (1 + np.sin(t * rng.uniform(5, 8) + rng.uniform(0, 6)))
        out.append(ribbon(np.stack([x + np.cos(a) * r, y + np.sin(a) * r], 1), wide))
        start += length
    return out


def soften(points, cut=0.9):
    """The same shape with the needles taken off its corners; cut: how far from a corner that starts."""
    p = np.asarray(points, dtype=np.float64)
    for _ in range(2):
        ahead = np.roll(p, -1, 0) - p
        part = np.minimum(0.3, cut / np.maximum(np.hypot(*ahead.T), 1e-6))[:, None]
        p = np.stack([p + ahead * part, p + ahead * (1 - part)], 1).reshape(-1, 2)
    return p


def flare(x, y, radius, valley, seed, rays=9, turn=None, short=1.0):
    """Star of a flash, no ray as long as the next one. radius: of the longest ray, valley: between two rays as a share of it,
    short: length of every second ray. The same seed gives the same star in any size, so several tones fit into each other."""
    rng = np.random.RandomState(seed)
    start = rng.uniform(0, 2 * math.pi)
    a = (np.arange(rays) + rng.uniform(-0.15, 0.15, rays)) * 2 * math.pi / rays + (start if turn is None else turn)
    reach, dent = rng.uniform(0.72, 1, rays) * np.where(np.arange(rays) % 2, short, 1), rng.uniform(0.9, 1.1, rays) * valley
    between = (a + np.roll(a, -1) + np.where(np.arange(rays) == rays - 1, 2 * math.pi, 0)) / 2
    angles, r = np.stack([a, between], 1).ravel(), np.stack([reach / reach.max(), dent], 1).ravel() * radius
    return soften(np.stack([x + np.cos(angles) * r, y + np.sin(angles) * r], 1), min(0.9, 0.08 * radius))


def shard(x, y, angle, length, half):
    """Splinter that flies in the direction of the angle: a long sharp tail, widest past the middle."""
    along = np.array([math.cos(angle), math.sin(angle)])
    across = np.array([-along[1], along[0]])
    return soften([np.array([x, y]) + along * length * far + across * half * side
                   for far, side in ((-0.55, 0), (0.1, 1), (0.45, 0), (0.1, -1))], 0.6)


class Brush:
    """Draws on the enlarged picture of a Painter, later shapes cover earlier ones."""

    def __init__(self, image, s):
        self.draw, self.s = ImageDraw.Draw(image), s

    def polygon(self, points, color):
        self.draw.polygon([(x * self.s, y * self.s) for x, y in points], fill=(*color, 255))

    def disc(self, x, y, r, color):
        s = self.s
        self.draw.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(*color, 255))

    def outline(self, points, half, color=INK):
        """A line around a closed shape, about `half` to both sides, that swells and thins. Comes before the shape itself."""
        p = np.vstack([points, points[:1]])
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        at = np.linspace(0, run[-1], max(int(run[-1] / 0.5), 8), endpoint=False)
        wide = half * (1 + 0.25 * np.sin(2 * math.pi * max(round(run[-1] / 22), 1) * at / run[-1] + p[0, 0]))
        for x, y, r in zip(np.interp(at, run, p[:, 0]), np.interp(at, run, p[:, 1]), wide):
            self.disc(x, y, r, color)

    def wipe(self, points):
        """Takes away what this layer has there."""
        self.draw.polygon([(x * self.s, y * self.s) for x, y in points], fill=(0, 0, 0, 0))


class Painter:
    """Flat cartoon shapes. Coordinates are those of a 160x288 frame; k: how many times larger the frame really is, ss:
    supersampling."""

    def __init__(self, k=1, ss=4, size=(FW, FH)):
        self.k, self.SS = k, ss
        self.out = np.zeros((size[1] * k, size[0] * k, 4), dtype=np.float32)

    def picture(self, alpha, draw_fn):
        """Many shapes as one layer: draw_fn(brush)."""
        h, w = self.out.shape[:2]
        img = Image.new("RGBA", (w * self.SS, h * self.SS))
        draw_fn(Brush(img, self.SS * self.k))
        layer = np.asarray(img.convert("RGBa").resize((w, h), Image.BOX), dtype=np.float32) / 255.0
        self.out = over(layer * alpha, self.out)

    def flash(self, x, y, radius, tones, seed, valley=0.46, ink=INK, **star):
        """Star with an outline, if there is ink. tones: (share of the radius, colour) from the outside in."""
        def draw(brush):
            shapes = [(flare(x, y, radius * share, valley, seed, **star), color) for share, color in tones]
            if ink:
                brush.outline(shapes[0][0], 1.0, ink)
            for points, color in shapes:
                brush.polygon(points, color)
        self.picture(1, draw)

    def loop(self, x, y, radius, half, color, shade, seed, alpha=1.0, **strokes):
        """Ring of a few strokes of a brush that lie over each other, darker along the inner side."""
        def draw(brush):
            for dark, light in zip(*(hoop(x, y, radius - inner, half, seed, **strokes) for inner in (0.6 + 0.4 * half, 0))):
                brush.polygon(dark, shade)
                brush.polygon(light, color)
        self.picture(alpha, draw)

    def shards(self, places, tones, ink=INK, edge=0.75):
        """Splinters with an outline. places: x, y, angle, length, half width; tones: rim, core."""
        def draw(brush):
            for x, y, angle, length, half in places:
                points = shard(x, y, angle, length, half)
                brush.outline(points, edge, ink)
                brush.polygon(points, tones[0])
                brush.polygon(shard(x + 0.06 * length * math.cos(angle), y + 0.06 * length * math.sin(angle) - 0.1 * half,
                                    angle, length * 0.62, half * 0.6), tones[1])
        self.picture(1, draw)

    def puffs(self, places, tones, seed, bite=0.5, alpha=1.0, ink=INK):
        """Smoke that curls, like the dust of the game: every puff has a bite taken out of it. places: x, y, radius; tones:
        shade, body, light; bite: a share of the radius, the smoke thins out as it grows; 0: a plain round cloud."""
        ss, s = self.SS, self.k * self.SS
        h, w = self.out.shape[:2]
        x0, y0 = (max(int((min(p[n] - 1.4 * p[2] for p in places) - 3) * self.k), 0) for n in (0, 1))
        x1, y1 = (min(int((max(p[n] + 1.4 * p[2] for p in places) + 3) * self.k), limit) for n, limit in ((0, w), (1, h)))
        layers = [Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss)) for _ in range(2)]
        smoke, bites = (ImageDraw.Draw(layer) for layer in layers)

        def disc(draw, x, y, r):
            draw.ellipse([x * s - x0 * ss - r * s, y * s - y0 * ss - r * s, x * s - x0 * ss + r * s, y * s - y0 * ss + r * s], fill=255)

        for n, (x, y, r) in enumerate(places):
            rng = np.random.RandomState(100 * seed + n)
            side, way = rng.uniform(0, 2 * math.pi), rng.choice((-1, 1))
            curl = ((smoke, side + way * 1.15, 0.92, 0.4), (bites, side - way * 0.12, 0.88, bite)) if bite else ()
            for draw, angle, far, size in ((smoke, side + math.pi, 0.1, 0.92), *curl):
                disc(draw, x + math.cos(angle) * far * r, y + math.sin(angle) * far * r * 0.9, size * r)
        size = sum(p[2] for p in places) / len(places) * s
        mask = (np.asarray(layers[0]) > 127) & (np.asarray(layers[1]) < 128)
        mask = blur(mask.astype(np.float32), 0.16 * size) > 0.5                          # soft necks between the puffs
        rgb = np.broadcast_to(np.array(ink, dtype=np.float32), (*mask.shape, 3)).copy()
        rgb[mask] = tones[2]
        for share, tone in ((0.34, tones[1]), (0.15, tones[0])):                         # light from the top left
            step = max(int(share * size), 1)
            rgb[mask & ~np.roll(mask, (-step, -step // 2), (0, 1))] = tone
        cov = mask | (blur(mask.astype(np.float32), 1.25 * s / 1.175) > 0.12)
        layer = premul(rgb / 255, cov.astype(np.float32))
        layer = layer.reshape(y1 - y0, ss, x1 - x0, ss, 4).mean((1, 3)) * alpha
        self.out[y0:y1, x0:x1] = over(layer, self.out[y0:y1, x0:x1])


def rgba_of(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0


def first_drawing(path):
    """RGBA 0..1 of a sprite as it was before Tools/Repaint. Windows, crystals and flames are found by their colours, and
    those are certain only there."""
    path = os.path.relpath(path, ROOT)
    kept = os.path.join(REPAINT, "source", os.path.relpath(path, os.path.join("Assets", "Sources")) if path.startswith("Assets") else path)
    return rgba_of(kept if os.path.exists(kept) else os.path.join(ROOT, path))


class Drawing:
    """A tower sprite. first: RGBA of the first drawing, 128x256; rgb, alpha: the picture of today, k times larger.
    today=False: work with the first drawing itself."""

    def __init__(self, path, today=True):
        self.first = first_drawing(path)
        now = rgba_of(path) if today else self.first
        k = self.k = now.shape[0] // SH
        assert self.first.shape[:2] == (SH, SW) and now.shape[:2] == (SH * k, SW * k), now.shape
        self.rgb, self.alpha, self.still = now[..., :3], now[..., 3], None
        if k > 1:
            if REPAINT not in sys.path:
                sys.path.insert(0, REPAINT)
            import repaint
            roots, sprites = repaint.manifest()
            name = os.path.splitext(os.path.basename(path))[0]
            self.still = repaint.Still(name, sprites[name], roots)

    def lay(self, mask, bent=True):
        """A mask found in the first drawing as it lies on the picture of today. The lines of a painted sprite wander
        (Tools/Repaint/drawn.py) and the mask wanders with them, except for sparks in the air: they are not bent."""
        if self.k == 1:
            return mask
        out = self.still.bend(mask) if bent else np.repeat(np.repeat(mask, self.k, 0), self.k, 1)
        return out > 0.5 if mask.dtype == bool else out.astype(np.float32)

    # A mask from the first drawing takes one pixel of the ground around a thing along, and the outline of a painted sprite
    # is thicker than that. The ink shows where the thing really ends.

    def inside_ink(self, mask, reach=6):
        """Without what can be reached from outside the mask without crossing ink, up to `reach` pixels deep."""
        if self.k == 1:
            return mask
        free, out = ~self.ink(), ~mask
        for _ in range(reach * self.k):
            out |= dilate(out) & free
        return mask & ~out

    def with_ink(self, mask):
        """With the outline around it."""
        return mask if self.k == 1 else mask | dilate(mask, 4 * self.k + 1) & self.ink()

    def ink(self):
        return (self.rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32) < 0.2) & (self.alpha > 0.5)


def rows(k):
    """Column with the row of every pixel in first drawing pixels, for a picture k times larger."""
    return ((np.arange(SH * k, dtype=np.float32) + 0.5) / k - 0.5)[:, None]


# ---------------------------------------------------------------- tower analysis

class Tower:
    def __init__(self, name, box, inked=False, today=True):
        self.name = name
        art = Drawing(os.path.join(SRC_DIR, name + ".png"), today)
        self.k = art.k
        rgb, alpha = art.first[..., :3], art.first[..., 3]

        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        v = rgb.max(axis=2)
        s = np.where(v > 0, (v - rgb.min(axis=2)) / np.maximum(v, 1e-5), 0)
        # fire hues: red is the top channel, blue the bottom one, green anywhere between
        fire_hue = (r >= g) & (g >= b * 0.9)
        hot = (fire_hue * smooth((s - 0.5) / 0.2) * smooth((v - 0.5) / 0.25)
               * smooth((r - b - 0.25) / 0.2) * (alpha > 0.6)).astype(np.float32)

        hot_bin = hot > 0.5
        x0, y0, x1, y1 = box
        in_box = np.zeros_like(hot_bin)
        in_box[y0:y1, x0:x1] = True

        # crystal: biggest hot blob in the box, holes (dark facets) filled, plus its outline
        labels, sizes = components(dilate(hot_bin & in_box))
        crystal = fill_holes(labels == int(np.argmax(sizes[1:]) + 1))
        crystal = dilate(crystal) & in_box & (alpha > 0.3)
        # a crystal that runs into the lava under it has no lower edge of its own: fade the layer out there
        self.crystal_fade = np.clip((y1 - rows(self.k)) / 8.0, 0, 1)
        ys, xs = np.nonzero(crystal)
        self.c_top, self.c_bottom = ys.min(), ys.max()
        self.c_cx = float(xs.mean())
        self.c_cy = float(ys.mean())

        # sparks hanging in the air: small hot blobs with mostly nothing around them
        labels, sizes = components(hot_bin & ~crystal)
        self.sparks = []
        air = np.zeros_like(hot_bin)
        for label in range(1, len(sizes)):
            if sizes[label] > 30:
                continue
            blob = labels == label
            ring = dilate(blob, 7) & ~dilate(blob, 3)
            if alpha[ring].mean() < 0.45:
                air |= dilate(blob, 3)
                self.sparks.append(art.lay(dilate(blob, 3), bent=False))

        lava = hot * ~crystal * ~air
        ly = np.nonzero(lava.max(axis=1) > 0.3)[0]
        self.lava_top, self.lava_bottom = ly.min(), ly.max()

        # from here on everything is as large as the picture of today
        self.rgb, self.alpha = art.rgb, art.alpha
        self.lum = self.rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
        self.air, self.lava = art.lay(air, bent=False), art.lay(lava)
        self.crystal = art.inside_ink(art.lay(crystal)) if inked else art.lay(crystal)
        self.crystal_w = self.crystal * smooth((self.lum - 0.12) / 0.2)   # keeps the dark outline dark
        self.crystal = art.with_ink(self.crystal) & ~self.air
        self.base_field = blur(np.maximum(self.lava, self.crystal_w), 5 * self.k)

    # ---- one frame --------------------------------------------------------

    def frame(self, lava=1.0, crystal=1.0, front=None, crystal_scale=(1.0, 1.0), body_scale=(1.0, 1.0),
              halo=0.0, sparks=1.0, twinkle=None, paint_under=None, paint_over=None):
        """
        lava / crystal: heat, 0 = cold stone, 1 = as drawn, up to 2 = white hot.
        front: 0..1, the lava heats up from the foot to the rim as it grows (overrides lava when set).
        """
        k = self.k
        inside = np.s_[OY * k:(OY + SH) * k, OX * k:(OX + SW) * k]
        height = np.clip((self.lava_bottom - rows(k)) / max(self.lava_bottom - self.lava_top, 1), 0, 1)
        if front is None:
            lava_level = np.full(self.lum.shape, lava, dtype=np.float32)
        else:
            lava_level = 0.08 + 0.92 * smooth((front * 1.3 - height) / 0.3) * np.ones((1, SW * k), dtype=np.float32)

        rgb = self.rgb.copy()
        rgb = self._heat(rgb, self.lava, lava_level, LAVA_COLD)
        body_rgb = self._ambient(rgb, np.maximum(self.lava * lava_level, self.crystal_w * crystal))

        # body without air sparks and without the crystal's own heat (the crystal is a separate layer)
        body_alpha = self.alpha * ~self.air
        body = np.zeros((FH * k, FW * k, 4), dtype=np.float32)
        crystal_rgb = self._heat(body_rgb.copy(), self.crystal_w, np.full(self.lum.shape, min(crystal, 1.0)), CRYSTAL_COLD)
        body[inside] = premul(crystal_rgb, body_alpha)

        # air sparks
        for i, blob in enumerate(self.sparks):
            shine = sparks * (twinkle(i) if twinkle else 1.0)
            layer = np.zeros_like(body)
            layer[inside] = premul(self.rgb, self.alpha * blob * np.clip(shine, 0, 1))
            body = over(layer, body)

        cx, cy = OX + self.c_cx, OY + self.c_cy

        if halo > 0:
            glow = np.zeros(body.shape[:2], dtype=np.float32)
            glow[inside] = self.crystal
            glow = np.clip(blur(glow, 7 * k) * 1.6, 0, 1) * halo
            body = over(premul(np.broadcast_to(GLOW, (*glow.shape, 3)), glow * 0.8), body)

        if paint_under:
            p = Painter(k)
            paint_under(p, cx, cy)
            body = over(p.out, body)

        # crystal layer, scaled around its lower tip so it always covers the drawn one
        c_rgb = self._heat(body_rgb.copy(), self.crystal_w, np.full(self.lum.shape, crystal), CRYSTAL_COLD)
        layer = np.zeros_like(body)
        layer[inside] = premul(c_rgb, self.alpha * self.crystal * self.crystal_fade)
        layer = scale_about(layer, crystal_scale[0], crystal_scale[1], cx * k, (OY + self.c_bottom) * k)
        body = over(layer, body)

        body = scale_about(body, body_scale[0], body_scale[1], (OX + SW / 2) * k, (OY + BASE_Y) * k)

        if paint_over:
            p = Painter(k)
            paint_over(p, cx, cy - (body_scale[1] - 1) * (BASE_Y - self.c_cy))
            body = over(p.out, body)

        return to_image(np.clip(body, 0, 1))

    def _heat(self, rgb, weight, level, cold_tint):
        lum = self.lum[..., None]
        level = level[..., None]
        cold = lum * cold_tint * 0.75 + 0.02
        hot = rgb + (WHITE_HOT - rgb) * 0.8
        out = np.where(level < 1.0,
                       cold + (rgb - cold) * np.clip(level, 0, 1),
                       rgb + (hot - rgb) * np.clip(level - 1.0, 0, 1))
        w = weight[..., None]
        return rgb + (out - rgb) * w

    def _ambient(self, rgb, heat):
        """The stone around the lava is drawn warm; cool it or warm it with the heat."""
        delta = np.clip(blur(heat / 2.0, 5 * self.k) * 2.0 - self.base_field, -0.16, 0.6)[..., None]
        return np.clip(rgb + delta * np.array([0.60, 0.26, 0.02]) * 0.9, 0, 1)

    # ---- the clips --------------------------------------------------------

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        s = math.sin(t)
        return self.frame(
            lava=1 + 0.12 * s,
            crystal=1 + 0.16 * math.sin(t - 0.9),
            crystal_scale=(1.0, 1.0 + 0.025 * (1 - math.cos(t))),
            halo=0.22 + 0.14 * s,
            twinkle=lambda k: 0.55 + 0.45 * math.sin(t + k * 2.4))

    def windup(self, i, n):
        q = (i + 1) / n

        def gather(p, cx, cy):                        # sparks fly to the crystal
            places = []
            for k in range(6):
                a = k * math.pi / 3 + q * 1.2
                r = 16 + 26 * (1 - q)
                places.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.9, a + math.pi, 6.5 + 2 * q, 1.5 + 0.8 * q))
            p.shards(places, EMBER, SINGED)

        return self.frame(
            lava=1 + 0.45 * q,
            crystal=1 + 0.85 * q,
            crystal_scale=(1 + 0.10 * q, 1 + 0.14 * q),
            body_scale=(1 + 0.045 * q, 1 - 0.065 * q),
            halo=0.35 + 0.65 * q,
            paint_over=gather)

    def shot(self, i, n):
        def sparks(p, cx, cy, far, length, half):
            p.shards([(cx + math.cos(a) * r, cy + math.sin(a) * r + (far - 41) * 0.3, a, length * size, half * size) for a, r, size in
                      ((k * math.pi / 4 + 0.4 + 0.12 * math.sin(k * 2.6), far + 2 * math.sin(k * 4.1), 1 + 0.2 * math.sin(k * 1.9))
                       for k in range(8))], EMBER)

        if i == 0:
            def burst(p, cx, cy):
                p.flash(cx, cy, 38, FLASH, seed=4)
            return self.frame(lava=1.5, crystal=1.9, crystal_scale=(1.12, 1.2),
                              body_scale=(0.95, 1.08), halo=1.0, paint_over=burst)
        if i == 1:
            def ring(p, cx, cy):
                p.loop(cx, cy, 36, 4.2, (255, 158, 44), (196, 74, 22), seed=11, strokes=3, overlap=-0.05, stray=4)
                sparks(p, cx, cy, 42, 9, 2.4)
            return self.frame(lava=0.75, crystal=0.45, body_scale=(1.025, 0.965), sparks=0.4, paint_over=ring)

        def fade(p, cx, cy):
            p.loop(cx, cy, 41, 1.9, (255, 170, 70), (196, 84, 30), seed=5, alpha=0.75, strokes=5, overlap=-0.55)
            sparks(p, cx, cy, 49, 6, 1.6)
            self._smoke(p, cx, 0)
        return self.frame(lava=0.3, crystal=0.08, sparks=0.0, paint_over=fade)

    def recharge(self, i, n):
        p01 = i / (n - 1)
        crystal = smooth((p01 - 0.35) / 0.65)

        def smoke(p, cx, cy):
            self._smoke(p, cx, i + 1)

        return self.frame(front=p01, crystal=crystal, sparks=crystal,
                          halo=0.22 * crystal,
                          paint_over=smoke if i < 4 else None)

    def _smoke(self, p, cx, step):
        """Grey puffs leaving the dead crystal, 5 steps."""
        size, apart, bite = ((0.72, 0.6, 0), (0.95, 0.8, 0), (1, 1, 0.3), (0.85, 1.3, 0.5), (0.55, 1.5, 0.56))[step]
        p.puffs([(cx + dx * apart + math.sin(step * 0.9 + dx) * 2, OY + self.c_top + dy * apart - step * 5, r * size)
                 for dx, dy, r in ((-5, 0, 7.5), (6, -5, 8.5), (-2, -12, 6.5))], SMOKE, seed=3, bite=bite)

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        return [(phase, i, clips[phase](i, n)) for phase, n in PHASES for i in range(n)]


# ---------------------------------------------------------------- Unity meta

def stable_guid(name):
    return hashlib.md5(("Project2026/TowerAnim/" + name).encode()).hexdigest()


def stable_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:15], 16) + 1000   # positive, fits in int64


def write_meta(source_meta, sheet_path, sprites, sheet_h, k=1):
    """k: how many times larger than 160x288 a frame is. sheet_h is the real height of the sheet."""
    with open(source_meta, encoding="utf-8") as f:
        text = f.read()
    # windows show the still sprite as an icon and it has mipmaps (Tools/Repaint/unity_meta.py); with them a sheet would
    # take four times the memory
    for field, value in (("enableMipMap", 0), ("ignoreMipmapLimit", 0), ("filterMode", 1), ("mipBias", 0)):
        text = re.sub(rf"^( *{field}: ).*$", rf"\g<1>{value}", text, flags=re.M)
    side = max(COLS * FW * k, sheet_h)
    limit = 2048
    while limit < side:
        limit *= 2
    text = re.sub(r"^( *maxTextureSize: )(\d+)$", lambda m: m.group(1) + str(max(limit, int(m.group(2)))), text, flags=re.M)

    def cut(text, start, end, replacement):
        a = text.index(start)
        b = text.index(end, a)
        return text[:a] + replacement + text[b:]

    name = os.path.basename(sheet_path)
    table = "  internalIDToNameTable:\n" + "".join(
        f"  - first:\n      213: {sid}\n    second: {sname}\n" for sname, sid, _ in sprites)
    text = cut(text, "  internalIDToNameTable:", "  externalObjects:", table)
    text = cut(text, "guid: ", "\n", "guid: " + stable_guid(name))
    text = text.replace("  spriteMode: 1\n", "  spriteMode: 2\n")
    assert "  spriteMode: 2\n" in text

    pivot_x = (OX + SW / 2) / FW
    pivot_y = (FH - (OY + SH / 2)) / FH
    sheet = "  spriteSheet:\n    serializedVersion: 2\n    sprites:\n"
    for sname, sid, (col, row) in sprites:
        sheet += (
            "    - serializedVersion: 2\n"
            f"      name: {sname}\n"
            "      rect:\n"
            "        serializedVersion: 2\n"
            f"        x: {col * FW * k}\n"
            f"        y: {sheet_h - (row + 1) * FH * k}\n"
            f"        width: {FW * k}\n"
            f"        height: {FH * k}\n"
            "      alignment: 9\n"
            f"      pivot: {{x: {pivot_x:.6g}, y: {pivot_y:.6g}}}\n"
            "      border: {x: 0, y: 0, z: 0, w: 0}\n"
            "      customData: \n"
            "      outline: []\n"
            "      physicsShape: []\n"
            "      tessellationDetail: -1\n"
            "      bones: []\n"
            f"      spriteID: {hashlib.md5(sname.encode()).hexdigest()}\n"
            f"      internalID: {sid}\n"
            "      vertices: []\n"
            "      indices: \n"
            "      edges: []\n"
            "      weights: []\n")
    sheet += (
        "    outline: []\n"
        "    customData: \n"
        "    physicsShape: []\n"
        "    bones: []\n"
        f"    spriteID: {hashlib.md5(name.encode()).hexdigest()}\n"
        "    internalID: 0\n"
        "    vertices: []\n"
        "    indices: \n"
        "    edges: []\n"
        "    weights: []\n"
        "    secondaryTextures: []\n"
        "    spriteCustomMetadata:\n"
        "      entries: []\n"
        "    nameFileIdTable:\n"
        + "".join(f"      {sname}: {sid}\n" for sname, sid, _ in sprites))
    text = cut(text, "  spriteSheet:", "  mipmapLimitGroupName:", sheet)

    with open(sheet_path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}

    for name, params in TOWERS.items():
        tower = Tower(name, **params)
        frames = tower.frames()
        fw, fh = FW * tower.k, FH * tower.k
        sheet = Image.new("RGBA", (COLS * fw, math.ceil(len(frames) / COLS) * fh), (0, 0, 0, 0))
        sprites = []
        entry = {"guid": stable_guid(name + "_Anim.png")}

        for index, (phase, i, image) in enumerate(frames):
            col, row = index % COLS, index // COLS
            sheet.paste(image, (col * fw, row * fh))
            sprite_name = f"{name}_{phase}_{i}"
            sprites.append((sprite_name, stable_id(sprite_name), (col, row)))
            entry.setdefault(phase, []).append(stable_id(sprite_name))

        sheet_path = os.path.join(SRC_DIR, name + "_Anim.png")
        sheet.save(sheet_path)
        write_meta(os.path.join(SRC_DIR, name + ".png.meta"), sheet_path, sprites, sheet.height, tower.k)
        manifest[name] = entry
        print(f"{name}: {len(frames)} frames -> {sheet_path}")

        if preview_dir:
            os.makedirs(preview_dir, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (92, 122, 72, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, name + "_contact.png"))

            # idle x2, then the attack cycle at roughly game timing (0.6 s windup, 1.4 s cooldown)
            timeline = [("Idle", 125)] * 12 + [("Windup", 150)] * 4 + [("Shot", 70)] * 3 + [("Recharge", 150)] * 8
            by_phase = {}
            for phase, i, image in frames:
                by_phase.setdefault(phase, []).append(image)
            counters, gif, durations = {}, [], []
            for phase, ms in timeline:
                k = counters.get(phase, 0)
                counters[phase] = k + 1
                canvas = Image.new("RGBA", (fw, fh), (92, 122, 72, 255))
                canvas.alpha_composite(by_phase[phase][k % len(by_phase[phase])])
                gif.append(canvas.convert("RGB").resize((FW * 2, FH * 2), Image.NEAREST))
                durations.append(ms)
            gif[0].save(os.path.join(preview_dir, name + ".gif"), save_all=True,
                        append_images=gif[1:], duration=durations, loop=0)

            debug = np.zeros((*tower.lum.shape, 3), dtype=np.float32)
            debug[..., 0] = tower.lava
            debug[..., 1] = tower.crystal
            debug[..., 2] = tower.air
            Image.fromarray((debug * 255).astype(np.uint8)).resize((SW * 3, SH * 3), Image.NEAREST).save(
                os.path.join(preview_dir, name + "_masks.png"))

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
