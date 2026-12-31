"""Reads pack sprites and enlarges them without pixel stairs.

The pack paints with a handful of exact flat colours, so a sprite is a map of colour numbers. Scale2x turns its stairs
into diagonals, then the masks of all colours are blurred a little and compete for each new pixel: borders become
smooth curves as if drawn by hand, colours stay exact.
"""
import numpy as np
from PIL import Image, ImageFilter


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def palette(rgba):
    """Exact colours of the sprite and the index of the colour of every pixel. All empty pixels are colour 0."""
    a = rgba.copy()
    a[a[..., 3] == 0] = 0
    key = a.astype(np.uint32)
    key = key[..., 0] << 24 | key[..., 1] << 16 | key[..., 2] << 8 | key[..., 3]
    values, index = np.unique(key, return_inverse=True)
    colors = np.stack([values >> 24 & 255, values >> 16 & 255, values >> 8 & 255, values & 255], -1).astype(np.uint8)
    return colors, index.reshape(key.shape)


def scale2x(p):
    """Doubles a map of colour numbers; a corner of a stair becomes a half step."""
    q = np.pad(p, 1, mode="edge")
    up, right, left, down = q[:-2, 1:-1], q[1:-1, 2:], q[1:-1, :-2], q[2:, 1:-1]
    out = np.repeat(np.repeat(p, 2, 0), 2, 1)
    out[0::2, 0::2] = np.where((left == up) & (left != down) & (up != right), up, p)
    out[0::2, 1::2] = np.where((up == right) & (up != left) & (right != down), right, p)
    out[1::2, 0::2] = np.where((down == left) & (down != right) & (left != up), left, p)
    out[1::2, 1::2] = np.where((right == down) & (right != up) & (down != left), down, p)
    return out


def smooth_labels(index, count, k, soft=0.7):
    """Map of colour numbers enlarged k times (k is a multiple of 4). soft: how round corners get, in source pixels."""
    index, k, soft = scale2x(scale2x(index)), k // 4, soft * 4
    h, w = index.shape
    best = np.full((h * k, w * k), -1, np.int16)
    label = np.zeros((h * k, w * k), np.uint16)
    for i in range(count):
        mask = index == i
        ys, xs = np.nonzero(mask)
        if not len(ys):
            continue
        y0, y1 = max(ys.min() - 12, 0), min(ys.max() + 13, h)        # only the part where this colour lives
        x0, x1 = max(xs.min() - 12, 0), min(xs.max() + 13, w)
        part = Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8), "L")
        part = part.resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST).filter(ImageFilter.GaussianBlur(soft * k))
        v = np.asarray(part).astype(np.int16)
        view = (slice(y0 * k, y1 * k), slice(x0 * k, x1 * k))
        win = v > best[view]
        best[view] = np.where(win, v, best[view])
        label[view] = np.where(win, i, label[view])
    return label


def premultiply(rgba):
    a = rgba.astype(np.float32) / 255.0
    a[..., :3] *= a[..., 3:]
    return a


def unpremultiply(pm):
    a = pm[..., 3:]
    rgb = np.where(a > 1e-4, pm[..., :3] / np.maximum(a, 1e-4), 0)
    return (np.clip(np.concatenate([rgb, a], -1), 0, 1) * 255 + 0.5).astype(np.uint8)


def box_down(a, n):
    """Average n x n blocks: turns a hard enlarged picture into an antialiased one."""
    h, w = a.shape[0] // n, a.shape[1] // n
    return a[:h * n, :w * n].reshape(h, n, w, n, *a.shape[2:]).mean((1, 3))


def smooth_upscale(rgba, k, soft=0.7, oversample=2):
    """Sprite enlarged k times (k * oversample is a multiple of 4), smooth antialiased borders, exact flat colours."""
    colors, index = palette(rgba)
    label = smooth_labels(index, len(colors), k * oversample, soft)
    return unpremultiply(box_down(premultiply(colors[label]), oversample))


def on_background(rgba, color):
    bg = Image.new("RGBA", (rgba.shape[1], rgba.shape[0]), tuple(color) + (255,))
    bg.alpha_composite(Image.fromarray(rgba))
    return bg.convert("RGB")
