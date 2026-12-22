"""Small shared helpers for the community / wellness garden modules (no engine change)."""
import math
from landscape_l61 import sector, arc_pts, disc, rect, ngon


def curve(pts, it=3):
    """Chaikin corner cutting: a smooth open polyline through the ends of the control polygon."""
    p = list(pts)
    for _ in range(it):
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [(.75 * a[0] + .25 * b[0], .75 * a[1] + .25 * b[1]), (.25 * a[0] + .75 * b[0], .25 * a[1] + .75 * b[1])]
        p = q + [p[-1]]
    return p


def pol(c, r, a):
    return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))


def ring_path(c, r, a0, a1, n=30):
    return arc_pts(c, r, a0, a1, n)


def arc_seat(g, eid, c, r, a0, a1, depth=.5, name="Curved stone seat"):
    return g.seat(eid, sector(c, r - depth / 2, r + depth / 2, a0, a1, 18), name=name)


def dd(pts, eps=0.05):
    """Drop consecutive duplicate points (band() cannot take a zero-length segment)."""
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps: out.append(p)
    return out
