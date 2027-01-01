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

VIEWS, LOADS = F.VIEWS, ("Axe", "Pickaxe", "Hammer", "Books", "Crystal", "Gold", "Stone", "Wood")
# Words for the painter about a view, more words about a clip, seeds of the key paintings {(view, clip, number): seed}.
# dot: eyes of up to so many pixels keep their colour, else the smoothing mixes them with the face.
LOOKS = {
    "Warrior": {"down": "The knight faces the viewer, a straight front view.",
                "up": "The knight is seen from behind: the plain back of the cream helmet without a slit, no face; the dark inner side of the shield.",
                "keys": {("down", "Idle", 0): 2, ("up", "Idle", 0): 1, ("down", "Guard", 0): 3, ("down", "Attack", 2): 3, ("up", "Guard", 0): 3}},
    "Paladin": {"down": "The paladin faces the viewer, a straight front view.",
                "up": "The paladin is seen from behind: the plain back of the cream helmet without a slit, no face; a long blue cape with a golden collar covers the whole back; the dark inner side of the shield.",
                "keys": {("down", "Idle", 0): 2, ("up", "Idle", 0): 3, ("down", "Attack", 2): 1, ("down", "Guard", 0): 5, ("up", "Guard", 0): 5}, "strength": 0.75},
    "Pawn": {"down": "The worker faces the viewer, a straight front view, two small black eyes and a small mouth.",
             "up": "The worker is seen from behind: only the back of the brown leather hood, no face, no eyes.",
             "clips": {"Run Axe": "An axe in one hand.", "Run Pickaxe": "A pickaxe in one hand.", "Run Hammer": "A hammer in one hand.",
                       "Run Books": "The worker carries a pile of books.", "Run Crystal": "The worker carries a light blue crystal.",
                       "Run Gold": "The worker carries a lump of gold.", "Run Stone": "The worker carries a grey stone.", "Run Wood": "The worker carries a log over the head."},
             "keys": {("down", "Idle", 0): 754, ("up", "Idle", 0): 754} | {(v, "Run " + load, 0): 1 for v in VIEWS for load in LOADS}, "strength": 0.75},
    "Pawn Knife": {"side": "Pawn",
                   "down": "The worker faces the viewer, a straight front view, two small black eyes and a small mouth. A short knife in one hand.",
                   "up": "The worker is seen from behind: only the back of the brown leather hood, no face, no eyes. A short knife in one hand.",
                   "keys": {("down", "Idle", 0): 1, ("up", "Idle", 0): 1, ("down", "Attack", 1): 1, ("up", "Attack", 1): 1}, "strength": 0.75},
    "Archer": {"down": "The archer faces the viewer, a straight front view: the nose guard in the middle of the face, two small black eyes.",
               "up": "The archer is seen from behind: the plain back of the steel helmet, a blue hood, on the back a quiver with white feathered arrows, no face, no eyes.",
               "keys": {("down", "Idle", 0): 1, ("down", "Attack", 3): 702, ("down", "Attack", 5): 1,
                        ("up", "Idle", 0): 1, ("up", "Attack", 3): 702, ("up", "Attack", 5): 702}},
    "Monk": {"down": "The monk faces the viewer, a straight front view: a small nose in the middle of the face, no eyes.",
             "up": "The monk is seen from behind: curly brown hair around the bald crown, no face, no eyes.",
             "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Run", 0), ("Heal", 5))} | {("down", "Idle", 0): 702}},
    "Torch Goblin": {"down": "The goblin faces the viewer, a straight front view, a burning torch in the hand.",
                     "up": "The goblin is seen from behind: only the back of the brown leather hood with stitches, no face, no eyes; a burning torch.",
                     "keys": {("down", "Idle", 0): 1, ("up", "Idle", 0): 1}},
    "Bear": {"down": "The bear faces the viewer, a straight front view.",
             "up": "The bear is seen from behind: a big rump with a small round tail, no face, no eyes.",
             "keys": {("down", "Idle", 0): 3, ("up", "Idle", 0): 3, ("down", "Attack", 3): 1, ("up", "Attack", 3): 1}},
    "Skull": {"dot": 12, "down": "The skeleton faces the viewer, a straight front view: two round black eye holes, the teeth in the middle; a sword in one hand, a round shield in the other.",
              "up": "The skeleton is seen from behind: the plain round back of the skull, no face, no eye holes, no teeth; the spine and the ribs of the back.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 3), ("Guard", 2))} | {("up", "Idle", 0): 659, ("up", "Guard", 2): 651, ("up", "Attack", 3): 9}, "strength": 0.75},
    "Thief": {"down": "The thief faces the viewer, a straight front view: a black hole of the hood with two slanted pale eyes, a dagger in one hand.",
              "up": "The thief is seen from behind: only the grey blue cloth of the hood with folds, no face, no eyes; a dagger in one hand.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 2))} | {("up", "Attack", 2): 752}, "strength": 0.75},
    "Gnome": {"down": "The gnome faces the viewer, a straight front view: a round nose, a wide white moustache, a beard; a wooden club.",
              "up": "The gnome is seen from behind: the pointed red hat and the plain back of the red robe, no face, no nose; a wooden club.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 3))} | {("up", "Attack", 3): 651}, "strength": 0.75},
    "Spear Goblin": {"down": "The goblin faces the viewer, a straight front view: the helmet down to the eyes, two eyes, a row of white teeth; both hands on the spear.",
                     "up": "The goblin is seen from behind: the plain back of the steel helmet, the long ears, the red shirt, no face, no eyes, no teeth; a long spear.",
                     "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack Fast", 3))} | {("up", "Attack Fast", 3): 753}, "strength": 0.75},
    "Gnoll": {"down": "The hyena man faces the viewer, a straight front view: the muzzle in the middle of the face, two eyes, white teeth; a big cream bone club.",
              "up": "The hyena man is seen from behind: the dark brown mane and the back with violet spots, a hanging tail, no face, no eyes, no teeth; a big cream bone club.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Throw", 4))} | {("down", "Idle", 0): 622, ("down", "Throw", 4): 622}, "strength": 0.75},
    "Hex Shaman": {"down": "The shaman faces the viewer, a straight front view: the tall cream skull mask with two eye holes, long green ears on both sides.",
                   "up": "The shaman is seen from behind: the plain back of the tall cream skull mask, long green ears, the violet scarf, the dark blue robe, no face, no eyes.",
                   "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 5))} | {("up", "Idle", 0): 703}, "strength": 0.75},
    "Minotaur": {"down": "The minotaur faces the viewer, a straight front view: two horns, a pink snout with a golden ring in the middle, two small eyes under the fringe.",
                 "up": "The minotaur is seen from behind: a shaggy blue mane, two horns, a strong back, a thin tail with a tuft, no face, no eyes, no snout.",
                 "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 5), ("Guard", 5))} | {("down", "Guard", 5): 703, ("up", "Attack", 5): 703, ("up", "Guard", 5): 702}, "strength": 0.75},
    "Panda": {"down": "The panda faces the viewer, a straight front view: two black eye patches, a small black nose in the middle, a cream belly.",
              "up": "The panda is seen from behind: the back of the straw hat, a cream back with a dark band over the shoulders, a small round cream tail, no face, no eyes, no nose.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 3), ("Attack", 7), ("Guard", 3))} | {("down", "Attack", 7): 653, ("down", "Guard", 3): 652, ("up", "Guard", 3): 653}, "strength": 0.75},
    "Troll": {"down": "The troll faces the viewer, a straight front view: two angry eyes under thick black brows, a wide jaw with two tusks, a broad chest and a big belly.",
              "up": "The troll is seen from behind: the plain back of the pointed bald head, two ears, a broad fat green back with the line of the spine, no face, no eyes, no tusks.",
              "clips": {"Attack": "The big green troll stands and swings the wooden club."},
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 0), ("Attack", 3))}, "strength": 0.75},
    "Harpoon Shark": {"down": "The shark faces the viewer, a straight front view: two angry yellow eyes, a wide mouth with small teeth, a pale belly, two side fins.",
                      "up": "The shark is seen from behind: a plain teal back with a tall fin in the middle, a fish tail, no face, no eyes, no mouth, no teeth.",
                      "clips": {"Idle": "Without the harpoon.", "Run": "Without the harpoon."},
                      "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Throw", 2))}, "strength": 0.75},
    "Paddle Shark": {"down": "The hammerhead faces the viewer, a straight front view: the eyes at both ends of the hammer, bared teeth in the middle; both fins hold the paddle.",
                     "up": "The hammerhead is seen from behind: a plain grey blue back, a fish tail, no face, no eyes, no mouth, no teeth; a wooden paddle.",
                     "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 1), ("Attack", 4))} | {("up", "Attack", 1): 702}, "strength": 0.75},
    "Bomb Fish": {"down": "The puffer fish faces the viewer, a straight front view: two round yellow eyes, pink lips in the middle, a pale yellow belly.",
                  "up": "The puffer fish is seen from behind: the round orange scaly back with dark and light spots, a small dark red tail, no face, no eyes, no lips.",
                  "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Shoot", 2), ("Shoot", 3))} | {("down", "Shoot", 3): 702}, "strength": 0.75},
    "Pig": {"down": "The pig faces the viewer, a straight front view: the snout with two nostrils in the middle, two shut eyes, two ears.",
            "up": "The pig is seen from behind: a round pink rump with a small curled tail, two ears, no face, no eyes, no snout.",
            "keys": {(v, "Idle", 0): 1 for v in VIEWS}, "strength": 0.75},
    "Pig Rider Spear Goblin": {"down": "The goblin and the pig face the viewer, a straight front view: the helmet down to the eyes, a row of white teeth; below the snout of the pig in the middle.",
                               "up": "The goblin and the pig are seen from behind: the plain back of the steel helmet, the long ears, the red shirt; below the round rump of the pig with a curled tail; no face, no eyes, no teeth.",
                               "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 3))}, "strength": 0.75},
    "Turtle": {"dot": 40, "down": "The turtle faces the viewer, a straight front view: the head with two angry yellow eyes and a beak in the middle under the shell, two thick front legs.",
               "up": "The turtle is seen from behind: the domed shell, two hind legs, a short tail in the middle, no face, no eyes.",
               "only": {"Guard In": "A big empty turtle shell lies on the ground: a domed brown shell with carved round swirls and a light green rim around its lower edge."},
               "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 6), ("Guard In", 5))} | {("down", "Guard In", 5): 701, ("up", "Guard In", 5): 701}, "strength": 0.75},
    "Snake": {"down": "The snake faces the viewer, a straight front view: two slanted white eyes, a wide mouth with teeth, the raised neck shows the pale yellow belly.",
              "up": "The snake is seen from behind: the striped back of the head and of the neck, no face, no eyes, no mouth, no teeth.",
              "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 1), ("Attack", 4))}, "strength": 0.75},
    "Lizard": {"down": "The lizard faces the viewer, a straight front view: two big round white eyes with a green slit on both sides of the head, a yellow lip, the frill open in the middle.",
               "up": "The lizard is seen from behind: the plain green back of the head with small yellow spikes, the closed frill with a yellow line down the back, a curled tail, no face, no eyes, no mouth.",
               "clips": {"Attack": "The frill is spread like a big fan with yellow ribs and white tips."},
               "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 1), ("Attack", 4))}, "strength": 0.75},
    "Spider": {"down": "The spider faces the viewer, a straight front view: eight yellow eyes and two white fangs in the middle, behind them the big violet body, four thin legs on each side.",
               "up": "The spider is seen from behind: the big round violet body with light spots, four thin legs on each side, no face, no eyes, no fangs.",
               "only": {"up": "The big round purple abdomen of a spider, seen from behind: a pale pink skull mark on it, short black thorns on top, "
                               "a dark purple tip at the bottom, thin black legs at both sides. No head, no eyes, no fangs.",
                         ("down", "Attack"): "A big purple spider bites: the round purple head hangs low in front of the body, its eyes are shut: "
                                             "short curved black lines on purple, no yellow; two white fangs, thin black legs at both sides."},
               "keys": {(v, clip, i): 1 for v in VIEWS for clip, i in (("Idle", 0), ("Attack", 5))} | {("down", "Attack", 5): 701, ("up", "Idle", 0): 701, ("up", "Attack", 5): 701}, "strength": 0.75},
}
PAGE_SEEDS = 11,
HOT, BUSY, FULL, PAUSE = 78, 10800, 11400, 4                                            # degrees, MiB, MiB, seconds between pictures


def load(name):
    """The unit with the frames of both views after its side key frame, and [(clip, view, number)] of the frames 1..."""
    roots, sprites = R.manifest()
    side = LOOKS[name].get("side", name)
    unit = R.Unit(side, dict(sprites[side]), roots)
    entry, colors, drawn = unit.entry, R.table(sprites[side]["palette"]), F.frames(name)
    unit.frames = [unit.frames[entry["key"]]]
    for n, (clip, view, i, figure) in enumerate(drawn):
        shape = R.FlatShape(figure.rgba, colors, effect=figure.effect if figure.effect.any() else None, dots=entry.get("dots", ()), dot=LOOKS[name].get("dot", entry.get("dot", 4)))
        if shape.missing:
            print(f"{name}: colours without a menu version: {shape.missing}")
        unit.frames.append((0, n + 1, shape))
    frames = [(clip, view, i) for clip, view, i, _ in drawn]
    unit.key_of = {n + 1: LOOKS[name]["keys"][view, clip, i] for n, (clip, view, i) in enumerate(frames) if (view, clip, i) in LOOKS[name]["keys"]}
    entry.update(key=0, anchors={str(n): seed for n, seed in unit.key_of.items()})
    entry.pop("things", None)                                                            # they go by the numbers of the side frames
    unit.name, unit.files = name + "_views", [(name + "_views.png", len(unit.frames))]
    folder = os.path.join(R.RAW, unit.name)
    os.makedirs(folder, exist_ok=True)
    key = f"key_{entry['key_seed']}.png"
    shutil.copyfile(os.path.join(R.RAW, side, key), os.path.join(folder, key))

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
    """Paints one picture and watches the card: waits while other programs need it, stops the painter when it gets too hot or too full."""
    if os.path.exists(job["out"]):
        return
    patience = time.time() + 300
    while card()[1] > BUSY and time.time() < patience:
        time.sleep(3)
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


def told(name, prompt, view, clip):
    """The words for a key painting. only: a pose (by view, by clip or both) that hides a part of the unit is described alone, or
    the painter adds what it knows about it."""
    words = LOOKS[name]
    alone = [words.get("only", {}).get(key) for key in ((view, clip), view, clip)]
    return next(filter(None, alone), None) or " ".join([prompt, words[view], words.get("clips", {}).get(clip, "")]).strip()


def paint(name, what="all"):
    unit, frames = load(name)
    folder, words, top = os.path.join(R.RAW, unit.name), LOOKS[name], [0, 0, 0]
    prompt, submit, jobs = unit.entry["prompt"], P.submit, []
    unit.entry["page_strength"] = words.get("strength", 0.8)                             # less keeps closer to the shape
    for n, seed in unit.key_of.items():
        clip, view, _ = frames[n - 1]
        unit.entry["prompt"] = told(name, prompt, view, clip)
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
            clips = {frames[n - 1][0] for n in cells}
            unit.entry["prompt"] = told(name, prompt, view, clips.pop() if len(clips) == 1 else None)
            jobs += [({"image": source, "refs": [os.path.join(folder, f"anchor{first}_{unit.key_of[first]}.png")], "prompt": unit._page_prompt(len(cells)),
                       "seed": s, "strength": 0.7, "out": os.path.join(folder, f"page{p}_{s}.png")}, f"{unit.name}_page{p}_{s}") for s in PAGE_SEEDS]
    for job, label in jobs:
        careful(job, label, top)
    print(f"{name}: {len(jobs)} pictures, highest temperature, MiB, W: {top}")


FINISH, CARRY = R.finish_frame, V.carry


def finish_view(keys, shape, own, box, settings, hand=None):
    """finish_frame() with the paint of the nearest key painting of the views; the side key gives only tones and shades."""
    small = V.small(shape, box)
    best = keys[0] if len(keys) == 1 or shape is keys[0][0] else \
        min([k for k in keys[1:] if k[0].number in shape.keys] or keys[1:], key=lambda key: V.distance(key[2], small))

    def carry(key, *rest):
        out = CARRY(key, *rest)
        return out if key is best[2] else (out[0], 9 + out[1], *out[2:])
    V.carry = carry
    try:
        return FINISH([keys[0], best], shape, own, box, settings, hand)
    finally:
        V.carry = CARRY


def compose(name):
    unit, frames = load(name)
    for n, (clip, view, _) in enumerate(frames, 1):                                      # a walk with a load has its own key, others do not take it
        shape = unit.frames[n][2]
        shape.number, shape.keys = n, [k for k in unit.key_of if frames[k - 1][1] == view and
                                       (frames[k - 1][0] == clip if clip.startswith("Run ") else not frames[k - 1][0].startswith("Run "))]
    R.finish_frame = finish_view
    print(name, *unit.compose(PAGE_SEEDS))


# ---------------------------------------------------------------- sheets for the game
STATES = {"Guard": "Block", "Guard In": "Block", "Walk": "Run", "Throw": "Attack", "Shoot": "Attack", "Attack Fast": "Attack"}  # clip -> state of the animator with another name
CENTERED = {"Warrior", "Paladin", "Pawn", "Pawn Knife", "Archer", "Monk"}               # sorted by the centre of the sprite: it must be the pivot
FOLDER, CLIPS, WIDTHS, GAP = "Assets/Sources/My/Units", os.path.join(R.HERE, "views_clips.json"), range(1024, 4097, 64), 4


def finished(name):
    """(state of the animator, number, picture) of every finished frame, for a unit that the pack has not got the side view too."""
    strips = [(name + "_views", load(name)[1], 1)]                                       # frame 0 is the side view's key frame
    if "figures" in R.manifest()[1][LOOKS[name].get("side", name)]:
        strips.insert(0, (name, [(clip, "", i) for clip, _, i, _ in F.frames(name, ["side"])], 0))
    for folder, frames, first in strips:
        strip = np.asarray(Image.open(os.path.join(R.OUT, folder, folder + ".png")))
        cell = strip.shape[1] // (first + len(frames))
        for n, (clip, view, i) in enumerate(frames, first):
            yield STATES.get(clip, clip.replace(" ", "")) + view.capitalize(), i, strip[:, n * cell:(n + 1) * cell]


def sheet(name):
    """Packs the finished frames: the same picture once, empty borders cut off, the pivot in the middle of the frame."""
    frames, sprites, clips, seen = list(finished(name)), [], {}, {}
    for state, i, picture in frames:
        cell, data = picture.shape[0], picture.tobytes()
        if data not in seen:
            ys, xs = np.nonzero(picture[..., 3])
            x0, y0, x1, y1 = max(xs.min() - 2, 0), max(ys.min() - 2, 0), min(xs.max() + 3, cell), min(ys.max() + 3, cell)
            if name in CENTERED:
                rx, ry = max(cell // 2 - x0, x1 - cell // 2), max(cell // 2 - y0, y1 - cell // 2)
                x0, y0, x1, y1 = cell // 2 - rx, cell // 2 - ry, cell // 2 + rx, cell // 2 + ry
            seen[data] = f"{name}_{state}_{i}"
            sprites.append([seen[data], picture[y0:y1, x0:x1], (cell / 2 - x0) / (x1 - x0), 1 - (cell / 2 - y0) / (y1 - y0)])
        clips.setdefault(state, []).append(seen[data])

    order = sorted(sprites, key=lambda s: -s[1].shape[0])

    def shelves(width):
        x, y, row, places = GAP, GAP, 0, {}
        for sprite, picture, *_ in order:
            h, w = picture.shape[:2]
            if x + w + GAP > width:
                x, y, row = GAP, y + row + GAP, 0
            places[sprite], x, row = (x, y, w, h), x + w + GAP, max(row, h)
        return width, -(-(y + row + GAP) // 4) * 4, places                               # blocks of BC7 are 4 x 4
    widest = max(s[1].shape[1] for s in sprites) + 2 * GAP
    width, height, places = min((s for s in map(shelves, [w for w in WIDTHS if w >= widest]) if s[1] <= WIDTHS[-1]), key=lambda s: s[0] * s[1])
    out = np.zeros((height, width, 4), np.uint8)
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
    print(f"{name}: {len(frames)} frames, {len(sprites)} pictures, {width} x {height}, {width * height / 2 ** 20:.1f} MB")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    for look in names:
        {"paint": paint, "keys": lambda n: paint(n, "keys"), "compose": compose, "sheet": sheet}[command](look)
