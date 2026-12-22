"""Small shared helpers for the L61 estate gardens (no new engine behaviour)."""
import math
import landscape_l61 as L
from landscape_l61 import sector, arc_pts

AUTH = "L60 plan study; founder review D2 / D4 open; unplaced"


def ang_ok(a, skips):
    """True when angle a (deg) is not within any (centre, half-width) skip."""
    return all(abs((a - c + 180) % 360 - 180) > hw for c, hw in skips)


def ring_beds(g, prefix, C, r0, r1, step, plants, skips=(), half=None, name="Ring bed", offset=0.0):
    """Sector beds around a centre every `step` degrees, leaving gaps where paths cross (skips = [(angle, halfwidth)])."""
    half = half or step / 2 - 2.5; n = 0
    for k in range(int(360 / step)):
        a = offset + k * step
        if ang_ok(a % 360, skips):
            n += 1; g.bed(f"{prefix}-{n:02d}", sector(C, r0, r1, a - half, a + half, 10), plants, name)
    return n


def arc_bench(g, eid, C, r, a0, a1, w=0.5, name="Curved bench", material="stone-seat"):
    g.seat(eid, sector(C, r, r + w, a0, a1, 14), material, 0.45, name)


def line_trees(g, prefix, pts, species, **k):
    for i, p in enumerate(pts, 1):
        g.tree(f"{prefix}-{i:02d}", p, species if isinstance(species, str) else species[(i - 1) % len(species)], **k)


def curve(p0, p1, bulge, n=14):
    """Gentle quadratic curve between two points; bulge is the perpendicular offset of the mid-point (m)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; d = math.hypot(dx, dy) or 1; nx, ny = -dy / d, dx / d
    c = ((p0[0] + p1[0]) / 2 + nx * bulge * 2, (p0[1] + p1[1]) / 2 + ny * bulge * 2)
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in [i / n for i in range(n + 1)]]


def chain(*segs):
    out = []
    for s in segs:
        out += s if not out else s[1:]
    return out


def offset(pts, d):
    """Parallel polyline at signed distance d (left of travel positive)."""
    out = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1
        out.append((p[0] - dy / n * d, p[1] + dx / n * d))
    return out


def blob(c, r, seed=0.0, n=40, wob=0.22):
    """Organic closed outline around c with mean radius r (smooth, no self-intersection for wob < 0.3)."""
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n; rr = r * (1 + wob * math.sin(3 * t + seed) + wob * 0.5 * math.sin(5 * t + 1.7 * seed))
        out.append((c[0] + rr * math.cos(t), c[1] + rr * math.sin(t)))
    return out
