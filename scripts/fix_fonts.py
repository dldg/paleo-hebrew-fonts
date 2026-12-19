#!/usr/bin/env python3
"""Post-build fixes for unhinted TTFs, as Google Fonts expects.

Equivalent to `gftools fix-nonhinting`: adds a `gasp` table (smoothing at
all sizes) and a `prep` program that turns on smart dropout control.

Usage:  python scripts/fix_fonts.py fonts/ttf/*.ttf
"""

import sys

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram


def fix(path):
    font = TTFont(path)

    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}  # grayscale + gridfit + symmetric smoothing
    font["gasp"] = gasp

    prep = newTable("prep")
    prep.program = ttProgram.Program()
    prep.program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
    font["prep"] = prep

    if "fpgm" not in font and "maxp" in font:
        maxp = font["maxp"]
        maxp.maxStackElements = max(getattr(maxp, "maxStackElements", 0), 2)

    font.save(path)
    print(f"fixed {path}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fix(p)
