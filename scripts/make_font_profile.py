"""Package fonts in an iOS/iPadOS configuration profile (.mobileconfig).

iOS cannot install a .ttf opened from AirDrop or Files, but it installs fonts
from a configuration profile: AirDrop the .mobileconfig to the iPhone, then
Settings > Profile Downloaded > Install. The fonts then appear in apps that let
you choose a font (Pages, Keynote, Word, ...). The profile is unsigned, so iOS
shows it as "Not Verified"; it contains only the fonts.

Usage: python scripts/make_font_profile.py OUT.mobileconfig FONT.ttf [FONT.ttf ...]
"""

import os
import plistlib
import sys
import uuid

from fontTools.ttLib import TTFont

NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/dldg/paleo-hebrew-fonts")
ID = "io.github.dldg.ktavivri"


def font_payload(path):
    ps = TTFont(path)["name"].getDebugName(6)
    full = TTFont(path)["name"].getDebugName(4)
    with open(path, "rb") as f:
        data = f.read()
    return {
        "PayloadType": "com.apple.font",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"{ID}.font.{ps}",
        "PayloadUUID": str(uuid.uuid5(NAMESPACE, ps)).upper(),
        "PayloadDisplayName": full,
        "Name": full,
        "Font": data,
    }


def build(out, fonts):
    profile = {
        "PayloadType": "Configuration",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"{ID}.keyboard-fonts",
        "PayloadUUID": str(uuid.uuid5(NAMESPACE, "keyboard-fonts")).upper(),
        "PayloadDisplayName": "Ktav Ivri Keyboard fonts",
        "PayloadDescription": "Paleo-Hebrew fonts Ktav Ivri Keyboard and Ktav Ivri Cursive "
                              "Keyboard. Type Hebrew and it shows in Paleo-Hebrew.",
        "PayloadOrganization": "Ktav Ivri Project",
        "PayloadRemovalDisallowed": False,
        "PayloadContent": [font_payload(p) for p in fonts],
    }
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        plistlib.dump(profile, f)
    print(f"{out}: {len(fonts)} fonts")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2:])
