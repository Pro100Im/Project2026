"""Smoke, fire, ice and magic in the look of the main menu, without a painter: a model would paint every frame anew and the
clip would flicker.

The present frames give the shapes and the motion. Dense things (smoke, stones, ice, flames) get the uneven navy outline
of the interface, light in the air (sparks, lightning, glow) stays without one. Lines wander the same way in all frames.
"""
import numpy as np

import compose as M
import drawn as D
import palette as C
import sheets as S
from shapes import pieces

# Lengths in pack pixels, see drawn.py. Effects are small and quick: calm lines, hardly any strokes.
HAND = {"wobble": 0.75, "step": 6, "out": 0.55, "inside": 0.75, "line": 0.14, "strokes": 7, "length": 4, "width": 0.9,
        "power": 0.07, "slant": -0.1, "spread": 0.05, "small": 7}


def posterize(frames, count, steps):
    """Thousands of soft colours -> a few flat ones, the same for the whole clip. count: colours, steps: grades of alpha."""
    every = np.concatenate([f.reshape(-1, 4) for f in frames]).astype(np.float32) / 255
    tones = D.tones_of(every[:, :3], every[:, 3] > 0.12, count)
    out = []
    for f in frames:
        a = f.astype(np.float32) / 255
        near = (((a[..., None, :3] - tones) * D.WEIGHT) ** 2).sum(-1).argmin(-1)
        alpha = np.round(a[..., 3] * steps) / steps
        out.append((np.concatenate([tones[near], alpha[..., None]], -1) * 255 + 0.5).astype(np.uint8))
        out[-1][alpha == 0] = 0
    return out


def draw(rgba, table, entry, scale, seed=1):
    """One finished frame, `scale` times larger. entry: glow: colours without an outline, line: colours that are the outline
    of the old picture, wrap: the picture repeats from left to right."""
    k = max(M.SS, 2 * scale)
    s = {**HAND, **entry.get("hand", {})}
    height, width = rgba.shape[:2]
    wrap = 16 if entry.get("wrap") else 0
    pad = 4                                                                              # nothing may bend at the border
    if wrap:
        rgba = np.concatenate([rgba[:, -wrap:], rgba, rgba[:, :wrap]], 1)
    rgba = np.pad(rgba, ((pad, pad), (pad, pad), (0, 0)))
    colors, index = S.palette(rgba)
    if colors[0, 3]:                                                                     # colour 0 has to be the empty one
        colors, index = np.concatenate([np.zeros((1, 4), np.uint8), colors]), index + 1
    alpha = colors[:, 3].astype(np.float32) / 255
    mapped = C.recolor(np.concatenate([colors[:, :3], np.full((len(colors), 1), 255, np.uint8)], 1), table)[:, :3].astype(np.float32) / 255

    def rows(names):
        known = {C.rgb(h) for h in names}
        return np.array([tuple(int(v) for v in c[:3]) in known and c[3] > 0 for c in colors])

    line, glow = rows(entry.get("line", ())), rows(entry.get("glow", ()))
    dense = (alpha >= entry.get("dense", 1)) & ~glow
    label = S.smooth_labels(index, len(colors), k, entry.get("soft", 0.7))
    drops = [p for p in pieces(alpha[index] > 0) if len(p[0]) <= 5]                      # smoothing would eat them
    for ys, xs in drops:
        cy, cx, r = (ys.mean() + 0.5) * k, (xs.mean() + 0.5) * k, np.sqrt(len(ys) / np.pi) * k
        y0, x0 = int(max(cy - r, 0)), int(max(cx - r, 0))
        v, u = np.mgrid[y0:int(cy + r) + 2, x0:int(cx + r) + 2]
        inside = (v + 0.5 - cy) ** 2 + (u + 0.5 - cx) ** 2 <= r * r
        label[v[inside], u[inside]] = index[ys[0], xs[0]]
    planes = np.stack([dense[label], line[label], alpha[label]], -1).astype(np.float32)
    paint = np.concatenate([mapped * alpha[:, None], np.zeros((len(colors), 1), np.float32)], 1)[label][..., :3]

    # A drop of three pixels would be a black dot with the ink of a cloud: the outline follows the size of the piece.
    size = np.zeros(index.shape, np.float32)
    mask = dense[index]
    for piece in pieces(mask):
        size[piece] = min(np.sqrt(len(piece[0]) / np.pi) / s["small"], 1)
    weight = M.blur(np.repeat(np.repeat(mask.astype(np.float32), k, 0), k, 1), 1.2 * k)
    thick = M.blur(np.repeat(np.repeat(size, k, 0), k, 1), 1.2 * k) / np.maximum(weight, 1e-4)
    thick = np.where(weight > 1e-3, np.clip(thick, 0.12, 1), 0.12)

    h, w = label.shape
    core = w - 2 * (wrap + pad) * k
    s_core = {**s, "step": width / max(round(width / s["step"]), 2)} if wrap else s
    maps = D.make_maps(h, core if wrap else w, k, s_core, seed, None)
    if wrap:                                                                             # the wobble closes at the joint
        x = np.arange(core) / core
        fade = np.clip(np.minimum(x, 1 - x) * 8, 0, 1)[None, :, None]
        maps = maps * fade
        maps = np.pad(maps, ((0, 0), ((wrap + pad) * k,) * 2, (0, 0)), "wrap")
    dy, dx, pressure, strokes = (maps[..., i] for i in range(4))
    bend = np.clip(thick * 1.3, 0.35, 1)
    moved = D.warp(np.concatenate([paint, planes, thick[..., None]], -1), dy * bend, dx * bend)
    paint, solid, line, a, thick = moved[..., :3], moved[..., 3], moved[..., 4], moved[..., 5:6], moved[..., 6]

    tone = paint / np.maximum(a, 1e-3)
    tone = np.clip(tone + strokes[..., None] * s["power"] * np.where(strokes[..., None] > 0, 1.1 * (1 - tone), tone), 0, 1)
    pm = np.concatenate([tone * a, a], -1)
    if dense.any():
        depth, press = D.distance(solid, k), 1 + 0.35 * pressure
        body = np.clip(depth + s["out"] * thick * k * press + 0.5, 0, 1)
        ink = np.clip(s["inside"] * thick * k * press - depth + 0.5, 0, 1)
        if line.any():
            ink = np.maximum(ink, np.clip((M.blur(line, 0.45 * k) - (0.5 - s["line"] * press)) * 1.6 * k + 0.5, 0, 1))
        near = M.masked_blur(tone, np.minimum(solid + 1e-5, 1), 0.8 * k)
        tone = np.where(solid[..., None] > 0.5, tone, near)
        ink = np.concatenate([np.array(entry.get("ink", D.INK), np.float32) * np.ones((h, w, 3)), np.ones((h, w, 1))], -1) \
            * ink[..., None] + np.concatenate([tone, np.ones((h, w, 1))], -1) * (1 - ink[..., None])
        drawn = np.clip(thick * s["small"] - 1.1, 0, 1)[..., None]                       # the smallest drops: colour only
        veil = pm * (1 - np.clip(solid * 2, 0, 1) * drawn[..., 0])[..., None]            # smoke and light around the thing
        body = body[..., None] * drawn
        pm = ink * body + veil * (1 - body)
    pm = S.box_down(pm, k // scale)
    x, y = (pad + wrap) * scale, pad * scale
    return S.unpremultiply(pm[y:y + height * scale, x:x + width * scale])
