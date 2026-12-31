"""Turns the .meta of a pack file into the .meta of its repainted, k times larger version.

Works on the text and touches only the listed fields, so names, guids and sprite ids cannot change by accident.
Always starts from the untouched .meta kept in Tools/Repaint/source, never from an already scaled one.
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


def scale_png_meta(text, k, size, mipmaps, bilinear=True, rects=None):
    """size: (width, height) of the new picture. rects: {sprite name: (x, y, w, h)} when the sheet has a new layout."""
    ppu = float(re.search(r"^  spritePixelsToUnits: (.*)$", text, re.M).group(1))
    text = _set(text, "spritePixelsToUnits", _number(ppu * k))
    text = _set(text, "enableMipMap", int(mipmaps))
    text = _set(text, "filterMode", 2 if mipmaps else int(bilinear))          # 2 = trilinear: no jump between mip levels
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


def scale_aseprite_meta(text, k, atlas_size):
    """atlas_size: side of the texture Unity packs the frames into; above 2048 it needs a platform override."""
    ppu = float(re.search(r"^    spritePixelsToUnits: (.*)$", text, re.M).group(1))
    text = _set(text, "spritePixelsToUnits", _number(ppu * k))
    text = _set(text, "enableMipMap", 1)
    text = _set(text, "filterMode", 2)
    if atlas_size > 2048:
        limit = next(s for s in SIZES if s >= atlas_size)
        entry = "".join(f"""
  - serializedVersion: 4
    buildTarget: {target}
    maxTextureSize: {limit}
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
        assert "  platformSettings: []" in text
        text = text.replace("  platformSettings: []", "  platformSettings:" + entry)
    return text
