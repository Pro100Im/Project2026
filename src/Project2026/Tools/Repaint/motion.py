"""Carries the paint of one frame over to the other frames of an animation.

A model paints every frame a little differently and that shimmers in motion. The pack knows how the body moves: the flat
colours of two frames are matched patch by patch, and the brushwork of the key frame travels along. Where nothing in the
key frame fits (a turned blade, a hidden shield) the frame's own painting is used.
"""
import numpy as np
from PIL import Image

from compose import blur

STEP = 2                                                                                 # matches at half a pack pixel


def small(shape, box):
    """Flat menu colours of a frame, premultiplied RGBA at STEP times the pack size."""
    a = shape.picture(box, 4).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    h, w = a.shape[0] // (4 // STEP), a.shape[1] // (4 // STEP)
    return a.reshape(h, 4 // STEP, w, 4 // STEP, 4).mean((1, 3))


def _shift(a, dy, dx):
    """a moved so that out[y, x] = a[y + dy, x + dx]; empty outside."""
    h, w = a.shape[:2]
    out = np.zeros_like(a)
    y0, y1, x0, x1 = max(0, -dy), min(h, h - dy), max(0, -dx), min(w, w - dx)
    if y0 < y1 and x0 < x1:
        out[y0:y1, x0:x1] = a[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    return out


def distance(key, frame, reach=5):
    """How different two small() pictures are after the best shift, looked at from afar: enough to tell the paintings that
    may fit a frame from those of other poses."""
    a, b = (p[:p.shape[0] // 4 * 4, :p.shape[1] // 4 * 4].reshape(p.shape[0] // 4, 4, p.shape[1] // 4, 4, 4).mean((1, 3))
            for p in (key, frame))
    steps = range(-reach, reach + 1)
    return min(float(np.abs(b - _shift(a, dy, dx)).sum()) for dy in steps for dx in steps)


def flow(key, frame, reach=8):
    """Where in the key frame every pixel of the frame comes from. key, frame: small() pictures of the same size.
    Returns (dy, dx) in STEP pixels and the misfit 0..1 of the colours."""
    whole = [(float(np.abs(frame - _shift(key, dy, dx)).sum()), dy, dx)
             for dy in range(-16, 17, 2) for dx in range(-16, 17, 2)]
    _, gy, gx = min(whole)
    body = frame[..., 3]
    best = np.full(body.shape, np.inf, np.float32)
    fy, fx = np.zeros_like(best), np.zeros_like(best)
    for dy in range(gy - reach, gy + reach + 1):
        for dx in range(gx - reach, gx + reach + 1):
            cost = blur(np.abs(frame - _shift(key, dy, dx)).sum(-1), 2.2 * STEP)
            cost += 0.0012 * ((dy - gy) ** 2 + (dx - gx) ** 2)                           # plain areas follow the body
            win = cost < best
            best[win], fy[win], fx[win] = cost[win], dy, dx
    # A smooth field: paint must not tear.
    weight = body + 1e-3
    for _ in range(2):
        fy, fx = (blur(f * weight, 2.0 * STEP) / blur(weight, 2.0 * STEP) for f in (fy, fx))
    return fy, fx


def sample(picture, fy, fx, k):
    """The key frame's painting (H*k/STEP x W*k/STEP x 3, float) moved along the field."""
    n = k // STEP
    h, w = fy.shape
    up = lambda f: np.asarray(Image.fromarray(f.astype(np.float32)).resize((w * n, h * n), Image.BILINEAR)) * n  # noqa: E731
    y, x = np.mgrid[0:h * n, 0:w * n].astype(np.float32)
    y, x = np.clip(y + up(fy), 0, h * n - 1.001), np.clip(x + up(fx), 0, w * n - 1.001)
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = (y - y0)[..., None], (x - x0)[..., None]
    a = picture[y0, x0] * (1 - tx) + picture[y0, x0 + 1] * tx
    b = picture[y0 + 1, x0] * (1 - tx) + picture[y0 + 1, x0 + 1] * tx
    return a * (1 - ty) + b * ty


def tint(paint, shape, key_paint, key_shape, box, k, shade=np.median):
    """A painting (float) with every palette colour brought to the shade it has in the key painting: pictures painted
    apart from the key come out a little warmer or darker. shade: how to measure; flat tones need the mean, because a
    median jumps from one tone to the next."""
    label, key_label, ratio = shape.labels(box, k), key_shape.labels(box, k), np.ones_like(paint)
    for i, color in enumerate(shape.mapped):
        here = label == i
        there = np.isin(key_label, np.nonzero((key_shape.mapped == color).all(-1))[0])
        if color[3] == 255 and min(here.sum(), there.sum()) > 3 * k * k:                 # 3 pack pixels: enough to judge
            ratio[here] = (shade(key_paint[there], 0) + 0.02) / (shade(paint[here], 0) + 0.02)
    return np.clip(paint * blur(np.clip(ratio, 0.6, 1.6), 0.6 * k), 0, 1)


def carry(key, key_paint, frame, own_paint, k, maps=None):
    """Painting of a frame made of the key frame's paint; own_paint fills what the key frame has not got. key, frame:
    small() pictures. Both paintings are floats, k pixels per pack pixel. maps: wobble and strokes of the key frame
    (drawn.make_maps), they travel along.
    Returns the paint, the share of the body that came from own_paint, the moved maps."""
    fy, fx = flow(key, frame)
    enlarge = lambda a: np.repeat(np.repeat(a, k // STEP, 0), k // STEP, 1)              # noqa: E731
    extra = [] if maps is None else [maps]
    moved = sample(np.concatenate([enlarge(key), key_paint, *extra], -1), fy, fx, k)
    target = enlarge(frame)
    misfit = blur(np.abs(moved[..., :4] - target).max(-1), 0.9 * k)
    own = np.clip((misfit - 0.10) / 0.10, 0, 1)
    body = target[..., 3] > 0.5
    paint = moved[..., 4:7] * (1 - own[..., None]) + own_paint * own[..., None]
    # A part that the key frame has not got stays straight: the field tears there.
    calm = 1 - np.clip(blur(own, 1.5 * k) * 2, 0, 1)
    return paint, float(own[body].mean()) if body.any() else 0.0, moved[..., 7:] * calm[..., None]


def misfit(shape, box, painted, background):
    """Share of the body where a painting shows other colours than the pack: 0.2 is a free but faithful painting, above
    0.35 something is in another place. painted: picture of the box at any scale."""
    a = small(shape, box)
    h, w = a.shape[:2]
    p = np.asarray(painted.resize((w, h), Image.BOX)).astype(np.float32) / 255
    flat = a[..., :3] + (1 - a[..., 3:]) * np.array(background, np.float32) / 255
    near = blur(a[..., 3], 1.0) > 0.02
    return float((np.abs(blur(flat, 1.6) - blur(p, 1.6)).mean(-1)[near] > 0.16).mean())
