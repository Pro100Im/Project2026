"""Pack colour -> main menu colour. Right-hand colours are measured on Assets/Sources/My/UI/MenuBack.png.

The pack draws every material with its own exact colours, so this table alone moves a sprite to the menu palette and
tells the painter what is stone, wood or cloth. OUTLINE is the pack's navy line, it is redrawn in compose.py.
"""
import numpy as np

OUTLINE = "#161c2e"
INK = "#1c1a1e"                       # the menu's outline: almost black, neither blue nor brown

BUILDINGS = {
    # slate battlements and roofs
    "#404156": "#263b50", "#4c5c8b": "#3b6080", "#4795a7": "#5189a6", "#63b7ba": "#86b4bf", "#8bd8c8": "#c3d9d0",
    # house beams and ridges
    "#74514b": "#5f3823", "#8d6857": "#8d532f", "#bd8a59": "#bf7a42", "#c4a366": "#d09a55", "#e5be76": "#e2ae66",
    "#ebc887": "#e2ae66", "#9e7f60": "#97613a", "#68524e": "#54331f", "#4f4145": "#3c2519",
    # castle and tower floors
    "#805953": "#8c4c24", "#9b7260": "#b4692e", "#d09862": "#e18d3f", "#e9bc7f": "#f5bd6c",
    # plaster walls
    "#988e84": "#9c8d78", "#bbae93": "#c9b48c", "#e1dca3": "#f7eab6", "#d1b390": "#d1b089", "#f2e7a0": "#fbf0b8",
    "#bca986": "#c9b48c", "#e7dc8f": "#f7eab6",
    # mossy stone base
    "#3f4a50": "#34474a", "#54726f": "#58726b", "#809e94": "#86a28a", "#a4b9aa": "#bccaa9", "#9cbeaa": "#a9bdac",
    "#688c8a": "#6d8886", "#c3d7c4": "#cdd9c6", "#8c8379": "#8c8171", "#615b59": "#5d564e",
}
DOOR = {                              # blue planks of a gate or a door become wood; used inside a box only
    "#404156": "#4a2b19", "#4c5c8b": "#7b4626", "#4795a7": "#a5622f", "#63b7ba": "#c9843f", "#8bd8c8": "#e0a75e",
}
UNITS = {
    "#485884": "#34597d", "#4697ac": "#5394b3", "#41425b": "#2a3f55",                                  # cloth
    "#efe1ab": "#f8e6b2", "#c8a876": "#cf9f64",                                                         # helmet, skin
    "#d4edc2": "#e9f0e0", "#9cbeaa": "#a9bfba", "#a2beaf": "#a9bfba", "#688c8a": "#6c868f",             # steel
    "#ffffff": "#ffffff",
}
GOBLINS = {
    "#8abc61": "#86b53f", "#417168": "#2f6a55",                                                         # skin
    "#714646": "#6e3f2c", "#8d6e52": "#96603a", "#9a7655": "#b27a48", "#404e55": "#39505a",             # hood, belt, shirt
    "#aea076": "#c9ae78", "#955c3c": "#a8542a", "#a66d79": "#b3616a", "#715a68": "#6d4f58", "#c99696": "#d99a94",
    "#cf8935": "#ef8a2b", "#ffdc00": "#ffd23c", "#ffffff": "#fff8dc",                                   # fire
}
TREES = {
    "#49655c": "#2f5a2b", "#699157": "#5a8829", "#bbbc41": "#8db32a", "#f1d15f": "#c2d441",
    "#6e7e53": "#3d6428", "#cc9257": "#6f9626", "#e5c258": "#9dbc2f", "#fffb7c": "#c9d63c",
    "#7e9aa0": "#4a2f22", "#d6b6a5": "#855131", "#fff2e2": "#b57a45",                                   # trunk
}
NATURE = {
    "#506a69": "#475a57", "#669d9d": "#738c85", "#8cc3c4": "#a9bdab",                                   # rock
    "#36444e": "#1f3d2a", "#40666c": "#2f5a2b", "#377a73": "#3c6a2c", "#499890": "#5a8a2e", "#2d745f": "#356329",
    "#52995e": "#5a8829", "#6aab5a": "#76a02a", "#7da147": "#6f9a28", "#91bc4c": "#8db32a", "#9acc50": "#a2c437",
    "#a1b74c": "#9dbc2f", "#c7cc67": "#c9d64a",
}


# The game's own towers were drawn over the pack's black buildings: dark stone becomes blue, the rest as above.
TOWERS = {
    "#121729": INK, "#2b2933": "#263b50", "#413e52": "#3b6080", "#54667e": "#5189a6", "#70899f": "#86b4bf",
    "#8abec6": "#c3d9d0", "#988e84": "#9c8d78", "#bbae93": "#c9b48c", "#e1dca3": "#f7eab6",
    "#3f4a50": "#34474a", "#54726f": "#58726b", "#809e94": "#86a28a", "#a4b9aa": "#bccaa9",
}
TOWER_DOOR = {"#121729": INK, "#2a2f3b": "#4a2b19", "#3e3e4b": "#7b4626", "#52617a": "#a5622f", "#6e859a": "#c9843f"}
ROOF_WOOD = {                         # the grey-brown planks of the archer tower's roof and gallery posts
    "#121729": INK, "#2d2a36": "#3c2418", "#3d343c": "#5e3822", "#4d4143": "#7c4b2c", "#5b4e4a": "#9a6238",
    "#6d5f58": "#b87c48", "#57657b": "#6c7f8a", "#71889d": "#a3b4b3",
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def recolor(colors, table):
    """Colours of a sprite (N x 4) moved to the menu palette. Unknown colours stay."""
    out = colors.copy()
    lookup = {rgb(a): rgb(b) for a, b in table.items()}
    lookup.setdefault(rgb(OUTLINE), rgb(INK))
    for i, c in enumerate(colors):
        if c[3] == 255 and tuple(int(v) for v in c[:3]) in lookup:
            out[i, :3] = lookup[tuple(int(v) for v in c[:3])]
    return out


def unknown(colors, table):
    known = {rgb(a) for a in table} | {rgb(OUTLINE)}
    return ["#%02x%02x%02x" % tuple(c[:3]) for c in colors if c[3] == 255 and tuple(int(v) for v in c[:3]) not in known]


def split_labels(colors, index, mapped, inside, table):
    """Gives the pixels inside a region their own colours, mapped by another table. Returns colors, index, mapped."""
    colors, index = colors.copy(), index.copy()
    lookup = {rgb(a): rgb(b) for a, b in table.items()}
    for i in range(len(colors)):
        key = tuple(int(v) for v in colors[i, :3])
        if colors[i, 3] == 255 and key in lookup and (inside & (index == i)).any():
            index[inside & (index == i)] = len(colors)
            colors = np.concatenate([colors, colors[i:i + 1]])
            mapped = np.concatenate([mapped, np.array([[*lookup[key], 255]], np.uint8)])
    return colors, index, mapped


def recolor_soft(px, table, spread):
    """Blended colours slide along with the table colours near them; colours far from the table stay. px: float 0..255."""
    a = np.array([rgb(h) for h in table], np.float32)
    move = np.array([rgb(h) for h in table.values()], np.float32) - a
    w = np.exp(-((px[..., None, :] - a) ** 2).sum(-1) / (2 * spread ** 2))
    total = w.sum(-1, keepdims=True)
    return np.clip(px + (w @ move) / np.maximum(total, 1e-6) * np.clip(total / 0.35, 0, 1), 0, 255)


# ----------------------------------------------------------------- ground ---
# One palette per tile sheet: "lawn" is the colour of the grass field, the rest draws the bushy border and the cliff.
# hi/light/base/mid go to the four grass colours of the pack, shade and deep to its bushes.
ROCK = {"#506a69": "#4b5a59", "#669d9d": "#788a86", "#8cc3c4": "#b2bfae"}
GRASS_ROLES = {
    1: {"hi": "#b8b958", "light": "#9bb94e", "mid": "#80ac5e", "dark": "#618559", "shade": ["#3c7662"], "deep": ["#354f59"]},
    2: {"hi": "#93ba4f", "light": "#85b156", "mid": "#789e5f", "dark": "#658660", "shade": ["#5a7c57", "#3c7662"],
        "deep": ["#455a4b", "#354f59"]},
    5: {"hi": "#63a486", "light": "#569b8d", "mid": "#528e89", "dark": "#47777c", "shade": ["#3b6566"], "deep": ["#3e4c56"]},
}
GRASS = {
    1: {"hi": "#b9cc3c", "light": "#a3bd34", "mid": "#98b430", "dark": "#7d9f2d", "shade": "#55792a", "deep": "#345526"},
    2: {"hi": "#a5c238", "light": "#8fb230", "mid": "#86aa2d", "dark": "#6d962b", "shade": "#4a7629", "deep": "#2c5226"},
    5: {"hi": "#5f9c45", "light": "#4f8d3f", "mid": "#49853c", "dark": "#3d7538", "shade": "#2c5c33", "deep": "#1d412b"},
}
GRASS_INK = "#16241a"
WATER = "#4f86ad"
FOAM = {"#c6f0db": "#d6eaf5", "#458597": "#40739d"}


def ground(sheet):
    roles, colors = GRASS_ROLES[sheet], GRASS[sheet]
    out = dict(ROCK)
    out[OUTLINE] = GRASS_INK
    for role, pack in roles.items():
        for h in pack if isinstance(pack, list) else [pack]:
            out[h] = colors[role]
    return out
