"""Joins the pack's shape with the painter's paint.

The silhouette, transparency and ground shadow come from the pack, the brushwork from the painted picture. The local
colour is pulled to the flat menu-palette version of the sprite: that is what keeps all sprites in one palette and the
frames of an animation from flickering.
"""
import numpy as np
from PIL import Image, ImageFilter

import drawn
import sheets as S

SS = 4                                 # compose at 4x the pack size, then average down to the final size


def blur(a, radius):
    """Gaussian blur of a float array (H x W or H x W x C). Wide blurs run on a reduced copy."""
    a = a.astype(np.float32)
    if a.ndim == 2:
        return blur(a[..., None], radius)[..., 0]
    h, w = a.shape[:2]
    if radius >= 5:
        n = int(radius // 2.5)
        small = S.box_down(np.pad(a, ((0, -h % n), (0, -w % n), (0, 0)), mode="edge"), n)
        small = blur(small, radius / n)
        size = (small.shape[1] * n, small.shape[0] * n)
        big = [np.asarray(Image.fromarray(small[..., i]).resize(size, Image.BILINEAR)) for i in range(a.shape[2])]
        return np.stack(big, -1)[:h, :w]
    r = max(int(np.ceil(radius * 3)), 1)
    kernel = np.exp(-0.5 * (np.arange(-r, r + 1) / radius) ** 2).astype(np.float32)
    kernel /= kernel.sum()
    for axis, n in ((0, h), (1, w)):
        padded = np.pad(a, [(r, r) if i == axis else (0, 0) for i in range(3)], mode="edge")
        a = sum(v * padded[(slice(i, i + n),) if axis == 0 else (slice(None), slice(i, i + n))]
                for i, v in enumerate(kernel))
    return a


def resize(rgb, w, h):
    return np.asarray(Image.fromarray(rgb).resize((w, h), Image.LANCZOS)).astype(np.float32) / 255


def masked_blur(rgb, weight, radius):
    return blur(rgb * weight[..., None], radius) / np.maximum(blur(weight, radius), 1e-3)[..., None]


def grow(mask, r):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def shift_of(painted, flat, limit=6):
    """Whole-picture drift of the painting against the sprite, found on the edges of both."""
    def edges(a):
        g = a.mean(-1)
        e = np.abs(np.diff(g, axis=0, prepend=g[:1])) + np.abs(np.diff(g, axis=1, prepend=g[:, :1]))
        return e - e.mean()
    f = np.fft.irfft2(np.fft.rfft2(edges(flat)) * np.conj(np.fft.rfft2(edges(painted))), s=flat.shape[:2])
    f = np.roll(f, (limit, limit), (0, 1))[:2 * limit + 1, :2 * limit + 1]
    dy, dx = np.unravel_index(np.argmax(f), f.shape)
    return int(dx) - limit, int(dy) - limit


def fill_from(rgb, good, steps):
    """Paint of the pixels that are not good is taken from the nearest good ones."""
    rgb, good = rgb.copy(), good.copy()
    for _ in range(steps):
        if good.all():
            break
        weight = blur(good.astype(np.float32), 1.0)
        spread = masked_blur(rgb, good.astype(np.float32), 1.0)
        grow = ~good & (weight > 0.02)
        rgb[grow] = spread[grow]
        good |= grow
    return rgb


def over(effect, pm):
    """Fire trails and sword arcs on top; both premultiplied."""
    return pm if effect is None else effect + pm * (1 - effect[..., 3:])


def compose(layers, painted, background, out_scale=2, lock=0.65, ink=0.55, detail=1.0, trust=1.0, hand=None):
    """Final sprite, out_scale times the pack size, from the layers(SS) of a shape.

    painted: the painter's picture of the same area, background: the flat colour behind the sprite in that picture.
    lock: how strongly the local colour follows the menu palette, ink: how much of the outline is redrawn,
    detail: 1 keeps all brushwork, 0 leaves the flat colours, trust: 1 drops paint that contradicts the pack, 0 keeps it.
    hand: arguments of drawn.finish() for the look drawn by hand (s, maps, ...), None for soft paint.
    """
    flat, solid, line, glass = (layers[n] for n in ("flat", "solid", "line", "glass"))
    h, w = solid.shape
    inside = solid > 0.5
    paint = resize(painted, w, h)

    dx, dy = shift_of(np.where(inside[..., None], paint, 0), np.where(inside[..., None], flat, 0))
    if dx or dy:
        paint = np.roll(paint, (dy, dx), (0, 1))

    # Grey background that crept over the silhouette is replaced by the paint next to it.
    bg = np.array(background, np.float32) / 255
    near = grow(~inside, 2 * SS)
    stray = near & (np.abs(paint - bg).max(-1) < 0.13) & (np.abs(flat - bg).max(-1) > 0.16)
    paint = fill_from(paint, inside & ~grow(stray, 1), 5 * SS)

    # Local colour: a wide blur of the painting is moved to the same blur of the flat menu-palette sprite.
    body = solid * (1 - line)
    radius = 3.0 * SS
    want, have = masked_blur(flat, body, radius), masked_blur(paint, body, radius)
    ratio = np.clip((want + 0.02) / (have + 0.02), 0.55, 1.8) ** lock
    tone = np.clip(paint * ratio, 0, 1)
    if detail < 1:
        tone = flat + (tone - flat) * detail

    # Where the painter put another thing than the pack (a second sword, a turned head) the flat colour comes back.
    r = 1.1 * SS
    wrong = np.abs(masked_blur(tone, body, r) - masked_blur(flat, body, r)).max(-1)
    wrong = np.clip((blur(wrong, r) - 0.13) / 0.10, 0, 1)[..., None] * trust
    calm = 0.3 * flat + 0.7 * masked_blur(flat, body, 0.8 * SS)
    tone = tone * (1 - wrong) + calm * wrong

    if hand is not None:
        rgb, body = drawn.finish(tone, solid, line, SS, dots=layers.get("dots"), threads=layers.get("threads"), **hand)
        s = body[..., None]
        pm = np.concatenate([rgb, np.ones((h, w, 1), np.float32)], -1) * s + glass * (1 - s)
        pm = over(layers.get("effect"), pm)
        return S.unpremultiply(S.box_down(pm.astype(np.float32), SS // out_scale)), (dx, dy)

    # Outline: a dark shade of the paint beside it instead of the pack's navy.
    ink = ink + (1 - ink) * wrong                                                        # no painted line to lean on there
    ink_color = 0.05 + 0.16 * masked_blur(tone, body, 1.6 * SS)
    dark = np.minimum(tone, ink_color * (1 - ink) + tone * ink)
    dark = dark * (1 - ink) + ink_color * ink
    soft_line = blur(line, 0.35 * SS)[..., None]
    rgb = tone * (1 - soft_line) + dark * soft_line

    # The ground shadow and other half transparent colours of the pack stay flat, under the painted body.
    s = solid[..., None]
    pm = np.concatenate([rgb, np.ones((h, w, 1), np.float32)], -1) * s + glass * (1 - s)
    pm = over(layers.get("effect"), pm)
    return S.unpremultiply(S.box_down(pm.astype(np.float32), SS // out_scale)), (dx, dy)
