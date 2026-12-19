"""Make "Keyboard" copies of the fonts, for personal use.

The real fonts encode Paleo-Hebrew in the Unicode Phoenician block, as Unicode
intends. These copies also map the ordinary Hebrew letters (U+05D0-05EA) to the
same shapes, so text typed on a normal Hebrew keyboard shows in Paleo-Hebrew:

- final letters (ך ם ן ף ץ) use the shape of their regular form;
- niqqud and cantillation marks map to an empty, zero-width glyph;
- maqaf (־) and sof pasuq (׃) show the word divider;
- Hebrew presentation forms (U+FB1D-FB4F) use the shape of their base letter.

They get their own family names ("Ktav Ivri Keyboard", "Ktav Ivri Cursive
Keyboard") so they never clash with the real fonts. They are not part of the
Google Fonts submission.

Usage: python scripts/make_keyboard_fonts.py fonts/ttf/KtavIvri-Regular.ttf ...
Writes fonts/keyboard/<Family>Keyboard-Regular.ttf.
"""

import os
import sys
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

HEBREW = "אבגדהוזחטיכלמנסעפצקרשת"
FINALS = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
DIVIDER = 0x1091F
DIVIDER_CHARS = [0x05BE, 0x05C3]          # maqaf, sof pasuq
NOT_MARKS = {0x05BE, 0x05C0, 0x05C3, 0x05C6}  # punctuation in the mark range
EMPTY = "hebrew.mark.empty"


def phoenician(letter):
    """The Phoenician-block code point for a Hebrew letter (finals folded)."""
    letter = FINALS.get(letter, letter)
    return 0x10900 + HEBREW.index(letter)


def hebrew_map():
    """Hebrew code point -> Phoenician code point, or None for an empty mark."""
    m = {}
    for cp in range(0x05D0, 0x05EB):
        m[cp] = phoenician(chr(cp))
    for cp in range(0x0591, 0x05C8):
        if cp not in NOT_MARKS and unicodedata.category(chr(cp)) == "Mn":
            m[cp] = None
    for cp in DIVIDER_CHARS:
        m[cp] = DIVIDER
    for cp in range(0xFB1D, 0xFB50):
        if unicodedata.category(chr(cp)) == "Cn":
            continue
        base = unicodedata.normalize("NFKD", chr(cp))[0]
        if base in HEBREW or base in FINALS:
            m[cp] = phoenician(base)
    return m


def keyboard_name(family):
    return family + " Keyboard"


def build(path, outdir):
    font = TTFont(path)
    cmap = font.getBestCmap()

    order = font.getGlyphOrder()
    if EMPTY not in order:
        font.setGlyphOrder(order + [EMPTY])
        font["glyf"][EMPTY] = Glyph()
        font["hmtx"][EMPTY] = (0, 0)

    added = {}
    for cp, target in hebrew_map().items():
        glyph = EMPTY if target is None else cmap.get(target)
        if glyph:
            added[cp] = glyph
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update({cp: g for cp, g in added.items()
                               if table.format != 4 or cp <= 0xFFFF})

    name = font["name"]
    family = name.getDebugName(1)
    style = name.getDebugName(2)
    new_family = keyboard_name(family)
    ps = new_family.replace(" ", "") + "-" + style
    version = font["head"].fontRevision
    for rec in name.names:
        if rec.nameID == 1:
            rec.string = new_family
        elif rec.nameID == 3:
            rec.string = f"{version:.3f};NONE;{ps}"
        elif rec.nameID == 4:
            rec.string = f"{new_family} {style}"
        elif rec.nameID == 6:
            rec.string = ps
    font["OS/2"].recalcUnicodeRanges(font)

    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, ps + ".ttf")
    font.save(out)
    print(f"{out}: {len(added)} Hebrew code points mapped")
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        build(p, "fonts/keyboard")
