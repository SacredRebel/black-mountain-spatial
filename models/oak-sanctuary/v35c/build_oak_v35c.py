"""Oak Sanctuary V35-C organic production: parametric metric model generator.

Continues V34-ARCH (301b7e2 build_oak_v34.py, sha256 9a286db4...) as the parametric source of the
organic Oak Sanctuary estate. Units: metres. Axes: X east-like, Y north-like, Z up, asset-local
(no parcel placement). Arrival from -Y, pond and garden inside the crescent toward +Y.

V35-C changes (all at source level; every change is marked "V35-C" inline):
  * one closed roof assembly replaces the separate great-room shell and wing roof (V35-E slot
    0.635 m vertical / 0.045 m horizontal at X=0), with a drained valley cricket;
  * 311 sub-threshold faces and 3 non-manifold wing-roof edges removed in the primitives;
  * walls/spandrels/bulkheads close to the roof soffit; gallery overlooks the light well;
  * kitchen, dining, library, wellness, primary suite, 6 bathrooms, gallery, media, guest suites,
    terraces and a zoned natural swimming pond; native Californian planting;
  * stable component IDs, rooms, openings and physical material specs (estate_data.py).

Preserves: 2 storeys, 3.5 m floor-to-floor, 1,114.73 m2 measured enclosed area (target 1,114.84),
V34 group order/indices (V35-A master.py categories) and V34 material indices 0-35.
Outputs (to OUT): scene.bin, mats.txt, groups.json (V35-A adapter inputs), program.json, rooms.json,
openings.json, components.json, materials.json, planting.json, optional OBJ.
Deterministic: fixed seeds. Run: python3 build_oak_v35c.py OUT [--no-veg] [--obj]
"""
import json, math, sys, struct, hashlib
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True   # keep the source tree clean
sys.path.insert(0, str(Path(__file__).resolve().parent))
import estate_data as ED   # V35-C reference data (materials, openings, rooms, species)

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
# V35-C additions (appended: V34 indices 0-35 unchanged)
M_FLUTED_OAK = mat("Fluted white oak joinery", 0, 3, (.58, .43, .28), .5, bump=.9)
M_LIMESTONE_BATH = mat("Honed limestone bath surfaces", 0, 5, (.84, .78, .68), .4, bump=.3)
M_ZELLIGE = mat("Hand-glazed zellige tile | sage", 0, 2, (.55, .60, .50), .15, bump=.4)
M_MIRROR = mat("Silvered mirror", 0, 0, (.92, .92, .90), .02, 1.)
M_CANVAS = mat("Artwork | pigment on linen", 0, 8, (.60, .48, .36), .9)
M_BASALT = mat("Sculpture | honed basalt", 0, 6, (.16, .15, .14), .5, bump=.3)
M_TEAK = mat("Weathered teak outdoor furniture", 0, 3, (.48, .42, .34), .7, bump=.5)
M_CUSHION_OUT = mat("Solution-dyed acrylic cushions | flax", 0, 8, (.74, .69, .60), .9)
M_DECK = mat("Thermally modified ash decking", 0, 3, (.45, .33, .22), .7, bump=.8)
M_SUBMERGED_STONE = mat("Submerged dry-laid stone wall", 0, 1, (.42, .38, .30), .85, bump=1.)
M_LEAF_ENGELMANN = mat("Engelmann oak foliage | Quercus engelmannii", 4, 0, (.18, .22, .15), .7, aux=1.)
M_LEAF_TOYON = mat("Toyon foliage and berries | Heteromeles arbutifolia", 4, 0, (.11, .17, .07), .6, aux=1.)
M_LEAF_SAGEBRUSH = mat("California sagebrush | Artemisia californica", 4, 0, (.36, .40, .32), .8, aux=1.)
M_LEAF_BLACKSAGE = mat("Black sage | Salvia mellifera", 4, 0, (.19, .23, .13), .75, aux=1.)
M_LEAF_LEMONADE = mat("Lemonade berry | Rhus integrifolia", 4, 0, (.12, .19, .08), .55, aux=1.)
M_LEAF_MANZANITA = mat("Manzanita foliage | Arctostaphylos", 4, 0, (.24, .29, .20), .6, aux=1.)
M_LEAF_BUCKWHEAT = mat("California buckwheat | Eriogonum fasciculatum", 4, 0, (.40, .38, .30), .85, aux=1.)
M_LEAF_SYCAMORE = mat("Western sycamore foliage | Platanus racemosa", 4, 0, (.20, .27, .10), .65, aux=1.)
M_BARK_SYCAMORE = mat("Western sycamore bark", 0, 10, (.72, .68, .60), .85, bump=.7)
M_BULRUSH = mat("California bulrush | Schoenoplectus californicus", 4, 0, (.25, .33, .14), .7)
M_YERBA_MANSA = mat("Yerba mansa | Anemopsis californica", 4, 0, (.20, .30, .12), .65, aux=1.)
M_SEDGE = mat("Santa Barbara sedge | Carex barbarae", 4, 0, (.28, .34, .16), .75)

# ---------------------------------------------------------------- mesh
class Mesh:
    """V35-C: every triangle carries a stable component ID (s.C, parallel to s.T). Group order
    and names stay index-compatible with models/v35-oak/master.py (indices 13, 14, 15, 23 are
    the Interiors collection; names starting 'Landscape' are the Landscape collection)."""
    def __init__(s):
        s.P, s.N, s.UV, s.T, s.C = [], [], [], [], []
        s.groups = []  # (name, start_tri)
        s.comp = None
    def group(s, name, cid):
        s.groups.append((name, len(s.T))); component(cid, name, group=name)
    def v(s, p, n=(0, 0, 0), uv=(0, 0)):
        s.P.append(p); s.N.append(n); s.UV.append(uv); return len(s.P) - 1
    def tri(s, a, b, c, m): s.T.append((a, b, c, m)); s.C.append(s.comp)
    def quad(s, a, b, c, d, m): s.tri(a, b, c, m); s.tri(a, c, d, m)
    def drop(s, pred):
        keep = [i for i, t in enumerate(s.T) if not pred(t)]
        s.T = [s.T[i] for i in keep]; s.C = [s.C[i] for i in keep]

COMPONENTS = {}
def component(cid, label, group=None, **meta):
    """Open a stable component: all triangles until the next component() call belong to it."""
    if cid not in COMPONENTS:
        COMPONENTS[cid] = dict(label=label, group=group or (mesh.groups[-1][0] if mesh.groups else None), **meta)
    mesh.comp = cid

mesh = Mesh()

MIN_TRI_AREA = 1e-7   # V35-C: emitted triangles stay >= 10x above the 1e-8 m^2 production gate

def _area3(p, q, r):
    return .5 * float(np.linalg.norm(np.cross(np.subtract(q, p), np.subtract(r, p))))

def add_grid(Pg, Ng, UVg, m, mask=None, flip=False):
    """Pg: (nu,nv,3) grid of points. Adds quads. mask: (nu-1,nv-1) bool keep.
    V35-C: grid lines that collapse to a point (sphere / superellipsoid poles, cone tips) are
    welded to one vertex, so pole quads become proper fan triangles instead of slivers."""
    nu, nv = Pg.shape[:2]
    Nn = Ng if Ng is not None else np.zeros_like(Pg)
    base = len(mesh.P)
    mesh.P.extend(map(tuple, Pg.reshape(-1, 3)))
    mesh.N.extend(map(tuple, Nn.reshape(-1, 3)))
    mesh.UV.extend(map(tuple, UVg.reshape(-1, 2)))
    idx = base + np.arange(nu * nv).reshape(nu, nv)
    for j in range(nv):
        if np.ptp(Pg[:, j], axis=0).max() < 1e-7: idx[:, j] = idx[0, j]
    for i in range(nu):
        if np.ptp(Pg[i, :], axis=0).max() < 1e-7: idx[i, :] = idx[i, 0]
    def emit(a, b, c):
        if a == b or b == c or a == c: return
        if _area3(mesh.P[a], mesh.P[b], mesh.P[c]) < MIN_TRI_AREA: return
        mesh.tri(a, b, c, m)
    for i in range(nu - 1):
        for j in range(nv - 1):
            if mask is not None and not mask[i, j]: continue
            a = idx[i, j]; b = idx[i + 1, j]; c = idx[i + 1, j + 1]; d = idx[i, j + 1]
            if flip: emit(a, d, c); emit(a, c, b)
            else: emit(a, b, c); emit(a, c, d)

def dedupe_path(pts, *arrays, tol=1e-3):
    """V35-C: drop consecutive polyline points closer than tol (closed contours re-joined by
    runs_of repeat their seam point, which produced zero-width wall and glazing quads)."""
    pts = np.asarray(pts, float)
    keep = np.ones(len(pts), bool)
    last = 0
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[last]) < tol: keep[i] = False
        else: last = i
    out = [pts[keep]]
    for a in arrays:
        a = np.asarray(a, float)
        out.append(a[keep] if a.ndim and len(a) == len(pts) else a)
    return out if arrays else out[0]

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
    def sgnpow(x, p):
        x = np.where(np.abs(x) < 1e-9, 0., x)   # V35-C: exact pole closure (was a 1% ring of slivers)
        return np.sign(x) * np.abs(x) ** p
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
    cph = np.where(np.abs(np.cos(PH)) < 1e-9, 0., np.cos(PH))   # V35-C: exact poles
    d = np.stack([cph * np.cos(TH), cph * np.sin(TH), np.sin(PH)], -1)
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
SNAP_T = 2e-3   # V35-C: contour cuts within 0.2 % of a cell corner snap onto that corner

def region_surface(inside_fn, z_fn, m, x0, x1, y0, y1, cell=.25, down=False, uv_fn=None, smooth=True, collect=None, vcache=None):
    """Triangulate {inside_fn(xy) > 0} with marching-squares clipping. inside_fn returns
    a continuous field (positive inside). z_fn(x,y) height. Returns boundary segments.
    V35-C: cuts near a corner snap to it (no slivers, no duplicate vertices at exact-zero
    corners), saddle cells return both boundary segments, and a caller-owned vcache lets
    fascias weld onto the boundary vertices. Grid origins are snapped to multiples of cell
    so surfaces sharing a contour field share identical boundary points."""
    x0 = math.floor(x0 / cell + 1e-9) * cell; y0 = math.floor(y0 / cell + 1e-9) * cell
    xs = x0 + cell * np.arange(int(round((x1 - x0) / cell)) + 2); ys = y0 + cell * np.arange(int(round((y1 - y0) / cell)) + 2)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    F = inside_fn(np.stack([X, Y], -1)).astype(float)
    segs = []
    vcache = {} if vcache is None else vcache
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
                        if t < SNAP_T: p = (a[0], a[1])
                        elif t > 1 - SNAP_T: p = (b[0], b[1])
                        else: p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                        poly.append(p); cut.append(p)
                for q in range(0, len(cut) - 1, 2):
                    if cut[q] != cut[q + 1]: segs.append((cut[q], cut[q + 1]))
            if len(poly) < 3: continue
            ids = []
            for p in poly:
                i_ = vid(*p)
                if not ids or ids[-1] != i_: ids.append(i_)
            if len(ids) > 1 and ids[0] == ids[-1]: ids.pop()
            for k in range(1, len(ids) - 1):
                tri = (ids[0], ids[k + 1], ids[k]) if down else (ids[0], ids[k], ids[k + 1])
                if _area3(mesh.P[tri[0]], mesh.P[tri[1]], mesh.P[tri[2]]) < MIN_TRI_AREA: continue
                mesh.tri(*tri, m)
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
    pts = np.asarray(pts, float); n = len(pts)
    z0 = np.broadcast_to(np.asarray(z0, float), (n,)); z1 = np.broadcast_to(np.asarray(z1, float), (n,))
    pts, z0, z1 = dedupe_path(pts, z0, z1); n = len(pts)   # V35-C
    if n < 2: return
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

def glazing(pts, z0, z1, mull=1.6, frame=.06, record=True, level=None, host="curtain wall", spec="GLZ-TRIPLE-LOWIRON", centre=None, kind="curtain wall, fixed with operable sliding panels"):
    """Curved floor-to-ceiling glass with slim bronze mullions, head and sill."""
    if record and len(pts) > 2:
        z0m = float(np.min(z0)); lev = level or ("upper" if z0m >= FTF - .01 else "ground")
        record_opening(kind, pts, z0, z1, lev, host, spec, centre=centre)
    pts = np.asarray(pts, float); n = len(pts)
    z0a = np.broadcast_to(np.asarray(z0, float), (n,)); z1a = np.broadcast_to(np.asarray(z1, float), (n,))
    pts, z0a, z1a = dedupe_path(pts, z0a, z1a); n = len(pts)   # V35-C
    if n < 2: return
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

# ---------------------------------------------------------------- roof assembly fields (V35-C)
# V34 built the great-room shell (eave at s=1.27, top +6.765 m at the south gallery) and the wing
# roof (hole at ellipse grow 1.8, soffit +7.40 m) as two independent surfaces, leaving a 0.635 m
# vertical / 0.045 m horizontal slot at X=0 (V35-E). V35-C defines ONE roof field and ONE pair of
# height functions: the cedar soffit springs from the vault (+6.80 m) and sweeps up across the
# annulus outside the drum into the wing soffit, the sedum top follows at the blended thickness,
# and welded fascias close every free edge, so the weather envelope has no seam to leak.
ELL_SPRING = 6.8
OC_S = .30            # oculus, proportional ellipse
S_EDGE = 1.27         # great-room shell eave, proportional ellipse (V34 value)
ROOF_T = .55
WR_SPAN = SPAN_U + .09

def vault_z(x, y):
    s = float(ell_s(np.array([x, y])))
    if s <= 1: return ELL_SPRING + 2.0 * (1 - s * s) ** .6
    return ELL_SPRING - .55 * (s - 1) / .3 * (s - 1)   # V34 eave curl beyond the glass

def f_wingband(xy):
    return f_band(xy, WR_SPAN, -4.2, .8)

def f_roof(xy):
    s = ell_s(xy); m = min(G_A, G_B)
    return np.minimum(np.maximum((S_EDGE - s) * m, f_wingband(xy)), (s - OC_S) * m)

def wing_roof_bot(x, y):
    th, r = polar(np.array([x, y]))
    ang = abs(float(th) + math.pi / 2)
    base = 2 * FTF + .05 + .35 * math.cos(ang * 2.2)
    rin = float(band_inner(th))
    lift = .55 * max(0., (rin + 1.5 - float(r)) / 5.7) ** 1.6   # edge lifts toward the pond
    return base + lift

def wing_th(x, y):
    th, r = polar(np.array([x, y])); rin = float(band_inner(th))
    d = min(max(0., float(r) - (rin - 4.2)), max(0., float(band_outer(th)) + .8 - float(r)))
    return min(.5, .12 + .18 * d)

def _smooth(t):
    t = min(1., max(0., t)); return t * t * (3 - 2 * t)

def roof_blend(x, y):
    """0 = sculptural shell profile, 1 = wing roof profile. Exactly 1 wherever the wing roof
    continues past the shell eave, so the two profiles are identical along the old seam."""
    s = float(ell_s(np.array([x, y])))
    if s <= 1: return 0.
    k = _smooth((float(f_wingband(np.array([[x, y]]))[0]) + .6) / .6)
    return _smooth((s - 1) / (S_EDGE - 1)) * k

def roof_soffit(x, y):
    s = float(ell_s(np.array([x, y])))
    if s <= 1: return vault_z(x, y)
    w = roof_blend(x, y)
    curl = ELL_SPRING - .55 * (min(s, S_EDGE) - 1) ** 2 / .3
    return curl * (1 - w) + wing_roof_bot(x, y) * w

def roof_top(x, y):
    s = float(ell_s(np.array([x, y])))
    shell_th = ROOF_T * min(1, max(.18, (S_EDGE - s) / .35))
    w = roof_blend(x, y)
    return roof_soffit(x, y) + shell_th * (1 - w) + wing_th(x, y) * w + valley_cricket(x, y, s)

VALLEY_FALL = .30   # m, tapered build-up at the south gallery, zero where the valley meets the free north eave
def valley_cricket(x, y, s=None):
    """V35-C: joining vault and wing creates a valley along the drum (s ~ 1.03). Unmodified it is
    level (+7.194..+7.205 m) and would pond. A tapered cricket in the roof build-up raises the
    valley toward the south so it falls both ways to the open north eave at ~1.7 %."""
    s = float(ell_s(np.array([x, y]))) if s is None else s
    across = _smooth((s - .90) / .07) * (1 - _smooth((s - 1.12) / .12))
    if across <= 0: return 0.
    a = math.degrees(math.atan2((y - G_C[1]) / G_B, (x - G_C[0]) / G_A))
    d = abs((a - 90 + 180) % 360 - 180)          # angular distance from the north (pond) axis, 0..180
    return VALLEY_FALL * min(1., max(0., (d - 40) / 140)) * across

def soffit_at(pts):
    return np.array([roof_soffit(float(p[0]), float(p[1])) for p in np.asarray(pts)])

# ---------------------------------------------------------------- openings register (V35-C)
OPENINGS = []
def bearing_deg(p, centre=None):
    c = C if centre is None else centre
    return math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]) + math.pi / 2)

def record_opening(kind, pts, sill, head, level, host, spec, centre=None, swing=None):
    pts = np.asarray(pts, float)
    L = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1))) if len(pts) > 1 else 0.
    mid = pts[len(pts) // 2]
    OPENINGS.append(dict(kind=kind, level=level, host=host, spec=spec, centre_xy=[round(float(mid[0]), 3), round(float(mid[1]), 3)],
                         width_m=round(L, 3), sill_m=round(float(np.min(sill)), 3), head_m=round(float(np.max(head)), 3),
                         bearing_deg=round(bearing_deg(mid, centre), 2), reference=("great-room" if centre is not None else "crescent"),
                         operation=swing))

# ---------------------------------------------------------------- building
TH_G =(-math.pi / 2 - SPAN_G / 2, -math.pi / 2 + SPAN_G / 2)
TH_U = (-math.pi / 2 - SPAN_U / 2, -math.pi / 2 + SPAN_U / 2)
NSEG = 260
start_ground = len(mesh.T)
mesh.group("Ground enclosed floor (measured)", "OAK-FLR-G")
segs_g = region_surface(lambda xy: f_ground(xy), lambda x, y: 0.0, M_TRAV_IN, -42, 42, -8, 18, cell=.2, smooth=False)
ground_area = tri_area_by_material_and_z(start_ground, M_TRAV_IN, -.01, .01)
extrude_segs(segs_g, -.45, 0., M_STONE, f_ground)
region_surface(lambda xy: f_ground(xy), lambda x, y: -.45, M_STONE, -42, 42, -8, 18, cell=.5, down=True, smooth=False)

mesh.group("Upper enclosed floor (measured)", "OAK-FLR-U")
start_upper = len(mesh.T)
M_UPFLOOR = M_OAK_FLOOR
segs_u = region_surface(lambda xy: f_upper(xy), lambda x, y: FTF, M_UPFLOOR, -42, 42, -8, 18, cell=.2, smooth=False)
upper_area = tri_area_by_material_and_z(start_upper, M_UPFLOOR, FTF - .01, FTF + .01)

# Upper slab = ground-floor ceiling + cantilevered terraces toward the pond
def f_terrace(xy):
    return np.minimum(f_band(xy, SPAN_U + .02, -3.0, UP_OUT), -f_ell(xy, UP_GROW))
mesh.group("Upper terraces and ground ceiling", "OAK-SLB-U")
segs_t = region_surface(lambda xy: np.where(f_upper(xy) > 0, -1, f_terrace(xy)), lambda x, y: FTF - .02, M_TRAV, -42, 42, -8, 18, cell=.25, smooth=False)
region_surface(f_terrace, lambda x, y: FTF - .3, M_PLASTER, -42, 42, -8, 18, cell=.4, down=True, smooth=False)
edge_segs = region_surface(f_terrace, lambda x, y: -50, M_PLASTER, -42, 42, -8, 18, cell=.25, smooth=False)
# remove the placeholder far-below surface we just used to get edges: mark them invisible by moving
# (we instead regenerate edges directly)
mesh.drop(lambda t: mesh.P[t[0]][2] < -40)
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

def idx_runs(keep, min_len=3):
    runs, cur = [], []
    for i, k in enumerate(keep):
        if k: cur.append(i)
        elif cur: runs.append(np.array(cur)); cur = []
    if cur: runs.append(np.array(cur))
    return [r for r in runs if len(r) >= min_len]

def stone_wall(run, z0, z1, thick, field_fn, m_out=None, m_in=None, slots=True, slot_every=7.5, entry=None,
               slot_head=None, level="ground", host="wall"):
    """V35-C: z1 may be a callable(points) -> per-point wall top (walls rise to the roof soffit);
    slot_head fixes window heads independently of the wall top; every opening is registered."""
    m_out = M_STONE if m_out is None else m_out; m_in = M_PLASTER if m_in is None else m_in
    run = dedupe_path(run)
    if len(run) < 3: return
    z1v = np.asarray(z1(run), float) if callable(z1) else np.full(len(run), float(z1))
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
    for ix in idx_runs(~op, 2): sweep(run[ix], z0, z1v[ix], thick, ma, mb, side=side)
    for ix in idx_runs(op, 2):
        head = (z1v[ix] - .3) if slot_head is None else np.minimum(slot_head, z1v[ix] - .3)
        is_door = bool(ent[ix].any())
        if is_door:
            # entry: pivoting bronze-framed oak door pair under a glazed transom
            r_ = run[ix]; dh = z0 + 3.0
            glazing(r_, dh, head, record=False)
            for q in (.25, .75):
                i = int(q * (len(r_) - 1)); p = r_[i]; tg = r_[min(i + 1, len(r_) - 1)] - r_[max(i - 1, 0)]
                box(p[0], p[1], z0 + 1.5, float(np.linalg.norm(r_[-1] - r_[0])) / 2 - .06, .08, 2.98, M_OAK, rot=math.atan2(tg[1], tg[0]))
            sweep(r_, dh - .06, dh, thick + .04, M_BRONZE, M_BRONZE, ends=False, side=side)
            record_opening("entry door pair, pivot, glazed transom", r_, z0, head, level, host, "DOOR-EXT-OAK-BRONZE", swing="pivot pair, inward")
        else:
            glazing(run[ix], z0, head, record=False)
            record_opening("slot window, fixed", run[ix], z0, head, level, host, "GLZ-TRIPLE-LOWIRON")
        sweep(run[ix], head, z1v[ix], thick, ma, mb, ends=False, side=side)

mesh.group("Upper terrace glass balustrade", "OAK-BAL-TER")
for xy, closed in loops(f_terrace):
    sd = band_side(xy, SPAN_U + .02, -3.0, UP_OUT)
    keep = (sd < 0) & (ell_s(xy, UP_GROW) > 1.03)
    for run in runs_of(xy, closed, keep):
        Pg = np.zeros((len(run), 2, 3)); Pg[:, 0, :2] = run; Pg[:, 1, :2] = run; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.08
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF + 1.06, FTF + 1.12, .06, M_BRONZE, M_BRONZE)

mesh.group("Ground facades | pond glazing, arrival stone, apse ends", "OAK-FAC-G")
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

mesh.group("Upper facades | glazing, stone, roof closure", "OAK-FAC-U")
UP_SLOT_HEAD = 2 * FTF - .4
for xy, closed in loops(f_upper):
    sd = band_side(xy, SPAN_U, UP_IN, UP_OUT)
    void = ell_s(xy, UP_GROW) < 1.04
    for run in runs_of(xy, closed, (sd < 0) & ~void):
        run = dedupe_path(run)
        glazing(run, FTF, 2 * FTF - .35, host="upper pond facade")
        # V35-C: cedar-clad spandrel closes glazing head to roof soffit (was an open eave slot)
        sweep(run, 2 * FTF - .35, soffit_at(run) + .02, .14, M_SOFFIT, M_SOFFIT)
    for run in runs_of(xy, closed, (sd >= 0) & ~void):
        stone_wall(run, FTF, lambda r: soffit_at(r) + .02, .45, f_upper, slot_every=6.0, slot_head=UP_SLOT_HEAD,
                   level="upper", host="upper arrival stone wall")

# --- Great room: elliptical glazed drum + vault
mesh.group("Great room | curved glazing", "OAK-GR-DRUM")
t = np.linspace(-math.pi, math.pi, 500)
pe = G_C + np.stack([np.cos(t) * G_A, np.sin(t) * G_B], -1)
outside_band = f_band(pe, SPAN_G) < 0
for run in split_runs(pe, outside_band):
    # V35-C: head meets the vault spring / soffit at +6.80 m (V34 stopped 0.05 m short)
    glazing(run, 0.0, ELL_SPRING, mull=2.2, host="great-room drum", centre=G_C,
            kind="curved curtain wall, fixed with lift-slide panels at terrace")
# stone piers where the drum meets the wings
for run in split_runs(pe, outside_band):
    for p in (run[0], run[-1]):
        cylinder(p[0], p[1], 0, ELL_SPRING, .45, .38, M_STONE, n=20)

mesh.group("Gallery | drum wall, oak colonnade, void balustrade and bulkheads", "OAK-GAL-STR")
for run in split_runs(pe, ~outside_band):
    sweep(run, FTF - .3, ELL_SPRING, .3, M_PLASTER, M_PLASTER, side=.15)
    # slender oak columns at ground level along the opening
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
    for q in np.linspace(.0, s[-1], max(2, int(s[-1] / 3.2)) + 1):
        i = min(np.searchsorted(s, q), len(run) - 1)
        cylinder(run[i][0], run[i][1], 0, FTF - .3, .16, .16, M_OAK, n=14)
# V35-C: the upper gallery overlooks the double-height light well through a low-iron glass
# balustrade; a plaster bulkhead closes the wing ceiling (+6.90 m) to the rising cedar soffit.
for xy, closed in loops(f_upper):
    void = ell_s(xy, UP_GROW) < 1.04
    for run in runs_of(xy, closed, void):
        run = dedupe_path(run)
        Pg = np.zeros((len(run), 2, 3)); Pg[:, :, :2] = run[:, None]; Pg[:, 0, 2] = FTF + .02; Pg[:, 1, 2] = FTF + 1.08
        add_grid(Pg, None, np.zeros((len(run), 2, 2)), M_GLASS)
        sweep(run, FTF, FTF + .08, .16, M_BRONZE, M_BRONZE)              # bronze shoe channel
        sweep(run, FTF + 1.06, FTF + 1.12, .07, M_OAK, M_OAK)            # oak handrail
        sweep(run, 2 * FTF - .1, soffit_at(run) + .02, .3, M_PLASTER, M_PLASTER)
        record_opening("gallery balustrade (guarded opening to light well)", run, FTF, FTF + 1.1, "upper", "gallery void edge", "GLZ-BALUSTRADE-LAMINATED")

mesh.group("Great room | glulam ribs, oculus curb and skylight", "OAK-GR-RIBS")
for k in range(28):
    a = 2 * math.pi * k / 28
    ss = np.linspace(OC_S + .02, 1.0, 40)
    path = [(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_, vault_z(G_C[0] + math.cos(a) * G_A * s_, G_C[1] + math.sin(a) * G_B * s_) - .09) for s_ in ss]
    tube(path, np.full(len(path), .085), M_OAK_LIGHT, n=6)
t = np.linspace(-math.pi, math.pi, 400)
pr = G_C + np.stack([np.cos(t) * G_A * OC_S, np.sin(t) * G_B * OC_S], -1)
zb = np.array([roof_soffit(*p) for p in pr]); zt = np.array([roof_top(*p) for p in pr])
sweep(pr, zb - .25, zt + .2, .12, M_OAK, M_OAK, side=.06)               # curb lines the opening
cz = zt.max() + .2; ctr = mesh.v((G_C[0], G_C[1], cz + .15))
ring = [mesh.v((p[0], p[1], cz)) for p in pr]
for i in range(len(ring) - 1): mesh.tri(ctr, ring[i], ring[i + 1], M_GLASS)
record_opening("oculus skylight, fixed laminated lens", pr, cz, cz + .15, "roof", "great-room roof", "GLZ-SKYLIGHT-LAMINATED", centre=G_C)

mesh.group("Roof assembly | continuous sedum envelope, cedar soffit, fascia", "OAK-ROOF")
ROOF_GRID = dict(x0=-46, x1=46, y0=-10, y1=24, cell=.25)   # V35-C: whole field (V34 window clipped the cantilever at y=16)
c_top, c_bot = {}, {}
def roof_uv(x, y):
    s = float(ell_s(np.array([x, y])))
    if s <= S_EDGE: return (math.atan2((y - G_C[1]) / G_B, (x - G_C[0]) / G_A) * 9.0, s * 9.0)
    th, r = polar(np.array([x, y])); return (float(th) * 24., float(r))
roof_segs = region_surface(f_roof, roof_top, M_SEDUM, **ROOF_GRID, vcache=c_top)
region_surface(f_roof, roof_soffit, M_SOFFIT, **ROOF_GRID, down=True, vcache=c_bot, uv_fn=roof_uv)
ROOF_FASCIA_SEGMENTS = 0
for (a, b) in roof_segs:
    ka, kb = (round(a[0], 5), round(a[1], 5)), (round(b[0], 5), round(b[1], 5))
    if ka not in c_top or kb not in c_top or ka not in c_bot or kb not in c_bot: continue
    mid = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); e = np.array([b[0] - a[0], b[1] - a[1]])
    n = np.array([e[1], -e[0]]); n /= np.linalg.norm(n) + 1e-12
    if f_roof((mid + n * .02)[None])[0] > f_roof(mid[None])[0]: ka, kb = kb, ka
    mm = M_OAK if float(ell_s(mid)) < .6 else M_PLASTER_EXT
    q = (c_bot[ka], c_bot[kb], c_top[kb], c_top[ka])
    for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
        if _area3(mesh.P[tri[0]], mesh.P[tri[1]], mesh.P[tri[2]]) >= MIN_TRI_AREA: mesh.tri(*tri, mm)
    ROOF_FASCIA_SEGMENTS += 1

mesh.group("Wing roofs | upper ceilings and cantilever columns", "OAK-CLG-U")
# upper wing ceilings (interior plaster) under roof
region_surface(lambda xy: np.minimum(f_upper(xy), 5), lambda x, y: 2 * FTF - .1, M_PLASTER, -42, 42, -8, 18, cell=.5, down=True, smooth=False)
# slender bronze columns supporting roof cantilever tips
for th in np.linspace(TH_U[0] + .05, TH_U[1] - .05, 16):
    p = C + np.array([math.cos(th), math.sin(th)]) * (float(band_inner(th)) - 3.6)
    if ell_s(p, UP_GROW + .6) > 1.05:
        cylinder(p[0], p[1], FTF, roof_soffit(*p), .06, .06, M_BRONZE, n=10, cap=False)

# --- Room partitions (radial walls) and rooms
ROOMS = []
# --- plan helpers (V35-C): bearing b in degrees about the crescent centre, 0 = arrival axis
def bth(b): return math.radians(b) - math.pi / 2
def pol(b, r): th = bth(b); return C + r * np.array([math.cos(th), math.sin(th)])
def rin_b(b, level=0): return float(band_inner(bth(b))) + (UP_IN if level else 0.)
def rout_b(b, level=0): return float(band_outer(bth(b))) + (-.95 if level else -.5)   # inner face of outer wall
LEVEL_Z = {0: 0.0, 1: FTF}
CEIL_H = {0: FTF - .3, 1: FTF - .1}   # slab soffit +3.20 m; upper wing ceiling +6.90 m

def radial_wall(th, z, rin_off, rout_off, door=None, h=None, level=None, host="radial partition"):
    lev = (1 if z >= FTF - .01 else 0) if level is None else level
    h = CEIL_H[lev] if h is None else h            # V35-C: upper partitions reach the +6.90 m ceiling
    ri, ro = float(band_inner(th)) + rin_off, float(band_outer(th)) + rout_off
    rr = np.linspace(ri, ro, 24); p = C + np.stack([np.cos(th) * rr, np.sin(th) * rr], -1)
    if door is None: sweep(p, z, z + h, .16, M_PLASTER, M_PLASTER); return
    s = rr - ri
    for run in split_runs(p, np.abs(s - door) > .55): sweep(run, z, z + h, .16, M_PLASTER, M_PLASTER)
    for run in split_runs(p, np.abs(s - door) <= .6): sweep(run, z + 2.4, z + h, .16, M_OAK, M_OAK, ends=False)
    dp = C + (ri + door) * np.array([math.cos(th), math.sin(th)])
    tg = np.array([math.cos(th), math.sin(th)])
    record_opening("interior door, oak, concealed pivot", np.array([dp - tg * .5, dp, dp + tg * .5]), z, z + 2.4,
                   "upper" if lev else "ground", host, "DOOR-INT-OAK", swing="single leaf pivot")

def arc_pts(b0, b1, r, n=None):
    n = n or max(6, int(abs(b1 - b0) * r * math.pi / 180 / .2))
    return np.array([pol(b, r) for b in np.linspace(b0, b1, n)])

def enclosure(level, b0, b1, r0, r1, door_b=None, door_w=.85, cid=None, label="", radial_sides=(True, True), host="bathroom enclosure"):
    """Bathroom / closet enclosure: arc wall at r0 (room side) with a door, radial walls at b0, b1."""
    z = LEVEL_Z[level]; h = CEIL_H[level]
    if cid: component(cid, label)
    pts = arc_pts(b0, b1, r0)
    if door_b is not None:
        dc = pol(door_b, r0); dist = np.linalg.norm(pts - dc, axis=1)
        for ix in idx_runs(dist > door_w / 2, 2): sweep(pts[ix], z, z + h, .12, M_PLASTER, M_PLASTER)
        for ix in idx_runs(dist <= door_w / 2 + .02, 2): sweep(pts[ix], z + 2.4, z + h, .12, M_OAK, M_OAK, ends=False)
        record_opening("interior door, oak, pocket", pts[dist <= door_w / 2 + .02], z, z + 2.4, "upper" if level else "ground", host, "DOOR-INT-OAK-POCKET", swing="pocket slider")
    else:
        sweep(pts, z, z + h, .12, M_PLASTER, M_PLASTER)
    for side, bb in zip(radial_sides, (b0, b1)):
        if side: sweep(np.array([pol(bb, r0 - .06), pol(bb, r1)]), z, z + h, .12, M_PLASTER, M_PLASTER)

mesh.group("Interior partitions", "OAK-PRT")
# ground: wellness | library/studio | entry hall | great room | dining | kitchen | guest suite 1
for th in [-math.pi / 2 - .62, -math.pi / 2 + .66]:
    radial_wall(th, 0, .1, -.5, door=4.0)
# upper: primary suite | media | gallery and landing | guest suite 2 | guest suite 3
for th in [-math.pi / 2 - .55, -math.pi / 2 + .55]:
    radial_wall(th, FTF, 1.6, -1.1, door=3.0)
component("OAK-PRT-U-PRIMARY", "Primary bedroom / bath-and-dressing partition")
radial_wall(bth(-42), FTF, 1.0, -.95, door=6.5, host="primary suite partition")
component("OAK-PRT-U-MEDIA", "Media lounge / gallery partition")
radial_wall(bth(-20), FTF, 6.6, -.95, door=2.0, host="media lounge partition")
component("OAK-PRT-U-GUEST3", "Guest suite 2 / guest suite 3 partition")
radial_wall(bth(45), FTF, 1.0, -.95, door=6.0, host="guest suite partition")
# bathrooms and closets (arrival side; kept within |b| <= 45 deg where the apse rounding begins)
BATHS = [  # id, level, b0, b1, r0, r1, door bearing, label
    ("OAK-BATH-G-WELL", 0, -45.0, -37.2, rout_b(-41) - 3.4, rout_b(-41), -41.0, "Wellness bathroom"),
    ("OAK-BATH-G-PWDR", 0, -21.5, -17.5, rout_b(-19) - 2.9, rout_b(-19), -19.5, "Powder room"),
    ("OAK-BATH-G-GST1", 0, 39.6, 45.0, rout_b(42) - 3.4, rout_b(42), 42.3, "Guest suite 1 bathroom"),
    ("OAK-BATH-U-PRI-SHWR", 1, -45.0, -42.2, rout_b(-44, 1) - 3.6, rout_b(-44, 1), -43.6, "Primary shower and WC"),
    ("OAK-BATH-U-GST2", 1, 33.0, 39.5, rout_b(36, 1) - 3.4, rout_b(36, 1), 36.2, "Guest suite 2 bathroom"),
    ("OAK-BATH-U-GST3", 1, 45.2, 49.5, 26.0, 29.4, 47.3, "Guest suite 3 bathroom"),
]
for (cid, lev, b0, b1, r0, r1, db, label) in BATHS:
    enclosure(lev, b0, b1, r0, r1, door_b=db, cid=cid + "-WALLS", label=label + " walls",
              radial_sides=(not (lev == 1 and b1 == -42.2) and True, not (lev == 1 and b0 == 45.2) or True))
component("OAK-PRT-G-PANTRY", "Kitchen pantry wall (fluted oak tall units on stud wall)")
sweep(np.array([pol(29.0, rin_b(29) + 6.2), pol(29.0, rout_b(29))]), 0, CEIL_H[0], .12, M_PLASTER, M_PLASTER)

# --- Organic stair (east side of great room, inside the band)
mesh.group("Organic staircase", "OAK-STAIR")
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
mesh.group("Great room | fireplace and furnishings", "OAK-GR-FIRE")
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
mesh.group("Great room | furniture", "OAK-GR-FURN")
RUG_C = np.array([0.0, 4.6])
component("OAK-GR-FURN-RUG", "Hand-loomed wool rug")
region_surface(lambda xy: 1 - np.hypot((xy[..., 0] - RUG_C[0]) / 4.6, (xy[..., 1] - RUG_C[1]) / 3.3), lambda x, y: .015, M_RUG,
               -5, 5, 0, 9, cell=.15, smooth=False)
# curved sofa (arc facing fireplace)
def curved_sofa(cx, cy, R, a0, a1, z=0., face_in=True):
    a = np.radians(np.linspace(a0, a1, 40))
    seat = np.stack([cx + np.cos(a) * R, cy + np.sin(a) * R], -1)
    sweep(seat, z + .12, z + .44, 1.0, M_LINEN_W, M_LINEN_W)
    back = np.stack([cx + np.cos(a) * (R + .42), cy + np.sin(a) * (R + .42)], -1)
    sweep(back, z + .12, z + .82, .28, M_LINEN_W, M_LINEN_W)
    for k in range(5):
        am = math.radians(a0 + (a1 - a0) * (k + .5) / 5)
        rbox(cx + math.cos(am) * (R + .05), cy + math.sin(am) * (R + .05), z + .53, .78, .78, .18, M_LINEN_W, rot=am + math.pi / 2)
    for am in (a0 + 4, a1 - 4):
        am = math.radians(am)
        # V35-C: bolsters rest on the seat (V34 floated them 0.06 m above it)
        rbox(cx + math.cos(am) * (R + .2), cy + math.sin(am) * (R + .2), z + .64, .45, .18, .4, M_LINEN, rot=am + math.pi / 2)
    base = np.stack([cx + np.cos(a) * (R + .1), cy + np.sin(a) * (R + .1)], -1)
    sweep(base, z, z + .12, .9, M_OAK, M_OAK)
component("OAK-GR-FURN-SOFA", "Curved bouclé sofa")
curved_sofa(RUG_C[0], RUG_C[1] - .6, 2.6, 25, 155)
component("OAK-GR-FURN-TABLES", "Travertine pebble coffee tables and ceramic vessel")
rbox(RUG_C[0] - .5, RUG_C[1] - .35, .19, 1.4, .95, .38, M_TRAV_IN, rot=.2)
rbox(RUG_C[0] + .8, RUG_C[1] - .9, .15, .8, .65, .3, M_TRAV_IN, rot=-.4)
sphere(RUG_C[0] - .7, RUG_C[1] - .3, .38 + .08, .1, M_CERAMIC, sz=.8)   # V35-C: sits on the table top (was sunk 0.03 m)
def tub_chair(x, y, rot, z=0.):
    a = np.linspace(rot + math.radians(70), rot + math.radians(290), 40)
    arc = np.stack([x + np.cos(a) * .42, y + np.sin(a) * .42], -1)
    hh = .42 + .3 * np.sin(np.linspace(0, math.pi, 40))
    sweep(arc, z + .1, z + hh + .1, .14, M_LINEN, M_LINEN)
    rbox(x, y, z + .21, .78, .78, .22, M_LINEN, rot=rot)   # V35-C: seat bears on the plinth (V34 floated 0.09 m)
    cylinder(x, y, z, z + .1, .3, .32, M_OAK, n=24)
component("OAK-GR-FURN-CHAIRS", "Sculpted tub lounge chairs")
for (x, y, rot) in [(-2.5, 1.9, math.radians(-60)), (2.5, 1.9, math.radians(-120))]:
    tub_chair(x, y, rot + math.pi)
component("OAK-GR-FURN-SIDE", "Oak side tables, console and planters")
for (x, y) in [(-3.2, 5.6), (3.2, 5.6)]:
    cylinder(x, y, 0, .55, .22, .22, M_OAK, n=20)
rbox(RUG_C[0], RUG_C[1] + 2.75, .38, 3.2, .45, .76, M_OAK, rot=0.)
for (x, y) in [(-3.6, 10.2), (5.8, 8.4)]:
    cylinder(x, y, 0, .7, .45, .32, M_PLANTER, n=22)
component("OAK-GR-FURN-PENDANTS", "Handwoven rattan pendants")
for (x, y, z, r) in [(-.9, 4.3, 4.6, .55), (1.1, 3.8, 5.2, .7), (.2, 5.8, 4.3, .45)]:
    sphere(x, y, z, r, M_RATTAN, nu=28, nv=16, sz=.85)
    sphere(x, y, z, .09, M_BULB)
    zc = vault_z(x, y)
    cylinder(x, y, z + r * .85, zc, .006, .006, M_BLACK, n=6, cap=False)
component("OAK-GR-FURN-BOOKS", "Books on console")
for k in range(14):
    hb = .15 + .05 * (k % 3)
    box(RUG_C[0] - 1.3 + k * .07, RUG_C[1] + 2.75, .76 + hb / 2, .05, .22, hb, M_BOOKS)   # V35-C: stand on the console top

# --- Wing interiors (V35-C: replaces the V34 provisional beds / spa plinth)
mesh.group("Wing interiors | kitchen, dining, library, wellness, suites, bathrooms, gallery", "OAK-INT-WING")
def tang(b): return bth(b) + math.pi / 2          # rotation aligning local x with the wing arc
def radrot(b): return bth(b)                          # rotation aligning local x radially (toward arrival)
def bx(b, r, z, w, d, h, m, rot=None, radial=False):
    p = pol(b, r); box(p[0], p[1], z + h / 2, w, d, h, m, rot=(radrot(b) if radial else tang(b)) if rot is None else rot)
def rb(b, r, z, w, d, h, m, radial=False, r_=.04):
    p = pol(b, r); rbox(p[0], p[1], z + h / 2, w, d, h, m, rot=radrot(b) if radial else tang(b))

def chair(b, r, z, face, m_seat=M_LINEN, m_frame=M_OAK):
    """Dining chair with four legs; face = rotation the sitter faces."""
    p = pol(b, r); c_, s_ = math.cos(face), math.sin(face)
    for ox, oy in ((.2, .2), (.2, -.2), (-.2, .2), (-.2, -.2)):
        box(p[0] + ox * c_ - oy * s_, p[1] + ox * s_ + oy * c_, z + .21, .035, .035, .42, m_frame)
    box(p[0], p[1], z + .45, .48, .48, .06, m_seat, rot=face)
    box(p[0] - .23 * c_, p[1] - .23 * s_, z + .72, .05, .46, .5, m_frame, rot=face)

def bed(b, r, level, w=2.0, head_to_arrival=True):
    z = LEVEL_Z[level]; th = bth(b); d = np.array([math.cos(th), math.sin(th)]) * (1 if head_to_arrival else -1)
    p = pol(b, r); rot = th
    rbox(p[0], p[1], z + .17, 2.2, w + .1, .34, M_OAK, rot=rot)                     # platform
    rbox(p[0] - d[0] * .05, p[1] - d[1] * .05, z + .47, 2.05, w, .26, M_LINEN_W, rot=rot)   # mattress
    hb = p + d * 1.12
    box(hb[0], hb[1], z + .6, .1, w + .5, 1.2, M_FLUTED_OAK, rot=rot)                 # fluted headboard
    for o in (-.45, .45):
        q = p + d * .8 + np.array([-d[1], d[0]]) * o * w / 1.6
        rbox(q[0], q[1], z + .66, .4, .62, .16, M_LINEN_W, rot=rot)                     # pillows
    for o in (-1, 1):
        q = p + d * .85 + np.array([-d[1], d[0]]) * o * (w / 2 + .45)
        rbox(q[0], q[1], z + .27, .45, .5, .54, M_OAK, rot=rot)                         # nightstands
        sphere(q[0], q[1], z + .54 + .17, .16, M_CERAMIC, sz=1.1)                       # lamp
        cylinder(q[0], q[1], z + .54 + .3, z + .54 + .52, .2, .14, M_LINEN, n=16)     # linen shade
    q = p - d * 1.35
    rbox(q[0], q[1], z + .22, .45, w, .44, M_LINEN, rot=rot)                            # bench at foot

def vanity(b, r, level, w=1.6, radial=False, double=False):
    z = LEVEL_Z[level]
    bx(b, r, z + .3, w, .55, .55, M_FLUTED_OAK, radial=radial)                          # floating oak drawers
    bx(b, r, z + .85, w + .06, .58, .05, M_LIMESTONE_BATH, radial=radial)               # honed limestone top
    for o in ((-w / 4, w / 4) if double else (0.,)):
        rot = radrot(b) if radial else tang(b); p = pol(b, r) + o * np.array([math.cos(rot), math.sin(rot)])
        cylinder(p[0], p[1], z + .9, z + 1.02, .2, .18, M_CERAMIC, n=24)               # vessel basin
        cylinder(p[0], p[1], z + .9, z + 1.2, .012, .012, M_BRONZE, n=8)               # bronze tap

def mirror_on(b, r, level, w=1.4, radial=False):
    z = LEVEL_Z[level]
    bx(b, r, z + 1.1, w + .06, .03, .96, M_BRONZE, radial=radial)
    bx(b, r - .02, z + 1.13, w, .02, .9, M_MIRROR, radial=radial)

def shower(b, r, level, w=1.4, d=1.2):
    z = LEVEL_Z[level]
    bx(b, r, z, w, d, .03, M_LIMESTONE_BATH)                                             # stone floor tray
    bx(b, r + d / 2 - .03, z + .03, w, .02, 2.3, M_ZELLIGE)                              # zellige back wall
    bx(b, r - d / 2 + .02, z + .03, w * .6, .012, 2.0, M_GLASS)                          # glass screen
    p = pol(b, r); cylinder(p[0], p[1], z + 2.22, z + 2.25, .15, .15, M_BRONZE, n=20)  # rain head

def wc(b, r, level, radial=False):
    z = LEVEL_Z[level]
    bx(b, r + .05, z, .52, .12, 1.1, M_LIMESTONE_BATH, radial=radial)                   # in-wall cistern panel
    rb(b, r - .2, z + .2, .38, .55, .35, M_CERAMIC, radial=radial)                       # wall-hung pan

def tub(b, r, level, radial=False):
    z = LEVEL_Z[level]
    rb(b, r, z, 1.8, .85, .58, M_LIMESTONE_BATH, radial=radial)                         # carved stone tub
    p = pol(b, r); cylinder(p[0], p[1], z, z + 1.05, .02, .02, M_BRONZE, n=8)          # floor-mount filler

def shelves(b0, b1, r, level, h=3.0, depth=.38):
    z = LEVEL_Z[level]
    pts = arc_pts(b0, b1, r)
    sweep(pts, z, z + h, depth, M_OAK, M_OAK)
    n = int(abs(b1 - b0) * r * math.pi / 180 / .9)
    g = np.random.default_rng(int(abs(b0) * 100))
    for k in range(n):
        bb = b0 + (b1 - b0) * (k + .5) / n
        for sh in range(1, int(h / .38)):
            hb = .22 + .1 * g.random()
            bx(bb, r - depth / 2 - .08, z + sh * .38 - .19 + .02, .75, .2, hb, M_BOOKS)

# Dining room (bearing 17-29 deg): oak table for ten, radial axis, chairs with legs (V34 chair backs were
# offset to the wrong side and floated without legs)
component("OAK-DIN-TABLE", "Dining table, solid oak, 3.6 x 1.15 m", room="G07")
DIN_B, DIN_R = 23.5, 25.6
bx(DIN_B, DIN_R, .72, 3.6, 1.15, .05, M_OAK, radial=True)
for o in (-1.1, 1.1):
    q = pol(DIN_B, DIN_R + o); box(q[0], q[1], .36, .12, .9, .72, M_OAK, rot=radrot(DIN_B))
component("OAK-DIN-CHAIRS", "Dining chairs (10)", room="G07")
thD = radrot(DIN_B); ax_ = np.array([math.cos(thD), math.sin(thD)]); nx_ = np.array([-ax_[1], ax_[0]])
for k in range(4):
    for sg in (-1, 1):
        q = pol(DIN_B, DIN_R) + ax_ * (-1.26 + .84 * k) + nx_ * sg * .9
        face = math.atan2(-nx_[1] * sg, -nx_[0] * sg); pb = q
        cc, ss = math.cos(face), math.sin(face)
        for ox, oy in ((.2, .2), (.2, -.2), (-.2, .2), (-.2, -.2)):
            box(pb[0] + ox * cc - oy * ss, pb[1] + ox * ss + oy * cc, .21, .035, .035, .42, M_OAK)
        box(pb[0], pb[1], .45, .48, .48, .06, M_LINEN, rot=face)
        box(pb[0] - .23 * cc, pb[1] - .23 * ss, .72, .05, .46, .5, M_OAK, rot=face)
for sg in (-1, 1):
    q = pol(DIN_B, DIN_R) + ax_ * sg * 2.15; face = math.atan2(-ax_[1] * sg, -ax_[0] * sg); cc, ss = math.cos(face), math.sin(face)
    for ox, oy in ((.2, .2), (.2, -.2), (-.2, .2), (-.2, -.2)):
        box(q[0] + ox * cc - oy * ss, q[1] + ox * ss + oy * cc, .21, .035, .035, .42, M_OAK)
    box(q[0], q[1], .45, .48, .48, .06, M_LINEN, rot=face)
    box(q[0] - .23 * cc, q[1] - .23 * ss, .72, .05, .46, .5, M_OAK, rot=face)
component("OAK-DIN-LIGHT", "Linear bronze pendant", room="G07")
bx(DIN_B, DIN_R, 1.95, 2.6, .12, .06, M_BRONZE, radial=True)
for o in (-1.1, 1.1):
    q = pol(DIN_B, DIN_R + o); cylinder(q[0], q[1], 2.01, CEIL_H[0], .005, .005, M_BLACK, n=6, cap=False)
component("OAK-DIN-SIDEBOARD", "Fluted oak sideboard with travertine top", room="G07")
bx(22.5, rout_b(22.5) - .32, 0, 2.4, .5, .82, M_FLUTED_OAK)
bx(22.5, rout_b(22.5) - .32, .82, 2.45, .52, .04, M_TRAV_IN)

# Kitchen (bearing 29-37.8 deg): radial island, perimeter run on the guest-suite partition, pantry wall
KB = 33.4
component("OAK-KIT-ISLAND", "Kitchen island, fluted oak with leathered quartzite, 4.6 x 1.2 m", room="G08")
bx(KB, 25.2, 0, 4.6, 1.1, .88, M_FLUTED_OAK, radial=True)
bx(KB, 25.2, .88, 4.7, 1.25, .05, M_KITCHEN_STONE, radial=True)
q = pol(KB, 25.2 - 1.2); cylinder(q[0], q[1], .93, 1.25, .012, .012, M_BRONZE, n=8)   # prep tap
for k in range(3):
    th_ = radrot(KB); q = pol(KB, 24.0 + 1.1 * k) + np.array([-math.sin(th_), math.cos(th_)]) * .95
    cylinder(q[0], q[1], 0, .62, .03, .03, M_BRONZE, n=8); cylinder(q[0], q[1], .62, .7, .22, .22, M_LINEN, n=18)   # counter stools
component("OAK-KIT-RUN", "Perimeter run: base units, quartzite counter, range, bronze hood, sink", room="G08")
KR_B = 36.75   # units 0.6 m deep off the partition face
for (r0, r1) in [(rin_b(KR_B) + 1.8, rout_b(KR_B) - .3)]:
    L = r1 - r0; rc = (r0 + r1) / 2
    bx(KR_B, rc, 0, L, .6, .88, M_FLUTED_OAK, radial=True)
    bx(KR_B, rc, .88, L + .02, .64, .04, M_KITCHEN_STONE, radial=True)
    bx(KR_B + .35, rc, .92, L, .02, .7, M_ZELLIGE, radial=True)                          # backsplash
    bx(KR_B, rc - 1.6, .92, .9, .6, .04, M_BLACK, radial=True)                            # induction range
    bx(KR_B + .1, rc - 1.6, 1.9, 1.0, .45, .9, M_BRONZE, radial=True)                     # bronze hood
    bx(KR_B, rc + 1.4, .86, .8, .45, .02, M_BRONZE, radial=True)                          # integrated sink
    bx(KR_B, r1 - .9, 0, 1.8, .6, 2.6, M_FLUTED_OAK, radial=True)                         # tall units
component("OAK-KIT-PANTRY", "Pantry wall: tall fluted oak units", room="G08")
bx(29.0 + .9, (rin_b(29) + 6.2 + rout_b(29)) / 2, 0, rout_b(29) - rin_b(29) - 6.4, .6, 2.6, M_FLUTED_OAK, radial=True)
component("OAK-KIT-BREAKFAST", "Breakfast table at pond glazing", room="G08")
p = pol(33.4, rin_b(33.4) + 1.6); cylinder(p[0], p[1], 0, .72, .05, .05, M_BRONZE, n=10); cylinder(p[0], p[1], .72, .75, .55, .55, M_TRAV_IN, n=28)
for k in range(3):
    a_ = 2 * math.pi * k / 3; q = p + .85 * np.array([math.cos(a_), math.sin(a_)])
    cylinder(q[0], q[1], 0, .45, .2, .2, M_OAK, n=16)

# Library and creative studio (bearing -35.5 to -17 deg)
component("OAK-LIB-SHELVES", "Library shelving arc with books", room="G03")
shelves(-34.6, -22.5, rout_b(-28) - .25, 0)
component("OAK-LIB-DESK", "Studio desk and chair", room="G03")
bx(-27.5, 24.3, .72, 2.2, .9, .05, M_OAK)
for o in (-.95, .95):
    q = pol(-27.5, 24.3) + o * np.array([math.cos(tang(-27.5)), math.sin(tang(-27.5))]); box(q[0], q[1], .36, .06, .8, .72, M_OAK, rot=tang(-27.5))
chair(-27.5, 25.2, 0, radrot(-27.5) + math.pi)
component("OAK-LIB-LOUNGE", "Reading chairs by the pond glazing", room="G03")
tub_chair(*pol(-31.0, rin_b(-31) + 1.4), radrot(-31) + math.pi)
tub_chair(*pol(-26.0, rin_b(-26) + 1.4), radrot(-26) + math.pi)

# Powder room
component("OAK-BATH-G-PWDR-FIX", "Powder room fixtures", room="G04")
vanity(-19.5, rout_b(-19.5) - .33, 0, w=1.1); mirror_on(-19.5, rout_b(-19.5) - .03, 0, w=.9); wc(-20.8, rout_b(-19) - 2.2, 0, radial=True)

# Wellness sanctuary (bearing < -35.5 deg): raised plunge pool, steam room, treatment plinth
component("OAK-WEL-PLUNGE", "Plunge pool, honed limestone, 3.2 x 2.0 m", room="G05")
WB = -51.0; WR = (rin_b(WB) + rout_b(WB)) / 2
rb(WB, WR, 0, 3.2, 2.0, .62, M_LIMESTONE_BATH, radial=True)
p = pol(WB, WR); box(p[0], p[1], .585, 2.9, 1.7, .01, M_WATER, rot=radrot(WB))
component("OAK-WEL-STEAM", "Steam room: glass enclosure, limestone bench", room="G05")
SB = -47.0; SR = rin_b(SB) + 3.0
bx(SB, SR, 0, 2.2, 2.0, .03, M_LIMESTONE_BATH)
bx(SB, SR - 1.0, .03, 2.2, .012, 2.4, M_GLASS); bx(SB, SR + 1.0, .03, 2.2, .012, 2.4, M_GLASS)
bx(SB, SR, 2.43, 2.2, 2.0, .04, M_LIMESTONE_BATH)
bx(SB, SR + .7, .0, 2.0, .45, .45, M_LIMESTONE_BATH)
component("OAK-WEL-PLINTH", "Treatment plinth", room="G05")
rb(-53.0, rin_b(-53) + 4.0, 0, 2.0, .8, .65, M_TRAV_IN, radial=True)
component("OAK-BATH-G-WELL-FIX", "Wellness bathroom fixtures", room="G06")
shower(-43.3, rout_b(-43) - .8, 0, w=1.3, d=1.4); vanity(-38.8, rout_b(-39) - .33, 0, w=1.2); mirror_on(-38.8, rout_b(-39) - .03, 0, w=1.0)
wc(-38.0, rout_b(-41) - 2.3, 0, radial=True)

# Guest suite 1 (ground, bearing > 37.8 deg)
component("OAK-GST1-BED", "Guest suite 1 bed and nightstands", room="G09")
bed(49.5, rout_b(49.5) - 3.2, 0, w=1.8)
component("OAK-BATH-G-GST1-FIX", "Guest suite 1 bathroom fixtures", room="G10")
shower(43.6, rout_b(43.6) - .8, 0, w=1.2, d=1.3); vanity(41.0, rout_b(41) - .33, 0, w=1.2); mirror_on(41.0, rout_b(41) - .03, 0, w=1.0)
wc(40.4, rout_b(42) - 2.4, 0, radial=True)

# Primary suite (upper, bearing < -31.5 deg)
component("OAK-PRI-BED", "Primary bed (2.0 m), fluted headboard, nightstands, bench", room="U01")
bed(-36.8, rout_b(-36.8, 1) - 3.0, 1, w=2.0)
component("OAK-PRI-LOUNGE", "Primary lounge chairs facing the pond", room="U01")
tub_chair(*pol(-38.5, rin_b(-38.5, 1) + 1.5), radrot(-38.5) + math.pi, z=FTF)
tub_chair(*pol(-34.5, rin_b(-34.5, 1) + 1.5), radrot(-34.5) + math.pi, z=FTF)
component("OAK-PRI-BATH-FIX", "Primary bathroom: carved stone tub, double vanity, mirror", room="U02")
tub(-52.5, rin_b(-52.5, 1) + 3.2, 1, radial=False)
vanity(-48.5, 25.0, 1, w=2.4, radial=True, double=True)
bx(-48.5 - .9, 25.0, FTF + 1.0, 2.4, .04, 1.0, M_MIRROR, radial=True)
component("OAK-PRI-DRESS", "Primary dressing: fluted oak wardrobes along partition", room="U02")
L_ = rout_b(-42, 1) - .4 - (rin_b(-42, 1) + 5.0)
bx(-42.0 - 1.0, (rin_b(-42, 1) + 5.0 + rout_b(-42, 1) - .4) / 2 - 1.4, FTF, L_ - 2.8, .6, 2.6, M_FLUTED_OAK, radial=True)
component("OAK-BATH-U-PRI-SHWR-FIX", "Primary shower and WC fixtures", room="U02")
shower(-43.6, rout_b(-43.6, 1) - .8, 1, w=1.2, d=1.4); wc(-44.0, rout_b(-44, 1) - 2.7, 1, radial=True)

# Media lounge (upper, bearing -31.5 to -20 deg)
component("OAK-MED-SOFA", "Media lounge sofa and screen wall", room="U03")
p = pol(-25.8, rout_b(-25.8, 1) - 3.3); curved_sofa(p[0], p[1], 1.3, 310, 410, z=FTF)
bx(-25.8, rout_b(-25.8, 1) - .25, FTF + .5, 3.2, .3, 2.2, M_FLUTED_OAK)
bx(-25.8, rout_b(-25.8, 1) - .42, FTF + 1.0, 2.2, .04, 1.25, M_BLACK)

# Gallery and landing (upper, bearing -20 to 31.5 deg): plinths, sculpture, benches, works on the arrival wall
component("OAK-GAL-ART", "Gallery: limestone plinths, basalt sculpture, oak benches, works on linen", room="U04")
for k, b in enumerate([-12., -5., 5., 12.]):
    r_ = rout_b(b, 1) - 1.0
    bx(b, r_, FTF, .5, .5, 1.0, M_LIMESTONE_BATH)
    p = pol(b, r_)
    if k % 2: sphere(p[0], p[1], FTF + 1.0 + .26, .26, M_BASALT, nu=24, nv=14, sz=1.0)
    else: rbox(p[0], p[1], FTF + 1.0 + .3, .3, .22, .6, M_BASALT, rot=tang(b))
for b in (-8.5, 8.5):
    rb(b, rout_b(b, 1) - 1.4, FTF, 1.8, .45, .44, M_OAK)
for b in (-15., -8.5, 0., 8.5, 15.):
    bx(b, rout_b(b, 1) - .03, FTF + 1.0, 1.4, .04, 1.6, M_CANVAS)

# Guest suites 2 and 3 (upper, east)
component("OAK-GST2-BED", "Guest suite 2 bed and nightstands", room="U05")
bed(41.0, rout_b(41, 1) - 5.6, 1, w=1.8)
component("OAK-BATH-U-GST2-FIX", "Guest suite 2 bathroom fixtures", room="U06")
shower(37.6, rout_b(37.6, 1) - .8, 1, w=1.2, d=1.3); vanity(34.4, rout_b(34.4, 1) - .33, 1, w=1.2); mirror_on(34.4, rout_b(34.4, 1) - .03, 1, w=1.0)
wc(34.4, rout_b(36, 1) - 2.6, 1, radial=True)
component("OAK-GST3-BED", "Guest suite 3 bed and nightstands", room="U07")
bed(53.0, 24.6, 1, w=1.8)
component("OAK-BATH-U-GST3-FIX", "Guest suite 3 bathroom fixtures", room="U08")
shower(48.4, 28.5, 1, w=1.0, d=1.2); vanity(46.6, 26.75, 1, w=1.0, radial=True); wc(46.4, 28.7, 1, radial=True)

# ---------------------------------------------------------------- landscape
mesh.group("Landscape | terraces and paving", "OAK-LND-PAVE")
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
# V35-C natural swimming pond zoning: the submerged wall sits on the f_pond contour that splits the
# open-water surface into equal swim and regeneration areas (typical 1:1 ratio for unchlorinated
# biological filtration; confirm with a pond engineer). Solved deterministically.
POND_SHELF_TOP, POND_SHELF_FLOOR, POND_SWIM_FLOOR = -.52, -1.00, -2.42
POND_WALL_TOP = WATER_Z - .35
def _pond_area(fn, step=.1):
    xs = np.arange(-25, 27, step) + step / 2; ys = np.arange(10, 40, step) + step / 2
    X, Y = np.meshgrid(xs, ys, indexing="ij"); return float((fn(np.stack([X, Y], -1)) > 0).sum() * step * step)
POND_WATER_AREA = _pond_area(lambda xy: f_pond(xy) + .9)
lo, hi = .5, 7.
for _ in range(30):
    mid = (lo + hi) / 2
    if _pond_area(lambda xy: f_pond(xy) - mid) > .5 * POND_WATER_AREA: lo = mid
    else: hi = mid
FP_WALL = (lo + hi) / 2
POND_SWIM_AREA = _pond_area(lambda xy: f_pond(xy) - FP_WALL)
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
        # V35-C natural swimming pond: planted regeneration shelf (water 0.10-0.58 m) to the
        # submerged stone wall, then a 2.0 m deep swim zone (V34 was one continuous bowl)
        elif fp <= FP_WALL: h = POND_SHELF_TOP - (POND_SHELF_TOP - POND_SHELF_FLOOR) * min(1., fp / FP_WALL) ** .8
        else: h = POND_SWIM_FLOOR
    # distant hills / Black Mountain-like massif (synthetic, not surveyed)
    if r > 300:
        k = min(1, (r - 300) / 900)
        ang = math.atan2(y - 8, x)
        ridge = (0.55 + .45 * math.sin(ang * 3 + 1.2)) * (0.6 + .4 * math.sin(ang * 7.3 + .3))
        h += k * k * (60 + 380 * ridge) * (1 + .25 * math.sin(r / 260))
    return h

mesh.group("Landscape | terrain, pond basin and hills", "OAK-LND-TERR")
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

mesh.group("Landscape | pond water", "OAK-POND-WATER")
region_surface(lambda xy: f_pond(xy) + .9, lambda x, y: WATER_Z, M_WATER, -25, 27, 10, 40, cell=.4, smooth=False)

mesh.group("Landscape | boulders and waterfall", "OAK-LND-ROCK")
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
mesh.group("Landscape | pond coping", "OAK-POND-COPE")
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

def oak_tree(x, y, z, height, seed, m_leaf=M_LEAF_OAK, spread=1.0, leaf_size=.55, density=1.0, m_bark=None):
    m_bark = M_BARK if m_bark is None else m_bark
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
        tube(pts, rad, m_bark, n=8 if level < 2 else 5)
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

PLANTING = []   # V35-C planting register: species, role, position, size (see estate_data.SPECIES)
def plant(species, x, y, z, size, zone):
    PLANTING.append(dict(species=species, x=round(float(x), 2), y=round(float(y), 2), z=round(float(z), 2), size_m=round(float(size), 2), zone=zone))

mesh.group("Landscape | coast live oaks", "OAK-VEG-QUAG")
for k, (x, y, h) in enumerate([(-31, 14, 11), (27, 21, 12.5), (-22, 37, 10), (35, 4, 10.5), (-38, -6, 9.5), (20, 44, 11), (-6, 46, 9), (40, 30, 11), (-45, 26, 12)]):
    plant("Quercus agrifolia", x, y, terrain_h(x, y), h, "oak woodland (retained character trees)")
    if VEG: oak_tree(x, y, terrain_h(x, y), h, 500 + k)
mesh.group("Landscape | Engelmann oaks and western sycamores", "OAK-VEG-TREES")
# V35-C: Mediterranean olives replaced with Engelmann oak (native to inland San Diego County)
for k, (x, y) in enumerate([(-17.5, 13.5), (16.8, 13.2), (-9, 17.6)]):
    plant("Quercus engelmannii", x, y, -.04, 6.5, "terrace specimen")
    if VEG: oak_tree(x, y, -.04, 6.5, 900 + k, M_LEAF_ENGELMANN, spread=1.15, leaf_size=.38, density=.85)
for k, (x, y, h) in enumerate([(15.8, 36.8, 13.5), (-15.5, 34.5, 12.0), (24.5, 30.5, 11.0)]):
    plant("Platanus racemosa", x, y, terrain_h(x, y), h, "pond margin riparian")
    if VEG: oak_tree(x, y, terrain_h(x, y), h, 960 + k, M_LEAF_SYCAMORE, spread=.85, leaf_size=.6, density=.9, m_bark=M_BARK_SYCAMORE)
mesh.group("Interior | potted toyon", "OAK-INT-PLANT")
for k, (x, y) in enumerate([(-3.6, 10.2), (5.8, 8.4)]):
    plant("Heteromeles arbutifolia (container)", x, y, .65, 2.4, "great room planter")
    if VEG: oak_tree(x, y, .65, 2.4, 950 + k, M_LEAF_TOYON, spread=1.1, leaf_size=.2, density=.6)
mesh.group("Landscape | native chaparral and coastal sage scrub", "OAK-VEG-SCRUB")
SCRUB = [  # species, material, weight, radius range, height range
    ("Heteromeles arbutifolia", M_LEAF_TOYON, .14, (1.1, 1.7), (1.8, 2.8)),
    ("Rhus integrifolia", M_LEAF_LEMONADE, .12, (1.0, 1.6), (1.4, 2.2)),
    ("Arctostaphylos glauca", M_LEAF_MANZANITA, .14, (.8, 1.3), (1.1, 1.9)),
    ("Artemisia californica", M_LEAF_SAGEBRUSH, .22, (.5, .9), (.8, 1.2)),
    ("Salvia mellifera", M_LEAF_BLACKSAGE, .2, (.5, .9), (.8, 1.3)),
    ("Eriogonum fasciculatum", M_LEAF_BUCKWHEAT, .18, (.4, .7), (.5, .8)),
]
W_ = np.cumsum([sp[2] for sp in SCRUB]); W_ /= W_[-1]
g = np.random.default_rng(7)
placed = 0
while placed < 140:
    x, y = g.uniform(-55, 55), g.uniform(-25, 55)
    xy = np.array([[x, y]])
    if f_ground(xy)[0] > -1 or PAVE(xy)[0] > -.6 or f_pond(xy)[0] > -1.2: continue
    if f_band(xy, SPAN_G + .3, -6, 2)[0] > 0: continue
    sp = SCRUB[int(np.searchsorted(W_, g.random()))]
    r_, h_ = g.uniform(*sp[3]), g.uniform(*sp[4])
    plant(sp[0], x, y, terrain_h(x, y), r_ * 2, "coastal sage scrub / chaparral")
    if VEG: shrub(x, y, r_, sp[1], 2000 + placed, h=h_)
    placed += 1
placed = 0
while placed < 1300:
    x, y = g.uniform(-40, 45), g.uniform(-14, 50)
    xy = np.array([[x, y]])
    if f_ground(xy)[0] > -.4 or PAVE(xy)[0] > -.3 or f_pond(xy)[0] > -.4: continue
    hh_ = g.uniform(.45, .9)
    if placed % 10 == 0: plant("Muhlenbergia rigens", x, y, terrain_h(x, y), hh_, "meadow drifts (1 in 10 clumps registered)")
    if VEG: grass_clump(x, y, terrain_h(x, y), 5000 + placed, n=40, h=hh_)
    placed += 1

mesh.group("Landscape | natural swimming pond zones and swim deck", "OAK-POND-ZONES")
component("OAK-POND-WALL", "Submerged dry-laid stone wall between swim and regeneration zones")
for xy, closed in loops(lambda q: f_pond(q) - FP_WALL, -30, 32, 8, 42):
    sweep(dedupe_path(xy), POND_SWIM_FLOOR, POND_WALL_TOP, .5, M_SUBMERGED_STONE, M_SUBMERGED_STONE, M_SUBMERGED_STONE)
# swim deck: thermally modified ash on bronze posts, from the terrace edge across the wall into the swim zone
ys_ = np.linspace(14, 30, 1601); fpx = f_pond(np.stack([np.zeros_like(ys_), ys_], -1))
Y_WALL = float(ys_[np.argmax(fpx > FP_WALL)])
DECK_Y0, DECK_Y1, DECK_W, DECK_TOP = 15.2, Y_WALL + 2.4, 2.4, -.04
component("OAK-POND-DECK", "Swim deck, 2.4 m wide, thermally modified ash")
for k in range(int((DECK_Y1 - DECK_Y0) / .15)):
    y_ = DECK_Y0 + .075 + k * .15
    box(0., y_, DECK_TOP - .02, DECK_W, .135, .04, M_DECK)
for yb in np.arange(DECK_Y0 + .4, DECK_Y1, 1.6):
    box(0., yb, DECK_TOP - .1, DECK_W, .08, .12, M_DECK)
    for xb in (-DECK_W / 2 + .1, DECK_W / 2 - .1):
        zf = terrain_h(xb, yb); cylinder(xb, yb, zf, DECK_TOP - .16, .05, .05, M_BRONZE, n=10)
component("OAK-POND-LADDER", "Bronze swim ladder into the swim zone")
for xl in (-.3, .3):
    tube([(xl, DECK_Y1 + .05, DECK_TOP + .9), (xl, DECK_Y1 + .25, DECK_TOP + .7), (xl, DECK_Y1 + .25, WATER_Z - 1.2)], np.full(3, .021), M_BRONZE, n=8)
for zr in np.arange(DECK_TOP - .35, WATER_Z - 1.2, -.28):
    box(0., DECK_Y1 + .25, zr, .6, .05, .03, M_BRONZE)
POND = dict(water_level_m=WATER_Z, water_surface_area_m2=round(POND_WATER_AREA, 1), swim_zone_area_m2=round(POND_SWIM_AREA, 1),
            regeneration_zone_area_m2=round(POND_WATER_AREA - POND_SWIM_AREA, 1),
            swim_zone_depth_m=round(WATER_Z - POND_SWIM_FLOOR, 2), regeneration_depth_m=[round(WATER_Z - POND_SHELF_TOP, 2), round(WATER_Z - POND_SHELF_FLOOR, 2)],
            submerged_wall_top_below_water_m=round(WATER_Z - POND_WALL_TOP, 2), wall_contour_field_value=round(FP_WALL, 4),
            deck={"y_m": [DECK_Y0, round(DECK_Y1, 2)], "width_m": DECK_W, "top_m": DECK_TOP})

mesh.group("Landscape | terrace furniture and planters", "OAK-LND-FURN")
component("OAK-TER-G-LOUNGERS", "Ground terrace sun loungers, teak with cushions")
for b in (-29., -25., -21.):
    r_ = rin_b(b) - 2.6; p = pol(b, r_); rot = radrot(b)
    box(p[0], p[1], .0 - .04 + .17, 2.0, .7, .1, M_TEAK, rot=rot)
    for o in (-.8, .8):
        q = p + o * np.array([math.cos(rot), math.sin(rot)]); box(q[0], q[1], -.04 + .06, .08, .66, .12, M_TEAK, rot=rot)
    rbox(p[0], p[1], -.04 + .28, 1.9, .66, .1, M_CUSHION_OUT, rot=rot)
component("OAK-TER-G-DINING", "Outdoor dining for eight under the east cantilever")
p = pol(27.5, rin_b(27.5) - 1.9); rot = tang(27.5)
box(p[0], p[1], -.04 + .73, 2.8, 1.05, .05, M_TEAK, rot=rot)
for o in (-1.1, 1.1):
    q = p + o * np.array([math.cos(rot), math.sin(rot)]); box(q[0], q[1], -.04 + .355, .1, .9, .71, M_TEAK, rot=rot)
for k in range(3):
    for sg in (-1, 1):
        q = p + (-.9 + .9 * k) * np.array([math.cos(rot), math.sin(rot)]) + sg * .85 * np.array([-math.sin(rot), math.cos(rot)])
        rbox(q[0], q[1], -.04 + .23, .5, .5, .46, M_TEAK, rot=rot)
component("OAK-TER-U-LOUNGE", "Upper terrace lounge chairs outside the primary suite")
for b in (-40., -35.):
    tub_chair(*pol(b, rin_b(b) - 1.3), radrot(b), z=FTF - .02)
component("OAK-TER-PLANTERS", "Limestone planters with native shrubs on the upper terraces")
for b in (-48., -30., 30., 48.):
    p = pol(b, rin_b(b) - .6); box(p[0], p[1], FTF - .02 + .3, 1.6, .6, .6, M_LIMESTONE_BATH, rot=tang(b))
    plant("Salvia mellifera (planter)", p[0], p[1], FTF + .58, .9, "upper terrace planter")
    for j in range(60 if VEG else 0):
        gg = np.random.default_rng(7100 + int(b) * 7 + j); d_ = gg.normal(0, 1, 3); d_[2] = abs(d_[2])
        leaf_card(np.array([p[0], p[1], FTF + .58]) + d_ / np.linalg.norm(d_) * np.array([.7, .25, .45]), .18, d_, M_LEAF_BLACKSAGE, 7100 + int(b) * 97 + j)

mesh.group("Landscape | pond regeneration zone planting", "OAK-VEG-POND")
g = np.random.default_rng(35)
placed, tries = 0, 0
while placed < 220 and tries < 20000:
    tries += 1
    x, y = g.uniform(-21, 23), g.uniform(14, 36)
    fp = float(f_pond(np.array([x, y])))
    if not (.35 < fp < FP_WALL - .35): continue
    if abs(x) < DECK_W / 2 + 1.0 and y < DECK_Y1 + 1.5: continue        # keep the swim access clear
    if y > 28 and -10 < x < 9: continue                                  # open beach on the north shore
    floor = terrain_h(x, y); depth = WATER_Z - floor
    if depth > .45 or placed % 3 == 0:
        sp, m_, h_, n_ = "Schoenoplectus californicus", M_BULRUSH, g.uniform(1.6, 2.3) + depth, 34
    elif placed % 3 == 1:
        sp, m_, h_, n_ = "Carex barbarae", M_SEDGE, .55 + depth, 30
    else:
        sp, m_, h_, n_ = "Anemopsis californica", M_YERBA_MANSA, .3 + depth, 0
    plant(sp, x, y, floor, h_, "pond regeneration zone")
    if VEG:
        if n_: grass_clump(x, y, floor, 9000 + placed, n=n_, h=h_, m=m_)
        else:
            for j in range(26):
                gg = np.random.default_rng(9000 + placed * 31 + j); d_ = gg.normal(0, 1, 3); d_[2] = abs(d_[2]) * .4
                leaf_card(np.array([x, y, WATER_Z + .12]) + d_ * np.array([.35, .35, .08]), .16, (0, 0, 1), m_, 9000 + placed * 131 + j)
    placed += 1

# ---------------------------------------------------------------- write
P = np.array(mesh.P, np.float32); N = np.array(mesh.N, np.float32); UV = np.array(mesh.UV, np.float32)
T = np.array(mesh.T, np.int32)
assert len(mesh.C) == len(mesh.T)
with open(OUT / "scene.bin", "wb") as f:
    f.write(struct.pack("4i", 0x4F414B34, len(P), len(T), len(MATS)))
    f.write(P.tobytes()); f.write(N.tobytes()); f.write(UV.tobytes()); f.write(T.tobytes())
# V35-C: group boundaries in the exact format models/v35-oak/extract.py derived from V34
(OUT / "groups.json").write_text(json.dumps([mesh.groups, MATS]))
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

# ---------------------------------------------------------------- V35-C records
def sha_file(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

# rooms: classified on a 0.05 m raster from the same fields that generate the slabs
RSTEP = .05
rxs = np.arange(-40, 40, RSTEP) + RSTEP / 2; rys = np.arange(-9, 20, RSTEP) + RSTEP / 2
RX, RY = np.meshgrid(rxs, rys, indexing="ij"); RXY = np.stack([RX, RY], -1)
RTH, RR = polar(RXY); RB = np.degrees(RTH) + 90
ELL = ell_s(RXY) <= 1
LEV_MASK = {0: f_ground(RXY) > 0, 1: f_upper(RXY) > 0}
BG = (math.degrees(-.62), math.degrees(.66)); BU = math.degrees(.55)
def bath_mask(entry):
    cid, lev, b0, b1, r0, r1 = entry[:6]
    return LEV_MASK[lev] & (RB >= b0) & (RB < b1) & (RR >= r0) & (RR < r1)
BM = {e[0]: bath_mask(e) for e in BATHS}
G_, U_ = LEV_MASK[0], LEV_MASK[1]
ROOM_MASKS = {
    "G01": G_ & ELL,
    "G04": BM["OAK-BATH-G-PWDR"], "G06": BM["OAK-BATH-G-WELL"], "G10": BM["OAK-BATH-G-GST1"],
    "U06": BM["OAK-BATH-U-GST2"], "U08": BM["OAK-BATH-U-GST3"],
}
taken = {0: ROOM_MASKS["G01"] | ROOM_MASKS["G04"] | ROOM_MASKS["G06"] | ROOM_MASKS["G10"], 1: ROOM_MASKS["U06"] | ROOM_MASKS["U08"]}
for rid, lev, lo_, hi_ in [("G05", 0, -99, BG[0]), ("G03", 0, BG[0], -17), ("G02", 0, -17, 17), ("G07", 0, 17, 29), ("G08", 0, 29, BG[1]), ("G09", 0, BG[1], 99),
                           ("U02", 1, -99, -42), ("U01", 1, -42, -BU), ("U03", 1, -BU, -20), ("U04", 1, -20, BU), ("U05", 1, BU, 45), ("U07", 1, 45, 99)]:
    ROOM_MASKS[rid] = LEV_MASK[lev] & ~taken[lev] & (RB >= lo_) & (RB < hi_)
from skimage import measure as _measure
def outline(mask):
    polys = []
    for c in _measure.find_contours(np.pad(mask, 1).astype(float), .5):
        xy = np.stack([rxs[0] + (c[:, 0] - 1) * RSTEP, rys[0] + (c[:, 1] - 1) * RSTEP], -1)
        if len(xy) < 8: continue
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]); n = max(8, int(L[-1] / .25))
        ss = np.linspace(0, L[-1], n); xy = np.stack([np.interp(ss, L, xy[:, 0]), np.interp(ss, L, xy[:, 1])], -1)
        polys.append(np.round(xy, 3).tolist())
    return polys
rooms = []
for rid in sorted(ROOM_MASKS):
    name, lev, finishes, ceiling = ED.ROOMS[rid]
    m_ = ROOM_MASKS[rid]
    cx_, cy_ = float(RX[m_].mean()), float(RY[m_].mean())
    rooms.append(dict(id=f"OAK-RM-{rid}", code=rid, name=name, level=("ground" if lev == 0 else "upper"), floor_z_m=LEVEL_Z[lev],
                      area_m2=round(float(m_.sum() * RSTEP * RSTEP), 2), centroid_xy=[round(cx_, 2), round(cy_, 2)],
                      ceiling=ceiling, finishes=finishes, boundary_polygons_xy=outline(m_)))
raster_total = float((LEV_MASK[0].sum() + LEV_MASK[1].sum()) * RSTEP * RSTEP)
rooms_total = sum(r["area_m2"] for r in rooms)
exterior = [
    dict(id="OAK-EXT-TER-U", name="Cantilevered upper terraces", area_m2=round(float(((f_terrace(RXY) > 0) & ~LEV_MASK[1]).sum() * RSTEP * RSTEP), 1), level="upper"),
    dict(id="OAK-EXT-POND-SWIM", name="Natural swimming pond, swim zone", area_m2=POND["swim_zone_area_m2"], level="grade"),
    dict(id="OAK-EXT-POND-REGEN", name="Natural swimming pond, regeneration zone", area_m2=POND["regeneration_zone_area_m2"], level="grade"),
]

def room_at(xy, lev):
    i = int((xy[0] - rxs[0]) / RSTEP + .5); j = int((xy[1] - rys[0]) / RSTEP + .5)
    votes = {}
    for di in range(-14, 15, 2):
        for dj in range(-14, 15, 2):
            ii, jj = i + di, j + dj
            if 0 <= ii < len(rxs) and 0 <= jj < len(rys):
                for rid, m_ in ROOM_MASKS.items():
                    if ED.ROOMS[rid][1] == lev and m_[ii, jj]: votes[rid] = votes.get(rid, 0) + 1
    return sorted(votes, key=lambda k: -votes[k])[:2]

openings, seen = [], {}
for o in OPENINGS:
    code = next((v for k, v in ED.OPENING_CODES.items() if o["kind"].startswith(k)), "OP")
    lv = {"ground": "G", "upper": "U", "roof": "R"}[o["level"]]
    b = o["bearing_deg"]; ref = "GR" if o["reference"] == "great-room" else "CR"
    oid = f"OAK-OP-{lv}-{code}-{ref}{'W' if b < 0 else 'E'}{abs(b):05.1f}"
    seen[oid] = seen.get(oid, 0) + 1
    if seen[oid] > 1: oid += f"-{seen[oid]}"
    lev = 1 if o["level"] == "upper" else 0
    openings.append(dict(id=oid, **o, rooms=[f"OAK-RM-{r}" for r in room_at(o["centre_xy"], lev)] if o["level"] != "roof" else ["OAK-RM-G01"],
                         assembly=ED.OPENING_SPECS.get(o["spec"], {})))

P = np.array(mesh.P, np.float32); N = np.array(mesh.N, np.float32); UV = np.array(mesh.UV, np.float32)
T = np.array(mesh.T, np.int32)
comp_ids = np.array([c or "OAK-UNASSIGNED" for c in mesh.C])
components = []
order = list(dict.fromkeys(comp_ids.tolist()))
tri_area = .5 * np.linalg.norm(np.cross(P[T[:, 1]].astype(np.float64) - P[T[:, 0]], P[T[:, 2]].astype(np.float64) - P[T[:, 0]]), axis=1)
for cid in order:
    idx = np.flatnonzero(comp_ids == cid)
    br = np.flatnonzero(np.diff(idx) > 1)
    runs = [[int(idx[s_]), int(idx[e_]) + 1] for s_, e_ in zip(np.r_[0, br + 1], np.r_[br, len(idx) - 1])]
    vv = P[np.unique(T[idx, :3])]
    meta = COMPONENTS.get(cid, {"label": cid, "group": None})
    components.append(dict(id=cid, **meta, triangles=int(len(idx)), triangle_runs=runs, surface_area_m2=round(float(tri_area[idx].sum()), 3),
                           bbox_min=np.round(vv.min(0), 3).tolist(), bbox_max=np.round(vv.max(0), 3).tolist(),
                           materials=sorted({MATS[m]["name"] for m in np.unique(T[idx, 3])})))

materials = []
for i, m in enumerate(MATS):
    spec = dict(ED.MATERIAL_SPECS.get(m["name"], {}))
    lum = .2126 * m["base"][0] + .7152 * m["base"][1] + .0722 * m["base"][2]
    materials.append(dict(index=i, name=m["name"], render=dict(type=m["type"], base_rgb=list(m["base"]), roughness=m["rough"], metallic=m["metal"], emit=list(m["emit"])),
                          physical=spec, solar_reflectance_est=(round(lum, 3) if m["type"] in (0,) else None),
                          spec_status="reference values; replace with product data"))

program = {
    "id": "oak-sanctuary-estate", "identity": "bm-estate/oak-sanctuary", "revision": "V35-C organic production 1",
    "authority": "concept proposal; synthetic study; no parcel placement; no professional review",
    "units": "m", "axes": "X east-like, Y north-like, Z up; asset-local",
    "derived_from": {"source": "V34-ARCH 301b7e2 models/oak-sanctuary/v34/build_oak_v34.py", "adapter": "V35-A b1f90e9 models/v35-oak",
                     "engine": "V34-B ac9722f production/"},
    "enclosed_area_m2": {"ground_measured_from_triangles": round(ground_area, 2), "upper_measured_from_triangles": round(upper_area, 2),
                         "total": round(ground_area + upper_area, 2), "target": TARGET_TOTAL, "total_ft2": round((ground_area + upper_area) * 10.7639, 0),
                         "rooms_raster_total": round(rooms_total, 2), "raster_total": round(raster_total, 2)},
    "parameters": {"crescent_centre": C.tolist(), "r_inner_m": R_IN, "r_outer_m": R_OUT, "span_ground_deg": round(math.degrees(SPAN_G), 3),
                   "span_upper_deg": round(math.degrees(SPAN_U), 3), "great_room_ellipse_semi_axes_m": [G_A, G_B], "great_room_centre": G_C.tolist(),
                   "vault_spring_m": ELL_SPRING, "vault_crown_m": round(ELL_SPRING + 2.0, 2), "oculus_semi_axes_m": [round(G_A * OC_S, 2), round(G_B * OC_S, 2)],
                   "terrace_cantilever_m": 3.0, "upper_setback_m": 1.5, "pond_water_level_m": WATER_Z},
    "roof_assembly": {"definition": "single field f_roof = min(max(shell eave s<=1.27, wing band), oculus); soffit = vault (s<=1) blending to wing soffit over 1<s<=1.27 where the wing continues",
                      "south_gallery_X0": {"soffit_m": round(roof_soffit(0., -2.755), 3), "top_m": round(roof_top(0., -2.755), 3),
                                           "v34_separation_m": {"vertical": .635, "horizontal": .045}},
                      "fascia_segments": ROOF_FASCIA_SEGMENTS, "eave_window_m": ROOF_GRID},
    "rooms": [{k: r[k] for k in ("id", "name", "level", "area_m2")} for r in rooms],
    "exterior_spaces": exterior, "pond": POND,
    "counts": {"rooms": len(rooms), "openings": len(openings), "components": len(components), "planting_records": len(PLANTING)},
    "fixes_from_v34": [
        "south gallery roof junction closed: one continuous sedum top, cedar soffit and welded fascia (V35-E: 0.635 m / 0.045 m slot at X=0)",
        "wing roof no longer clipped at y=16 m by the triangulation window",
        "311 sub-threshold faces removed at source: marching-squares corner snapping, contour seam de-duplication, pole welding",
        "3 non-manifold wing-roof edges at X=0 removed (cuts landing exactly on grid corners)",
        "upper walls, pond-side spandrels and gallery bulkheads close to the roof soffit; drum glazing head meets the vault spring",
        "kitchen island no longer crosses the guest-suite partition (V34 overlap up to 0.80 m); dining chairs have legs and correctly placed backs",
        "sofa bolsters, tub-chair seats, books and ceramic vessel rest on their supports",
    ],
    "not_in_this_revision": ["garage and service court geometry", "structure, MEP, code compliance, Title 24 energy", "outdoor kitchen and fire features",
                             "terrain, orientation and hazard zone are synthetic: no survey, siting or fire-zone determination",
                             "renderer-specific textures (V34 path tracer) are not ported to Blender materials"],
    "mesh": {"vertices": int(len(P)), "triangles": int(len(T)), "materials": len(MATS), "groups": len(mesh.groups)},
    "materials": [m["name"] for m in MATS],
    "note": ED.REFERENCE_NOTE,
}
def dump(name, obj): (OUT / name).write_text(json.dumps(obj, indent=1) + "\n")
dump("rooms.json", {"rooms": rooms, "exterior_spaces": exterior, "raster_step_m": RSTEP})
dump("openings.json", {"openings": openings, "assemblies": ED.OPENING_SPECS})
dump("components.json", {"components": components, "groups": [g_[0] for g_ in mesh.groups]})
dump("materials.json", {"materials": materials, "note": ED.REFERENCE_NOTE})
dump("planting.json", {"records": PLANTING, "species": ED.SPECIES, "fire_note": ED.FIRE_NOTE,
                       "counts": {sp: sum(1 for r in PLANTING if r["species"] == sp) for sp in sorted({r["species"] for r in PLANTING})}})
dump("program.json", program)
print(json.dumps(program["enclosed_area_m2"]), program["mesh"], program["counts"])
