"""Mesh kernel: polygons with explicit normals and UVs in metres, grouped by node and material. No bpy here, so the
same geometry feeds the Blender master, the exports, the collision and the tests."""
import math
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection
from shapely.ops import unary_union

GRAIN_V = {"timber", "timber_light"}          # these scans run their grain up the tile

def polys(g):
    if g.is_empty: return []
    if isinstance(g, Polygon): return [g] if g.area > 1e-5 else []
    return [p for q in g.geoms for p in polys(q)] if hasattr(g, "geoms") else []

def triangulate(poly):
    """shapely polygon -> (n,2) vertices and (m,3) indices, counter-clockwise."""
    from shapely.geometry.polygon import orient
    poly = orient(poly); rings = [np.array(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
    V = np.vstack(rings).astype(np.float64); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    T = np.array(earcut.triangulate_float64(V[:, :2], ends)).reshape(-1, 3)
    if len(T):
        a = V[T]; s = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) if V.shape[1] == 3 else (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
        T = T[np.abs(s) > 1e-9]; s = s[np.abs(s) > 1e-9]; T[s < 0] = T[s < 0][:, ::-1]
    return V, T

def basis(n):
    n = np.asarray(n, float)
    if abs(n[2]) > .97: return np.array([1., 0, 0]), np.array([0, 1. if n[2] > 0 else -1., 0])
    u = np.array([-n[1], n[0], 0]); u /= np.linalg.norm(u); return u, np.cross(n, u)

class G:
    """groups[node][material] = lists of (points, normals, uvs) per polygon."""
    def __init__(s): s.groups, s.node, s.tag = {}, "shell", {}
    def at(s, node): s.node = node; return s
    def face(s, pts, m, n=None, uv=None, normals=None, grain=None):
        P = np.asarray(pts, float)
        if n is None:
            n = np.zeros(3)
            for i in range(len(P)): n += np.cross(P[i] - P[0], P[(i + 1) % len(P)] - P[0])
            L = np.linalg.norm(n)
            if L < 1e-10: return
            n /= L
        if uv is None:
            u, v = basis(n)
            if grain is not None:
                g = np.asarray(grain, float) - n * (np.asarray(grain, float) @ n)
                if np.linalg.norm(g) > .2: u = g / np.linalg.norm(g); v = np.cross(n, u)
            uv = np.stack([P @ u, P @ v], 1)
            if m in GRAIN_V: uv = uv[:, ::-1] * [1, -1]
        s.groups.setdefault(s.node, {}).setdefault(m, []).append((P, np.tile(n, (len(P), 1)) if normals is None else np.asarray(normals, float), np.asarray(uv, float)))
    def tris(s, V, T, m, **k):
        for t in T: s.face(V[t], m, **k)
    # --- solids
    def hexa(s, B, Tq, m, skip=(), grain=None):
        """Solid between a bottom ring and a top ring of equal length (bottom counter-clockwise seen from above)."""
        B, Tq = np.asarray(B, float), np.asarray(Tq, float); n = len(B)
        for i in range(n):
            if i in skip: continue
            j = (i + 1) % n; s.face([B[i], B[j], Tq[j], Tq[i]], m, grain=grain)
        if "top" not in skip: s.face(Tq, m, grain=grain)
        if "bottom" not in skip: s.face(B[::-1], m, grain=grain)
    def box(s, x0, y0, z0, x1, y1, z1, m, skip=(), grain=None):
        d = (x1 - x0, y1 - y0, z1 - z0)
        if min(d) <= 1e-6: return
        if grain is None: grain = np.eye(3)[int(np.argmax(d))]
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; s.hexa([(*p, z0) for p in q], [(*p, z1) for p in q], m, skip, grain)
    def beam(s, p, q, w, h, m, up=(0, 0, 1), skip=()):
        """Rectangular member from p to q; its section is centred on the axis."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = np.linalg.norm(d)
        if L < 1e-6: return
        d /= L; r = np.cross(d, up)
        if np.linalg.norm(r) < 1e-6: r = np.cross(d, (0, 1, 0))
        r /= np.linalg.norm(r); u = np.cross(r, d); a, b = r * w / 2, u * h / 2
        A = [p - a - b, p + a - b, p + a + b, p - a + b]; B = [x + d * L for x in A]
        for i in range(4):
            j = (i + 1) % 4; s._out([A[i], A[j], B[j], B[i]], (p + q) / 2, m, d)
        if "ends" not in skip: s._out(A, (p + q) / 2, m, r); s._out(B, (p + q) / 2, m, r)
    def _out(s, pts, c, m, grain=None):
        P = np.asarray(pts, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-12: return
        s.face(P if n @ (P.mean(0) - c) > 0 else P[::-1], m, grain=grain)
    def prism(s, poly, z0, z1, m, top=None, bottom=None, sides=True, caps=("top", "bottom")):
        """Extruded shapely polygon (holes allowed)."""
        for p in polys(poly):
            V, T = triangulate(p)
            if "top" in caps: s.tris(np.c_[V, np.full(len(V), z1)], T, top or m)
            if "bottom" in caps: s.tris(np.c_[V, np.full(len(V), z0)], T[:, ::-1], bottom or m)
            if sides:
                from shapely.geometry.polygon import orient
                p = orient(p)
                for r in [p.exterior, *p.interiors]:
                    c = np.array(r.coords)
                    for a, b in zip(c, c[1:]):
                        if np.hypot(*(b - a)) > 1e-6: s.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], m)
    def lathe(s, c, prof, m, n=16, cap=True):
        """Surface of revolution about the vertical axis through c; prof = [(radius, z)] from bottom to top."""
        c = np.asarray(c, float); A = np.linspace(0, 2 * math.pi, n + 1); prof = [(max(r, 0), z) for r, z in prof]; arc = 0
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            dl = math.hypot(r1 - r0, z1 - z0)
            if dl < 1e-7: continue
            nr, nz = (z1 - z0) / dl, -(r1 - r0) / dl; R = max(r0, r1)
            for a, b in zip(A, A[1:]):
                ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
                P = [(r0 * ca, r0 * sa, z0), (r0 * cb, r0 * sb, z0), (r1 * cb, r1 * sb, z1), (r1 * ca, r1 * sa, z1)]; N = [(nr * ca, nr * sa, nz), (nr * cb, nr * sb, nz)] * 1; N = [N[0], N[1], N[1], N[0]]
                U = [(a * R, arc), (b * R, arc), (b * R, arc + dl), (a * R, arc + dl)]; keep = [0, 1, 2, 3]
                if r0 < 1e-7: keep = [0, 2, 3]
                if r1 < 1e-7: keep = [0, 1, 2]
                s.face([np.add(P[k], c) for k in keep], m, n=(ca, sa, 0), uv=[U[k] for k in keep], normals=[N[k] for k in keep])
            arc += dl
        if cap:
            for (r, z), up in ((prof[0], False), (prof[-1], True)):
                if r > 1e-6:
                    ring = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + z) for a in A[:-1]]; s.face(ring if up else ring[::-1], m)
    def cyl(s, c, r, h, m, n=16): s.lathe(c, [(r, 0), (r, h)], m, n)
    def tube(s, p, q, r, m, n=8, cap=False):
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = np.linalg.norm(d)
        if L < 1e-6: return
        d /= L; a = np.cross(d, (0, 0, 1)); a = np.array([1., 0, 0]) if np.linalg.norm(a) < 1e-6 else a / np.linalg.norm(a); b = np.cross(d, a); A = np.linspace(0, 2 * math.pi, n + 1)
        R = [a * math.cos(t) + b * math.sin(t) for t in A]
        for i in range(n): s.face([p + r * R[i], p + r * R[i + 1], q + r * R[i + 1], q + r * R[i]][::1 if np.cross(R[i], R[i + 1]) @ d > 0 else -1], m, n=R[i], uv=[(A[i] * r, 0), (A[i + 1] * r, 0), (A[i + 1] * r, L), (A[i] * r, L)][::1 if np.cross(R[i], R[i + 1]) @ d > 0 else -1], normals=[R[i], R[i + 1], R[i + 1], R[i]][::1 if np.cross(R[i], R[i + 1]) @ d > 0 else -1])
        if cap:
            for e, k in ((p, -1), (q, 1)): s._out([e + r * x for x in R[:-1]], e - d * k, m)
    def soft(s, x0, y0, z0, x1, y1, z1, m, r=.05):
        """Cushioned box: bevelled top and vertical edges with rounded normals."""
        r = min(r, (x1 - x0) / 2.01, (y1 - y0) / 2.01, (z1 - z0) / 1.01); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        def ring(i, z): k = r * .3; a, b, e, f = x0 + i, y0 + i, x1 - i, y1 - i; q = max(k, r - i * .5); return [(a + q, b, z), (e - q, b, z), (e, b + q, z), (e, f - q, z), (e - q, f, z), (a + q, f, z), (a, f - q, z), (a, b + q, z)]
        L = [ring(0, z0), ring(0, z1 - r), ring(r * .3, z1 - r * .3), ring(r, z1)]
        def nn(k, i):
            p = np.array(L[k][i]); d = p[:2] - c; ax = [(0, -1), (0, -1), (1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (-1, 0)][i]; up = [0, .25, 1, 3][k]; v = np.array([*ax, up], float); return v / np.linalg.norm(v)
        for k in range(3):
            for i in range(8):
                j = (i + 1) % 8; q = [L[k][i], L[k][j], L[k + 1][j], L[k + 1][i]]; n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
                if np.linalg.norm(n) > 1e-12: s.face(q, m, normals=[nn(k, i), nn(k, j), nn(k + 1, j), nn(k + 1, i)])
        s.face(L[3], m); s.face(L[0][::-1], m)
    # --- transforms and totals
    def moved(s, other, R, t):
        """Adds another G, rotated by R (3x3) and moved by t, into the current node."""
        for M in other.groups.values():
            for m, F in M.items():
                s.groups.setdefault(s.node, {}).setdefault(m, []).extend([(P @ R.T + t, N @ R.T, U) for P, N, U in F])
    def ntris(s): return sum(len(P) - 2 for M in s.groups.values() for F in M.values() for P, _, _ in F)
    def bounds(s, nodes=None):
        A = [P for k, M in s.groups.items() if nodes is None or k in nodes for F in M.values() for P, _, _ in F]; A = np.vstack(A); return A.min(0), A.max(0)

def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
