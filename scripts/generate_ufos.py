#!/usr/bin/env python3
"""Generate draft UFO sources for the two Paleo-Hebrew families.

Each letter is described as a *skeleton*: a list of pen strokes in a
1000-unit em, using three vertical zones (body, ascender, descender; see
BODY/ASC/DESC below). The script turns the skeletons into filled outlines
in two ways:

* Ktav Ivri         -- formal style after carved inscriptions (Siloam) and
                       the formal letter images: upright, even strokes,
                       flat ends, softly rounded corners.
* Ktav Ivri Cursive -- ink style after the ostraca (Lachish, Arad): its own
                       skeletons for letters whose shape differs (CURSIVE),
                       forward lean, smooth turns, and a round "brush" pen
                       that tapers where the stroke lifts.

These are DRAFTS meant to bootstrap the project. Once you start refining
glyphs by hand in a font editor (Fontra, FontForge, Glyphs...), edit the
UFOs in sources/ directly and stop running this script, or it will
overwrite your work (it refuses unless you pass --force).

Usage:  python scripts/generate_ufos.py [--force]
"""

import argparse
import math
import shutil
import sys
from pathlib import Path

import pathops
import ufoLib2
from fontTools.pens.cu2quPen import Cu2QuPen

from fitcurves import fit_path
from spacing import collision_kerning, edges, profile

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"

VERSION_MAJOR, VERSION_MINOR = 0, 100  # -> "Version 0.100"
COPYRIGHT = (
    "Copyright 2026 The Ktav Ivri Project Authors "
    "(https://github.com/dldg/paleo-hebrew-fonts)"
)

# --------------------------------------------------------------------------
# Vertical zones.  Like modern Hebrew (and Latin), Paleo-Hebrew letters are
# NOT all the same height: most sit in a shared body zone, lamed rises above
# it, and several letters have long stems or tails that drop below the
# baseline (kaf, mem, nun, pe, sade, qof, waw ...). Observed on the Siloam
# inscription and the Lachish letters.
# --------------------------------------------------------------------------
BASE = 0      # baseline
BODY = 560    # top of the body zone ("x-height")
ASC = 840     # top of ascenders (lamed)
DESC = -300   # bottom of long descenders
MID = BODY / 2

# --------------------------------------------------------------------------
# Skeletons.  Strokes are drawn in the glyph's own orientation, i.e. as the
# letters face when written right-to-left.
#   ("line",   [(x, y), ...])     open polyline
#   ("loop",   [(x, y), ...])     closed polyline
#   ("circle", cx, cy, r)
#   ("dot",    cx, cy, r)         filled dot (not stroked)
# Zone of each letter:  body = within BASE..BODY,  asc = rises to ASC,
#                       desc = long tail to DESC,  short = stem a bit below
# --------------------------------------------------------------------------
def L(*pts, r=None, w=None):
    """Open stroke through pts. r = corner radius (None: style default).
    w = "main" or "light" pen weight in the cursive (None: decided by length)."""
    return ("line", list(pts), r, w)


def LOOP(*pts, r=None):
    """Closed stroke (triangle heads of bet, dalet, resh ...)."""
    return ("loop", list(pts), r, "main")


C = lambda cx, cy, r: ("circle", cx, cy, r, r)
OVAL = lambda cx, cy, rx, ry: ("circle", cx, cy, rx, ry)   # cursive only
DOT = lambda cx, cy, r: ("dot", cx, cy, r)

# Where two strokes meet at a corner, draw them as ONE polyline: separate
# strokes with flat ends leave a notch in the corner.
#
# ---- Ktav Ivri: the formal forms --------------------------------------------
# Upright, even strokes, clean geometry (cf. the formal letter images in
# Wikipedia's table and the Siloam inscription), with Hebrew proportions:
# lamed rises, kaf/mem/nun/pe/sade/qof/waw descend.
LETTERS = {
    # name: (codepoint, [strokes])                                     zone
    "alep":  (0x10900, [L((150, BODY), (500, BODY + 15)),                # Siloam (PEF squeeze): an "F",
                        L((210, 300), (470, 390)),                       # the bars meet the stem,
                        L((210, BODY), (210, -170))]),                   # which drops below the line
    "bet":   (0x10901, [L((450, 210), (140, 390), (450, BODY), (450, -60), (435, -190), (300, -190), (190, -110), r=100)]),  # desc, foot curls left
    "gimel": (0x10902, [L((120, 330), (410, BODY), (410, 0))]),         # body
    "dalet": (0x10903, [L((450, 90), (120, 320), (450, BODY), (450, 20))]),  # body
    "he":    (0x10904, [L((130, BODY), (470, BODY), (470, -40)),        # body (+ stem)
                        L((470, 370), (130, 370)),
                        L((470, 180), (130, 180))]),
    "wau":   (0x10905, [L((130, BODY), (210, 370), (320, 300), (430, 370), (510, BODY), r=60),  # desc: "Y", arms
                                                                                                     # slightly curved
                        L((320, 320), (320, DESC + 40))]),
    "zai":   (0x10906, [L((130, BODY), (510, BODY)),                    # body
                        L((130, 0), (510, 0)),
                        L((320, BODY), (320, 0))]),
    "het":   (0x10907, [L((120, BODY + 20), (120, -20)),                # body: a closed box with a
                        L((560, BODY + 20), (560, -20)),                # middle rung, nearly square
                        L((120, BODY - 10), (560, BODY - 10)),          # (Siloam squeeze)
                        L((120, MID), (560, MID)),
                        L((120, 10), (560, 10))]),
    "tet":   (0x10908, [C(330, MID, 262),                               # body
                        L((205, 155), (455, 405)),
                        L((205, 405), (455, 155))]),
    "yod":   (0x10909, [L((150, BODY), (460, BODY), (170, 70), (480, 70)),  # body: zigzag
                        L((330, 300), (150, 300))]),                     # + spur (Siloam)
    "kaf":   (0x1090A, [L((470, BODY), (470, -60), (455, DESC + 45), (300, DESC + 45), (200, DESC + 140), r=110),  # desc: tail curls left (Siloam)
                        L((160, BODY), (470, 290), (180, 80))]),
    "lamed": (0x1090B, [L((470, ASC), (160, 120), (190, 20), (330, 20), (480, 70), r=100)]),   # asc: rounded hook (Siloam)
    "mem":   (0x1090C, [L((80, BODY), (170, 220), (260, BODY), (350, 220), (450, BODY),  # desc
                          (450, -60), (435, DESC + 45), (280, DESC + 45), (180, DESC + 140), r=110)]),
    "nun":   (0x1090D, [L((150, BODY), (210, 190), (430, 400), (430, -60), (415, DESC + 45),
                          (260, DESC + 45), (160, DESC + 140), r=110)]),  # desc: tail curls left (Siloam)
    "semk":  (0x1090E, [L((320, BODY), (320, -200)),                    # short/desc
                        L((120, BODY), (520, BODY)),
                        L((120, 370), (520, 370)),
                        L((120, 180), (520, 180))]),
    "ain":   (0x1090F, [C(320, BODY - 195, 195)]),                      # body: hangs from the top line
    "pe":    (0x10910, [L((120, 290), (300, BODY), (480, 320), (260, DESC + 60), r=170)]),  # desc
    "sade":  (0x10911, [L((190, DESC + 40), (150, BODY), (290, 250), (380, BODY), (510, 300))]),  # desc
    "qof":   (0x10912, [C(320, 400, 160),                               # desc
                        L((320, 400), (320, DESC + 20))]),             # stem starts inside the loop
    "rosh":  (0x10913, [L((450, 210), (130, 390), (450, BODY), (450, -200))]),  # desc, straight stem
    "shin":  (0x10914, [L((70, BODY), (190, 30), (320, 400), (450, 30), (570, BODY))]),  # body
    "tau":   (0x10915, [L((120, BODY), (520, 0)),                       # body
                        L((520, BODY), (120, 0))]),
}

# ---- Ktav Ivri Cursive: the ink forms -----------------------------------
# Only the letters whose cursive shape really differs are listed; the others
# reuse the formal skeleton and get the pen treatment (slant, taper, curves).
# Modelled on the Lachish letters and the cursive forms in Wikipedia's table.
CURSIVE = {
    "alep":  [L((340, BODY + 20), (290, -40)),                                 # Lachish III l.2-3: a stem crossed
              L((580, 520), (130, 380), w="light"),                            # by two parallel bars
              L((580, 330), (150, 190), w="light")],
    "bet":   [LOOP((440, BODY), (190, 460), (220, 250), (440, 260), r=70),     # "9", tail sweeps left
              L((440, BODY), (410, 180), (170, -210), r=120)],                 # Lachish III: tail runs diagonally down-left
    "gimel": [L((390, BODY), (400, -20)),                                     # Lachish III l.2: stem, top down,
              L((395, BODY), (130, 490), w="main")],                           # and a heavy arm, nearly flat
    "dalet": [LOOP((440, BODY), (170, 400), (440, 260), r=60),
              L((440, BODY), (460, 60))],
    "he":    [L((470, BODY + 10), (485, -40)),                               # Lachish III: short stem,
              L((550, BODY + 30), (150, 470)),                                 # top bar starts right of it
              L((474, 380), (150, 300)),
              L((477, 200), (150, 120))],
    "wau":   [L((130, BODY), (160, 350), (330, 350), (340, BODY),        # one pen stroke: a round "u"
                (335, 350), (310, 60), (230, DESC + 40), r=70)],                 # whose right arm runs on into the stem
    "het":   [L((470, BODY + 20), (455, -20)),                                 # Lachish III rev. l.1: a compact
              L((170, BODY), (160, 0)),                                        # box with a middle rung, "日"
              L((470, BODY - 10), (170, BODY - 25)),
              L((465, MID), (165, MID - 15)),
              L((458, 25), (160, 10))],
    "zai":   [L((160, BODY - 20), (470, BODY), (170, 20), (490, 20), r=50)],         # Lachish III l.5: Z-shaped
    "tet":   [C(330, MID, 255),                                                # circle with cross
              L((330, 80), (330, 480)), L((130, MID), (530, MID))],
    "yod":   [L((200, 500), (440, BODY), (220, 70), (420, 60), r=50),         # a "z" (smaller than zayin)
              L((460, 330), (170, 250), w="light")],                           # crossed by a light bar
    "kaf":   [L((480, BODY), (300, 230), (110, DESC + 40), r=90),              # Lachish III: a "y": right arm runs
              L((190, BODY - 30), (300, 230))],                                # on into the long tail
    "lamed": [L((440, ASC), (190, 120), (230, 20), (470, 70), r=110)],         # tall stroke, curls right
    "mem":   [L((180, 500), (250, 230), (320, BODY), (390, 230), (460, BODY), r=50),  # Lachish III l.2: a "g":
              L((460, BODY), (420, 200), (150, DESC + 20), r=120)],            # small zigzag head, diagonal tail
    "nun":   [L((360, BODY - 70), (420, BODY), (470, 480), (140, DESC + 40), r=60)],  # Lachish III l.2: a small hook turning
                                                                                # into a long diagonal
    "semk":  [L((470, BODY + 10), (430, -220)),                                # Lachish III l.5: like he, but the
              L((550, BODY + 30), (150, 480)),                                 # stem runs on below the baseline
              L((476, 370), (160, 300)),
              L((470, 200), (170, 140))],
    "ain":   [OVAL(310, 115, 200, 115)],                                       # Lachish III: a flat oval on the baseline
    "pe":    [L((190, 360), (320, 480), (440, 390), (280, -90), r=110)],           # Lachish III l.5: a small hook,
                                                                                # barely below the baseline
    "sade":  [L((160, BODY), (200, 60), (130, DESC + 40), r=150),
              L((160, BODY), (290, 250), (380, BODY), (500, 320))],
    "rosh":  [LOOP((440, BODY), (180, 450), (210, 250), (440, 260), r=70),
              L((440, BODY), (430, -40), (360, -220), r=150)],
    "shin":  [L((60, 320), (190, 20), (330, 260), (470, 20), (600, 320), r=60)],  # Lachish III: low and wide
    "tau":   [L((560, 460), (120, 250), w="main"),                             # Lachish III l.3: a leaning "x" in
              L((330, BODY), (370, 70))],                                      # the body: long stroke, short heavy one
}

# Numerals and punctuation of the Phoenician block (all in the body zone).
OTHERS = {
    "one-phoenician":     (0x10916, [L((300, 520), (300, 40))]),
    "ten-phoenician":     (0x10917, [L((100, MID), (520, MID))]),
    "twenty-phoenician":  (0x10918, [L((140, 520), (480, 520), (140, 40), (480, 40))]),
    "hundred-phoenician": (0x10919, [L((300, 560), (300, 0)),
                                     L((140, 440), (460, 440)),
                                     L((140, 120), (460, 120))]),
    "two-phoenician":     (0x1091A, [L((200, 520), (200, 40)),
                                     L((400, 520), (400, 40))]),
    "three-phoenician":   (0x1091B, [L((150, 520), (150, 40)),
                                     L((300, 520), (300, 40)),
                                     L((450, 520), (450, 40))]),
    "wordsep-phoenician": (0x1091F, [DOT(150, MID, 55)]),
}

# Spacing (see scripts/spacing.py): every letter gets the same white area
# beside it in the body zone; a straight vertical side gets SPACE_TARGET.
SPACE_TARGET = 66
SPACE_MAX_DEPTH = 100     # deeper openings count as this deep
KERN_MIN_GAP = 30         # pairs whose ink comes closer than this are opened up

STYLES = {
    "KtavIvri": dict(
        family="Ktav Ivri",
        pen="even",        # constant width, clean flat ends
        width=72,
        radius=30,         # every corner is drawn as one smooth, full turn
        slant=0.0,         # upright, like the formal letter images
        overrides={},
    ),
    "KtavIvriCursive": dict(
        family="Ktav Ivri Cursive",
        pen="brush",       # reed pen measured on Lachish III (see brush_stroke)
        width=68,          # main-stroke width (light strokes are LIGHT_RATIO of this)
        radius=70,         # smooth, flowing turns
        slant=0.18,        # forward lean of the Lachish ink hand
        overrides=CURSIVE,
    ),
}


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _len(v):
    return math.hypot(v[0], v[1])


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def centerline(pts, closed, radius):
    """Polyline -> segments [("L", p0, p1) | ("Q", p0, c, p1)], each corner
    replaced by a quadratic curve of (at most) the given radius."""
    pts = list(pts)
    n = len(pts)
    if closed:
        corners = range(n)
    else:
        corners = range(1, n - 1)
    cut = {}
    for i in corners:
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        la, lb = _len(_sub(p, a)), _len(_sub(b, p))
        r = min(radius, la * 0.45, lb * 0.45)
        cut[i] = (_lerp(p, a, r / la), _lerp(p, b, r / lb))
    segs = []
    if closed:
        for i in range(n):
            j = (i + 1) % n
            segs.append(("Q", cut[i][0], pts[i], cut[i][1]))
            segs.append(("L", cut[i][1], cut[j][0]))
    else:
        start = pts[0]
        for i in range(1, n):
            if i in cut:
                segs.append(("L", start, cut[i][0]))
                segs.append(("Q", cut[i][0], pts[i], cut[i][1]))
                start = cut[i][1]
            else:
                segs.append(("L", start, pts[i]))
    return [s for s in segs if _len(_sub(s[-1], s[1])) > 0.5]


def sample(segs, step=14.0):
    """Points every ~step units along the centerline."""
    out = []
    for s in segs:
        if s[0] == "L":
            _, a, b = s
            k = max(1, int(_len(_sub(b, a)) / step))
            pts = [_lerp(a, b, t / k) for t in range(k + 1)]
        else:
            _, a, c, b = s
            approx = _len(_sub(c, a)) + _len(_sub(b, c))
            k = max(2, int(approx / step))
            pts = []
            for t in range(k + 1):
                t /= k
                pts.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
                            (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]))
        if out and _len(_sub(out[-1], pts[0])) < 0.5:
            pts = pts[1:]
        out.extend(pts)
    return out


def draw_circle(pen, cx, cy, r):
    k = 0.5523 * r
    pen.moveTo((cx + r, cy))
    pen.curveTo((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r))
    pen.curveTo((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy))
    pen.curveTo((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))
    pen.curveTo((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))
    pen.closePath()


def even_stroke(segs, closed, width):
    """Constant-width stroke with flat ends (formal style)."""
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(segs[0][1])
    for s in segs:
        if s[0] == "L":
            pen.lineTo(s[2])
        else:
            pen.qCurveTo(s[2], s[3])
    pen.closePath() if closed else pen.endPath()
    p.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4.0)
    p.convertConicsToQuads()
    return p


# The cursive pen is modelled on the ink strokes of Lachish Letters III and IV
# (measured on close-ups of the photos). Both scribes share:
#  * LIGHT strokes (short bars, arms, small heads, crossbars) about half as
#    thick as the main strokes, flicking off to a point (written fast);
#  * a heavier touch-down, where the loaded reed lands;
#  * only a small effect of stroke direction (horizontals slightly thinner).
# They differ on MAIN strokes (stems, tails, bowls): Letter III keeps them heavy
# to a blunt end, Letter IV is finer and lets them taper. We take the middle
# way (MAIN_EXIT) and a moderate overall weight, for readability.
# A stroke is LIGHT if marked w="light", or if it is shorter than LIGHT_MAX.
FIT_TOLERANCE = 1.5      # max distance (font units) between fitted and exact outline
LIGHT_MAX = 400.0
LIGHT_RATIO = 0.55        # light stroke width / main stroke width
DIRECTION_THIN = 0.85     # width of a horizontal stroke vs. a vertical one
INK_BLOB = 0.20           # extra width where the pen touches down
MAIN_EXIT = 0.6           # main-stroke width at its very end (III ~0.75, IV ~0.4)
MAIN_EXIT_LENGTH = 160.0  # length over which a main stroke thins out


def brush_stroke(segs, closed, width, weight=None):
    """Reed-pen stroke: union of disks and trapezoids along the path, whose
    width follows the measured Lachish pen (see above). Skia's boolean ops
    occasionally fail on many overlapping shapes; retry with other sampling."""
    for step in (14.0, 12.5, 15.5, 11.0, 17.0):
        try:
            return _brush_stroke(segs, closed, width, weight, step)
        except pathops.PathOpsError:
            continue
    raise RuntimeError("brush stroke could not be built")


def _brush_stroke(segs, closed, width, weight, step):
    pts = sample(segs, step)
    if closed and _len(_sub(pts[0], pts[-1])) > 0.5:
        pts.append(pts[0])
    dist = [0.0]
    for a, b in zip(pts, pts[1:]):
        dist.append(dist[-1] + _len(_sub(b, a)))
    total = dist[-1] or 1.0
    if weight is None:
        weight = "main" if (closed or total >= LIGHT_MAX) else "light"

    def direction(i):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def w(i, d):
        dirf = DIRECTION_THIN + (1 - DIRECTION_THIN) * abs(math.sin(direction(i)))
        if closed:
            return width * dirf
        blob = 1.0 + INK_BLOB * max(0.0, 1.0 - d / 40.0)
        rest = total - d
        if weight == "light":
            base = width * LIGHT_RATIO
            exit_ = 0.3 + 0.7 * min(1.0, rest / (0.7 * total))      # flicks to a point
        else:
            base = width
            exit_ = MAIN_EXIT + (1 - MAIN_EXIT) * min(1.0, rest / MAIN_EXIT_LENGTH)
        return base * dirf * blob * exit_

    widths = [w(i, d) for i, d in enumerate(dist)]
    builder = pathops.OpBuilder(fix_winding=True, keep_starting_points=False)
    # disks at every sample (cover the outer side of turns without scallops)
    for i, ((x, y), wd) in enumerate(zip(pts, widths)):
        if True:  # a disk at every sample keeps the outline smooth
            disk = pathops.Path()
            draw_circle(disk.getPen(), x, y, wd / 2)
            builder.add(disk, pathops.PathOp.UNION)
    # trapezoids between consecutive samples
    for (a, wa), (b, wb) in zip(zip(pts, widths), zip(pts[1:], widths[1:])):
        dx, dy = _sub(b, a)
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            continue
        nx, ny = -dy / ln, dx / ln
        quad = [(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
                (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)]
        if (quad[1][0] - quad[0][0]) * (quad[2][1] - quad[0][1]) - \
           (quad[1][1] - quad[0][1]) * (quad[2][0] - quad[0][0]) > 0:
            quad.reverse()  # consistent orientation
        piece = pathops.Path()
        pen = piece.getPen()
        pen.moveTo(quad[0])
        for q in quad[1:]:
            pen.lineTo(q)
        pen.closePath()
        builder.add(piece, pathops.PathOp.UNION)
    return builder.resolve()


def pen_order(pts):
    """The cursive pen lands heavy and lifts light, so each stroke must run the
    way the scribe moved: right to left and top to bottom. A stroke drawn the
    other way is reversed, unless it ends in a tail below the baseline (waw,
    nun, pe): those start at the head and finish on the tail."""
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    if y1 < BASE - 100:
        return pts
    left_to_right = x1 - x0 > 60 and abs(x1 - x0) >= 0.5 * abs(y1 - y0)
    upward = y1 - y0 > 60 and abs(y1 - y0) > abs(x1 - x0)
    return pts[::-1] if (left_to_right or upward) else pts


def outline(strokes, style):
    """Turn a skeleton into one overlap-free filled path."""
    shear = style["slant"]

    def sk(pt):
        return (pt[0] + shear * (pt[1] - MID), pt[1])

    result = pathops.Path()
    for kind, *args in strokes:
        if kind in ("line", "loop"):
            pts, r, weight = args
            if kind == "line" and style["pen"] == "brush":
                pts = pen_order(pts)
            segs = centerline([sk(q) for q in pts], kind == "loop",
                              style["radius"] if r is None else r)
        elif kind == "circle" and style["pen"] == "even":
            cx, cy, rad, ry = args
            assert rad == ry, "ovals are drawn with the cursive pen only"
            p = pathops.Path()
            draw_circle(p.getPen(), *sk((cx, cy)), rad)
            p.stroke(style["width"], pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4.0)
            p.convertConicsToQuads()
            result.addPath(p)
            continue
        elif kind == "circle":
            cx, cy, rad, ry = args
            n = max(48, int(2 * math.pi * max(rad, ry) / 6))  # fine enough to read as round
            ring = [sk((cx + rad * math.cos(2 * math.pi * i / n),
                        cy + ry * math.sin(2 * math.pi * i / n))) for i in range(n)]
            segs = centerline(ring, True, 0)
            kind, weight = "loop", "main"
        elif kind == "dot":
            cx, cy, rad = args
            p = pathops.Path()
            draw_circle(p.getPen(), *sk((cx, cy)), rad)
            result.addPath(p)
            continue
        if style["pen"] == "brush":
            p = brush_stroke(segs, kind == "loop", style["width"], weight)
        else:
            p = even_stroke(segs, kind == "loop", style["width"])
        result.addPath(p)
    result.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
    return result


def place(glyph, path, style):
    """Draw path into glyph with shape-aware sidebearings; all-quadratic output.
    Dense outlines (the cursive pen) are refitted with few curves."""
    prof = profile(path.draw, style["slant"], MID)
    left, right = edges(prof, (BASE, BODY), SPACE_TARGET, SPACE_MAX_DEPTH)
    moved = pathops.Path()
    path.draw(_Offset(moved.getPen(), -left))
    out = Cu2QuPen(glyph.getPen(), max_err=1.0, reverse_direction=False)
    if style["pen"] == "brush":
        fit_path(moved.draw, out, err=FIT_TOLERANCE)
    else:
        moved.draw(out)
    glyph.width = round(right - left)


class _Offset:
    def __init__(self, pen, dx):
        self.pen, self.dx = pen, dx

    def _t(self, pts):
        return [(x + self.dx, y) for x, y in pts]

    def moveTo(self, p):
        self.pen.moveTo(self._t([p])[0])

    def lineTo(self, p):
        self.pen.lineTo(self._t([p])[0])

    def curveTo(self, *pts):
        self.pen.curveTo(*self._t(pts))

    def qCurveTo(self, *pts):
        self.pen.qCurveTo(*self._t(pts))

    def closePath(self):
        self.pen.closePath()

    def endPath(self):
        self.pen.endPath()


# --------------------------------------------------------------------------
# UFO assembly
# --------------------------------------------------------------------------
def set_info(font, family):
    info = font.info
    info.familyName = family
    info.styleName = "Regular"
    info.versionMajor, info.versionMinor = VERSION_MAJOR, VERSION_MINOR
    info.copyright = COPYRIGHT
    info.openTypeNameLicense = (
        "This Font Software is licensed under the SIL Open Font License, "
        "Version 1.1. This license is available with a FAQ at: "
        "https://openfontlicense.org"
    )
    info.openTypeNameLicenseURL = "https://openfontlicense.org"
    info.openTypeNameDesigner = "The Ktav Ivri Project Authors"
    info.openTypeOS2VendorID = "NONE"
    info.openTypeOS2Type = []  # installable embedding (no DRM)
    info.unitsPerEm = 1000
    info.ascender = ASC
    info.descender = DESC
    info.capHeight = ASC   # tallest letters (lamed)
    info.xHeight = BODY    # body zone
    # Google Fonts wants typo == hhea == win metrics and no line gap.
    info.openTypeOS2TypoAscender = 950
    info.openTypeOS2TypoDescender = -350
    info.openTypeOS2TypoLineGap = 0
    info.openTypeHheaAscender = 950
    info.openTypeHheaDescender = -350
    info.openTypeHheaLineGap = 0
    info.openTypeOS2WinAscent = 950
    info.openTypeOS2WinDescent = 350
    info.openTypeOS2Selection = [7]  # USE_TYPO_METRICS
    info.openTypeOS2WeightClass = 400
    info.openTypeOS2CodePageRanges = [0]
    info.postscriptUnderlinePosition = -150
    info.postscriptUnderlineThickness = 50


def build(style_key, style, force):
    out = SOURCES / f"{style_key}-Regular.ufo"
    if out.exists():
        if not force:
            sys.exit(f"{out} exists; pass --force to overwrite (hand edits will be lost)")
        shutil.rmtree(out)

    font = ufoLib2.Font()
    set_info(font, style["family"])
    order = [".notdef", "space", "uni00A0", "zerowidthjoiner", "zerowidthnonjoiner"]

    notdef = font.newGlyph(".notdef")
    notdef.width = 500
    pen = notdef.getPen()
    for rect in [((50, 0), (450, 700)), ((100, 650), (400, 50))]:
        (x0, y0), (x1, y1) = rect
        pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0))
        pen.closePath()

    for name, cp, width in [("space", 0x20, 260), ("uni00A0", 0xA0, 260),
                            ("zerowidthjoiner", 0x200D, 0),
                            ("zerowidthnonjoiner", 0x200C, 0)]:
        g = font.newGlyph(name)
        g.unicodes = [cp]
        g.width = width

    psnames = {}
    for table in (LETTERS, OTHERS):
        for name, (cp, strokes) in table.items():
            strokes = style["overrides"].get(name, strokes)
            g = font.newGlyph(name)
            g.unicodes = [cp]
            place(g, outline(strokes, style), style)
            order.append(name)
            psnames[name] = f"u{cp:05X}"

    # Open up pairs whose ink would collide (tails, ascenders, wide bars).
    shapes = {name: (profile(font[name].draw), font[name].width)
              for table in (LETTERS, OTHERS) for name in table}
    for pair, value in sorted(collision_kerning(shapes, KERN_MIN_GAP).items()):
        font.kerning[pair] = value

    psnames.update({"uni00A0": "uni00A0", "zerowidthjoiner": "uni200D",
                    "zerowidthnonjoiner": "uni200C"})
    # Win metrics must cover (but not grossly exceed) the real glyph bounds.
    bounds = [g.getBounds(font) for g in font if g.contours]
    font.info.openTypeOS2WinAscent = max(math.ceil(b.yMax) for b in bounds if b) + 5
    font.info.openTypeOS2WinDescent = max(0, -min(math.floor(b.yMin) for b in bounds if b)) + 5

    font.lib["public.glyphOrder"] = order
    font.lib["public.postscriptNames"] = psnames
    font.save(out)
    print(f"wrote {out.relative_to(ROOT)}  ({len(order)} glyphs)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="overwrite existing UFOs")
    args = ap.parse_args()
    SOURCES.mkdir(exist_ok=True)
    for key, style in STYLES.items():
        build(key, style, args.force)


if __name__ == "__main__":
    main()
