"""L66-04 geometry: the mathematics each space is built from. Plain Python, no Blender, so it can be tested anywhere.

Every number that shapes a building comes from here. Metres, degrees where named so, +x east, +y north, +z up."""
import math
from itertools import permutations

PHI = (1 + 5 ** .5) / 2
GOLDEN_ANGLE = math.pi * (3 - 5 ** .5)          # 137.508 deg
LAT = 34.403138                                  # twin frame origin (black-mountain-spatial contract)
C_AIR = 343.0

# ---------------------------------------------------------------- 02 Temple of Sound
def qr_depths(p=7, unit=.07):
    """Quadratic-residue sequence n^2 mod p (Schroeder 1979), as coffer depths in metres."""
    return [(n * n % p) * unit for n in range(p)]

def qr_design_frequency(p=7, unit=.07):
    """Lowest frequency the wells are tuned to scatter: depth unit = wavelength / (2p)."""
    return C_AIR / (2 * p * unit)

BRONZE = dict(E=110e9, rho=8800.0)               # assumed typical values for tin bronze
def tube_length(f, od=.060, idd=.050, E=BRONZE['E'], rho=BRONZE['rho']):
    """Length of a free-free tube whose first bending mode is f (Euler-Bernoulli, beta*L = 4.7300)."""
    k = math.sqrt(od * od + idd * idd) / 4       # radius of gyration
    return math.sqrt(4.7300407 ** 2 / (2 * math.pi * f) * k * math.sqrt(E / rho))
def tube_frequency(L, od=.060, idd=.050, E=BRONZE['E'], rho=BRONZE['rho']):
    k = math.sqrt(od * od + idd * idd) / 4
    return 4.7300407 ** 2 / (2 * math.pi * L * L) * k * math.sqrt(E / rho)
# nine tones over one octave and a fifth from 96 Hz, whole-number ratios
TONES = [(1, 1), (9, 8), (5, 4), (4, 3), (3, 2), (5, 3), (15, 8), (2, 1), (9, 4)]
def tones(base=96.0): return [base * a / b for a, b in TONES]

def eyring(V, surfaces):
    """Reverberation time estimate at 500 Hz. surfaces: [(area m2, absorption coefficient)]. An estimate, never a measurement."""
    S = sum(a for a, _ in surfaces); A = sum(a * k for a, k in surfaces) / S
    return .161 * V / (-S * math.log(1 - A))

# ---------------------------------------------------------------- 08 amphitheatre
def seat_profile(rows=9, r0=7.0, tread=.95, eye=1.18, focus_z=0.4, c=.09, zmin=.32):
    """Row floor heights from the sightline recurrence: each eye clears the one in front by c when looking at the focus.
    A row never rises less than zmin/ row, so a seat can be a step. Returns [(radius, floor z, achieved c)]."""
    out = [(r0, 0.0, None)]
    for i in range(1, rows):
        rp, zp, _ = out[-1]; r = rp + tread; ep = zp + eye
        need = focus_z + (ep + c - focus_z) * r / rp - eye
        z = max(need, zp + zmin)
        line = focus_z + (z + eye - focus_z) * rp / r            # height of this sightline over the row in front
        out.append((r, z, line - ep))
    return out

# ---------------------------------------------------------------- 10 labyrinth
def sat_sequences(n):
    """All simple alternating transit level sequences 1..n (Phillips' conditions): alternate odd/even, start odd, end n,
    and the turns on each side of the axis are nested or disjoint."""
    def ok(pairs):
        for i, (a, b) in enumerate(pairs):
            for c, d in pairs[i + 1:]:
                if (a < c < b) != (a < d < b): return False
        return True
    out = []
    def go(seq, left):
        if len(seq) == n:
            s = [0] + seq + [n + 1]
            sides = [[], []]
            for i in range(len(s) - 1): sides[i % 2].append(tuple(sorted((s[i], s[i + 1]))))
            if ok(sides[0]) and ok(sides[1]): out.append(tuple(seq))
            return
        want = 1 if len(seq) % 2 == 0 else 0
        for k in sorted(left):
            if k % 2 == want: go(seq + [k], left - {k})
    go([], frozenset(range(1, n + 1)))
    return out
CRETAN = (3, 2, 1, 4, 7, 6, 5)

def labyrinth_path(seq, r_in=3.4, pitch=2.0, step=.1):
    """Centreline from outside (south) to the centre. Level 1 is the outermost ring. Turns are straight radial-parallel links
    nested beside the south axis: the outermost pair of a nest sits nearest the axis."""
    n = len(seq); R = lambda k: r_in + (n - k + .5) * pitch     # ring radius of level k
    s = [0] + list(seq) + [n + 1]
    pairs = [tuple(sorted((s[i], s[i + 1]))) for i in range(n + 1)]
    def depth(i):                                              # how many turns on the same side enclose this one
        a, b = pairs[i]; return sum(1 for j in range(n + 1) if j != i and j % 2 == i % 2 and pairs[j][0] <= a and pairs[j][1] >= b)
    off = [(.5 + depth(i)) * pitch for i in range(n + 1)]
    side = [1 if i % 2 == 0 else -1 for i in range(n + 1)]     # +x first
    pts = [(off[0] * side[0], -(R(1) + pitch * 2.2))]
    def ang(i, k):                                             # angle on ring k where link i meets it, from south, signed to +x
        return math.asin(min(.999, off[i] / R(k)))
    for i in range(1, n + 1):
        k = s[i]; a0 = ang(i - 1, k); a1 = ang(i, k); r = R(k); sg = side[i - 1]
        # travel the long way round from side sg to the other side
        t0, t1 = a0, 2 * math.pi - a1; m = max(8, int((t1 - t0) * r / step))
        for q in range(m + 1):
            t = t0 + (t1 - t0) * q / m; pts.append((sg * r * math.sin(t), -r * math.cos(t)))
    pts.append((off[n] * side[n] * .35, -r_in * .55)); pts.append((0, 0))
    return pts
def round_path(pts, radius=.55, step=.1):
    """Resample evenly and round the corners by local averaging (a corner cut no wider than radius)."""
    def resample(p, d):
        out = [p[0]]; need = d
        for a, b in zip(p, p[1:]):
            L = math.dist(a, b); s = need
            while s <= L: out.append((a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L)); s += d
            need = s - L
        return out + [p[-1]]
    p = resample(pts, step); w = max(1, int(radius / step)); q = []
    for i in range(len(p)):
        k = min(w, i, len(p) - 1 - i); seg = p[i - k:i + k + 1]; q.append((sum(x for x, _ in seg) / len(seg), sum(y for _, y in seg) / len(seg)))
    return resample(q, step)
def path_length(p): return sum(math.dist(a, b) for a, b in zip(p, p[1:]))
def self_clearance(p, step=.1, skip=3.6):
    """Least distance between parts of the path more than `skip` metres apart along it (grid hash)."""
    g = {}; k = int(skip / step); best = 9e9; c = 2.5
    for i, (x, y) in enumerate(p): g.setdefault((int(x // c), int(y // c)), []).append(i)
    for (a, b), L in g.items():
        near = [j for u in (-1, 0, 1) for v in (-1, 0, 1) for j in g.get((a + u, b + v), [])]
        for i in L[::2]:
            for j in near:
                if j - i > k: best = min(best, math.dist(p[i], p[j]))
    return best
def choose_labyrinth(n=7):
    """The non-Cretan sequence whose real path keeps its width everywhere, then the one that swings most between edge and centre."""
    best = None
    for s in sat_sequences(n):
        if s == CRETAN: continue
        p = round_path(labyrinth_path(s)); c = self_clearance(p)
        if c < 1.9: continue
        swing = sum(abs(a - b) for a, b in zip(s, s[1:]))
        k = (swing, c, s)
        if best is None or k > best[0]: best = (k, s, p, c)
    return best

# ---------------------------------------------------------------- 11 celestial pavilion
OBLIQUITY = 23.436
def rise_azimuth(decl, lat=LAT, horizon=0.0):
    """Azimuth (deg from north) where the sun's centre appears at a horizon of the given altitude (deg). Refraction 34' at the flat horizon."""
    refr = .57 / (1 + horizon * .9) if horizon >= 0 else .57       # rough: falls off with altitude
    h = math.radians(horizon - refr); la, d = math.radians(lat), math.radians(decl)
    c = (math.sin(d) - math.sin(h) * math.sin(la)) / (math.cos(h) * math.cos(la))
    return math.degrees(math.acos(max(-1, min(1, c))))
def sun_vector(decl, hour, lat=LAT):
    """Unit vector to the sun at solar time `hour`."""
    H = math.radians(15 * (hour - 12)); d, la = math.radians(decl), math.radians(lat)
    return (-math.cos(d) * math.sin(H), math.sin(d) * math.cos(la) - math.cos(d) * math.cos(H) * math.sin(la),
            math.sin(d) * math.sin(la) + math.cos(d) * math.cos(H) * math.cos(la))
def equatorial_point(hour, r, lat=LAT):
    """Point on the equatorial hour band (centre at origin) where the polar rod's shadow falls at solar time `hour`."""
    s = sun_vector(0, hour, lat); return tuple(-r * v for v in s)

# ---------------------------------------------------------------- small shared forms
def vesica_half(y, R):
    """Half width at y of the vesica made by two circles of radius R whose centres are R apart (axis along y)."""
    return max(0.0, math.sqrt(max(0, R * R - y * y)) - R / 2)
def catenary(x, half, rise):
    """Height at x of a catenary arch with the given half span and rise."""
    lo, hi = 1e-3, 50.0
    for _ in range(60):
        k = (lo + hi) / 2                                      # rise/half = (cosh k - 1)/k
        if (math.cosh(k) - 1) / k < rise / half: lo = k
        else: hi = k
    a = half / k; return rise - a * (math.cosh(x / a) - 1)
def phyllotaxis(n, c): return [(c * math.sqrt(i) * math.cos(i * GOLDEN_ANGLE), c * math.sqrt(i) * math.sin(i * GOLDEN_ANGLE)) for i in range(1, n + 1)]
def reciprocal(n, R, r):
    """Reciprocal frame: beam i runs from the wall point at angle i*2pi/n, tangent to the inner circle r, resting on beam i+1.
    Returns (tail, head) in plan and the plan length to the crossing with the next beam."""
    out = []; b = math.acos(r / R)
    for i in range(n):
        t = 2 * math.pi * i / n; tail = (R * math.cos(t), R * math.sin(t))
        ta = t + b; tang = (r * math.cos(ta), r * math.sin(ta))
        d = (tang[0] - tail[0], tang[1] - tail[1]); L = math.hypot(*d); u = (d[0] / L, d[1] / L)
        over = r * math.tan(math.pi / n) + .28                  # past the tangent point to the next beam, plus a tail of timber
        out.append((tail, (tang[0] + u[0] * over, tang[1] + u[1] * over)))
    return out
def triacontahedron():
    """Rhombic triacontahedron: 32 vertices, 30 golden rhombi (zonohedron of the six icosahedral axes)."""
    ax = [(0, 1, PHI), (0, 1, -PHI), (1, PHI, 0), (1, -PHI, 0), (PHI, 0, 1), (PHI, 0, -1)]
    F = []
    for i in range(6):
        for j in range(i + 1, 6):
            a, b = ax[i], ax[j]; n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
            c = [0, 0, 0]
            for k in range(6):
                if k in (i, j): continue
                s = 1 if sum(n[q] * ax[k][q] for q in range(3)) > 0 else -1
                c = [c[q] + s * ax[k][q] / 2 for q in range(3)]
            for sg in (1, -1):
                f = [tuple(sg * c[q] + (u * a[q] + v * b[q]) / 2 for q in range(3)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                F.append(f if sg > 0 else f[::-1])
    return F
def penrose(R, steps=4):
    """Penrose rhomb tiling by Robinson-triangle deflation, clipped to centroids inside R. Returns [(kind, 4 points)]."""
    import cmath
    tri = []
    for i in range(10):
        b = cmath.rect(1, (2 * i - 1) * math.pi / 10); c = cmath.rect(1, (2 * i + 1) * math.pi / 10)
        tri.append((0, 0j, c, b) if i % 2 == 0 else (0, 0j, b, c))
    for _ in range(steps):
        out = []
        for k, A, B, C in tri:
            if k == 0: P = A + (B - A) / PHI; out += [(0, C, P, B), (1, P, C, A)]
            else: Q = B + (A - B) / PHI; S = B + (C - B) / PHI; out += [(1, S, C, A), (1, Q, S, B), (0, S, Q, A)]
        tri = out
    s = R * 1.06; seen = {}
    for k, A, B, C in tri:                                     # a triangle and its mirror over BC make a rhomb
        m = (B + C) / 2; key = (round(m.real, 5), round(m.imag, 5), k)
        seen.setdefault(key, (k, A, B, 2 * m - A, C))
    return [(k, [(z.real * s, z.imag * s) for z in (a, b, d, c)]) for k, a, b, d, c in seen.values() if abs((a + d) / 2) * s < R]
