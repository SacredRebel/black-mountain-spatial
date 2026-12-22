"""L63 parametric plan model and sacred-geometry generators.

A Design holds rooms (2D polygons with level and height), links (doors), roofs (facets or shells),
columns, landscape and the geometric construction used to set it out. build3d() turns it into a
metric Mesh; plan_data() gives walls with openings for the drawings and the specification.
"""
import math
import numpy as np
from kit_l63 import (Mesh, PHI, ccw, area, centroid, reg_poly, circle, rect, rot_pts, move, offset_convex, point_in,
                     pyramid_facets, frustum_facets, gable_facets, gable_ends, shed_facets, flat_facets)

LEVEL_Z = {0: 0.0, 1: 3.6, 2: 7.2}
OUTSIDE = "out"


class Design:
    def __init__(s, aid, name, category):
        s.aid, s.name, s.category = aid, name, category
        s.rooms, s.links, s.roofs, s.cols, s.extra = [], [], [], [], []
        s.pools, s.terraces, s.gardens, s.trees, s.paths, s.stairs = [], [], [], [], [], []
        s.cons, s.params = [], {}
        s.t_ext, s.t_int = .40, .15
        s.m_ext, s.m_int, s.m_ext_in = "rammed_earth", "lime", "lime"
        s.glaze, s.sill, s.head = .45, .9, 2.4
        s.ground_r = None

    # --- authoring
    def room(s, rid, name, poly, level=0, h=3.2, kind="room", floor="oak_floor", use=None, glass=False):
        s.rooms.append(dict(id=rid, name=name, poly=ccw(poly), level=level, h=h, kind=kind, floor=floor, use=use or name, glass=glass))
        return rid
    def link(s, a, b, w=.915, kind="door", at=None):
        s.links.append(dict(a=a, b=b, w=w, kind=kind, at=at))
    def roof(s, kind, m="zinc", **kw):
        s.roofs.append(dict(kind=kind, m=m, **kw))
    def col(s, x, y, r, z0, z1, m="glulam"):
        s.cols.append((x, y, r, z0, z1, m))
    def param(s, k, v, unit="m", why=""):
        s.params[k] = dict(value=round(v, 4) if isinstance(v, float) else v, unit=unit, why=why)
    def c_circle(s, c, r, label=None): s.cons.append(("circle", tuple(c), r, label))
    def c_poly(s, pts, label=None, closed=True): s.cons.append(("poly", [tuple(p) for p in pts], closed, label))
    def c_line(s, a, b, label=None): s.cons.append(("line", tuple(a), tuple(b), label))

    def R(s, rid): return next(r for r in s.rooms if r["id"] == rid)

    def merge(s, o, dx=0., dy=0., rot=0., prefix=""):
        """Place another design inside this one (clusters, villages)."""
        T = lambda pts: move(rot_pts(pts, rot), dx, dy)
        for r in o.rooms:
            s.rooms.append({**r, "id": prefix + r["id"], "poly": T(r["poly"])})
        for l in o.links:
            s.links.append({**l, "a": prefix + l["a"] if l["a"] != OUTSIDE else OUTSIDE, "b": prefix + l["b"] if l["b"] != OUTSIDE else OUTSIDE})
        for rf in o.roofs: s.roofs.append(transform_roof(rf, dx, dy, rot))
        for (x, y, r, z0, z1, m) in o.cols: (x2, y2), = T([(x, y)]); s.cols.append((x2, y2, r, z0, z1, m))
        for p, d in o.pools: s.pools.append((T(p), d))
        for p, m, z in o.terraces: s.terraces.append((T(p), m, z))
        for p, k in o.gardens: s.gardens.append((T(p), k))
        for (x, y, h, k) in o.trees: (x2, y2), = T([(x, y)]); s.trees.append((x2, y2, h, k))
        for st in o.stairs: s.stairs.append({**st, "a": T([st["a"]])[0], "b": T([st["b"]])[0]})
        for c in o.cons:
            if c[0] == "circle": s.cons.append(("circle", T([c[1]])[0], c[2], None))
            elif c[0] == "poly": s.cons.append(("poly", T(c[1]), c[2], None))
            elif c[0] == "line": s.cons.append(("line", T([c[1]])[0], T([c[2]])[0], None))
        for f in o.extra: s.extra.append((f, dx, dy, rot))

    # --- measures
    def footprint_bbox(s):
        pts = [p for r in s.rooms for p in r["poly"]] + [p for pp, _ in s.pools for p in pp] + list(getattr(s, "bbox_extra", []))
        for rf in s.roofs:
            for f in rf.get("facets", []): pts += [(x, y) for x, y, _ in f]
        a = np.array(pts); return a.min(0), a.max(0)
    def gfa(s): return sum(area(r["poly"]) for r in s.rooms if r["kind"] == "room")
    def covered(s): return sum(area(r["poly"]) for r in s.rooms if r["kind"] in ("room", "open"))
    def max_height(s):
        z = [LEVEL_Z[r["level"]] + r["h"] for r in s.rooms]
        for rf in s.roofs:
            for f in rf.get("facets", []): z += [p[2] for p in f]
            if rf["kind"] == "dome": z.append(rf["z0"] + rf["rise"])
            if rf["kind"] == "vault": z.append(rf["z0"] + rf["rise"])
        for c in s.cols: z.append(c[4])
        return max(z)


def transform_roof(rf, dx, dy, rot):
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def T3(p): return (p[0] * c - p[1] * sn + dx, p[0] * sn + p[1] * c + dy, *p[2:])
    o = dict(rf)
    if "facets" in o: o["facets"] = [[T3(p) for p in f] for f in o["facets"]]
    if "ends" in o: o["ends"] = [[T3(p) for p in f] for f in o["ends"]]
    if "cx" in o: o["cx"], o["cy"] = T3((o["cx"], o["cy"]))[:2]
    if "ang" in o: o["ang"] = o["ang"] + rot
    return o


# ------------------------------------------------------------------ walls and openings
def _key(p): return (round(p[0], 2), round(p[1], 2))

def plan_data(D):
    """Split all room edges at every collinear vertex, classify, then place doors, windows and clerestories."""
    out = {"walls": [], "doors": [], "windows": []}
    for lvl in sorted({r["level"] for r in D.rooms}):
        rooms = [r for r in D.rooms if r["level"] == lvl and r["kind"] in ("room", "open", "court", "pool", "walled", "void")]
        verts = {_key(p) for r in rooms for p in r["poly"]}
        segs = {}
        for r in rooms:
            P = r["poly"]
            for i in range(len(P)):
                a, b = np.array(P[i]), np.array(P[(i + 1) % len(P)])
                d = b - a; L = np.linalg.norm(d)
                if L < 1e-3: continue
                ts = [0., 1.]
                for v in verts:
                    w = np.array(v) - a; t = float(w @ d) / (L * L)
                    if 1e-4 < t < 1 - 1e-4 and abs(d[0] * w[1] - d[1] * w[0]) / L < .02: ts.append(t)
                ts = sorted(set(round(t, 6) for t in ts))
                for t0, t1 in zip(ts, ts[1:]):
                    p, q = a + d * t0, a + d * t1
                    k = tuple(sorted([_key(p), _key(q)]))
                    segs.setdefault(k, []).append((r["id"], r["kind"], tuple(p), tuple(q)))
        for k, users in segs.items():
            rs = [u for u in users if u[1] in ("room", "walled")]
            if not rs: continue
            p, q = users[0][2], users[0][3]
            RR = [D.R(u[0]) for u in rs]
            z0 = LEVEL_Z[lvl]
            tops = [z0 + r["h"] for r in RR]
            ext = len(rs) == 1
            # orient so that the (single) room is on the left (inside)
            r0 = RR[0]; c = np.array(centroid(r0["poly"])); mid = (np.array(p) + np.array(q)) / 2
            d = np.array(q) - np.array(p); nl = np.array([-d[1], d[0]])
            if (c - mid) @ nl < 0: p, q = q, p
            out["walls"].append(dict(p=p, q=q, z0=z0, z1=max(tops), zlo=min(tops), level=lvl, ext=ext,
                                     rooms=[u[0] for u in users], t=D.t_ext if ext else D.t_int, openings=[]))
    W = out["walls"]
    def L(w): return math.dist(w["p"], w["q"])
    # doors
    for ln in D.links:
        cands = []
        for w in W:
            ra = ln["a"] in w["rooms"]; rb = (ln["b"] in w["rooms"]) if ln["b"] != OUTSIDE else (w["ext"])
            if ln["b"] != OUTSIDE and not w["ext"] and ra and rb: cands.append(w)
            if ln["b"] == OUTSIDE and ra and w["ext"]: cands.append(w)
            if ln["b"] != OUTSIDE and w["ext"] and ra and ln["b"] in w["rooms"]: cands.append(w)
        cands = [w for w in cands if L(w) >= ln["w"] + .3]
        if not cands: out.setdefault("unplaced_links", []).append(ln); continue
        if ln.get("at"):
            w = min(cands, key=lambda w: math.dist(((w["p"][0] + w["q"][0]) / 2, (w["p"][1] + w["q"][1]) / 2), ln["at"]))
        else:
            w = max(cands, key=L)
        s0 = L(w) / 2 - ln["w"] / 2
        if ln.get("at"):
            pv = np.array(w["q"]) - np.array(w["p"]); t = float((np.array(ln["at"]) - np.array(w["p"])) @ pv) / (L(w) ** 2)
            s0 = min(max(t * L(w) - ln["w"] / 2, .15), L(w) - ln["w"] - .15)
        head = min(2.4 if ln["kind"] == "door" else w["zlo"] - w["z0"] - .25, w["zlo"] - w["z0"] - .1)
        op = dict(kind=ln["kind"], s0=s0, s1=s0 + ln["w"], sill=0., head=max(head, 2.1), link=(ln["a"], ln["b"]))
        w["openings"].append(op); out["doors"].append(dict(wall=W.index(w), **op))
    # windows on exterior walls, clerestories on interior walls with a height step
    for w in W:
        Lw = L(w)
        if w["ext"]:
            r = D.R(w["rooms"][0]) if w["rooms"][0] in [x["id"] for x in D.rooms] else None
            r = next(D.R(u) for u in w["rooms"] if D.R(u)["kind"] in ("room", "walled"))
            h = r["h"]; ap = r["kind"] == "walled"
            if r["glass"]:
                free = _free(w["openings"], Lw, .3)
                for a, b in free:
                    if b - a >= .9: w["openings"].append(dict(kind="glazing", s0=a, s1=b, sill=0., head=min(h - .25, 3.6 if h < 4.2 else h - .4)))
            elif Lw >= 1.8 and not w["openings"]:
                ww = min(max(Lw * D.glaze, .9), 3.6, Lw - .8); s0 = (Lw - ww) / 2
                w["openings"].append(dict(kind="aperture" if ap else "window", s0=s0, s1=s0 + ww, sill=(.6 if ap else D.sill) if h < 4.5 else .45, head=min(D.head if h < 4.5 else h - .6, h - .3) if not ap else h))
            elif Lw >= 4.0:
                free = [f for f in _free(w["openings"], Lw, .5) if f[1] - f[0] >= 1.6]
                for a, b in free[:1]:
                    ww = min((b - a) * .6, 2.4); s0 = (a + b - ww) / 2
                    w["openings"].append(dict(kind="window", s0=s0, s1=s0 + ww, sill=D.sill, head=min(D.head, h - .3)))
        elif w["z1"] - w["zlo"] > 1.1 and Lw > 1.2:
            w["openings"].append(dict(kind="clerestory", s0=.25, s1=Lw - .25, sill=w["zlo"] - w["z0"] + .45, head=w["z1"] - w["z0"] - .3))
        for o in w["openings"]:
            if o["kind"] in ("window", "glazing", "clerestory", "aperture"): out["windows"].append(dict(wall=W.index(w), **o))
    return out

def _free(ops, L, margin):
    segs = [(margin, L - margin)]
    for o in sorted(ops, key=lambda o: o["s0"]):
        nxt = []
        for a, b in segs:
            if o["s1"] + .2 <= a or o["s0"] - .2 >= b: nxt.append((a, b)); continue
            if o["s0"] - .2 > a: nxt.append((a, o["s0"] - .2))
            if o["s1"] + .2 < b: nxt.append((o["s1"] + .2, b))
        segs = nxt
    return segs


# ------------------------------------------------------------------ 3D
def build3d(D, site=True, seed=0):
    M = Mesh(); PD = plan_data(D)
    # floors
    for r in D.rooms:
        z = LEVEL_Z[r["level"]]
        M.object(f"{r['id']}_floor", bm_component="floor", room=r["id"], level=r["level"])
        if r["kind"] in ("pool", "void"): continue
        mat = {"room": r["floor"], "open": "travertine", "court": "travertine", "walled": "meadow"}.get(r["kind"], r["floor"])
        if r["kind"] == "court" and r["floor"] == "meadow": mat = "meadow"
        M.slab(r["poly"], z - (.45 if r["level"] == 0 else .35), z - (.0 if r["kind"] != "court" else .02), mat, "limestone" if r["level"] == 0 else "lime")
    # walls (tops follow the underside of any pitched roof above them)
    RF = []
    for rf in D.roofs:
        if rf["kind"] == "facets" and rf["m"] not in ("glass", "polycarb"):
            for f in rf["facets"]:
                f = np.asarray(f, float); n = np.cross(f[1] - f[0], f[2] - f[0])
                if abs(n[2]) > 1e-6: RF.append((f, n, rf.get("t", .3)))
    def roof_under(x, y):
        zs = [f[0][2] - (n[0] * (x - f[0][0]) + n[1] * (y - f[0][1])) / n[2] - t for f, n, t in RF if point_in((x, y), [tuple(q[:2]) for q in f])]
        return max(zs) if zs else None
    for i, w in enumerate(PD["walls"]):
        M.object(f"W{i:03d}_{'ext' if w['ext'] else 'int'}_L{w['level']}", bm_component="wall", exterior=w["ext"], thickness_m=w["t"], rooms=w["rooms"])
        p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L
        mo = D.m_ext if w["ext"] else D.m_int; mi = D.m_ext_in if w["ext"] else D.m_int
        cuts = sorted(w["openings"], key=lambda o: o["s0"]); s = 0.
        z0, z1 = w["z0"], w["z1"]
        for o in cuts:
            a, b = max(o["s0"], s), o["s1"]
            if a > s + 1e-3: M.wallseg(p + d * s, p + d * a, w["t"], z0, z1, mo, mi, u0=s)
            if b <= a: continue
            P0, P1 = p + d * a, p + d * b
            if o["sill"] > 1e-3: M.wallseg(P0, P1, w["t"], z0, z0 + o["sill"], mo, mi, u0=a)
            if z0 + o["head"] < z1 - 1e-3: M.wallseg(P0, P1, w["t"], z0 + o["head"], z1, mo, mi, u0=a)
            if o["kind"] in ("window", "glazing", "clerestory") or (o["kind"] == "glass"):
                zz0, zz1 = z0 + o["sill"], z0 + o["head"]
                n = max(1, int(math.ceil((b - a) / 1.5)))
                for k in range(n + 1):
                    x = P0 + (P1 - P0) * k / n
                    M.wallseg(x - d * .03, x + d * .03, .12, zz0, zz1, "bronze")
                M.wallseg(P0, P1, .1, zz0 - .05, zz0 + .03, "bronze"); M.wallseg(P0, P1, .1, zz1 - .03, zz1 + .02, "bronze")
                M.face([(*P0, zz0), (*P1, zz0), (*P1, zz1), (*P0, zz1)], "glass")
            s = b
        if s < L - 1e-3: M.wallseg(p + d * s, q, w["t"], z0, z1, mo, mi, u0=s)
        # infill to the roof
        mid = (p + q) / 2; zm = roof_under(*mid)
        if zm is not None and z1 + .02 < zm < z1 + 4.5:
            e = .02
            za, zb = roof_under(*(p + d * e)), roof_under(*(q - d * e))
            za = za if za is not None else zm; zb = zb if zb is not None else zm
            nl = np.array([-d[1], d[0]]) * w["t"] / 2
            for side, mat in ((-1, mo), (1, mi)):
                A_, B_ = p + nl * side, q + nl * side
                pts = [(*A_, z1), (*B_, z1), (*B_, max(zb, z1)), (*A_, max(za, z1))]
                M.face(pts if side < 0 else pts[::-1], mat)
    # columns
    for k, (x, y, r, z0, z1, m) in enumerate(D.cols):
        M.object(f"COL{k:03d}", bm_component="column"); M.cyl(x, y, z0, z1, r, r, m, n=12)
    # stairs
    for k, st in enumerate(D.stairs):
        M.object(f"STAIR{k}", bm_component="stair", risers=st["n"])
        a, b = np.array(st["a"]), np.array(st["b"]); d = (b - a) / st["n"]; nl = np.array([-d[1], d[0]]); nl /= np.linalg.norm(nl)
        for i in range(st["n"]):
            c = a + d * (i + .5); zt = st["z0"] + (st["z1"] - st["z0"]) * (i + 1) / st["n"]
            M.slab([tuple(c - d / 2 - nl * st["w"] / 2), tuple(c + d / 2 - nl * st["w"] / 2), tuple(c + d / 2 + nl * st["w"] / 2), tuple(c - d / 2 + nl * st["w"] / 2)], zt - .05, zt, "oak_floor", "glulam")
    # roofs
    for k, rf in enumerate(D.roofs):
        M.object(f"ROOF{k:02d}_{rf['kind']}", bm_component="roof", material=rf["m"])
        if rf["kind"] == "facets":
            M.roof(rf["facets"], rf.get("t", .3), rf["m"], rf.get("soffit", "cedar"), rf.get("edge", "bronze"))
            for e in rf.get("ends", []): M.face(e, rf.get("end_m", D.m_ext))
        elif rf["kind"] == "dome":
            M.dome(rf["cx"], rf["cy"], rf["z0"], rf["r"], rf["rise"], rf["m"], rf.get("inner", "lime"), t=rf.get("t", .2), oculus=rf.get("oculus", 0.))
            if rf.get("drum"):
                M.cyl(rf["cx"], rf["cy"], rf["z0"] - rf["drum"], rf["z0"], rf["r"] + .05, rf["r"] + .05, rf.get("drum_m", "bronze"), n=40, cap=False)
        elif rf["kind"] == "vault":
            M.vault(rf["cx"], rf["cy"], rf["L"], rf["W"], math.radians(rf["ang"]), rf["z0"], rf["rise"], rf["m"], rf.get("inner", "glulam"), t=rf.get("t", .12))
        elif rf["kind"] == "slab":
            M.slab(rf["poly"], rf["z"] - rf.get("t", .3), rf["z"], rf["m"], rf.get("edge", "bronze"), rf.get("soffit", "cedar"))
    # landscape
    M.object("LND_pools", bm_component="pool")
    for poly, depth in D.pools:
        P = ccw(poly)
        for i in range(len(P)):
            a, b = np.array(P[i]), np.array(P[(i + 1) % len(P)]); d = b - a; L = np.linalg.norm(d); nl = np.array([-d[1], d[0]]) / L
            M.wallseg(a - nl * .225 - d / L * .22, b - nl * .225 + d / L * .22, .45, -.35, .0, "travertine")
            M.wallseg(a + nl * .04, b + nl * .04, .08, -depth, -.3, "poolbed")
        M.slab(P, -depth, -depth + .02, "poolbed"); M.face([(x, y, -.12) for x, y in P], "water")
    M.object("LND_terraces", bm_component="terrace")
    for poly, m, z in D.terraces: M.slab(poly, z - .3, z, m, "limestone")
    M.object("LND_gardens", bm_component="planting")
    g = np.random.default_rng(seed + 7)
    for poly, kind in D.gardens:
        M.slab(poly, -.4, -.05 if kind != "raised" else .6, "meadow" if kind != "raised" else "meadow", "limestone" if kind == "raised" else "meadow")
        if kind in ("orchard", "shrub", "herb"):
            (x0, y0), (x1, y1) = np.min(poly, 0), np.max(poly, 0)
            for _ in range(int(min(area(poly) / (6 if kind == "shrub" else 14), 60))):
                x, y = g.uniform(x0, x1), g.uniform(y0, y1)
                if point_in((x, y), poly): M.shrub(x, y, .5 + .4 * g.random(), int(g.integers(1e6)), "leaf_olive" if kind != "herb" else "leaf_oak", .7)
    for k, (f, dx, dy, rot) in enumerate(D.extra):
        M.object(f"EXTRA{k}", bm_component="detail"); f(M, dx, dy, rot)
    if site: add_site(M, D, seed)
    return M, PD

def _convex(poly):
    poly = ccw(poly); n = len(poly)
    for i in range(n):
        a, b, c = np.array(poly[i - 1]), np.array(poly[i]), np.array(poly[(i + 1) % n])
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-9: return False
    return True

def add_site(M, D, seed):
    """Finished grade, synthetic rolling ground and distant hills (render context only, not surveyed)."""
    (x0, y0), (x1, y1) = D.footprint_bbox(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R0 = max(x1 - x0, y1 - y0) / 2 + 5
    M.object("SITE_ground", bm_component="terrain", surveyed=False)
    rs = np.concatenate([np.linspace(0, R0, 6), R0 + np.geomspace(4, 3000, 34)]); ths = np.linspace(0, 2 * math.pi, 97)
    def H(r, t):
        x, y = cx + r * math.cos(t), cy + r * math.sin(t)
        h = -.15; w = min(1, max(0, (r - R0 - 8) / 90))
        h += (1.8 * math.sin(x / 41 + seed) * math.cos(y / 57) + 1.2 * math.sin((x + y) / 73)) * w * w
        if r > 450:
            k = min(1, (r - 450) / 1100); ridge = (.55 + .45 * math.sin(t * 3 + 1.2 + seed)) * (.6 + .4 * math.sin(t * 7.3 + .3))
            h += k * k * (60 + 360 * ridge)
        return h
    G = [[M.v((cx + r * math.cos(t), cy + r * math.sin(t), H(r, t)), (0, 0, 0), (cx + r * math.cos(t), cy + r * math.sin(t))) for t in ths] for r in rs]
    for i in range(len(rs) - 1):
        m = "gravel" if rs[i + 1] <= R0 - 4.5 else "meadow" if rs[i] < 450 else "hills"
        for j in range(len(ths) - 1): M.quad(G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1], m)
    M.object("SITE_trees", bm_component="planting")
    for k, (x, y, h, kind) in enumerate(D.trees): M.tree(x, y, -.15, h, seed * 100 + k, kind, density=.8)
    g = np.random.default_rng(seed + 3)
    for k in range(16):  # framing oaks beyond the building
        a = g.uniform(0, 2 * math.pi); r = R0 + g.uniform(14, 60)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if abs(((math.degrees(math.atan2(x - cx, y - cy)) - 212) + 180) % 360 - 180) < 42: continue  # keep the hero view open
        M.tree(x, y, -.15, g.uniform(7, 12), seed * 1000 + k, "oak", density=.7)


# ------------------------------------------------------------------ generators
def radial(D, n, r_core, r_ring, core, ring, h_core=5.2, h_ring=3.2, rot=None, core_kind="room", core_floor="oak_floor",
           roof_core="cone", roof_m="zinc", ring_roof_m=None, core_rise=None, ring_rise=1.0, overhang=.9, tips=0., tip_kind="open",
           oculus=0., lantern=0.):
    """n-fold radial plan: regular n-gon core + n trapezoid wedges. ring: list of n (rid, name, kind) or None (open terrace)."""
    rot = -90 - 180 / n if rot is None else rot
    C = reg_poly(n, r_core, rot=rot); O = reg_poly(n, r_ring, rot=rot)
    if core: D.room(core[0], core[1], C, h=h_core, kind=core_kind, floor=core_floor)
    for k in range(n):
        spec = ring[k]
        poly = [C[k], C[(k + 1) % n], O[(k + 1) % n], O[k]]
        if spec is None: D.room(f"T{k}", "Terrace", poly, kind="open", floor="travertine"); continue
        rid, name, kind = (spec + ("room",))[:3]
        D.room(rid, name, poly, h=h_ring, kind=kind, floor="travertine" if kind != "room" else "oak_floor", glass=(kind == "room" and len(spec) > 3 and spec[3] == "glass"))
        if tips > 0:
            a, b = np.array(O[k]), np.array(O[(k + 1) % n]); m = (a + b) / 2; out = m / np.linalg.norm(m) * (np.linalg.norm(m) + tips)
            D.room(f"{rid}_tip", "Garden point", [tuple(b), tuple(a), tuple(out)], kind=tip_kind, floor="travertine")
    D.c_circle((0, 0), r_core, f"core r={r_core:g}"); D.c_circle((0, 0), r_ring, f"ring R={r_ring:g}")
    D.c_poly(C); D.c_poly(O)
    for k in range(n): D.c_line(C[k], O[k])
    D.param("symmetry_order", n, "fold"); D.param("core_circumradius", r_core); D.param("ring_circumradius", r_ring)
    D.param("ring_to_core_ratio", r_ring / r_core, "-")
    rr = ring_roof_m or roof_m
    zr = h_ring + ring_rise
    D.roof("facets", rr, facets=frustum_facets(0, 0, n, r_core, r_ring + overhang, zr, h_ring - ring_rise * overhang / (r_ring - r_core), rot,
                                                 skip=[k for k in range(n) if ring[k] is not None and len(ring[k]) > 2 and ring[k][2] == "court"]), t=.3)
    if core and core_kind == "room":
        rise = core_rise if core_rise is not None else r_core * .7
        if roof_core == "cone":
            D.roof("facets", roof_m, facets=pyramid_facets(C, h_core, h_core + rise, overhang=.5, lantern=lantern), t=.3)
            if oculus or lantern:
                rl = r_core * max(lantern, .2); zt = h_core + rise * (1 - max(lantern, .2))
                D.roof("dome", "glass", cx=0, cy=0, z0=zt + .9, r=rl * 1.05, rise=rl * .35, inner="glass", t=.05, drum=.9, drum_m="glass")
        elif roof_core == "dome":
            D.roof("dome", roof_m, cx=0, cy=0, z0=h_core, r=r_core * 1.02, rise=rise, oculus=oculus, inner="lime", drum=.0)
        elif roof_core == "flat":
            D.roof("slab", "sedum", poly=offset_convex(C, .3), z=h_core + .3)
    return C, O


def hex_cells(D, a, cells, rot=0., roof_m="zinc", overhang=.5):
    """Flower-of-life lattice of hexagons (side a). cells: (q, r, rid, name, kind, h, apex_rise)."""
    out = {}
    for (q, r, rid, name, kind, h, rise) in cells:
        x = a * 1.5 * q; y = a * math.sqrt(3) * (r + q / 2)
        x, y = rot_pts([(x, y)], rot)[0]
        poly = reg_poly(6, a, x, y, rot=rot)
        D.room(rid, name, poly, h=h, kind=kind, floor="oak_floor" if kind == "room" else "travertine")
        D.c_circle((x, y), a); out[rid] = (x, y, poly)
        if kind in ("room", "open") and rise is not None:
            D.roof("facets", roof_m, facets=pyramid_facets(poly, h, h + rise, overhang=overhang), t=.28)
    D.param("hex_side", a, "m", "flower-of-life lattice: cell centres √3·a apart, every shared edge exact")
    return out


def golden_spiral(D, s1, names, h0=3.0, step=.45, roof_m="zinc", start_dir=0, overhang=.6, kinds=None):
    """Whirling squares of Fibonacci sides s1·F(k). Returns squares in order (smallest first)."""
    F = [1, 1]
    while len(F) < len(names): F.append(F[-1] + F[-2])
    sq = []; x0 = y0 = 0.; x1 = y1 = 0.
    for i, f in enumerate(F[:len(names)]):
        s = f * s1
        if i == 0: b = (0, 0, s, s)
        else:
            d = (i - 1 + start_dir) % 4
            if d == 0: b = (x1, y0, x1 + s, y0 + s)
            elif d == 1: b = (x1 - s, y1, x1, y1 + s)
            elif d == 2: b = (x0 - s, y1 - s, x0, y1)
            else: b = (x0, y0 - s, x0 + s, y0)
        sq.append(b)
        xs = [q[0] for q in sq] + [q[2] for q in sq]; ys = [q[1] for q in sq] + [q[3] for q in sq]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    # centre on bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sq = [(a - cx, b - cy, c - cx, d - cy) for a, b, c, d in sq]
    kinds = kinds or ["room"] * len(names)
    for i, (b, nm, kd) in enumerate(zip(sq, names, kinds)):
        rid, name = nm
        h = h0 + step * i
        D.room(rid, name, rect(*b), h=h, kind=kd, floor="oak_floor" if kd == "room" else "meadow" if kd == "court" else "travertine")
        if kd != "court":
            ang = [0, 90, 180, 270][(i + start_dir) % 4]
            D.roof("facets", roof_m, facets=shed_facets(rect(*b), h, h + step * 2.2, ang, overhang=overhang), t=.28)
        D.c_poly(rect(*b))
    # spiral arcs (construction)
    for i, (a, b, c, d) in enumerate(sq[1:], 1):
        dd = (i - 1 + start_dir) % 4; s = c - a
        ctr = {0: (a, d), 1: (a, b), 2: (c, b), 3: (c, d)}[dd]
        a0 = {0: 270, 1: 0, 2: 90, 3: 180}[dd]
        D.cons.append(("poly", circle(s, *ctr, n=12, a0=a0, a1=a0 + 90), False, None))
    D.param("fibonacci_unit", s1, "m", "square sides s1·(1,1,2,3,5,8,13…), overall rectangle → φ")
    return sq


def vesica(D, r, n=28, names=(("L", "West crescent"), ("LENS", "Lens hall"), ("R", "East crescent")), h_side=3.4, h_lens=5.6, roof_m="copper"):
    """Two equal circles through each other's centres (vesica piscis). Lens length r·√3, width r."""
    cL, cR = (-r / 2, 0.), (r / 2, 0.)
    ang = math.degrees(math.acos(.5))  # 60°
    lens_r = circle(r, *cL, n=n // 3, a0=-ang, a1=ang)          # right arc of the left circle
    lens_l = circle(r, *cR, n=n // 3, a0=180 - ang, a1=180 + ang)  # left arc of the right circle
    lens = lens_r + lens_l[1:-1]
    left = circle(r, *cL, n=n, a0=ang, a1=360 - ang) + lens_l[::-1][1:-1]
    right = circle(r, *cR, n=n, a0=-180 + ang, a1=180 - ang) + lens_r[::-1][1:-1]
    D.room(names[0][0], names[0][1], left, h=h_side); D.room(names[1][0], names[1][1], lens, h=h_lens, glass=True); D.room(names[2][0], names[2][1], right, h=h_side)
    D.c_circle(cL, r); D.c_circle(cR, r); D.c_line((0, -r * math.sqrt(3) / 2), (0, r * math.sqrt(3) / 2), "√3·r")
    D.param("vesica_radius", r, "m", "two equal circles, each through the other's centre"); D.param("lens_length", r * math.sqrt(3), "m"); D.param("lens_width", r, "m")
    D.roof("slab", "sedum", poly=left, z=h_side + .35); D.roof("slab", "sedum", poly=right, z=h_side + .35)
    # lens: ridge along Y
    top = r * math.sqrt(3) / 2
    ridge = lambda y: (0., y, h_lens + 1.6)
    fs = []
    for side in (lens_r, lens_l):
        pts = side
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            f = [(a[0], a[1], h_lens), (b[0], b[1], h_lens), ridge(b[1]), ridge(a[1])]
            if abs(a[1]) >= top - 1e-6: f = [f[0], f[1], f[2]]
            if abs(b[1]) >= top - 1e-6: f = [f[0], f[1], f[3]]
            fs.append(f if side is lens_l else f)
    D.roof("facets", roof_m, facets=fs, t=.25)
    return left, lens, right


def bars(D, specs, depth, ang=0., origin=(0, 0)):
    """Row of rectangular rooms along local X. specs: (rid, name, length, kind, h)."""
    x = 0.; out = []
    for rid, name, Lr, kind, h in specs:
        poly = move(rot_pts(rect(x, -depth / 2, x + Lr, depth / 2), ang), *origin)
        D.room(rid, name, poly, h=h, kind=kind, floor="oak_floor" if kind == "room" else "travertine", glass=kind == "room" and name.lower().startswith(("great", "glass", "garden room", "studio", "gallery", "classroom", "hall", "dining", "lounge", "greenhouse", "glasshouse")))
        out.append(poly); x += Lr
    return x, out


def pavilion(D, n, r, h, roof="cone", m="cedar", platform=.45, rise=None, col_r=.15, rot=None, enclosed=None, oculus=0., overhang=.8):
    rot = -90 - 180 / n if rot is None else rot
    poly = reg_poly(n, r, rot=rot)
    D.room("DECK", "Open pavilion floor", offset_convex(poly, platform), kind="open", floor="travertine", h=h)
    for x, y in poly: D.col(x, y, col_r, 0, h)
    if enclosed:
        D.room(enclosed[0], enclosed[1], reg_poly(n, enclosed[2], rot=rot), h=h - .2)
    rise = rise if rise is not None else r * .6
    if roof == "cone": D.roof("facets", m, facets=pyramid_facets(poly, h, h + rise, overhang=overhang), t=.25)
    elif roof == "dome": D.roof("dome", m, cx=0, cy=0, z0=h, r=r + overhang * .5, rise=rise, oculus=oculus, inner="cedar", t=.15)
    elif roof == "flat": D.roof("slab", m, poly=offset_convex(poly, overhang), z=h + .3, edge="bronze")
    elif roof == "inverted":  # butterfly: rises to the eaves, low at the centre (rain to a central chain)
        D.roof("facets", m, facets=pyramid_facets(poly, h + rise, h, overhang=overhang), t=.22)
    D.c_circle((0, 0), r); D.c_poly(poly)
    D.param("pavilion_circumradius", r); D.param("column_count", n, "-")
    return poly


# ------------------------------------------------------------------ more helpers
def clip_convex(subject, clip):
    """Sutherland-Hodgman: clip any simple polygon by a convex CCW polygon."""
    out = list(subject); clip = ccw(clip)
    for i in range(len(clip)):
        a, b = np.array(clip[i]), np.array(clip[(i + 1) % len(clip)])
        inp, out = out, []
        if not inp: break
        def ins(p): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
        def X(p, q):
            p, q = np.array(p), np.array(q); r = q - p; s = b - a; den = r[0] * s[1] - r[1] * s[0]
            t = ((a[0] - p[0]) * s[1] - (a[1] - p[1]) * s[0]) / den; return tuple(p + r * t)
        for j in range(len(inp)):
            p, q = inp[j - 1], inp[j]
            if ins(q):
                if not ins(p): out.append(X(p, q))
                out.append(tuple(q))
            elif ins(p): out.append(X(p, q))
    return out

def sector(cx, cy, r_in, r_out, a0, a1, n=6):
    """Annular sector polygon (degrees, CCW from a0 to a1)."""
    outer = circle(r_out, cx, cy, n=n, a0=a0, a1=a1)
    inner = circle(r_in, cx, cy, n=n, a0=a0, a1=a1)[::-1] if r_in > 0 else [(cx, cy)]
    return outer + inner

def fan(D, r_in, r_out, a0, a1, specs, h=3.4, n_arc=4, roof_m="zinc", rise=.9, overhang=.8):
    """Partial radial (amphitheatre) plan: specs listed CCW between a0 and a1; (rid, name, kind) or None."""
    k = len(specs); step = (a1 - a0) / k; out = []
    for i, sp in enumerate(specs):
        b0, b1 = a0 + i * step, a0 + (i + 1) * step
        poly = sector(0, 0, r_in, r_out, b0, b1, n_arc)
        if sp is None: D.room(f"F{i}", "Terrace", poly, kind="open", floor="travertine"); out.append(poly); continue
        rid, name, kind = (sp + ("room",))[:3]
        D.room(rid, name, poly, h=h, kind=kind, glass=kind == "room" and len(sp) > 3 and sp[3] == "glass", floor="oak_floor" if kind == "room" else "travertine")
        out.append(poly)
        if kind in ("room", "open"):
            fs = []
            for j in range(n_arc):
                c0, c1 = b0 + (b1 - b0) * j / n_arc, b0 + (b1 - b0) * (j + 1) / n_arc
                ro = r_out + overhang
                fs.append([(ro * math.cos(math.radians(c0)), ro * math.sin(math.radians(c0)), h - .3), (ro * math.cos(math.radians(c1)), ro * math.sin(math.radians(c1)), h - .3),
                           (r_in * math.cos(math.radians(c1)), r_in * math.sin(math.radians(c1)), h + rise), (r_in * math.cos(math.radians(c0)), r_in * math.sin(math.radians(c0)), h + rise)])
            D.roof("facets", roof_m, facets=fs, t=.28)
    D.c_circle((0, 0), r_in); D.c_circle((0, 0), r_out)
    D.param("fan_inner_radius", r_in); D.param("fan_outer_radius", r_out); D.param("fan_arc", a1 - a0, "deg")
    return out

def bar_roof(D, poly_rect, ang, h, kind="gable", m="zinc", rise=None, overhang=.7):
    (x0, y0), (x1, y1) = np.min(poly_rect, 0), np.max(poly_rect, 0)
    # works on axis-aligned rects or on rects rotated by ang (pass the unrotated rect and ang)
    cx, cy = centroid(poly_rect)
    c, s = math.cos(math.radians(-ang)), math.sin(math.radians(-ang))
    loc = [((x - cx) * c - (y - cy) * s, (x - cx) * s + (y - cy) * c) for x, y in poly_rect]
    L = max(p[0] for p in loc) - min(p[0] for p in loc); W = max(p[1] for p in loc) - min(p[1] for p in loc)
    rise = rise if rise is not None else W * .32
    if kind == "gable":
        D.roof("facets", m, facets=gable_facets(cx, cy, L, W, ang, h, h + rise, overhang, overhang * .7), ends=gable_ends(cx, cy, L, W, ang, h, h + rise), t=.3)
    elif kind == "vault":
        D.roof("vault", m, cx=cx, cy=cy, L=L + overhang, W=W + overhang * 2, ang=ang, z0=h - .2, rise=rise, t=.14)
    elif kind == "flat":
        D.roof("slab", m, poly=offset_convex(poly_rect, overhang), z=h + .35)
    elif kind == "shed":
        D.roof("facets", m, facets=shed_facets(poly_rect, h, h + rise, ang + 90, overhang), t=.3)
    elif kind == "sawtooth":
        n = max(2, int(round(L / 6)))
        for i in range(n):
            u0, u1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
            def P(u, v, z): return (cx + u * math.cos(math.radians(ang)) - v * math.sin(math.radians(ang)), cy + u * math.sin(math.radians(ang)) + v * math.cos(math.radians(ang)), z)
            hw = W / 2 + overhang
            D.roof("facets", m, facets=[[P(u0, -hw, h), P(u1 - .05, -hw, h + rise), P(u1 - .05, hw, h + rise), P(u0, hw, h)]], t=.25)
            D.roof("facets", "glass", facets=[[P(u1 - .05, hw, h + rise), P(u1 - .05, -hw, h + rise), P(u1, -hw, h), P(u1, hw, h)]], t=.05, soffit="glass", edge="bronze")

def rect_rooms(D, x0, y0, specs, depth, axis="x", h=3.2):
    """Rooms along a straight bar starting at (x0, y0). specs: (rid, name, length[, kind[, glass]])."""
    out = []; pos = 0.
    for sp in specs:
        rid, name, L = sp[:3]; kind = sp[3] if len(sp) > 3 else "room"; gl = sp[4] if len(sp) > 4 else False
        poly = rect(x0 + pos, y0, x0 + pos + L, y0 + depth) if axis == "x" else rect(x0, y0 + pos, x0 + depth, y0 + pos + L)
        D.room(rid, name, poly, h=h, kind=kind, glass=gl, floor="oak_floor" if kind == "room" else "travertine"); out.append(poly); pos += L
    return out

# ---- extra geometry callables: f(M, dx, dy, rot)
def _T(dx, dy, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y: (x * c - y * s + dx, x * s + y * c + dy)

def x_pergola(poly, h, spacing=.6, beam=(.08, .25), m="glulam", ang=0.):
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot); P = [T(*p) for p in poly]; (x0, y0), (x1, y1) = np.min(P, 0), np.max(P, 0)
        c, s = math.cos(math.radians(ang + rot)), math.sin(math.radians(ang + rot)); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        R = math.hypot(x1 - x0, y1 - y0) / 2
        for k in np.arange(-R, R + 1e-6, spacing):
            a = (cx + k * c - R * -s, cy + k * s + R * c); b = (cx + k * c + R * -s, cy + k * s - R * c)
            seg = clip_convex([a, b, (b[0] + 1e-3 * c, b[1] + 1e-3 * s), (a[0] + 1e-3 * c, a[1] + 1e-3 * s)], P) if len(P) >= 3 else []
            if len(seg) >= 2:
                arr = np.array(seg); d = np.array([-s, c]); proj = arr @ d; p0, p1 = arr[np.argmin(proj)], arr[np.argmax(proj)]
                M.wallseg(p0, p1, beam[0], h, h + beam[1], m)
    return f

def x_seat_rings(cx, cy, r0, rows, step, a0, a1, rise=.42, m="limestone"):
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot)
        for i in range(rows):
            r = r0 + i * step; z = i * rise
            outer = circle(r + step, cx, cy, n=24, a0=a0, a1=a1); inner = circle(r, cx, cy, n=24, a0=a0, a1=a1)[::-1]
            for j in range(len(outer) - 1):
                q = [outer[j], outer[j + 1], inner[len(inner) - 2 - j], inner[len(inner) - 1 - j]]
                M.slab([T(*p) for p in q], -.2, z + rise, m, m)
    return f

def x_ramp_helix(cx, cy, r_in, r_out, z0, z1, a0, a1, m="travertine", rail="bronze", n=64):
    """Accessible helical ramp (slope checked by the spec)."""
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            b0, b1 = math.radians(a0 + (a1 - a0) * t0), math.radians(a0 + (a1 - a0) * t1)
            z_0, z_1 = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
            pts = [(cx + r_out * math.cos(b0), cy + r_out * math.sin(b0), z_0), (cx + r_out * math.cos(b1), cy + r_out * math.sin(b1), z_1),
                   (cx + r_in * math.cos(b1), cy + r_in * math.sin(b1), z_1), (cx + r_in * math.cos(b0), cy + r_in * math.sin(b0), z_0)]
            pts = [(*T(x, y), z) for x, y, z in pts]
            M.face(pts if (a1 > a0) else pts[::-1], m); M.face([(x, y, z - .25) for x, y, z in (pts[::-1] if (a1 > a0) else pts)], "lime")
            for rr in (r_out,):
                p, q = T(cx + rr * math.cos(b0), cy + rr * math.sin(b0)), T(cx + rr * math.cos(b1), cy + rr * math.sin(b1))
                M.wallseg(p, q, .06, z_0 + .9, z_0 + 1.0, rail)
                if i % 4 == 0: M.cyl(p[0], p[1], z_0 - .25, z_0 + .95, .03, .03, rail, n=6, cap=False)
    return f

def x_bench(x0, y0, x1, y1, h=.45, m="glulam"):
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot); M.slab([T(*p) for p in rect(x0, y0, x1, y1)], h - .08, h, m, m)
        for p in ((x0 + .2, (y0 + y1) / 2), (x1 - .2, (y0 + y1) / 2)): M.slab([T(*q) for q in rect(p[0] - .1, p[1] - .15, p[0] + .1, p[1] + .15)], -.1, h - .08, "steel")
    return f

def x_deck(poly, z, m="cedar", posts=True, rail=True):
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot); P = [T(*p) for p in poly]
        M.slab(P, z - .25, z, m, "glulam")
        if posts:
            for p in P: M.cyl(p[0], p[1], -.3, z - .25, .12, .12, "steel", n=8)
        if rail:
            for i in range(len(P)): M.wallseg(P[i], P[(i + 1) % len(P)], .05, z + .95, z + 1.05, "bronze")
    return f

def x_furnish(room_poly, z=0., kind="living"):
    """Minimal furnishing so interiors read at scale (sofa, rug, table, pendant)."""
    def f(M, dx, dy, rot):
        T = _T(dx, dy, rot); cx, cy = T(*centroid(room_poly))
        if kind in ("living", "hall"):
            M.slab([(cx - 2.2, cy - 1.6), (cx + 2.2, cy - 1.6), (cx + 2.2, cy + 1.6), (cx - 2.2, cy + 1.6)], z, z + .015, "linen")
            M.slab([(cx - 1.8, cy + .9), (cx + 1.8, cy + .9), (cx + 1.8, cy + 1.8), (cx - 1.8, cy + 1.8)], z, z + .42, "linen")
            M.slab([(cx - 1.8, cy + 1.55), (cx + 1.8, cy + 1.55), (cx + 1.8, cy + 1.8), (cx - 1.8, cy + 1.8)], z + .42, z + .82, "linen")
            M.slab([(cx - .7, cy - .5), (cx + .7, cy - .5), (cx + .7, cy + .3), (cx - .7, cy + .3)], z + .3, z + .38, "glulam")
        if kind in ("hall", "dining"):
            M.slab([(cx - 2.4, cy - 3.8), (cx + 2.4, cy - 3.8), (cx + 2.4, cy - 2.8), (cx - 2.4, cy - 2.8)], z + .7, z + .76, "glulam")
        M.cyl(cx, cy, z + 2.55, z + 2.75, .35, .25, "warm_light", n=12)
    return f
