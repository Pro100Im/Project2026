"""What the pack knows about a sprite: silhouette, outline, shadow and which material is where.

FlatShape: pack sprites made of a few exact colours. Every colour is a mask, the picture is enlarged mask by mask.
SoftShape: the game's own towers and buildings with thousands of blended colours. The picture is enlarged as it is and
its colours slide towards the menu palette; regions (polygons) say where another table applies (a roof, a door).

Both give picture(k): RGBA in menu colours, k times enlarged, for the painter,
and layers(k): what compose.py needs to join the paint with the pack.

Fire trails and sword arcs are an "effect": the painter would turn them into things, so it does not see them. They are
only enlarged smoothly and laid over the painted body.
"""
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

import palette as C
import sheets as S


def window(a, box, empty=0):
    """Part of a picture; the box may stick out of it."""
    x0, y0, x1, y1 = box
    h, w = a.shape[:2]
    out = np.zeros((y1 - y0, x1 - x0, *a.shape[2:]), a.dtype)
    out[...] = empty
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    if sx0 < sx1 and sy0 < sy1:
        out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0:sy1, sx0:sx1]
    return out


def region_mask(shape, points):
    im = Image.new("L", (shape[1], shape[0]))
    ImageDraw.Draw(im).polygon([tuple(p) for p in points], fill=255)
    return np.asarray(im) > 0


def effect_mask(rgba, colors, open_share):
    """Pixels of an effect: pieces of the given colours with at least open_share of their border on empty ground.
    A blade has the same colours as its arc, but the blade is framed by the outline."""
    solid = rgba[..., 3] == 255
    mask = np.zeros(solid.shape, bool)
    for h in colors:
        mask |= solid & (rgba[..., :3] == C.rgb(h)).all(-1)
    out, seen = np.zeros_like(mask), np.zeros_like(mask)
    height, width = mask.shape
    for start in zip(*np.nonzero(mask)):
        if seen[start]:
            continue
        seen[start], queue, piece, border, free = True, deque([start]), [], 0, 0
        while queue:
            y, x = queue.popleft()
            piece.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v, u = y + dy, x + dx
                    inside = 0 <= v < height and 0 <= u < width
                    if inside and mask[v, u]:
                        if not seen[v, u]:
                            seen[v, u] = True
                            queue.append((v, u))
                    elif dy == 0 or dx == 0:
                        border += 1
                        free += not inside or not solid[v, u]
        if free >= open_share * border and (free or len(piece) > 5):
            out[tuple(np.array(piece).T)] = True
    return out


class FlatShape:
    def __init__(self, rgba, table, regions=(), soft=0.7, effect=None):
        """regions: [(polygon, table)]; the first table is used elsewhere. effect: mask of effect_mask()."""
        self.soft = soft
        colors, index = S.palette(rgba)
        self.missing = C.unknown(colors, table)
        mapped = C.recolor(colors, table)
        for points, other in regions:
            colors, index, mapped = C.split_labels(colors, index, mapped, region_mask(index.shape, points), other)
        self.colors, self.mapped, self.index = colors, mapped, index
        self.empty = int(np.nonzero(colors[:, 3] == 0)[0][0]) if (colors[:, 3] == 0).any() else len(colors)
        if self.empty == len(colors):
            self.colors = np.concatenate([colors, np.zeros((1, 4), np.uint8)])
            self.mapped = np.concatenate([mapped, np.zeros((1, 4), np.uint8)])
        self.size = index.shape[1], index.shape[0]
        self.effect = effect if effect is not None and effect.any() else None
        self.body = index if self.effect is None else self._without_effect()
        self.solid = self.colors[self.body][..., 3] == 255

    def _without_effect(self):
        """Colour numbers of the body alone. It reaches 2 pixels under the effect, so that no gap opens between them."""
        body, free = self.index.copy(), self.colors[self.index][..., 3] < 255
        near_air = free.copy()
        for axis in (0, 1):
            for step in (-1, 1):
                near_air |= np.roll(free, step, axis)
        body[self.effect] = self.empty
        for _ in range(2):
            solid = self.colors[body][..., 3] == 255
            for axis in (0, 1):
                for step in (-1, 1):
                    take = self.effect & ~near_air & (body == self.empty) & np.roll(solid, step, axis)
                    body[take] = np.roll(body, step, axis)[take]
        return body

    def labels(self, box, k):
        """Map of colour numbers (rows of self.mapped) of the body, k times enlarged."""
        return S.smooth_labels(window(self.body, box, self.empty), len(self.colors), k, self.soft)

    def picture(self, box, k):
        over = next(n for n in (1, 2, 4) if k * n % 4 == 0)
        flat = self.mapped.copy()
        flat[flat[:, 3] < 255] = 0                                                       # no ground shadow
        return S.unpremultiply(S.box_down(S.premultiply(flat[self.labels(box, k * over)]), over))

    def effect_layer(self, box, k):
        """Colours (premultiplied RGBA) of the effect with softened borders between its flat tones; None without one."""
        if self.effect is None:
            return None
        from compose import masked_blur
        used = np.unique(self.index[self.effect])
        only = np.where(self.effect, self.index, self.empty)
        other = np.where(self.effect, self.index, np.where(self.colors[self.index][..., 3] == 255, len(self.colors), self.empty))
        colors = np.concatenate([self.mapped, np.zeros((1, 4), np.uint8)])
        label = S.smooth_labels(window(other, box, self.empty), len(colors), k, self.soft)
        inside = np.isin(label, used).astype(np.float32)
        flat = self.mapped[:, :3].astype(np.float32)[S.smooth_labels(window(only, box, self.empty), len(self.colors), k, self.soft)]
        flat /= 255
        soft = masked_blur(np.where(inside[..., None] > 0, flat, 0), inside, 0.9 * k)
        rgb = np.where(inside[..., None] > 0, 0.35 * flat + 0.65 * soft, 0)
        return np.concatenate([rgb * inside[..., None], inside[..., None]], -1)

    def layers(self, box, k):
        label = self.labels(box, k)
        alpha = self.colors[:, 3].astype(np.float32) / 255
        is_line = (self.colors[:, 3] == 255) & (self.colors[:, :3] == C.rgb(C.OUTLINE)).all(-1)
        glass = np.where((alpha > 0) & (alpha < 1), alpha, 0)
        rgb = self.mapped[:, :3].astype(np.float32) / 255
        return {"flat": rgb[label], "solid": (alpha == 1)[label].astype(np.float32),
                "line": is_line[label].astype(np.float32),
                "glass": np.concatenate([rgb * glass[:, None], glass[:, None]], 1)[label],
                "effect": self.effect_layer(box, k)}


class SoftShape:
    def __init__(self, rgba, table, regions=(), spread=15.0):
        a = rgba.copy()
        self.solid = a[..., 3] > 127
        self.size = a.shape[1], a.shape[0]
        self.missing = []
        px = a[..., :3].astype(np.float32)
        flat = C.recolor_soft(px, table, spread)
        for points, other in regions:
            mask = region_mask(self.solid.shape, points)
            flat[mask] = C.recolor_soft(px, other, spread)[mask]
        light = px @ np.array([0.3, 0.59, 0.11], np.float32)
        self.line = np.clip((52 - light) / 22, 0, 1) * self.solid
        self.alpha = a[..., 3].astype(np.float32) / 255
        self.flat = flat / 255

    def _enlarge(self, a, box, k):
        a = window(a, box)
        size = (a.shape[1] * k, a.shape[0] * k)
        planes = a[..., None] if a.ndim == 2 else a
        out = [np.asarray(Image.fromarray(planes[..., i].astype(np.float32)).resize(size, Image.BICUBIC))
               for i in range(planes.shape[2])]
        return out[0] if a.ndim == 2 else np.stack(out, -1)

    def _solid(self, box, k):
        from compose import blur
        soft = blur(self._enlarge(self.solid.astype(np.float32), box, k), 0.55 * k)       # rounds the pixel stairs
        return np.clip((soft - 0.5) * 1.6 * k + 0.5, 0, 1)

    def _flat(self, box, k):
        from compose import masked_blur
        weight = self.solid.astype(np.float32)
        near = masked_blur(self.flat, weight, 1.0)                                       # paint around the silhouette
        flat = np.where(self.solid[..., None], self.flat, near)
        return np.clip(self._enlarge(flat, box, k), 0, 1)

    def picture(self, box, k):
        solid = self._solid(box, k)[..., None]
        return (np.concatenate([self._flat(box, k), solid], -1) * 255 + 0.5).astype(np.uint8)

    def layers(self, box, k):
        solid = self._solid(box, k)
        shadow = np.where(self.solid, 0.27, np.minimum(self.alpha, 0.27))
        shadow = np.clip(self._enlarge(shadow, box, k), 0, 1)
        glass = np.concatenate([np.array(C.rgb(C.OUTLINE), np.float32) / 255 * shadow[..., None], shadow[..., None]], -1)
        return {"flat": self._flat(box, k), "solid": solid, "line": np.clip(self._enlarge(self.line, box, k), 0, 1),
                "glass": glass}
