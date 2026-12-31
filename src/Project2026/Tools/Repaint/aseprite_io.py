"""Reads .aseprite files into flat frames and writes repainted frames back.

Only what the pack uses: RGBA, normal blending. The writer keeps frame order, durations and tags, puts everything on
one layer and scales the canvas, so the Unity importer (merged frames, pivot in canvas space) keeps every sprite id,
clip name and pivot.
"""
import struct
import zlib

import numpy as np

LAYER, CEL, PROFILE, TAGS, PALETTE, OLD_PALETTE, USER_DATA = 0x2004, 0x2005, 0x2007, 0x2018, 0x2019, 0x0004, 0x2020


class Aseprite:
    """frames: list of HxWx4 uint8, durations in ms, tags: [(name, first, last)], raw_tags: chunks to copy as is."""


def _chunks(data):
    """(frame, duration, type, payload) for every chunk of the file."""
    frames = struct.unpack_from("<H", data, 6)[0]
    pos = 128
    for f in range(frames):
        size, magic, old, duration, _, new = struct.unpack_from("<IHHH2sI", data, pos)
        assert magic == 0xF1FA
        p = pos + 16
        for _ in range(new or old):
            csize, ctype = struct.unpack_from("<IH", data, p)
            yield f, duration, ctype, data[p + 6:p + csize]
            p += csize
        pos += size


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, count, w, h, depth = struct.unpack_from("<HHHHH", data, 4)
    assert magic == 0xA5E0 and depth == 32, path
    ase = Aseprite()
    ase.size, ase.header = (w, h), data[:128]
    ase.durations, ase.tags, ase.raw_tags, ase.raw_first = [0] * count, [], [], []
    layers, cels, last = [], {}, None
    for f, duration, ctype, c in _chunks(data):
        ase.durations[f] = duration
        if ctype == LAYER:
            flags, kind, level, _, _, blend, opacity = struct.unpack_from("<HHHHHHB", c)
            parent = next((l for l in reversed(layers) if l["level"] == level - 1), None) if level else None
            visible = bool(flags & 1) and (parent is None or parent["visible"])
            assert kind in (0, 1) and (kind == 1 or blend == 0), f"{path}: layer kind {kind}, blend {blend}"
            layers.append({"kind": kind, "level": level, "visible": visible,
                           "opacity": opacity if data[14] & 1 else 255})
        elif ctype == CEL:
            layer, x, y, opacity, kind, z = struct.unpack_from("<HhhBHh", c)
            assert z == 0, f"{path}: z-index is not supported"
            if kind == 1:
                cels[f, layer] = cels[struct.unpack_from("<H", c, 16)[0], layer]
            else:
                cw, ch = struct.unpack_from("<HH", c, 16)
                raw = c[20:] if kind == 0 else zlib.decompress(c[20:])
                cels[f, layer] = x, y, opacity, np.frombuffer(raw, np.uint8).reshape(ch, cw, 4)
        elif ctype == TAGS:
            p = 10
            for _ in range(struct.unpack_from("<H", c)[0]):
                first, end = struct.unpack_from("<HH", c, p)
                n = struct.unpack_from("<H", c, p + 17)[0]
                ase.tags.append((c[p + 19:p + 19 + n].decode("utf-8"), first, end))
                p += 19 + n
            ase.raw_tags.append((ctype, c))
        elif ctype == USER_DATA and last in (TAGS, USER_DATA) and ase.raw_tags:
            ase.raw_tags.append((ctype, c))
        elif ctype in (PROFILE, PALETTE, OLD_PALETTE) and f == 0:
            ase.raw_first.append((ctype, c))
        last = ctype

    ase.frames = []
    for f in range(count):
        out = np.zeros((h, w, 4), np.float32)                       # premultiplied
        for i, layer in enumerate(layers):
            if layer["kind"] or not layer["visible"] or (f, i) not in cels:
                continue
            x, y, opacity, px = cels[f, i]
            x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + px.shape[1], w), min(y + px.shape[0], h)
            if x0 >= x1 or y0 >= y1:
                continue
            top = px[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255
            a = top[..., 3:] * (opacity / 255) * (layer["opacity"] / 255)
            view = out[y0:y1, x0:x1]
            view[..., :3] = top[..., :3] * a + view[..., :3] * (1 - a)
            view[..., 3:] = a + view[..., 3:] * (1 - a)
        a = out[..., 3:]
        rgb = np.where(a > 0, out[..., :3] / np.maximum(a, 1e-6), 0)
        ase.frames.append((np.concatenate([rgb, a], -1) * 255 + 0.5).astype(np.uint8))
    return ase


def write(path, source, frames):
    """Writes frames with the durations and tags of the source file. Every frame has the same size."""
    h, w = frames[0].shape[:2]
    assert len(frames) == len(source.durations)

    def chunk(ctype, payload):
        return struct.pack("<IH", len(payload) + 6, ctype) + payload

    body = b""
    for i, px in enumerate(frames):
        assert px.shape == (h, w, 4) and px.dtype == np.uint8
        chunks = []
        if i == 0:
            chunks += [chunk(t, c) for t, c in source.raw_first]
            name = b"Painted"
            chunks.append(chunk(LAYER, struct.pack("<HHHHHHB3xH", 3, 0, 0, 0, 0, 0, 255, len(name)) + name))
            chunks += [chunk(t, c) for t, c in source.raw_tags]
        ys, xs = np.nonzero(px[..., 3])
        if len(ys):
            x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
            part = px[y0:y1, x0:x1].copy()
            part[part[..., 3] == 0] = 0
            chunks.append(chunk(CEL, struct.pack("<HhhBHh5xHH", 0, x0, y0, 255, 2, 0, x1 - x0, y1 - y0) +
                                zlib.compress(part.tobytes(), 9)))
        data = b"".join(chunks)
        body += struct.pack("<IHHH2xI", len(data) + 16, 0xF1FA, len(chunks), source.durations[i], len(chunks)) + data

    header = bytearray(source.header)
    struct.pack_into("<IHHHH", header, 0, 128 + len(body), 0xA5E0, len(frames), w, h)
    with open(path, "wb") as f:
        f.write(bytes(header) + body)
