"""Shape-aware spacing and collision kerning.

Spacing follows the idea of HT Letterspacer (Huerta Tipografica): what the eye
judges is the white area beside a letter within the body zone, not the
distance to its outermost point. For each side of a letter we measure how far
its ink recedes from its outermost point at every height of the body zone
(capped at MAX_DEPTH, since deep openings read as open space anyway), and give
it a sidebearing that brings the total white area to the same target for every
letter. A straight vertical side gets exactly TARGET; a round or open side gets
less.

The cursive leans right, so its profiles are measured along the slant.

Parts outside the body zone (the long tails, the lamed's ascender) do not count
for spacing, so they may reach under a neighbour, as in the inscriptions.
Pairs whose ink would come too close get a kerning value that opens them up.
"""

from fitcurves import _FlattenPen

STEP = 10
INSIDE_WEIGHT = 0.5


def profile(draw, slant=0.0, mid=0.0, y0=-400, y1=950):
    """{y: (leftmost x, rightmost x)} of the ink, measured along the slant."""
    pen = _FlattenPen(step=3)
    draw(pen)
    prof = {}
    for y in range(y0, y1 + 1, STEP):
        yy = y + 0.5  # avoid hitting vertices exactly
        xs = []
        for poly in pen.contours:
            n = len(poly)
            for k in range(n):
                (xa, ya), (xb, yb) = poly[k], poly[(k + 1) % n]
                if (ya <= yy < yb) or (yb <= yy < ya):
                    xs.append(xa + (yy - ya) * (xb - xa) / (yb - ya))
        if xs:
            d = slant * (yy - mid)
            prof[y] = (min(xs) - d, max(xs) - d)
    return prof


def edges(prof, zone, target, max_depth):
    """Left and right edges of the advance box (along the slant)."""
    ys = [y for y in range(zone[0], zone[1] + 1, STEP)]
    inked = [prof[y] for y in ys if y in prof]
    if not inked:  # nothing in the body zone: space the whole shape instead
        inked = list(prof.values())
        ys = list(prof)
    left = min(l for l, _ in inked)
    right = max(r for _, r in inked)
    dl = dr = 0.0
    for y in ys:
        if y in prof:
            l, r = prof[y]
            dl += min(l - left, max_depth)
            dr += min(right - r, max_depth)
        else:
            dl += max_depth
            dr += max_depth
    # white inside an opening counts for less than white beside the letter
    sbl = max(target - INSIDE_WEIGHT * dl / len(ys), 0.3 * target)
    sbr = max(target - INSIDE_WEIGHT * dr / len(ys), 0.3 * target)
    return left - sbl, right + sbr


def collision_kerning(glyphs, min_gap, rtl=True):
    """glyphs: {name: (profile in font units, advance)}. Returns {(a, b): kern}
    for pairs in logical order whose ink would come closer than min_gap."""
    kern = {}
    for a, (pa, wa) in glyphs.items():
        for b, (pb, wb) in glyphs.items():
            # visual left glyph X, right glyph Y; X sits at 0, Y at X's advance
            (px, wx), py = ((pb, wb), pa) if rtl else ((pa, wa), pb)
            gaps = [wx + py[y][0] - px[y][1] for y in py if y in px]
            if gaps and min(gaps) < min_gap:
                kern[(a, b)] = round(min_gap - min(gaps))
    return kern
