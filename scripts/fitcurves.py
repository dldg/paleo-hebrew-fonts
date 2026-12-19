"""Fit smooth curves to dense outlines.

The cursive pen is built as a union of many small shapes, which leaves outlines
with hundreds of short segments per glyph. This module turns such an outline
back into a few cubic Bezier curves:

  1. flatten each contour into a polygon;
  2. find its corners (sharp turns, e.g. the blunt end of a stroke or the
     notch where two strokes join) — they stay sharp;
  3. between corners, fit cubic curves within a small error (Philip J.
     Schneider's algorithm, "An Algorithm for Automatically Fitting Digitized
     Curves", Graphics Gems, 1990).
"""

import math

# ---- small vector helpers --------------------------------------------------

def _add(a, b): return (a[0] + b[0], a[1] + b[1])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _mul(a, k): return (a[0] * k, a[1] * k)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1]
def _len(a): return math.hypot(a[0], a[1])


def _unit(a):
    n = _len(a)
    return (a[0] / n, a[1] / n) if n > 1e-12 else (0.0, 0.0)


# ---- flattening ------------------------------------------------------------

class _FlattenPen:
    """Collects contours as polygons, sampling curves finely."""

    def __init__(self, step=4.0):
        self.step, self.contours, self.cur = step, [], None

    def moveTo(self, p):
        self.cur = [tuple(p)]

    def lineTo(self, p):
        self.cur.append(tuple(p))

    def _sample(self, ctrl, f):
        approx = sum(_len(_sub(ctrl[i + 1], ctrl[i])) for i in range(len(ctrl) - 1))
        n = max(2, int(approx / self.step))
        for i in range(1, n + 1):
            self.cur.append(f(i / n))

    def qCurveTo(self, *pts):
        # TrueType-style: implied on-curve points between off-curves
        p0 = self.cur[-1]
        offs, end = list(pts[:-1]), pts[-1]
        for i, c in enumerate(offs):
            e = end if i == len(offs) - 1 else _mul(_add(c, offs[i + 1]), 0.5)
            s = p0
            self._sample([s, c, e], lambda t, s=s, c=c, e=e: (
                (1 - t) ** 2 * s[0] + 2 * (1 - t) * t * c[0] + t * t * e[0],
                (1 - t) ** 2 * s[1] + 2 * (1 - t) * t * c[1] + t * t * e[1]))
            p0 = e

    def curveTo(self, *pts):
        p0 = self.cur[-1]
        c1, c2, e = pts
        self._sample([p0, c1, c2, e], lambda t: _bez(t, (p0, c1, c2, e)))

    def closePath(self):
        c = self.cur
        if len(c) > 1 and _len(_sub(c[0], c[-1])) < 1e-6:
            c.pop()
        self.contours.append(c)
        self.cur = None

    endPath = closePath


def _dedupe(poly, min_dist=1.0):
    out = []
    for p in poly:
        if not out or _len(_sub(p, out[-1])) >= min_dist:
            out.append(p)
    while len(out) > 2 and _len(_sub(out[0], out[-1])) < min_dist:
        out.pop()
    return out


# ---- corners ---------------------------------------------------------------

MIN_RUN = 14.0   # shortest outline piece between two corners (font units)
SMOOTH_ANGLE = 16.0  # joints that turn less than this (degrees) are made smooth
TINY = 9.0           # pieces smaller than this (e.g. at a pointed stroke tip) are dropped


def _corners(poly, reach=10.0, angle=40.0):
    """Indices of sharp turns, measured between points `reach` units away."""
    n = len(poly)
    turns = []
    for i in range(n):
        p = poly[i]
        j, d = i, 0.0
        while d < reach:
            j = (j - 1) % n
            d = _len(_sub(poly[j], p))
            if j == i:
                break
        k, e = i, 0.0
        while e < reach:
            k = (k + 1) % n
            e = _len(_sub(poly[k], p))
            if k == i:
                break
        a, b = _unit(_sub(p, poly[j])), _unit(_sub(poly[k], p))
        cosang = max(-1.0, min(1.0, _dot(a, b)))
        turns.append(math.degrees(math.acos(cosang)))
    found = []
    for i in range(n):
        if turns[i] < angle:
            continue
        # keep only the strongest point of each sharp region
        window = [turns[(i + d) % n] for d in range(-3, 4)]
        if turns[i] >= max(window) and not (found and found[-1] >= i - 3):
            found.append(i)
    # corners closer than MIN_RUN along the outline would leave tiny segments:
    # keep only the sharper of the two
    def gap(i, j):
        d, k = 0.0, i
        while k != j:
            d += _len(_sub(poly[(k + 1) % n], poly[k]))
            k = (k + 1) % n
        return d
    changed = True
    while changed and len(found) > 1:
        changed = False
        for idx in range(len(found)):
            i, j = found[idx], found[(idx + 1) % len(found)]
            if gap(i, j) < MIN_RUN:
                found.remove(i if turns[i] < turns[j] else j)
                changed = True
                break
    return found


# ---- Schneider curve fitting ----------------------------------------------

def _bez(t, b):
    mt = 1 - t
    return (mt ** 3 * b[0][0] + 3 * mt * mt * t * b[1][0] + 3 * mt * t * t * b[2][0] + t ** 3 * b[3][0],
            mt ** 3 * b[0][1] + 3 * mt * mt * t * b[1][1] + 3 * mt * t * t * b[2][1] + t ** 3 * b[3][1])


def _bez_d1(t, b):
    mt = 1 - t
    return (3 * mt * mt * (b[1][0] - b[0][0]) + 6 * mt * t * (b[2][0] - b[1][0]) + 3 * t * t * (b[3][0] - b[2][0]),
            3 * mt * mt * (b[1][1] - b[0][1]) + 6 * mt * t * (b[2][1] - b[1][1]) + 3 * t * t * (b[3][1] - b[2][1]))


def _bez_d2(t, b):
    mt = 1 - t
    return (6 * mt * (b[2][0] - 2 * b[1][0] + b[0][0]) + 6 * t * (b[3][0] - 2 * b[2][0] + b[1][0]),
            6 * mt * (b[2][1] - 2 * b[1][1] + b[0][1]) + 6 * t * (b[3][1] - 2 * b[2][1] + b[1][1]))


def _chord_params(pts):
    u = [0.0]
    for i in range(1, len(pts)):
        u.append(u[-1] + _len(_sub(pts[i], pts[i - 1])))
    total = u[-1] or 1.0
    return [x / total for x in u]


def _generate(pts, u, t1, t2):
    first, last = pts[0], pts[-1]
    c = [[0.0, 0.0], [0.0, 0.0]]
    x = [0.0, 0.0]
    for p, t in zip(pts, u):
        mt = 1 - t
        a1 = _mul(t1, 3 * mt * mt * t)
        a2 = _mul(t2, 3 * mt * t * t)
        c[0][0] += _dot(a1, a1); c[0][1] += _dot(a1, a2); c[1][1] += _dot(a2, a2)
        tmp = _sub(p, _add(_mul(first, mt ** 3 + 3 * mt * mt * t), _mul(last, 3 * mt * t * t + t ** 3)))
        x[0] += _dot(a1, tmp); x[1] += _dot(a2, tmp)
    c[1][0] = c[0][1]
    det = c[0][0] * c[1][1] - c[1][0] * c[0][1]
    seg = _len(_sub(last, first))
    if abs(det) > 1e-12:
        al = (x[0] * c[1][1] - x[1] * c[0][1]) / det
        ar = (c[0][0] * x[1] - c[1][0] * x[0]) / det
    else:
        al = ar = 0.0
    eps = 1e-6 * seg
    if al < eps or ar < eps:
        al = ar = seg / 3.0
    return (first, _add(first, _mul(t1, al)), _add(last, _mul(t2, ar)), last)


def _max_error(pts, b, u):
    worst, split = 0.0, len(pts) // 2
    for i in range(1, len(pts) - 1):
        d = _len(_sub(_bez(u[i], b), pts[i]))
        if d > worst:
            worst, split = d, i
    return worst, split


def _reparam(pts, b, u):
    out = []
    for p, t in zip(pts, u):
        d = _sub(_bez(t, b), p)
        d1, d2 = _bez_d1(t, b), _bez_d2(t, b)
        num = _dot(d, d1)
        den = _dot(d1, d1) + _dot(d, d2)
        out.append(min(1.0, max(0.0, t - num / den)) if abs(den) > 1e-12 else t)
    return out


def _tangent_out(pts, reach=6.0):
    for q in pts[1:]:
        if _len(_sub(q, pts[0])) >= reach:
            return _unit(_sub(q, pts[0]))
    return _unit(_sub(pts[-1], pts[0]))


def _fit(pts, t1, t2, err, depth=0):
    if len(pts) == 2:
        d = _len(_sub(pts[1], pts[0])) / 3.0
        return [(pts[0], _add(pts[0], _mul(t1, d)), _add(pts[1], _mul(t2, d)), pts[1])]
    u = _chord_params(pts)
    b = _generate(pts, u, t1, t2)
    worst, split = _max_error(pts, b, u)
    if worst < err:
        return [b]
    if worst < err * 4:
        for _ in range(20):
            u = _reparam(pts, b, u)
            b = _generate(pts, u, t1, t2)
            worst, split = _max_error(pts, b, u)
            if worst < err:
                return [b]
    arc = sum(_len(_sub(pts[i + 1], pts[i])) for i in range(len(pts) - 1))
    if depth > 30 or arc < 2 * MIN_RUN:
        return [b]
    split = max(1, min(len(pts) - 2, split))
    tc = _unit(_sub(pts[split - 1], pts[split + 1]))
    return (_fit(pts[:split + 1], t1, tc, err, depth + 1) +
            _fit(pts[split:], _mul(tc, -1), t2, err, depth + 1))


# ---- public API ------------------------------------------------------------

def _is_straight(p0, c1, c2, p3, tol=0.5):
    d = _sub(p3, p0)
    n = _len(d)
    if n < 1e-9:
        return False
    def off(c):
        return abs((c[0] - p0[0]) * d[1] - (c[1] - p0[1]) * d[0]) / n
    return off(c1) < tol and off(c2) < tol


def fit_contour(poly, err):
    """Return a list of cubic segments (p0, c1, c2, p3) for one closed contour."""
    poly = _dedupe(poly)
    if len(poly) < 3:
        return []
    corners = _corners(poly)
    n = len(poly)
    segs = []
    if not corners:
        # a smooth ring: start at the leftmost point, close with a shared tangent
        s = min(range(n), key=lambda i: (poly[i][0], poly[i][1]))
        run = poly[s:] + poly[:s] + [poly[s]]
        t = _unit(_sub(poly[(s + 1) % n], poly[(s - 1) % n]))
        return _fit(run, t, _mul(t, -1), err)
    for ci, a in enumerate(corners):
        b = corners[(ci + 1) % len(corners)]
        run = [poly[a]]
        i = a
        while True:
            i = (i + 1) % n
            run.append(poly[i])
            if i == b:
                break
        if len(run) == 2:
            p, q = run
            segs.append((p, _add(p, _mul(_sub(q, p), 1 / 3)), _add(p, _mul(_sub(q, p), 2 / 3)), q))
            continue
        t1 = _tangent_out(run)
        t2 = _tangent_out(run[::-1])
        segs += _fit(run, t1, t2, err)
    return segs


def _cleanup(segs):
    """Drop zero-length pieces and merge straight pieces that continue in line."""
    # tiny pieces (all four points within TINY units): drop, joining the neighbours
    out = []
    for sg in segs:
        if max(_len(_sub(q, sg[0])) for q in sg[1:]) < TINY and len(segs) > 2:
            if out:
                last = out[-1]
                out[-1] = (last[0], last[1], _add(last[2], _sub(sg[3], last[3])), sg[3])
            continue
        out.append(sg)
    if out and _len(_sub(out[0][0], out[-1][3])) > 1e-6:
        f = out[0]
        out[0] = (out[-1][3], _add(f[1], _sub(out[-1][3], f[0])), f[2], f[3])
    merged = True
    while merged and len(out) > 2:
        merged = False
        for i in range(len(out)):
            a, b = out[i], out[(i + 1) % len(out)]
            if _is_straight(*a) and _is_straight(*b):
                da, db = _unit(_sub(a[3], a[0])), _unit(_sub(b[3], b[0]))
                if _dot(da, db) > math.cos(math.radians(4)):
                    p, q = a[0], b[3]
                    new = (p, _add(p, _mul(_sub(q, p), 1 / 3)), _add(p, _mul(_sub(q, p), 2 / 3)), q)
                    j = (i + 1) % len(out)
                    out[i] = new
                    del out[j]
                    merged = True
                    break
    # nearly-smooth joints (a kink under SMOOTH_ANGLE) are made smooth
    for i in range(len(out)):
        a, b = out[i], out[(i + 1) % len(out)]
        tin, tout = _sub(a[3], a[2]), _sub(b[1], b[0])
        li, lo = _len(tin), _len(tout)
        if li < 1e-6 or lo < 1e-6:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, _dot(tin, tout) / (li * lo)))))
        if 0 < ang < SMOOTH_ANGLE:
            d = _unit(_add(_unit(tin), _unit(tout)))
            out[i] = (a[0], a[1], _sub(a[3], _mul(d, li)), a[3])
            b2 = out[(i + 1) % len(out)]
            out[(i + 1) % len(out)] = (b2[0], _add(b2[0], _mul(d, lo)), b2[2], b2[3])
    return out


def _snap(segs, lines=(0.0,), within=3.0):
    """Put on-curve points that sit just off a key line (the baseline) on it."""
    out = [list(sg) for sg in segs]
    n = len(out)
    for i in range(n):
        p = out[i][3]
        for y in lines:
            dy = y - p[1]
            if 0 < abs(dy) <= within:
                nxt = out[(i + 1) % n]
                out[i][2] = (out[i][2][0], out[i][2][1] + dy)
                out[i][3] = (p[0], y)
                nxt[1] = (nxt[1][0], nxt[1][1] + dy)
                nxt[0] = (p[0], y)
    return [tuple(sg) for sg in out]


def fit_path(draw, pen, err=1.5):
    """Read an outline through draw(flatten_pen) and redraw it, fitted, into pen."""
    flat = _FlattenPen()
    draw(flat)
    for poly in flat.contours:
        segs = _snap(_cleanup(fit_contour(poly, err)))
        pts = [q for sg in segs for q in (sg[0], sg[3])]
        if len(segs) < 2 or (max(x for x, _ in pts) - min(x for x, _ in pts) < TINY and
                             max(y for _, y in pts) - min(y for _, y in pts) < TINY):
            continue  # nothing left but a speck
        pen.moveTo(segs[0][0])
        for _, c1, c2, p3 in segs:
            if _is_straight(_, c1, c2, p3):
                pen.lineTo(p3)
            else:
                pen.curveTo(c1, c2, p3)
        pen.closePath()
