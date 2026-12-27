"""Soft and dressed shapes for furnished rooms. Metres, glTF axes (Y up). Every function returns (points, normals, triangles).
Only numpy. Winding always agrees with the normals, so single-sided materials draw correctly."""
import numpy as np

def _finish(P, F, N=None):
    P = np.asarray(P, float); F = np.asarray(F, int)
    e = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); keep = np.linalg.norm(e, axis=1) > 1e-10
    F, e = F[keep], e[keep]
    if N is None:
        N = np.zeros_like(P)
        for k in range(3): np.add.at(N, F[:, k], e)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    return P, N, F

def place(s, at=(0, 0, 0), turn=0, tilt=0):
    """Tilt about X, then turn about Y (degrees), then move."""
    P, N, F = s; a, b = np.radians(tilt), np.radians(turn)
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); R = Y @ X
    return P @ R.T + np.asarray(at, float), N @ R.T, F

def block(lo, hi, c=.004):
    """Dressed block: six flat faces and an arris of width c on every edge. 44 triangles."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); mid, h = (lo + hi) / 2, (hi - lo) / 2; c = min(c, h.min() * .45)
    P, N, F = [], [], []
    def face(pts, n):
        i = len(P); P.extend(pts); N.extend([n] * len(pts)); q = [np.asarray(p) for p in pts]
        flip = np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0
        for k in range(1, len(pts) - 1): F.append((i, i + k + 1, i + k) if flip else (i, i + k, i + k + 1))
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            def pt(su, sv, da=0, du=c, dv=c):
                p = np.zeros(3); p[a] = s * (h[a] - da); p[u] = su * (h[u] - du); p[v] = sv * (h[v] - dv); return mid + p
            n = np.zeros(3); n[a] = s; face([pt(-1, -1), pt(1, -1), pt(1, 1), pt(-1, 1)], n)
            if a < 2 or True:
                for t in (-1, 1):  # the arris between face a and face u
                    n = np.zeros(3); n[a] = s; n[u] = t
                    A = [pt(t, -1), pt(t, 1), pt(t, 1, c, 0), pt(t, -1, c, 0)]; face(A, n / np.sqrt(2))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = np.array([sx, sy, sz]); q = [mid + s * (h - c + c * np.eye(3)[k]) for k in range(3)]; face(q, s / np.sqrt(3))
    return np.array(P), np.array(N, float), np.array(F)

def outline(w, d, r, m, inset=0):
    """Rounded rectangle, 4*m points."""
    w, d = w / 2 - inset, d / 2 - inset; r = min(max(r - inset, .22 * min(w, d)), min(w, d)); o = []
    for q in range(4):
        cx, cz = (w - r) * (1 if q in (0, 3) else -1), (d - r) * (1 if q < 2 else -1)
        for k in range(m):
            a = np.pi / 2 * (q + k / (m - 1)); o.append((cx + r * np.cos(a), cz + r * np.sin(a)))
    return np.array(o)

def cushion(w, h, d, r=.05, crown=.03, edge=.018, m=5, rings=3, puff=.008, dents=(), seed=0, base=False):
    """Stuffed cushion lying flat on y=0: boxed side, rounded arris, crowned top that has been sat on. `base` closes the underside."""
    K = 4 * m; g = np.random.default_rng(seed); half = min(w, d) / 2; lay = [(edge * .8, 0), (-puff * .4, edge), (-puff, h * .5), (0, h - edge), (edge * .8, h)] if puff else [(edge * .8, 0), (0, edge), (0, h - edge), (edge * .8, h)]
    P = [np.c_[(o := outline(w, d, r, m, i))[:, 0], np.full(K, y), o[:, 1]] for i, y in lay]
    for k in range(1, rings + 1):
        t = k / (rings + .55); o = outline(w, d, r, m, edge + (half - edge) * t)
        P.append(np.c_[o[:, 0], np.full(K, h + crown * (1 - (1 - t) ** 2.4)) + g.normal(0, .0016, K), o[:, 1]])
    P = np.concatenate(P); mid = np.array([[0, h + crown, 0]]); top = np.r_[P, mid]
    for x, z, deep, wide in dents:
        up = np.clip((top[:, 1] - h * .75) / (h * .25), 0, 1); top[:, 1] -= up * deep * np.exp(-((top[:, 0] - x) ** 2 + (top[:, 2] - z) ** 2) / wide ** 2)
    F = []; L = len(lay) + rings
    for a in range(L - 1):
        for k in range(K):
            i, j = a * K + k, a * K + (k + 1) % K; F += [(i, i + K, j), (j, i + K, j + K)]
    c = len(top) - 1; F += [((L - 1) * K + k, c, (L - 1) * K + (k + 1) % K) for k in range(K)]
    if base: F += [(0, k, k + 1) for k in range(1, K - 1)]  # closed underneath, where the back can be seen
    return _finish(top, F)

def welt(w, d, y, r=.05, m=5, thick=.006, inset=0.):
    """Sewn cord on the arris of a cushion: half round, three facets."""
    o = outline(w, d, r, m, inset); K = len(o); c = o.mean(0); t = np.roll(o, -1, 0) - np.roll(o, 1, 0); n = np.c_[t[:, 1], -t[:, 0]]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    P, N, F = [], [], []
    for a in np.radians([-35, 20, 75, 130]):
        P.append(np.c_[o[:, 0] + n[:, 0] * np.cos(a) * thick, np.full(K, y + np.sin(a) * thick), o[:, 1] + n[:, 1] * np.cos(a) * thick]); N.append(np.c_[n[:, 0] * np.cos(a), np.full(K, np.sin(a)), n[:, 1] * np.cos(a)])
    for a in range(3):
        for k in range(K): i, j = a * K + k, a * K + (k + 1) % K; F += [(i, i + K, j), (j, i + K, j + K)]
    return _finish(np.concatenate(P), F, np.concatenate(N))

def pillow(w, h, t, n=8, m=6, seed=0, pinch=.035):
    """Knife-edge pillow standing in the XY plane, corners pulled out, sides drawn in, a karate-chop fold at the head."""
    g = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing='ij'); P, F = [], []
    x = u * (w / 2) * (1 - pinch * 2 * (1 - v ** 2) * abs(u) ** 3); y = v * (h / 2) * (1 - pinch * 2 * (1 - u ** 2) * abs(v) ** 3)
    full = ((1 - abs(u) ** 3.2) * (1 - abs(v) ** 3.2)) ** .55 * (t / 2); full *= 1 - .22 * np.exp(-(u / .22) ** 2) * np.clip(v, 0, 1) ** 1.5; full += (full > 1e-6) * g.normal(0, .0022, full.shape)
    for s in (1, -1):
        i0 = len(P) * n * m; P.append(np.stack([x, y + h / 2, s * full], -1).reshape(-1, 3))
        for a in range(n - 1):
            for b in range(m - 1):
                q = [i0 + a * m + b, i0 + (a + 1) * m + b, i0 + (a + 1) * m + b + 1, i0 + a * m + b + 1]
                F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if s > 0 else [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
    return _finish(np.concatenate(P), F)

def sheet(P, up=None, flip=False):
    """A cloth given as a grid of points [a][b][3], one side."""
    P = np.asarray(P, float); n, m = P.shape[:2]; F = []
    for a in range(n - 1):
        for b in range(m - 1):
            q = [a * m + b, (a + 1) * m + b, (a + 1) * m + b + 1, a * m + b + 1]; F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    F = np.array(F); F = F[:, ::-1] if flip else F
    s = _finish(P.reshape(-1, 3), F)
    if up is not None and (s[1] @ np.asarray(up, float)).sum() < 0: return sheet(P, None, not flip)
    return s

def front(w, h, border=.062, sunk=.009, arris=.004, thick=.018):
    """Cabinet leaf in the XY plane facing +Z, front face at z=0: eased edge, frame, bead, sunk panel."""
    b = min(border, .3 * min(w, h)); ring = [(0, -thick), (0, -arris), (arris, 0), (b, 0), (b + sunk * .7, -sunk)]; P, N, F = [], [], []
    def rect(i, z): return [np.array([sx * (w / 2 - i), sy * (h / 2 - i), z]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    def quad(q):
        n = np.cross(q[1] - q[0], q[2] - q[0]); n = n / (np.linalg.norm(n) + 1e-12); i = len(P); P.extend(q); N.extend([n] * 4); F.extend([(i, i + 1, i + 2), (i, i + 2, i + 3)])
    for (i0, z0), (i1, z1) in zip(ring, ring[1:]):
        A, B = rect(i0, z0), rect(i1, z1)
        for k in range(4): quad([A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]])
    quad(rect(*ring[-1])); return np.array(P), np.array(N), np.array(F)

def tiles(w, h, tw, th, gap=.004, thick=.007, seed=0, stagger=False):
    """Hand-made tiles in the XY plane facing +Z: each sits a little proud, a little turned; the arris is worn."""
    g = np.random.default_rng(seed); P, N, F = [], [], []; nx, ny = max(1, round(w / tw)), max(1, round(h / th)); tw, th = w / nx, h / ny
    for b in range(ny):
        cuts = np.linspace(-w / 2, w / 2, nx + 1); cuts = np.r_[-w / 2, cuts[:-1] + tw / 2, w / 2] if stagger and b % 2 else cuts
        for x0, x1 in zip(cuts, cuts[1:]):
            y0 = -h / 2 + b * th; z = thick + g.uniform(-.0013, .0013); tx, ty = g.normal(0, .008, 2); c = .0035
            o = np.array([(x0 + gap / 2, y0 + gap / 2), (x1 - gap / 2, y0 + gap / 2), (x1 - gap / 2, y0 + th - gap / 2), (x0 + gap / 2, y0 + th - gap / 2)]); m = o.mean(0); q = o + np.sign(m - o) * c
            zz = z + (q - m) @ np.array([tx, ty]); n = np.array([-tx, -ty, 1]); i = len(P); P += [(*q[k], zz[k]) for k in range(4)]; N += [n] * 4; F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
            for k in range(4):
                j = (k + 1) % 4; e = o[j] - o[k]; s = np.array([e[1], -e[0], 0]) / np.linalg.norm(e); i = len(P); P += [(*o[k], 0), (*o[j], 0), (*q[j], zz[j]), (*q[k], zz[k])]; N += [s * .75 + np.array([0, 0, .66])] * 4; F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    return _finish(P, F, np.array(N, float))

def ring(R, bar=.008, deep=.012, seg=24):
    """Flat bronze bar bent to a circle in the XY plane."""
    P, N, F = [], [], []; a = np.linspace(0, 2 * np.pi, seg + 1); c, s = np.cos(a), np.sin(a)
    for (r0, z0, r1, z1, nr, nz) in ((R, -deep / 2, R, deep / 2, 1, 0), (R, deep / 2, R - bar, deep / 2, 0, 1), (R - bar, deep / 2, R - bar, -deep / 2, -1, 0), (R - bar, -deep / 2, R, -deep / 2, 0, -1)):
        i = len(P)
        for k in range(seg + 1): P += [(r0 * c[k], r0 * s[k], z0), (r1 * c[k], r1 * s[k], z1)]; N += [(nr * c[k], nr * s[k], nz)] * 2
        for k in range(seg): q = i + 2 * k; F += [(q, q + 2, q + 1), (q + 1, q + 2, q + 3)]
    return _finish(P, F, np.array(N, float))

def simplify(P, F, share):
    """Quadric edge collapse of one closed or open part down to a share of its triangles (Garland and Heckbert)."""
    import heapq
    P = P.copy(); F = [list(f) for f in F]; alive = [True] * len(F); at = [set() for _ in P]; Q = np.zeros((len(P), 4, 4)); edge = {}
    for i, f in enumerate(F):
        n = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]); a = np.linalg.norm(n); n = n / (a + 1e-15); q = np.r_[n, -n @ P[f[0]]]; K = np.outer(q, q) * a
        for k in range(3): at[f[k]].add(i); Q[f[k]] += K; e = tuple(sorted((f[k], f[(k + 1) % 3]))); edge.setdefault(e, []).append(n)
    for (a, b), ns in edge.items():
        if len(ns) == 1:  # keep open ends where they are
            d = P[b] - P[a]; n = np.cross(d, ns[0]); n /= np.linalg.norm(n) + 1e-15; q = np.r_[n, -n @ P[a]]; K = np.outer(q, q) * (d @ d) * 8; Q[a] += K; Q[b] += K
    ver = [0] * len(P)
    def cost(a, b):
        q = Q[a] + Q[b]; best = None
        for p in (P[a], P[b], (P[a] + P[b]) / 2):
            h = np.r_[p, 1]; c = h @ q @ h
            if best is None or c < best[0]: best = (c, tuple(p))
        return best
    heap = [(*(c := cost(a, b)), a, b, 0, 0) for a, b in edge]; heapq.heapify(heap); n = len(F); want = max(4, int(n * share))
    while n > want and heap:
        c, p, a, b, va, vb = heapq.heappop(heap)
        if ver[a] != va or ver[b] != vb or not at[a] or not at[b]: continue
        p = np.array(p); bad = False
        for v, o in ((a, b), (b, a)):
            for i in at[v]:
                if o in F[i]: continue
                q = [P[k] for k in F[i]]; n0 = np.cross(q[1] - q[0], q[2] - q[0]); q[F[i].index(v)] = p; n1 = np.cross(q[1] - q[0], q[2] - q[0])
                if n0 @ n1 < .15 * np.linalg.norm(n0) * np.linalg.norm(n1): bad = True; break
            if bad: break
        if bad: continue
        P[a] = p; Q[a] += Q[b]
        for i in list(at[b]):
            if a in F[i]:
                alive[i] = False; n -= 1
                for k in F[i]: at[k].discard(i)
            else: F[i][F[i].index(b)] = a; at[a].add(i)
        at[b] = set(); ver[a] += 1; ver[b] += 1
        for k in {k for i in at[a] for k in F[i]} - {a}: x, y = (a, k) if a < k else (k, a); heapq.heappush(heap, (*cost(x, y), x, y, ver[x], ver[y]))
    F = np.array([f for f, ok in zip(F, alive) if ok]); u, inv = np.unique(F, return_inverse=True); return P[u], inv.reshape(-1, 3)
