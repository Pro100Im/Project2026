"""Repaints the sprites of the game in the look of the main menu.

The pack gives the shape, a local image model gives the paint, compose.py joins them. The result replaces the sprite
in place, twice the size at twice the pixels per unit, so nothing in the game has to change.

    python Tools/Repaint/repaint.py key     Warrior --seeds 1,2,3           units first: a big painting of one frame
    python Tools/Repaint/repaint.py key     Warrior --frame 24 --seeds 1    the same for a pose far from the key frame
    python Tools/Repaint/repaint.py paint   Castle House1 [--seeds 1,2,3]   pictures for the painter (paint.py must run)
    python Tools/Repaint/repaint.py compose Castle House1 [--seeds 1,2,3]   final sprites into the work folder
    python Tools/Repaint/repaint.py install Castle House1                   copy the chosen ones into the project
    python Tools/Repaint/repaint.py solid   Pig Skull       imported .aseprite units: no pinholes after BC7, install again
    python Tools/Repaint/repaint.py icons                   mipmaps for the pictures that windows show as icons

Effects (entries with "fx") need no painter: effects.py draws them from the pack's frames, so only compose and install.

What to paint and how is listed in repaint_manifest.json. Untouched originals are kept in Tools/Repaint/source.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aseprite_io as A                                                                 # noqa: E402
import compose as M                                                                     # noqa: E402
import drawn as D                                                                       # noqa: E402
import effects as F                                                                     # noqa: E402
import motion as V                                                                      # noqa: E402
import paint as P                                                                       # noqa: E402
import palette as C                                                                     # noqa: E402
import sheets as S                                                                      # noqa: E402
import unity_meta as U                                                                  # noqa: E402
from shapes import FlatShape, SoftShape, effect_mask, window                                         # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SOURCE = os.path.join(HERE, "source")
RAW = os.path.join(P.WORK, "raw")
OUT = os.environ.get("REPAINT_OUT", os.path.join(P.WORK, "out"))
SCALE = 2                                       # final size against the pack
GREY = (150, 150, 150)
MAX_PIXELS = 1000 * 1000                        # the model works best up to one megapixel
PROCESSES = max((os.cpu_count() or 4) - 4, 2)   # the rest is for the painter and Unity
HAND = "strong"                                 # how much it is drawn by hand: a level of drawn.py, None: soft paint
FAITHFUL = 0.27                                 # misfit of a painting that still shows the frame it was made from

STYLE = ("Redraw image 1 in the art style of image 2: hand-painted 2D fantasy game art, crisp dark outlines, "
         "soft painterly shading with subtle brush texture. ")
KEEP = (" Keep exactly the same shapes, layout, position, size and colors as image 1, add nothing new. "
        "Even daylight, no light rays, no glow. Plain flat grey background.")


def manifest():
    """Roots and entries. "like": name of another entry that fills in everything an entry does not say itself."""
    with open(os.path.join(HERE, "repaint_manifest.json"), encoding="utf-8") as f:
        data = json.load(f)
    sprites = data["sprites"]
    for name in sprites:
        while "like" in sprites[name]:
            entry = dict(sprites[name])
            sprites[name] = {**sprites[entry.pop("like")], **entry}
    return data["roots"], sprites


def icons():
    """{picture that windows show as an icon: whether it also stands in the world}"""
    with open(os.path.join(HERE, "repaint_manifest.json"), encoding="utf-8") as f:
        data = json.load(f)
    return {expand(path, data["roots"]): kind == "in the world too" for kind, paths in data["icons"].items() for path in paths}


def expand(path, roots):
    for name, folder in roots.items():
        path = path.replace("{" + name + "}", folder)
    return path


def clip_files(entry, roots):
    """(picture with the shape, picture to replace) of every clip. A clip is a name for the {clip} of the entry's paths, or
    a whole path when it lies elsewhere."""
    shape, target = entry.get("shape", entry.get("target")), entry.get("target")
    return [tuple(expand(clip if "/" in clip else path.replace("{clip}", clip), roots) for path in (shape, target))
            for clip in entry.get("clips", ())]


def cells(rgba, w, h):
    """Frames of a sheet, row by row."""
    assert rgba.shape[0] % h == 0 and rgba.shape[1] % w == 0, rgba.shape
    return [rgba[y:y + h, x:x + w] for y in range(0, rgba.shape[0], h) for x in range(0, rgba.shape[1], w)]


def original(path):
    """Path of the untouched pack file. The first call for a file copies it, with its .meta, into source/."""
    path = os.path.relpath(os.path.join(ROOT, path), ROOT)
    keep = os.path.join(SOURCE, os.path.relpath(path, os.path.join("Assets", "Sources")) if path.startswith("Assets") else path)
    if not os.path.exists(keep):
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, path), keep)
        shutil.copy2(os.path.join(ROOT, path) + ".meta", keep + ".meta.txt")             # .txt: git and Unity see no meta
    return keep


def table(names):
    return {k: v for name in names.split("+") for k, v in getattr(C, name).items()}


def icon_shape(rgba, n):
    """A small icon with a white or black rim one pixel wide: enlarged, with the outline of the pack instead of the rim."""
    solid = rgba[..., 3] > 127
    near = np.pad(solid, 1)
    edge = solid & ~(near[:-2, 1:-1] & near[2:, 1:-1] & near[1:-1, :-2] & near[1:-1, 2:])
    light = rgba[..., :3].astype(int).mean(-1)
    out = rgba.copy()
    out[edge & ((light > 235) | (light < 45)), :3] = C.rgb(C.OUTLINE)
    rgb = np.asarray(Image.fromarray(out[..., :3]).resize((out.shape[1] * n, out.shape[0] * n), Image.BICUBIC))
    alpha = Image.fromarray((solid * 255).astype(np.uint8)).resize((out.shape[1] * n, out.shape[0] * n), Image.BICUBIC)
    return np.dstack([rgb, np.where(np.asarray(alpha) > 127, 255, 0).astype(np.uint8)])


def effect_of(entry, rgba, frame=0):
    """Mask of the arcs, fire and foam of a picture; None without them. "effect" is one set of colours or a list; a set
    may be for some frames only."""
    e = entry.get("effect")
    sets = [s for s in (e if isinstance(e, list) else [e] if e else []) if frame in s.get("frames", [frame])]
    return np.any([effect_mask(rgba, s["colors"], s["open"], s.get("tails", True)) for s in sets], 0) if sets else None


def style(name, k):
    path = os.path.join(RAW, "style", f"{name}_x{k}.png")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = Image.open(os.path.join(HERE, "style", name + ".png")).convert("RGB")
        im.resize((im.width * k // 16 * 16, im.height * k // 16 * 16), Image.LANCZOS).save(path)
    return path


class Still:
    """One picture that does not move. "also": other files that get the same picture. "base": another entry whose paint is
    used wherever both show the same in the pack, like the next level of a building; "at": where the base lies in it.
    "enlarge": for icons of 32 pixels: they are painted from a picture so many times larger.
    "figure": a function of figures.py draws the shape."""

    def __init__(self, name, entry, roots):
        self.name, self.entry, self._maps = name, entry, None
        self.target = expand(entry["target"], roots)
        self.also = [expand(p, roots) for p in entry.get("also", [])]
        if "figure" in entry:
            import figures
            rgba = getattr(figures, entry["figure"])()
        else:
            rgba = S.load(original(expand(entry.get("shape", entry["target"]), roots)))
        self.size_up = SCALE * entry.get("enlarge", 1)
        if "enlarge" in entry:
            rgba = icon_shape(rgba, entry["enlarge"])
        self.rgba = rgba
        self.base = None
        if "base" in entry:
            self.base = Still(entry["base"], manifest()[1][entry["base"]], roots)
            self.at = entry.get("at", [0, 0])
        regions = [(r["area"], table(r["palette"])) for r in entry.get("regions", [])]
        if entry.get("soft"):
            self.shape = SoftShape(rgba, table(entry["palette"]), regions,
                                   **{k: entry[k] for k in ("ink", "pebbles", "rims") if k in entry})
        else:
            self.shape = FlatShape(rgba, table(entry["palette"]), regions, effect=effect_of(entry, rgba),
                                   dots=entry.get("dots", ()), threads=[(t["area"], t["color"]) for t in entry.get("threads", [])])
        if self.shape.missing:
            print(f"{name}: colours without a menu version: {self.shape.missing}")

        # The painter sees only the part with the sprite, enlarged to about one megapixel. Sides are multiples of 16.
        ys, xs = np.nonzero(self.shape.solid)
        x0, y0, x1, y1 = xs.min() - 5, ys.min() - 5, xs.max() + 6, ys.max() + 6
        bw, bh = -(-(x1 - x0) // 16) * 16, -(-(y1 - y0) // 16) * 16
        x0, y0 = (x0 + x1 - bw) // 2, (y0 + y1 - bh) // 2
        self.box = int(x0), int(y0), int(x0 + bw), int(y0 + bh)
        self.k = max(k for k in (1, 2, 3, 4, 5, 6, 8) if k == 1 or bw * bh * k * k <= MAX_PIXELS)

    def paint(self, seeds):
        folder = os.path.join(RAW, self.name)
        os.makedirs(folder, exist_ok=True)
        source = os.path.join(folder, "in.png")
        S.on_background(self.shape.picture(self.box, self.k), GREY).save(source)
        refs = [style(n, k) for n, k in self.entry["look"]]
        return [P.submit({"image": source, "refs": refs, "prompt": STYLE + self.entry["prompt"] + KEEP, "seed": s,
                          "strength": self.entry.get("strength", 1.0), "out": os.path.join(folder, f"{s}.png")},
                         f"{self.name}_{s}") for s in seeds]

    def hand(self):
        """Settings of the hand and the wobble and strokes of the picture, for the box at compose scale. The paint of a
        base brings its own along."""
        s = D.settings(HAND, self.entry.get("kind", "still"), **self.entry.get("hand", {}))
        x0, y0, x1, y1 = self.box
        maps = D.make_maps((y1 - y0) * M.SS, (x1 - x0) * M.SS, M.SS, s)
        if self.base:
            maps = self._with_base(maps, self.base.hand()["maps"])
        return {"s": s, "maps": maps}

    def bend(self, mask):
        """A mask of the pack picture as it lies on the finished sprite: SCALE times larger, its edges wander like the lines
        of the drawing. For scripts that move parts of a sprite (Tools/TowerAnim, Tools/TownIdle)."""
        def large(a):
            return M.blur(np.repeat(np.repeat(a, M.SS, 0), M.SS, 1), 0.6 * M.SS)
        out = S.box_down(large(mask.astype(np.float32)), M.SS // SCALE)
        if self._maps is None:
            self._maps = self.hand()["maps"]
        part = D.warp(large(window(mask.astype(np.float32), self.box))[..., None], self._maps[..., 0], self._maps[..., 1])
        part = S.box_down(part[..., 0], M.SS // SCALE)
        x0, y0, x1, y1 = (v * SCALE for v in self.box)
        sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, out.shape[1]), min(y1, out.shape[0])
        out[sy0:sy1, sx0:sx1] = part[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
        return out

    def painted(self, seed):
        """The painting of the box at compose scale, floats."""
        x0, y0, x1, y1 = self.box
        size = (x1 - x0) * M.SS, (y1 - y0) * M.SS
        with Image.open(os.path.join(RAW, self.name, f"{seed}.png")) as im:
            own = floats(im.convert("RGB").resize(size, Image.LANCZOS))
        if self.base:
            dress = self.base.painted(self.base.entry["seed"])
            own = self._with_base(own, dress)
        return own

    def _with_base(self, own, other):
        """own, a map of this box, with the base's map of its box laid over the parts that are the same in the pack."""
        h, w = self.rgba.shape[:2]
        there = np.zeros((h, w, 4), np.int16) - 999
        bh, bw = self.base.rgba.shape[:2]
        x, y = self.at
        there[y:y + bh, x:x + bw] = self.base.rgba
        same = (np.abs(there - self.rgba).max(-1) <= 14) & (self.rgba[..., 3] > 127)
        share = M.blur(same.astype(np.float32), 1.6)                                     # single pixels do not count
        same = np.clip((share - 0.6) / 0.25, 0, 1)
        x0, y0, x1, y1 = self.box
        weight = window(same, self.box)
        weight = M.blur(np.repeat(np.repeat(weight, M.SS, 0), M.SS, 1), 0.8 * M.SS)[..., None]
        bx0, by0, bx1, by1 = self.base.box
        place = (x0 - x - bx0) * M.SS, (y0 - y - by0) * M.SS                             # this box seen from the base's
        moved = window(other, (*place, place[0] + own.shape[1], place[1] + own.shape[0]))
        known = window(np.ones(other.shape[:2], np.float32), (*place, place[0] + own.shape[1], place[1] + own.shape[0]))
        weight = weight * known[..., None]
        return own * (1 - weight) + moved * weight

    def compose(self, seed):
        painted = (np.clip(self.painted(seed), 0, 1) * 255 + 0.5).astype(np.uint8)
        layers, hand = self.shape.layers(self.box, M.SS, crisp=bool(HAND)), self.hand() if HAND else None
        part, shift = M.compose(layers, painted, GREY, SCALE, **self.entry.get("compose", {}), hand=hand)
        # The ground shadow may reach out of the painter's box: that part comes from the pack directly.
        w, h = self.shape.size
        whole = self.shape.layers((0, 0, w, h), M.SS, crisp=bool(HAND))
        out = S.unpremultiply(S.box_down(M.over(whole.get("effect"), whole["glass"]), M.SS // SCALE))
        x0, y0, x1, y1 = (v * SCALE for v in self.box)
        sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, w * SCALE), min(y1, h * SCALE)
        out[sy0:sy1, sx0:sx1] = part[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
        path = os.path.join(OUT, self.name, f"{seed}.png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(out).save(path)
        return path, shift

    def install(self):
        path = os.path.join(OUT, self.name, f"{self.entry['seed']}.png")
        size = Image.open(path).size
        for target in [self.target, *self.also]:
            kept = original(target) + ".meta.txt"                                        # keeps the pack's file: before it is replaced
            os.makedirs(os.path.dirname(os.path.join(ROOT, target)), exist_ok=True)
            shutil.copyfile(path, os.path.join(ROOT, target))
            if not os.path.exists(kept):                                                 # a file of Tools, not of Unity
                continue
            meta = U.scale_png_meta(open(kept, encoding="utf-8").read(), self.size_up, size)
            with open(os.path.join(ROOT, target) + ".meta", "w", encoding="utf-8", newline="\n") as f:
                f.write(U.icon_meta(meta, icons()[target]) if target in icons() else meta)
        return " ".join([self.target, *self.also])


class Plain:
    """Clouds, foam, magic: flat colours without an outline. Nothing to paint, they are only recoloured and enlarged."""
    also = ()
    size_up = SCALE

    def __init__(self, name, entry, roots):
        self.name, self.entry = name, entry
        self.target = expand(entry["target"], roots)
        rgba = S.load(original(expand(entry.get("shape", entry["target"]), roots)))
        self.shape = FlatShape(rgba, table(entry["palette"]), effect=rgba[..., 3] == 255, dots=entry.get("dots", ()), dot=5)
        if self.shape.missing:
            print(f"{name}: colours without a menu version: {self.shape.missing}")

    def compose(self, seed):
        w, h = self.shape.size
        layers = self.shape.layers((0, 0, w, h), M.SS, crisp=True)
        path = os.path.join(OUT, self.name, f"{seed}.png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(S.unpremultiply(S.box_down(M.over(layers["effect"], layers["glass"]), M.SS // SCALE))).save(path)
        return path, ""

    install = Still.install


class Unit:
    """An animated unit. A big painting of the key frame gives the look: its brushwork is carried over to the other frames
    (motion.py). All frames are also painted several at a time on common pages with the key painting as the example: that
    paint fills what the key frame has not got, like a raised sword. "figures": its side view is drawn by figures.py."""

    MARGIN = 5
    size_up = SCALE

    def __init__(self, name, entry, roots):
        self.name, self.entry = name, entry
        colors, drawn = table(entry["palette"]), []
        self.frames, self.files = [], []                                                 # frames: (file number, index, shape)
        if "figures" in entry:                                                           # a unit that the pack has not got
            import figures
            drawn = [figure for *_, figure in figures.frames(name, ["side"])]
            self.files.append((name + ".png", len(drawn)))
            pictures = [(0, i, figure.rgba) for i, figure in enumerate(drawn)]
        elif "aseprite" in entry:
            path = expand(entry["aseprite"], roots)
            self.source = A.read(original(path))
            self.files.append((path, len(self.source.frames)))
            pictures = [(0, i, f) for i, f in enumerate(self.source.frames)]
        else:
            pictures = []
            for source, target in clip_files(entry, roots):
                frames = cells(S.load(original(source)), *entry["frame"])
                pictures += [(len(self.files), i, f) for i, f in enumerate(frames)]
                self.files.append((target, len(frames)))
        missing = set()
        for file, i, rgba in pictures:
            effect = drawn[i].effect if drawn else effect_of(entry, rgba, len(self.frames))
            shape = FlatShape(rgba, colors, effect=effect, dots=entry.get("dots", ()), dot=entry.get("dot", 4))
            missing |= set(shape.missing)
            self.frames.append((file, i, shape))
        if missing:
            print(f"{name}: colours without a menu version: {sorted(missing)}")
        self.pages = self._layout()

    def _bounds(self, n):
        ys, xs = np.nonzero(self.frames[n][2].solid)
        return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(ys) else (0, 0, 16, 16)

    def _box(self, n, cw, ch):
        x0, y0, x1, y1 = self._bounds(n)
        x, y = (x0 + x1 - cw) // 2, (y0 + y1 - ch) // 2
        return x, y, x + cw, y + ch

    def _layout(self):
        """Pages of frames: (scale, columns, cell width, cell height, [frame numbers]). Similar sizes go together."""
        sizes = {}
        for n in range(len(self.frames)):
            x0, y0, x1, y1 = self._bounds(n)
            sizes[n] = tuple(-(-(v + 2 * self.MARGIN) // 16) * 16 for v in (x1 - x0, y1 - y0))
        k = self.entry.get("scale", 4)
        order, pages = sorted(sizes, key=lambda n: (sizes[n][0] * sizes[n][1] > 1.6 * min(a * b for a, b in sizes.values()), n)), []
        while order:
            page, best = [], None
            for n in order:
                cells = page + [n]
                cw, ch = (max(sizes[c][i] for c in cells) for i in (0, 1))
                # Nearly square and without empty cells: the painter likes to fill an empty one with a hero of its own.
                cols = min(range(1, len(cells) + 1), key=lambda c: abs(np.log(c * cw / (-(-len(cells) // c) * ch) / 1.2)) +
                           0.5 * (-len(cells) % c))
                if cols * cw * -(-len(cells) // cols) * ch * k * k > MAX_PIXELS and page:
                    break
                page, best = cells, (k, cols, cw, ch, cells)
            pages.append(best)
            order = order[len(page):]
        return pages

    def paint_key(self, seeds, frame=None):
        """A big painting of one frame. Choose the best seed and write it to the manifest: key_seed, or for a pose that
        the key frame does not cover "anchors": {frame: seed}. An anchor is painted after the example of the key, one with
        a description of its own in "things": {frame: prompt} (a broken club, a thrown bone) like a key."""
        frame = self.entry["key"] if frame is None else frame
        folder, name = os.path.join(RAW, self.name), "key" if frame == self.entry["key"] else f"anchor{frame}"
        os.makedirs(folder, exist_ok=True)
        box, k = self._box(frame, *self._key_size(frame)), 8
        while (box[2] - box[0]) * (box[3] - box[1]) * k * k > MAX_PIXELS:
            k -= 1
        source = os.path.join(folder, f"{name}_in.png")
        S.on_background(self.frames[frame][2].picture(box, k), GREY).save(source)
        thing = self.entry.get("things", {}).get(str(frame))                             # a frame without the unit itself
        if name == "key" or thing:
            refs, prompt = [style(n, z) for n, z in self.entry["look"]], STYLE + (thing or self.entry["prompt"]) + KEEP
            strength = self.entry.get("strength", 1.0)
        else:
            refs, prompt = [os.path.join(folder, f"key_{self.entry['key_seed']}.png")], self._page_prompt(1)
            strength = self.entry.get("page_strength", 0.8)
        for s in seeds:
            P.submit({"image": source, "refs": refs, "prompt": prompt, "seed": s, "strength": strength,
                      "out": os.path.join(folder, f"{name}_{s}.png")}, f"{self.name}_{name}_{s}")
        return k

    def _page_prompt(self, count):
        what = "an animation frame" if count == 1 else f"a sprite sheet with {count} animation frames"
        return (f"Image 1 is {what} of one character in different poses. Repaint image 1 with the brushwork, colors, "
                f"outlines and lighting of image 2. {self.entry['prompt']} Keep exactly the same poses, shapes, positions "
                "and sizes as in image 1, add nothing new. Plain flat grey background.")

    def _key_size(self, frame):
        x0, y0, x1, y1 = self._bounds(frame)
        return tuple(-(-(v + 2 * self.MARGIN) // 16) * 16 for v in (x1 - x0, y1 - y0))

    def paint(self, seeds):
        folder = os.path.join(RAW, self.name)
        key = os.path.join(folder, f"key_{self.entry['key_seed']}.png")
        for p, (k, cols, cw, ch, cells) in enumerate(self.pages):
            rows = -(-len(cells) // cols)
            sheet = Image.new("RGB", (cols * cw * k, rows * ch * k), GREY)
            for c, n in enumerate(cells):
                picture = S.on_background(self.frames[n][2].picture(self._box(n, cw, ch), k), GREY)
                sheet.paste(picture, (c % cols * cw * k, c // cols * ch * k))
            source = os.path.join(folder, f"page{p}_in.png")
            sheet.save(source)
            prompt = self._page_prompt(len(cells))
            for s in seeds:
                P.submit({"image": source, "refs": [key], "prompt": prompt, "seed": s,
                          "strength": self.entry.get("page_strength", 0.78),
                          "out": os.path.join(folder, f"page{p}_{s}.png")}, f"{self.name}_page{p}_{s}")

    def _own(self, n, seeds, box):
        """The frame's own painting at compose scale, the best one of all seeds, and its misfit."""
        page, cell = next((p, c) for p, page in enumerate(self.pages) for c, m in enumerate(page[4]) if m == n)
        k, cols, cw, ch, cells = self.pages[page]
        x, y, best = cell % cols * cw * k, cell // cols * ch * k, None
        near = self._box(n, cw, ch)
        for s in seeds:
            path = os.path.join(RAW, self.name, f"page{page}_{s}.png")
            if not os.path.exists(path):
                continue
            with Image.open(path) as im:
                if im.size != (cols * cw * k, -(-len(cells) // cols) * ch * k):          # painted for an older layout
                    continue
                part = im.convert("RGB").crop((x, y, x + cw * k, y + ch * k))
            # The freest painting that still shows the right thing; when all are wrong, the least wrong one.
            error = V.misfit(self.frames[n][2], near, part, GREY)
            rank = (0, -error) if error <= FAITHFUL else (1, error)
            if best is None or rank < best[2]:
                best = error, part, rank
        if best is None:                                                                 # not painted: the flat colours
            return S.on_background(self.frames[n][2].picture(box, M.SS), GREY), None
        return self._place(best[1], near, box), best[0]

    @staticmethod
    def _place(picture, near, box):
        """A painting of the area `near` on a grey canvas of the area `box`, at compose scale."""
        out = Image.new("RGB", ((box[2] - box[0]) * M.SS, (box[3] - box[1]) * M.SS), GREY)
        size = (near[2] - near[0]) * M.SS, (near[3] - near[1]) * M.SS
        out.paste(picture.resize(size, Image.LANCZOS), ((near[0] - box[0]) * M.SS, (near[1] - box[1]) * M.SS))
        return out

    def _tones_of_guests(self, known, seeds, box, settings):
        """Flat tones for what the known shapes have not got: goods on a shoulder, a blade, a book."""
        def colors(shape):
            """{menu colour: pixels} of the body without its outline."""
            out = {}
            for i, count in enumerate(np.bincount(shape.body.ravel(), minlength=len(shape.colors))):
                if count and shape.colors[i][3] == 255 and tuple(shape.colors[i][:3]) != C.rgb(C.OUTLINE):
                    out[tuple(shape.mapped[i][:3])] = out.get(tuple(shape.mapped[i][:3]), 0) + int(count)
            return out

        used, seen, tones = [colors(f[2]) for f in self.frames], {c for shape in known for c in colors(shape)}, []
        while True:
            new = [sum(v for c, v in frame.items() if c not in seen) for frame in used]
            n = int(np.argmax(new))
            if new[n] < 12:                                                              # pack pixels: a glint, not a thing
                return tones
            shape, guests = self.frames[n][2], {c for c in used[n] if c not in seen}
            layers, paint = shape.layers(box, M.SS), np.asarray(self._own(n, seeds, box)[0])
            soft, _ = M.compose(layers, paint, GREY, M.SS, **settings)
            rows = [i for i, c in enumerate(shape.mapped) if tuple(c[:3]) in guests and shape.colors[i][3] == 255]
            part = np.isin(shape.labels(box, M.SS), rows) & (soft[..., 3] == 255) & (layers["line"] < 0.3)
            tones.append(D.tones_of(floats(soft[..., :3]), part, min(len(guests) + 1, 5)))
            seen |= guests

    def compose(self, seeds):
        solid = [self._bounds(n) for n in range(len(self.frames))]                       # one box for all frames
        x0, y0 = (min(b[i] for b in solid) - self.MARGIN for i in (0, 1))
        x1, y1 = (max(b[i] for b in solid) + self.MARGIN for i in (2, 3))
        box = x0, y0, x0 + (x1 - x0 + 1) // 2 * 2, y0 + (y1 - y0 + 1) // 2 * 2
        keys = []
        for frame, seed in [(self.entry["key"], self.entry["key_seed"])] + \
                           [(int(f), s) for f, s in self.entry.get("anchors", {}).items()]:
            name = "key" if not keys else f"anchor{frame}"
            with Image.open(os.path.join(RAW, self.name, f"{name}_{seed}.png")) as im:
                paint = floats(self._place(im.convert("RGB"), self._box(frame, *self._key_size(frame)), box))
            shape = self.frames[frame][2]
            paint = V.tint(paint, shape, keys[0][1], keys[0][0], box, M.SS) if keys else paint
            keys.append((shape, paint, V.small(shape, box)))
        settings, hand = {"lock": 0.35, **self.entry.get("compose", {})}, None
        if HAND:
            # One set of wobbles, strokes and flat tones for all frames, made on the key frame.
            # No cracks: they are made anew in every picture and would jump about.
            s = D.settings(HAND, self.entry.get("kind", "unit"), **{**self.entry.get("hand", {}), "cracks": 0})
            key = keys[0][0]
            soft, _ = M.compose(key.layers(box, M.SS), (keys[0][1] * 255 + 0.5).astype(np.uint8), GREY, M.SS, **settings)
            solid, soft, line = soft[..., 3] == 255, floats(soft[..., :3]), key.layers(box, M.SS)["line"]
            # A small material (a trunk under its crown) gets tones of its own: a table of palette.py or pack colours.
            label, tones, rest = key.labels(box, M.SS), [], solid & (line < 0.3)
            for name, count in self.entry.get("tones", {}).items():
                known = {C.rgb(h) for h in (name.split() if name[0] == "#" else getattr(C, name))}
                part = rest & np.isin(label, [i for i, c in enumerate(key.colors) if tuple(int(v) for v in c[:3]) in known])
                tones.append(D.tones_of(soft, part, count))
                rest &= ~part
            tones += self._tones_of_guests([key], seeds, box, settings)
            tones = [v for v in (D.tones_of(soft, rest, s["tones"]), *tones) if v is not None]
            angle = D.direction(soft, M.SS) if self.entry.get("kind") == "plant" else None
            hand = {"s": s, "maps": D.make_maps(*line.shape, M.SS, s, angle=angle), "follow": False,
                    "tones": np.concatenate(tones) if tones else None}
            hand["flat"] = soft
            if hand["tones"] is not None:
                hand["flat"] = D.flatten(hand["flat"], hand["tones"], s["smooth"] * M.SS)
        jobs = [(keys, self.frames[n][2], self._own(n, seeds, box), box, settings, hand)
                for n in range(len(self.frames))]
        with ProcessPoolExecutor(min(PROCESSES, len(jobs))) as pool:
            done = list(pool.map(finish_frame, *zip(*jobs)))
        folder = os.path.join(OUT, self.name)
        os.makedirs(folder, exist_ok=True)
        for f, (path, count) in enumerate(self.files):
            strip = np.concatenate([done[n][0] for n in range(len(self.frames)) if self.frames[n][0] == f], 1)
            name = os.path.splitext(os.path.basename(path))[0] + ".png"
            Image.fromarray(strip).save(os.path.join(folder, name))
        note = " ".join(f"{n}:{own:.2f}" + ("" if j[2][1] is None else f"/{j[2][1]:.2f}")
                        for n, ((_, own), j) in enumerate(zip(done, jobs)))
        return folder, "own paint share / its misfit: " + note

    def install(self):
        folder = os.path.join(OUT, self.name)
        for path, count in self.files:
            strip = np.asarray(Image.open(os.path.join(folder, os.path.splitext(os.path.basename(path))[0] + ".png")))
            target = os.path.join(ROOT, path)
            meta = open(original(path) + ".meta.txt", encoding="utf-8").read()
            if path.endswith(".aseprite"):
                w = strip.shape[1] // count
                A.write(target, self.source, [strip[:, i * w:(i + 1) * w].copy() for i in range(count)])
                meta = U.scale_aseprite_meta(meta, self.size_up, self.entry.get("atlas", 2048), self.entry.get("pivot"))
            else:
                with Image.open(original(path)) as im:                                   # a sheet of several rows
                    strip = np.concatenate(np.split(strip, im.height * self.size_up // strip.shape[0], 1), 0)
                Image.fromarray(strip).save(target)
                if self.size_up == 1:                                                    # the cursor: only its look changes
                    continue
                meta = U.scale_png_meta(meta, self.size_up, (strip.shape[1], strip.shape[0]))
                if path in icons():
                    meta = U.icon_meta(meta, icons()[path])
            with open(target + ".meta", "w", encoding="utf-8", newline="\n") as f:
                f.write(meta)
        return f"{len(self.files)} files"


class Effect:
    """An animated effect or a trail, drawn by effects.py alone. "clips": the sheets, "fx": size of their frames or "rects"
    where they differ: every sprite of the .meta is a frame then. "light": {"frames": [...]}: frames that are light in the
    air, without an outline, and what else is different for them. "scale": more than SCALE for what prefabs enlarge."""

    def __init__(self, name, entry, roots):
        self.name, self.entry, self.files, self.frames = name, entry, [], []
        self.size_up = entry.get("scale", SCALE)
        if "aseprite" in entry:
            path = expand(entry["aseprite"], roots)
            self.source = A.read(original(path))
            pictures = [(path, self.source.frames)]
        else:
            pictures = [(target, self._cut(original(source))) for source, target in clip_files(entry, roots)]
        for path, frames in pictures:
            self.files.append((path, len(frames)))
            self.frames += frames
        if "tones" in entry:
            self.frames = F.posterize(self.frames, *entry["tones"])

    def _cut(self, path):
        rgba = S.load(path)
        if self.entry["fx"] != "rects":
            return cells(rgba, *self.entry["fx"])
        self.size, self.rects = rgba.shape[:2], U.rects(open(path + ".meta.txt", encoding="utf-8").read())
        return [rgba[self.size[0] - y - h:self.size[0] - y, x:x + w] for x, y, w, h in self.rects]

    def compose(self, seed):
        colors = table(self.entry["palette"]) if "palette" in self.entry else {}
        missing = C.strangers(sorted({h for f in self.frames for h in C.unknown(S.palette(f)[0], colors)}), colors)
        with ProcessPoolExecutor(min(PROCESSES, len(self.frames))) as pool:
            n = len(self.frames)
            light = {**self.entry, "dense": 2, "line": [], **self.entry.get("light", {})}
            entries = [light if i in light.get("frames", ()) else self.entry for i in range(n)]
            done = list(pool.map(F.draw, self.frames, [colors] * n, entries, [self.size_up] * n, [seed] * n))
        folder = os.path.join(OUT, self.name)
        os.makedirs(folder, exist_ok=True)
        if self.entry["fx"] == "rects":
            sheet = np.zeros((self.size[0] * self.size_up, self.size[1] * self.size_up, 4), np.uint8)
            for (x, y, w, h), frame in zip(self.rects, done):
                top = (self.size[0] - y - h) * self.size_up
                sheet[top:top + h * self.size_up, x * self.size_up:(x + w) * self.size_up] = frame
            done = [sheet]
        for path, count in self.files:
            Image.fromarray(np.concatenate(done[:count], 1)).save(
                os.path.join(folder, os.path.splitext(os.path.basename(path))[0] + ".png"))
            done = done[count:]
        return folder, f"kept colours: {missing}" if colors and missing else ""

    install = Unit.install


def floats(image):
    return np.asarray(image).astype(np.float32) / 255


def finish_frame(keys, shape, own, box, settings, hand=None):
    """Final frame (whole canvas, SCALE times the pack) and the share of its body painted from the page."""
    own, small = V.tint(floats(own[0]), shape, keys[0][1], keys[0][0], box, M.SS), V.small(shape, box)
    near = sorted(keys, key=lambda key: V.distance(key[2], small))[:2] if len(keys) > 2 else keys
    paint, share, maps = min((V.carry(key, paint, small, own, M.SS, hand and hand["maps"]) for _, paint, key in near),
                             key=lambda r: r[1])
    if hand:                                                 # a small patch must not jump from one flat tone to another
        flat = hand.pop("flat")
        hand["settle"] = lambda tone: V.tint(tone, shape, flat, keys[0][0], box, M.SS, np.mean)
    layers = shape.layers(box, M.SS, crisp=hand is not None)
    part, _ = M.compose(layers, (np.clip(paint, 0, 1) * 255 + 0.5).astype(np.uint8), GREY, SCALE,
                        **settings, hand=hand and {**hand, "maps": maps})
    w, h = shape.size
    whole = shape.layers((0, 0, w, h), M.SS, crisp=hand is not None)            # shadow and arcs outside the box
    out = S.unpremultiply(S.box_down(M.over(whole["effect"], whole["glass"]), M.SS // SCALE))
    x0, y0, x1, y1 = (v * SCALE for v in box)
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, w * SCALE), min(y1, h * SCALE)
    out[sy0:sy1, sx0:sx1] = part[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
    return out, share


def close_pinholes(units):
    """unity/SolidAlpha.cs changes the composed frames of units that are installed and imported. It needs the open editor."""
    with tempfile.TemporaryDirectory() as folder:
        sheets, wide = [], 16384                                                        # Unity's limit for a texture
        for unit in units:
            (path, count), = unit.files
            strip = os.path.join(OUT, unit.name, os.path.splitext(os.path.basename(path))[0] + ".png")
            frames = np.split(np.asarray(Image.open(strip)), count, 1)
            columns = min(wide // frames[0].shape[1], count)
            frames += [np.zeros_like(frames[0])] * (-count % columns)
            sheet = os.path.join(folder, unit.name + ".png")
            Image.fromarray(np.concatenate([np.concatenate(frames[i:i + columns], 1)
                                            for i in range(0, len(frames), columns)])).save(sheet, compress_level=1)
            sheets.append((path, sheet.replace("\\", "/"), str(columns), strip, count))
        script = os.path.join(HERE, "unity", "SolidAlpha.cs")
        answer = subprocess.run([os.path.expandvars(r"%LOCALAPPDATA%\Unity\bin\unity.exe"), "command", "script", "run",
                                 "--no-banner", "--file", script, "--entry", "SolidAlpha.Fix",
                                 "--args", json.dumps([list(column) for column in zip(*(s[:3] for s in sheets))])],
                                cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
        if not answer.startswith("result:"):
            sys.exit(answer)
        for _, sheet, columns, strip, count in sheets:
            with Image.open(sheet) as im:
                rows = np.split(np.asarray(im.convert("RGBA")), -(-count // int(columns)))
            frames = [frame for row in rows for frame in np.split(row, int(columns), 1)]
            Image.fromarray(np.concatenate(frames[:count], 1)).save(strip)
    return answer.splitlines()[0]


def set_icons():
    for path, in_world in icons().items():
        with open(os.path.join(ROOT, path) + ".meta", "r+", encoding="utf-8", newline="") as f:
            text = f.read()
            f.seek(0)
            f.write(U.icon_meta(text, in_world))
            f.truncate()
    return f"{len(icons())} icons"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("key", "paint", "compose", "install", "solid", "icons"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--seeds", help="comma separated; the seed of the manifest when omitted")
    parser.add_argument("--frame", type=int, help="with key: paint this frame as an anchor for its pose")
    parser.add_argument("--hand", help="light, middle, strong, or none for soft paint")
    args = parser.parse_args()
    if args.hand:
        global HAND
        HAND = None if args.hand == "none" else args.hand
    roots, sprites = manifest()
    if args.action == "icons":
        print(set_icons())
        return
    if args.action == "solid":
        print(close_pinholes([Unit(name, sprites[name], roots) for name in args.names]))
        return
    for name in args.names:
        entry = sprites[name]
        item = (Unit if "key" in entry else Effect if "fx" in entry else Plain if entry.get("plain") else Still)(name, entry, roots)
        seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else entry.get("seeds", [entry.get("seed")])
        if args.action == "key":
            print(f"{name}: key frame queued, painter's scale {item.paint_key(seeds, args.frame)}")
        elif args.action == "paint":
            item.paint(seeds)
            size = f"{len(item.pages)} pages" if "key" in entry else f"painter's scale {item.k}, box {item.box}"
            print(f"{name}: queued with seeds {seeds}, {size}")
        elif args.action == "compose":
            for s in [seeds] if "key" in entry else seeds:
                print(name, *item.compose(s))
        else:
            print(name, "->", item.install())


if __name__ == "__main__":
    main()
