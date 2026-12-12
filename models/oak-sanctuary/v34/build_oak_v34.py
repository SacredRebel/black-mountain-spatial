"""Oak Sanctuary V34 organic pilot: parametric metric model generator.

Original procedural geometry. Units: metres. Axes: X east-like, Y north-like,
Z up, asset-local (no parcel placement). Arrival from -Y, pond and garden
inside the crescent toward +Y.

Preserves the V18/V21 Oak program: two storeys, 3.5 m floor-to-floor and
1,114.84 m^2 (12,000 ft^2) enclosed floor area, measured from the generated
slab triangles. The rectilinear 36 x 18 m footprint is reshaped into a curved
crescent with an elliptical double-height great room (design change for
founder/architect review).

Outputs (to OUT dir): scene.bin + mats.txt (renderer), oak_v34.obj/.mtl
(editable, named groups), program.json (measured areas, rooms, parameters).
Deterministic: fixed seeds. Run: python3 build_oak_v34.py OUT [--no-veg]
"""
import json, math, sys, struct, hashlib
from pathlib import Path
import numpy as np

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out"); OUT.mkdir(parents=True, exist_ok=True)
VEG = "--no-veg" not in sys.argv
rng = np.random.default_rng(34)

# ---------------------------------------------------------------- materials
MATS, MAT_INDEX = [], {}
def mat(name, type_=0, tex=0, base=(.5, .5, .5), rough=.6, metal=0., emit=(0, 0, 0), scale=1., bump=0., aux=0.):
    MAT_INDEX[name] = len(MATS)
    MATS.append(dict(name=name, type=type_, tex=tex, base=base, rough=rough, metal=metal, emit=emit, scale=scale, bump=bump, aux=aux))
    return MAT_INDEX[name]

M_STONE   = mat("Coursed warm limestone masonry", 0, 1, (.66, .55, .42), .82, bump=1.0)
M_PLASTER = mat("Natural lime plaster", 0, 2, (.86, .80, .70), .88, bump=.6)
M_PLASTER_EXT = mat("Exterior lime render | warm white", 0, 2, (.84, .78, .67), .85, bump=.8)
M_OAK_FLOOR = mat("Wide-plank white oak floor", 0, 3, (.52, .37, .23), .42, bump=.6)
M_SOFFIT  = mat("Cedar soffit slats", 0, 9, (.50, .30, .16), .6, bump=1.)
M_OAK     = mat("Smoked oak joinery", 0, 3, (.30, .18, .10), .45, bump=.4)
M_OAK_LIGHT = mat("Natural oak joinery", 0, 3, (.55, .40, .25), .5, bump=.4)
M_TRAV    = mat("Honed travertine paving", 0, 5, (.80, .70, .56), .55, bump=.8)
M_TRAV_IN = mat("Honed travertine interior", 0, 5, (.82, .73, .60), .35, bump=.5)
M_BRONZE  = mat("Dark bronze", 0, 0, (.20, .13, .07), .35, .85)
M_GLASS   = mat("Low-iron architectural glass", 1, 0, (.93, .97, .96), 0)
M_WATER   = mat("Natural swimming pond water", 2, 0, (1, 1, 1), 0, bump=1.)
M_POND_BED = mat("Pond bed | river stone and silt", 0, 11, (.3, .27, .2), .9, bump=1.)
M_MEADOW  = mat("Native meadow ground", 0, 4, (.3, .3, .15), .95, bump=1.)
M_SEDUM   = mat("Living sedum roof", 0, 4, (.3, .3, .15), .95, scale=.5, bump=.6)
M_ROCK    = mat("Granite boulder", 0, 6, (.40, .37, .33), .85, bump=1.)
M_GRAVEL  = mat("Decomposed granite path", 0, 7, (.62, .52, .38), .95, bump=1.)
M_MOUNT   = mat("Chaparral hills", 0, 14, (.3, .3, .2), .95)
M_LINEN   = mat("Oat linen upholstery", 0, 8, (.78, .72, .62), .9, bump=.5)
M_LINEN_W = mat("Ivory boucle", 0, 8, (.86, .83, .76), .95, bump=.5)
M_RUG     = mat("Hand-loomed wool rug", 0, 15, (.70, .64, .54), .97, bump=.5)
M_FIRESTONE = mat("Stacked limestone fireplace", 0, 12, (.72, .64, .52), .8, bump=1.)
M_FIREBOX = mat("Blackened steel firebox", 0, 0, (.03, .03, .03), .7, .3)
M_FIRE    = mat("Fire glow", 3, 0, (0, 0, 0), emit=(9, 3.6, .9))
M_BULB    = mat("Warm pendant source", 3, 0, (0, 0, 0), emit=(30, 19, 9))
M_RATTAN  = mat("Handwoven rattan shade", 4, 13, (.62, .45, .26), .8, aux=2.)
M_CERAMIC = mat("Matte ceramic", 0, 0, (.80, .78, .73), .5)
M_LEAF_OAK = mat("Coast live oak foliage", 4, 0, (.10, .15, .055), .7, aux=1.)
M_LEAF_OLIVE = mat("Olive foliage", 4, 0, (.20, .24, .14), .7, aux=1.)
M_LEAF_SHRUB = mat("Manzanita and sage shrubs", 4, 0, (.16, .20, .10), .7, aux=1.)
M_GRASS   = mat("Deer grass blades", 4, 0, (.34, .33, .17), .8)
M_BARK    = mat("Oak bark", 0, 10, (.25, .21, .17), .9, bump=1.)
M_BOOKS   = mat("Book spines", 0, 2, (.45, .32, .24), .8)
M_PLANTER = mat("Terracotta planter", 0, 2, (.55, .36, .25), .8, bump=.5)
M_BLACK   = mat("Matte black metal", 0, 0, (.04, .04, .04), .5, .6)
M_KITCHEN_STONE = mat("Quartzite counters", 0, 5, (.86, .82, .76), .25, scale=2.)
# V34 batch 2 interiors
M_MARBLE  = mat("Honed warm-white marble slab", 0, 5, (.90, .87, .82), .18, scale=2.4, bump=.2)
M_MIRROR  = mat("Silvered mirror", 0, 0, (.92, .92, .90), .02, 1.0)
M_COVE    = mat("Warm concealed linear light", 3, 0, (0, 0, 0), emit=(7, 4.4, 2.1))
M_WALNUT  = mat("Oiled walnut joinery", 0, 3, (.22, .13, .08), .4, bump=.3)

# ---------------------------------------------------------------- mesh
class Mesh:
    def __init__(s):
        s.P, s.N, s.UV, s.T = [], [], [], []
        s.groups = []  # (name, start_tri)
    def group(s, name): s.groups.append((name, len(s.T)))
    def v(s, p, n=(0, 0, 0), uv=(0, 0)):
        s.P.append(p); s.N.append(n); s.UV.append(uv); return len(s.P) - 1
    def tri(s, a, b, c, m): s.T.append((a, b, c, m))
    def quad(s, a, b, c, d, m): s.T.append((a, b, c, m)); s.T.append((a, c, d, m))

mesh = Mesh()

def add_grid(Pg, Ng, UVg, m, mask=None, flip=False):
    """Pg: (nu,nv,3) grid of points. Adds quads. mask: (nu-1,nv-1) bool keep."""
    nu, nv = Pg.shape[:2]
    base = len(mesh.P)
    mesh.P.extend(map(tuple, Pg.reshape(-1, 3)))
    mesh.N.extend(map(tuple, (Ng if Ng is not None else np.zeros_like(Pg)).reshape(-1, 3)))
    mesh.UV.extend(map(tuple, UVg.reshape(-1, 2)))
    for i in range(nu - 1):
        for j in range(nv - 1):
            if mask is not None and not mask[i, j]: continue
            a = base + i * nv + j; b = a + nv; c = b + 1; d = a + 1
            if flip: mesh.quad(a, d, c, b, m)
            else: mesh.quad(a, b, c, d, m)

def box(cx, cy, cz, w, d, h, m, rot=0., uvscale=1.):
    """Axis box rotated about Z by rot (rad). cz = center."""
    c, s = math.cos(rot), math.sin(rot)
    def T(x, y, z): return (cx + x * c - y * s, cy + x * s + y * c, cz + z)
    hw, hd, hh = w / 2, d / 2, h / 2
    faces = [  # (corner offsets, normal local)
        ([(-hw, -hd, hh), (hw, -hd, hh), (hw, hd, hh), (-hw, hd, hh)], (0, 0, 1)),
        ([(-hw, hd, -hh), (hw, hd, -hh), (hw, -hd, -hh), (-hw, -hd, -hh)], (0, 0, -1)),
        ([(-hw, -hd, -hh), (hw, -hd, -hh), (hw, -hd, hh), (-hw, -hd, hh)], (0, -1, 0)),
        ([(hw, hd, -hh), (-hw, hd, -hh), (-hw, hd, hh), (hw, hd, hh)], (0, 1, 0)),
        ([(hw, -hd, -hh), (hw, hd, -hh), (hw, hd, hh), (hw, -hd, hh)], (1, 0, 0)),
        ([(-hw, hd, -hh), (-hw, -hd, -hh), (-hw, -hd, hh), (-hw, hd, hh)], (-1, 0, 0)),
    ]
    for corners, nl in faces:
        idx = []
        for (x, y, z) in corners:
            p = T(x, y, z)
            # planar uv in metres for textures
            if nl[2] != 0: uv = (x * uvscale, y * uvscale)
            elif nl[1] != 0: uv = (x * uvscale, z * uvscale + cz)
            else: uv = (y * uvscale, z * uvscale + cz)
            idx.append(mesh.v(p, (0, 0, 0), uv))
        mesh.quad(*idx, m)

def rbox(cx, cy, cz, w, d, h, m, rot=0., r=.04, seg=3):
    """Rounded box (superellipsoid-ish) for furniture: smooth normals."""
    nu, nv = 24, 12
    th = np.linspace(-math.pi, math.pi, nu + 1); ph = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    e = .12  # squareness
    def sgnpow(x, p): return np.sign(x) * np.abs(x) ** p
    x = sgnpow(np.cos(PH), e) * sgnpow(np.cos(TH), e) * w / 2
    y = sgnpow(np.cos(PH), e) * sgnpow(np.sin(TH), e) * d / 2
    z = sgnpow(np.sin(PH), e) * h / 2
    c, s = math.cos(rot), math.sin(rot)
    Pg = np.stack([cx + x * c - y * s, cy + x * s + y * c, cz + z], -1)
    # normals of superellipsoid via gradient approx: use inverse-scaled position
    nx = sgnpow(np.cos(PH), 2 - e) * sgnpow(np.cos(TH), 2 - e) / (w / 2)
    ny = sgnpow(np.cos(PH), 2 - e) * sgnpow(np.sin(TH), 2 - e) / (d / 2)
    nz = sgnpow(np.sin(PH), 2 - e) / (h / 2)
    Ng = np.stack([nx * c - ny * s, nx * s + ny * c, nz], -1)
    Ng /= np.linalg.norm(Ng, axis=-1, keepdims=True) + 1e-9
    UVg = np.stack([TH * (w + d) / 4, PH * h / 2 + x * 0], -1)
    add_grid(Pg, Ng, UVg, m)

def cylinder(cx, cy, z0, z1, r0, r1, m, n=24, cap=True, axis=None):
    th = np.linspace(0, 2 * math.pi, n + 1)
    Pg = np.zeros((n + 1, 2, 3)); Ng = np.zeros_like(Pg); UVg = np.zeros((n + 1, 2, 2))
    for k, (z, r) in enumerate([(z0, r0), (z1, r1)]):
        Pg[:, k] = np.stack([cx + r * np.cos(th), cy + r * np.sin(th), np.full_like(th, z)], -1)
        Ng[:, k] = np.stack([np.cos(th), np.sin(th), np.full_like(th, (r0 - r1) / max(z1 - z0, 1e-3))], -1)
        UVg[:, k] = np.stack([th * max(r0, r1), np.full_like(th, z)], -1)
    Ng /= np.linalg.norm(Ng, axis=-1, keepdims=True)
    add_grid(Pg, Ng, UVg, m, flip=True)
    if cap:
        c = mesh.v((cx, cy, z1), (0, 0, 1), (0, 0))
        ring = [mesh.v((cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1), (0, 0, 1), (r1 * math.cos(t), r1 * math.sin(t))) for t in th]
        for i in range(n): mesh.tri(c, ring[i], ring[i + 1], m)

def tube(path, radii, m, n=8):
    """Generalised cylinder along polyline path (k,3) with radii (k,)."""
    path = np.asarray(path, float); k = len(path)
    tang = np.gradient(path, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
    up = np.array([0, 0, 1.]) if abs(tang[0][2]) < .9 else np.array([1., 0, 0])
    Pg = np.zeros((k, n + 1, 3)); Ng = np.zeros_like(Pg); UVg = np.zeros((k, n + 1, 2))
    nrm = np.cross(tang[0], up); nrm /= np.linalg.norm(nrm)
    acc = 0
    for i in range(k):
        t = tang[i]
        nrm = nrm - t * np.dot(nrm, t); nrm /= np.linalg.norm(nrm) + 1e-9
        bn = np.cross(t, nrm)
        if i: acc += np.linalg.norm(path[i] - path[i - 1])
        for j in range(n + 1):
            a = 2 * math.pi * j / n
            d = nrm * math.cos(a) + bn * math.sin(a)
            Pg[i, j] = path[i] + d * radii[i]; Ng[i, j] = d; UVg[i, j] = (a * radii[i], acc)
    add_grid(Pg, Ng, UVg, m)

def sphere(cx, cy, cz, r, m, nu=16, nv=10, sx=1, sy=1, sz=1):
    th = np.linspace(0, 2 * math.pi, nu + 1); ph = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    d = np.stack([np.cos(PH) * np.cos(TH), np.cos(PH) * np.sin(TH), np.sin(PH)], -1)
    Pg = np.array([cx, cy, cz]) + d * r * np.array([sx, sy, sz])
    UVg = np.stack([TH / (2 * math.pi), PH / math.pi + .5], -1)
    add_grid(Pg, d, UVg, m)

# ---------------------------------------------------------------- plan geometry
C = np.array([0., 26.])           # crescent centre (in the pond)
R_IN, R_OUT = 18.0, 31.5          # ground band radii (pond-side glazing, arrival-side wall)
G_C = np.array([0., 5.5]); G_A, G_B = 8.5, 6.5
UP_IN, UP_OUT, UP_GROW = .8, -.5, 1.2   # upper-floor setbacks from ground band and great-room void   # great-room ellipse (x semi, y semi)
FTF = 3.5

def band_inner(th):  # gentle organic variation of pond-side line
    return R_IN + .9 * np.sin(2.3 * (th + math.pi / 2)) ** 2 * np.sign(np.sin(th + math.pi / 2)) * 0 + .6 * np.cos(3 * (th + math.pi / 2))
def band_outer(th):
    return R_OUT - .5 * np.cos(2 * (th + math.pi / 2))

def polar(xy):
    d = xy - C
    return np.arctan2(d[..., 1], d[..., 0]), np.hypot(d[..., 0], d[..., 1])

def ell_s(xy, grow=0.):
    return np.hypot((xy[..., 0] - G_C[0]) / (G_A + grow), (xy[..., 1] - G_C[1]) / (G_B + grow))

def f_band(xy, span, rin_off=0., rout_off=0., rc_frac=.9):
    """Crescent wing field (positive inside) with rounded, apse-like ends:
    rounded-rectangle distance in (arc length, radial) coordinates."""
    th, r = polar(xy)
    rin = band_inner(th) + rin_off; rout = band_outer(th) + rout_off
    Rm = (R_IN + R_OUT) / 2
    s_ = (th + math.pi / 2) * Rm; t_ = r - (rin + rout) / 2
    hs = span / 2 * Rm; ht = (rout - rin) / 2; rc = rc_frac * ht
    qx = np.abs(s_) - hs + rc; qy = np.abs(t_) - ht + rc
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc
    return -d
def in_band(xy, span, rin_off=0., rout_off=0., grow_ends=0.):
    th, r = polar(xy)
    half = span / 2 + grow_ends / ((R_IN + R_OUT) / 2)
    ang = np.abs(th + math.pi / 2)
    return (ang <= half) & (r >= band_inner(th) + rin_off) & (r <= band_outer(th) + rout_off)

def ground_field(xy, span_g):
    return (f_band(xy, span_g) > 0) | (ell_s(xy) <= 1)

def upper_field(xy, span_u):
    return (f_band(xy, span_u, UP_IN, UP_OUT) > 0) & (ell_s(xy, UP_GROW) > 1)

def raster_area(fn, step=.05):
    xs = np.arange(-40, 40, step) + step / 2; ys = np.arange(-8, 20, step) + step / 2
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    return fn(np.stack([X, Y], -1)).sum() * step * step

TARGET_TOTAL = 1114.84; TARGET_GROUND = 648.0; TARGET_UPPER = TARGET_TOTAL - TARGET_GROUND
def solve(fn, target):
    lo, hi = .5, 3.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if raster_area(lambda xy: fn(xy, mid), .1) < target: lo = mid
        else: hi = mid
    return (lo + hi) / 2
SPAN_G = solve(lambda xy, sp: ground_field(xy, sp) | upper_field(xy, sp - .02) & False, 0) if False else None
def _total(sp): return raster_area(lambda xy: ground_field(xy, sp), .1) + raster_area(lambda xy: upper_field(xy, sp - .02), .1)
lo, hi = 1.6, 3.0
for _ in range(36):
    mid = (lo + hi) / 2
    if _total(mid) < TARGET_TOTAL: lo = mid
    else: hi = mid
SPAN_G = (lo + hi) / 2; SPAN_U = SPAN_G - .02

# ---------------------------------------------------------------- implicit-region triangulation
def region_surface(inside_fn, z_fn, m, x0, x1, y0, y1, cell=.25, down=False, uv_fn=None, smooth=True, collect=None):
    """Triangulate {inside_fn(xy) > 0} with marching-squares clipping. inside_fn returns
    a continuous field (positive inside). z_fn(x,y) height. Returns boundary segments."""
    xs = np.arange(x0, x1 + cell, cell); ys = np.arange(y0, y1 + cell, cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    F = inside_fn(np.stack([X, Y], -1)).astype(float)
    segs = []
    vcache = {}
    def vid(x, y):
        key = (round(x, 5), round(y, 5))
        if key in vcache: return vcache[key]
        z = z_fn(x, y)
        n = (0, 0, 0)
        if smooth:
            e = .05
            gx = (z_fn(x + e, y) - z_fn(x - e, y)) / (2 * e); gy = (z_fn(x, y + e) - z_fn(x, y - e)) / (2 * e)
            nn = np.array([-gx, -gy, 1.]); nn /= np.linalg.norm(nn)
            n = tuple(-nn if down else nn)
        uv = uv_fn(x, y) if uv_fn else (x, y)
        i = mesh.v((x, y, z), n, uv); vcache[key] = i; return i
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cs = [(xs[i], ys[j], F[i, j]), (xs[i + 1], ys[j], F[i + 1, j]), (xs[i + 1], ys[j + 1], F[i + 1, j + 1]), (xs[i], ys[j + 1], F[i, j + 1])]
            ins = [c[2] > 0 for c in cs]
            if not any(ins): continue
            if all(ins): poly = [(c[0], c[1]) for c in cs]; cut = []
            else:
                poly, cut = [], []
                for k in range(4):
                    a, b = cs[k], cs[(k + 1) % 4]
                    if a[2] > 0: poly.append((a[0], a[1]))
                    if (a[2] > 0) != (b[2] > 0):
                        t = a[2] / (a[2] - b[2])
                        p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                        poly.append(p); cut.append(p)
                if len(cut) == 2: segs.append((cut[0], cut[1]))
            if len(poly) < 3: continue
            ids = [vid(*p) for p in poly]
            for k in range(1, len(ids) - 1):
                if down: mesh.tri(ids[0], ids[k + 1], ids[k], m)
                else: mesh.tri(ids[0], ids[k], ids[k + 1], m)
    return segs

def tri_area_by_material_and_z(start, m, zlo, zhi):
    P = np.array(mesh.P); a = 0.
    for (i, j, k, mm) in mesh.T[start:]:
        if mm != m: continue
        p, q, r = P[i], P[j], P[k]
        if not (zlo <= p[2] <= zhi): continue
        a += .5 * abs((q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1]))
    return a

def soft(field_bool_fn, sdf_like):
    return sdf_like

# Continuous fields (positive inside) for clean contours
def f_ell(xy, grow=0.):
    return (1 - ell_s(xy, grow)) * min(G_A, G_B)
def f_ground(xy): return np.maximum(f_band(xy, SPAN_G), f_ell(xy))
def f_upper(xy): return np.minimum(f_band(xy, SPAN_U, UP_IN, UP_OUT), -f_ell(xy, UP_GROW))

def extrude_segs(segs, z0, z1, m, inside_fn, uv_v0=0.):
    """Vertical faces along boundary segments, outward normal by field gradient."""
    for (a, b) in segs:
        mid = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])
        e = np.array([b[0] - a[0], b[1] - a[1]]); n = np.array([e[1], -e[0]]); ln = np.linalg.norm(n)
        if ln < 1e-6: continue
        n /= ln
        if inside_fn((mid + n * .02)[None])[0] > inside_fn(mid[None])[0]: n = -n; a, b = b, a
        nn = (n[0], n[1], 0)
        u0 = a[0] * -n[1] + a[1] * n[0]; u1 = b[0] * -n[1] + b[1] * n[0]
        i0 = mesh.v((a[0], a[1], z0), nn, (u0, z0)); i1 = mesh.v((b[0], b[1], z0), nn, (u1, z0))
        i2 = mesh.v((b[0], b[1], z1), nn, (u1, z1)); i3 = mesh.v((a[0], a[1], z1), nn, (u0, z1))
        mesh.quad(i0, i1, i2, i3, m)

# ---------------------------------------------------------------- walls along curves
def curve_pts(kind, t0, t1, n, off=0.):
    t = np.linspace(t0, t1, n)
    if kind == "inner":
        r = band_inner(t) + off; pts = C + np.stack([np.cos(t), np.sin(t)], -1) * r[:, None]
    elif kind == "outer":
        r = band_outer(t) + off; pts = C + np.stack([np.cos(t), np.sin(t)], -1) * r[:, None]
    elif kind == "ell":
        pts = G_C + np.stack([np.cos(t) * (G_A + off), np.sin(t) * (G_B + off)], -1)
    return pts

def sweep(pts, z0, z1, thick, m_a, m_b, m_top=None, ends=True, side=0.):
    """Wall centred on polyline pts (n,2); side a = left of travel direction.
    z0,z1 scalars or arrays."""
    pts = np.asarray(pts); n = len(pts)
    z0 = np.broadcast_to(np.asarray(z0, float), (n,)); z1 = np.broadcast_to(np.asarray(z1, float), (n,))
    tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    nl = np.stack([-tg[:, 1], tg[:, 0]], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    A = pts + nl * (thick / 2 + side); B = pts - nl * (thick / 2 - side)
    for P2, sgn, m in [(A, 1, m_a), (B, -1, m_b)]:
        Pg = np.zeros((n, 2, 3)); Ng = np.zeros((n, 2, 3)); UVg = np.zeros((n, 2, 2))
        Pg[:, 0, :2] = P2; Pg[:, 1, :2] = P2; Pg[:, 0, 2] = z0; Pg[:, 1, 2] = z1
        Ng[:, :, :2] = (nl * sgn)[:, None]
        UVg[:, 0, 0] = s; UVg[:, 1, 0] = s; UVg[:, 0, 1] = z0; UVg[:, 1, 1] = z1
        add_grid(Pg, Ng, UVg, m, flip=(sgn < 0))
    mt = m_top if m_top is not None else m_a
    Pg = np.zeros((n, 2, 3)); Pg[:, 0, :2] = A; Pg[:, 1, :2] = B; Pg[:, :, 2] = z1[:, None]
    UVg = np.zeros((n, 2, 2)); UVg[:, 0, 0] = s; UVg[:, 1, 0] = s; UVg[:, 1, 1] = thick
    add_grid(Pg, None, UVg, mt, flip=True)
    if ends:
        for k, sg in [(0, -1), (n - 1, 1)]:
            a, b = A[k], B[k]
            ids = [mesh.v((a[0], a[1], z0[k])), mesh.v((b[0], b[1], z0[k])), mesh.v((b[0], b[1], z1[k])), mesh.v((a[0], a[1], z1[k]))]
            if sg < 0: mesh.quad(ids[0], ids[1], ids[2], ids[3], mt)
            else: mesh.quad(ids[0], ids[3], ids[2], ids[1], mt)

def glazing(pts, z0, z1, mull=1.6, frame=.06):
    """Curved floor-to-ceiling glass with slim bronze mullions, head and sill."""
    pts = np.asarray(pts); n = len(pts)
    z0a = np.broadcast_to(np.asarray(z0, float), (n,)); z1a = np.broadcast_to(np.asarray(z1, float), (n,))
    Pg = np.zeros((n, 2, 3)); Pg[:, 0, :2] = pts; Pg[:, 1, :2] = pts; Pg[:, 0, 2] = z0a + .02; Pg[:, 1, 2] = z1a - .02
    add_grid(Pg, None, np.zeros((n, 2, 2)), M_GLASS)
    sweep(pts, z0a - .02, z0a + .05, .1, M_BRONZE, M_BRONZE)          # sill
    sweep(pts, z1a - .07, z1a, .1, M_BRONZE, M_BRONZE)                # head
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    k = max(1, int(s[-1] / mull)); tg = np.gradient(pts, axis=0)
    for q in range(k + 1):
        si = s[-1] * q / k; i = min(np.searchsorted(s, si), n - 1)
        p = pts[i]; ang = math.atan2(tg[i][1], tg[i][0])
        box(p[0], p[1], (z0a[i] + z1a[i]) / 2, .05, .12, z1a[i] - z0a[i], M_BRONZE, rot=ang)

def split_runs(pts, keep):
    runs, cur = [], []
    for p, k in zip(pts, keep):
        if k: cur.append(p)
        elif cur: runs.append(np.array(cur)); cur = []
    if cur: runs.append(np.array(cur))
    return [r for r in runs if len(r) > 2]

# ---------------------------------------------------------------- building
TH_G = (-math.pi / 2 - SPAN_G / 2, -math.pi / 2 + SPAN_G / 2)
TH_U = (-math.pi / 2 - SPAN_U / 2, -math.pi / 2 + SPAN_U / 2)
NSEG = 260
start_ground = len(mesh.T)
mesh.group("Ground enclosed floor (measured)")
segs_g = region_surface(lambda xy: f_ground(xy), lambda x, y: 0.0, M_TRAV_IN, -42, 42, -8, 18, cell=.2, smooth=False)
ground_area = tri_area_by_material_and_z(start_ground, M_TRAV_IN, -.01, .01)
extrude_segs(segs_g, -.45, 0., M_STONE, f_ground)
region_surface(lambda xy: f_ground(xy), lambda x, y: -.45, M_STONE, -42, 42, -8, 18, cell=.5, down=True, smooth=False)

mesh.group("Upper enclosed floor (measured)")
start_upper = len(mesh.T)
M_UPFLOOR = M_OAK_FLOOR
segs_u = region_surface(lambda xy: f_upper(xy), lambda x, y: FTF, M_UPFLOOR, -42, 42, -8, 18, cell=.2, smooth=False)
upper_area = tri_area_by_material_and_z(start_upper, M_UPFLOOR, FTF - .01, FTF + .01)

# Upper slab = ground-floor ceiling + cantilevered terraces toward the pond
def f_terrace(xy):
    return np.minimum(f_band(xy, SPAN_U + .02, -3.0, UP_OUT), -f_ell(xy, UP_GROW))
mesh.group("Upper terraces and ground ceiling")
segs_t = region_surface(lambda xy: np.where(f_upper(xy) > 0, -1, f_terrace(xy)), lambda x, y: FTF - .02, M_TRAV, -42, 42, -8, 18, cell=.25, smooth=False)
region_surface(f_terrace, lambda x, y: FTF - .3, M_PLASTER, -42, 42, -8, 18, cell=.4, down=True, smooth=False)
edge_segs = region_surface(f_terrace, lambda x, y: -50, M_PLASTER, -42, 42, -8, 18, cell=.25, smooth=False)
# remove the placeholder far-below surface we just used to get edges: mark them invisible by moving
# (we instead regenerate edges directly)
mesh.T = [t for t in mesh.T if not (mesh.P[t[0]][2] < -40)]
extrude_segs(edge_segs, FTF - .3, FTF, M_PLASTER_EXT, f_terrace)

from skimage import measure
def loops(field_fn, x0=-48, x1=48, y0=-12, y1=24, step=.1):
    xs = np.arange(x0, x1, step); ys = np.arange(y0, y1, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    F = field_fn(np.stack([X, Y], -1))
    out = []
    for c in measure.find_contours(F, 0.0):
        xy = np.stack([x0 + c[:, 0] * step, y0 + c[:, 1] * step], -1)
        seg = np.linalg.norm(np.diff(xy, axis=0), axis=1); sacc = np.concatenate([[0], np.cumsum(seg)])
        n = max(8, int(sacc[-1] / .22))
        ss = np.linspace(0, sacc[-1], n)
        xy = np.stack([np.interp(ss, sacc, xy[:, 0]), np.interp(ss, sacc, xy[:, 1])], -1)
        closed = np.linalg.norm(xy[0] - xy[-1]) < .3
        out.append((xy, closed))
    return out

def runs_of(xy, closed, keep):
    runs = split_runs(xy, keep)
    if closed and keep[0] and keep[-1] and len(runs) > 1 and not keep.all():
        # merge wrap-around run
        first, last = runs[0], runs[-1]
        runs = [np.concatenate([last, first])] + runs[1:-1]
    return runs

def inside_left(run, field_fn):
    i = len(run) // 2; tg = run[min(i + 1, len(run) - 1)] - run[max(i - 1, 0)]
    nl = np.array([-tg[1], tg[0]]); nl /= np.linalg.norm(nl) + 1e-9
    return field_fn((run[i] + nl * .15)[None])[0] > field_fn((run[i] - nl * .15)[None])[0]

def band_side(xy, span, rin_off, rout_off):
    """+1 arrival side, -1 pond side, 0 apse tip, per point."""
    th, r = polar(xy)
    rin = band_inner(th) + rin_off; rout = band_outer(th) + rout_off
    Rm = (R_IN + R_OUT) / 2; hs = span / 2 * Rm; ht = (rout - rin) / 2
    s_ = np.abs((th + math.pi / 2) * Rm); t_ = r - (rin + rout) / 2
    tip = s_ > hs - .55 * ht
    return np.where(tip, 0, np.where(t_ < 0, -1, 1))

def stone_wall(run, z0, z1, thick, field_fn, m_out=None, m_in=None, slots=True, slot_every=7.5, entry=None):
    m_out = M_STONE if m_out is None else m_out; m_in = M_PLASTER if m_in is None else m_in
    left_in = inside_left(run, field_fn)
    ma, mb = (m_in, m_out) if left_in else (m_out, m_in)
    side = thick / 2 if left_in else -thick / 2
    sacc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
    L = sacc[-1]
    op = np.zeros(len(run), bool)
    if slots and L > 8:
        for c in np.arange(slot_every / 2 + 2, L - 2, slot_every): op |= np.abs(sacc - c) < .75
    if entry is not None: op |= entry(run)
    for r_ in split_runs(run, ~op): sweep(r_, z0, z1, thick, ma, mb, side=side)
    for r_ in split_runs(run, op):
        glazing(r_, z0, z1 - .3)
        sweep(r_, z1 - .3, z1, thick, ma, mb, ends=False, side=side)

mesh.group("Upper terrace glass balustrade")
for xy, closed in loops(f_terrace):
    sd = band_side(xy, SPAN_U + .02, -3.0, UP_OUT)
    keep = (sd < 0) & (ell_s(xy, UP_GROW) > 1.03)
    for run in runs_of(xy, closed, keep):
        Pg = np.zeros((len(run), 2, 3)); Pg[:, 0, :2] = run; Pg[:, 1, :2] = run; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.08
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF + 1.06, FTF + 1.12, .06, M_BRONZE, M_BRONZE)

mesh.group("Ground facades | pond glazing, arrival stone, apse ends")
fG = lambda xy: f_band(xy, SPAN_G)
def entry_fn(run):
    return (np.abs(run[:, 0]) < 2.2) & (run[:, 1] < 0)
for xy, closed in loops(fG):
    sd = band_side(xy, SPAN_G, 0, 0)
    inell = ell_s(xy) < 1.0
    for run in runs_of(xy, closed, (sd < 0) & ~inell):
        glazing(run, 0.0, FTF - .3)
    for run in runs_of(xy, closed, (sd >= 0) & ~inell):
        stone_wall(run, 0, FTF, .5, fG, entry=entry_fn)

mesh.group("Upper facades | glazing, stone, gallery walls")
for xy, closed in loops(f_upper):
    sd = band_side(xy, SPAN_U, UP_IN, UP_OUT)
    void = ell_s(xy, UP_GROW) < 1.04
    for run in runs_of(xy, closed, (sd < 0) & ~void):
        glazing(run, FTF, 2 * FTF - .35)
    for run in runs_of(xy, closed, (sd >= 0) & ~void):
        stone_wall(run, FTF, 2 * FTF - .1, .45, f_upper, slot_every=6.0)
    for run in runs_of(xy, closed, void):
        # gallery void walls rise into the raised junction soffit (batch 2) so no clerestory slot remains
        stone_wall(run, FTF, 2 * FTF + .4, .3, f_upper, m_out=M_PLASTER, slots=False)

# --- Great room: elliptical glazed drum + vault
mesh.group("Great room | curved glazing")
ELL_SPRING = 6.8
t = np.linspace(-math.pi, math.pi, 500)
pe = G_C + np.stack([np.cos(t) * G_A, np.sin(t) * G_B], -1)
outside_band = f_band(pe, SPAN_G) < 0
for run in split_runs(pe, outside_band):
    glazing(run, 0.0, ELL_SPRING - .05, mull=2.2)
# stone piers where the drum meets the wings
for run in split_runs(pe, outside_band):
    for p in (run[0], run[-1]):
        cylinder(p[0], p[1], 0, ELL_SPRING, .45, .38, M_STONE, n=20)
# interior ring wall (above ground storey) where ellipse lies within the band
mesh.group("Great room | gallery walls")
for run in split_runs(pe, ~outside_band):
    sweep(run, FTF - .3, ELL_SPRING, .3, M_PLASTER, M_PLASTER, side=.15)
    # slender oak columns at ground level along the opening
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
    for q in np.linspace(.0, s[-1], max(2, int(s[-1] / 3.2)) + 1):
        i = min(np.searchsorted(s, q), len(run) - 1)
        cylinder(run[i][0], run[i][1], 0, FTF - .3, .16, .16, M_OAK, n=14)

# Wing-roof height fields (defined here so the great-room shell can meet them).
def wing_roof_bot(x, y):
    th, r = polar(np.array([x, y]))
    ang = abs(float(th) + math.pi / 2)
    base = 2 * FTF + .05 + .35 * math.cos(ang * 2.2)
    rin = float(band_inner(th))
    lift = .55 * max(0., (rin + 1.5 - float(r)) / 5.7) ** 1.6   # edge lifts toward the pond
    return base + lift
def wing_roof_top(x, y):
    th, r = polar(np.array([x, y])); rin = float(band_inner(th))
    d = min(max(0., float(r) - (rin - 4.2)), max(0., float(band_outer(th)) + .8 - float(r)))
    return wing_roof_bot(x, y) + min(.5, .12 + .18 * d)

# V34 batch 2 roof junction: the batch-1 shell rim curled down to ~+6.7 m while the
# wing-roof soffit sat at ~+7.4 m on the same plan line, leaving an open slot over
# the south gallery (section A-A). Wherever the wing-roof band reaches the shell
# (weight JN_W), the shell soffit now rises smoothly from the spring line to the
# wing soffit at s = JN_S and takes the wing roof's thickness, and the wing roof is
# clipped to s > JN_CLIP on the same ellipse so the two shells overlap by ~0.13 m.
JN_S, JN_CLIP = 1.27, 1.25
def jn_w(x, y):
    # 1 wherever the wing roof exists (v > 0), fading to 0 over 1.5 m beyond its free edge
    v = float(f_band(np.array([x, y]), SPAN_U + .09, -4.2, .8))
    return min(1., max(0., 1 + v / 1.5))
def jn_u(s):
    u = min(1., max(0., (s - 1) / (JN_S - 1))); return u * u * (3 - 2 * u)
def vault_z(x, y):
    s = float(ell_s(np.array([x, y])))
    if s <= 1: return ELL_SPRING + 2.0 * (1 - s * s) ** .6
    down = ELL_SPRING - .55 * (s - 1) / .3 * (s - 1)   # soffit curling down beyond the glass
    w = jn_w(x, y)
    if w <= 0: return down
    up = ELL_SPRING + (wing_roof_bot(x, y) - ELL_SPRING) * jn_u(s)
    return down + (up - down) * w
OC_S = .30
def f_ceiling(xy):
    s = ell_s(xy)
    return np.minimum((JN_S - s), (s - OC_S)) * min(G_A, G_B)
mesh.group("Great room | vaulted cedar ceiling")
region_surface(f_ceiling, vault_z, M_SOFFIT, -16, 16, -6.5, 14.5, cell=.18, down=True,
               uv_fn=lambda x, y: (math.atan2((y - G_C[1]) / G_B, (x - G_C[0]) / G_A) * 9.0, float(ell_s(np.array([x, y]))) * 9.0))
ROOF_T = .55
def roof_z(x, y):
    s = float(ell_s(np.array([x, y])))
    th = ROOF_T * min(1, max(.18, (JN_S - s) / .35))
    if s > 1:
        k = jn_w(x, y) * jn_u(s)
        th = th + ((wing_roof_top(x, y) - wing_roof_bot(x, y)) - th) * k
    return vault_z(x, y) + th
mesh.group("Great room | sculptural roof shell")
segs_r = region_surface(f_ceiling, roof_z, M_SEDUM, -16, 16, -6.5, 14.5, cell=.25)
# fascia at outer edge and oculus rim
t = np.linspace(-math.pi, math.pi, 400)
for sv, mm in [(1.27, M_PLASTER_EXT), (OC_S, M_OAK)]:
    pr = G_C + np.stack([np.cos(t) * G_A * sv, np.sin(t) * G_B * sv], -1)
    zb = np.array([vault_z(*p) for p in pr]); zt = np.array([roof_z(*p) for p in pr])
    if sv == OC_S:
        sweep(pr, zb - .25, zt + .2, .12, mm, mm)
        for k in range(0, 400, 25):  # radiating timber ribs around the oculus
            pass
        # skylight glass lens
        cz = zt.max() + .2; ctr = mesh.v((G_C[0], G_C[1], cz + .15))
        ring = [mesh.v((p[0], p[1], cz)) for p in pr]
        for i in range(len(ring) - 1): mesh.tri(ctr, ring[i], ring[i + 1], M_GLASS)
    else:   # rim fascia only where the shell edge is free (not under the wing-roof junction)
        free = np.array([jn_w(*p) < .5 for p in pr])
        for run in split_runs(pr, free):
            i0 = np.array([np.argmin(np.linalg.norm(pr - q, axis=1)) for q in run])
            sweep(run, zb[i0] - .02, zt[i0], .06, mm, mm, ends=False)
# radiating glulam ribs under the vault
for k in range(28):
    a = 2 * math.pi * k / 28
    ss = np.linspace(OC_S + .02, 1.0, 40)
    path = [(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_, vault_z(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_) - .09) for s_ in ss]
    tube(path, np.full(len(path), .085), M_OAK_LIGHT, n=6)

# --- Wing roofs: flowing thin shell with cedar soffit, cantilevered toward pond
mesh.group("Wing roofs | flowing shell")
def f_wingroof(xy):
    return np.minimum(f_band(xy, SPAN_U + .09, -4.2, .8), (ell_s(xy) - JN_CLIP) * min(G_A, G_B))
region_surface(f_wingroof, wing_roof_bot, M_SOFFIT, -42, 42, -9, 16, cell=.3, down=True,
               uv_fn=lambda x, y: (float(polar(np.array([x, y]))[0]) * 24., float(polar(np.array([x, y]))[1])))
region_surface(f_wingroof, wing_roof_top, M_SEDUM, -42, 42, -9, 16, cell=.35)
fsegs = region_surface(f_wingroof, lambda x, y: -60, M_PLASTER, -42, 42, -9, 16, cell=.3, smooth=False)
mesh.T = [t for t in mesh.T if not (mesh.P[t[0]][2] < -40)]
for (a, b) in fsegs:
    za0, zb0 = wing_roof_bot(*a), wing_roof_bot(*b); za1, zb1 = wing_roof_top(*a), wing_roof_top(*b)
    mid = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); e = np.array([b[0] - a[0], b[1] - a[1]])
    n = np.array([e[1], -e[0]]); n /= np.linalg.norm(n) + 1e-9
    if f_wingroof((mid + n * .02)[None])[0] > f_wingroof(mid[None])[0]: n = -n; a, b = b, a; za0, zb0, za1, zb1 = zb0, za0, zb1, za1
    i0 = mesh.v((a[0], a[1], za0 - .01), (n[0], n[1], 0), (a[0] + a[1], za0)); i1 = mesh.v((b[0], b[1], zb0 - .01), (n[0], n[1], 0), (b[0] + b[1], zb0))
    i2 = mesh.v((b[0], b[1], zb1), (n[0], n[1], 0), (b[0] + b[1], zb1)); i3 = mesh.v((a[0], a[1], za1), (n[0], n[1], 0), (a[0] + a[1], za1))
    mesh.quad(i0, i1, i2, i3, M_PLASTER_EXT)
# upper wing ceilings (interior plaster) under roof
region_surface(lambda xy: np.minimum(f_upper(xy), 5), lambda x, y: 2 * FTF - .1, M_PLASTER, -42, 42, -8, 18, cell=.5, down=True, smooth=False)
# slender bronze columns supporting roof cantilever tips
for th in np.linspace(TH_U[0] + .05, TH_U[1] - .05, 16):
    p = C + np.array([math.cos(th), math.sin(th)]) * (float(band_inner(th)) - 3.6)
    # batch 2: only where the roof shell actually covers the post (batch-1 end posts stood past
    # the rounded apse roof and showed above it)
    if ell_s(p, UP_GROW + .6) > 1.05 and f_wingroof(p[None])[0] > .3:
        cylinder(p[0], p[1], FTF, wing_roof_bot(*p), .06, .06, M_BRONZE, n=10, cap=False)

# --- Room partitions (radial walls) and rooms
ROOMS = []
def radial_wall(th, z, rin_off, rout_off, door=None, h=3.2):
    ri, ro = float(band_inner(th)) + rin_off, float(band_outer(th)) + rout_off
    rr = np.linspace(ri, ro, 24); p = C + np.stack([np.cos(th) * rr, np.sin(th) * rr], -1)
    if door is None: sweep(p, z, z + h, .16, M_PLASTER, M_PLASTER); return
    s = rr - ri
    for run in split_runs(p, np.abs(s - door) > .55): sweep(run, z, z + h, .16, M_PLASTER, M_PLASTER)
    for run in split_runs(p, np.abs(s - door) <= .6): sweep(run, z + 2.4, z + h, .16, M_OAK, M_OAK, ends=False)
mesh.group("Interior partitions")
gw = [-math.pi / 2 - SPAN_G / 2, -math.pi / 2 - .62, -math.pi / 2 - .42, -math.pi / 2 + .42, -math.pi / 2 + .66, -math.pi / 2 + SPAN_G / 2]
# ground: west end wellness | library/studio | great room | kitchen+dining | guest suite
for th in [-math.pi / 2 - .62, -math.pi / 2 + .66]:
    radial_wall(th, 0, .1, -.5, door=4.0)
names_g = ["Wellness sanctuary (spa, steam, plunge)", "Library and creative studio", "Great room (double height)", "Kitchen and dining", "Guest suite 1"]
names_u = ["Primary suite (bedroom, dressing, bath)", "Gallery bridge", "Guest suites 2-3 and media"]
for th in [-math.pi / 2 - .55, -math.pi / 2 + .55]:
    radial_wall(th, FTF, 1.6, -1.1, door=3.0)

# --- Organic stair (east side of great room, inside the band)
mesh.group("Organic staircase")
st_c = np.array([7.8, -0.6]); st_r = 3.0
for k in range(20):
    a0 = math.radians(200 + k * 7.2); a1 = a0 + math.radians(7.2)
    z = FTF * (k + 1) / 20
    mid = (a0 + a1) / 2
    p = st_c + np.array([math.cos(mid), math.sin(mid)]) * (st_r - .1)
    box(p[0], p[1], z - .04, 1.3, .36, .08, M_OAK_LIGHT, rot=mid)
# curved plaster balustrade/stringer
a = np.radians(np.linspace(198, 200 + 144, 60))
pin = st_c + np.stack([np.cos(a), np.sin(a)], -1) * (st_r - .8)
zz = np.clip((a - math.radians(200)) / math.radians(144), 0, 1) * FTF
sweep(pin, np.maximum(zz - .35, 0), zz + 1.0, .12, M_PLASTER, M_PLASTER)
pout = st_c + np.stack([np.cos(a), np.sin(a)], -1) * (st_r + .55)
sweep(pout, np.maximum(zz - .35, 0), zz + 1.0, .12, M_PLASTER, M_PLASTER)

# --- Great room interior
mesh.group("Great room | fireplace and furnishings")
# Monumental curved stone fireplace against the arrival-side (south) inner wall
fp_c = np.array([0., -1.1])
a = np.radians(np.linspace(0, 180, 60))
for (rx, ry, z0, z1) in [(2.4, 1.0, 0, 1.35), (1.75, .78, 1.35, 4.2), (1.25, .55, 4.2, 8.7)]:
    p = fp_c + np.stack([np.cos(a) * rx, np.sin(a) * ry], -1)
    p = p[::-1]
    sweep(p, z0, z1, .25, M_FIRESTONE, M_FIRESTONE, side=.12)
    sweep(np.array([fp_c + (rx + .1, -.05), fp_c + (-rx - .1, -.05)]), z0, z1, .2, M_PLASTER, M_FIRESTONE)
# hearth bench (curved)
a2 = np.radians(np.linspace(10, 170, 50))
p = fp_c + np.stack([np.cos(a2) * 2.9, np.sin(a2) * 1.25], -1)
sweep(p[::-1], 0, .42, .55, M_FIRESTONE, M_FIRESTONE, side=.15)
box(fp_c[0], fp_c[1] + .62, .9, 1.6, .5, .95, M_FIREBOX)
box(fp_c[0], fp_c[1] + .9, .62, 1.1, .05, .22, M_FIRE)
# rug (elliptical, slight thickness)
mesh.group("Great room | furniture")
RUG_C = np.array([0.0, 4.6])
region_surface(lambda xy: 1 - np.hypot((xy[..., 0] - RUG_C[0]) / 4.6, (xy[..., 1] - RUG_C[1]) / 3.3), lambda x, y: .015, M_RUG,
               -5, 5, 0, 9, cell=.15, smooth=False)
# curved sofa (arc facing fireplace)
def curved_sofa(cx, cy, R, a0, a1, face_in=True):
    a = np.radians(np.linspace(a0, a1, 40))
    seat = np.stack([cx + np.cos(a) * R, cy + np.sin(a) * R], -1)
    sweep(seat, .12, .44, 1.0, M_LINEN_W, M_LINEN_W)
    back = np.stack([cx + np.cos(a) * (R + .42), cy + np.sin(a) * (R + .42)], -1)
    sweep(back, .12, .82, .28, M_LINEN_W, M_LINEN_W)
    # cushions
    for k in range(5):
        am = math.radians(a0 + (a1 - a0) * (k + .5) / 5)
        rbox(cx + math.cos(am) * (R + .05), cy + math.sin(am) * (R + .05), .53, .78, .78, .18, M_LINEN_W, rot=am + math.pi / 2)
    for am in (a0 + 4, a1 - 4):
        am = math.radians(am)
        rbox(cx + math.cos(am) * (R + .2), cy + math.sin(am) * (R + .2), .7, .45, .18, .4, M_LINEN, rot=am + math.pi / 2)
    base = np.stack([cx + np.cos(a) * (R + .1), cy + np.sin(a) * (R + .1)], -1)
    sweep(base, 0, .12, .9, M_OAK, M_OAK)
curved_sofa(RUG_C[0], RUG_C[1] - .6, 2.6, 25, 155)
# coffee tables: travertine organic pebbles
rbox(RUG_C[0] - .5, RUG_C[1] - .35, .19, 1.4, .95, .38, M_TRAV_IN, rot=.2)
rbox(RUG_C[0] + .8, RUG_C[1] - .9, .15, .8, .65, .3, M_TRAV_IN, rot=-.4)
sphere(RUG_C[0] - .7, RUG_C[1] - .3, .43, .1, M_CERAMIC, sz=.8)
# sculpted tub lounge chairs facing the sofa
def tub_chair(x, y, rot):
    a = np.linspace(rot + math.radians(70), rot + math.radians(290), 40)
    arc = np.stack([x + np.cos(a) * .42, y + np.sin(a) * .42], -1)
    hh = .42 + .3 * np.sin(np.linspace(0, math.pi, 40))
    sweep(arc, .1, hh + .1, .14, M_LINEN, M_LINEN)
    rbox(x, y, .3, .78, .78, .22, M_LINEN, rot=rot)
    cylinder(x, y, 0, .1, .3, .32, M_OAK, n=24)
for (x, y, rot) in [(-2.5, 1.9, math.radians(-60)), (2.5, 1.9, math.radians(-120))]:
    tub_chair(x, y, rot + math.pi)
# side tables, planters with olive trees inside
for (x, y) in [(-3.2, 5.6), (3.2, 5.6)]:
    cylinder(x, y, 0, .55, .22, .22, M_OAK, n=20)
# reading nook & console behind sofa
rbox(RUG_C[0], RUG_C[1] + 2.75, .38, 3.2, .45, .76, M_OAK, rot=0.)
for (x, y) in [(-3.6, 10.2), (5.8, 8.4)]:
    cylinder(x, y, 0, .7, .45, .32, M_PLANTER, n=22)
# (batch-1 placeholder dining table and box island replaced by the detailed kitchen below)
# pendants: handwoven shades over the seating area
for (x, y, z, r) in [(-.9, 4.3, 4.6, .55), (1.1, 3.8, 5.2, .7), (.2, 5.8, 4.3, .45)]:
    sphere(x, y, z, r, M_RATTAN, nu=28, nv=16, sz=.85)
    sphere(x, y, z, .09, M_BULB)
    zc = vault_z(x, y)
    cylinder(x, y, z + r * .85, zc, .006, .006, M_BLACK, n=6, cap=False)
# books on console
for k in range(14):
    box(RUG_C[0] - 1.3 + k * .07, RUG_C[1] + 2.75, .83, .05, .22, .15 + .05 * (k % 3), M_BOOKS)

# --- Other furnished rooms (simplified, flagged as provisional detail)
mesh.group("Provisional room furnishing")
def room_pt(th, rfrac, upper=False):
    ri = float(band_inner(th)) + (UP_IN if upper else 0); ro = float(band_outer(th)) + (UP_OUT if upper else -.5)
    r = ri + (ro - ri) * rfrac; return C + np.array([math.cos(th), math.sin(th)]) * r, th + math.pi / 2
for th in [-math.pi / 2 + .85]:   # guest suite 3 bed (primary suite now detailed below)
    (p, rot) = room_pt(th, .55, True)
    rbox(p[0], p[1], FTF + .25, 2.2, 2.3, .5, M_LINEN_W, rot=rot)
    rbox(p[0] - math.sin(rot) * -1.25, p[1] + math.cos(rot) * -1.25 * -1, FTF + .8, 2.3, .15, 1.2, M_OAK, rot=rot)
for th in [-math.pi / 2 - .9]:
    (p, rot) = room_pt(th, .5)
    rbox(p[0], p[1], .25, 4.5, 2.6, .5, M_TRAV_IN, rot=rot)  # spa plinth

# ---------------------------------------------------------------- V34 batch 2 detailed rooms
# Kitchen + dining (ground, east), primary suite with dressing room and bath (upper, west
# apse), guest suite 1 bed and bath (ground, east apse). Positions are polar (off = angle
# from due south about the crescent centre C, r = radius); wall faces come from the same
# fields that built the facades, so joinery follows the curved and apse-rounded walls.
def PO(off, r):
    th = -math.pi / 2 + off; return C + np.array([math.cos(th), math.sin(th)]) * r
def r_edge(off, field, outer=True):
    th = -math.pi / 2 + off; d = np.array([math.cos(th), math.sin(th)])
    rs = np.linspace(12, 34, 1101); inside = np.nonzero(field(C + rs[:, None] * d) > 0)[0]
    return float(rs[inside[-1]] if outer else rs[inside[0]])
def edge_arc(off0, off1, field, d, outer=True, n=36):
    offs = np.linspace(off0, off1, n)
    return np.array([PO(o, r_edge(o, field, outer) + (-d if outer else d)) for o in offs])
def arc(off0, off1, r, n=36):
    return np.array([PO(o, r) for o in np.linspace(off0, off1, n)])
def loc(cx, cy, a, lx, ly):
    return cx + lx * math.cos(a) - ly * math.sin(a), cy + lx * math.sin(a) + ly * math.cos(a)
def pendant(x, y, z, r, zc, m=None):
    sphere(x, y, z, r, M_RATTAN if m is None else m, nu=24, nv=14, sz=.85)
    sphere(x, y, z, .07, M_BULB)
    cylinder(x, y, z + r * .85, zc, .006, .006, M_BLACK, n=6, cap=False)
def chair(x, y, z0, a, back=True):
    """Upholstered dining chair; local +x is the direction the sitter faces."""
    for (lx, ly) in [(.2, .2), (.2, -.2), (-.2, .2), (-.2, -.2)]:
        px, py = loc(x, y, a, lx, ly); cylinder(px, py, z0, z0 + .42, .018, .018, M_WALNUT, n=8)
    rbox(x, y, z0 + .46, .5, .5, .09, M_LINEN, rot=a)
    if back:
        bx, by = loc(x, y, a, -.24, 0); rbox(bx, by, z0 + .74, .07, .48, .5, M_LINEN, rot=a)
def armchair(x, y, z0, a):
    rbox(x, y, z0 + .2, .85, .85, .3, M_LINEN_W, rot=a)
    rbox(x, y, z0 + .42, .7, .7, .16, M_LINEN_W, rot=a)
    bx, by = loc(x, y, a, -.36, 0); rbox(bx, by, z0 + .62, .16, .85, .56, M_LINEN_W, rot=a)
    for s_ in (-1, 1):
        ax, ay = loc(x, y, a, 0, s_ * .38); rbox(ax, ay, z0 + .5, .85, .14, .34, M_LINEN_W, rot=a)
def bed(off, r_head, z0, w=2.0, L=2.2):
    """King bed, head toward larger r, foot toward the pond."""
    a = off + math.pi  # local +x = tangential, +y = radial outward (toward the head wall)
    c = PO(off, r_head - L / 2 - .1)
    rbox(c[0], c[1], z0 + .17, w + .3, L + .2, .26, M_WALNUT, rot=a)
    rbox(c[0], c[1], z0 + .43, w, L, .26, M_LINEN_W, rot=a)
    fx, fy = loc(c[0], c[1], a, 0, -L / 2 + .45); rbox(fx, fy, z0 + .58, w + .06, .75, .05, M_LINEN, rot=a)
    for lx in (-.5, .5):
        px, py = loc(c[0], c[1], a, lx, L / 2 - .3); rbox(px, py, z0 + .66, .75, .4, .2, M_LINEN_W, rot=a)
    h = PO(off, r_head + .02); rbox(h[0], h[1], z0 + .7, w + 1.1, .12, 1.4, M_LINEN, rot=a)
    for s_ in (-1, 1):   # walnut nightstands with linen-shaded lamps
        nx, ny = loc(c[0], c[1], a, s_ * (w / 2 + .55), L / 2 - .3)
        rbox(nx, ny, z0 + .25, .55, .45, .5, M_WALNUT, rot=a)
        cylinder(nx, ny, z0 + .5, z0 + .78, .07, .05, M_CERAMIC, n=14)
        sphere(nx, ny, z0 + .86, .05, M_BULB)
        cylinder(nx, ny, z0 + .76, z0 + .98, .19, .15, M_LINEN_W, n=20, cap=False)
    rug = PO(off, r_head - L / 2 - .4); rbox(rug[0], rug[1], z0 + .008, w + 1.8, L + 1.6, .016, M_RUG, rot=a)

def bath_suite(z0, field, wall_t, sgn, o_part, o_tub, o_van, o_shw, ceil):
    """Luxury bath in an apse end. sgn=-1 west wing, +1 east wing (offs given as magnitudes)."""
    S = lambda o: sgn * o
    def fb(xy):   # bath floor field: inside the storey field and beyond the partition angle
        th, r = polar(xy); off = th + math.pi / 2
        return np.minimum(field(xy), (sgn * off - o_part - .01) * r)
    region_surface(fb, lambda x, y: z0 + .006, M_MARBLE, -42, 42, -8, 26, cell=.2, smooth=False)
    # marble-clad outer wall, floating walnut double vanity, mirror, concealed light
    o0, o1 = S(o_van[0]), S(o_van[1])
    sweep(edge_arc(S(o_part + .02), S(o_shw[1]), field, wall_t + .01), z0, z0 + 2.7, .02, M_MARBLE, M_MARBLE)
    sweep(edge_arc(o0, o1, field, wall_t + .80), z0 + .22, z0 + .82, .55, M_WALNUT, M_WALNUT)
    sweep(edge_arc(o0, o1, field, wall_t + .79), z0 + .82, z0 + .87, .6, M_MARBLE, M_MARBLE)
    sweep(edge_arc(o0, o1, field, wall_t + .85), z0 + .19, z0 + .21, .35, M_COVE, M_COVE)
    sweep(edge_arc(o0 + S(.004), o1 - S(.004), field, wall_t + .03), z0 + 1.1, z0 + 2.1, .015, M_MIRROR, M_MIRROR)
    sweep(edge_arc(o0, o1, field, wall_t + .1), z0 + 2.16, z0 + 2.19, .1, M_COVE, M_COVE)
    for f in (.3, .7):
        o = o0 + (o1 - o0) * f; p = PO(o, r_edge(o, field) - wall_t - .82)
        sphere(p[0], p[1], z0 + .87, .23, M_CERAMIC, sz=.45)
        q = PO(o, r_edge(o, field) - wall_t - .5)
        tube([(q[0], q[1], z0 + .87), (q[0], q[1], z0 + 1.12), ((q[0] + p[0]) / 2, (q[1] + p[1]) / 2, z0 + 1.15)], [.015, .015, .012], M_BRONZE, n=8)
    # walk-in shower in the apse tip: marble bench, low-iron glass screen, bronze rain head
    s0, s1 = S(o_shw[0]), S(o_shw[1])
    sweep(edge_arc(s0, s1, field, wall_t + .25, n=16), z0, z0 + .45, .4, M_MARBLE, M_MARBLE)
    gl = edge_arc(s0, s1, field, wall_t + 2.1, n=16)
    Pg = np.zeros((len(gl), 2, 3)); Pg[:, 0, :2] = gl; Pg[:, 1, :2] = gl; Pg[:, 0, 2] = z0 + .02; Pg[:, 1, 2] = z0 + 2.15
    add_grid(Pg, None, np.zeros((len(gl), 2, 2)), M_GLASS)
    sweep(gl, z0 + 2.13, z0 + 2.17, .03, M_BRONZE, M_BRONZE)
    rh = PO((s0 + s1) / 2, r_edge((s0 + s1) / 2, field) - wall_t - 1.1)
    cylinder(rh[0], rh[1], z0 + 2.38, z0 + 2.42, .2, .2, M_BRONZE, n=24)
    cylinder(rh[0], rh[1], z0 + 2.42, ceil, .012, .012, M_BRONZE, n=6, cap=False)
    # freestanding oval stone tub on the pond glazing, floor-mounted bronze filler
    ot = S(o_tub); tc = PO(ot, r_edge(ot, field, outer=False) + 1.35); a = -math.pi / 2 + ot + math.pi / 2
    e = np.linspace(0, 2 * math.pi, 64)
    ring = np.stack([tc[0] + .92 * np.cos(e) * math.cos(a) - .47 * np.sin(e) * math.sin(a),
                     tc[1] + .92 * np.cos(e) * math.sin(a) + .47 * np.sin(e) * math.cos(a)], -1)
    sweep(ring, z0, z0 + .58, .07, M_CERAMIC, M_CERAMIC, ends=False)
    def f_tub(xy, k=1.):
        dx, dy = xy[..., 0] - tc[0], xy[..., 1] - tc[1]
        u = dx * math.cos(a) + dy * math.sin(a); v = -dx * math.sin(a) + dy * math.cos(a)
        return 1 - np.hypot(u / (.9 * k), v / (.45 * k))
    region_surface(f_tub, lambda x, y: z0 + .1, M_CERAMIC, tc[0] - 1.2, tc[0] + 1.2, tc[1] - 1.2, tc[1] + 1.2, cell=.05, smooth=False)
    region_surface(lambda xy: f_tub(xy, .97), lambda x, y: z0 + .47, M_WATER, tc[0] - 1.2, tc[0] + 1.2, tc[1] - 1.2, tc[1] + 1.2, cell=.05, smooth=False)
    fx, fy = loc(tc[0], tc[1], a, 1.25, 0); hx, hy = loc(tc[0], tc[1], a, .85, 0)
    tube([(fx, fy, z0), (fx, fy, z0 + .95), ((fx + hx) / 2, (fy + hy) / 2, z0 + 1.02), (hx, hy, z0 + .92)], [.03, .03, .022, .02], M_BRONZE, n=8)
    pendant(tc[0], tc[1], z0 + 2.35, .3, ceil)
    # bath partition with a door from the dressing side
    ri, ro = r_edge(S(o_part), field, False), r_edge(S(o_part), field)
    radial_wall(-math.pi / 2 + S(o_part), z0, ri - float(band_inner(-math.pi / 2 + S(o_part))) + .05,
                ro - float(band_outer(-math.pi / 2 + S(o_part))) - wall_t, door=ro - wall_t - ri - 2.2, h=ceil - z0)

mesh.group("Kitchen | joinery, island, dining")
fG_ = lambda xy: f_band(xy, SPAN_G)
K0, K1 = .455, .645
sweep(edge_arc(K0, K1, fG_, .5 + .33), 0, .1, .5, M_BLACK, M_BLACK)                      # recessed plinth
for (o0, o1) in [(K0, .50), (.60, K1)]:                                                     # tall oak pantry walls
    sweep(edge_arc(o0, o1, fG_, .5 + .33, n=10), .1, 2.75, .64, M_OAK_LIGHT, M_OAK_LIGHT)
sweep(edge_arc(.50, .60, fG_, .5 + .33, n=16), .1, .88, .62, M_OAK_LIGHT, M_OAK_LIGHT)     # base run
sweep(edge_arc(.50, .60, fG_, .5 + .34, n=16), .88, .92, .68, M_KITCHEN_STONE, M_KITCHEN_STONE)
sweep(edge_arc(.50, .60, fG_, .5 + .015, n=16), .92, 2.75, .03, M_KITCHEN_STONE, M_KITCHEN_STONE)  # full-height slab splash
hc = PO(.55, r_edge(.55, fG_) - .5 - .34)
rbox(hc[0], hc[1], 2.35, 1.5, .62, 1.0, M_PLASTER, rot=.55, r=.12)                         # sculpted plaster hood
box(hc[0], hc[1], 1.84, 1.3, .45, .02, M_COVE, rot=.55)
box(hc[0], hc[1], .925, .9, .52, .01, M_BLACK, rot=.55)                                     # induction top
sweep(edge_arc(.50, .60, fG_, .5 + .2, n=16), 1.55, 1.58, .3, M_COVE, M_COVE)             # shelf light line
sweep(edge_arc(.50, .535, fG_, .5 + .2, n=8), 1.58, 1.62, .32, M_OAK_LIGHT, M_OAK_LIGHT)   # floating shelves
sweep(edge_arc(.565, .60, fG_, .5 + .2, n=8), 1.58, 1.62, .32, M_OAK_LIGHT, M_OAK_LIGHT)
for k, o in enumerate(np.linspace(.505, .53, 5)):                                           # ceramics on shelf
    p = PO(o, r_edge(o, fG_) - .5 - .2); cylinder(p[0], p[1], 1.62, 1.62 + .12 + .05 * (k % 2), .06, .05, M_CERAMIC, n=12)
R_IS = r_edge(.55, fG_) - 3.6
I0, I1 = .485, .615
sweep(arc(I0, I1, R_IS), 0, .1, .9, M_BLACK, M_BLACK)
sweep(arc(I0, I1, R_IS), .1, .88, 1.0, M_WALNUT, M_WALNUT)
sweep(arc(I0 - .002, I1 + .002, R_IS - .1), .88, .94, 1.3, M_KITCHEN_STONE, M_KITCHEN_STONE)
for o in (I0 - .002, I1 + .002):                                                           # waterfall ends
    p = PO(o, R_IS - .1); box(p[0], p[1], .47, .06, 1.3, .94, M_KITCHEN_STONE, rot=o)
sk = PO(.525, R_IS + .15); box(sk[0], sk[1], .942, .8, .44, .004, M_BLACK, rot=.525)
tp = PO(.525, R_IS + .45); tq = PO(.525, R_IS + .2)
tube([(tp[0], tp[1], .94), (tp[0], tp[1], 1.3), (tq[0], tq[1], 1.34), (tq[0], tq[1], 1.22)], [.018, .018, .015, .014], M_BRONZE, n=8)
for o in np.linspace(.50, .60, 4):                                                          # counter stools, pond side
    p = PO(o, R_IS - 1.05)
    cylinder(p[0], p[1], 0, .02, .22, .22, M_BRONZE, n=18); cylinder(p[0], p[1], .02, .7, .03, .03, M_BRONZE, n=8)
    cylinder(p[0], p[1], .7, .78, .21, .21, M_LINEN, n=20)
    tube([PO(o - .007, R_IS - 1.22).tolist() + [.78], PO(o, R_IS - 1.27).tolist() + [.98], PO(o + .007, R_IS - 1.22).tolist() + [.78]], [.02, .02, .02], M_WALNUT, n=6)
for o in (.51, .55, .59):
    p = PO(o, R_IS); pendant(p[0], p[1], 2.3, .27, FTF - .3)
DC = PO(.55, r_edge(.55, fG_, outer=False) + 3.5); DA = .55 + math.pi / 2                   # dining: long axis radial
region_surface(lambda xy: 1 - np.hypot(((xy[..., 0] - DC[0]) * math.cos(DA) + (xy[..., 1] - DC[1]) * math.sin(DA)) / 1.65,
                                       (-(xy[..., 0] - DC[0]) * math.sin(DA) + (xy[..., 1] - DC[1]) * math.cos(DA)) / .62),
               lambda x, y: .76, M_WALNUT, DC[0] - 2, DC[0] + 2, DC[1] - 2, DC[1] + 2, cell=.05, smooth=False)
for lx in (-.85, .85):
    px, py = loc(DC[0], DC[1], DA, lx, 0); cylinder(px, py, 0, .73, .32, .2, M_WALNUT, n=24)
rbox(DC[0], DC[1], .008, 4.6, 3.3, .016, M_RUG, rot=DA)
for lx in (-1.0, 0., 1.0):
    for s_ in (-1, 1):
        px, py = loc(DC[0], DC[1], DA, lx, s_ * .92); chair(px, py, 0, DA - s_ * math.pi / 2)
for s_ in (-1, 1):
    px, py = loc(DC[0], DC[1], DA, s_ * 2.05, 0); chair(px, py, 0, DA + (math.pi if s_ > 0 else 0))
for (lx, ly, z, r) in [(-.9, .1, 2.35, .24), (-.3, -.15, 2.15, .3), (.35, .12, 2.4, .26), (.95, -.08, 2.2, .22)]:
    px, py = loc(DC[0], DC[1], DA, lx, ly); pendant(px, py, z, r, FTF - .3)
for (o, z) in [(.47, .0), (.63, .0)]:                                                       # olive trees in planters
    p = PO(o, r_edge(o, fG_, outer=False) + 1.0); cylinder(p[0], p[1], 0, .62, .42, .32, M_PLANTER, n=22)

mesh.group("Primary suite | bedroom, dressing room")
fU_ = f_upper
zP = FTF
bed(-.70, 24.6, zP)
sweep(arc(-.605, -.795, 24.85, n=40), zP, 2 * FTF - .1, .2, M_PLASTER, M_PLASTER)            # curved headboard wall
sweep(arc(-.64, -.76, 24.72, n=24), zP + 1.45, zP + 1.47, .06, M_COVE, M_COVE)
sweep(edge_arc(-.575, -.825, fU_, .45 + .32), zP, zP + 2.7, .62, M_OAK_LIGHT, M_OAK_LIGHT)   # wardrobes
sweep(edge_arc(-.575, -.825, fU_, .45 + .66), zP + 2.72, zP + 2.75, .1, M_COVE, M_COVE)
dc = PO(-.70, 27.7); rbox(dc[0], dc[1], zP + .45, 2.4, .9, .9, M_WALNUT, rot=-.70)          # dressing island
rbox(dc[0], dc[1], zP + .92, 2.45, .95, .04, M_MARBLE, rot=-.70)
for o, a_ in [(-.64, 0), (-.755, 0)]:                                                       # reading chairs at the glass
    p = PO(o, r_edge(o, fU_, outer=False) + 1.4); armchair(p[0], p[1], zP, -math.pi / 2 + o + math.pi + (-.5 if o > -.7 else .5))
p = PO(-.70, r_edge(-.70, fU_, outer=False) + 1.25); cylinder(p[0], p[1], zP, zP + .5, .28, .28, M_TRAV_IN, n=24)
for o in (-.67, -.73):
    p = PO(o, 23.6); pendant(p[0], p[1], zP + 2.55, .2, 2 * FTF - .1)

mesh.group("Primary suite | bath")
bath_suite(FTF, fU_, .45, -1, .845, .925, (.875, .965), (.972, 1.012), 2 * FTF - .1)

mesh.group("Guest suite 1 | bedroom and bath (ground, east)")
bed(.78, r_edge(.78, fG_) - .5 - 2.6, 0)
bath_suite(0., fG_, .5, 1, .905, .965, (.925, .99), (.995, 1.022), FTF - .3)

# ---------------------------------------------------------------- landscape
mesh.group("Landscape | terraces and paving")
def f_terrace_ground(xy):
    th, r = polar(xy)
    band = np.minimum(f_band(xy, SPAN_G + .12, -4.8, 0.2), 99)
    ell = f_ell(xy, 3.4)
    return np.maximum(band, ell) * (1) - 0.0 + 0 * r
def f_pond(xy):
    x, y = xy[..., 0], xy[..., 1]
    ang = np.arctan2(y - 24.5, x - 1.0)
    rr = 1 + .12 * np.sin(3 * ang + .7) + .07 * np.sin(5 * ang + 2.1)
    return (1 - np.hypot((x - 1.0) / (19.5 * rr), (y - 24.5) / (8.8 * rr))) * 8
PAVE = lambda xy: np.minimum(f_terrace_ground(xy), -f_ground(xy) + .0)
region_surface(lambda xy: np.minimum(PAVE(xy), -f_pond(xy) - .6), lambda x, y: -.04, M_TRAV, -48, 48, -10, 26, cell=.25, smooth=False)
# arrival court (south) paving + gravel drive
region_surface(lambda xy: np.minimum(-f_ground(xy), 1 - np.hypot(xy[..., 0] / 9, (xy[..., 1] + 9.5) / 6.5)), lambda x, y: -.05, M_TRAV, -12, 12, -17, -2, cell=.25, smooth=False)

WATER_Z = -.42
def terrain_h(x, y):
    """Finished grade around the house, rolling ground beyond, pond basin, distant hills."""
    r = math.hypot(x, y - 8)
    h = -.12
    roll = 2.2 * math.sin(x / 37 + .4) * math.cos(y / 53) + 1.6 * math.sin((x + y) / 71)
    w = min(1, max(0, (r - 55) / 70)); h += roll * w * w * (3 - 2 * w)
    # pond basin: bank slopes from finished grade to the shelf, then deepens
    fp = float(f_pond(np.array([x, y])))
    if fp > -.6:
        if fp <= 0: h = -.12 - .40 * (fp + .6) / .6
        else: h = -.52 - 1.7 * min(1., fp / 3.) ** .7
    # distant hills / Black Mountain-like massif (synthetic, not surveyed)
    if r > 300:
        k = min(1, (r - 300) / 900)
        ang = math.atan2(y - 8, x)
        ridge = (0.55 + .45 * math.sin(ang * 3 + 1.2)) * (0.6 + .4 * math.sin(ang * 7.3 + .3))
        h += k * k * (60 + 380 * ridge) * (1 + .25 * math.sin(r / 260))
    return h

mesh.group("Landscape | terrain, pond basin and hills")
# polar terrain grid centred near the house, graded radial spacing
rs = [0.0]
while rs[-1] < 7000:
    dr = .6 if rs[-1] < 120 else min(220, .6 + (rs[-1] - 120) * .045)
    rs.append(rs[-1] + dr)
rs = np.array(rs); NA = 900
ang = np.linspace(0, 2 * math.pi, NA + 1)
ox, oy = 0., 8.
TP = np.zeros((len(rs), NA + 1, 3)); TUV = np.zeros((len(rs), NA + 1, 2))
for i, r in enumerate(rs):
    xs = ox + r * np.cos(ang); ys = oy + r * np.sin(ang)
    TP[i, :, 0] = xs; TP[i, :, 1] = ys
    TP[i, :, 2] = [terrain_h(x, y) for x, y in zip(xs, ys)]
    TUV[i, :, 0] = xs; TUV[i, :, 1] = ys
# smooth normals from grid
dA = np.gradient(TP, axis=1); dR = np.gradient(TP, axis=0)
TN = np.cross(dR, dA); TN /= np.linalg.norm(TN, axis=-1, keepdims=True) + 1e-9
TN[TN[..., 2] < 0] *= -1
base = len(mesh.P)
mesh.P.extend(map(tuple, TP.reshape(-1, 3))); mesh.N.extend(map(tuple, TN.reshape(-1, 3))); mesh.UV.extend(map(tuple, TUV.reshape(-1, 2)))
nvv = NA + 1
for i in range(len(rs) - 1):
    for j in range(NA):
        a = base + i * nvv + j; b = a + nvv; c = b + 1; d = a + 1
        cx, cy = TP[i, j, 0], TP[i, j, 1]
        r = rs[i]
        if r < 1e-6: continue
        if r < 70 and ground_field(np.array([[cx, cy]]), SPAN_G)[0]: continue  # under house slab
        m = M_POND_BED if (r < 60 and f_pond(np.array([cx, cy])) > -.3) else (M_MOUNT if r > 500 else M_MEADOW)
        mesh.quad(a, d, c, b, m)

mesh.group("Landscape | pond water")
region_surface(lambda xy: f_pond(xy) + .9, lambda x, y: WATER_Z, M_WATER, -25, 27, 10, 40, cell=.4, smooth=False)

mesh.group("Landscape | boulders and waterfall")
def boulder(x, y, z, r, seed, flat=.55):
    g = np.random.default_rng(seed)
    nu, nv = 22, 12
    th = np.linspace(0, 2 * math.pi, nu + 1); ph = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    d = np.stack([np.cos(PH) * np.cos(TH), np.cos(PH) * np.sin(TH), np.sin(PH)], -1)
    k = g.uniform(0, 100, 3)
    disp = 1 + .18 * np.sin(3 * TH + k[0]) * np.cos(2 * PH + k[1]) + .1 * np.sin(5 * TH + k[2] + 3 * PH) + .05 * np.sin(11 * TH + 2 * k[1]) * np.sin(7 * PH + k[0])
    disp = np.minimum(disp, 1.12)  # flattened facets
    disp[:, -1] = disp[:, -1].mean(); disp[:, 0] = disp[:, 0].mean(); disp[-1] = disp[0]
    Pg = np.array([x, y, z]) + d * (r * disp)[..., None] * np.array([1, .85, flat])
    Ng = np.gradient(Pg, axis=0); Nb = np.gradient(Pg, axis=1)
    Nn = np.cross(Ng, Nb); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True) + 1e-9
    if np.mean(np.sum(Nn * d, -1)) < 0: Nn = -Nn
    add_grid(Pg, Nn, np.stack([TH * r, PH * r], -1), M_ROCK)
# pond edge boulders (skip the terrace side directly in front of the glass)
t = np.linspace(0, 2 * math.pi, 70, endpoint=False)
for k, a in enumerate(t):
    rr = 1 + .12 * math.sin(3 * a + .7) + .07 * math.sin(5 * a + 2.1)
    x = 1.0 + 19.5 * rr * math.cos(a); y = 24.5 + 8.8 * rr * math.sin(a)
    if y < 20 and abs(x) < 14: continue
    if y > 28 and -10 < x < 9: continue  # open shallow beach on the north shore
    rad = .45 + .55 * rng.random()
    boulder(x + rng.normal(0, .3), y + rng.normal(0, .3), -.35 + rad * .2, rad, 100 + k)
# waterfall: stacked boulders on the far (north-east) shore with a falling sheet
WF = np.array([12.5, 32.6])
for k, (dx, dy, z, r) in enumerate([(0, 0, .3, 1.6), (-1.6, .4, .1, 1.3), (1.7, .5, .2, 1.4), (-.3, .9, 1.6, 1.2), (.9, 1.1, 2.4, .9), (-1.2, 1.3, 2.2, .8)]):
    boulder(WF[0] + dx, WF[1] + dy, z, r, 300 + k, .8)
# water sheet
pts = np.array([[WF[0] - .6, WF[1] - 1.0], [WF[0] + .6, WF[1] - 1.05]])
for zz0, zz1, yo in [(WATER_Z, 1.9, -1.15)]:
    Pg = np.zeros((2, 8, 3))
    for i in range(8):
        f = i / 7; z = zz1 - (zz1 - zz0) * f; y = WF[1] - .9 - .35 * f * f
        Pg[0, i] = (WF[0] - .55, y, z); Pg[1, i] = (WF[0] + .55, y - .05, z)
    add_grid(Pg, None, np.zeros((2, 8, 2)), M_WATER)
# stepping-stone edge to swim: travertine coping band
mesh.group("Landscape | pond coping")
t = np.linspace(math.radians(195), math.radians(345), 120)
pc = []
for a in t:
    rr = 1 + .12 * math.sin(3 * a + .7) + .07 * math.sin(5 * a + 2.1)
    pc.append((1.0 + 19.5 * rr * math.cos(a) * .955, 24.5 + 8.8 * rr * math.sin(a) * .93))
pc = np.array(pc)
sweep(pc, -.6, -.06, .9, M_TRAV, M_TRAV, M_TRAV)

# ---------------------------------------------------------------- vegetation
def leaf_card(p, size, normal_hint, m, seed):
    g = np.random.default_rng(seed)
    a = g.uniform(0, 2 * math.pi); b = g.uniform(-.6, .9)
    u = np.array([math.cos(a), math.sin(a), 0.]) ; w = np.array([-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    q = [p - u * size / 2 - w * size / 2, p + u * size / 2 - w * size / 2, p + u * size / 2 + w * size / 2, p - u * size / 2 + w * size / 2]
    ids = [mesh.v(tuple(q[k]), tuple(normal_hint), uv) for k, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
    mesh.quad(*ids, m)

def oak_tree(x, y, z, height, seed, m_leaf=M_LEAF_OAK, spread=1.0, leaf_size=.55, density=1.0):
    g = np.random.default_rng(seed)
    tips = []
    def branch(p, d, length, radius, level):
        n = 7
        pts, rad = [p], [radius]
        cur = np.array(p, float); dd = np.array(d, float)
        for i in range(n):
            dd = dd + g.normal(0, .18, 3) + np.array([0, 0, .03 if level > 0 else .0]); dd /= np.linalg.norm(dd)
            cur = cur + dd * length / n
            pts.append(cur.copy()); rad.append(radius * (1 - .55 * (i + 1) / n))
        tube(pts, rad, M_BARK, n=8 if level < 2 else 5)
        end = pts[-1]
        if level >= 3 or radius < .035:
            tips.append(end); return
        kids = 3 if level == 0 else 2 + int(g.random() < .5)
        for k in range(kids):
            t = .45 + .5 * g.random(); i = int(t * n)
            base = pts[i]
            az = g.uniform(0, 2 * math.pi)
            nd = dd * .35 + np.array([math.cos(az), math.sin(az), .35 + .5 * g.random() if level else .55]) * spread
            nd /= np.linalg.norm(nd)
            branch(base, nd, length * (.62 + .15 * g.random()), rad[i] * .62, level + 1)
            if level >= 1: tips.append(base + nd * length * .3)
    trunk_h = height * .32
    branch([x, y, z - .2], [g.normal(0, .08), g.normal(0, .08), 1], trunk_h + 1.0, .28 * height / 9 + .12, 0)
    # leaf clusters around tips
    for k, t in enumerate(tips):
        cnt = int(70 * density)
        cl = np.array(t) + g.normal(0, 1, (cnt, 3)) * np.array([1.4, 1.4, .8]) * height / 10
        for j, p in enumerate(cl):
            nh = p - np.array([x, y, z + height * .7]); nh /= np.linalg.norm(nh) + 1e-9
            leaf_card(p, leaf_size, nh, m_leaf, seed * 10000 + k * 131 + j)

def shrub(x, y, r, m, seed, h=.8):
    g = np.random.default_rng(seed)
    for j in range(int(300 * r)):
        d = g.normal(0, 1, 3); d /= np.linalg.norm(d)
        if d[2] < -.2: d[2] = -d[2] * .3
        p = np.array([x, y, h * .45]) + d * np.array([r, r, h * .55]) * (.65 + .35 * g.random())
        leaf_card(p, .2, d, m, seed * 7919 + j)

def grass_clump(x, y, z, seed, n=26, h=.75, m=M_GRASS):
    g = np.random.default_rng(seed)
    for j in range(n):
        a = g.uniform(0, 2 * math.pi); lean = g.uniform(.1, .6); hh = h * g.uniform(.6, 1.1)
        bx, by = x + g.normal(0, .06), y + g.normal(0, .06)
        dx, dy = math.cos(a), math.sin(a); w = .012
        p0 = (bx - dy * w, by + dx * w, z); p1 = (bx + dy * w, by - dx * w, z)
        pm = (bx + dx * lean * hh * .4, by + dy * lean * hh * .4, z + hh * .6)
        pt = (bx + dx * lean * hh, by + dy * lean * hh, z + hh * .95)
        nrm = (-dy, dx, .3)
        i0 = mesh.v(p0, nrm, (0, 0)); i1 = mesh.v(p1, nrm, (1, 0)); i2 = mesh.v((pm[0] + dy * w * .6, pm[1] - dx * w * .6, pm[2]), nrm, (1, .5))
        i3 = mesh.v((pm[0] - dy * w * .6, pm[1] + dx * w * .6, pm[2]), nrm, (0, .5)); i4 = mesh.v(pt, nrm, (.5, 1))
        mesh.quad(i0, i1, i2, i3, m); mesh.tri(i3, i2, i4, m)

if VEG:
    mesh.group("Landscape | coast live oaks")
    for k, (x, y, h) in enumerate([(-31, 14, 11), (27, 21, 12.5), (-22, 37, 10), (35, 4, 10.5), (-38, -6, 9.5), (20, 44, 11), (-6, 46, 9), (40, 30, 11), (-45, 26, 12)]):
        oak_tree(x, y, terrain_h(x, y), h, 500 + k)
    mesh.group("Landscape | olive trees near terraces")
    # batch 2: the first two batch-1 positions, (-17.5, 13.5) and (16.8, 13.2), lay inside the apse
    # wings (f_ground > 0) and grew through the spa, primary bath and guest bath. Now on the paved
    # pond terraces, 3.0 m tall to clear the +3.2 m cantilever soffit above.
    for k, (x, y, h) in enumerate([(-13.2, 16.4, 3.0), (13.0, 16.2, 3.0), (-9, 17.6, 5.5)]):
        oak_tree(x, y, -.04, h, 900 + k, M_LEAF_OLIVE, spread=1.2, leaf_size=.35 if h > 4 else .3, density=.8)
    mesh.group("Interior | potted olive trees")
    for k, (x, y) in enumerate([(-3.6, 10.2), (5.8, 8.4)]):
        oak_tree(x, y, .65, 2.6, 950 + k, M_LEAF_OLIVE, spread=1.1, leaf_size=.22, density=.6)
    mesh.group("Landscape | shrubs and grasses")
    g = np.random.default_rng(7)
    placed = 0
    while placed < 120:
        x, y = g.uniform(-55, 55), g.uniform(-25, 55)
        xy = np.array([[x, y]])
        if f_ground(xy)[0] > -1 or PAVE(xy)[0] > -.6 or f_pond(xy)[0] > -1.2: continue
        if f_band(xy, SPAN_G + .3, -6, 2)[0] > 0: continue
        shrub(x, y, g.uniform(.6, 1.4), M_LEAF_SHRUB if g.random() < .7 else M_LEAF_OLIVE, 2000 + placed, h=g.uniform(.6, 1.3))
        placed += 1
    placed = 0
    while placed < 1300:
        x, y = g.uniform(-40, 45), g.uniform(-14, 50)
        xy = np.array([[x, y]])
        if f_ground(xy)[0] > -.4 or PAVE(xy)[0] > -.3 or f_pond(xy)[0] > -.4: continue
        grass_clump(x, y, terrain_h(x, y), 5000 + placed, n=40, h=g.uniform(.45, .9))
        placed += 1

# ---------------------------------------------------------------- write
P = np.array(mesh.P, np.float32); N = np.array(mesh.N, np.float32); UV = np.array(mesh.UV, np.float32)
T = np.array(mesh.T, np.int32)
with open(OUT / "scene.bin", "wb") as f:
    f.write(struct.pack("4i", 0x4F414B34, len(P), len(T), len(MATS)))
    f.write(P.tobytes()); f.write(N.tobytes()); f.write(UV.tobytes()); f.write(T.tobytes())
with open(OUT / "mats.txt", "w") as f:
    for m in MATS:
        f.write("%d %d %g %g %g %g %g %g %g %g %g %g %g  # %s\n" % (m["type"], m["tex"], *m["base"], m["rough"], m["metal"], *m["emit"], m["scale"], m["bump"], m["aux"], m["name"]))

# editable OBJ with named groups (vegetation optional)
if "--obj" in sys.argv:
    with open(OUT / "oak_v34.mtl", "w") as f:
        for m in MATS:
            f.write("newmtl m%02d_%s\nKd %g %g %g\nNs %g\nd %g\n\n" % (MATS.index(m), m["name"].replace(" ", "_").replace("|", ""), *m["base"], (1 - m["rough"]) * 900, .25 if m["type"] == 1 else 1))
    with open(OUT / "oak_v34.obj", "w") as f:
        f.write("# Oak Sanctuary V34 organic pilot | metres | Z up | generated by build_oak_v34.py\nmtllib oak_v34.mtl\n")
        f.write("".join("v %.4f %.4f %.4f\n" % tuple(p) for p in P))
        f.write("".join("vt %.4f %.4f\n" % tuple(t) for t in UV))
        gi = 0; groups = mesh.groups + [("end", len(T))]; lastm = -1
        for ti, t in enumerate(T):
            while gi < len(groups) - 1 and ti >= groups[gi][1]:
                f.write("o %s\n" % groups[gi][0].replace(" ", "_")); gi += 1; lastm = -1
            if t[3] != lastm:
                f.write("usemtl m%02d_%s\n" % (t[3], MATS[t[3]]["name"].replace(" ", "_").replace("|", ""))); lastm = t[3]
            f.write("f %d/%d %d/%d %d/%d\n" % (t[0] + 1, t[0] + 1, t[1] + 1, t[1] + 1, t[2] + 1, t[2] + 1))

program = {
    "id": "oak-sanctuary-estate", "revision": "V34-ARCH pilot 0.1", "authority": "concept proposal; synthetic study; no parcel placement",
    "units": "m", "axes": "X east-like, Y north-like, Z up; asset-local",
    "derived_from": "black-mountain-spatial PR #12 fac0ef3 models/oak-sanctuary/build_oak.py (V18) program: 2 storeys, 3.5 m floor-to-floor, 1114.84 m2 enclosed",
    "enclosed_area_m2": {"ground_measured_from_triangles": round(ground_area, 2), "upper_measured_from_triangles": round(upper_area, 2),
                         "total": round(ground_area + upper_area, 2), "target": TARGET_TOTAL, "total_ft2": round((ground_area + upper_area) * 10.7639, 0)},
    "parameters": {"crescent_centre": C.tolist(), "r_inner_m": R_IN, "r_outer_m": R_OUT, "span_ground_deg": round(math.degrees(SPAN_G), 3),
                   "span_upper_deg": round(math.degrees(SPAN_U), 3), "great_room_ellipse_semi_axes_m": [G_A, G_B], "great_room_centre": G_C.tolist(),
                   "vault_spring_m": ELL_SPRING, "vault_crown_m": round(ELL_SPRING + 2.5, 2), "oculus_semi_axes_m": [round(G_A * OC_S, 2), round(G_B * OC_S, 2)],
                   "terrace_cantilever_m": 3.0, "upper_setback_m": 1.5, "pond_water_level_m": WATER_Z},
    "rooms_ground": names_g, "rooms_upper": names_u,
    "not_in_this_revision": ["garage and service court geometry", "detailed bathrooms/kitchen joinery", "structure, MEP, code compliance",
                             "upper-floor interiors beyond beds", "outdoor kitchen and fire pit"],
    "mesh": {"vertices": int(len(P)), "triangles": int(len(T)), "materials": len(MATS)},
    "materials": [m["name"] for m in MATS],
}
(OUT / "program.json").write_text(json.dumps(program, indent=2) + "\n")
print(json.dumps(program["enclosed_area_m2"]), program["mesh"])
