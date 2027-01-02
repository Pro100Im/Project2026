"""Pack colour -> main menu colour. Right-hand colours are measured on the old art of the
menu, Tools/MenuBackdrop/MenuBack.src.png.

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
    # targets of the archery, coloured glass
    "#ffff93": "#fff2a0", "#f6703e": "#ee6a30", "#cc5050": "#cf4634", "#ffffff": "#fffaf0", "#b4f5bf": "#c8efc4",
    "#d4edc2": "#e0ecd0",
}
MOSSY = {k: BUILDINGS[k] for k in ("#3f4a50", "#54726f", "#809e94", "#a4b9aa")}
PLASTER = {k: BUILDINGS[k] for k in ("#988e84", "#bbae93", "#e1dca3", "#8c8379", "#615b59")}
SLATE = {                             # black roofs and battlements: the blue ones of the pack have the same shape
    "#2f2d31": "#263b50", "#413e52": "#3b6080", "#54667e": "#5189a6", "#70899f": "#86b4bf", "#7d95a5": "#86b4bf",
    "#8abec6": "#c3d9d0",
}
GREY_WOOD = {                         # the wood of black buildings
    "#333d41": "#5f3823", "#4b595a": "#8d532f", "#6e7675": "#bf7a42", "#737e7c": "#97613a", "#95a19c": "#d09a55",
    "#919694": "#e2ae66", "#959b78": "#e2ae66", "#c4c7c4": "#f4d59c",
}
BLACK = {                             # a whole black building
    **BUILDINGS, **SLATE, **GREY_WOOD, "#8c9695": "#a9bdac", "#5a6366": "#6d8886", "#b8c1c3": "#cdd9c6",
    "#c8a876": "#cf9f64", "#efe1ab": "#f8e6b2", "#605c5a": "#5d564e",
}
BLACK_DOOR = {"#2f2d31": "#4a2b19", "#413e52": "#7b4626", "#54667e": "#a5622f", "#70899f": "#c9843f", "#8abec6": "#e0a75e"}
SPIRE = {"#8c9695": "#a9bdac", "#899292": "#a9bdac", "#5a6366": "#6d8886", "#5c6362": "#6d8886", "#c4c7c4": "#cdd9c6", "#b8c1c3": "#cdd9c6"}
VIOLET = {                            # roof, glass and gold of the great mage tower
    "#583a7e": "#5b3a86", "#8a5cb2": "#8c58b8", "#7e48be": "#8148c0", "#e8b448": "#f0b446", "#a06830": "#a8662c",
    "#e2a4fa": "#e4a4f2", "#be8ede": "#c08ade",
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
PALADIN = {                           # the yellow cloth of the pack, golden arcs of a blow, the handle of the hammer
    "#886049": "#8c5730", "#dcaa46": "#e6a638", "#fffaba": "#fff0b4", "#d5cc45": "#f2bb42", "#ac9256": "#b9823a",
    "#b48150": "#b9743a", "#866353": "#8a5130", "#654848": "#573420",
}
GOBLINS = {
    "#8abc61": "#86b53f", "#417168": "#2f6a55",                                                         # skin
    "#714646": "#6e3f2c", "#8d6e52": "#96603a", "#9a7655": "#b27a48", "#404e55": "#39505a",             # hood, belt, shirt
    "#aea076": "#c9ae78", "#955c3c": "#a8542a", "#a66d79": "#b3616a", "#715a68": "#6d4f58", "#c99696": "#d99a94",
    "#cf8935": "#ef8a2b", "#ffdc00": "#ffd23c", "#ffffff": "#fff8dc",                                   # fire
}
ALLIES = {                            # what the knight has not got: hoods, hair, bows, tools, loads
    "#977b6b": "#9d683f", "#5e5455": "#603e2b", "#474144": "#46291d", "#ada081": "#c79d63",             # hood, curls
    "#434055": "#34597d", "#5e6f86": "#5394b3",                                                         # cloth of black units
    "#6d5e51": "#6f4a2e", "#a79158": "#bd8b46", "#8d6857": "#8d532f", "#bd8a59": "#bf7a42",             # arrow, bow
    "#a0b3b6": "#a9bfba", "#69777f": "#6c868f", "#daf3ee": "#e9f0e0", "#4c525c": "#3f4d58",             # iron
    "#b48150": "#b9743a", "#866353": "#8a5130", "#654848": "#573420", "#dab570": "#e0a75a", "#d5b583": "#e6bd84",
    "#cea554": "#dba243", "#ac7a58": "#b0703e",                                                         # wood
    "#e9f044": "#ffdf3a", "#fbffa8": "#fff5ae",                                                         # gold
    "#5cd0f4": "#5cc9ee", "#3898d6": "#3b93cf", "#2664a8": "#2a63a3", "#e2fcff": "#eafaf8", "#aaecfc": "#b2e8f4",
    "#9da0a7": "#9ba39d", "#dce0e6": "#dadfd4", "#727480": "#707c80", "#474c52": "#45525a", "#bec2ca": "#bcc4ba",
    "#763aaa": "#7a43a8", "#50267a": "#4f2c78", "#ac5ce2": "#a865d8", "#b2343a": "#b83a2c", "#e25850": "#e2603c",
    "#7a2230": "#7a2a26", "#386eb2": "#3a72ad", "#5ca0e2": "#62a5d8", "#264880": "#294c7c", "#e9c85a": "#f0c24e",
}
PORTRAITS = {                         # the plate behind a portrait, the steel and the skin in front of it
    "#688091": "#6695ad", "#5c6679": "#426a88", "#7fa4af": "#a5cdd2", "#3e4052": "#2a3f55",
    "#8c9695": "#a9bfba", "#5a6366": "#6c868f", "#b8c1c3": "#e9f0e0", "#44474b": "#3f4d58",
    "#a88f7a": "#a9824f", "#f6f8c4": "#fffbe0", "#3a8588": "#40739d",
}
HEALING = {"#385655": "#2f5f3a", "#b8ff00": "#c6f02c", "#82d259": "#86c83c"}
CREATURES = {
    "#7a624c": "#8c5a30", "#584c51": "#5b3a28", "#9f8e6c": "#c08a4f", "#8c9e9c": "#8f9c94",             # bear
    "#3cbe57": "#57b52c", "#4b867b": "#2e7a52", "#ffed44": "#ffd93a", "#693d5b": "#6b2f45",             # lizard
    "#ffb13e": "#ffae33", "#7a5f74": "#70405a", "#b97091": "#bf5f78", "#ffea94": "#ffe896", "#b9a58e": "#c4a67c",    # snake
    "#764e7b": "#7b458c", "#4c375e": "#4b2f66", "#b487a3": "#ba82b4", "#dde678": "#dbe34f", "#2c283e": "#2a2140",
    "#beb080": "#c7b26a",                                                                               # spider
    "#665a47": "#6e4a2a", "#5b8243": "#5a8829", "#7e7b55": "#9a7840", "#94a35c": "#9dbc3a", "#4f3939": "#4a2a20",
    "#375c46": "#2f5a2b", "#a7ab7a": "#c3b468", "#fff977": "#ffe84a",                                   # turtle
    "#6d5e51": "#6f4a2e", "#efe054": "#f6d540", "#af8c58": "#c08a45", "#b492a7": "#b57f96", "#514744": "#4b3022",
    "#b1a174": "#c4a262",                                                                               # gnoll
    "#ef6735": "#ee6424", "#975454": "#a03f33", "#a79158": "#bd8b46", "#f7bd90": "#fbbd84", "#4d4541": "#46301f",    # gnome
    "#f6d6a1": "#f8dca2", "#fdb2fc": "#f7a6f0", "#a479cd": "#9a62cb", "#af9e93": "#bb9a7c", "#4f4f70": "#43476f",
    "#457c71": "#2f6a55", "#ced9e0": "#d6dfe2", "#95d562": "#8fc63a", "#ba876a": "#b8743c", "#ebaaea": "#e69be2",
    "#816563": "#7b4a36", "#a7abb4": "#a5adb8",                                                         # hex shaman
    "#db8594": "#e78589", "#a76883": "#b55c74", "#815773": "#834260", "#ebb39f": "#f4b493", "#b65555": "#c04534",    # pig, spear goblin
    "#78a7ab": "#6f9fb5", "#667279": "#56677a", "#789e9c": "#8fa6a2", "#b8d2c3": "#c8d6c6", "#576064": "#4c5a66",
    "#3e4151": "#353c52", "#cfbb85": "#e0b870", "#92806f": "#99754f", "#7a685d": "#7b5637", "#9f976a": "#ad8f52",
    "#e9e5b2": "#f6eab5", "#ac8aa0": "#b37d94", "#435060": "#3d5070", "#d3c08c": "#e3bf78", "#e1cbd1": "#e6c6c8",    # minotaur
    "#b3845f": "#b9743a", "#2d3047": "#2a3350", "#dab667": "#e2ae52", "#faf1cd": "#fbf2cf", "#d7bca3": "#dcb58f",
    "#6e5850": "#6e4128", "#dec48b": "#eac07a", "#886664": "#8d4f38", "#f0e792": "#f6e088",             # panda
    "#e6d579": "#f3d268", "#be7a42": "#d27a2f", "#945656": "#9b4532", "#b98664": "#c07c46", "#f780cd": "#f37bb8",
    "#785680": "#7a4a80", "#c4a05c": "#d2a048", "#b55eac": "#b5549a", "#fef07c": "#ffea62",             # bomb fish
    "#405e86": "#34618c", "#473e60": "#2d3c62", "#edab5d": "#f3a545", "#6faaaf": "#6ba6bd", "#f9ff74": "#fff266",
    "#aa805f": "#b0733e", "#e0e07f": "#f0dc6a",                                                         # bomb
    "#289092": "#2590a3", "#bfc3bf": "#ccd2c6", "#195d6b": "#1b5876", "#6f9193": "#6c8ea4", "#e0dbcf": "#ece2cb",
    "#365862": "#2f5269", "#40ac92": "#3cabb0", "#9ec9be": "#a7cfc8", "#b9cbc4": "#c7d3c9", "#c8b686": "#d9b473",
    "#8db3a5": "#8fb4b8", "#3a8588": "#40739d", "#c6f0db": "#d6eaf5",                                   # sharks
    "#7a6756": "#7d5534", "#494544": "#40332c", "#a88774": "#b07f58", "#f3fff8": "#fffdf0", "#ff4242": "#f23c2a",    # skull
    "#3a4859": "#33476a", "#596975": "#577089", "#352945": "#3a2752", "#aaab90": "#b3a888",             # thief
    "#718f5a": "#749a35", "#597557": "#4d7a35", "#845e54": "#8a4f33", "#b09377": "#bb8b59", "#4e5c56": "#3d5540",
    "#574045": "#54312a", "#e0bf6d": "#ecb94f", "#a6805b": "#b0743d", "#99a676": "#a3ae55", "#bbad7c": "#cbad68",
    "#9e5ba2": "#a04f95", "#e1609e": "#e0588c",                                                         # troll
}
TRUNK = {"#7e9aa0": "#4a2f22", "#d6b6a5": "#855131", "#fff2e2": "#b57a45"}
TREES = {
    "#49655c": "#2f5a2b", "#699157": "#5a8829", "#bbbc41": "#8db32a", "#f1d15f": "#c2d441",
    "#6e7e53": "#3d6428", "#cc9257": "#6f9626", "#e5c258": "#9dbc2f", "#fffb7c": "#c9d63c",
    **TRUNK,
}
NATURE = {
    "#506a69": "#475a57", "#669d9d": "#738c85", "#8cc3c4": "#a9bdab",                                   # rock
    "#36444e": "#1f3d2a", "#40666c": "#2f5a2b", "#377a73": "#3c6a2c", "#499890": "#5a8a2e", "#2d745f": "#356329",
    "#52995e": "#5a8829", "#6aab5a": "#76a02a", "#7da147": "#6f9a28", "#91bc4c": "#8db32a", "#9acc50": "#a2c437",
    "#a1b74c": "#9dbc2f", "#c7cc67": "#c9d64a",
}
TWIGS = {"#36444e": "#2c5633", "#40666c": "#467632", "#499890": "#74a238", "#9acc50": "#bcdb4e"}            # small leaves between much ink

WOOD = {"#dab570": "#e0a75a", "#b48355": "#b9743a", "#866353": "#8a5130", "#5a4646": "#573420",             # planks and beams
        "#caa371": "#d49a5a", "#d5b583": "#e6bd84", "#614848": "#5f3823"}
BONES = {"#cbc7a9": "#ebe0b9", "#9e9a7e": "#bba980", "#6c6863": "#7d6c57",
         "#846f57": "#8f6239", "#a0966f": "#b98f52", "#6d554d": "#6b4029"}                                 # stakes under the skulls
CLOUDS = {"#e5e9cd": "#f6f1df", "#dbd8be": "#e2d9c3"}
SMOKE = {"#ffffff": "#fffaf0", "#ced9e0": "#dcdcd8", "#a7abb4": "#b4b4bf", "#7c7c86": "#878a9e"}
BLAST = {"#ffffff": "#fffaf0", "#ffdc00": "#ffd43a", "#cf8935": "#f0902c", "#955c3c": "#b4501f", "#484444": "#565468"}
FLAME = {"#fff4be": "#fff3c4", "#f7c43a": "#ffcf45", "#f59616": "#f9a22c", "#fa6f0b": "#f1741f", "#d82f0a": "#d1431c",
         "#a02314": "#a3301c", "#684034": "#7d4c36", "#462c2a": "#553330", "#2d1c21": "#35232c", "#605458": "#6f6877",
         "#3a2e32": "#474458", "#4a1416": "#4a1f22", "#8c8086": "#9a93a3",
         "#bab0b4": "#c8c1cc"}
ICE = {"#e8faff": "#f4fbfa", "#bdebf5": "#c3e6ee", "#5edfe1": "#7fd4dd", "#4caec7": "#55a7c6", "#3d88b5": "#3f7fae",
       "#497792": "#4a7596", "#2e3950": "#1c2338", "#263a60": "#1c2338", "#f6fcff": "#f8fcf8", "#80c8f6": "#8cc8ec"}
ICONS = {"#161c2e": "#1c2338", "#654848": "#573420", "#866353": "#7b4626", "#a96c4f": "#a05c2e", "#b48150": "#bf7a3e", "#dab570": "#e2ae66",
         "#c2a467": "#d69a4c", "#795454": "#7a4a26", "#a3785b": "#a9692f", "#bf955a": "#d08f3c", "#cea554": "#e0a03c", "#e5c954": "#f2b93c",
         "#e9f044": "#ffd43a", "#ffffff": "#fffaf0", "#904e7c": "#8c3f56", "#977b6b": "#9a6f4a", "#b45076": "#b8405a", "#d5b583": "#e0b47c",
         "#ef515c": "#e2503f", "#efe1ab": "#f3e3ba", "#f9856c": "#f08262", "#ffbc88": "#ffc08a", "#4697ac": "#3f7fa3", "#4a5a67": "#48596c",
         "#4a6982": "#456a88", "#73858f": "#72879a", "#98bec3": "#9fbfcb", "#daf3ee": "#e6f2ee", "#755359": "#6b3a34", "#b16363": "#a8462c",
         "#f6844f": "#ea7a35", "#fbb881": "#ffbe7c", "#fdbe8a": "#ffbe7c", "#9b9fa9": "#9499ab", "#cedce1": "#d6dcdc", "#3076da": "#3a78bd",
         "#3454b0": "#34569a", "#3a96ee": "#4495d4", "#7ed6ff": "#8fd0ec", "#9ecde8": "#a8cfe2", "#d6f0fa": "#e0f0f2"}
COIN = {"#182048": "#1c2338", "#3e1c28": "#1c2338", "#4a2812": "#1c2338", "#d69624": "#eaa02f", "#f2cf55": "#ffd043", "#a66216": "#b56a22",
        "#ffe882": "#ffe98f", "#885430": "#8c5128", "#be8048": "#c98642"}
STEEL = {"#8a7a6c": "#8b8a90", "#b5a898": "#b9bcc0", "#5a4a40": "#565a68", "#dcd4c8": "#dfe3e2"}               # brownish iron of the bought icons
MAGIC = {"#8ef442": "#95e03e", "#2cb030": "#41ab37", "#0e5428": "#27653a", "#e8ffb0": "#eff8bd",                 # polymorph
         "#7d5aa8": "#7b5aa6", "#b08ce0": "#b392dd", "#ecdebc": "#ecdcb4", "#f7eccd": "#f8edcb", "#fffaff": "#fffaf0"}
MINES = {
    "#506a69": "#475a57", "#669d9d": "#738c85", "#8cc3c4": "#a9bdab", "#3c474b": "#33403f", "#d0deb5": "#d3dcb0",     # rock, moss
    "#b48355": "#b9743a", "#866353": "#8a5130", "#dab570": "#e0a75a", "#9e785d": "#9f6438",                           # wood
    "#e9f044": "#ffdf3a", "#cea554": "#dba243", "#f6d63e": "#ffd23c", "#b27428": "#b9742a", "#ffc448": "#ffc53f",     # gold
    "#95fafb": "#a8f3f6", "#2bf2f5": "#46dcef", "#3898d6": "#3b93cf", "#5cd1f3": "#5cc9ee", "#e1fcfe": "#eafaf8",     # crystal
}
RUNES = {                             # the violet-grey rock of the rune stones
    "#727380": "#6d7189", "#9c9ea7": "#a6a8b5", "#474b56": "#434a63", "#32323f": "#2c314a", "#9e6f4d": "#a86a38",
    "#745144": "#7b4a2c", "#543c39": "#54301f", "#ffc448": "#ffc53f",
}
TIMBER = {                            # logs, planks and scaffolds of the sawmill and the building sites
    "#4a3f43": "#5a3722", "#604e4a": "#74472a", "#725c51": "#8a5631", "#90735c": "#ad713c", "#584e48": "#613c25",
    "#695d52": "#7a4c2b", "#7d6c5a": "#94602f", "#9d8669": "#b88046", "#a89373": "#c08a4d", "#bcac8a": "#d7ab6c",
    "#caab7d": "#dfae68", "#675d53": "#7a4c2b", "#8b7962": "#a26a37", "#454041": "#4f3120", "#96745b": "#b0703c",
    "#664e49": "#764527", "#3a3238": "#432a1e", "#7f6354": "#8f5630", "#d8c188": "#ebc583", "#9c876c": "#b88046",
    "#a75a3b": "#c2582f", "#8f4d33": "#a84626", "#7a422b": "#8c3a21", "#6a3a26": "#76321f", "#562f1e": "#5c281a",      # red roof
    "#ffc448": "#ffc53f",
}
FALLEN = {"#ffffff": "#fffaf0", "#efe1ab": "#f3e3ba", "#d5b583": "#cfa97a", "#977b6b": "#8a6a55"}          # the skull of a dead unit
SHEEP = {"#ffffff": "#fffaf0", "#e9d8c9": "#ecd6bd", "#90b7af": "#a3b7b3", "#586c7b": "#53687d", "#3f4c56": "#36465a"}
GARDEN = {                                                                                                # mushrooms, plants, pumpkins, a scarecrow
    "#db4c4c": "#d9442f", "#7c4e5f": "#8c3a35", "#bcada7": "#c6ae92", "#f1e2b9": "#f8e6b2",
    "#7cbb4e": "#8db32a", "#529650": "#5a8829", "#387253": "#3a6a2c", "#3d4f4d": "#28452c",
    "#e0bd60": "#f6bd4c", "#cc804b": "#e4842f", "#a55a50": "#b9532a", "#774352": "#7d3626",
    "#e7e45a": "#f4d54a", "#b6a66a": "#cda550", "#8e7b67": "#8f6d45", "#efe1ab": "#f8e6b2",
    "#50ada4": "#62a9bb", "#3e8698": "#417f9f", "#404e75": "#33506f", "#8e4b64": "#94382f",
}
WATERSIDE = {                                                                                             # the cave's eyes, a rubber duck
    "#40474c": "#36444a", "#d9945f": "#f3a03c", "#deec4b": "#f7d93c", "#c9a35e": "#dd9a38", "#ff6161": "#f0613a",
    "#3e5d6f": "#3d6a90", "#387f83": "#40739d", "#47aba9": "#5a93bd",
}


# The game's own towers were drawn over the pack's black buildings: dark stone becomes blue, the rest as above.
TOWERS = {
    "#121729": INK, "#2b2933": "#263b50", "#413e52": "#3b6080", "#54667e": "#5189a6", "#70899f": "#86b4bf",
    "#8abec6": "#c3d9d0", "#988e84": "#9c8d78", "#bbae93": "#c9b48c", "#e1dca3": "#f7eab6",
    "#3f4a50": "#34474a", "#54726f": "#58726b", "#809e94": "#86a28a", "#a4b9aa": "#bccaa9",
}
TOWER_DOOR = {"#121729": INK, "#2a2f3b": "#4a2b19", "#3e3e4b": "#7b4626", "#52617a": "#a5622f", "#6e859a": "#c9843f"}
BURNT_DOOR = {                        # the same door in the green light of the chaos tower
    **TOWER_DOOR, "#26242c": "#3c2418", "#36323c": "#553019", "#3d3943": "#6d4024", "#43413f": "#5c361f", "#494e3a": "#6f4527",
    "#575a63": "#a5622f", "#665f61": "#a5622f", "#6e605d": "#b06c36", "#726956": "#a96c3b",
}
ROOF_WOOD = {                         # the grey-brown planks of the archer tower's roof and gallery posts
    "#121729": INK, "#2d2a36": "#3c2418", "#3d343c": "#5e3822", "#4d4143": "#7c4b2c", "#5b4e4a": "#9a6238",
    "#6d5f58": "#b87c48", "#57657b": "#6c7f8a", "#71889d": "#a3b4b3",
}


ROOF_RED = {                          # the painted roof, flag and golden bands of the third level
    "#3c1326": "#4f1822", "#55182a": "#7a2026", "#701f2d": "#a32c27", "#972930": "#c83c2c",
    "#603a24": "#6a3f1f", "#825126": "#935d25", "#9b6429": "#b4752a", "#b0732b": "#cd8d31", "#ce9338": "#e8ae40",
    "#dfa945": "#f7c451",
}
ROOF_SLATE = {                        # blended slates of the sawmill
    "#2a2834": "#22344a", "#35363f": "#2a425a", "#3d4252": "#345775", "#4c5b70": "#4a7c9d", "#5c6b7c": "#699db7",
    "#6d7986": "#8ab7c4",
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


def rows_of(colors, names):
    """Mask of the rows of colors (N x 4) that are among the given hex colours."""
    wanted = {rgb(h) for h in names}
    return np.array([c[3] == 255 and tuple(int(v) for v in c[:3]) in wanted for c in colors], bool)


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


def strangers(names, table):
    """The colours of the list that are far from everything in the table."""
    a = np.array([rgb(h) for h in [*table, OUTLINE]], np.float32)
    return [h for h in names if np.sqrt(((a - np.array(rgb(h), np.float32)) ** 2).sum(-1)).min() > 36]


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
