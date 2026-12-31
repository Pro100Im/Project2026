"""Makes a painted sprite look drawn by hand, like the paper and the buttons of the interface (Tools/UiBake/bake.html).

Lines wander and have knocked corners, the ink is thick and navy, soft shading becomes a few flat tones with hard
borders, short slanted strokes lie on top. Everything is worked out at compose scale, on top of the finished paint.

All lengths are in pack pixels. In an animation the wobble and the strokes belong to the body: they are made once, on the
key frame, and motion.py carries them to the other frames.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = np.array([0x1c, 0x23, 0x38], np.float32) / 255                  # the outline of every interface element

# wobble: how far a line wanders, step: length of its straight pieces, out / inside: how far the outer ink reaches to both
# sides of the silhouette, line: how much inner lines are thickened, tones: flat colours of a sprite (0 keeps the soft
# paint), smooth: size of details that melt into a tone, strokes: per 1000 pixels, length, width, power: their contrast,
# slant, spread: direction of the strokes in radians where the paint shows none, white: 1 light strokes are chalky, 0 they
# keep the hue of the paint, cracks: per sprite. rare (only in the manifest): extra tones for small things in a colour of
# their own.
LEVELS = {
    "light": {"wobble": 0.7, "step": 9, "out": 0.35, "inside": 1.0, "line": 0.10, "tones": 0, "smooth": 0,
              "strokes": 7, "length": 6, "width": 1.0, "power": 0.10, "slant": -0.1, "spread": 0.05, "white": 1, "cracks": 0},
    "middle": {"wobble": 0.9, "step": 8, "out": 0.55, "inside": 1.25, "line": 0.18, "tones": 26, "smooth": 1.0,
               "strokes": 8, "length": 6, "width": 1.1, "power": 0.13, "slant": -0.1, "spread": 0.05, "white": 1, "cracks": 5},
    "strong": {"wobble": 1.45, "step": 9, "out": 0.75, "inside": 1.55, "line": 0.26, "tones": 14, "smooth": 1.7,
               "strokes": 9, "length": 7, "width": 1.25, "power": 0.16, "slant": -0.1, "spread": 0.05, "white": 1, "cracks": 7},
}
# A unit is about a hundred pixels high on the screen: finer lines and few strokes, or it turns into noise.
UNIT = {"wobble": 0.62, "step": 0.75, "out": 0.6, "inside": 0.72, "line": 0.55, "smooth": 0.6, "strokes": 0.7,
        "length": 0.6, "width": 0.75, "cracks": 0}
# Leaves: short dabs in all directions instead of long scratches, and a trunk of a dozen pixels must not drown in ink.
PLANT = {"wobble": 0.7, "out": 0.6, "inside": 0.62, "line": 0.3, "smooth": 0.7, "strokes": 1.2, "length": 0.42,
         "width": 1.05, "power": 0.75, "slant": 6.0, "spread": 10.0, "white": 0.15, "cracks": 0}
KINDS = {"still": {}, "unit": UNIT, "plant": PLANT}


def settings(level, kind="still", **changes):
    s = dict(LEVELS[level])
    s.update({k: s[k] * f for k, f in KINDS[kind].items()})
    return {**s, **changes}


def _resize(a, w, h, how=Image.BILINEAR):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), how))


def lattice(h, w, step, rng, pinned=None):
    """Random values -1..1 in a grid with straight slopes between them: a line that is moved by it becomes a polyline
    with uneven corners. pinned: the field is zero on every multiple of that size (joints of tiles)."""
    if pinned:
        n = max(round(pinned / step), 2)
        step = pinned / n
    rows, cols = int(np.ceil(h / step)) + 1, int(np.ceil(w / step)) + 1
    nodes = rng.uniform(-1, 1, (rows, cols)).astype(np.float32)
    if pinned:
        nodes[::n] = 0
        nodes[:, ::n] = 0
    y, x = np.arange(h, dtype=np.float32) / step, np.arange(w, dtype=np.float32) / step
    y0, x0 = np.minimum(y.astype(int), rows - 2), np.minimum(x.astype(int), cols - 2)
    ty, tx = (y - y0)[:, None], (x - x0)[None]
    top = nodes[y0][:, x0] * (1 - tx) + nodes[y0][:, x0 + 1] * tx
    low = nodes[y0 + 1][:, x0] * (1 - tx) + nodes[y0 + 1][:, x0 + 1] * tx
    return top * (1 - ty) + low * ty


def stroke_map(h, w, k, s, rng, angle=None, wrap=False):
    """Signed map of short strokes, -1 dark .. 1 light. angle: picture (H x W) of the direction to follow in radians,
    NaN where there is none; there the strokes slant a little, as in the interface."""
    big = 2 if k < 4 else 1                                                              # smooth ends at small scales
    im = Image.new("L", (w * big, h * big), 128)
    draw = ImageDraw.Draw(im)
    for _ in range(int(h * w / k / k * s["strokes"] / 1000)):
        y, x = rng.uniform(0, h), rng.uniform(0, w)
        a = s["slant"] + rng.uniform(-s["spread"], s["spread"])
        if angle is not None and np.isfinite(angle[int(y), int(x)]):
            a = float(angle[int(y), int(x)]) + rng.uniform(-0.08, 0.08)
        half, r = s["length"] * k * rng.uniform(0.5, 1.5) / 2, s["width"] * k * rng.uniform(0.75, 1.15) / 2
        dx, dy, tone = np.cos(a) * half, np.sin(a) * half, 255 if rng.random() < 0.5 else 0
        for ox in (-w, 0, w) if wrap else (0,):
            for oy in (-h, 0, h) if wrap else (0,):
                p = [((x + ox - dx) * big, (y + oy - dy) * big), ((x + ox + dx) * big, (y + oy + dy) * big)]
                draw.line(p, fill=tone, width=max(round(2 * r * big), 1))
                for u, v in p:
                    draw.ellipse((u - r * big, v - r * big, u + r * big, v + r * big), fill=tone)
    if big > 1:
        im = im.resize((w, h), Image.BOX)
    return (np.asarray(im).astype(np.float32) - 128) / 127.5


def make_maps(h, w, k, s, seed=1, pinned=None, angle=None):
    """What belongs to the body: (dy, dx, pressure of the ink, strokes), H x W x 4. angle: see stroke_map()."""
    rng = np.random.default_rng(seed)
    pin = pinned * k if pinned else None
    dy, dx = (lattice(h, w, s["step"] * k, rng, pin) * s["wobble"] * k for _ in range(2))
    pressure = lattice(h, w, s["step"] * 1.7 * k, rng, pin)
    return np.stack([dy, dx, pressure, stroke_map(h, w, k, s, rng, angle)], -1)


def warp(a, dy, dx):
    """a[y + dy, x + dx] with soft interpolation."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    y, x = np.clip(y + dy, 0, h - 1.001), np.clip(x + dx, 0, w - 1.001)
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = (y - y0)[..., None], (x - x0)[..., None]
    return ((a[y0, x0] * (1 - tx) + a[y0, x0 + 1] * tx) * (1 - ty) +
            (a[y0 + 1, x0] * (1 - tx) + a[y0 + 1, x0 + 1] * tx) * ty)


def direction(rgb, k):
    """Direction of planks, shingles and joints of the masonry; NaN on even ground."""
    from compose import blur
    g = rgb.mean(-1)
    gy, gx = np.gradient(blur(g, 0.5 * k))
    r = 2.5 * k
    xx, yy, xy = blur(gx * gx, r), blur(gy * gy, r), blur(gx * gy, r)
    strength = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-7)
    along = 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    along = (along + np.pi / 2) % np.pi - np.pi / 2
    return np.where((strength > 0.45) & (xx + yy > 1e-6), along, np.nan)


WEIGHT = np.array([0.8, 1.0, 0.65], np.float32)                                          # rough eye's weight of r, g, b


def tones_of(rgb, body, count, seed=3, rare=0, lost=0.13):
    """The flat colours of a sprite. rgb: finished soft paint, body: mask of the pixels to look at. rare: up to so many more
    for colours that are further than `lost` from all others, like the red rings of a target on a wooden house."""
    px = rgb[body]
    if not count or len(px) < count:
        return None
    rng = np.random.default_rng(seed)
    px = px[rng.choice(len(px), min(len(px), 12000), replace=False)]
    centers = [px[rng.integers(len(px))]]                                                # far from each other to begin with
    far = np.full(len(px), np.inf)
    for _ in range(int(count) - 1):
        far = np.minimum(far, (((px - centers[-1]) * WEIGHT) ** 2).sum(-1))
        centers.append(px[rng.choice(len(px), p=far / far.sum())])
    centers = np.array(centers)
    for _ in range(12):
        near = (((px[:, None] - centers[None]) * WEIGHT) ** 2).sum(-1).argmin(1)
        for i in range(len(centers)):
            if (near == i).any():
                centers[i] = px[near == i].mean(0)
    for _ in range(int(rare)):
        gap = np.sqrt((((px[:, None] - centers[None]) * WEIGHT) ** 2).sum(-1).min(1))
        if (gap > lost).mean() < 0.0015:
            break
        far = px[gap > lost]
        kin = (((far - far[gap[gap > lost].argmax()]) * WEIGHT) ** 2).sum(-1) < lost ** 2
        centers = np.concatenate([centers, far[kin].mean(0, keepdims=True)])
    return centers


def flatten(rgb, tones, smooth):
    """Soft paint -> flat tones with hard borders. smooth: size of the details that disappear, in pixels."""
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))
    size = int(smooth) // 2 * 2 + 1
    if size > 1:
        im = im.filter(ImageFilter.MedianFilter(min(size, 9)))
    a = np.asarray(im).astype(np.float32) / 255
    label = np.empty(a.shape[:2], np.uint8)
    for y in range(0, a.shape[0], 64):                                                   # in strips: memory
        label[y:y + 64] = (((a[y:y + 64, :, None] - tones[None, None]) * WEIGHT) ** 2).sum(-1).argmin(-1)
    if size > 1:
        label = np.asarray(Image.fromarray(label).filter(ImageFilter.ModeFilter(size)))
    return tones[label].astype(np.float32)


def distance(solid, k):
    """Distance to the silhouette in pixels, + inside; right within about 2.5 pack pixels."""
    from compose import blur
    r = 1.1 * k
    b = np.clip(blur(solid, r), 0.004, 0.996)
    t = np.sqrt(-2 * np.log(np.minimum(b, 1 - b)))                                       # inverse of the normal curve
    z = t - (2.30753 + 0.27061 * t) / (1 + 0.99229 * t + 0.04481 * t * t)
    return np.where(b > 0.5, z, -z) * r


def crack_map(depth, k, count, rng):
    """Short broken lines that begin at the outline, like the tears of the paper."""
    h, w = depth.shape
    im = Image.new("L", (w, h))
    draw = ImageDraw.Draw(im)
    ys, xs = np.nonzero(np.abs(depth - 1.5 * k) < 0.5)
    gy, gx = np.gradient(depth)
    for _ in range(int(count) if len(ys) else 0):
        i = rng.integers(len(ys))
        y, x = float(ys[i]), float(xs[i])
        a, points = np.arctan2(gy[ys[i], xs[i]], gx[ys[i], xs[i]]), [(x, y)]
        for _ in range(3):
            turn, step = a + rng.uniform(-0.9, 0.9), rng.uniform(1.5, 3.2) * k
            x, y = x + np.cos(turn) * step, y + np.sin(turn) * step
            points.append((x, y))
        draw.line(points, fill=255, width=max(round(0.7 * k), 1), joint="curve")
    return np.asarray(im).astype(np.float32) / 255


def finish(tone, solid, line, k, s, maps, tones=None, follow=True, seed=1, settle=None, dots=None, threads=None):
    """The drawn picture: rgb and its solid mask, both H x W. tone: soft paint without outlines, line: inner and outer
    outline of the pack, k: pixels per pack pixel, tones: palette of tones_of(), made here when None,
    settle: last correction of the flat tones, dots: eyes and sparks (premultiplied RGBA) that keep their own colour,
    threads: thin light lines that lie on the ink."""
    from compose import blur
    rng = np.random.default_rng(seed + 100)
    dy, dx, pressure, strokes = (maps[..., i] for i in range(4))
    moved = warp(np.concatenate([tone, solid[..., None], line[..., None], *([] if dots is None else [dots])], -1), dy, dx)
    tone, solid, line, dots = moved[..., :3], moved[..., 3], moved[..., 4], moved[..., 5:]

    if s["tones"]:
        if tones is None:
            tones = tones_of(tone, (solid > 0.9) & (line < 0.3), s["tones"], rare=s.get("rare", 0))
        if tones is not None:
            tone = flatten(tone, tones, s["smooth"] * k)
    if settle is not None:
        tone = settle(tone)
    if follow:
        strokes = stroke_map(*solid.shape, k, s, rng, direction(tone, k))
    light = s["white"] * 1.1 * (1 - tone) + (1 - s["white"]) * 1.5 * tone
    tone = np.clip(tone + strokes[..., None] * s["power"] * np.where(strokes[..., None] > 0, light, tone), 0, 1)

    if dots.shape[-1]:
        tone = tone * (1 - dots[..., 3:]) + dots[..., :3]

    depth = distance(solid, k)
    press = 1 + 0.35 * pressure
    body = np.clip(depth + s["out"] * k * press + 0.5, 0, 1)
    outer = np.clip(s["inside"] * k * press - depth + 0.5, 0, 1)
    inner = np.clip((blur(line, 0.45 * k) - (0.5 - s["line"] * press)) * 1.6 * k + 0.5, 0, 1)
    ink = np.maximum(outer, inner)
    if s["cracks"]:
        ink = np.maximum(ink, 0.75 * crack_map(depth, k, s["cracks"], rng))
    rgb = tone * (1 - ink[..., None]) + INK * ink[..., None]
    if threads is not None:
        threads = blur(warp(threads, dy, dx), 0.3 * k)
        rgb = rgb * (1 - threads[..., 3:]) + threads[..., :3]
    return rgb, body
