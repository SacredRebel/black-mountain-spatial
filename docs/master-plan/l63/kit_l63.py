"""L63 geometry kit: metric mesh building, plan-to-3D, and writers (GLB, OBJ, DXF, path-tracer scene).

Frame: metres, X east (right), Y north (back; drawings put the front at -Y), Z up.
glTF export converts to Y-up: (x, z, -y).  Everything here is deterministic.
"""
import json, math, struct
import numpy as np

PHI = (1 + 5 ** .5) / 2
GOLDEN_ANGLE = 137.50776405003785

# ------------------------------------------------------------------ materials
# type 0 principled, 1 thin glass, 2 water, 3 emissive, 4 foliage (alpha)
# tex ids are the procedural textures of render/pt.c (L06 V34 tracer)
MATERIALS = {
    "rammed_earth": dict(name="Stabilised rammed earth, local ochre strata", type=0, tex=12, base=(.70, .53, .38), rough=.92, bump=1.0,
                         spec="300-450 mm stabilised rammed earth (site soil + 6-8 % cement or lime, mix by test), insulated core where heated, sealed with silane"),
    "limestone": dict(name="Coursed warm limestone", type=0, tex=1, base=(.68, .58, .45), rough=.85, bump=1.0,
                      spec="Coursed sawn limestone veneer 100 mm on structural backing; lime mortar"),
    "lime": dict(name="Natural lime plaster, warm white", type=0, tex=2, base=(.86, .81, .71), rough=.9, bump=.6,
                 spec="Three-coat natural hydraulic lime render NHL 3.5, mineral limewash finish"),
    "cob": dict(name="Earth plaster over cob or straw bale", type=0, tex=2, base=(.72, .58, .43), rough=.95, bump=1.0,
                spec="Clay-sand-straw earth plaster 30-40 mm over straw bale or cob; lime finish where exposed to driving rain"),
    "oak_floor": dict(name="Wide-plank white oak floor", type=0, tex=3, base=(.52, .38, .24), rough=.45, bump=.6,
                      spec="FSC white oak 220 mm boards, oiled, on timber battens over insulated slab"),
    "cedar": dict(name="Western red cedar cladding and soffit", type=0, tex=9, base=(.50, .31, .17), rough=.65, bump=1.0,
                  spec="Western red cedar or thermally modified ash 19 x 90 mm on battens; class A assembly by fire-retardant treatment or rated backing (WUI)"),
    "glulam": dict(name="Glue-laminated Douglas fir", type=0, tex=3, base=(.66, .48, .30), rough=.55, bump=.4,
                   spec="Glulam GL24h Douglas fir, exposed, clear oil"),
    "terracotta": dict(name="Terracotta floor and roof tile", type=0, tex=5, base=(.66, .40, .26), rough=.7, bump=.4,
                       spec="Handmade terracotta 300 x 300 mm floor tile, sealed; roof: interlocking clay tile class A"),
    "travertine": dict(name="Honed travertine paving", type=0, tex=5, base=(.80, .71, .57), rough=.55, bump=.8,
                       spec="Honed, filled travertine 600 x 400 x 30 mm on mortar bed, slip rating R11 outside"),
    "glass": dict(name="Low-iron insulated glazing", type=1, tex=0, base=(.93, .97, .96), rough=0., bump=0.,
                  spec="Low-iron double or triple IGU, low-e, tempered or laminated as required; WUI: one pane tempered"),
    "bronze": dict(name="Dark bronze metal", type=0, tex=0, base=(.20, .13, .07), rough=.35, metal=.85, bump=0.,
                   spec="Thermally broken aluminium frames, anodised dark bronze; or bronze where touched"),
    "zinc": dict(name="Standing-seam zinc roof", type=0, tex=0, base=(.46, .48, .49), rough=.45, metal=.55, bump=0.,
                 spec="Pre-weathered zinc or Galvalume standing seam on class A underlayment, 25 mm seams at 430 mm"),
    "copper": dict(name="Patinated copper", type=0, tex=0, base=(.34, .52, .45), rough=.55, metal=.35, bump=0.,
                   spec="Pre-patinated copper sheet, standing seam or shingle; isolate from dissimilar metals"),
    "sedum": dict(name="Living sedum and native-grass roof", type=0, tex=4, base=(.30, .32, .16), rough=.95, scale=.5, bump=.6,
                  spec="Extensive green roof 120-150 mm substrate, drought-tolerant sedum and native bunchgrass, root barrier, irrigated establishment only"),
    "water": dict(name="Natural swimming water", type=2, tex=0, base=(1, 1, 1), rough=0., bump=1.,
                  spec="Natural pool: swim zone + planted regeneration zone (≈1:1), EPDM liner, no chlorine; or saline pool by engineer"),
    "poolbed": dict(name="Pool bed, river stone", type=0, tex=11, base=(.30, .27, .20), rough=.9, bump=1.,
                    spec="Graded river stone over protective fleece on liner"),
    "meadow": dict(name="Native meadow", type=0, tex=4, base=(.30, .30, .15), rough=.95, bump=1.,
                   spec="Native bunchgrass meadow: purple needlegrass, California fescue, deer grass"),
    "gravel": dict(name="Stabilised decomposed granite", type=0, tex=7, base=(.62, .53, .39), rough=.95, bump=1.,
                   spec="Stabilised DG 75 mm on compacted base, firm and stable for wheelchairs, 2 % max cross fall"),
    "boulder": dict(name="Granite boulder", type=0, tex=6, base=(.42, .38, .33), rough=.85, bump=1.,
                    spec="Site-won boulders, placed by machine; none moved from habitat areas"),
    "hills": dict(name="Chaparral hills (synthetic backdrop)", type=0, tex=14, base=(.30, .30, .20), rough=.95, bump=0.,
                  spec="Render backdrop only; not surveyed terrain"),
    "bark": dict(name="Oak bark", type=0, tex=10, base=(.25, .21, .17), rough=.9, bump=1., spec="Existing and planted trees"),
    "leaf_oak": dict(name="Coast live oak foliage", type=4, tex=0, base=(.10, .15, .055), rough=.7, aux=1., spec="Quercus agrifolia"),
    "leaf_olive": dict(name="Olive foliage", type=4, tex=0, base=(.20, .24, .14), rough=.7, aux=1., spec="Olea europaea (fruitless near paths)"),
    "leaf_sycamore": dict(name="Sycamore foliage", type=4, tex=0, base=(.17, .23, .08), rough=.7, aux=1., spec="Platanus racemosa (riparian)"),
    "linen": dict(name="Oat linen upholstery", type=0, tex=8, base=(.78, .70, .60), rough=.9, bump=.5, spec="Linen or hemp, natural dye"),
    "steel": dict(name="Blackened steel", type=0, tex=0, base=(.05, .05, .05), rough=.6, metal=.5, bump=0., spec="Weathering or blackened steel, sealed"),
    "polycarb": dict(name="Twin-wall greenhouse glazing", type=1, tex=0, base=(.90, .93, .90), rough=0., bump=0.,
                     spec="Tempered horticultural glass or 16 mm twin-wall polycarbonate (UV-stable)"),
    "thatch_reed": dict(name="Reed screen", type=0, tex=9, base=(.62, .50, .32), rough=.9, bump=1.,
                        spec="Harvested reed or willow screens; non-structural shade; fire-treated, away from 1.5 m zone"),
    "warm_light": dict(name="Warm interior light", type=3, tex=0, base=(0, 0, 0), rough=.6, emit=(26, 17, 8), spec="2700 K"),
}
MAT_KEYS = list(MATERIALS)


class Mesh:
    """Triangle mesh with materials and named objects (one object per architectural component)."""
    def __init__(s):
        s.P, s.N, s.UV, s.T, s.O = [], [], [], [], []  # T: (a,b,c,mat); O: object index per triangle
        s.objects, s.obj = [], 0
        s.used = set()
    def object(s, name, **props):
        s.objects.append(dict(name=name, **props)); s.obj = len(s.objects) - 1; return s.obj
    def v(s, p, n=(0, 0, 0), uv=(0, 0)):
        s.P.append(tuple(map(float, p))); s.N.append(tuple(map(float, n))); s.UV.append(tuple(map(float, uv))); return len(s.P) - 1
    def tri(s, a, b, c, m):
        s.T.append((a, b, c, MAT_KEYS.index(m))); s.O.append(s.obj); s.used.add(m)
    def quad(s, a, b, c, d, m): s.tri(a, b, c, m); s.tri(a, c, d, m)

    # ---- primitives
    def face(s, pts, m, uv=None):
        """Planar convex-or-simple polygon in 3D (CCW seen from outside). Triangulated by ear clipping in its own plane."""
        pts = np.asarray(pts, float)
        n = newell(pts)
        if np.linalg.norm(n) < 1e-9: return
        n = n / np.linalg.norm(n)
        u_ax = np.array([-n[1], n[0], 0.]) if abs(n[2]) < .9 else np.array([1., 0, 0])
        u_ax = u_ax - n * (u_ax @ n); u_ax /= np.linalg.norm(u_ax); v_ax = np.cross(n, u_ax)
        p2 = np.stack([pts @ u_ax, pts @ v_ax], 1)
        order = list(range(len(pts)))
        if signed_area(p2) < 0: p2 = p2[::-1]; order = order[::-1]
        if uv is None:
            v_up = np.array([0, 0, 1.]) if abs(n[2]) < .9 else np.array([0, 1., 0])
            uu = np.cross(v_up, n); uu /= np.linalg.norm(uu) + 1e-12; vv = np.cross(n, uu)
            uv = [(float(p @ uu), float(p @ vv)) for p in pts]
        ids = [s.v(pts[k], n, uv[k]) for k in range(len(pts))]
        for a, b, c in earclip(p2):
            s.tri(ids[order[a]], ids[order[b]], ids[order[c]], m)

    def slab(s, poly, z0, z1, m_top, m_side=None, m_bot=None):
        poly = ccw(poly); m_side = m_side or m_top; m_bot = m_bot or m_side
        s.face([(x, y, z1) for x, y in poly], m_top, uv=[(x, y) for x, y in poly])
        s.face([(x, y, z0) for x, y in poly[::-1]], m_bot)
        for i in range(len(poly)):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 1e-6: continue
            a, b, c, d = s.v((x0, y0, z0), (0, 0, 0), (0, z0)), s.v((x1, y1, z0), (0, 0, 0), (L, z0)), s.v((x1, y1, z1), (0, 0, 0), (L, z1)), s.v((x0, y0, z1), (0, 0, 0), (0, z1))
            s.quad(a, b, c, d, m_side)

    def wallseg(s, p, q, t, z0, z1, m_out, m_in=None, u0=0.):
        """Box wall centred on segment p-q, thickness t. Left side (looking p->q) gets m_in."""
        m_in = m_in or m_out
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = q - p; L = np.linalg.norm(d)
        if L < 1e-4 or z1 - z0 < 1e-4: return
        d /= L; nl = np.array([-d[1], d[0]])
        A, B = p - nl * t / 2, q - nl * t / 2   # right side
        C, D = q + nl * t / 2, p + nl * t / 2   # left side
        def vq(P0, P1, m, n):
            a = s.v((*P0, z0), (*n, 0), (u0, z0)); b = s.v((*P1, z0), (*n, 0), (u0 + L, z0))
            c = s.v((*P1, z1), (*n, 0), (u0 + L, z1)); e = s.v((*P0, z1), (*n, 0), (u0, z1)); s.quad(a, b, c, e, m)
        vq(A, B, m_out, -nl); vq(C, D, m_in, nl)
        s.face([(*A, z1), (*B, z1), (*C, z1), (*D, z1)], m_out)
        s.face([(*D, z0), (*C, z0), (*B, z0), (*A, z0)], m_out)
        s.face([(*B, z0), (*C, z0), (*C, z1), (*B, z1)], m_out)
        s.face([(*D, z0), (*A, z0), (*A, z1), (*D, z1)], m_out)

    def cyl(s, cx, cy, z0, z1, r0, r1, m, n=20, cap=True):
        th = np.linspace(0, 2 * math.pi, n + 1)
        ring0 = [s.v((cx + r0 * math.cos(t), cy + r0 * math.sin(t), z0), (math.cos(t), math.sin(t), 0), (t * r0, z0)) for t in th]
        ring1 = [s.v((cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1), (math.cos(t), math.sin(t), 0), (t * r1, z1)) for t in th]
        for i in range(n): s.quad(ring0[i], ring0[i + 1], ring1[i + 1], ring1[i], m)
        if cap and r1 > 0: s.face([(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in th[:-1]], m)

    def ellipsoid(s, cx, cy, cz, rx, ry, rz, m, nu=14, nv=8):
        th = np.linspace(0, 2 * math.pi, nu + 1); ph = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
        g = [[s.v((cx + rx * math.cos(p) * math.cos(t), cy + ry * math.cos(p) * math.sin(t), cz + rz * math.sin(p)),
                  (math.cos(p) * math.cos(t), math.cos(p) * math.sin(t), math.sin(p)), (t, p)) for p in ph] for t in th]
        for i in range(nu):
            for j in range(nv): s.quad(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1], m)

    def dome(s, cx, cy, z0, R, rise, m_out, m_in, t=.18, n=40, rings=12, oculus=0.):
        """Spherical cap shell, base radius R, rise above z0; optional oculus radius."""
        Rs = (R * R + rise * rise) / (2 * rise); zc = z0 + rise - Rs
        a_top = math.asin(min(1, oculus / Rs)) if oculus > 0 else 0.
        a_base = math.asin(min(1, R / Rs))
        for shell, sign, m in ((Rs, 1, m_out), (Rs - t, -1, m_in)):
            angs = np.linspace(a_top, a_base, rings + 1); th = np.linspace(0, 2 * math.pi, n + 1)
            g = [[s.v((cx + shell * math.sin(a) * math.cos(b), cy + shell * math.sin(a) * math.sin(b), zc + shell * math.cos(a)),
                      (sign * math.sin(a) * math.cos(b), sign * math.sin(a) * math.sin(b), sign * math.cos(a)), (b * R, a * Rs)) for b in th] for a in angs]
            for i in range(rings):
                for j in range(n):
                    q = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])
                    s.quad(*(q if sign > 0 else q[::-1]), m)
            if oculus <= 0 and sign > 0:
                c = s.v((cx, cy, zc + shell), (0, 0, 1), (0, 0))
                for j in range(n): s.tri(c, g[0][j], g[0][j + 1], m)
        if oculus > 0:  # oculus rim
            zr = zc + Rs * math.cos(a_top); s.cyl(cx, cy, zr - t, zr + .08, oculus, oculus, "bronze", n=n, cap=False)

    def vault(s, cx, cy, L, W, ang, z0, rise, m_out, m_in, t=.12, n=18):
        """Barrel vault, length L along angle ang, span W, springing at z0."""
        c, sn = math.cos(ang), math.sin(ang)
        R = (W * W / 4 + rise * rise) / (2 * rise); zc = z0 + rise - R; a0 = math.asin(min(1, W / 2 / R))
        for rr, sign, m in ((R, 1, m_out), (R - t, -1, m_in)):
            g = []
            for e in (-L / 2, L / 2):
                row = []
                for a in np.linspace(-a0, a0, n + 1):
                    y = rr * math.sin(a); z = zc + rr * math.cos(a)
                    row.append(s.v((cx + e * c - y * sn, cy + e * sn + y * c, z), (-sign * math.sin(a) * sn, sign * math.sin(a) * c, sign * math.cos(a)), (e, a * R)))
                g.append(row)
            for j in range(n):
                q = (g[0][j], g[1][j], g[1][j + 1], g[0][j + 1]); s.quad(*(q if sign > 0 else q[::-1]), m)

    def roof(s, facets, thick, m_top, m_soff="cedar", m_edge="bronze"):
        """facets: list of planar 3D polygons (outward-up CCW). Adds top, soffit (offset down) and boundary edges."""
        edges = {}
        for f in facets:
            f = np.asarray(f, float)
            s.face(f, m_top)
            s.face((f - [0, 0, thick])[::-1], m_soff)
            for i in range(len(f)):
                a, b = tuple(np.round(f[i], 3)), tuple(np.round(f[(i + 1) % len(f)], 3))
                k = (min(a, b), max(a, b)); edges[k] = edges.get(k, 0) + 1
        for (a, b), cnt in edges.items():
            if cnt == 1:
                a, b = np.array(a), np.array(b)
                s.face([a, b, b - [0, 0, thick], a - [0, 0, thick]], m_edge)

    def tube(s, path, radii, m, n=7):
        path = np.asarray(path, float); k = len(path)
        tang = np.gradient(path, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
        up = np.array([0, 0, 1.]) if abs(tang[0][2]) < .9 else np.array([1., 0, 0])
        nrm = np.cross(tang[0], up); nrm /= np.linalg.norm(nrm)
        g = []
        for i in range(k):
            t = tang[i]; nrm = nrm - t * np.dot(nrm, t); nrm /= np.linalg.norm(nrm) + 1e-9; bn = np.cross(t, nrm)
            g.append([s.v(path[i] + (nrm * math.cos(2 * math.pi * j / n) + bn * math.sin(2 * math.pi * j / n)) * radii[i],
                          nrm * math.cos(2 * math.pi * j / n) + bn * math.sin(2 * math.pi * j / n), (j / n, i)) for j in range(n + 1)])
        for i in range(k - 1):
            for j in range(n): s.quad(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1], m)

    def leaf(s, p, size, nh, m, g):
        a = g.uniform(0, 2 * math.pi); b = g.uniform(-.6, .9)
        u = np.array([math.cos(a), math.sin(a), 0.]); w = np.array([-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
        q = [p - u * size / 2 - w * size / 2, p + u * size / 2 - w * size / 2, p + u * size / 2 + w * size / 2, p - u * size / 2 + w * size / 2]
        ids = [s.v(q[k], nh, uv) for k, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
        s.quad(*ids, m)

    def tree(s, x, y, z, h, seed, kind="oak", density=.55):
        """Branching tree with alpha leaf cards (ported from the L06 V34 generator)."""
        g = np.random.default_rng(seed); tips = []
        m_leaf = {"oak": "leaf_oak", "olive": "leaf_olive", "sycamore": "leaf_sycamore"}[kind]
        spread = {"oak": 1.15, "olive": .9, "sycamore": .7}[kind]
        def branch(p, d, length, radius, level):
            pts, rad = [np.array(p, float)], [radius]; cur = np.array(p, float); dd = np.array(d, float)
            for i in range(5):
                dd = dd + g.normal(0, .18, 3) + np.array([0, 0, .04 if level else 0]); dd /= np.linalg.norm(dd)
                cur = cur + dd * length / 5; pts.append(cur.copy()); rad.append(radius * (1 - .55 * (i + 1) / 5))
            s.tube(pts, rad, "bark", n=6 if level < 2 else 4)
            if level >= 3 or radius < .04: tips.append(pts[-1]); return
            for k in range(3 if level == 0 else 2):
                i = int((.45 + .5 * g.random()) * 5); az = g.uniform(0, 2 * math.pi)
                nd = dd * .35 + np.array([math.cos(az), math.sin(az), .55 if not level else .35 + .4 * g.random()]) * spread
                branch(pts[i], nd / np.linalg.norm(nd), length * (.62 + .15 * g.random()), rad[i] * .62, level + 1)
        branch([x, y, z - .2], [g.normal(0, .06), g.normal(0, .06), 1], h * .32 + 1., .028 * h + .1, 0)
        for t in tips:
            for p in np.array(t) + g.normal(0, 1, (int(60 * density), 3)) * np.array([1.4, 1.4, .8]) * h / 10:
                nh = p - np.array([x, y, z + h * .7]); nh /= np.linalg.norm(nh) + 1e-9
                s.leaf(p, .5 * h / 9 + .2, nh, m_leaf, g)

    def shrub(s, x, y, r, seed, m="leaf_olive", h=.8):
        g = np.random.default_rng(seed)
        for j in range(int(120 * r)):
            d = g.normal(0, 1, 3); d /= np.linalg.norm(d)
            if d[2] < -.2: d[2] = -d[2] * .3
            s.leaf(np.array([x, y, h * .45]) + d * np.array([r, r, h * .55]) * (.65 + .35 * g.random()), .22, d, m, g)

    # ---- writers
    def arrays(s):
        return (np.array(s.P, np.float32), np.array(s.N, np.float32), np.array(s.UV, np.float32), np.array(s.T, np.int32), np.array(s.O, np.int32))

    def write_scene(s, path_bin, path_mats):
        P, N, UV, T, _ = s.arrays()
        with open(path_bin, "wb") as f:
            f.write(struct.pack("4i", 0x4F414B34, len(P), len(T), len(MAT_KEYS)))
            f.write(P.tobytes()); f.write(N.tobytes()); f.write(UV.tobytes()); f.write(T.tobytes())
        with open(path_mats, "w") as f:
            for k in MAT_KEYS:
                m = MATERIALS[k]
                f.write("%d %d %g %g %g %g %g %g %g %g %g %g %g  # %s\n" % (m["type"], m["tex"], *m["base"], m["rough"], m.get("metal", 0),
                        *m.get("emit", (0, 0, 0)), m.get("scale", 1), m.get("bump", 0), m.get("aux", 0), m["name"]))

    def write_glb(s, path, extras, keep=lambda o: True):
        """glTF 2.0 binary. One node per object, one primitive per material. Y-up (x, z, -y)."""
        P, N, UV, T, O = s.arrays()
        Pg = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1).astype(np.float32)
        Ng = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
        # flat normals where none given
        tri_n = np.cross(Pg[T[:, 1]] - Pg[T[:, 0]], Pg[T[:, 2]] - Pg[T[:, 0]])
        bad = np.linalg.norm(Ng, axis=1) < 1e-6
        buf = bytearray(); views, accs, meshes, nodes = [], [], [], []
        used_m = sorted({int(t[3]) for t in T})
        mats = []
        for mi in used_m:
            m = MATERIALS[MAT_KEYS[mi]]
            pbr = {"baseColorFactor": [*m["base"], .28 if m["type"] in (1, 2) else 1.], "metallicFactor": float(m.get("metal", 0)), "roughnessFactor": float(m["rough"])}
            mat = {"name": m["name"], "pbrMetallicRoughness": pbr, "extras": {"bm_material": MAT_KEYS[mi], "specification": m["spec"]}}
            if m["type"] in (1, 2): mat["alphaMode"] = "BLEND"
            if m["type"] == 4: mat["doubleSided"] = True
            if m["type"] == 3: mat["emissiveFactor"] = [min(1, c / 30) for c in m["emit"]]
            mats.append(mat)
        def add(arr, target=None):
            arr = np.ascontiguousarray(arr); off = len(buf); buf.extend(arr.tobytes())
            while len(buf) % 4: buf.append(0)
            v = {"buffer": 0, "byteOffset": off, "byteLength": arr.nbytes}
            if target: v["target"] = target
            views.append(v); return len(views) - 1
        for oi, ob in enumerate(s.objects):
            if not keep(ob): continue
            sel = np.where(O == oi)[0]
            if not len(sel): continue
            prims = []
            for mi in sorted({int(T[i, 3]) for i in sel}):
                tt = T[sel[T[sel, 3] == mi], :3]
                vid, inv = np.unique(tt.reshape(-1), return_inverse=True)
                pos = Pg[vid]; nrm = Ng[vid].copy()
                # vertex normals: given, else face normal
                fn = np.zeros((len(vid), 3)); np.add.at(fn, inv, np.repeat(tri_n[sel[T[sel, 3] == mi]], 3, axis=0))
                b = bad[vid]; nrm[b] = fn[b]
                nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
                uv = UV[vid]
                idx = inv.astype(np.uint32)
                acc0 = len(accs)
                accs.append({"bufferView": add(pos.astype(np.float32), 34962), "componentType": 5126, "count": len(vid), "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()})
                accs.append({"bufferView": add(nrm.astype(np.float32), 34962), "componentType": 5126, "count": len(vid), "type": "VEC3"})
                accs.append({"bufferView": add(uv.astype(np.float32), 34962), "componentType": 5126, "count": len(vid), "type": "VEC2"})
                accs.append({"bufferView": add(idx, 34963), "componentType": 5125, "count": len(idx), "type": "SCALAR"})
                prims.append({"attributes": {"POSITION": acc0, "NORMAL": acc0 + 1, "TEXCOORD_0": acc0 + 2}, "indices": acc0 + 3, "material": used_m.index(mi)})
            meshes.append({"name": ob["name"], "primitives": prims})
            nodes.append({"name": ob["name"], "mesh": len(meshes) - 1, "extras": {k: v for k, v in ob.items() if k != "name"}})
        gl = {"asset": {"version": "2.0", "generator": "L63 kit_l63.py (Lemuria L06 architecture lane)", "extras": extras},
              "scene": 0, "scenes": [{"name": extras.get("asset_id", "scene"), "nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
              "materials": mats, "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(buf)}]}
        js = json.dumps(gl, separators=(",", ":")).encode()
        while len(js) % 4: js += b" "
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack("<II", len(buf), 0x004E4942)); f.write(bytes(buf))


# ------------------------------------------------------------------ 2D helpers
def signed_area(p):
    p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

def area(p): return abs(signed_area(p))

def ccw(p):
    p = [tuple(map(float, q)) for q in p]
    return p if signed_area(p) >= 0 else p[::-1]

def centroid(p):
    p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]; c = x * np.roll(y, -1) - np.roll(x, -1) * y; A = c.sum() / 2
    if abs(A) < 1e-9: return tuple(p.mean(0))
    return (float(((x + np.roll(x, -1)) * c).sum() / (6 * A)), float(((y + np.roll(y, -1)) * c).sum() / (6 * A)))

def newell(pts):
    pts = np.asarray(pts, float); n = np.zeros(3)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    return n

def earclip(p2):
    """Triangulate a simple CCW polygon; returns index triples."""
    idx = list(range(len(p2))); out = []; p2 = np.asarray(p2, float)
    def xc(o, p, q): return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    def inside(pt, a, b, c):
        return xc(a, b, pt) > 1e-12 and xc(b, c, pt) > 1e-12 and xc(c, a, pt) > 1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx); done = False
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = p2[i0], p2[i1], p2[i2]
            cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cr <= 1e-12: continue
            if any(inside(p2[j], a, b, c) for j in idx if j not in (i0, i1, i2) and np.linalg.norm(p2[j] - a) > 1e-9 and np.linalg.norm(p2[j] - b) > 1e-9 and np.linalg.norm(p2[j] - c) > 1e-9):
                continue
            out.append((i0, i1, i2)); idx.pop(k); done = True; break
        if not done:  # degenerate: fan the rest
            for k in range(1, len(idx) - 1): out.append((idx[0], idx[k], idx[k + 1]))
            return out
    if len(idx) == 3: out.append(tuple(idx))
    return out

def reg_poly(n, r, cx=0., cy=0., rot=0.):
    """Regular n-gon of circumradius r; rot in degrees, first vertex at angle rot."""
    return [(cx + r * math.cos(math.radians(rot + 360 * k / n)), cy + r * math.sin(math.radians(rot + 360 * k / n))) for k in range(n)]

def circle(r, cx=0., cy=0., n=48, a0=0., a1=360.):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + (0 if a1 - a0 >= 360 else 1))]

def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def rot_pts(pts, ang_deg, cx=0., cy=0.):
    c, s = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]

def move(pts, dx, dy): return [(x + dx, y + dy) for x, y in pts]

def offset_convex(poly, o):
    """Offset a convex CCW polygon outward by o (negative inward)."""
    poly = ccw(poly); n = len(poly); lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        d = np.array([x1 - x0, y1 - y0]); d /= np.linalg.norm(d); nn = np.array([d[1], -d[0]])
        lines.append((np.array([x0, y0]) + nn * o, d))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-9: out.append(tuple(p2)); continue
        t = np.linalg.solve(A, p2 - p1); out.append(tuple(p1 + d1 * t[0]))
    return out

def point_in(pt, poly):
    x, y = pt; ins = False; n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-15) + x0: ins = not ins
    return ins


# ------------------------------------------------------------------ roof facet generators
def pyramid_facets(poly, z_eave, z_apex, overhang=.6, apex=None, lantern=0.):
    """Pyramidal / conical roof over convex polygon. lantern>0 truncates at that fraction of radius (for a raised lantern)."""
    poly = ccw(poly); c = np.array(apex if apex else centroid(poly))
    rmean = np.mean([np.hypot(*(np.array(p) - c)) for p in poly])
    slope = (z_apex - z_eave) / rmean
    ext = offset_convex(poly, overhang)
    facets = []
    for i in range(len(ext)):
        a, b = np.array(ext[i]), np.array(ext[(i + 1) % len(ext)])
        za = z_eave - slope * overhang; zb = za
        if lantern > 0:
            ai, bi = c + (a - c) * lantern, c + (b - c) * lantern
            zt = za + slope * np.hypot(*(a - ai)) * (1 if True else 0)
            zt = z_eave + slope * rmean * (1 - lantern)
            facets.append([(a[0], a[1], za), (b[0], b[1], zb), (bi[0], bi[1], zt), (ai[0], ai[1], zt)])
        else:
            facets.append([(a[0], a[1], za), (b[0], b[1], zb), (c[0], c[1], z_apex)])
    return facets

def frustum_facets(cx, cy, n, r_in, r_out, z_in, z_out, rot=0., skip=()):
    """Annular sloping roof over a regular-polygon ring (inner edge high or low)."""
    fs = []
    for k in range(n):
        if k in skip: continue
        a0, a1 = math.radians(rot + 360 * k / n), math.radians(rot + 360 * (k + 1) / n)
        fs.append([(cx + r_out * math.cos(a0), cy + r_out * math.sin(a0), z_out), (cx + r_out * math.cos(a1), cy + r_out * math.sin(a1), z_out),
                   (cx + r_in * math.cos(a1), cy + r_in * math.sin(a1), z_in), (cx + r_in * math.cos(a0), cy + r_in * math.sin(a0), z_in)])
    return fs

def gable_facets(cx, cy, L, W, ang, z_eave, z_ridge, overhang=.6, gable_over=.4):
    """Two planes along ang (ridge direction)."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(u, v, z): return (cx + u * c - v * s, cy + u * s + v * c, z)
    slope = (z_ridge - z_eave) / (W / 2); ze = z_eave - slope * overhang; hw = W / 2 + overhang; hl = L / 2 + gable_over
    return [[P(-hl, -hw, ze), P(hl, -hw, ze), P(hl, 0, z_ridge), P(-hl, 0, z_ridge)],
            [P(hl, hw, ze), P(-hl, hw, ze), P(-hl, 0, z_ridge), P(hl, 0, z_ridge)]]

def gable_ends(cx, cy, L, W, ang, z_eave, z_ridge, t=.3):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(u, v, z): return (cx + u * c - v * s, cy + u * s + v * c, z)
    out = []
    for e in (-1, 1):
        u = e * L / 2
        tri = [P(u, -W / 2, z_eave), P(u, W / 2, z_eave), P(u, 0, z_ridge)]
        out.append(tri if e > 0 else tri[::-1])
    return out

def shed_facets(poly, z_low, z_high, ang, overhang=.6):
    """Mono-pitch over convex polygon, rising toward direction ang (deg)."""
    poly = offset_convex(poly, overhang); d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    proj = [np.dot(p, d) for p in poly]; lo, hi = min(proj), max(proj)
    return [[(x, y, z_low + (z_high - z_low) * (np.dot((x, y), d) - lo) / (hi - lo + 1e-9)) for x, y in poly]]

def flat_facets(poly, z, overhang=.4):
    return [[(x, y, z) for x, y in (offset_convex(poly, overhang) if overhang else ccw(poly))]]


# ------------------------------------------------------------------ DXF (R12 ASCII)
class DXF:
    def __init__(s): s.e = []; s.layers = {}
    def layer(s, name, color=7): s.layers[name] = color
    def line(s, a, b, layer): s.e += ["0", "LINE", "8", layer, "10", f"{a[0]:.4f}", "20", f"{a[1]:.4f}", "30", "0", "11", f"{b[0]:.4f}", "21", f"{b[1]:.4f}", "31", "0"]
    def poly(s, pts, layer, closed=True):
        s.e += ["0", "POLYLINE", "8", layer, "66", "1", "70", "1" if closed else "0"]
        for x, y in pts: s.e += ["0", "VERTEX", "8", layer, "10", f"{x:.4f}", "20", f"{y:.4f}", "30", "0"]
        s.e += ["0", "SEQEND", "8", layer]
    def circle(s, c, r, layer): s.e += ["0", "CIRCLE", "8", layer, "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0", "40", f"{r:.4f}"]
    def arc(s, c, r, a0, a1, layer): s.e += ["0", "ARC", "8", layer, "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0", "40", f"{r:.4f}", "50", f"{a0:.3f}", "51", f"{a1:.3f}"]
    def text(s, p, h, txt, layer): s.e += ["0", "TEXT", "8", layer, "10", f"{p[0]:.4f}", "20", f"{p[1]:.4f}", "30", "0", "40", f"{h:.3f}", "1", txt.replace("\n", " ")[:250]]
    def save(s, path):
        lay = ["0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(s.layers))]
        for n, c in s.layers.items(): lay += ["0", "LAYER", "2", n, "70", "0", "62", str(c), "6", "CONTINUOUS"]
        lay += ["0", "ENDTAB", "0", "ENDSEC"]
        hdr = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "6", "0", "ENDSEC"]
        with open(path, "w") as f: f.write("\n".join(hdr + lay + ["0", "SECTION", "2", "ENTITIES"] + s.e + ["0", "ENDSEC", "0", "EOF"]) + "\n")
