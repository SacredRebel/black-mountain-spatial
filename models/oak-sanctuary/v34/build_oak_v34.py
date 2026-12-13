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
# V35-C additions
M_MIRROR  = mat("Silvered mirror", 0, 0, (.92, .92, .90), .03, 1.)
M_TADELAKT = mat("Tadelakt lime plaster | wet areas", 0, 2, (.78, .70, .60), .45, bump=.3)
M_BATH_STONE = mat("Honed limestone | bath floors and walls", 0, 5, (.84, .78, .68), .4, scale=1.5, bump=.4)
M_TEAK    = mat("Weathered teak | outdoor furniture", 0, 3, (.48, .40, .32), .7, bump=.5)
M_CEDAR   = mat("Thermo-cedar | sauna and decking", 0, 9, (.46, .27, .14), .65, bump=.8)
M_SHADE   = mat("Linen lamp shade", 4, 8, (.92, .86, .74), .9, aux=2.)
M_STEEL   = mat("Brushed stainless | appliances", 0, 0, (.62, .62, .60), .3, 1.)
M_SAGE    = mat("Sage wool textile", 0, 8, (.50, .55, .44), .95, bump=.5)
M_CLAY    = mat("Terracotta clay | wine room and oven", 0, 2, (.56, .34, .22), .85, bump=.6)
M_CANVAS  = mat("Painted canvas | original artwork", 0, 8, (.36, .40, .38), .9)
M_HOTWATER = mat("Hot pool water | stone basin", 2, 0, (1, 1, 1), 0, bump=1.)
M_LEAF_REED = mat("Reeds and rushes | regeneration zone", 4, 0, (.30, .34, .16), .8)
M_LEAF_LAV = mat("Lavender and salvia drifts", 4, 0, (.36, .32, .45), .75, aux=1.)
M_BOULDER_WARM = mat("Sandstone step blocks", 0, 6, (.62, .52, .40), .85, bump=1.)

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

# ---------------------------------------------------------------- named components (V35-C)
# Every OBJ object is a named architectural component. components.json maps each ID to the
# Blender collection, bm_component tag and metric properties read by production/bmtk.
COMPONENTS = []
PLAN = {"walls": {"ground": [], "upper": []}, "doors": {"ground": [], "upper": []}, "labels": {"ground": [], "upper": []}}
def comp(cid, name, collection="Architecture", kind=None, room=None, level=None, **props):
    ids = {c["id"] for c in COMPONENTS}; base, k = cid, 2
    while cid in ids: cid = "%s-%d" % (base, k); k += 1
    slug = "".join(ch if ch.isalnum() else "_" for ch in name).strip("_")
    while "__" in slug: slug = slug.replace("__", "_")
    obj = ("%s_%s" % (cid, slug))[:63]
    mesh.group(obj)
    COMPONENTS.append(dict(id=cid, object=obj, name=name, collection=collection, bm_component=kind, room=room, level=level,
                           props=props, tri_start=len(mesh.T)))
    return cid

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

# V35-C: curved stair hugging the arrival wall east of the entry. 20 risers x 0.175 m, going 0.29 m,
# 1.30 m clear width, inside the upper outer-wall face so the flight never passes under the upper wall.
STAIR_N, STAIR_GOING, STAIR_W = 20, .29, 1.30
STAIR_RISE = FTF / STAIR_N
STAIR_PHI0 = math.radians(7.0)
STAIR_DPHI = STAIR_GOING / (R_OUT - 1.0 - STAIR_W / 2)
STAIR_HEADROOM_K = 7                       # treads from k=7 (top +1.23 m) need the slab opened above
STW = (STAIR_PHI0 + (STAIR_HEADROOM_K - 1) * STAIR_DPHI, STAIR_PHI0 + (STAIR_N - 1) * STAIR_DPHI + .002)
def f_stairwell(xy):
    """Opening in the upper slab above the stair (positive inside), metres."""
    th, r = polar(xy); ph = th + math.pi / 2; ro = band_outer(th)
    return np.minimum(np.minimum((ph - STW[0]) * r, (STW[1] - ph) * r), np.minimum(r - (ro - 1.0 - STAIR_W - .05), (ro - .95) - r))

def upper_field(xy, span_u):
    return (f_band(xy, span_u, UP_IN, UP_OUT) > 0) & (ell_s(xy, UP_GROW) > 1) & (f_stairwell(xy) <= 0)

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
def f_upper(xy): return np.minimum(np.minimum(f_band(xy, SPAN_U, UP_IN, UP_OUT), -f_ell(xy, UP_GROW)), -f_stairwell(xy))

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
comp("FLR-G", "Ground enclosed floor travertine (measured)", "Enclosed floors", "floor", level="ground")
segs_g = region_surface(lambda xy: f_ground(xy), lambda x, y: 0.0, M_TRAV_IN, -42, 42, -8, 18, cell=.2, smooth=False)
ground_area = tri_area_by_material_and_z(start_ground, M_TRAV_IN, -.01, .01)
extrude_segs(segs_g, -.45, 0., M_STONE, f_ground)
region_surface(lambda xy: f_ground(xy), lambda x, y: -.45, M_STONE, -42, 42, -8, 18, cell=.5, down=True, smooth=False)

comp("FLR-U", "Upper enclosed floor oak (measured)", "Enclosed floors", "floor", level="upper")
start_upper = len(mesh.T)
M_UPFLOOR = M_OAK_FLOOR
segs_u = region_surface(lambda xy: f_upper(xy), lambda x, y: FTF, M_UPFLOOR, -42, 42, -8, 18, cell=.2, smooth=False)
upper_area = tri_area_by_material_and_z(start_upper, M_UPFLOOR, FTF - .01, FTF + .01)

# Upper slab = ground-floor ceiling + cantilevered terraces toward the pond
def f_terrace(xy):
    return np.minimum(np.minimum(f_band(xy, SPAN_U + .02, -3.0, UP_OUT), -f_ell(xy, UP_GROW)), -f_stairwell(xy))
comp("SLB-U", "Upper slab terraces and ground ceiling", "Architecture", "slab", level="upper", cantilever_m=3.0)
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
    ent = entry(run) if entry is not None else np.zeros(len(run), bool)
    op |= ent
    for r_ in split_runs(run, ~op): sweep(r_, z0, z1, thick, ma, mb, side=side)
    for r_ in split_runs(run, op & ~ent):
        glazing(r_, z0, z1 - .3)
        sweep(r_, z1 - .3, z1, thick, ma, mb, ends=False, side=side)
    for r_ in split_runs(run, ent):
        entry_portal(r_, z0, z1, thick, ma, mb, side)

ENTRY_DOOR_W, ENTRY_DOOR_H = 2.0, 3.0
def entry_portal(run, z0, z1, thick, ma, mb, side):
    """V35-C: oak pivot door 2.0 x 3.0 m between glazed sidelights, glazed transom, deep stone reveal."""
    door = np.abs(run[:, 0]) < ENTRY_DOOR_W / 2
    for r_ in split_runs(run, ~door): glazing(r_, z0, z1 - .3, mull=.9)
    for r_ in split_runs(run, door):
        glazing(r_, z0 + ENTRY_DOOR_H + .05, z1 - .3, mull=1.0)
        sweep(r_, z0 + ENTRY_DOOR_H, z0 + ENTRY_DOOR_H + .08, .14, M_BRONZE, M_BRONZE)
        a, b = r_[0], r_[-1]; mid = (a + b) / 2; ang = math.atan2(b[1] - a[1], b[0] - a[0])
        # pivot leaf shown open 70 deg, pivot 0.45 m from the west jamb
        pv = a + (b - a) / np.linalg.norm(b - a) * .45; L = ENTRY_DOOR_W - .06
        rot = ang + math.radians(70)
        box(pv[0] + math.cos(rot) * (L / 2 - .45), pv[1] + math.sin(rot) * (L / 2 - .45), z0 + ENTRY_DOOR_H / 2, L, .09, ENTRY_DOOR_H - .02, M_OAK, rot=rot)
        box(pv[0] + math.cos(rot) * (L / 2 - .2), pv[1] + math.sin(rot) * (L / 2 - .2), z0 + 1.1, .9, .14, .04, M_BRONZE, rot=rot)
        box(mid[0], mid[1], z0 + .01, ENTRY_DOOR_W + .3, .9, .02, M_BRONZE, rot=ang)   # bronze threshold plate
    sweep(run, z1 - .3, z1, thick, ma, mb, ends=False, side=side)

comp("BAL-TER", "Upper terrace glass balustrade", "Architecture", "guard", level="upper", height_m=1.1)
for xy, closed in loops(f_terrace):
    sd = band_side(xy, SPAN_U + .02, -3.0, UP_OUT)
    keep = (sd < 0) & (ell_s(xy, UP_GROW) > 1.03)
    for run in runs_of(xy, closed, keep):
        Pg = np.zeros((len(run), 2, 3)); Pg[:, 0, :2] = run; Pg[:, 1, :2] = run; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.08
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF + 1.06, FTF + 1.12, .06, M_BRONZE, M_BRONZE)

def arclen(run): return float(np.linalg.norm(np.diff(run, axis=0), axis=1).sum())
def phi_of(xy): return polar(np.asarray(xy))[0] + math.pi / 2
fG = lambda xy: f_band(xy, SPAN_G)
def entry_fn(run):
    return (np.abs(run[:, 0]) < 2.2) & (run[:, 1] < 0)
for xy, closed in loops(fG):
    sd = band_side(xy, SPAN_G, 0, 0)
    inell = ell_s(xy) < 1.0
    for run in runs_of(xy, closed, (sd < 0) & ~inell):
        side_ = "west" if run[:, 0].mean() < 0 else "east"
        comp("GLZ-G-" + side_[0].upper(), "Pond glazing ground %s wing" % side_, "Architecture", "window", level="ground",
             clear_width_m=round(arclen(run), 2), clear_height_m=round(FTF - .3 - .09, 2), sill_m=0.0, mullion_spacing_m=1.6,
             operable="lift-and-slide panels every second bay (concept)")
        glazing(run, 0.0, FTF - .3)
    for run in runs_of(xy, closed, (sd >= 0) & ~inell):
        comp("WAL-G-ARR", "Arrival stone wall ground with slot windows and entry portal", "Architecture", "wall", level="ground",
             thickness_m=.5, slot_window_m=[1.5, round(FTF - .3 - .09, 2)], slot_spacing_m=7.5,
             entry_door={"clear_width_m": ENTRY_DOOR_W, "clear_height_m": ENTRY_DOOR_H, "type": "oak pivot door, glazed sidelights and transom"})
        stone_wall(run, 0, FTF, .5, fG, entry=entry_fn)

# Upper perimeter. The void edge becomes an interior balcony (glass guard) along the gallery bridge,
# and a full-height plaster wall where it borders private rooms. The stair opening gets its own guard.
VOID_BALCONY_DEG = 17.0
for xy, closed in loops(f_upper):
    sd = band_side(xy, SPAN_U, UP_IN, UP_OUT)
    void = ell_s(xy, UP_GROW) < 1.04
    stw = f_stairwell(xy) > -.2
    balc = void & (np.abs(np.degrees(phi_of(xy))) < VOID_BALCONY_DEG)
    for run in runs_of(xy, closed, (sd < 0) & ~void & ~stw):
        side_ = "west" if run[:, 0].mean() < 0 else "east"
        comp("GLZ-U-" + side_[0].upper(), "Pond glazing upper %s wing" % side_, "Architecture", "window", level="upper",
             clear_width_m=round(arclen(run), 2), clear_height_m=round(FTF - .35 - .09, 2), sill_m=0.0)
        glazing(run, FTF, 2 * FTF - .35)
    for run in runs_of(xy, closed, (sd >= 0) & ~void & ~stw):
        comp("WAL-U-ARR", "Arrival stone wall upper with slot windows", "Architecture", "wall", level="upper", thickness_m=.45, slot_spacing_m=6.0)
        stone_wall(run, FTF, 2 * FTF - .1, .45, f_upper, slot_every=6.0)
    for run in runs_of(xy, closed, void & ~balc & ~stw):
        comp("WAL-U-VOID", "Upper plaster wall to great room void", "Architecture", "wall", level="upper", thickness_m=.3)
        stone_wall(run, FTF, 2 * FTF - .1, .3, f_upper, m_out=M_PLASTER, slots=False)
    for run in runs_of(xy, closed, balc & ~stw):
        comp("BAL-GAL", "Gallery bridge balcony guard over great room", "Architecture", "guard", room="gallery", level="upper", height_m=1.1)
        Pg = np.zeros((len(run), 2, 3)); Pg[:, 0, :2] = run; Pg[:, 1, :2] = run; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.06
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF + 1.04, FTF + 1.1, .08, M_OAK_LIGHT, M_OAK_LIGHT)          # oak handrail
        sweep(run, FTF - .32, FTF + .04, .12, M_PLASTER, M_PLASTER, ends=False)   # slab edge band
    th_, r_ = polar(xy)
    stw_guard = stw & (r_ < band_outer(th_) - 1.15) & (phi_of(xy) < STW[1] - .004)
    for run in runs_of(xy, closed, stw_guard):
        comp("BAL-STW", "Stair opening guard", "Architecture", "guard", room="gallery", level="upper", height_m=1.1)
        Pg = np.zeros((len(run), 2, 3)); Pg[:, 0, :2] = run; Pg[:, 1, :2] = run; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.06
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF + 1.04, FTF + 1.1, .08, M_OAK_LIGHT, M_OAK_LIGHT)

# --- Great room: elliptical glazed drum + vault
comp("GR-GLZ", "Great room curved glazing", "Architecture", "window", room="great-room", level="ground", clear_height_m=6.66, sill_m=0.0)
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
# V35-C gallery junction: where the ellipse lies inside the wings, the former plaster ring wall
# (+3.2 to +6.8 m) is replaced by a glulam colonnade carrying a curved ring beam at the vault spring.
# The upper gallery looks across a 1.2 m light slot into the great room, and the wing roof now
# runs continuously into the vault shell (see wing roof below). No open slot remains.
RING_BEAM = (ELL_SPRING - .42, ELL_SPRING + .04)
comp("GR-COL", "Great room glulam colonnade", "Architecture", "column", room="great-room", level="ground",
     diameter_m=.34, height_m=round(RING_BEAM[0], 2), spacing_m=3.4)
for run in split_runs(pe, ~outside_band):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
    for q in np.linspace(.0, s[-1], max(2, int(s[-1] / 3.4)) + 1):
        i = min(np.searchsorted(s, q), len(run) - 1)
        cylinder(run[i][0], run[i][1], 0, RING_BEAM[0], .17, .15, M_OAK_LIGHT, n=16)
        cylinder(run[i][0], run[i][1], 0, .06, .24, .24, M_BRONZE, n=16)          # bronze shoe
comp("GR-RING", "Great room curved glulam ring beam at vault spring", "Architecture", "beam", room="great-room", level="ground",
     section_m=[.36, round(RING_BEAM[1] - RING_BEAM[0], 2)], top_m=RING_BEAM[1])
for run in split_runs(pe, ~outside_band):
    sweep(run, RING_BEAM[0], RING_BEAM[1], .36, M_OAK_LIGHT, M_OAK_LIGHT)

def vault_z(x, y):
    s = float(ell_s(np.array([x, y])))
    if s <= 1: return ELL_SPRING + 2.0 * (1 - s * s) ** .6
    return ELL_SPRING - .55 * (s - 1) / .3 * (s - 1)   # soffit curling down beyond the glass
OC_S = .30
def f_wingband(xy): return f_band(xy, SPAN_U + .09, -4.2, .8)
def f_shell(xy):
    """Great-room shell extent: to s=1.27 (eave over the drum glazing) where it is free,
    trimmed to the ring beam (s=1) where the wing roof takes over. V35-C junction fix."""
    s = ell_s(xy); k = min(G_A, G_B)
    return np.minimum((1.27 - s) * k, np.maximum((1 - s) * k, -f_wingband(xy)))
def f_ceiling(xy):
    return np.minimum(f_shell(xy), (ell_s(xy) - OC_S) * min(G_A, G_B))
comp("GR-VAULT", "Great room vaulted cedar ceiling", "Architecture", "ceiling", room="great-room", level="ground",
     spring_m=ELL_SPRING, crown_m=round(ELL_SPRING + 2.0, 2))
region_surface(f_ceiling, vault_z, M_SOFFIT, -16, 16, -6.5, 14.5, cell=.18, down=True,
               uv_fn=lambda x, y: (math.atan2((y - G_C[1]) / G_B, (x - G_C[0]) / G_A) * 9.0, float(ell_s(np.array([x, y]))) * 9.0))
ROOF_T = .55
def roof_z(x, y):
    s = float(ell_s(np.array([x, y])))
    th = ROOF_T * min(1, max(.18, (1.27 - s) / .35))
    return vault_z(x, y) + th
comp("GR-ROOF", "Great room sculptural sedum roof shell", "Architecture", "roof", room="great-room")
segs_r = region_surface(f_ceiling, roof_z, M_SEDUM, -16, 16, -6.5, 14.5, cell=.25)
# fascia at outer edge and oculus rim
t = np.linspace(-math.pi, math.pi, 400)
for sv, mm in [(1.27, M_PLASTER_EXT), (OC_S, M_OAK)]:
    pr = G_C + np.stack([np.cos(t) * G_A * sv, np.sin(t) * G_B * sv], -1)
    if sv != OC_S:
        free = f_wingband(pr) < 0
        for run in split_runs(pr, free):
            zb = np.array([vault_z(*p) for p in run]); zt = np.array([roof_z(*p) for p in run])
            sweep(run, zb - .02, zt, .06, mm, mm, ends=False)
        continue
    zb = np.array([vault_z(*p) for p in pr]); zt = np.array([roof_z(*p) for p in pr])
    if sv == OC_S:
        sweep(pr, zb - .25, zt + .2, .12, mm, mm)
        for k in range(0, 400, 25):  # radiating timber ribs around the oculus
            pass
        # skylight glass lens
        cz = zt.max() + .2; ctr = mesh.v((G_C[0], G_C[1], cz + .15))
        ring = [mesh.v((p[0], p[1], cz)) for p in pr]
        for i in range(len(ring) - 1): mesh.tri(ctr, ring[i], ring[i + 1], M_GLASS)
    else:
        sweep(pr, zb - .02, zt, .06, mm, mm, ends=False)
# radiating glulam ribs under the vault
for k in range(28):
    a = 2 * math.pi * k / 28
    ss = np.linspace(OC_S + .02, 1.0, 40)
    path = [(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_, vault_z(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_) - .09) for s_ in ss]
    tube(path, np.full(len(path), .085), M_OAK_LIGHT, n=6)

# --- Wing roofs: flowing thin shell with cedar soffit, cantilevered toward pond
comp("ROOF-WING", "Wing roofs flowing shell with cedar soffit", "Architecture", "roof", overhang_to_pond_m=4.2)
def f_wingroof(xy):
    return np.minimum(f_wingband(xy), (ell_s(xy) - 1) * min(G_A, G_B))
def _smooth(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)
def _wing_blend(x, y):
    """0 on the line where the wing roof meets the vault shell, 1 at 2.6 m from it."""
    xy = np.array([[x, y]]); s = float(ell_s(xy)[0])
    d = (s - 1) * min(G_A, G_B)                       # from the ring-beam contact line
    if s < 1.27: d = min(d, float(f_wingband(xy)[0]))  # from the free eave edge beside it
    return _smooth(d / 2.6)
def wing_roof_bot(x, y):
    w = _wing_blend(x, y); b = _wing_roof_bot0(x, y)
    z = vault_z(x, y) * (1 - w) + b * w
    if float(f_upper(np.array([[x, y]]))[0]) > -.35: z = max(z, 2 * FTF - .05)   # keep above the upper ceiling
    return z
def wing_roof_top(x, y):
    w = _wing_blend(x, y); t_ = _wing_roof_top0(x, y)
    return max(roof_z(x, y) * (1 - w) + t_ * w, wing_roof_bot(x, y) + .1)
def _wing_roof_bot0(x, y):
    th, r = polar(np.array([x, y]))
    ang = abs(float(th) + math.pi / 2)
    base = 2 * FTF + .05 + .35 * math.cos(ang * 2.2)
    rin = float(band_inner(th))
    lift = .55 * max(0., (rin + 1.5 - float(r)) / 5.7) ** 1.6   # edge lifts toward the pond
    return base + lift
def _wing_roof_top0(x, y):
    th, r = polar(np.array([x, y])); rin = float(band_inner(th))
    d = min(max(0., float(r) - (rin - 4.2)), max(0., float(band_outer(th)) + .8 - float(r)))
    return _wing_roof_bot0(x, y) + min(.5, .12 + .18 * d)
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
    mesh.quad(i0, i1, i2, i3, M_BRONZE if ell_s(mid) < 1.3 else M_PLASTER_EXT)
# junction box gutter: bronze channel along the ring-beam line where wing roof meets the vault shell
comp("ROOF-JNC", "Roof junction box gutter and flashing", "Architecture", "flashing", room="gallery")
for run in split_runs(pe, ~outside_band):
    zt = np.array([roof_z(*p) for p in run])
    sweep(run, zt - .06, zt + .03, .32, M_BRONZE, M_BRONZE)
# bulkhead between upper gallery ceiling and the sloping cedar soffit along the void edge
for xy, closed in loops(f_upper):
    void = (ell_s(xy, UP_GROW) < 1.04) & (f_stairwell(xy) < -.2)
    for run in runs_of(xy, closed, void):
        zb = np.array([wing_roof_bot(*p) for p in run])
        sweep(run, 2 * FTF - .12, zb + .02, .12, M_PLASTER, M_PLASTER, ends=False)
comp("CLG-U", "Upper floor plaster ceilings", "Interiors", "ceiling", level="upper", height_m=round(FTF - .1, 2))
# upper wing ceilings (interior plaster) under roof
region_surface(lambda xy: np.minimum(f_upper(xy), 5), lambda x, y: 2 * FTF - .1, M_PLASTER, -42, 42, -8, 18, cell=.5, down=True, smooth=False)
comp("ROOF-POST", "Bronze-clad posts at roof cantilever tips", "Architecture", "column", level="upper", diameter_m=.12)
# slender bronze columns supporting roof cantilever tips
for th in np.linspace(TH_U[0] + .05, TH_U[1] - .05, 16):
    p = C + np.array([math.cos(th), math.sin(th)]) * (float(band_inner(th)) - 3.6)
    # V41: carry the batch-2 guard (3da4ad7) onto this lane: a post only where the roof shell covers it
    if ell_s(p) > 1.32 and f_wingroof(p[None])[0] > .3:
        cylinder(p[0], p[1], FTF, wing_roof_bot(*p), .06, .06, M_BRONZE, n=10, cap=False)

# --- Great room interior
comp("FP-GR", "Great room monumental stacked limestone fireplace", "Interiors", "fireplace", room="great-room", level="ground", opening_m=[1.6, .95], flue_top_m=9.4)
# Monumental curved stone fireplace against the arrival-side (south) inner wall
fp_c = np.array([0., -1.1])
a = np.radians(np.linspace(0, 180, 60))
for (rx, ry, z0, z1) in [(2.4, 1.0, 0, 1.35), (1.75, .78, 1.35, 4.2), (1.25, .55, 4.2, 9.4)]:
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
comp("FURN-GR", "Great room furniture", "Interiors", "furniture", room="great-room", level="ground")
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
# pendants: handwoven shades over the seating area
for (x, y, z, r) in [(-.9, 4.3, 4.6, .55), (1.1, 3.8, 5.2, .7), (.2, 5.8, 4.3, .45)]:
    sphere(x, y, z, r, M_RATTAN, nu=28, nv=16, sz=.85)
    sphere(x, y, z, .09, M_BULB)
    zc = vault_z(x, y)
    cylinder(x, y, z + r * .85, zc, .006, .006, M_BLACK, n=6, cap=False)
# books on console
for k in range(14):
    box(RUG_C[0] - 1.3 + k * .07, RUG_C[1] + 2.75, .83, .05, .22, .15 + .05 * (k % 3), M_BOOKS)

# ================================================================ V35-C interiors
# Polar room frame. phi in degrees (0 = entry axis, + east), d = depth in metres measured from the
# inner face of the arrival (outer) wall toward the pond. Ground clear height 3.20 m, upper 3.40 m.
H_G, H_U = FTF - .3, FTF - .1          # ceiling heights above each finished floor (ground soffit +3.20, upper +6.90)
DOOR_H = 2.40
def th_of(ph): return math.radians(ph) - math.pi / 2
def ro_lvl(ph, lvl): return float(band_outer(th_of(ph))) - (.5 if lvl == "ground" else .95)
def ri_lvl(ph, lvl): return float(band_inner(th_of(ph))) + (0 if lvl == "ground" else UP_IN)
def dmax(ph, lvl): return ro_lvl(ph, lvl) - ri_lvl(ph, lvl)
def PD(ph, d, lvl="ground"):
    t = th_of(ph); r = ro_lvl(ph, lvl) - d
    return C + np.array([math.cos(t), math.sin(t)]) * r
def ang_pond(ph): return th_of(ph) + math.pi          # direction pointing toward the pond
def ang_east(ph): return th_of(ph) + math.pi / 2       # tangent, increasing phi
def Z0(lvl): return 0. if lvl == "ground" else FTF
def ZH(lvl): return H_G if lvl == "ground" else 2 * FTF - .1
def L(p, rot, lx, ly): return np.array([p[0] + lx * math.cos(rot) - ly * math.sin(rot), p[1] + lx * math.sin(rot) + ly * math.cos(rot)])
def inside_lvl(xy, lvl):
    xy = np.atleast_2d(xy)
    if lvl == "ground": return (f_ground(xy) > .12) & (ell_s(xy) > 1.015)
    return f_upper(xy) > .12

def _wall_runs(pts, lvl, doors_at):
    keep = inside_lvl(pts, lvl)
    sacc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    gap = np.zeros(len(pts), bool)
    for (s0, w) in doors_at: gap |= np.abs(sacc - s0) < w / 2
    return keep, gap, sacc

def partition(pts, lvl, doors_at=(), thick=.14, m=M_PLASTER, m_b=None, label=None, door_info=None, door_ids=None):
    """Interior wall along polyline pts, clipped to the level's floor. doors_at: [(arc position m, clear width)]."""
    pts = np.asarray(pts); z0, z1 = Z0(lvl), ZH(lvl)
    keep, gap, sacc = _wall_runs(pts, lvl, doors_at)
    m_b = m if m_b is None else m_b
    for run in split_runs(pts, keep & ~gap):
        sweep(run, z0, z1, thick, m, m_b); PLAN["walls"][lvl].append(run.tolist())
    for k, (s0, w) in enumerate(doors_at):
        msk = keep & (np.abs(sacc - s0) <= w / 2 + .05)
        for run in split_runs(pts, msk):
            sweep(run, z0 + DOOR_H, z1, thick, m, m_b, ends=False)
            a, b = run[0], run[-1]; ang = math.atan2(b[1] - a[1], b[0] - a[0]); Lw = float(np.linalg.norm(b - a))
            # oak leaf shown open 90 degrees, hinged at the first jamb; each door is its own tagged component
            host = COMPONENTS[-1]
            info = door_info[k] if door_info else None
            comp(door_ids[k] if door_ids else "DOOR-%s" % ("G" if lvl == "ground" else "U"), "Oak door %s" % (info or ""), host["collection"], "door", room=host["room"], level=lvl,
                 clear_width_m=round(w, 2), clear_height_m=DOOR_H, sill_m=0.0, leaf="solid oak, 45 mm, concealed hinges", between=info)
            rot = ang + math.pi / 2
            p = a + (b - a) / (Lw + 1e-9) * .03
            box(p[0] + math.cos(rot) * (Lw - .06) / 2, p[1] + math.sin(rot) * (Lw - .06) / 2, z0 + DOOR_H / 2, Lw - .06, .045, DOOR_H - .02, M_OAK, rot=rot)
            for q in (a, b): box(q[0], q[1], z0 + DOOR_H / 2, .05, thick + .02, DOOR_H, M_OAK_LIGHT, rot=ang)   # jambs
            PLAN["doors"][lvl].append({"id": COMPONENTS[-1]["id"], "at": ((a + b) / 2).round(3).tolist(), "clear_width_m": round(w, 2), "clear_height_m": DOOR_H,
                                       "between": door_info[k] if door_info else None,
                                       # V42: unit plan normal through the opening (walk direction), for crossing checks and runtime anchors
                                       "normal": [round(-math.sin(ang), 4), round(math.cos(ang), 4)]})
            comp(host["id"] + "-c", host["name"] + " (cont.)", host["collection"], host["bm_component"], room=host["room"], level=host["level"])

def arc_pts(lvl, d, ph0, ph1, step=.2):
    L_ = abs(math.radians(ph1 - ph0)) * (ro_lvl((ph0 + ph1) / 2, lvl) - d)
    n = max(4, int(L_ / step)); return np.array([PD(ph, d, lvl) for ph in np.linspace(ph0, ph1, n)])
def radial_pts(lvl, ph, d0, d1=None, step=.2):
    d1 = dmax(ph, lvl) - .02 if d1 is None else d1
    n = max(4, int(abs(d1 - d0) / step)); return np.array([PD(ph, d, lvl) for d in np.linspace(d0, d1, n)])
def arc_wall(lvl, d, ph0, ph1, doors=(), **kw):
    """doors: [(phi_centre, clear width)]"""
    pts = arc_pts(lvl, d, ph0, ph1); r = ro_lvl((ph0 + ph1) / 2, lvl) - d
    da = [(abs(math.radians(phc - ph0)) * r, w) for phc, w in doors]
    partition(pts, lvl, da, door_info=[kw.pop("between", None)] * len(doors) if doors else None, **kw)
def radial_wall2(lvl, ph, d0, d1=None, doors=(), **kw):
    """doors: [(d_centre, clear width)]"""
    pts = radial_pts(lvl, ph, d0, d1)
    partition(pts, lvl, [(dc - d0, w) for dc, w in doors], door_info=[kw.pop("between", None)] * len(doors) if doors else None, **kw)

def polar_patch(lvl, ph0, ph1, d0, d1, z, m, step=.25):
    d1 = min(d1, min(dmax(ph0, lvl), dmax(ph1, lvl)) - .02)
    nphi = max(2, int(abs(math.radians(ph1 - ph0)) * ro_lvl(ph0, lvl) / step)); nd = max(2, int((d1 - d0) / step))
    Pg = np.zeros((nphi, nd, 3)); UVg = np.zeros((nphi, nd, 2))
    for i, ph in enumerate(np.linspace(ph0, ph1, nphi)):
        for j, d in enumerate(np.linspace(d0, d1, nd)):
            p = PD(ph, d, lvl); Pg[i, j] = (p[0], p[1], z); UVg[i, j] = p
    Ng = np.zeros_like(Pg); Ng[..., 2] = 1
    add_grid(Pg, Ng, UVg, m, flip=(ph1 > ph0))

ROOM_DEFS = []
def room(rid, name, lvl, ph0, ph1, d0, d1, label_at=None, use=""):
    ROOM_DEFS.append(dict(id=rid, name=name, level=lvl, phi=[ph0, ph1], d=[d0, d1], use=use))
    if label_at is None: label_at = PD((ph0 + ph1) / 2, (d0 + min(d1, dmax((ph0 + ph1) / 2, lvl))) / 2, lvl)
    PLAN["labels"][lvl].append((name, list(map(float, label_at))))

def face_to(p, q): return math.atan2(q[1] - p[1], q[0] - p[0])
FURN_WARN = []
def _chk(p, z, what):
    if z < -.01: return                     # terraces: outside the enclosed floor by design
    lvl = "ground" if z < 1.5 else "upper"
    xy = np.atleast_2d(p)
    ok = (f_ground(xy)[0] > .05) if lvl == "ground" else (f_upper(xy)[0] > .05)
    if not ok: FURN_WARN.append((what, lvl, [round(float(p[0]), 2), round(float(p[1]), 2)]))

# ---------------------------------------------------------------- furniture library (metric)
def lamp(p, z, shade_r=.2, shade_h=.28, stem=.45, base_m=M_CERAMIC):
    cylinder(p[0], p[1], z, z + .03, .1, .1, M_BRONZE, n=16)
    cylinder(p[0], p[1], z + .03, z + stem, .07, .03, base_m, n=16)
    cylinder(p[0], p[1], z + stem, z + stem + shade_h, shade_r, shade_r * .85, M_SHADE, n=24, cap=False)
    sphere(p[0], p[1], z + stem + shade_h * .45, .04, M_BULB, nu=8, nv=6)
def floor_lamp(p, z):
    cylinder(p[0], p[1], z, z + .03, .16, .16, M_BRONZE, n=16)
    cylinder(p[0], p[1], z + .03, z + 1.45, .015, .015, M_BRONZE, n=8, cap=False)
    cylinder(p[0], p[1], z + 1.45, z + 1.8, .24, .2, M_SHADE, n=24, cap=False)
    sphere(p[0], p[1], z + 1.6, .05, M_BULB, nu=8, nv=6)
def pendant(p, zc, z, r=.35, m=M_RATTAN):
    sphere(p[0], p[1], z, r, m, nu=24, nv=14, sz=.8); sphere(p[0], p[1], z, .06, M_BULB, nu=8, nv=6)
    cylinder(p[0], p[1], z + r * .8, zc, .005, .005, M_BLACK, n=6, cap=False)
def rug(p, rot, w, d, z, m=M_RUG):
    rbox(p[0], p[1], z + .008, w, d, .016, m, rot=rot)
def chair(p, face, z, m_seat=M_LINEN, m_frame=M_OAK):
    _chk(p, z, 'chair')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, 0), z + .45, .48, .48, .07, m_seat, rot=rot)
    rbox(*L(p, rot, 0, -.22), z + .72, .46, .05, .42, m_frame, rot=rot)
    for lx, ly in [(-.2, -.2), (.2, -.2), (-.2, .2), (.2, .2)]:
        q = L(p, rot, lx, ly); cylinder(q[0], q[1], z, z + .42, .018, .018, m_frame, n=8, cap=False)
def stool(p, z, h=.66):
    cylinder(p[0], p[1], z, z + h - .05, .02, .02, M_BRONZE, n=8, cap=False)
    cylinder(p[0], p[1], z + .25, z + .27, .18, .18, M_BRONZE, n=16)
    rbox(p[0], p[1], z + h - .03, .4, .4, .07, M_LINEN, rot=0)
def lounge_chair(p, face, z, m=M_LINEN_W):
    _chk(p, z, 'lounge_chair')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, .02), z + .3, .82, .82, .2, m, rot=rot)
    rbox(*L(p, rot, 0, -.34), z + .62, .82, .2, .55, m, rot=rot)
    for sx in (-.36, .36): rbox(*L(p, rot, sx, 0), z + .45, .14, .8, .34, m, rot=rot)
    rbox(*L(p, rot, 0, 0), z + .09, .78, .78, .18, M_OAK, rot=rot)
def sofa(p, face, z, length=2.6, m=M_LINEN_W):
    _chk(p, z, 'sofa')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, 0), z + .22, length, 1.0, .3, m, rot=rot)
    rbox(*L(p, rot, 0, -.38), z + .58, length, .26, .5, m, rot=rot)
    n = max(2, int(length / .85))
    for k in range(n):
        lx = -length / 2 + length * (k + .5) / n
        rbox(*L(p, rot, lx, .08), z + .44, length / n - .04, .78, .16, m, rot=rot)
    for sx in (-length / 2 + .1, length / 2 - .1): rbox(*L(p, rot, sx, 0), z + .5, .2, .96, .3, m, rot=rot)
def table(p, rot, w, d, h, z, top=M_OAK, legs=M_OAK, round_=False):
    if round_:
        cylinder(p[0], p[1], z + h - .04, z + h, w / 2, w / 2, top, n=40); cylinder(p[0], p[1], z, z + h - .04, .09, .14, legs, n=16)
        return
    rbox(p[0], p[1], z + h - .025, w, d, .05, top, rot=rot)
    for sx in (-1, 1):
        q = L(p, rot, sx * (w / 2 - .35), 0); rbox(q[0], q[1], z + (h - .05) / 2, .1, d * .7, h - .05, legs, rot=rot)
def bed(p, face, z, w=1.93, l=2.03, m_cover=M_LINEN_W, throw=M_SAGE):
    """King bed; p = centre; face = direction the foot points."""
    _chk(p, z, 'bed')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, 0), z + .16, w + .2, l + .15, .3, M_OAK, rot=rot)
    rbox(*L(p, rot, 0, .02), z + .43, w, l, .26, m_cover, rot=rot)
    rbox(*L(p, rot, 0, .55), z + .58, w + .08, .65, .06, throw, rot=rot)
    for sx in (-.45, .45): rbox(*L(p, rot, sx, -.78), z + .64, .72, .42, .14, M_LINEN_W, rot=rot)
    rbox(*L(p, rot, 0, -(l / 2 + .13)), z + .62, w + .55, .12, 1.25, M_LINEN, rot=rot)        # upholstered headboard
    for sx in (-1, 1):
        q = L(p, rot, sx * (w / 2 + .45), -(l / 2 - .25)); rbox(q[0], q[1], z + .25, .55, .45, .5, M_OAK, rot=rot)
        lamp(q, z + .5)
    rbox(*L(p, rot, 0, l / 2 + .45), z + .23, w - .1, .45, .46, M_LINEN, rot=rot)               # foot bench
def wardrobe(pts, z, h=2.6, depth=.62):
    sweep(pts, z, z + h, depth, M_OAK_LIGHT, M_OAK_LIGHT)
def vanity(p, face, z, length=1.8, basins=2):
    _chk(p, z, 'vanity')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, 0), z + .62, length, .55, .36, M_OAK, rot=rot)
    rbox(*L(p, rot, 0, .01), z + .825, length + .04, .57, .05, M_BATH_STONE, rot=rot)
    for k in range(basins):
        lx = -length / 2 + length * (k + .5) / basins; q = L(p, rot, lx, .05)
        sphere(q[0], q[1], z + .9, .22, M_CERAMIC, nu=24, nv=8, sx=1, sy=.8, sz=.36)
        t_ = L(p, rot, lx, -.2); cylinder(t_[0], t_[1], z + .85, z + 1.12, .012, .012, M_BRONZE, n=8)
        m_ = L(p, rot, lx, -.26); rbox(m_[0], m_[1], z + 1.65, min(.9, length / basins - .15), .03, 1.0, M_MIRROR, rot=rot)
def wc(p, face, z):
    _chk(p, z, 'wc')
    rot = face - math.pi / 2
    rbox(*L(p, rot, 0, -.05), z + 1.0, .6, .12, 1.15, M_BATH_STONE, rot=rot)        # concealed cistern panel
    rbox(*L(p, rot, 0, .2), z + .38, .38, .55, .3, M_CERAMIC, rot=rot)
def shower(p, rot, w, d, z, screen_side=1):
    _chk(p, z, 'shower')
    rbox(p[0], p[1], z + .012, w, d, .024, M_BATH_STONE, rot=rot)
    q = L(p, rot, 0, screen_side * d / 2); box(q[0], q[1], z + 1.05, w * .65, .01, 2.0, M_GLASS, rot=rot)
    h_ = L(p, rot, 0, -screen_side * (d / 2 - .35)); cylinder(h_[0], h_[1], z + 2.18, z + 2.2, .15, .15, M_BRONZE, n=20)
def bathtub(p, face, z, l=1.8, w=.85):
    _chk(p, z, 'bathtub')
    rot = face - math.pi / 2
    rbox(p[0], p[1], z + .29, w, l, .58, M_CERAMIC, rot=rot)
    rbox(p[0], p[1], z + .5, w - .14, l - .16, .02, M_WATER, rot=rot)
    t_ = L(p, rot, 0, -(l / 2 + .25)); cylinder(t_[0], t_[1], z, z + .95, .02, .02, M_BRONZE, n=8)
def bookshelf(pts, z, h=2.7, depth=.38, books=True):
    sweep(pts, z, z + h, depth, M_OAK, M_OAK)
    if not books: return
    g = np.random.default_rng(len(pts))
    tg = np.gradient(pts, axis=0); sacc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for lvl_z in np.arange(z + .35, z + h - .3, .38):
        s0 = .1
        while s0 < sacc[-1] - .2:
            wdt = g.uniform(.35, .9); i = min(np.searchsorted(sacc, s0 + wdt / 2), len(pts) - 1)
            ang = math.atan2(tg[i][1], tg[i][0])
            box(pts[i][0], pts[i][1], lvl_z + .13, wdt, depth + .04, g.uniform(.22, .3), M_BOOKS if g.random() < .8 else M_CERAMIC, rot=ang)
            s0 += wdt + g.uniform(.05, .3)
def art(p, face, z, w=1.2, h=.9, m=M_CANVAS):
    rot = face - math.pi / 2; rbox(p[0], p[1], z, w, .04, h, m, rot=rot)

# ---------------------------------------------------------------- GROUND FLOOR
G = "ground"
# Entry hall, powder room and coat store west of the entry; stair east of it.
comp("INT-G-ENTRY", "Entry hall powder room and coat store", "Interiors", "partition", room="entry", level=G)
room("G-ENTRY", "Entry hall and gallery", G, -20, 20, 0, 4.5, label_at=PD(-3.5, 2.6, G), use="arrival, circulation, art")
arc_wall(G, 2.55, -9.4, -17.0, doors=[(-11.0, .8), (-14.6, .85)], between="entry hall / coat store, powder room")
radial_wall2(G, -9.4, 0, 2.55); radial_wall2(G, -12.6, 0, 2.55); radial_wall2(G, -17.0, 0, 2.55)
room("G-COAT", "Coat store", G, -9.4, -12.6, 0, 2.5, use="coats, boots"); room("G-PWD", "Powder room", G, -12.6, -17.0, 0, 2.5, use="WC and basin")
polar_patch(G, -12.7, -16.9, .02, 2.5, .006, M_BATH_STONE)
wc(PD(-16.3, 1.3, G), ang_east(-16.3), 0)
vanity(PD(-13.6, .45, G), ang_pond(-13.6), 0, length=1.1, basins=1)
wardrobe(arc_pts(G, .35, -9.7, -12.3), 0, h=2.6, depth=.6)
# entry hall: stone bench in the chimney back, console, art and an olive in a planter
art(PD(-6.7, .06, G), ang_pond(-6.7), 1.75, w=1.4, h=1.0)
rbox(*PD(-6.7, .3, G), .42, 1.7, .42, .84, M_TRAV_IN, rot=ang_east(-6.7))
for k, ph in enumerate([-7.0, 5.5]):
    p = PD(ph, 3.4, G); cylinder(p[0], p[1], 0, .62, .42, .32, M_PLANTER, n=22)

# Stair: 20 risers x 0.175 m, 19 treads x 0.29 m going, 1.30 m wide, cantilevered from the arrival wall.
comp("STAIR-1", "Cantilevered oak stair along the arrival wall", "Architecture", "stair", room="entry", level=G,
     risers=STAIR_N, riser_m=round(STAIR_RISE, 4), tread_m=STAIR_GOING, width_m=STAIR_W, rise_m=FTF,
     run_m=round((STAIR_N - 1) * STAIR_GOING, 2), blondel_2r_plus_t_m=round(2 * STAIR_RISE + STAIR_GOING, 3), headroom_min_m=2.05)
for k in range(STAIR_N - 1):
    ph0 = math.degrees(STAIR_PHI0 + k * STAIR_DPHI); ph1 = math.degrees(STAIR_PHI0 + (k + 1) * STAIR_DPHI)
    z = STAIR_RISE * (k + 1); phm = (ph0 + ph1) / 2
    p = PD(phm, .5 + STAIR_W / 2, G)
    box(p[0], p[1], z - .035, STAIR_W, STAIR_GOING + .03, .07, M_OAK_LIGHT, rot=ang_pond(phm))
    # hidden steel cantilever bracket into the wall
    q = PD(phm, .5 + .2, G); box(q[0], q[1], z - .12, .4, .2, .1, M_BLACK, rot=ang_pond(phm))
# inner guard: glass with oak handrail, following the pitch
sp = np.array([STAIR_PHI0 + t_ * (STAIR_N - 1) * STAIR_DPHI for t_ in np.linspace(0, 1, 48)])
gp = np.array([PD(math.degrees(a), .5 + STAIR_W + .03, G) for a in sp]); gz = np.linspace(STAIR_RISE, FTF, 48)
Pg = np.zeros((48, 2, 3)); Pg[:, 0, :2] = gp; Pg[:, 1, :2] = gp; Pg[:, 0, 2] = gz - .1; Pg[:, 1, 2] = gz + .95
add_grid(Pg, None, np.zeros((48, 2, 2)), M_GLASS)
sweep(gp, gz + .93, gz + 1.0, .07, M_OAK_LIGHT, M_OAK_LIGHT)
PLAN["labels"][G].append(("UP 20R", list(map(float, PD(12.0, 1.15, G)))))
PLAN["walls"][G].append(np.array([PD(math.degrees(a), .5 + STAIR_W, G) for a in sp]).tolist())

# ---- West wing: library and creative studio
comp("INT-G-LIB", "Library and creative studio", "Interiors", "room", room="library", level=G)
room("G-LIB", "Library and creative studio", G, -23.5, -37.5, 2.55, 99, use="reading, study, studio table")
arc_wall(G, 2.55, -21.5, -37.5, doors=[(-25.0, 1.6)], between="gallery / library")
bookshelf(arc_pts(G, 2.85, -26.2, -37.0), 0)
bookshelf(radial_pts(G, -23.6, 3.4, 7.8), 0, h=2.3, depth=.42)
p = PD(-31.0, 9.8, G); table(p, ang_east(-31.0), 2.4, 1.0, .74, 0)
chair(PD(-29.6, 9.0, G), ang_pond(-29.6), 0); chair(PD(-32.4, 9.0, G), ang_pond(-32.4), 0)
lamp(PD(-30.0, 9.8, G), .74, shade_r=.15)
rug(PD(-30.5, 5.8, G), ang_east(-30.5), 3.4, 2.6, 0)
lounge_chair(PD(-28.4, 5.4, G), ang_pond(-28.4) + .6, 0, M_SAGE); lounge_chair(PD(-33.2, 5.4, G), ang_pond(-33.2) - .6, 0, M_SAGE)
cylinder(*PD(-30.8, 5.9, G), 0, .42, .38, .38, M_TRAV_IN, n=32)
floor_lamp(PD(-27.2, 4.4, G), 0)
art(PD(-37.3, 5.6, G), ang_east(-37.3), 1.5, w=1.6, h=1.1)

# ---- West wing: wellness sanctuary (steam, sauna, shower, cold plunge, treatment, lounge)
comp("INT-G-WEL", "Wellness sanctuary", "Interiors", "room", room="wellness", level=G)
radial_wall2(G, -37.5, 0, doors=[(1.25, 1.0)], between="gallery / wellness")
room("G-WEL", "Wellness lounge and cold plunge", G, -37.5, -52.0, 3.1, 99, use="cold plunge, daybeds, pond terrace access")
arc_wall(G, 3.1, -40.0, -52.0, doors=[(-42.5, .8), (-47.6, .8)], between="wellness lounge / steam, sauna")
radial_wall2(G, -40.0, 0, 3.1); radial_wall2(G, -45.0, 0, 3.1); radial_wall2(G, -50.3, 0, 3.1)
room("G-STEAM", "Steam room", G, -40.0, -45.0, 0, 3.1, use="tadelakt steam room"); room("G-SAUNA", "Cedar sauna", G, -45.0, -50.3, 0, 3.1, use="two-tier sauna")
radial_wall2(G, -52.0, 0, doors=[(5.2, .9)], between="wellness lounge / treatment")
room("G-TREAT", "Treatment room and spa shower", G, -52.0, -60.0, 0, 99, use="massage, spa shower")
# steam: tadelakt lining and curved bench
polar_patch(G, -40.1, -44.9, .02, 3.0, .006, M_TADELAKT)
sweep(arc_pts(G, .35, -40.3, -44.7), 0, .48, .5, M_TADELAKT, M_TADELAKT)
# sauna: cedar lining, two benches and stove
polar_patch(G, -45.1, -50.2, .02, 3.0, .006, M_CEDAR)
sweep(arc_pts(G, .3, -45.3, -50.0), 0, .45, .55, M_CEDAR, M_CEDAR); sweep(arc_pts(G, .3, -45.3, -50.0), .45, .95, .35, M_CEDAR, M_CEDAR)
q = PD(-49.7, 2.45, G); rbox(q[0], q[1], .4, .5, .45, .8, M_BLACK, rot=ang_pond(-49.7))   # V42: stove in the far corner, out of the door path (DOOR-G-6)
for k in range(9): sphere(q[0] + (k % 3 - 1) * .12, q[1] + (k // 3 - 1) * .1, .86, .07, M_ROCK, nu=8, nv=6)
# cold plunge: raised limestone basin, 2.2 x 3.6 m, water 1.2 m deep (basin below floor not modelled)
pp = PD(-44.5, 7.6, G); rot = ang_east(-44.5)
comp("POOL-PLUNGE", "Indoor cold plunge basin", "Interiors", "pool", room="wellness", level=G, size_m=[3.6, 2.2], water_depth_m=1.2)
rbox(pp[0], pp[1], .22, 3.6, 2.2, .44, M_BATH_STONE, rot=rot); rbox(pp[0], pp[1], .45, 3.3, 1.9, .02, M_WATER, rot=rot)
for st in (-1, 1): q = L(pp, rot, st * 2.0, 0); rbox(q[0], q[1], .11, .4, 1.2, .22, M_BATH_STONE, rot=rot)
comp("INT-G-WEL2", "Wellness furniture", "Interiors", "furniture", room="wellness", level=G)
for ph in (-39.6, -49.4): rbox(*PD(ph, 9.6, G), .3, .9, 2.0, .36, M_LINEN_W, rot=ang_pond(ph)); rbox(*PD(ph, 9.6, G), .08, .8, 1.9, .16, M_TEAK, rot=ang_pond(ph))
shower(PD(-39.3, 4.6, G), ang_east(-39.3), 1.2, 1.5, 0)
# treatment
p = PD(-55.5, 6.6, G); rbox(p[0], p[1], .72, .75, 1.95, .14, M_LINEN_W, rot=ang_east(-55.5)); rbox(p[0], p[1], .33, .6, 1.7, .65, M_OAK, rot=ang_east(-55.5))
vanity(PD(-52.6, 3.0, G), ang_east(-52.6) + math.pi, 0, length=1.2, basins=1)
shower(PD(-54.6, 9.6, G), ang_east(-54.6), 1.4, 1.6, 0)

# ---- East wing: dining, kitchen, wine room, scullery
comp("INT-G-KIT", "Kitchen dining wine room and scullery", "Interiors", "room", room="kitchen", level=G)
room("G-DIN", "Dining", G, 21.0, 29.5, 5.45, 99, use="dining for 10, open to great room")
room("G-KIT", "Kitchen", G, 29.5, 42.0, 5.45, 99, use="cooking, island, breakfast bar")
room("G-WINE", "Wine room", G, 22.0, 27.0, 2.55, 5.4, use="glass-fronted wine store, 12-14 C")
room("G-SCUL", "Scullery, pantry and laundry", G, 27.0, 42.0, 0, 5.4, use="prep, storage, laundry, service door")
# V41: the wine room had no opening at all (enclosure check; Codex R8 found the same).
# Door from the ground gallery, centred on the room; racks move to the radial walls.
arc_wall(G, 2.55, 18.5, 27.0, doors=[(24.5, .9)], between="gallery / wine room",
         door_ids=["DOOR-G-WINE"])                     # explicit id keeps DOOR-G-8..12 stable
arc_wall(G, 5.45, 27.0, 42.0, doors=[(28.4, .9)], between="kitchen / scullery")
radial_wall2(G, 27.0, 2.55, 5.45)
radial_wall2(G, 42.0, 0, doors=[(1.25, 1.0)], between="gallery / guest suite 1")
radial_wall2(G, 22.0, 2.55, 5.45)
# wine room: glass front on the dining side, clay racks
gl = arc_pts(G, 5.45, 22.0, 27.0)
Pg = np.zeros((len(gl), 2, 3)); Pg[:, 0, :2] = gl; Pg[:, 1, :2] = gl; Pg[:, 1, 2] = H_G; add_grid(Pg, None, np.zeros((len(gl), 2, 2)), M_GLASS)
PLAN["walls"][G].append(gl.tolist())
sweep(arc_pts(G, 4.9, 22.3, 26.7), 0, 2.5, .36, M_CLAY, M_CLAY)          # display rack seen through the dining glass
for ph in (22.45, 26.55):                                              # side racks clear of the door swing
    sweep(radial_pts(G, ph, 3.55, 4.6), 0, 2.5, .3, M_CLAY, M_CLAY)
# gallery-side wall of scullery with door to gallery
arc_wall(G, 2.55, 27.0, 42.0, doors=[(39.5, .9)], between="gallery / scullery")
polar_patch(G, 27.1, 41.9, 2.6, 5.4, .006, M_BATH_STONE)
for d in (2.9,): wardrobe(arc_pts(G, d, 27.4, 36.5), 0, h=2.4, depth=.6)
# V42: the scullery counter started in front of the kitchen door (DOOR-G-8, blocked in Codex's
# V42-B crossing probes); it now starts 0.85 m past the door edge and keeps its east end.
_rc = ro_lvl(32.0, G) - 4.85
_a0 = 28.4 + math.degrees((.45 + .85) / _rc); _a1 = 32.0 + math.degrees(2.0 / _rc)
rbox(*PD((_a0 + _a1) / 2, 4.85, G), .46, math.radians(_a1 - _a0) * _rc, .62, .92, M_OAK, rot=ang_east((_a0 + _a1) / 2))
rbox(*PD(39.0, 4.85, G), .46, 2.6, .62, .92, M_STEEL, rot=ang_east(39.0))     # laundry machines (panelled)
# kitchen: back run on the d = 5.45 wall, tall units at both ends, plaster hood over the range
comp("JOIN-KIT", "Kitchen joinery island and appliances", "Interiors", "joinery", room="kitchen", level=G,
     counter_height_m=.92, island_m=[4.4, 1.2], back_run_m=round(math.radians(41.6 - 29.8) * (ro_lvl(35.7, G) - 5.8), 2))
back = arc_pts(G, 5.8, 32.6, 39.0)
sweep(back, 0, .88, .66, M_OAK, M_OAK); sweep(back, .88, .92, .7, M_KITCHEN_STONE, M_KITCHEN_STONE)
sweep(arc_pts(G, 5.68, 32.6, 39.0), .92, 1.6, .05, M_KITCHEN_STONE, M_KITCHEN_STONE)      # stone splashback
for a0, a1 in ((29.8, 32.6), (39.0, 41.7)):
    sweep(arc_pts(G, 5.8, a0, a1), 0, 2.6, .66, M_OAK, M_OAK)
hp = PD(35.8, 5.95, G); rbox(hp[0], hp[1], .93, .9, .55, .015, M_BLACK, rot=ang_east(35.8))
rbox(hp[0], hp[1], 2.55, 1.2, .62, 1.3, M_PLASTER, rot=ang_east(35.8))
ip = PD(35.8, 8.85, G); rot = ang_east(35.8)
rbox(ip[0], ip[1], .44, 4.4, 1.2, .88, M_OAK, rot=rot); rbox(ip[0], ip[1], .905, 4.5, 1.25, .05, M_KITCHEN_STONE, rot=rot)
for sx in (-1, 1): q = L(ip, rot, sx * 2.24, 0); rbox(q[0], q[1], .45, .05, 1.25, .9, M_KITCHEN_STONE, rot=rot)   # waterfall ends
q = L(ip, rot, -.9, -.2); rbox(q[0], q[1], .9, .75, .42, .02, M_STEEL, rot=rot)
q = L(ip, rot, -.9, -.48); cylinder(q[0], q[1], .93, 1.25, .014, .014, M_BRONZE, n=8)
for k in range(4): stool(L(ip, rot, -1.5 + k, .95), 0)
for k in range(3): pendant(L(ip, rot, -1.4 + 1.4 * k, 0), H_G, 2.05, r=.24, m=M_SHADE)
# dining: 3.2 x 1.15 m table for 10, chairs, pendant, sideboard on the wine-room glass
dp = PD(26.8, 9.4, G); rot = ang_pond(26.8)
table(dp, rot, 3.2, 1.15, .75, 0)
for k in range(4):
    for sy in (-1, 1): chair(L(dp, rot, -1.2 + .8 * k, sy * .82), rot + (math.pi / 2 if sy < 0 else -math.pi / 2), 0)
for sx in (-1, 1): chair(L(dp, rot, sx * 1.95, 0), rot + (math.pi if sx > 0 else 0), 0)
pendant(L(dp, rot, -.7, 0), H_G, 2.1, r=.42); pendant(L(dp, rot, .7, 0), H_G, 2.1, r=.42)
rug(dp, rot, 4.6, 3.2, 0, M_RUG)

# ---- East wing: guest suite 1 (ground, step-free)
comp("INT-G-GS1", "Guest suite 1 ground floor", "Interiors", "room", room="guest-suite-1", level=G)
room("G-GS1", "Guest suite 1 (step-free)", G, 42.0, 60.0, 3.7, 99, use="bedroom, sitting")
room("G-GS1B", "Guest suite 1 bath", G, 46.0, 53.0, 0, 3.7, use="shower, WC, vanity")
room("G-GS1V", "Guest suite 1 vestibule and wardrobe", G, 42.0, 46.0, 0, 3.7, use="arrival, wardrobe")
arc_wall(G, 3.7, 42.0, 53.0, doors=[(44.0, 1.0)], between="suite vestibule / bedroom")
radial_wall2(G, 46.0, 0, 3.7, doors=[(1.9, .9)], between="vestibule / bath")
radial_wall2(G, 53.0, 0, 3.7)
polar_patch(G, 46.1, 52.9, .02, 3.65, .006, M_BATH_STONE)
vanity(PD(49.5, 3.4, G), th_of(49.5), 0, length=1.6, basins=2)
shower(PD(51.6, 1.1, G), ang_east(51.6), 1.4, 1.8, 0)
wc(PD(47.0, .35, G), ang_pond(47.0), 0)
wardrobe(arc_pts(G, .35, 43.0, 45.7), 0)
bed(PD(49.5, 5.3, G), ang_pond(49.5), 0)                     # V42: bedside table cleared DOOR-G-11's approach
lounge_chair(PD(53.5, 9.0, G), ang_pond(53.5) + 1.2, 0, M_SAGE)
rug(PD(49.5, 6.2, G), ang_east(49.5), 3.6, 2.8, 0)

# ---------------------------------------------------------------- UPPER FLOOR
U = "upper"; zU = FTF
comp("INT-U-GAL", "Upper gallery bridge and corridor", "Interiors", "partition", room="gallery", level=U)
room("U-GAL", "Gallery bridge and corridor", U, -26.0, 45.0, 0, 1.9, label_at=PD(-6.0, 1.0, U), use="circulation, gallery overlooking great room")
art(PD(-4.0, .05, U), ang_pond(-4.0), zU + 1.6, w=2.2, h=1.3); art(PD(4.6, .05, U), ang_pond(4.6), zU + 1.6, w=1.2, h=1.5)
rbox(*PD(-11.5, .35, U), zU + .23, 2.6, .5, .46, M_OAK, rot=ang_east(-11.5))     # window bench under the slot
# ---- Primary suite (west)
comp("INT-U-PRI", "Primary suite bedroom dressing room and bath", "Interiors", "room", room="primary-suite", level=U)
radial_wall2(U, -26.0, 0, doors=[(.95, 1.0)], between="gallery / primary suite")
room("U-PRI", "Primary bedroom and sitting", U, -26.0, -40.0, 3.5, 99, use="bed, sitting by fire, desk, terrace access")
room("U-PRIV", "Primary vestibule", U, -26.0, -29.0, 0, 3.5, use="arrival")
room("U-DRS", "Primary dressing room", U, -29.0, -40.0, 0, 3.5, use="wardrobes, island")
room("U-PRIB", "Primary bath", U, -40.0, -50.0, 0, 99, use="freestanding tub at the pond glass, twin vanity, walk-in shower, WC")
room("U-PRIM", "Primary morning room", U, -50.0, -60.0, 0, 99, use="private lounge and study in the west apse")
arc_wall(U, 3.5, -26.0, -40.0, doors=[(-27.6, 1.2)], between="vestibule / bedroom")
radial_wall2(U, -29.0, 0, 3.5, doors=[(1.75, .9)], between="vestibule / dressing")
radial_wall2(U, -40.0, 0, doors=[(5.6, 1.0)], between="bedroom / bath")
radial_wall2(U, -50.0, 0, doors=[(6.6, 1.0)], between="bath / morning room")
for d0 in (.4,): wardrobe(arc_pts(U, d0, -29.4, -39.6), zU)
wardrobe(arc_pts(U, 3.1, -30.4, -39.6), zU, h=2.2, depth=.5)
rbox(*PD(-34.5, 1.75, U), zU + .45, 1.8, .7, .9, M_OAK_LIGHT, rot=ang_east(-34.5))
bed(PD(-33.5, 4.85, U), ang_pond(-33.5), zU)
rug(PD(-33.5, 5.6, U), ang_east(-33.5), 4.0, 3.2, zU)
# sitting by the fire: curved plaster fireplace on the east wall of the bedroom
fpu = PD(-26.35, 7.2, U); rot = ang_east(-26.35) + math.pi           # faces west into the room
comp("FP-PRI", "Primary bedroom plaster fireplace", "Interiors", "fireplace", room="primary-suite", level=U, opening_m=[1.2, .6])
rbox(fpu[0], fpu[1], zU + 1.7, 2.0, .55, 3.4, M_PLASTER, rot=rot)
q = L(fpu, rot, 0, .28); rbox(q[0], q[1], zU + .65, 1.2, .1, .6, M_FIREBOX, rot=rot); rbox(q[0], q[1], zU + .5, .9, .06, .14, M_FIRE, rot=rot)
q = L(fpu, rot, 0, .6); rbox(q[0], q[1], zU + .12, 2.4, .7, .24, M_FIRESTONE, rot=rot)
comp("FURN-U-PRI", "Primary suite furniture and bath fittings", "Interiors", "furniture", room="primary-suite", level=U)
sofa(PD(-30.6, 7.4, U), ang_east(-30.6), zU, length=2.2, m=M_LINEN)
lounge_chair(PD(-28.0, 9.7, U), face_to(PD(-28.0, 9.7, U), fpu), zU, M_SAGE)
cylinder(*PD(-28.8, 8.0, U), zU, zU + .4, .36, .36, M_TRAV_IN, n=32)
table(PD(-39.3, 10.2, U), ang_pond(-39.3), 1.5, .7, .74, zU); chair(PD(-38.2, 10.2, U), ang_east(-38.2) + math.pi, zU)
# primary bath: tub facing the pond, twin vanity, walk-in shower, enclosed WC, limestone throughout
polar_patch(U, -40.1, -49.9, .02, 99, zU + .006, M_BATH_STONE)
bathtub(PD(-45.5, 10.3, U), ang_east(-45.5), zU)
vanity(PD(-40.75, 8.1, U), ang_east(-40.75) + math.pi, zU, length=2.4, basins=2)
arc_wall(U, 3.0, -40.0, -50.0, doors=[(-42.0, .8), (-44.6, .9)], between="bath / WC, walk-in shower")
radial_wall2(U, -43.5, 0, 3.0)
shower(PD(-47.0, 1.45, U), ang_east(-47.0), 2.4, 2.4, zU)
wc(PD(-41.8, .35, U), ang_pond(-41.8), zU)
rbox(*PD(-48.8, 5.0, U), zU + .23, 1.6, .5, .46, M_TEAK, rot=ang_pond(-48.8))
# morning room: reading chairs at the glass, writing desk, oak shelving on the arrival wall
comp("INT-U-MOR", "Primary morning room", "Interiors", "room", room="primary-suite", level=U)
lounge_chair(PD(-53.0, 8.6, U), ang_pond(-53.0) + .5, zU, M_SAGE); lounge_chair(PD(-56.0, 7.2, U), ang_pond(-56.0) - .3, zU, M_SAGE)
cylinder(*PD(-54.6, 8.4, U), zU, zU + .45, .3, .3, M_TRAV_IN, n=28)
table(PD(-52.0, 4.2, U), ang_east(-52.0), 1.6, .75, .74, zU); chair(PD(-52.0, 3.5, U), ang_pond(-52.0), zU)
bookshelf(arc_pts(U, .35, -50.6, -54.0), zU, h=2.4, depth=.35)
rug(PD(-54.0, 7.0, U), ang_east(-54.0), 3.0, 2.4, zU)
# ---- Media lounge and guest suites 2-3 (east)
comp("INT-U-EAST", "Media lounge and guest suites 2 and 3", "Interiors", "room", room="guest-suites", level=U)
# V42: media door moved 0.25 deg east and to 0.90 m so the media wall clears it (DOOR-U-8 needed an alternate approach in V42-B)
arc_wall(U, 1.9, 20.0, 45.0, doors=[(31.85, .9), (41.5, .9)], between="corridor / media, guest suite 2")
radial_wall2(U, 33.0, 1.9)
radial_wall2(U, 45.0, 0, doors=[(.95, .9)], between="corridor / guest suite 3")
room("U-MED", "Media lounge", U, 25.5, 33.0, 1.9, 99, use="film, family lounge, bar")
room("U-GS2", "Guest suite 2", U, 33.0, 45.0, 4.9, 99, use="bedroom with terrace")
room("U-GS2B", "Guest suite 2 bath", U, 33.0, 39.0, 1.9, 4.9, use="shower, WC, vanity")
room("U-GS3", "Guest suite 3", U, 45.0, 60.0, 3.5, 99, use="bedroom, sitting")
room("U-GS3B", "Guest suite 3 bath", U, 48.0, 55.0, 0, 3.5, use="shower, WC, vanity")
# media
MEDIA_PH = 27.8                      # V42: media wall recentred and the console shortened to 2.0 m, clear of the door
sofa(PD(MEDIA_PH, 6.6, U), th_of(MEDIA_PH), zU, length=3.2, m=M_SAGE)
rbox(*PD(MEDIA_PH, 1.99, U), zU + 1.45, 2.0, .05, 1.13, M_BLACK, rot=ang_east(MEDIA_PH))
rbox(*PD(MEDIA_PH, 2.2, U), zU + .25, 2.0, .45, .5, M_OAK, rot=ang_east(MEDIA_PH))
rug(PD(MEDIA_PH, 4.8, U), ang_east(MEDIA_PH), 3.6, 3.0, zU)
lounge_chair(PD(30.6, 4.9, U), face_to(PD(30.6, 4.9, U), PD(MEDIA_PH, 2.0, U)), zU, M_LINEN)
# guest suite 2
arc_wall(U, 4.9, 33.0, 39.0)
radial_wall2(U, 39.0, 1.9, 4.9, doors=[(3.4, .85)], between="suite 2 entry / bath")
polar_patch(U, 33.1, 38.9, 1.95, 4.85, zU + .006, M_BATH_STONE)
vanity(PD(36.0, 4.6, U), th_of(36.0), zU, length=1.4, basins=1)
shower(PD(34.5, 2.9, U), ang_east(34.5), 1.2, 1.5, zU)
wc(PD(37.8, 2.25, U), ang_pond(37.8), zU)
bed(PD(41.0, 6.6, U), ang_pond(41.0), zU)
wardrobe(radial_pts(U, 44.6, 2.1, 4.6), zU)
table(PD(35.0, 8.0, U), ang_pond(35.0), 1.3, .6, .74, zU); chair(PD(35.0, 7.4, U), ang_pond(35.0), zU)
# guest suite 3
arc_wall(U, 3.5, 45.0, 55.0, doors=[(46.6, 1.0)], between="suite 3 vestibule / bedroom")
radial_wall2(U, 48.0, 0, 3.5, doors=[(1.75, .85)], between="suite 3 vestibule / bath")
radial_wall2(U, 55.0, 0, 3.5)
polar_patch(U, 48.1, 54.9, .02, 3.45, zU + .006, M_BATH_STONE)
vanity(PD(51.5, 3.2, U), th_of(51.5), zU, length=1.6, basins=2)
shower(PD(53.6, 1.2, U), ang_east(53.6), 1.4, 1.8, zU)
wc(PD(49.0, .35, U), ang_pond(49.0), zU)
bed(PD(51.5, 5.0, U), ang_pond(51.5), zU)                    # V42: bedside table cleared DOOR-U-12's approach
lounge_chair(PD(55.5, 8.4, U), ang_pond(55.5) + 1.1, zU, M_SAGE)
wardrobe(arc_pts(U, .35, 45.6, 47.7), zU)

# ---------------------------------------------------------------- landscape
comp("LND-PAVE", "Terraces and arrival court travertine paving", "Landscape", "paving")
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

comp("LND-TERRAIN", "Terrain pond basin and synthetic hills", "Landscape", "terrain", surveyed=False)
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

comp("POOL-POND", "Natural swimming pond water", "Landscape", "pool", room="pond", size_m=[39.0, 17.6], water_level_m=WATER_Z, swim_zone_depth_m=1.8)
region_surface(lambda xy: f_pond(xy) + .9, lambda x, y: WATER_Z, M_WATER, -25, 27, 10, 40, cell=.4, smooth=False)

comp("LND-BOULDER", "Pond-edge boulders and waterfall", "Landscape", "rockwork", room="pond")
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
comp("LND-COPING", "Pond coping travertine band", "Landscape", "paving", room="pond")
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
    comp("VEG-OAK", "Coast live oaks (Quercus agrifolia)", "Landscape", "tree", species="Quercus agrifolia")
    for k, (x, y, h) in enumerate([(-31, 14, 11), (27, 21, 12.5), (-22, 37, 10), (35, 4, 10.5), (-38, -6, 9.5), (20, 44, 11), (-6, 46, 9), (40, 30, 11), (-45, 26, 12),
                                   (-19, -16, 10), (17, -15, 11.5), (-52, 8, 10.5), (52, 14, 9.5)]):
        oak_tree(x, y, terrain_h(x, y), h, 500 + k)
    comp("VEG-OLIVE", "Olive trees near terraces (Olea europaea, fruitless)", "Landscape", "tree", species="Olea europaea")
    # V35-C: the two wing olives were inside the apse rooms; now set 3 m out from the pond glazing
    olive_xy = [tuple(C + np.array([math.cos(math.radians(ph) - math.pi / 2), math.sin(math.radians(ph) - math.pi / 2)]) * (float(band_inner(math.radians(ph) - math.pi / 2)) - 3.0))
                for ph in (-52.0, 49.0)] + [(-9, 17.6)]
    for k, (x, y) in enumerate(olive_xy):
        oak_tree(x, y, -.04, 5.5, 900 + k, M_LEAF_OLIVE, spread=1.2, leaf_size=.35, density=.8)
    comp("VEG-POT", "Potted olive trees indoors", "Interiors", "planting")
    for k, (x, y) in enumerate([(-3.6, 10.2), (5.8, 8.4)]):
        oak_tree(x, y, .65, 2.6, 950 + k, M_LEAF_OLIVE, spread=1.1, leaf_size=.22, density=.6)
    comp("VEG-SHRUB", "Manzanita sage shrubs and deer grass", "Landscape", "planting",
         species=["Arctostaphylos spp.", "Salvia leucophylla", "Muhlenbergia rigens"])
    g = np.random.default_rng(7)
    placed = 0
    while placed < 190:
        x, y = g.uniform(-55, 55), g.uniform(-25, 55)
        xy = np.array([[x, y]])
        if f_ground(xy)[0] > -1 or PAVE(xy)[0] > -.6 or f_pond(xy)[0] > -1.2: continue
        if f_band(xy, SPAN_G + .3, -6, 2)[0] > 0: continue
        shrub(x, y, g.uniform(.6, 1.4), M_LEAF_SHRUB if g.random() < .7 else M_LEAF_OLIVE, 2000 + placed, h=g.uniform(.6, 1.3))
        placed += 1
    placed = 0
    while placed < 1700:
        x, y = g.uniform(-40, 45), g.uniform(-14, 50)
        xy = np.array([[x, y]])
        if f_ground(xy)[0] > -.4 or PAVE(xy)[0] > -.3 or f_pond(xy)[0] > -.4: continue
        grass_clump(x, y, terrain_h(x, y), 5000 + placed, n=40, h=g.uniform(.45, .9))
        placed += 1

    comp("VEG-LAV", "Lavender and salvia drifts at terrace edges", "Landscape", "planting", species=["Lavandula x intermedia", "Salvia clevelandii"])
    placed = 0
    while placed < 90:
        x, y = g.uniform(-30, 30), g.uniform(-2, 22)
        xy = np.array([[x, y]])
        if not (-1.8 < PAVE(xy)[0] < -.35) or f_ground(xy)[0] > -1 or f_pond(xy)[0] > -1.0: continue
        shrub(x, y, g.uniform(.35, .6), M_LEAF_LAV, 3000 + placed, h=g.uniform(.4, .65))
        placed += 1

# ================================================================ V35-C outdoor living and natural pools
def Pr(ph, r): t = th_of(ph); return C + np.array([math.cos(t), math.sin(t)]) * r
ZT = -.04   # terrace finished level
comp("OUT-SWIMDECK", "Swim deck and sandstone entry steps", "Landscape", "deck", room="pond", size_m=[6.0, 3.0])
sd_c = np.array([-6.5, 16.9]); sd_rot = math.radians(8)
rbox(sd_c[0], sd_c[1], ZT - .06, 6.0, 3.0, .12, M_CEDAR, rot=sd_rot)
for k in range(3):
    q = L(sd_c, sd_rot, -1.2, 1.75 + .42 * k); rbox(q[0], q[1], ZT - .25 - .17 * k, 1.8, .42, .32, M_BOULDER_WARM, rot=sd_rot)
for k, lx in enumerate((-1.7, 1.2)):
    q = L(sd_c, sd_rot, lx, -.2); f_ = sd_rot + math.pi / 2
    rbox(q[0], q[1], ZT + .2, .7, 1.95, .22, M_TEAK, rot=sd_rot); rbox(q[0], q[1], ZT + .36, .66, 1.85, .1, M_LINEN_W, rot=sd_rot)
    r_ = L(q, sd_rot, 0, -.75); rbox(r_[0], r_[1], ZT + .5, .64, .4, .28, M_LINEN_W, rot=sd_rot)
comp("OUT-REGEN", "Pond regeneration zone reeds and submerged stone weir", "Landscape", "planting", room="pond",
     note="east lobe planted shelf, about one third of the water area, separated from the swim zone by a submerged weir")
t_ = np.linspace(math.radians(-70), math.radians(70), 60)
weir = np.stack([9.0 + 1.5 * np.sin(t_ * 1.3), 24.5 + 8.0 * np.sin(t_)], -1)
sweep(weir, WATER_Z - .5, WATER_Z - .06, .45, M_ROCK, M_ROCK)
g_ = np.random.default_rng(35)
placed = 0
while placed < 240 and VEG:
    x, y = g_.uniform(9.5, 21.5), g_.uniform(16.5, 33)
    fp = float(f_pond(np.array([x, y])))
    if not (.15 < fp < 2.6) or x < 9.0 + 1.5 * math.sin(1.3 * math.asin(max(-1, min(1, (y - 24.5) / 8.0)))) + .6: continue
    grass_clump(x, y, WATER_Z - .05, 9000 + placed, n=18, h=g_.uniform(.9, 1.7), m=M_LEAF_REED); placed += 1
# lily pads on the planted shelf
for k in range(70):
    x, y = g_.uniform(10.5, 19.5), g_.uniform(18, 31)
    if not (.6 < float(f_pond(np.array([x, y]))) < 3.5): continue
    cylinder(x, y, WATER_Z + .005, WATER_Z + .012, g_.uniform(.12, .22), g_.uniform(.12, .22), M_LEAF_OLIVE, n=12)
comp("OUT-BEACH", "North shore gravel beach", "Landscape", "paving", room="pond")
region_surface(lambda xy: np.minimum(np.minimum(f_pond(xy) + 1.4, .4 - f_pond(xy)), np.minimum(xy[..., 1] - 29.5, 9.5 - np.abs(xy[..., 0] + .5))),
               lambda x, y: WATER_Z + .02 + .25 * max(0., -float(f_pond(np.array([x, y])))), M_GRAVEL, -12, 10, 28, 36, cell=.3, smooth=False)

comp("POOL-HOT", "Wellness terrace hot pool, round stone basin", "Landscape", "pool", room="wellness", diameter_m=3.2, water_depth_m=.95)
hp_ = Pr(-47.0, float(band_inner(th_of(-47.0))) - 2.6)
cylinder(hp_[0], hp_[1], ZT, ZT + .45, 1.75, 1.75, M_BATH_STONE, n=56)
cylinder(hp_[0], hp_[1], ZT + .37, ZT + .38, 1.5, 1.5, M_HOTWATER, n=56)
for k in range(4):
    a = math.radians(20 + 9 * k); boulder(hp_[0] + 2.3 * math.cos(a), hp_[1] + 2.3 * math.sin(a), ZT + .1, .5 + .1 * k, 700 + k, .6)

comp("OUT-FIRE", "Fire-pit lounge with curved stone bench", "Landscape", "fireplace", room="terrace-west", bench_radius_m=2.4)
fc = Pr(-31.0, float(band_inner(th_of(-31.0))) - 3.3)
cylinder(fc[0], fc[1], ZT, ZT + .38, .7, .66, M_FIRESTONE, n=40); cylinder(fc[0], fc[1], ZT + .38, ZT + .4, .5, .5, M_FIREBOX, n=32)
for k in range(5): sphere(fc[0] + .18 * math.cos(k * 1.3), fc[1] + .18 * math.sin(k * 1.3), ZT + .45, .09, M_FIRE, nu=8, nv=6, sz=1.6)
a_ = np.radians(np.linspace(150, 330, 50)) + math.radians(-31)
bp = np.stack([fc[0] + np.cos(a_) * 2.4, fc[1] + np.sin(a_) * 2.4], -1)
sweep(bp, ZT, ZT + .44, .55, M_FIRESTONE, M_FIRESTONE); sweep(bp, ZT + .44, ZT + .54, .5, M_LINEN, M_LINEN)
bpb = np.stack([fc[0] + np.cos(a_) * 2.72, fc[1] + np.sin(a_) * 2.72], -1); sweep(bpb, ZT, ZT + .82, .14, M_FIRESTONE, M_FIRESTONE)
for k, a in enumerate((math.radians(20), math.radians(60))):
    q = fc + np.array([math.cos(a - .5), math.sin(a - .5)]) * 2.2
    lounge_chair(q, face_to(q, fc), ZT, M_TEAK)

comp("OUT-KITCHEN", "Outdoor kitchen, wood-fired oven and pergola dining", "Landscape", "outdoor-kitchen", room="terrace-east",
     counter_m=[3.4, .75], pergola_m=[5.2, 3.8], clear_height_m=2.7)
pc_ = Pr(34.0, float(band_inner(th_of(34.0))) - 3.2); prot = ang_east(34.0)
for sx in (-1, 1):
    for sy in (-1, 1):
        q = L(pc_, prot, sx * 2.6, sy * 1.9); box(q[0], q[1], ZT + 1.4, .16, .16, 2.8, M_OAK_LIGHT, rot=prot)
for sy in (-1, 1): q = L(pc_, prot, 0, sy * 1.9); box(q[0], q[1], ZT + 2.9, 5.6, .14, .26, M_OAK_LIGHT, rot=prot)
for k in range(15): q = L(pc_, prot, -2.6 + k * .37, 0); box(q[0], q[1], ZT + 3.08, .07, 4.2, .1, M_OAK_LIGHT, rot=prot)
table(pc_, prot, 2.6, 1.0, .75, ZT, top=M_TEAK, legs=M_TEAK)
for k in range(3):
    for sy in (-1, 1): chair(L(pc_, prot, -.9 + .9 * k, sy * .78), prot + (math.pi / 2 if sy < 0 else -math.pi / 2), ZT, M_LINEN, M_TEAK)
ok_ = Pr(40.5, float(band_inner(th_of(40.5))) - 1.2); orot = ang_pond(40.5)
q = L(ok_, orot, 1.7, 0); rbox(q[0], q[1], ZT + .45, 3.4, .75, .9, M_FIRESTONE, rot=orot)
rbox(q[0], q[1], ZT + .93, 3.45, .8, .06, M_KITCHEN_STONE, rot=orot)
q2 = L(ok_, orot, 1.2, 0); rbox(q2[0], q2[1], ZT + .99, .8, .5, .06, M_STEEL, rot=orot)
q3 = L(ok_, orot, 3.9, 0); cylinder(q3[0], q3[1], ZT, ZT + .9, .7, .7, M_FIRESTONE, n=32)
sphere(q3[0], q3[1], ZT + .9, .66, M_CLAY, nu=28, nv=10, sz=.85); cylinder(q3[0], q3[1], ZT + 1.3, ZT + 1.9, .1, .08, M_BLACK, n=12)

comp("OUT-ARRIVAL", "Arrival court planters and bench", "Landscape", "planting", room="arrival")
for sx in (-1, 1):
    cylinder(sx * 3.4, -7.0, -.05, .7, .55, .45, M_PLANTER, n=24)
rbox(-6.5, -8.2, .2, 2.4, .5, .45, M_TRAV, rot=math.radians(-6))


# ---------------------------------------------------------------- V35-C room areas, components, specifications
def room_areas(step=.05):
    xs = np.arange(-40, 40, step) + step / 2; ys = np.arange(-9, 20, step) + step / 2
    X, Y = np.meshgrid(xs, ys, indexing="ij"); XY = np.stack([X, Y], -1)
    th, r = polar(XY); ph = np.degrees(th + math.pi / 2)
    out = []
    for lvl, floor in (("ground", f_ground(XY) > 0), ("upper", f_upper(XY) > 0)):
        d = band_outer(th) - (.5 if lvl == "ground" else .95) - r
        claimed = np.zeros(X.shape, bool)
        if lvl == "ground":
            gr = floor & (ell_s(XY) <= 1); claimed |= gr
            out.append({"id": "G-GREAT", "name": "Great room (double height, vaulted)", "level": lvl, "area_m2": round(float(gr.sum()) * step * step, 1), "use": "living, fireplace, gathering"})
        defs = [r_ for r_ in ROOM_DEFS if r_["level"] == lvl]
        defs.sort(key=lambda r_: abs(r_["phi"][1] - r_["phi"][0]) * (min(r_["d"][1], 14) - r_["d"][0]))
        for r_ in defs:
            a0, a1 = sorted(r_["phi"])
            m = floor & ~claimed & (ph >= a0) & (ph <= a1) & (d >= r_["d"][0]) & (d <= r_["d"][1])
            claimed |= m
            out.append({"id": r_["id"], "name": r_["name"], "level": lvl, "area_m2": round(float(m.sum()) * step * step, 1), "use": r_["use"]})
        rest = floor & ~claimed
        out.append({"id": "%s-CIRC" % lvl[0].upper(), "name": "Circulation, light slot and walls (unassigned)", "level": lvl,
                    "area_m2": round(float(rest.sum()) * step * step, 1), "use": "circulation"})
    return out
ROOM_AREAS = room_areas()

MAT_SPEC = {
    "Coursed warm limestone masonry": "Coursed sawn-bed limestone, warm buff, 300-450 mm courses, split/tooled face, NHL 3.5 lime mortar, 20-30 mm recessed joints",
    "Natural lime plaster": "Three-coat natural hydraulic lime plaster, hand-trowelled, mineral limewash in warm white",
    "Exterior lime render | warm white": "Breathable lime render on insulated substrate, warm white mineral finish",
    "Wide-plank white oak floor": "Engineered European white oak, 240-300 mm planks, natural oil, rift-and-quarter",
    "Cedar soffit slats": "Western red cedar slats 40 x 20 mm at 60 mm centres on acoustic backing, clear oil",
    "Smoked oak joinery": "Fumed oak veneer joinery with solid edges, matte oil",
    "Natural oak joinery": "White oak solid and veneer, natural matte lacquer",
    "Honed travertine paving": "Unfilled honed travertine, 600 x 900 mm, 30 mm, slip-rated exterior",
    "Honed travertine interior": "Filled honed travertine, 600 x 900 mm, 20 mm, on underfloor heating",
    "Dark bronze": "Patinated bronze-clad aluminium frames and trims, dark bronze finish",
    "Low-iron architectural glass": "Low-iron triple glazing, curved where shown, solar control low-e, IOR 1.52",
    "Natural swimming pond water": "Biologically filtered pond water, no chlorine, regeneration zone about one third of water area",
    "Living sedum roof": "Extensive green roof, sedum and native succulent mat, 100-150 mm substrate",
    "Stacked limestone fireplace": "Dry-stacked limestone strips on structural masonry core, hand-dressed",
    "Quartzite counters": "Honed white quartzite, 40 mm mitred edges, waterfall island ends",
    "Silvered mirror": "Copper-free silvered mirror, 6 mm, bronze trim",
    "Tadelakt lime plaster | wet areas": "Tadelakt lime plaster polished with olive soap, steam-rated substrate",
    "Honed limestone | bath floors and walls": "Honed limestone, 600 x 600 mm floors, R10 slip rating in showers",
    "Weathered teak | outdoor furniture": "FSC teak, untreated, silvering naturally",
    "Thermo-cedar | sauna and decking": "Thermally modified cedar, knot-free, sauna grade inside, decking grade outside",
    "Linen lamp shade": "Natural linen over brass frame, warm 2700 K lamp",
    "Brushed stainless | appliances": "Panel-ready appliances, brushed stainless where exposed",
    "Terracotta clay | wine room and oven": "Handmade terracotta tile and clay oven dome",
    "Hot pool water | stone basin": "Heated spa water 37-38 C, UV and ozone treatment, stone coping",
    "Sandstone step blocks": "Split sandstone blocks, flamed tread surface",
}
TEX_SOURCE = {1: "stone masonry", 2: "plaster", 3: "wood grain", 4: "vegetation/meadow", 5: "travertine/limestone", 6: "rock", 7: "gravel",
              8: "woven textile", 9: "slatted timber", 10: "bark", 11: "pond bed", 12: "stacked stone", 13: "rattan weave", 14: "distant terrain", 15: "wool rug"}
def srgb(c): return [round(float(255 * (1.055 * max(0, x) ** (1 / 2.4) - .055 if x > .0031308 else 12.92 * x)), 0) for x in c]
mat_spec = []
for i, m in enumerate(MATS):
    kind = {0: "opaque PBR", 1: "transmissive glass", 2: "water (refractive, absorbing)", 3: "emissive", 4: "alpha / translucent foliage or textile"}[m["type"]]
    mat_spec.append({"index": i, "name": m["name"], "blender_name": "m%02d_%s" % (i, m["name"].replace(" ", "_").replace("|", "")), "shader": kind,
                     "base_color_linear": [round(c, 3) for c in m["base"]], "base_color_srgb8": srgb(m["base"]),
                     "roughness": m["rough"], "metallic": m["metal"], "ior": 1.52 if m["type"] == 1 else (1.333 if m["type"] == 2 else None),
                     "emission_linear": list(m["emit"]) if m["type"] == 3 else None,
                     "texture_family": TEX_SOURCE.get(m["tex"]), "bump_strength": m["bump"],
                     "specification": MAT_SPEC.get(m["name"], "concept finish; specify with architect"),
                     "texture_source": "procedural in pt.c; Blender: choose CC0 scanned set (e.g. Poly Haven / ambientCG), record licence and URL in the registry"})

# V42: drop zero-area triangles (sweep end caps and poles emitted collapsed faces; 3,678 in V41-A 0.3,
# also cleaned by Codex in V42-B) and remap component / group triangle starts.
_Pz = np.array(mesh.P); _Tz = np.array([t[:3] for t in mesh.T])
_ar = np.linalg.norm(np.cross(_Pz[_Tz[:, 1]] - _Pz[_Tz[:, 0]], _Pz[_Tz[:, 2]] - _Pz[_Tz[:, 0]]), axis=1)
_keep = _ar > 2e-10
_newidx = np.concatenate([[0], np.cumsum(_keep)])
DEGENERATE_REMOVED = int((~_keep).sum())
mesh.T = [t for t, k in zip(mesh.T, _keep) if k]
for c in COMPONENTS: c["tri_start"] = int(_newidx[c["tri_start"]])
mesh.groups = [(g, int(_newidx[s0])) for g, s0 in mesh.groups]

# finalise component triangle ranges and bounds
tri_ends = [c["tri_start"] for c in COMPONENTS[1:]] + [len(mesh.T)]
_P = np.array(mesh.P)
for c, end in zip(COMPONENTS, tri_ends):
    c["triangles"] = end - c["tri_start"]
    if c["triangles"]:
        idx = np.array([t[:3] for t in mesh.T[c["tri_start"]:end]]).ravel()
        lo, hi = _P[idx].min(0), _P[idx].max(0)
        c["bounds_m"] = {"min": [round(float(v), 3) for v in lo], "max": [round(float(v), 3) for v in hi]}
        c["materials"] = sorted({MATS[t[3]]["name"] for t in mesh.T[c["tri_start"]:end]})

# ---------------------------------------------------------------- write
REVISION = "V42-A 0.4"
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
        f.write("# Oak Sanctuary organic residence %s | metres | Z up | generated by build_oak_v34.py | components.json maps objects\nmtllib oak_v34.mtl\n" % REVISION)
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
    "id": "oak-sanctuary-estate", "revision": REVISION, "authority": "concept proposal; synthetic study; no parcel placement; not for construction",
    "units": "m", "axes": "X east-like, Y north-like, Z up; asset-local",
    "derived_from": "black-mountain-spatial PR #12 fac0ef3 models/oak-sanctuary/build_oak.py (V18) program: 2 storeys, 3.5 m floor-to-floor, 1114.84 m2 enclosed",
    "enclosed_area_m2": {"ground_measured_from_triangles": round(ground_area, 2), "upper_measured_from_triangles": round(upper_area, 2),
                         "total": round(ground_area + upper_area, 2), "target": TARGET_TOTAL, "total_ft2": round((ground_area + upper_area) * 10.7639, 0),
                         "note": "stair opening excluded from the upper floor; light slot and great-room void are not floor"},
    "parameters": {"crescent_centre": C.tolist(), "r_inner_m": R_IN, "r_outer_m": R_OUT, "span_ground_deg": round(math.degrees(SPAN_G), 3),
                   "span_upper_deg": round(math.degrees(SPAN_U), 3), "great_room_ellipse_semi_axes_m": [G_A, G_B], "great_room_centre": G_C.tolist(),
                   "vault_spring_m": ELL_SPRING, "vault_crown_at_oculus_m": round(vault_z(G_C[0] + G_A * OC_S, G_C[1]), 2),
                   "oculus_semi_axes_m": [round(G_A * OC_S, 2), round(G_B * OC_S, 2)], "ring_beam_m": list(RING_BEAM),
                   "ground_clear_height_m": H_G, "upper_clear_height_m": round(H_U, 2),
                   "terrace_cantilever_m": 3.0, "pond_water_level_m": WATER_Z,
                   "stair": {"risers": STAIR_N, "riser_m": round(STAIR_RISE, 4), "going_m": STAIR_GOING, "width_m": STAIR_W}},
    "rooms": ROOM_AREAS,
    "doors": PLAN["doors"],
    "not_in_this_revision": ["garage and service court geometry", "structure, MEP, energy and code compliance", "survey, siting, grading and drainage",
                             "operable glazing mechanisms (tagged as concept only)", "lighting design beyond indicative fixtures"],
    "furniture_placement_warnings": FURN_WARN,
    "mesh": {"vertices": int(len(P)), "triangles": int(len(T)), "materials": len(MATS), "components": len(COMPONENTS), "zero_area_triangles_removed": DEGENERATE_REMOVED},
    "materials": [m["name"] for m in MATS],
}
(OUT / "program.json").write_text(json.dumps(program, indent=2) + "\n")
manifest = {
    "schema": "bm-organic-components/1", "asset": "bm-estate/oak-sanctuary", "revision": REVISION,
    "generator": "models/oak-sanctuary/v34/build_oak_v34.py", "obj": "oak_v34.obj (run with --obj)", "units": "m", "up": "Z",
    "collections": ["Enclosed floors", "Architecture", "Interiors", "Landscape"],
    "contract": "One OBJ object per component (object name = 'object'). Importers set obj['bm_component'] = bm_component and copy props onto the object "
                "as custom properties, which production/bmtk/docs.py reads for opening, stair and floor schedules.",
    "components": [{k: v for k, v in c.items() if k != "tri_start"} for c in COMPONENTS],
}
(OUT / "components.json").write_text(json.dumps(manifest, indent=1) + "\n")
(OUT / "materials_spec.json").write_text(json.dumps({"schema": "bm-material-spec/1", "revision": REVISION, "materials": mat_spec}, indent=1) + "\n")
(OUT / "plan_data.json").write_text(json.dumps({"revision": REVISION, **PLAN}) + "\n")
print(json.dumps(program["enclosed_area_m2"]), program["mesh"], "furniture warnings:", FURN_WARN)
