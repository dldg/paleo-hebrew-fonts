"""Make a macOS keyboard layout that types Paleo-Hebrew (Unicode Phoenician block).

The letters sit on the keys of the standard Mac Hebrew layout (ש on A, ד on S,
ק on E, ...), so anyone who types Hebrew already knows where they are. The
final-letter keys (ך ם ן ף ץ) type the regular letter, since Paleo-Hebrew has
no final forms. The "/" key (where the Hebrew layout has its period) types the
word divider 𐤟.

- Shift: the same letters; digits and punctuation as on a US keyboard.
- Option: Phoenician numbers on 1, 2, 3 (one, two, three), 0 (ten),
  - (twenty) and = (hundred).
- Command and Control: US QWERTY, so shortcuts such as ⌘C and ⌘V keep working.

Usage: python scripts/make_keylayout.py OUT.keylayout
Install: copy to ~/Library/Keyboard Layouts, log out and in, then add
"Paleo-Hebrew" in System Settings > Keyboard > Text Input > Edit.
"""

import sys

HEBREW = "אבגדהוזחטיכלמנסעפצקרשת"
FINALS = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
DIVIDER = "\U0001091F"

# Mac key code -> Hebrew letter, as on the standard Mac Hebrew layout.
HEBREW_KEYS = {
    14: "ק", 15: "ר", 17: "א", 16: "ט", 32: "ו", 34: "ן", 31: "ם", 35: "פ",
    0: "ש", 1: "ד", 2: "ג", 3: "כ", 5: "ע", 4: "י", 38: "ח", 40: "ל", 37: "ך", 41: "ף",
    6: "ז", 7: "ס", 8: "ב", 9: "ה", 11: "נ", 45: "מ", 46: "צ", 43: "ת", 47: "ץ",
}

# US QWERTY: key code -> (unshifted, shifted).
US = {
    0: "aA", 1: "sS", 2: "dD", 3: "fF", 4: "hH", 5: "gG", 6: "zZ", 7: "xX", 8: "cC",
    9: "vV", 10: "§±", 11: "bB", 12: "qQ", 13: "wW", 14: "eE", 15: "rR", 16: "yY",
    17: "tT", 18: "1!", 19: "2@", 20: "3#", 21: "4$", 22: "6^", 23: "5%", 24: "=+",
    25: "9(", 26: "7&", 27: "-_", 28: "8*", 29: "0)", 30: "]}", 31: "oO", 32: "uU",
    33: "[{", 34: "iI", 35: "pP", 37: "lL", 38: "jJ", 39: "'\"", 40: "kK", 41: ";:",
    42: "\\|", 43: ",<", 44: "/?", 45: "nN", 46: "mM", 47: ".>", 50: "`~",
}

# Keys that are the same in every map: editing, arrows, keypad.
FIXED = {
    36: "\r", 48: "\t", 49: " ", 51: "\b", 53: "\x1b", 52: "\x03", 76: "\x03",
    117: "\x7f", 115: "\x01", 119: "\x04", 116: "\x0b", 121: "\x0c",
    123: "\x1c", 124: "\x1d", 125: "\x1f", 126: "\x1e", 71: "\x1b",
    65: ".", 67: "*", 69: "+", 75: "/", 78: "-", 81: "=",
    82: "0", 83: "1", 84: "2", 85: "3", 86: "4", 87: "5", 88: "6", 89: "7", 91: "8", 92: "9",
    **{k: "\x10" for k in (122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111, 105, 107, 113, 106)},
}

NUMBERS = {18: "\U00010916", 19: "\U0001091A", 20: "\U0001091B",
           29: "\U00010917", 27: "\U00010918", 24: "\U00010919"}


def paleo(letter):
    return chr(0x10900 + HEBREW.index(FINALS.get(letter, letter)))


def maps():
    base, shift = {}, {}
    for code, (lo, hi) in US.items():
        base[code], shift[code] = lo, hi
    for code, letter in HEBREW_KEYS.items():
        # On shift, the letter keys that carry punctuation in US keep it unshifted.
        base[code] = shift[code] = paleo(letter)
    base[12], base[13] = "/", "'"      # as on the Hebrew layout
    shift[12], shift[13] = "?", '"'
    base[39], shift[39] = ",", '"'     # Hebrew layout: comma on the ' key
    base[44], shift[44] = DIVIDER, "?"  # word divider where Hebrew has its period
    option = dict(base)
    option.update(NUMBERS)
    command = {code: lo for code, (lo, hi) in US.items()}
    return [base, shift, option, command]


def encode(text):
    """XML attribute value; characters outside the BMP as UTF-16 surrogate
    pairs, as macOS keyboard layouts store them."""
    out = []
    for ch in text:
        cp = ord(ch)
        if cp > 0xFFFF:
            cp -= 0x10000
            out.append(f"&#x{0xD800 + (cp >> 10):04X};&#x{0xDC00 + (cp & 0x3FF):04X};")
        elif cp < 0x20 or cp == 0x7F or ch in "&<>\"'":
            out.append(f"&#x{cp:04X};")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def keylayout():
    lines = [
        '<?xml version="1.1" encoding="UTF-8"?>',
        '<!DOCTYPE keyboard SYSTEM "file://localhost/System/Library/DTDs/KeyboardLayout.dtd">',
        '<keyboard group="126" id="-19841" name="Paleo-Hebrew" maxout="2">',
        '  <layouts>',
        '    <layout first="0" last="17" modifiers="mods" mapSet="maps"/>',
        '  </layouts>',
        '  <modifierMap id="mods" defaultIndex="0">',
        '    <keyMapSelect mapIndex="0"><modifier keys=""/><modifier keys="caps"/></keyMapSelect>',
        '    <keyMapSelect mapIndex="1"><modifier keys="anyShift caps?"/></keyMapSelect>',
        '    <keyMapSelect mapIndex="2"><modifier keys="anyOption anyShift? caps?"/></keyMapSelect>',
        '    <keyMapSelect mapIndex="3"><modifier keys="command anyShift? anyOption? caps? anyControl?"/>'
        '<modifier keys="anyControl anyShift? anyOption? caps?"/></keyMapSelect>',
        '  </modifierMap>',
        '  <keyMapSet id="maps">',
    ]
    for i, m in enumerate(maps()):
        lines.append(f'    <keyMap index="{i}">')
        for code, out in sorted({**FIXED, **m}.items()):
            lines.append(f'      <key code="{code}" output={encode(out)}/>')
        lines.append('    </keyMap>')
    lines += ['  </keyMapSet>', '</keyboard>', '']
    return "\n".join(lines)


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(keylayout())
    print(sys.argv[1])
