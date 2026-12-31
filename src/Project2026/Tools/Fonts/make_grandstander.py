"""Makes the font of the game from the variable Grandstander (Tyler Finck / ETC, SIL Open Font License 1.1).

    python Tools/Fonts/make_grandstander.py Grandstander[wght].ttf      needs fontTools

Takes the weight 900 and fits it to the layouts drawn for the pixel font Thaleah: SIZE of the letters, the same line height,
capitals in the middle of the line. So font sizes in the USS files stay as they were.
After a run open Unity and update the atlas of "Assets/UI Toolkit/Fonts/Grandstander Digits SDF" (damage numbers);
the interface font fills its atlas by itself.
"""
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Assets", "UI Toolkit", "Fonts", "GrandstanderGame.ttf")
SIZE = 0.78                                     # against the size the font has by itself
ASCENT, DESCENT, GAP = 0.702, -0.214, 0.09      # in ems; Thaleah: 0.666, -0.25, 0.09 with lower capitals
NAME = "Grandstander Game"


def main():
    font = instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 900})
    em = font["head"].unitsPerEm = round(font["head"].unitsPerEm / SIZE)
    lines, os2 = font["hhea"], font["OS/2"]
    lines.ascent, lines.descent, lines.lineGap = (round(v * em) for v in (ASCENT, DESCENT, GAP))
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = lines.ascent, lines.descent, lines.lineGap
    os2.usWinAscent, os2.usWinDescent = lines.ascent, -lines.descent
    os2.usWeightClass = 900
    names = font["name"]
    for i in (16, 17, 21, 22, 25):
        names.removeNames(nameID=i)
    for i, text in {1: NAME, 2: "Regular", 3: NAME + " Black", 4: NAME, 6: NAME.replace(" ", "")}.items():
        names.removeNames(nameID=i)
        names.setName(text, i, 3, 1, 0x409)
    font.save(OUT)


if __name__ == "__main__":
    main()
