"""Blender-free re-implementation of bmtk.integrity.floating_objects / intersections
(production engine c91ca45) over the mock-captured master. Same probes, tolerance and
allow-list semantics; modifiers (bevel) are NOT evaluated, so sub-centimetre gaps can differ."""
import math, re
from collections import defaultdict
import numpy as np

def tris(obj):
    V = obj.world_vertices(); out = []
    for f in obj.data.faces:
        for k in range(1, len(f) - 1): out.append((V[f[0]], V[f[k]], V[f[k + 1]]))
    return np.array(out).reshape(-1, 3, 3)

def bound_box_world(obj):
    v = obj.data.vertices
    if not len(v): return None
    lo, hi = v.min(0), v.max(0)
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    m = obj.matrix(); return c @ m[:3, :3].T + m[:3, 3]

class Scene:
    def __init__(self, objects, cell=1.0):
        self.objs = objects; self.cell = cell
        T, own = [], []
        for i, o in enumerate(objects):
            t = tris(o); T.append(t); own += [i] * len(t)
        self.T = np.concatenate(T); self.own = np.array(own)
        lo = self.T[:, :, :2].min(1); hi = self.T[:, :, :2].max(1)
        self.grid = defaultdict(list)
        for k, (a, b) in enumerate(zip(np.floor(lo / cell).astype(int), np.floor(hi / cell).astype(int))):
            for i in range(a[0], b[0] + 1):
                for j in range(a[1], b[1] + 1): self.grid[(i, j)].append(k)
        self.grid = {k: np.array(v) for k, v in self.grid.items()}
        self.index = {o.name: i for i, o in enumerate(objects)}

    def down_hit(self, x, y, z0, skip):
        ids = self.grid.get((math.floor(x / self.cell), math.floor(y / self.cell)))
        if ids is None: return None
        ids = ids[self.own[ids] != skip]
        if not len(ids): return None
        t = self.T[ids]; a, b, c = t[:, 0], t[:, 1], t[:, 2]
        v0 = b[:, :2] - a[:, :2]; v1 = c[:, :2] - a[:, :2]; v2 = np.array([x, y]) - a[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        ok = np.abs(den) > 1e-14; den = np.where(ok, den, 1)
        u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den; w = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        inside = ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
        z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2])
        z = z[inside & (z <= z0 + 1e-9)]
        if not len(z): return None
        k = np.argmax(z); return float(z[k]), self.own[ids[inside & (np.where(inside, a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2]), 0) <= z0 + 1e-9)][k]]

def floating(candidates, scene, tolerance=.05, allow=()):
    allowed = [re.compile(p) for p in allow]; out = []
    for obj in candidates:
        bb = bound_box_world(obj)
        if bb is None: continue
        zmin = bb[:, 2].min(); xs, ys = bb[:, 0], bb[:, 1]
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        dx, dy = (xs.max() - xs.min()) * .4, (ys.max() - ys.min()) * .4
        gaps, below = [], []
        for x, y in [(cx, cy), (cx - dx, cy - dy), (cx + dx, cy - dy), (cx - dx, cy + dy), (cx + dx, cy + dy)]:
            h = scene.down_hit(x, y, zmin + .01, scene.index[obj.name])
            gaps.append(math.inf if h is None else max(0., zmin - h[0])); below.append(None if h is None else scene.objs[h[1]].name)
        g = min(gaps)
        if g > tolerance:
            sus = any(p.search(obj.name) for p in allowed)
            out.append({"object": obj.name, "severity": "info" if sus else "warning", "zmin_m": round(float(zmin), 4),
                        "gap_m": None if math.isinf(g) else round(g, 4), "nearest_below": below[int(np.argmin(gaps))]})
    return out

# --- triangle/triangle intersection (Moller 1997, with coplanar handling via SAT in 2D) ---
def _tri_tri(t1, t2, eps=1e-9):
    def plane(t):
        n = np.cross(t[1] - t[0], t[2] - t[0]); return n, -n @ t[0]
    n2, d2 = plane(t2); dv1 = t1 @ n2 + d2
    dv1[np.abs(dv1) < eps] = 0
    if (dv1 > 0).all() or (dv1 < 0).all(): return False
    n1, d1 = plane(t1); dv2 = t2 @ n1 + d1
    dv2[np.abs(dv2) < eps] = 0
    if (dv2 > 0).all() or (dv2 < 0).all(): return False
    if (dv1 == 0).all():   # coplanar: project and test overlap with separating axes
        ax = np.argmax(np.abs(n1)); keep = [i for i in range(3) if i != ax]
        a, b = t1[:, keep], t2[:, keep]
        for P in (a, b):
            for i in range(3):
                e = P[(i + 1) % 3] - P[i]; nrm = np.array([-e[1], e[0]])
                pa, pb = a @ nrm, b @ nrm
                if pa.max() < pb.min() - eps or pb.max() < pa.min() - eps: return False
        return True
    D = np.cross(n1, n2)
    def interval(t, dv):
        p = t @ D
        # find vertex on its own side
        s = np.sign(dv)
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            if s[i] != 0 and s[j] != s[i] and s[k] != s[i] or (s[j] == s[k] != 0 and s[i] != s[j]) :
                if s[j] == s[k]:
                    ta = p[i] + (p[j] - p[i]) * dv[i] / (dv[i] - dv[j]); tb = p[i] + (p[k] - p[i]) * dv[i] / (dv[i] - dv[k])
                    return min(ta, tb), max(ta, tb)
        # one vertex on plane, others opposite
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if dv[i] == 0: pts.append(p[i])
            if dv[i] * dv[j] < 0: pts.append(p[i] + (p[j] - p[i]) * dv[i] / (dv[i] - dv[j]))
        return (min(pts), max(pts)) if pts else (math.inf, -math.inf)
    a0, a1 = interval(t1, dv1); b0, b1 = interval(t2, dv2)
    return not (a1 < b0 - eps or b1 < a0 - eps)

def intersections(objects):
    data = []
    for o in objects:
        t = tris(o)
        if len(t): data.append((o.name, t, t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)))
    pairs = []
    for i in range(len(data)):
        na, ta, la, ha = data[i]
        for j in range(i + 1, len(data)):
            nb, tb, lb, hb = data[j]
            if (la > hb).any() or (lb > ha).any(): continue
            alo, ahi = ta.min(1), ta.max(1); blo, bhi = tb.min(1), tb.max(1)
            ov = ~((alo[:, None, :] > bhi[None, :, :]).any(2) | (blo[None, :, :] > ahi[:, None, :]).any(2))
            n = sum(_tri_tri(ta[p], tb[q]) for p, q in zip(*np.nonzero(ov)))
            if n: pairs.append((na, nb, int(n)))
    pairs.sort(key=lambda p: -p[2]); return pairs

def route_blocks(routes, objects, heights=(.3, 1.0, 1.7)):
    """Segment/triangle test along each route at body heights (bmtk route_obstructions)."""
    T, own = [], []
    for o in objects:
        t = tris(o); T.append(t); own += [o.name] * len(t)
    T = np.concatenate(T); out = []
    for name, pts in routes.items():
        for i in range(len(pts) - 1):
            a, b = np.array(pts[i], float), np.array(pts[i + 1], float)
            for h in heights:
                o = a + [0, 0, h]; d = b - a; L = np.linalg.norm(d)
                if L < 1e-6: continue
                d = d / L
                e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1)
                ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
                s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q * d).sum(1) * inv; t = (q * e2).sum(1) * inv
                hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= L)
                if hit.any():
                    k = np.argmin(np.where(hit, t, np.inf)); out.append({"route": name, "segment": i, "height": h, "object": own[k], "at_m": round(float(t[k]), 2)}); break
    return out
