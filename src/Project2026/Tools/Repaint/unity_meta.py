"""Turns the .meta of a pack file into the .meta of its repainted, k times larger version.

Works on the text and touches only the listed fields, so names, guids and sprite ids cannot change by accident.
Always starts from the untouched .meta kept in Tools/Repaint/source, never from an already scaled one.

No mipmaps: Unity compresses a picture with mipmaps only if its sides are powers of two, the others would take four times
the memory. The camera never zooms out, a screen pixel covers at most about two pixels of a picture: bilinear is enough.
Icons are the exception: a window shows them four or five times smaller, there thin lines would fall apart into dots.
"""
import hashlib
import re

SIZES = (32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384)


def _set(text, field, value):
    out, n = re.subn(rf"^( *{field}: ).*$", rf"\g<1>{value}", text, flags=re.M)
    assert n, f"no field {field}"
    return out


def _number(value):
    return re.sub(r"\.?0+$", "", f"{value:.4f}") if value % 1 else str(int(value))


def rects(text):
    """(x, y, width, height) of the sprites of a sheet, y from below."""
    found = re.findall(r"^      rect:\n.*\n((?:        (?:x|y|width|height): .*\n){4})", text, re.M)
    return [tuple(int(float(v)) for v in re.findall(r": ([-\d.]+)$", body, re.M)) for body in found]


def scale_png_meta(text, k, size, rects=None):
    """size: (width, height) of the new picture. rects: {sprite name: (x, y, w, h)} when the sheet has a new layout."""
    ppu = float(re.search(r"^  spritePixelsToUnits: (.*)$", text, re.M).group(1))
    text = _set(text, "spritePixelsToUnits", _number(ppu * k))
    text = _set(text, "enableMipMap", 0)
    text = _set(text, "filterMode", 1)
    text = _set(text, "textureCompression", 2)
    needed = next(s for s in SIZES if s >= max(size))
    limit = max(needed, 2048)
    text = re.sub(r"^( *maxTextureSize: )(\d+)$", lambda m: m.group(1) + str(max(limit, int(m.group(2)))), text, flags=re.M)

    def rect(match):
        name, head, body = match.group(1), match.group(2), match.group(3)
        if rects is not None:
            values = rects[name]
        else:
            values = [float(v) * k for v in re.findall(r": ([-\d.]+)$", body, re.M)]
        lines = [re.sub(r": .*$", ": " + _number(v), line) for line, v in zip(body.splitlines(), values)]
        return f"      name: {name}\n{head}" + "\n".join(lines) + "\n"

    return re.sub(r"^      name: (.*)\n(      rect:\n        serializedVersion: 2\n)((?:        (?:x|y|width|height): .*\n){4})",
                  rect, text, flags=re.M)


def icon_meta(text, in_world):
    """For a picture that windows show much smaller. The bias of -1 keeps it as sharp in the world as the frames of its
    animation, which have no mipmaps. Graphics settings that drop the biggest mipmap must not touch it."""
    for field, value in (("enableMipMap", 1), ("ignoreMipmapLimit", 1), ("filterMode", 2), ("mipBias", -1 if in_world else -0.3)):
        text = _set(text, field, value)
    return text


def add_sprites(text, sprites):
    """Adds sprites to a sheet. sprites: [(name, (x, y, w, h), name of the sprite to copy the other settings from)].
    Ids are made from the file's guid and the name, so a second run gives the same ids. Returns text, {name: id}."""
    guid = re.search(r"^guid: (\w+)$", text, re.M).group(1)
    blocks = {re.search(r"      name: (.*)\n", b).group(1): b
              for b in re.findall(r"^    - serializedVersion: 2\n(?:      .*\n)+", text, re.M)}
    ids, new, table = {}, [], []
    for name, rect, like in sprites:
        digest = hashlib.md5(f"{guid}/{name}".encode()).hexdigest()
        ids[name] = int(digest[:16], 16) - (1 << 63) or 1
        block = re.sub(r"^      name: .*$", f"      name: {name}", blocks[like], count=1, flags=re.M)
        for field, v in zip(("x", "y", "width", "height"), rect):
            block = re.sub(rf"^        {field}: .*$", f"        {field}: {_number(v)}", block, count=1, flags=re.M)
        block = re.sub(r"^      spriteID: .*$", f"      spriteID: {digest}", block, count=1, flags=re.M)
        new.append(re.sub(r"^      internalID: .*$", f"      internalID: {ids[name]}", block, count=1, flags=re.M))
        table.append(f"      {name}: {ids[name]}\n")
    last = list(blocks.values())[-1]
    text = text.replace(last, last + "".join(new))
    head = "    nameFileIdTable:\n"
    assert text.count(head) == 1
    return text.replace(head, head + "".join(table)), ids


def sprite_ids(text):
    """{sprite name: internal id} of a sheet."""
    return {n: int(i) for n, i in re.findall(r"^      name: (.*)\n(?:      .*\n|        .*\n)*?      internalID: (-?\d+)$",
                                            text, re.M)}


def scale_aseprite_meta(text, k, atlas_size, pivot=None):
    """atlas_size: side of the texture Unity packs the frames into. The platform override is what gives it more than 2048
    pixels and compresses it (BC7): without one the importer leaves it at 32 bits per pixel.
    pivot: (x, y) as parts of the canvas, for a file whose pivots were moved by hand. The importer throws those away as
    soon as a frame changes its size, so they become the file's own setting.
    The list of cells is put in the order of the frames: that is how the new file holds them, and the importer hands the
    old sprite ids to the new frames by their place in this list."""
    ppu = float(re.search(r"^    spritePixelsToUnits: (.*)$", text, re.M).group(1))
    text = _set(text, "spritePixelsToUnits", _number(ppu * k))
    text = _set(text, "enableMipMap", 0)
    text = _set(text, "filterMode", 1)
    if pivot:
        text = _set(text, "defaultPivotAlignment", 9)
        text = _set(text, "customPivotPosition", f"{{x: {pivot[0]}, y: {pivot[1]}}}")
    (cells,) = re.finditer(r"^    cells:\n((?:    - .*\n(?:      .*\n)+)+)", text, re.M)
    in_order = sorted(re.findall(r"    - .*\n(?:      .*\n)+", cells.group(1)),
                      key=lambda cell: int(re.search(r"^      frameIndex: (\d+)$", cell, re.M).group(1)))
    text = text[:cells.start(1)] + "".join(in_order) + text[cells.end(1):]
    entry = "".join(f"""
  - serializedVersion: 4
    buildTarget: {target}
    maxTextureSize: {next(s for s in SIZES if s >= max(atlas_size, 2048))}
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 2
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: {int(target != 'DefaultTexturePlatform')}
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0""" for target in ("DefaultTexturePlatform", "Standalone"))
    text, n = re.subn(r"^  platformSettings:(?: \[\]|(?:\n  - .*|\n    .*)+)$", lambda _: "  platformSettings:" + entry, text, flags=re.M)
    assert n == 1, "no platform settings"
    return text
