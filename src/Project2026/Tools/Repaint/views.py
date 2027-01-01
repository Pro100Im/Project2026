"""Front and back views of the units: figures.py draws the shapes, the steps of repaint.py paint them.

    python Tools/Repaint/views.py paint   Warrior     key paintings and pages, one at a time with pauses (paint.py must run)
    python Tools/Repaint/views.py compose Warrior     finished frames into the work folder
    python Tools/Repaint/views.py sheet   Warrior     one PNG with its .meta in Assets/Sources/My/Units, clips in views_clips.json

Frame 0 of such a unit is the side view's key frame: the flat tones, the wobble and the strokes come from it. The paint of a
view comes from its own key paintings only.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figures as F                                                                     # noqa: E402
import motion as V                                                                      # noqa: E402
import paint as P                                                                       # noqa: E402
import repaint as R                                                                     # noqa: E402

# Words for the painter about a view, seeds of the key paintings {(view, clip, number): seed}, seeds of the pages.
LOOKS = {
    "Warrior": {"down": "The knight faces the viewer, a straight front view.",
                "up": "The knight is seen from behind: the plain back of the cream helmet without a slit, no face; the dark inner side of the shield.",
                "keys": {("down", "Idle", 0): 2, ("up", "Idle", 0): 1, ("down", "Guard", 0): 3, ("down", "Attack", 2): 3, ("up", "Guard", 0): 3}},
    "Pawn": {"down": "The worker faces the viewer, a straight front view, two small black eyes and a small mouth.",
             "up": "The worker is seen from behind: only the back of the brown leather hood, no face, no eyes.",
             "keys": {("down", "Idle", 0): 754, ("up", "Idle", 0): 754}, "strength": 0.75},
    "Torch Goblin": {"down": "The goblin faces the viewer, a straight front view, a burning torch in the hand.",
                     "up": "The goblin is seen from behind: only the back of the brown leather hood with stitches, no face, no eyes; a burning torch.",
                     "keys": {("down", "Idle", 0): 1, ("up", "Idle", 0): 1}},
    "Bear": {"down": "The bear faces the viewer, a straight front view.",
             "up": "The bear is seen from behind: a big rump with a small round tail, no face, no eyes.",
             "keys": {("down", "Idle", 0): 3, ("up", "Idle", 0): 3, ("down", "Attack", 3): 1, ("up", "Attack", 3): 1}},
}
PAGE_SEEDS = 11,
HOT, FULL, PAUSE = 78, 10800, 4                                                         # degrees, MiB, seconds between pictures


def load(name):
    """The unit with the frames of both views after its side key frame, and [(clip, view, number)] of the frames 1..."""
    roots, sprites = R.manifest()
    unit = R.Unit(name, dict(sprites[name]), roots)
    entry, colors, drawn = unit.entry, R.table(sprites[name]["palette"]), F.frames(name)
    unit.frames = [unit.frames[entry["key"]]]
    for n, (clip, view, i, figure) in enumerate(drawn):
        shape = R.FlatShape(figure.rgba, colors, effect=figure.effect if figure.effect.any() else None, dots=entry.get("dots", ()), dot=entry.get("dot", 4))
        if shape.missing:
            print(f"{name}: colours without a menu version: {shape.missing}")
        unit.frames.append((0, n + 1, shape))
    frames = [(clip, view, i) for clip, view, i, _ in drawn]
    unit.key_of = {n + 1: LOOKS[name]["keys"][view, clip, i] for n, (clip, view, i) in enumerate(frames) if (view, clip, i) in LOOKS[name]["keys"]}
    entry.update(key=0, anchors={str(n): seed for n, seed in unit.key_of.items()})
    unit.name, unit.files = name + "_views", [(name + "_views.png", len(unit.frames))]
    folder = os.path.join(R.RAW, unit.name)
    os.makedirs(folder, exist_ok=True)
    key = f"key_{entry['key_seed']}.png"
    shutil.copyfile(os.path.join(R.RAW, name, key), os.path.join(folder, key))

    # Pages of one view each, so that the painter sees the key painting of that view.
    everything, unit.pages, unit.view_of = unit.frames, [(unit.entry.get("scale", 4), 1, 16, 16, [0])], {}
    for view in F.VIEWS:
        numbers = [n + 1 for n, f in enumerate(frames) if f[1] == view]
        unit.frames = [everything[n] for n in numbers]
        for k, cols, cw, ch, cells in unit._layout():
            unit.view_of[len(unit.pages)] = view
            unit.pages.append((k, cols, cw, ch, [numbers[c] for c in cells]))
    unit.frames = everything
    return unit, frames


def card():
    out = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,memory.used,power.draw", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=20).stdout
    return [float(v) for v in out.split(",")]


def careful(job, name, top):
    """Paints one picture and watches the card; the painter is stopped when it gets too hot or too full."""
    if os.path.exists(job["out"]):
        return
    path, end = P.submit(job, name), time.time() + 240
    while not os.path.exists(path + ".done"):
        if os.path.exists(path + ".failed"):
            raise RuntimeError(open(path + ".failed").read()[-800:])
        now = card()
        top[:] = [max(a, b) for a, b in zip(top, now)]
        if now[0] > HOT or now[1] > FULL or time.time() > end:
            open(os.path.join(P.JOBS, "stop"), "w").close()
            raise RuntimeError(f"painter stopped, card {now}")
        time.sleep(0.5)
    time.sleep(PAUSE)


def paint(name, what="all"):
    unit, frames = load(name)
    folder, words, top = os.path.join(R.RAW, unit.name), LOOKS[name], [0, 0, 0]
    prompt, submit, jobs = unit.entry["prompt"], P.submit, []
    unit.entry["page_strength"] = words.get("strength", 0.8)                             # less keeps closer to the shape
    for n, seed in unit.key_of.items():
        unit.entry["prompt"] = prompt + " " + words[frames[n - 1][1]]
        P.submit = lambda job, label: jobs.append((job, label))
        unit.paint_key([seed], n)
        P.submit = submit
    if what != "keys":
        for p, (k, cols, cw, ch, cells) in enumerate(unit.pages):
            if not p:
                continue
            view = unit.view_of[p]
            first = next(n for n in unit.key_of if frames[n - 1][1] == view)
            sheet = Image.new("RGB", (cols * cw * k, -(-len(cells) // cols) * ch * k), R.GREY)
            for c, n in enumerate(cells):
                sheet.paste(R.S.on_background(unit.frames[n][2].picture(unit._box(n, cw, ch), k), R.GREY), (c % cols * cw * k, c // cols * ch * k))
            source = os.path.join(folder, f"page{p}_in.png")
            sheet.save(source)
            unit.entry["prompt"] = prompt + " " + words[view]
            jobs += [({"image": source, "refs": [os.path.join(folder, f"anchor{first}_{unit.key_of[first]}.png")], "prompt": unit._page_prompt(len(cells)),
                       "seed": s, "strength": 0.7, "out": os.path.join(folder, f"page{p}_{s}.png")}, f"{unit.name}_page{p}_{s}") for s in PAGE_SEEDS]
    for job, label in jobs:
        careful(job, label, top)
    print(f"{name}: {len(jobs)} pictures, highest temperature, MiB, W: {top}")


FINISH, CARRY = R.finish_frame, V.carry


def finish_view(keys, shape, own, box, settings, hand=None):
    """finish_frame() with the paint of the nearest key painting of the views; the side key gives only tones and shades."""
    small = V.small(shape, box)
    best = keys[0] if len(keys) == 1 or shape is keys[0][0] else min(keys[1:], key=lambda key: V.distance(key[2], small))

    def carry(key, *rest):
        out = CARRY(key, *rest)
        return out if key is best[2] else (out[0], 9 + out[1], *out[2:])
    V.carry = carry
    try:
        return FINISH([keys[0], best], shape, own, box, settings, hand)
    finally:
        V.carry = CARRY


def compose(name):
    unit, _ = load(name)
    R.finish_frame = finish_view
    print(name, *unit.compose(PAGE_SEEDS))


# ---------------------------------------------------------------- sheets for the game
STATES = {"Idle": "Idle", "Run": "Run", "Attack": "Attack", "Guard": "Block", "Heal": "Heal"}   # clip -> state of the animator
FOLDER, CLIPS, WIDTH, GAP = "Assets/Sources/My/Units", os.path.join(R.HERE, "views_clips.json"), 2048, 4
CENTERED = {"Warrior", "Pawn"}                                                          # sorted by the centre of the sprite: it must be the pivot


def sheet(name):
    """Packs the finished frames: the same picture once, empty borders cut off, the pivot in the middle of the frame."""
    _, frames = load(name)
    strip = np.asarray(Image.open(os.path.join(R.OUT, name + "_views", name + "_views.png")))
    cell, sprites, clips, seen = strip.shape[1] // (len(frames) + 1), [], {}, {}
    for n, (clip, view, i) in enumerate(frames):
        picture = strip[:, (n + 1) * cell:(n + 2) * cell]
        state, data = STATES[clip] + view.capitalize(), picture.tobytes()
        if data not in seen:
            ys, xs = np.nonzero(picture[..., 3])
            x0, y0, x1, y1 = max(xs.min() - 2, 0), max(ys.min() - 2, 0), min(xs.max() + 3, cell), min(ys.max() + 3, cell)
            if name in CENTERED:
                rx, ry = max(cell // 2 - x0, x1 - cell // 2), max(cell // 2 - y0, y1 - cell // 2)
                x0, y0, x1, y1 = cell // 2 - rx, cell // 2 - ry, cell // 2 + rx, cell // 2 + ry
            seen[data] = f"{name}_{state}_{i}"
            sprites.append([seen[data], picture[y0:y1, x0:x1], (cell / 2 - x0) / (x1 - x0), 1 - (cell / 2 - y0) / (y1 - y0)])
        clips.setdefault(state, []).append(seen[data])

    order, x, y, row, places = sorted(sprites, key=lambda s: -s[1].shape[0]), GAP, GAP, 0, {}
    for sprite, picture, *_ in order:
        h, w = picture.shape[:2]
        if x + w + GAP > WIDTH:
            x, y, row = GAP, y + row + GAP, 0
        places[sprite], x, row = (x, y, w, h), x + w + GAP, max(row, h)
    height = -(-(y + row + GAP) // 4) * 4                                                 # blocks of BC7 are 4 x 4
    out = np.zeros((height, WIDTH, 4), np.uint8)
    for sprite, picture, *_ in sprites:
        x, y, w, h = places[sprite]
        out[y:y + h, x:x + w] = picture
    path = f"{FOLDER}/{name}_Views.png"
    os.makedirs(os.path.join(R.ROOT, FOLDER), exist_ok=True)
    Image.fromarray(out).save(os.path.join(R.ROOT, path))

    # The settings of a repainted sheet of the same kind, with sprites of its own.
    roots, _ = R.manifest()
    text = open(os.path.join(R.ROOT, R.expand("{pack}/Units/Black Units/Warrior/Warrior_Run.png.meta", roots)), encoding="utf-8").read()
    text = re.sub(r"^guid: .*$", "guid: " + hashlib.md5(path.encode()).hexdigest(), text, count=1, flags=re.M)
    old = list(R.U.sprite_ids(text))
    text, ids = R.U.add_sprites(text, [(s, (places[s][0], height - places[s][1] - places[s][3], *places[s][2:]), old[0]) for s, *_ in sprites])
    for s in old:
        text = re.sub(rf"^    - serializedVersion: 2\n      name: {s}\n(?:      .*\n)+", "", text, flags=re.M)
        text = re.sub(rf"^      {s}: .*\n", "", text, flags=re.M)
    for s, _, px, py in sprites:
        text = re.sub(rf"(^      name: {s}\n(?:      .*\n)*?)      alignment: .*\n      pivot: .*\n",
                      rf"\g<1>      alignment: {0 if name in CENTERED else 9}\n      pivot: {{x: {px:.8g}, y: {py:.8g}}}\n", text, count=1, flags=re.M)
    names = "".join(f"  - first:\n      213: {ids[s]}\n    second: {s}\n" for s, *_ in sprites)
    text = re.sub(r"^  internalIDToNameTable:\n(?:  - first:\n      213: .*\n    second: .*\n)+", "  internalIDToNameTable:\n" + names, text, flags=re.M)
    with open(os.path.join(R.ROOT, path) + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    known = json.load(open(CLIPS, encoding="utf-8")) if os.path.exists(CLIPS) else {"looks": []}
    known["looks"] = [v for v in known["looks"] if v["name"] != name] + [
        {"name": name, "sheet": path, "clips": [{"state": state, "sprites": s} for state, s in clips.items()]}]
    with open(CLIPS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(known, f, indent=1)
    print(f"{name}: {len(frames)} frames, {len(sprites)} pictures, {WIDTH} x {height}, {WIDTH * height / 2 ** 20:.1f} MB")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    for look in names:
        {"paint": paint, "keys": lambda n: paint(n, "keys"), "compose": compose, "sheet": sheet}[command](look)
