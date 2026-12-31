"""Repaints the sprites of the game in the look of the main menu.

The pack gives the shape, a local image model gives the paint, compose.py joins them. The result replaces the sprite
in place, twice the size at twice the pixels per unit, so nothing in the game has to change.

    python Tools/Repaint/repaint.py key     Warrior --seeds 1,2,3           units first: a big painting of one frame
    python Tools/Repaint/repaint.py key     Warrior --frame 24 --seeds 1    the same for a pose far from the key frame
    python Tools/Repaint/repaint.py paint   Castle House1 [--seeds 1,2,3]   pictures for the painter (paint.py must run)
    python Tools/Repaint/repaint.py compose Castle House1 [--seeds 1,2,3]   final sprites into the work folder
    python Tools/Repaint/repaint.py install Castle House1                   copy the chosen ones into the project

What to paint and how is listed in repaint_manifest.json. Untouched originals are kept in Tools/Repaint/source.
"""
import argparse
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aseprite_io as A                                                                 # noqa: E402
import compose as M                                                                     # noqa: E402
import motion as V                                                                      # noqa: E402
import paint as P                                                                       # noqa: E402
import palette as C                                                                     # noqa: E402
import sheets as S                                                                      # noqa: E402
import unity_meta as U                                                                  # noqa: E402
from shapes import FlatShape, SoftShape, effect_mask                                                 # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SOURCE = os.path.join(HERE, "source")
RAW = os.path.join(P.WORK, "raw")
OUT = os.path.join(P.WORK, "out")
SCALE = 2                                       # final size against the pack
GREY = (150, 150, 150)
MAX_PIXELS = 1000 * 1000                        # the model works best up to one megapixel
PROCESSES = max((os.cpu_count() or 4) - 4, 2)   # the rest is for the painter and Unity
FAITHFUL = 0.27                                 # misfit of a painting that still shows the frame it was made from

STYLE = ("Redraw image 1 in the art style of image 2: hand-painted 2D fantasy game art, crisp dark outlines, "
         "soft painterly shading with subtle brush texture. ")
KEEP = (" Keep exactly the same shapes, layout, position, size and colors as image 1, add nothing new. "
        "Even daylight, no light rays, no glow. Plain flat grey background.")


def manifest():
    with open(os.path.join(HERE, "repaint_manifest.json"), encoding="utf-8") as f:
        data = json.load(f)
    return data["roots"], data["sprites"]


def expand(path, roots):
    for name, folder in roots.items():
        path = path.replace("{" + name + "}", folder)
    return path


def original(path):
    """Path of the untouched pack file. The first call for a file copies it, with its .meta, into source/."""
    keep = os.path.join(SOURCE, os.path.relpath(os.path.join(ROOT, path), os.path.join(ROOT, "Assets", "Sources")))
    if not os.path.exists(keep):
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, path), keep)
        shutil.copy2(os.path.join(ROOT, path) + ".meta", keep + ".meta.txt")             # .txt: git and Unity see no meta
    return keep


def table(names):
    return {k: v for name in names.split("+") for k, v in getattr(C, name).items()}


def style(name, k):
    path = os.path.join(RAW, "style", f"{name}_x{k}.png")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = Image.open(os.path.join(HERE, "style", name + ".png")).convert("RGB")
        im.resize((im.width * k // 16 * 16, im.height * k // 16 * 16), Image.LANCZOS).save(path)
    return path


class Still:
    """One picture that does not move."""

    def __init__(self, name, entry, roots):
        self.name, self.entry = name, entry
        self.target = expand(entry["target"], roots)
        rgba = S.load(original(expand(entry.get("shape", entry["target"]), roots)))
        kind = SoftShape if entry.get("soft") else FlatShape
        regions = [(r["area"], table(r["palette"])) for r in entry.get("regions", [])]
        self.shape = kind(rgba, table(entry["palette"]), regions)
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

    def compose(self, seed):
        painted = np.asarray(Image.open(os.path.join(RAW, self.name, f"{seed}.png")).convert("RGB"))
        part, shift = M.compose(self.shape.layers(self.box, M.SS), painted, GREY, SCALE, **self.entry.get("compose", {}))
        # The ground shadow may reach out of the painter's box: that part comes from the pack directly.
        w, h = self.shape.size
        whole = self.shape.layers((0, 0, w, h), M.SS)["glass"]
        out = S.unpremultiply(S.box_down(whole, M.SS // SCALE))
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
        meta = open(original(self.target) + ".meta.txt", encoding="utf-8").read()
        shutil.copyfile(path, os.path.join(ROOT, self.target))
        with open(os.path.join(ROOT, self.target) + ".meta", "w", encoding="utf-8", newline="\n") as f:
            f.write(U.scale_png_meta(meta, SCALE, size, mipmaps=True))
        return self.target


class Unit:
    """An animated unit. A big painting of the key frame gives the look: its brushwork is carried over to the other frames
    (motion.py). All frames are also painted several at a time on common pages with the key painting as the example: that
    paint fills what the key frame has not got, like a raised sword."""

    MARGIN = 5

    def __init__(self, name, entry, roots):
        self.name, self.entry = name, entry
        colors = table(entry["palette"])
        self.frames, self.files = [], []                                                 # frames: (file number, index, shape)
        if "aseprite" in entry:
            path = expand(entry["aseprite"], roots)
            self.source = A.read(original(path))
            self.files.append((path, len(self.source.frames)))
            pictures = [(0, i, f) for i, f in enumerate(self.source.frames)]
        else:
            fw, fh = entry["frame"]
            pictures = []
            for clip in entry["clips"]:
                rgba = S.load(original(expand(entry["shape"], roots).replace("{clip}", clip)))
                count = rgba.shape[1] // fw
                assert rgba.shape[0] == fh and rgba.shape[1] == count * fw, clip
                pictures += [(len(self.files), i, rgba[:, i * fw:(i + 1) * fw]) for i in range(count)]
                self.files.append((expand(entry["target"], roots).replace("{clip}", clip), count))
        missing = set()
        for file, i, rgba in pictures:
            e = entry.get("effect")
            shape = FlatShape(rgba, colors, effect=effect_mask(rgba, e["colors"], e["open"]) if e else None)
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
        the key frame does not cover "anchors": {frame: seed}. An anchor is painted after the example of the key."""
        frame = self.entry["key"] if frame is None else frame
        folder, name = os.path.join(RAW, self.name), "key" if frame == self.entry["key"] else f"anchor{frame}"
        os.makedirs(folder, exist_ok=True)
        box, k = self._box(frame, *self._key_size(frame)), 8
        while (box[2] - box[0]) * (box[3] - box[1]) * k * k > MAX_PIXELS:
            k -= 1
        source = os.path.join(folder, f"{name}_in.png")
        S.on_background(self.frames[frame][2].picture(box, k), GREY).save(source)
        if name == "key":
            refs, prompt = [style(n, z) for n, z in self.entry["look"]], STYLE + self.entry["prompt"] + KEEP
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
            keys.append((shape, V.tint(paint, shape, keys[0][1], keys[0][0], box, M.SS) if keys else paint))
        jobs = [(keys, self.frames[n][2], self._own(n, seeds, box), box, self.entry.get("compose", {}))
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
                meta = U.scale_aseprite_meta(meta, SCALE, self.entry.get("atlas", 2048))
            else:
                Image.fromarray(strip).save(target)
                meta = U.scale_png_meta(meta, SCALE, (strip.shape[1], strip.shape[0]), mipmaps=True)
            with open(target + ".meta", "w", encoding="utf-8", newline="\n") as f:
                f.write(meta)
        return f"{len(self.files)} files"


def floats(image):
    return np.asarray(image).astype(np.float32) / 255


def finish_frame(keys, shape, own, box, settings):
    """Final frame (whole canvas, SCALE times the pack) and the share of its body painted from the page."""
    own = V.tint(floats(own[0]), shape, keys[0][1], keys[0][0], box, M.SS)
    paint, share = min((V.carry(key, paint, shape, own, box, M.SS) for key, paint in keys), key=lambda r: r[1])
    layers = shape.layers(box, M.SS)
    part, _ = M.compose(layers, (np.clip(paint, 0, 1) * 255 + 0.5).astype(np.uint8), GREY, SCALE,
                        **{"lock": 0.35, **settings})
    w, h = shape.size
    whole = shape.layers((0, 0, w, h), M.SS)                                             # shadow and arcs outside the box
    out = S.unpremultiply(S.box_down(M.over(whole["effect"], whole["glass"]), M.SS // SCALE))
    x0, y0, x1, y1 = (v * SCALE for v in box)
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, w * SCALE), min(y1, h * SCALE)
    out[sy0:sy1, sx0:sx1] = part[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
    return out, share


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("key", "paint", "compose", "install"))
    parser.add_argument("names", nargs="+")
    parser.add_argument("--seeds", help="comma separated; the seed of the manifest when omitted")
    parser.add_argument("--frame", type=int, help="with key: paint this frame as an anchor for its pose")
    args = parser.parse_args()
    roots, sprites = manifest()
    for name in args.names:
        entry = sprites[name]
        item = (Unit if "key" in entry else Still)(name, entry, roots)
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
