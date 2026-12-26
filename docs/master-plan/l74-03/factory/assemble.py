"""IR -> geometry and runtime metadata. detail 0 = hero, 1 = runtime budget. Building frame of ir.py (z = 0 at the floor)."""
import math, re
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box as sbox, MultiPoint
from shapely.ops import unary_union
from shapely.prepared import prep
import furniture as FU
from geom import G, rotz, triangulate, polys

GRADE = -.30
perp = lambda d: np.array([-d[1], d[0]])
class Facets:
    """Roof undersides as planes over their plan polygons."""
    def __init__(s, roofs):
        s.F = []
        for r in roofs:
            if r["kind"] != "facets": continue
            for f in r["faces"]:
                P = np.array(f, float); c = P.mean(0); n = np.linalg.svd(P - c)[2][2]
                if abs(n[2]) < .05: continue
                g = Polygon(P[:, :2]).buffer(0)
                if g.area > 1e-4: s.F.append((g, c, -n[0] / n[2], -n[1] / n[2]))
    def z(s, x, y, zmin=-9): 
        p = Point(x, y); Z = [c[2] + a * (x - c[0]) + b * (y - c[1]) for g, c, a, b in s.F if g.distance(p) < 1e-6]; Z = [z for z in Z if z >= zmin]
        return min(Z) if Z else None

def build(q, detail=0):
    g = G(); k = detail; out = dict(doors=[], lights=[], solids=[], windows=0, stairs=[], furniture=[], posts=[], unplaced=[])
    rooms, walls = q["rooms"], q["walls"]; RP = {r["id"]: Polygon(r["poly"]).buffer(0) for r in rooms}; R = {r["id"]: r for r in rooms}; levels = sorted({0} | {r["level"] for r in rooms}); top_level = max(levels)
    wallpoly = {}
    for w in walls:
        L = LineString([w["a"], w["b"]]); w["len"] = L.length; wallpoly.setdefault(w["level"], []).append(L.buffer(w["t"] / 2, cap_style=3))
    inner = {l: unary_union([RP[r["id"]] for r in rooms if r["level"] == l and r["kind"] not in ("open", "court", "walled")] or [Polygon()]) for l in levels}
    foot = unary_union([RP[r["id"]] for r in rooms if r["level"] == 0 and r["solid"]] + [p for p in wallpoly.get(0, [])] + ([Point(c[:2]).buffer(.45) for c in q["columns"]] if not wallpoly.get(0) and not any(r["level"] == 0 for r in rooms) else [])); shell = unary_union([inner.get(0, Polygon()), *[p for w, p in zip([w for w in walls if w["level"] == 0], wallpoly.get(0, [])) if w["ext"]]])
    F = Facets(q["roofs"]); trim = "bronze" if q["family"] in ("majestic-studios", "infrastructure", "luxury-estate") else "timber"; wood_ceiling = q["family"] in ("signature-estate", "residential", "village", "wellness-resort", "sanctuary", "healing", "education", "botanical", "recreation")
    def top_profile(w):
        a, b = np.array(w["a"]), np.array(w["b"]); L = w["len"]; u = (b - a) / L; flat = [(0, w["z1"]), (L, w["z1"])]
        rr = [R[x] for x in w["rooms"]]; open_top = w["ext"] or any(not r["ceiling"] for r in rr)
        if not open_top or not F.F or w["guard"]: return flat, False
        line = LineString([a, b]); S = {0., L}
        for f, *_ in F.F:
            i = line.intersection(f.boundary)
            for p in getattr(i, "geoms", [i]):
                if not p.is_empty:
                    for c in p.coords: S.add(float(np.clip((np.array(c[:2]) - a) @ u, 0, L)))
        S = sorted(S); prof = []; hit = False
        def zt(s):
            p = a + u * s; up = any(l > w["level"] and inner[l].buffer(.3).contains(Point(p)) for l in levels)
            z = None if up else F.z(*p, zmin=w["z1"] - .3)
            return z if z is not None and z < w["z1"] + 6.5 else None
        for s0, s1 in zip(S, S[1:]):
            if s1 - s0 < .02: continue
            z0, z1 = zt(s0 + .005), zt(s1 - .005)
            if z0 is None or z1 is None: prof += [(s0, w["z1"]), (s1, w["z1"])]
            else: hit = True; prof += [(s0, max(z0 + .03, w["z1"] - .02)), (s1, max(z1 + .03, w["z1"] - .02))]
        return prof or flat, hit
    # ---------------------------------------------------------------- walls
    def ends(w):
        """Offsets of the left and right faces at both ends, mitred where exactly two walls of one kind meet."""
        a, b = np.array(w["a"]), np.array(w["b"]); u = (b - a) / w["len"]; res = []; cap = []
        for e, (p, d) in enumerate(((a, -u), (b, u))):
            nb = []
            for v in walls:
                if v is w or v["level"] != w["level"] or v["guard"] != w["guard"]: continue
                for x, y in ((v["a"], v["b"]), (v["b"], v["a"])):
                    if math.dist(p, x) < .05: nb.append((v, (np.array(y) - x) / math.dist(x, y)))
            same = [n for n in nb if n[0]["ext"] == w["ext"]]; s2 = [0., 0.] if e == 0 else [w["len"]] * 2; cap.append(not nb)
            if not w["ext"] and any(n[0]["ext"] for n in nb): same = []
            if len(same) == 1:
                v, dv = same[0]; t = d if e else d; c = float(np.clip(-(t @ dv), -1, 1))     # walking out of w along d, then along v
                if abs(t[0] * dv[1] - t[1] * dv[0]) > 1e-3:
                    for i, sg in enumerate((1, -1)):       # left, right of w
                        o1 = perp(u) * sg * w["t"] / 2; side = 1 if (perp(t) @ perp(u)) > 0 else -1; o2 = perp(dv) * side * sg * v["t"] / 2
                        A = np.array([[u[0], -dv[0]], [u[1], -dv[1]]]); s = np.linalg.solve(A, o2 - o1)[0]
                        lim = 2.2 * max(w["t"], v["t"]); s2[i] += float(np.clip(s, -lim, lim))
            elif len(same) > 1 and w["ext"]: pass
            res.append(s2)
        return res, cap
    for wi, w in enumerate(walls):
        a, b = np.array(w["a"]), np.array(w["b"]); L = w["len"]; u = (b - a) / L; n = perp(u); t = w["t"]; z0 = w["z0"]; at = lambda s, off, z: (a[0] + u[0] * s + n[0] * off, a[1] + u[1] * s + n[1] * off, z)
        if w["guard"]:
            guard(g.at("interior"), at, L, z0, w["z1"], k); out["solids"].append(dict(w=wi, a=a, b=b, t=.08, z0=z0, z1=w["z1"], kind="guard")); continue
        (E0, E1), cap = ends(w); prof, hid = top_profile(w); w["prof"] = prof; ops = w["ops"]; holes = [sbox(o["s0"], o["z0"] if o["z0"] > z0 + .02 else z0 - 1, o["s1"], o["z1"]) for o in ops]; g.at("walls_ext" if w["ext"] else "walls_int")
        poly = w["m_out"] == "polycarbonate"
        for side, (i, m) in {1: (0, w["m_in"]), -1: (1, w["m_out"])}.items():
            s0, s1 = E0[i], E1[i]
            if s1 - s0 < .01: continue
            P = [(s0, z0), (s1, z0)] + [(s1 if j == 0 else (s0 if j == len(prof) - 1 else s), z) for j, (s, z) in enumerate(reversed(prof))]
            el = Polygon(P).buffer(0)
            for h in holes: el = el.difference(h)
            for p in polys(el):
                V, T = triangulate(p); X = np.array([at(s, side * t / 2, z) for s, z in V]); g.tris(X, T if side < 0 else T[:, ::-1], m)
        for (s, z), (s_, z_) in zip(prof, prof[1:]):
            if s_ - s > .01 and not hid: g.face([at(s if s else E0[1], -t / 2, z), at(s_ if s_ < L else E1[1], -t / 2, z_), at(s_ if s_ < L else E1[0], t / 2, z_), at(s if s else E0[0], t / 2, z)], w["m_out"])
        for e, s in ((0, 0), (1, L)):
            if cap[e]: h = prof[0 if e == 0 else -1][1]; f = [at(s, -t / 2, z0), at(s, t / 2, z0), at(s, t / 2, h), at(s, -t / 2, h)]; g.face(f if e else f[::-1], w["m_out"])
        for o in ops:
            s0, s1, a0, a1 = o["s0"], o["s1"], max(o["z0"], z0), o["z1"]; m = w["m_in"] if not w["ext"] else w["m_out"]; g.at("walls_ext" if w["ext"] else "walls_int")
            g.face([at(s0, -t / 2, a0), at(s0, t / 2, a0), at(s0, t / 2, a1), at(s0, -t / 2, a1)], m); g.face([at(s1, t / 2, a0), at(s1, -t / 2, a0), at(s1, -t / 2, a1), at(s1, t / 2, a1)], m); g.face([at(s0, -t / 2, a1), at(s0, t / 2, a1), at(s1, t / 2, a1), at(s1, -t / 2, a1)], m)
            if a0 > z0 + .02: g.face([at(s0, t / 2, a0), at(s0, -t / 2, a0), at(s1, -t / 2, a0), at(s1, t / 2, a0)], m)
            if o["type"] == "window": window(g, at, w, o, a0, a1, trim, k, z0); out["windows"] += 1
            else: door(g, at, u, n, w, o, a0, a1, trim, k, out, R)
            if not k and w["ext"] and w["m_out"] in ("rammed_earth", "limestone", "fieldstone", "earth_plaster") and s1 - s0 < 4.5:
                nxt = [p for p in ops if p is not o and p["s0"] < s1 + .15 and p["s1"] > s0 - .15]
                if a1 + .2 < w["z1"] and s0 > .2 and s1 < L - .2 and not nxt: bar(g.at("walls_ext"), at, s0 - .16, s1 + .16, -t / 2 - .012, -t / 2 + .06, a1, a1 + .16, "limestone" if w["m_out"] in ("fieldstone", "limestone") else "timber")
        # solid cells between openings (collision and navigation)
        cuts = sorted({0., L, *[o["s0"] for o in ops], *[o["s1"] for o in ops]})
        for s0, s1 in zip(cuts, cuts[1:]):
            if s1 - s0 < .015: continue
            m_ = (s0 + s1) / 2; z = z0
            for o in sorted([o for o in ops if o["s0"] < m_ < o["s1"]], key=lambda o: o["z0"]):
                if o["z0"] > z + .02: out["solids"].append(dict(w=wi, a=a + u * s0, b=a + u * s1, t=t, z0=z, z1=o["z0"], kind="wall"))
                if o["type"] == "window" and o.get("kind") != "aperture": out["solids"].append(dict(w=wi, a=a + u * s0, b=a + u * s1, t=.1, z0=max(o["z0"], z0), z1=o["z1"], kind="glass"))
                z = max(z, o["z1"])
            if w["z1"] > z + .02: out["solids"].append(dict(w=wi, a=a + u * s0, b=a + u * s1, t=t, z0=z, z1=w["z1"], kind="wall"))
        if not k and not poly and not q["agri"]:       # skirting
            for side in (1, -1):
                if w["ext"] and side < 0: continue
                rid = next((r["id"] for r in rooms if r["level"] == w["level"] and r["enclosed"] and RP[r["id"]].contains(Point(at(L / 2, side * (t / 2 + .1), 0)[:2]))), None)
                if not rid: continue
                s = max(t / 2, E0[0 if side > 0 else 1])
                for o in [o for o in ops if o["z0"] < z0 + .1] + [None]:
                    e = o["s0"] - .06 if o else min(L - .06, E1[0 if side > 0 else 1])
                    if e - s > .08: bar(g.at("walls_int"), at, s, e, *sorted((side * t / 2, side * (t / 2 + .014))), z0, z0 + .09, "timber_light", skip="back")
                    if o: s = o["s1"] + .06
    # ---------------------------------------------------------------- floors, ceilings, base
    wells = []
    for st in q["stairs"]:
        if "run" in st: r = st["run"]; wells.append(LineString([r["a"], r["b"]]).buffer(r["w"] / 2 + .03, cap_style=2)); st["poly"] = wells[-1]; st["zs"] = (r["z0"], r["z1"])
        else: pp = [Polygon(f["outline"]) for f in st["flights"]] + [Polygon(f["outline"]) for f in st["landings"] if f["z_m"] < max(f["z1_m"] for f in st["flights"]) - .1]; st["poly"] = unary_union(pp).buffer(.01, join_style=2); wells.append(st["poly"]); st["zs"] = (min(f["z0_m"] for f in st["flights"]), max(f["z1_m"] for f in st["flights"]))
    pools = [Polygon(l["poly"]).buffer(0) for l in q["landscape"] if l["kind"] == "pool"]; poolU = unary_union(pools) if pools else Polygon()
    for r in rooms:
        if not r["solid"]: continue
        p = RP[r["id"]]; p = p.difference(unary_union([x for x in pools if x.difference(p).area < .3 * x.area] or [Polygon()])); z = r["z"] - (.02 if r["kind"] == "court" else 0)
        for st in q["stairs"]:
            if st["zs"][0] < r["z"] - .5 <= st["zs"][1]: p = p.difference(st["poly"])
        g.at("floors"); g.prism(p, z, z, r["floor"], sides=False, caps=("top",)); r["_free"] = p
        if r["level"] > 0:
            g.prism(p, z - .28, z - .004, "plaster", caps=("bottom",))
    base = foot.buffer(.03, join_style=2).difference(poolU); low = min([r["z"] for r in rooms if r["level"] == 0] + [0])
    if low < -.05:      # sunken rooms: the base follows them down
        sunk = unary_union([RP[r["id"]] for r in rooms if r["z"] < -.05]); g.at("base").prism(base.difference(sunk), GRADE, -.006, "fieldstone", top="limestone", caps=("top",)); g.prism(sunk, low - .2, low - .01, "fieldstone", caps=("top",))
        out["sunk"] = True
    else: g.at("base").prism(base, GRADE, -.006, "fieldstone", top="limestone", caps=("top",))
    sky = [(s, sbox(s["c"][0] - s["size"][0] / 2, s["c"][1] - s["size"][1] / 2, s["c"][0] + s["size"][0] / 2, s["c"][1] + s["size"][1] / 2)) for s in q["skylights"]]
    for r in rooms:
        if not r["ceiling"] or not r["enclosed"] or not r["solid"]: continue
        p = RP[r["id"]]; grand = bool(re.search(r"living|great|hall|lounge|dining|library|gallery|sanctuary|meditation|yoga|council", r["use"].lower())) and r["kind"] == "room"; m = "cedar" if wood_ceiling and grand else "plaster"
        for st in q["stairs"]:
            if st["zs"][0] <= r["z"] + .5 < st["zs"][1]: p = p.difference(st["poly"])
        for s, b in sky:
            if s["room"] == r["id"]:
                p = p.difference(b); zt = F.z(*s["c"], zmin=r["ceil"] - .1) or s["z"]; c = list(b.exterior.coords)[:-1]
                c = c if Polygon(c).exterior.is_ccw else c[::-1]
                for i in range(4): j = (i + 1) % 4; g.at("ceilings").face([(*c[i], r["ceil"]), (*c[i], (F.z(*c[i]) or zt) + .02), (*c[j], (F.z(*c[j]) or zt) + .02), (*c[j], r["ceil"])], "plaster")
        g.at("ceilings").prism(p, r["ceil"], r["ceil"], m, sides=False, caps=("bottom",))
        if grand and not k and wood_ceiling and r["area"] > 14:
            x0, y0, x1, y1 = p.bounds; ax = 0 if x1 - x0 < y1 - y0 else 1; lo, hi = (y0, y1) if ax == 0 else (x0, x1); nb = max(1, int((hi - lo) / 1.3)); inn = p.buffer(-.04)
            for i in range(1, nb):
                c = lo + (hi - lo) * i / nb; ln = LineString([(x0 - 1, c), (x1 + 1, c)] if ax == 0 else [(c, y0 - 1), (c, y1 + 1)]).intersection(inn)
                for s in getattr(ln, "geoms", [ln]):
                    if s.length > .5: e = s.coords; g.beam((*e[0], r["ceil"] - .07), (*e[-1], r["ceil"] - .07), .11, .14, "timber", skip=("ends",))
    # ---------------------------------------------------------------- roofs
    roof(q, g, F, sky, shell, foot, k, out)
    for r in q["raw"]:
        if k and r["cat"] == "planting": continue
        g.at({"roof": "roof", "structure": "structure", "site": "site", "planting": "planting", "stair": "stairs"}.get(r["cat"], "detail"))
        P, N, U = r["P"], r["N"], r["UV"]
        T = r["T"]
        if r["cat"] != "roof" and len(T):      # an inlay or deck drawn level with the floor is laid 6 mm proud of it, or the two surfaces fight and render black
            A = P[T]; nz = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); up = nz[:, 2] > .95 * np.linalg.norm(nz, axis=1); lv = np.array(sorted({v["z"] for v in rooms} | {-.006})); hit = up & (np.abs(A[:, :, 2, None] - lv).min(2).max(1) < .004)
            if hit.any(): P = P.copy(); P[np.unique(T[hit]), 2] += .006; out["lifted"] = out.get("lifted", 0) + int(hit.sum())
        if k and len(T) > 700: T = T[np.argsort(-np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1))][:max(700, len(T) // 1)]
        for t in T:
            nn = N[t]; ln = np.linalg.norm(nn, axis=1)
            g.face(P[t], r["m"], normals=nn if (ln > .5).all() else None)
    for l in q["landscape"]:
        if l["kind"] == "pool" and not q["raw"]:
            p = Polygon(l["poly"]); g.at("site").prism(p.buffer(.35, join_style=2).difference(p), GRADE, .03, "travertine", caps=("top",)); g.prism(p, -1.4, -1.4, "fieldstone", sides=False, caps=("top",)); g.prism(p, -.09, -.09, "water", sides=False, caps=("top",))
            c = np.array(Polygon(l["poly"]).exterior.coords)
            for a, b in zip(c, c[1:]): 
                f = [(*a, -1.4), (*b, -1.4), (*b, .03), (*a, .03)]; g.face(f if not Polygon(l["poly"]).exterior.is_ccw else f[::-1], "fieldstone")
        if l["kind"] == "rill":
            ln = LineString(l["points"]).buffer(l["w_m"] / 2, cap_style=2, join_style=2); g.at("site").prism(ln.buffer(.12, join_style=2).difference(ln), GRADE, .012, "travertine", caps=("top",)); g.prism(ln, .004, .004, "water", sides=False, caps=("top",))
    # ---------------------------------------------------------------- stairs, approach, furniture, light
    for st in q["stairs"]: stair(g.at("stairs"), st, k, out)
    approach(q, g, out, foot, shell, k, R, poolU)
    out["pools"] = poolU; furnish(q, g, out, RP, k); lights(q, g, out, RP, F, k, R)
    out["foot"], out["shell"], out["pools"], out["RP"], out["F"] = foot, shell, poolU, RP, F
    return g, out

def bar(g, at, s0, s1, o0, o1, z0, z1, m, skip=()):
    B = [at(s0, o0, z0), at(s1, o0, z0), at(s1, o1, z0), at(s0, o1, z0)]; T = [(*p[:2], z1) for p in B]; g.hexa(B, T, m, grain=np.subtract(B[1], B[0]) if s1 - s0 > z1 - z0 else (0, 0, 1))

def guard(g, at, L, z0, z1, k):
    bar(g, at, 0, L, -.03, .03, z1 - .05, z1, "timber")
    if k: bar(g, at, 0, L, -.008, .008, z0 + .08, z1 - .08, "bronze"); return
    n = max(1, round(L / 1.4))
    for i in range(n + 1): s = L * i / n; bar(g, at, max(0, s - .025), min(L, s + .025), -.025, .025, z0, z1 - .05, "timber")
    bar(g, at, 0, L, -.015, .015, z0 + .08, z0 + .11, "bronze")
    for i in range(1, int(L / .11)): bar(g, at, i * .11 - .006, i * .11 + .006, -.006, .006, z0 + .11, z1 - .05, "bronze")

def window(g, at, w, o, z0, z1, trim, k, base):
    if o.get("kind") == "aperture": return
    s0, s1, t = o["s0"], o["s1"], w["t"]; W, H = s1 - s0, z1 - z0; m = "painted_steel" if w["m_out"] in ("polycarbonate", "painted_steel") else trim; c = -(t / 2 - .13) if w["ext"] and t > .25 else 0; d = .035; f = .05 if W > .6 else .035; g.at("joinery"); pane = "polycarbonate" if w["m_out"] == "polycarbonate" else "glass"
    for x in (s0, s1 - f): bar(g, at, x, x + f, c - d, c + d, z0, z1, m)
    for z in (z0, z1 - f): bar(g, at, s0 + f, s1 - f, c - d, c + d, z, z + f, m)
    n = max(1, math.ceil(W / 1.35)); tr = [z0 + 2.15] if z0 - base < .5 and H > 2.75 else []
    if not k or W > 2.2:
        for i in range(1, n): x = s0 + W * i / n; bar(g, at, x - .022, x + .022, c - d, c + d, z0 + f, z1 - f, m)
    if not k:
        for z in tr: bar(g, at, s0 + f, s1 - f, c - d + .005, c + d - .005, z, z + .045, m)
    g.at("glass"); q_ = [at(s0 + f, c, z0 + f), at(s1 - f, c, z0 + f), at(s1 - f, c, z1 - f), at(s0 + f, c, z1 - f)]; g.face(q_, pane)
    if w["ext"] and z0 - base > .25:
        g.at("joinery"); bar(g, at, s0 - .05, s1 + .05, -t / 2 - .045, c - d, z0 - .045, z0 + .004, "limestone")
        if not k: bar(g, at, s0 + .002, s1 - .002, c + d, t / 2 + .02, z0 + .001, z0 + .024, "timber_light")

LEAF = {"hinged": "hinge", "pair": "hinge", "swing": "hinge", "acoustic": "hinge", "insulated": "hinge", "glass": "hinge", "sliding": "slide", "pocket": "slide", "elephant door": "slide", "roller": "lift"}
def door(g, at, u, n, w, o, z0, z1, trim, k, out, R):
    s0, s1, t = o["s0"], o["s1"], w["t"]; W, H = s1 - s0, z1 - z0; ext = o["exterior"]; leaf = o["leaf"]; m = trim if ext else "timber_light"; g.at("joinery"); f = .035; ang = math.atan2(u[1], u[0])
    for x in (s0, s1 - f): bar(g, at, x, x + f, -t / 2 - .008, t / 2 + .008, z0, z1, m)
    bar(g, at, s0 + f, s1 - f, -t / 2 - .008, t / 2 + .008, z1 - f, z1, m)
    if not k and not ext:
        for sd in (1, -1):
            a, b = sorted((sd * (t / 2 + .008), sd * (t / 2 + .022)))
            for x in (s0 - .055, s1): bar(g, at, x, x + .055, a, b, z0, z1 + .055, m)
            bar(g, at, s0, s1, a, b, z1, z1 + .055, m)
    c0, c1 = s0 + f, s1 - f; cw = c1 - c0; h = H - f - .012; mid = at((s0 + s1) / 2, 0, z0); rr = [R[x]["area"] if x in R else 1e9 for x in o["between"]]
    rec = dict(id=o["id"], position=[mid[0], mid[1], z0], normal=[float(-n[0]), float(-n[1])], width=round(cw, 3), height=round(h, 3), between=o["between"], level=w["level"], exterior=ext, main=o["main"], leaf=leaf, opens=LEAF.get(leaf, "none"), leaves=[], wall_t=t, step_free=o.get("step_free", True))
    out["doors"].append(rec); 
    if leaf not in LEAF or leaf == "none":
        if leaf == "strip curtain":
            g.at("glass")
            for i in range(int(cw / .3)): bar(g, at, c0 + i * .3, c0 + i * .3 + .29, -.003 + .006 * (i % 2), .003 * (1 + i % 2), z0 + .02, z1 - f, "polycarbonate")
        return
    kind = LEAF[leaf]; glazed = ext and leaf in ("hinged", "pair", "sliding", "glass", "swing") and not o["main"] or leaf == "glass" or (o["main"] and leaf in ("pair", "sliding")); th = .06 if leaf in ("acoustic", "insulated") else .044
    left = 1 if ext or rr[0] >= rr[-1] else 1; off = t / 2 - th / 2 - .006 if t < .3 else 0.
    def leafgeo(W_, flip):
        L = G().at("leaf"); H_ = h; st = "timber" if ext else "timber_light"; y = th / 2
        if leaf in ("insulated", "acoustic", "roller", "elephant door"): st = "painted_steel" if leaf != "elephant door" else "cedar"
        if glazed:
            r = .10; L.box(0, -y, .005, r, y, H_, st); L.box(W_ - r, -y, .005, W_, y, H_, st); L.box(r, -y, .005, W_ - r, y, .2, st); L.box(r, -y, H_ - r, W_ - r, y, H_, st); L.face([(r, 0, .2), (W_ - r, 0, .2), (W_ - r, 0, H_ - r), (r, 0, H_ - r)], "glass")
            if not k and H_ > 2.3: L.box(r, -y + .006, 1.0, W_ - r, y - .006, 1.05, st)
        else:
            L.box(0, -y, .005, W_, y, H_, st, grain=(0, 0, 1))
            if not k and leaf not in ("roller", "acoustic", "insulated"):
                nb = max(2, round(W_ / (.14 if ext else .24)))
                for i in range(1, nb):
                    for sy in (-1, 1): x = W_ * i / nb; a, b = sorted((sy * y, sy * (y + .0015))); L.box(x - .003, a, .05, x + .003, b, H_ - .05, "timber" if st != "timber" else "cedar", skip=())
            if leaf == "roller" and not k:
                for i in range(int(H_ / .12)): L.box(0, y, i * .12 + .005, W_, y + .012, i * .12 + .05, st)
        if not k or o["main"]:
            for sy in (-1, 1):
                x = W_ - .07
                if o["main"] or kind == "slide" or W_ > 1.3: L.tube((x, sy * (y + .045), .85), (x, sy * (y + .045), 1.45), .011, "bronze", 8, cap=True); [L.tube((x, sy * y, z), (x, sy * (y + .045), z), .007, "bronze", 6) for z in (.92, 1.38)]
                else: L.tube((x, sy * y, 1.0), (x, sy * (y + .045), 1.0), .009, "bronze", 6); L.tube((x + .005, sy * (y + .045), 1.0), (x - .11, sy * (y + .045), 1.0), .008, "bronze", 8, cap=True)
        if flip: 
            import numpy as np
            M = G(); M.groups = {nd: {mm: [((P * [-1, 1, 1])[::-1], (N * [-1, 1, 1])[::-1], U[::-1]) for P, N, U in F] for mm, F in D.items()} for nd, D in L.groups.items()}; L = M
        return L
    two = leaf == "pair" or (cw > 1.45 and kind != "lift" and leaf != "elephant door"); W_ = cw / 2 if two else cw; hinge0 = s0 <= w["len"] - s1
    for i in range(2 if two else 1):
        fl = (i == 1) if two else not hinge0; s = c1 if fl else c0; pv = at(s, off, z0); a_open = (90 if not fl else -90) if kind == "hinge" else 0
        slide = None
        if kind == "slide": slide = [float(u[0] * W_ * .94 * (1 if fl else -1)), float(u[1] * W_ * .94 * (1 if fl else -1)), 0.]
        if kind == "lift": slide = [0., 0., h * .97]
        pvv = list(pv)
        if kind == "slide" and leaf != "pocket": pvv = list(at(s, t / 2 + th / 2 + .012, z0))
        rec["leaves"].append(dict(pivot=[float(x) for x in pvv], yaw=ang, open_deg=a_open, slide=slide, geo=leafgeo(W_ - .003, fl), width=W_))

def edges_of(faces):
    """Boundary edges of a facet set in plan and height, and the edges two facets share."""
    key = lambda p: tuple(np.round(p, 2)); E = {}
    for i, f in enumerate(faces):
        for a, b in zip(f, [*f[1:], f[0]]):
            if math.dist(a, b) > .02: E.setdefault(tuple(sorted((key(a), key(b)))), []).append((i, a, b))
    return [v[0] for v in E.values() if len(v) == 1], [v for v in E.values() if len(v) == 2]

def roof(q, g, F, sky, shell, foot, k, out):
    near = prep(shell.buffer(1.25)); opened = unary_union([Polygon(r["poly"]).buffer(0) for r in q["rooms"] if r["kind"] in ("open", "court") and r["level"] == 0] or [Polygon()])
    for r in q["roofs"]:
        t, m, sof = r["t"], r["m"], r["soffit"]; clear = m in ("polycarbonate", "glass"); fascia = "painted_steel" if clear else ("bronze" if m in ("roof_metal", "roof_metal_dark", "copper", "bronze") else "timber"); faces = [[tuple(map(float, p)) for p in f] for f in r["faces"]]
        for fi, f in enumerate(faces):
            P = np.array(f); c = P.mean(0); n = np.linalg.svd(P - c)[2][2]; n = n if n[2] > 0 else -n; pl = Polygon(P[:, :2]) if n[2] > .05 else None
            if pl is None or pl.buffer(0).area < 1e-4:
                g.at("roof").face(P, m); g.face(P[::-1], sof); continue
            pl = pl.buffer(0); ax, ay = -n[0] / n[2], -n[1] / n[2]; z = lambda V, o=0.: np.c_[V, c[2] + ax * (V[:, 0] - c[0]) + ay * (V[:, 1] - c[1]) + o]
            for s, b in sky:
                if pl.intersects(b) and abs(c[2] + ax * (s["c"][0] - c[0]) + ay * (s["c"][1] - c[1]) - s["z"]) < 1.2: pl = pl.difference(b)
            up = np.array([ax, ay, ax * ax + ay * ay]); up = up / np.linalg.norm(up) if np.linalg.norm(up) > 1e-3 else np.array([0, 1., 0])
            for p in polys(pl):
                V, T = triangulate(p); g.at("roof"); side = np.cross(up, n); g.tris(z(V, t), T, m, grain=side if m != "roof_metal" else up)
                if sof == m and clear: continue
                g.tris(z(V), T[:, ::-1], sof, grain=side)
                for ring in p.interiors:       # skylight kerb and glass
                    c_ = np.array(ring.coords); kb = z(c_[:, :2], t + .16); lo = z(c_[:, :2])
                    for i in range(len(c_) - 1): f_ = [lo[i], lo[i + 1], kb[i + 1], kb[i]]; g._out(f_, np.append(c_[:-1].mean(0), kb[:, 2].mean()), "bronze"); g._out([*f_][::1], np.append(c_[:-1].mean(0), 1e3), "bronze") if False else None; g.face([lo[i + 1], lo[i], kb[i], kb[i + 1]], "bronze"); g.face([lo[i], lo[i + 1], kb[i + 1], kb[i]], "bronze")
                    g.at("glass").face(kb[:-1] if np.cross(kb[1] - kb[0], kb[2] - kb[1])[2] > 0 else kb[:-1][::-1], "glass"); g.at("roof")
            slope = math.hypot(ax, ay); wide = pl.area
            if not k and (m in ("roof_metal", "roof_metal_dark", "copper") and wide > .8 or clear and (r.get("vault") or wide > 2)):      # standing seams / glazing bars down the slope
                d = up[:2] / max(np.linalg.norm(up[:2]), 1e-9) if slope > 1e-3 else np.array([0, 1.]); e = np.array([-d[1], d[0]]); s_ = np.array(MULTI(pl)) @ e; gap = .48 if not clear else 1.0; i0 = math.ceil(s_.min() / gap)
                if (s_.max() - s_.min()) / gap < 260:
                    while i0 * gap < s_.max() - .05:
                        o = e * i0 * gap; ln = LineString([o - d * 200, o + d * 200]).intersection(pl); i0 += 1
                        for sg in getattr(ln, "geoms", [ln]):
                            if sg.length < .15: continue
                            cs = np.array(sg.coords); A = z(cs[[0, -1]], t + .012 if not clear else -.03); g.at("roof").beam(A[0], A[1], .022 if not clear else .05, .03 if not clear else .07, m if not clear else "painted_steel", up=n, skip=("ends",))
        bnd, shared = edges_of(faces); allp = np.array([p for f in faces for p in f])
        for fi, a, b in bnd:
            P = np.array(faces[fi]); area2 = Polygon(P[:, :2]).exterior; a, b = np.array(a), np.array(b); ccw_ = area2.is_ccw; g.at("roof"); q_ = [a, b, b + [0, 0, t], a + [0, 0, t]]; g.face(q_ if ccw_ else q_[::-1], fascia if not clear else m)
            if k or t < .06: continue
            d = b - a; L = np.linalg.norm(d); cz = P[:, 2].mean(); out_ = np.array([d[1], -d[0]]) * (1 if ccw_ else -1); out_ = out_ / max(np.linalg.norm(out_), 1e-9)
            if abs(d[2]) < .02 and a[2] < cz - .05 and L > 1.2 and not clear:       # gutter and rain chain on the eaves
                o = np.array([*out_ * .06, t * .55]); g.tube(a + o, b + o, .055, fascia, 8, cap=True); mid = Point((a + b)[:2] / 2 + out_ * .3)
                if L > 2.4 and not foot.contains(mid):
                    for e in (a + d / L * .25,): z0 = GRADE; low = e + o; g.tube((low[0], low[1], z0 + .1), (low[0], low[1], low[2]), .011, "bronze", 6); g.lathe((low[0], low[1], z0), [(.17, 0), (.2, .1), (.16, .1), (.02, .04)], "fieldstone", 12)
                n_ = int(L / .6)      # rafter tails under the overhang
                if n_ < 160 and sof == "cedar" and t < .32:
                    slope = np.linalg.svd(P - P.mean(0))[2][2]; slope = slope if slope[2] > 0 else -slope; ax, ay = -slope[0] / slope[2], -slope[1] / slope[2]
                    for i in range(1, n_):
                        e = a + d * i / n_; i2 = e[:2] - out_ * .55; w2 = np.array([*i2, e[2] - ax * out_[0] * .55 - ay * out_[1] * .55]); s_ = e - [*(out_ * .03), 0]; g.beam(s_ - [0, 0, .06], w2 - [0, 0, .06], .06, .11, "timber")
            # posts and a plate where the edge has no wall near it
        plinth = []
        for fi, a, b in bnd:
            a, b = np.array(a), np.array(b); L = math.dist(a, b); P = np.array(faces[fi])
            if L < .8 or abs(a[2] - b[2]) > .05 or a[2] > P[:, 2].min() + .35: continue
            mid = Point((a + b)[:2] / 2)
            if near.contains(mid) or near.contains(Point(a[:2] * .5 + b[:2] * .5)) or q["columns"]: continue
            ccw_ = Polygon(P[:, :2]).exterior.is_ccw; d = (b - a) / L; inn = perp(d[:2]) * (1 if ccw_ else -1); n_ = max(1, math.ceil(L / 3.4)); g.at("structure")
            A, B = a + [*inn * .25, 0] + d * .2, b + [*inn * .25, 0] - d * .2
            ax = Facets([dict(kind="facets", faces=[faces[fi]])]); zA = ax.z(*A[:2]); zB = ax.z(*B[:2])
            if zA is None or zB is None or not (1.9 < zA < 9): continue
            zt = min(zA, zB); g.beam((*A[:2], zt - .11), (*B[:2], zt - .11), .14, .22, "timber")
            for i in range(n_ + 1):
                p = A + (B - A) * i / n_; pp = Point(p[:2])
                if any(math.dist(p[:2], o) < .5 for o in out["posts"]) or shell.buffer(.1).contains(pp): continue
                z0 = 0 if foot.contains(pp) else -.02; g.lathe((p[0], p[1], z0), [(.13, 0), (.13, .12), (.085, .14)], "limestone", 12 if not k else 6); (g.lathe((p[0], p[1], z0 + .13), [(.085, 0), (.075, zt - .35 - z0)], "timber", 12 if not k else 6)); out["posts"].append((float(p[0]), float(p[1])))
            plinth.append(Polygon(np.array(faces[fi])[:, :2]).buffer(0))
        if plinth:
            pv = unary_union(plinth).difference(foot.buffer(.029, join_style=2))
            for p in polys(pv):
                if p.area > 1 and p.area < 400: g.at("base").prism(p, GRADE, -.006, "fieldstone", top="travertine", caps=("top",)); out.setdefault("porch", []).append(p)
        if not k and not clear:
            for v in shared:        # ridge and hip caps
                (i, a, b), (j, *_ ) = v; a, b = np.array(a), np.array(b); m_ = (a + b) / 2
                if np.array(faces[i])[:, 2].mean() < m_[2] - .04 and np.array(faces[j])[:, 2].mean() < m_[2] - .04: g.at("roof").beam(a + [0, 0, t + .02], b + [0, 0, t + .02], .22, .05, fascia if m != "roof_slate" else "roof_metal")
        for e in r.get("ends", []):
            n_ = np.cross(np.subtract(e[1], e[0]), np.subtract(e[2], e[0])); e = e if q["lineage"].startswith("L63") or n_[:2] @ (np.mean(e, 0)[:2] - min((np.mean(f, 0)[:2] for f in r["faces"]), key=lambda c: math.dist(c, np.mean(e, 0)[:2]))) >= 0 else e[::-1]; g.at("walls_ext").face(e, r["end_m"]); g.face(e[::-1], "plaster")
        for e in r.get("glazing", []): g.at("glass").face(e, "glass"); g.face(e[::-1], "glass")
def MULTI(pl): return [c for p in polys(pl) for c in p.exterior.coords]

def stair(g, st, k, out):
    runs = [dict(a=st["run"]["a"], b=st["run"]["b"], w=st["run"]["w"], z0=st["run"]["z0"], z1=st["run"]["z1"], n=st["run"]["n"])] if "run" in st else [dict(a=f["from"], b=f["to"], w=f["width_m"], z0=f["z0_m"], z1=f["z1_m"], n=f["risers"]) for f in st["flights"]]
    for r in runs:
        a, b = np.array(r["a"], float), np.array(r["b"], float); L = np.linalg.norm(b - a); u = (b - a) / L; n = perp(u); N = r["n"]; dz = (r["z1"] - r["z0"]) / N; T = L / max(1, N - 1) if "run" not in st else L / N; hw = r["w"] / 2; at = lambda s, o, z: (*(a + u * s + n * o), z)
        for i in range(N - (1 if "run" not in st else 0)):
            z = r["z0"] + dz * (i + 1); bar(g, at, i * T - .02, (i + 1) * T, -hw + .03, hw - .03, z - .045, z, "timber_light")
            if not k: bar(g, at, i * T, i * T + .018, -hw + .03, hw - .03, z - dz, z - .045, "plaster")
        for sd in (-1, 1):
            o0, o1 = sorted((sd * hw, sd * (hw - .035))); A = [at(0, o0, r["z0"]), at(L, o0, r["z1"] - .30), at(L, o1, r["z1"] - .30), at(0, o1, r["z0"])]; A = [(x, y, max(z, r["z0"])) for x, y, z in A]; B = [at(0, o0, r["z0"] + dz + .02), at(L, o0, r["z1"] + .02), at(L, o1, r["z1"] + .02), at(0, o1, r["z0"] + dz + .02)]; g.hexa(A, B, "timber")
            o = sd * (hw - .02); g.tube(at(0, o, r["z0"] + dz + .9), at(L, o, r["z1"] + .9), .021, "timber", 8 if not k else 5, cap=True)
            for i in range(0, N, 1 if not k else 4): s = min(L, (i + .5) * T); z = r["z0"] + (r["z1"] - r["z0"]) * s / L + dz * (1 - s / L); g.tube(at(s, o, z), at(s, o, z + .89), .008, "bronze", 5 if not k else 3)
        out["stairs"].append(dict(room=st.get("room"), bottom=[*map(float, a), r["z0"]], top=[*map(float, b), r["z1"]], width=r["w"], risers=N, riser=round(dz, 4), going=round(T, 4), poly=LineString([a, b]).buffer(hw, cap_style=2)))
    for l in st.get("landings", []) if "run" not in st else []:
        p = Polygon(l["outline"]); g.prism(p, l["z_m"] - .2, l["z_m"], "plaster", top="timber_light"); out.setdefault("landings", []).append((p, l["z_m"]))
        for x, y in list(p.exterior.coords)[:-1]: c = p.centroid; g.beam((x + (c.x - x) * .1, y + (c.y - y) * .1, st["zs"][0]), (x + (c.x - x) * .1, y + (c.y - y) * .1, l["z_m"] - .2), .09, .09, "timber", up=(0, 1, 0), skip=("ends",))

def approach(q, g, out, foot, shell, k, R, pool):
    """Every outer door meets the ground: a landing, two easy steps, and at the main door a 1:12 ramp."""
    base = unary_union([foot, *out.get("porch", [])]).buffer(.06, join_style=2).buffer(-.06, join_style=2); used = []; g.at("base"); marks = []
    D = sorted([d for d in out["doors"] if d["exterior"] and d["level"] == 0], key=lambda d: not d["main"])
    if D and not any(d["main"] for d in D): D[0]["main"] = True
    wet = lambda d: not pool.is_empty and pool.distance(Point(np.array(d["position"][:2]) + np.array(d["normal"]) * 2.2)) < 1.2
    if D and wet(D[0]) and not all(wet(d) for d in D): D[0]["main"] = False; D.sort(key=wet); D[0]["main"] = True
    if not D:      # open pavilions: the approach meets the middle of the front edge
        x0, y0, x1, y1 = base.bounds; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; E_ = [([cx, y0 + .5, 0], [0., -1.]), ([cx, y1 - .5, 0], [0., 1.]), ([x1 - .5, cy, 0], [1., 0.]), ([x0 + .5, cy, 0], [-1., 0.])]; ps, nm = next((e for e in E_ if pool.is_empty or pool.distance(Point(e[0][0] + e[1][0] * 2, e[0][1] + e[1][1] * 2)) > .6), E_[0]); D = [dict(position=ps, normal=nm, width=1.8, main=True, exterior=True, virtual=True, between=[], id="A000")]
    for d in D:
        n = np.array(d["normal"]); p = np.array(d["position"][:2]); z = d["position"][2]
        if not d.get("virtual") and shell.contains(Point(p + n * .8)) and not shell.contains(Point(p - n * .8)): n = -n; d["normal"] = [float(x) for x in n]
        ray = LineString([p + n * .02, p + n * 40]); s = .02
        for i in range(1, 400):
            if not base.contains(Point(p + n * (i * .1))): s = i * .1; break
        cl = [d_ for d_ in np.arange(0, 1.6, .2) if shell.distance(Point(p + n * (s + d_))) < 1e-6]
        d["edge"] = float(s); e = p + n * s; d["outside"] = [float(x) for x in e + n * (3. if d["main"] else 1.2)]
        if s > 14 or any(math.dist(e, m) < 1.2 for m in marks) or pool.distance(Point(e + n * .6)) < .5: continue
        # step back to the true edge of the base
        lo, hi = max(0, s - .12), s
        for _ in range(12): m_ = (lo + hi) / 2; lo, hi = (m_, hi) if base.contains(Point(p + n * m_)) else (lo, m_)
        e = p + n * hi; r = np.array([-n[1], n[0]]); W = max(1.5, d["width"] + .5) if not d["main"] else max(2.2, d["width"] + 1.0); dep = 1.25 if not d["main"] else 1.6
        at = lambda a, o, z_: (*(e + r * a + n * o), z_); land = Polygon([at(-W / 2, 0, 0)[:2], at(W / 2, 0, 0)[:2], at(W / 2, dep, 0)[:2], at(-W / 2, dep, 0)[:2]])
        if any(land.intersects(x) for x in used) or land.intersection(shell).area > .3: marks.append(e); continue
        land_ = land.difference(base.buffer(.03, join_style=2))
        g.at("base").prism(land_, GRADE, -.008, "fieldstone", top="travertine", caps=("top",)); used.append(land.buffer(.1)); marks.append(e)
        st = Polygon([at(-W / 2, dep, 0)[:2], at(W / 2, dep, 0)[:2], at(W / 2, dep + .38, 0)[:2], at(-W / 2, dep + .38, 0)[:2]]); g.prism(st, GRADE, -.154, "travertine", caps=("top",))
        if d["main"]:
            for sd in (1, -1):
                L = 12 * .29; Q = [at(sd * W / 2, .05, 0), at(sd * (W / 2 + L), .05, 0), at(sd * (W / 2 + L), 1.45, 0), at(sd * W / 2, 1.45, 0)]; pr = Polygon([x[:2] for x in Q])
                if pr.intersects(base.buffer(-.05)) or pr.intersects(pool): continue
                hA, hB = -.008, GRADE + .004; lo_ = [(x, y, GRADE) for x, y, _ in Q]; hi_ = [(*Q[0][:2], hA), (*Q[1][:2], hB), (*Q[2][:2], hB), (*Q[3][:2], hA)]
                if sd < 0: lo_, hi_ = lo_[::-1], hi_[::-1]
                g.hexa(lo_, hi_, "travertine", skip=("bottom",)); out["ramp"] = [list(map(float, x[:2])) for x in Q]
                for y in (.08, 1.42): g.tube(at(sd * W / 2, y, .88), at(sd * (W / 2 + L), y, .6), .02, "bronze", 6, cap=True); [g.tube(at(sd * (W / 2 + L * f), y, hA + (hB - hA) * f), at(sd * (W / 2 + L * f), y, .88 - .28 * f), .015, "bronze", 6) for f in (0.02, .33, .66, .98)]
                break
        c = d.get("canopy") if not d.get("virtual") else None
        for o in q["walls"]:
            for x in o["ops"]:
                if x["id"] == d["id"]: c = x.get("canopy")
        if c and q["roofs"]:
            w_, dp, zs = c.get("width_m", W), c.get("depth_m", 1.5), c.get("soffit_z_m", c.get("soffit_m", 2.5)); at2 = lambda a, o, z_: (*(p + r * a + n * o), z_); s0 = d.get("wall_t", .3) / 2; ov = Polygon([at2(-w_ / 2, s0 + .1, 0)[:2], at2(w_ / 2, s0 + .1, 0)[:2], at2(w_ / 2, dp, 0)[:2], at2(-w_ / 2, dp, 0)[:2]]); zz = out_roof(q, ov.centroid)
            if dp > .4 and (zz is None or zz > zs + .35):
                g.at("roof"); B = [at2(-w_ / 2, s0, zs), at2(w_ / 2, s0, zs), at2(w_ / 2, dp, zs), at2(-w_ / 2, dp, zs)]; B = B if Polygon([x[:2] for x in B]).exterior.is_ccw else B[::-1]; g.prism(Polygon([x[:2] for x in B]), zs, zs + .14, "bronze", top="roof_metal", bottom="cedar")
                if dp > 1.2:
                    for sd in (-1, 1): x, y, _ = at2(sd * (w_ / 2 - .15), dp - .15, 0); g.at("structure").lathe((x, y, -.01), [(.12, 0), (.12, .1), (.07, .12), (.065, zs + .01)], "timber", 12 if not k else 6); out["posts"].append((float(x), float(y)))
    out["entry"] = D[0]
def out_roof(q, p): return Facets(q["roofs"]).z(p.x, p.y)

# -------------------------------------------------------------------- furniture
NAT = {"bed", "wc", "treatment-table", "rest-lounger", "shower"}
def put(g, kind, w, d, h, cx, cy, rot, z, k, **kw):
    q = G(); FU.KIND[kind](q, w, d, h, k, **kw); g.moved(q, rotz(rot), np.array([cx, cy, z]))
def rectp(cx, cy, w, d, rot): c, s = math.cos(rot), math.sin(rot); return Polygon([(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])

def furnish(q, g, out, RP, k):
    g.at("furniture"); byroom = {}
    for f in q["furniture"]: byroom.setdefault(f["room"], []).append(f)
    zof = {r["id"]: r["z"] for r in q["rooms"]}
    for rid, L in byroom.items():
        P = RP.get(rid)
        if P is None: continue
        C = lambda f: ((f["bbox"][0] + f["bbox"][2]) / 2, (f["bbox"][1] + f["bbox"][3]) / 2); seats = [C(f) for f in L if f["kind"] in ("seat", "cushion") and "bbox" in f]; tables = [(C(f), f) for f in L if f["kind"] in ("table6", "desk", "island") and "bbox" in f]; ring = False
        if len(seats) > 5: sc = np.mean(seats, 0); dd = np.linalg.norm(np.array(seats) - sc, axis=1); ring = dd.std() / dd.mean() < .3
        focus = np.array([P.centroid.x, P.centroid.y]); mr = P.minimum_rotated_rectangle.exterior.coords; e0, e1 = np.subtract(mr[1], mr[0]), np.subtract(mr[2], mr[1]); ax = e0 if np.linalg.norm(e0) > np.linalg.norm(e1) else e1; ax = ax / np.linalg.norm(ax)
        if len(seats) > 5 and not ring: s_ = np.mean(np.array(seats) @ ax); ax = ax * (1 if focus @ ax > s_ - .05 else -1)
        for f in L:
            z = zof[rid]; h = f["z1"] - f["z0"]; kd = f["kind"]
            if "bbox" not in f:
                if kd == "rug": p = Polygon(f["poly"]); g.prism(p, z, z + .012, "wool", caps=("top",)); g.prism(p.buffer(-.12), z + .013, z + .013, "linen", sides=False, caps=("top",))
                out["furniture"].append(dict(kind=kd, room=rid, poly=Polygon(f["poly"]), z=z, drawn=True, solid=False)); continue
            x0, y0, x1, y1 = f["bbox"]; W, D = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = h if h > .05 else FU.HEIGHT.get(kd, .5)
            if kd in ("seat", "cushion", "armchair"):
                near = min(tables, key=lambda t: math.dist(t[0], (cx, cy)), default=None); tgt = None
                if near and math.dist(near[0], (cx, cy)) < 1.7: b = near[1]["bbox"]; tgt = np.array([np.clip(cx, b[0], b[2]), np.clip(cy, b[1], b[3])]) - (cx, cy)
                if tgt is None or np.linalg.norm(tgt) < .05: tgt = (np.mean(seats, 0) if ring else focus) - (cx, cy) if ring or kd == "armchair" or len(seats) <= 5 else ax
                if np.linalg.norm(tgt) < .05: tgt = np.array([0, -1.])
                rot = math.atan2(tgt[1], tgt[0]) + math.pi / 2
                if not ring: rot = round(rot / (math.pi / 2)) * math.pi / 2
            else:
                B = P.exterior; cand = []
                for i, (dx, dy) in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0))):       # back towards +y, -x, -y, +x
                    w_, d_ = (W, D) if i % 2 == 0 else (D, W)
                    good = (d_ >= w_ - .02) if kd in NAT else (w_ >= d_ - .02); e = Point(cx + dx * W / 2, cy + dy * D / 2); cand.append((not good, round(B.distance(e), 2), i))
                rot = min(cand)[2] * math.pi / 2
            i = round(rot / (math.pi / 2)) % 4; w_, d_ = (W, D) if i % 2 == 0 or kd in ("seat", "cushion", "armchair") else (D, W); kw = {}
            if kd == "table6" and any(math.dist(s, (cx, cy)) < 1.5 for s in seats): kw["seats"] = False
            if kd == "counter": kw["upper"] = P.exterior.distance(rectp(cx, cy, W, D, 0)) < .3
            if kd == "bench" and w_ > 2.5: h = max(h, .4)
            put(g, kd, w_, d_, h, cx, cy, rot, z + max(0, f["z0"] - z), k, **kw); out["furniture"].append(dict(kind=kd, room=rid, poly=rectp(cx, cy, W, D, 0 if not ring or kd not in ("seat", "cushion") else rot), z=z, h=h, drawn=True, solid=kd not in FU.NO_OBSTACLE))
    done = set(byroom)
    for r in q["rooms"]:
        if r["id"] in done or not r["solid"] or r["kind"] in ("stair", "lift", "void", "walled"): continue
        auto(q, r, g, out, RP[r["id"]], k)

# room use -> (kind, width, depth, wall/centre), in order of importance. New in L74: the L63 concepts name rooms but draw no furniture.
SETS = [(r"bunk", [("bed", 1.0, 2.05, "w")] * 2), (r"suite|bedroom|sleeping|cabin|guest room|tiny|cell", [("bed", 1.6, 2.1, "w"), ("nightstand", .5, .45, "bed"), ("nightstand", .5, .45, "bed"), ("wardrobe", 1.8, .6, "w"), ("armchair", .8, .8, "w")]),
        (r"kitchen", [("counter", 3.6, .62, "w"), ("counter", 1.8, .62, "w"), ("island", 2.4, 1.0, "c")]), (r"dining|food hall|café|cafe|table", [("table6", 1.8, .9, "c")] * 8), (r"living|great|hearth|lounge|family|snug|garden room|home [we0-9]", [("hearth", 1.7, .55, "w"), ("rug", 2.8, 2.0, "c"), ("coffee", 1., 1., "on"), ("sofa", 2.2, .9, "near"), ("armchair", .8, .8, "w"), ("armchair", .8, .8, "w"), ("planter", .5, .5, "w")]),
        (r"home [we0-9]|kitchen and|and kitchen", [("table6", 1.8, .9, "c")]), (r"bath|washroom|wcs?\b|wet core", [("wc", .45, .7, "w"), ("lavatory", .6, .48, "w"), ("shower", .9, 1.2, "w"), ("tub", 1.6, .75, "w")]), (r"study|office|bay|meeting", [("desk", 1.6, .8, "w")] * 4 + [("shelving", 1.8, .4, "w")] * 2), (r"library|reading|seed library|exhibition", [("shelving", 2.7, .4, "w")] * 6 + [("table6", 1.8, .9, "c")] * 2),
        (r"class|commons|council", [("table6", 1.8, .9, "c")] * 6 + [("shelving", 1.8, .4, "w")] * 2), (r"studio|workshop|tool|finishing|lab", [("workbench", 2.0, .8, "c")] * 3 + [("shelving", 1.8, .5, "w")] * 3), (r"garage", [("shelving", 1.8, .5, "w")]), (r"glasshouse|nursery|growing|potting|harvest", [("growbench", 2.4, .9, "c")] * 8), (r"laundry|utility|pantry|stores?\b|cold|vault|preserv", [("shelving", 1.8, .5, "w")] * 3 + [("washer", .6, .6, "w")]),
        (r"sauna", [("sauna-bench", 2.2, 1.6, "w")]), (r"changing", [("bench", 1.5, .45, "w")] * 3 + [("wardrobe", 1.8, .6, "w")]), (r"rest room|relax", [("rest-lounger", .7, 2., "w")] * 4), (r"wellness|treatment", [("treatment-table", .7, 1.9, "c"), ("shelving", 1.2, .4, "w")]), (r"entry|foyer|arrival hall|reception|coats", [("bench", 1.5, .45, "w"), ("planter", .5, .5, "w")]),
        (r"sanctuary|chamber|movement|stillness|dawn|alcove", [("cushion", .7, .7, "ring")] * 12 + [("bench", 1.5, .45, "w")] * 2), (r"gathering|stage|hall", [("bench", 2.4, .45, "row")] * 10), (r"court|terrace|porch|garden|deck|shelter|pavilion|pergola|lookout|green|cloister|atrium|grove|hide|bridge", [("bench", 1.8, .45, "w")] * 2 + [("planter", .6, .6, "w")] * 4)]
def auto(q, r, g, out, P, k):
    use = (r["use"] + " " + r["name"]).lower(); items = []
    for pat, L in SETS:
        if re.search(pat, use): items += L
        if len(items) > 14: break
    if not items: return
    inn = P.buffer(-.2, join_style=2)
    if inn.is_empty or inn.geom_type != "Polygon": inn = max(polys(inn), key=lambda p: p.area, default=None)
    if inn is None or inn.area < 1.2: return
    doors = [d for d in out["doors"] if d["level"] == r["level"] and P.distance(Point(d["position"][:2])) < .3]; keep = [Point(d["position"][:2]).buffer(max(.95, d["width"] * .75)) for d in doors]
    for st in q["stairs"]:
        if P.intersects(st["poly"]): keep.append(st["poly"].buffer(.9))
    for c in q["columns"]: keep.append(Point(c[:2]).buffer(c[2] + .1))
    winlow = [LineString([np.array(w["a"]) + (np.array(w["b"]) - w["a"]) * (o["s0"] / w["len"]), np.array(w["a"]) + (np.array(w["b"]) - w["a"]) * (o["s1"] / w["len"])]).buffer(.35) for w in q["walls"] if w["level"] == r["level"] for o in w["ops"] if o["type"] == "window" and o["z0"] - w["z0"] < 1.7]
    block = unary_union(keep) if keep else Polygon(); placed = []; seg = [(np.array(a), np.array(b)) for a, b in zip(list(inn.exterior.coords), list(inn.exterior.coords)[1:]) if math.dist(a, b) > .5]
    ccw_ = inn.exterior.is_ccw; bed = None; rug = None; sofa_ = None
    dp = [Point(*(np.array(d["position"][:2]) + s * np.array(d["normal"]) * .5)) for d in doors for s in (1, -1)]; dp = [p for p in dp if P.contains(p)]
    def ok(p, margin):
        if not inn.buffer(.012).contains(p) or p.intersection(block).area > .01 or any(p.distance(o) < margin for o in placed): return False
        free = inn.buffer(-.02).difference(unary_union([x.buffer(.24) for x in [*placed, p]])); fp = polys(free)
        return not dp or any(all(c.distance(d) < .4 for d in dp) for c in fp)
    def walls_(w, d, tall):
        S = []
        for a, b in seg:
            L = math.dist(a, b); u = (b - a) / L; n = perp(u) * (1 if ccw_ else -1)
            if L < w * .75: continue
            for s in np.arange(min(w / 2 + .02, L / 2), max(L - w / 2, L / 2) + .01, max(.3, L / 14)):
                c = a + u * s + n * (d / 2 + .012); rot = math.atan2(-n[1], -n[0]) - math.pi / 2; p = rectp(*c, w, d, rot); bad = tall and any(p.intersects(x) for x in winlow); S.append((bad, -round(L, 1), abs(s - L / 2) if w > 1.5 else s % 7, tuple(c), rot, p))
        return sorted(S, key=lambda x: x[:3])
    def commit(kd, w, d, c, rot, p, solid=True):
        put(g.at("furniture"), kd, w, d, FU.HEIGHT[kd], c[0], c[1], rot, r["z"], k); out["furniture"].append(dict(kind=kd, room=r["id"], poly=p, z=r["z"], h=FU.HEIGHT[kd], drawn=False, solid=solid))
        if solid: placed.append(p)
    ctr = inn.centroid if inn.contains(inn.centroid) else inn.representative_point(); mr = inn.minimum_rotated_rectangle.exterior.coords; e0 = np.subtract(mr[1], mr[0]); e1 = np.subtract(mr[2], mr[1]); ax = e0 if np.linalg.norm(e0) >= np.linalg.norm(e1) else e1; al = np.linalg.norm(ax); ax = ax / al; ay = perp(ax); aw = min(np.linalg.norm(e0), np.linalg.norm(e1)); rx = math.atan2(ax[1], ax[0]); big = r["area"]
    cap_n = max(2, int(big / 2.2)); nr = sum(1 for i in items if i[3] == "ring"); ri = 0
    both = "kitchen" in use and bool(re.search(r"living|great|lounge|home [we0-9]", use)) and al > 4.5; KI = {"counter", "island", "table6"}; mid = np.array([ctr.x, ctr.y]); bias = lambda kd, c: (np.subtract(c, mid) @ ax) * (1 if kd in KI else -1) if both else 0.
    for kd, w, d, how in items:
        if len(placed) >= cap_n and kd != "rug": break
        cand = []; tall = FU.HEIGHT[kd] > 1.; margin = .05
        if how == "w": cand = [(c, rt, p) for bad, _, _, c, rt, p in walls_(w, d, tall) if not bad]
        elif how == "bed" and bed:
            c, rt = bed; e = np.array([math.cos(rt), math.sin(rt)]); b_ = np.array([-math.sin(rt), math.cos(rt)])
            for s in (1, -1): cc = np.array(c) + e * s * (.8 + w / 2 + .06) + b_ * (1.05 - d / 2); cand.append((tuple(cc), rt, rectp(*cc, w, d, rt)))
            margin = .0
        elif how == "on" and rug is not None: cand = [(rug, 0, Point(rug).buffer(w / 2))]
        elif how == "near" and rug is not None:
            for rt in (rx, rx + math.pi / 2, rx + math.pi, rx - math.pi / 2): b_ = np.array([-math.sin(rt), math.cos(rt)]); cc = np.array(rug) + b_ * 1.35; cand.append((tuple(cc), rt, rectp(*cc, w, d, rt)))
        elif how == "ring":
            a_ = 2 * math.pi * ri / nr; ri += 1; rad = min(aw * .32, 3.2)
            if rad > 1.1: c = (ctr.x + rad * math.cos(a_), ctr.y + rad * math.sin(a_)); rt = a_ - math.pi / 2; cand = [(c, rt, rectp(*c, w, d, rt))]
        elif how in ("c", "row"):
            sx, sy = (w + 1.3, d + (1.75 if kd == "table6" else 1.0)) if how == "c" else (w + .5, 1.15); pts = []
            for i in range(-6, 7):
                for j in range(-6, 7): pts.append((abs(i) + abs(j), ctr.x + ax[0] * i * sx + ay[0] * j * sy, ctr.y + ax[1] * i * sx + ay[1] * j * sy))
            cand = [((x, y), rx, rectp(x, y, w + (0 if kd != "table6" else .0), d + (.9 if kd == "table6" else 0), rx)) for _, x, y in sorted(pts)] if how == "c" else [((ctr.x + ay[0] * (i % 2 - .5) * (w + .6) + ax[0] * (i // 2 - 2) * 1.2, ctr.y + ay[1] * (i % 2 - .5) * (w + .6) + ax[1] * (i // 2 - 2) * 1.2), rx + math.pi / 2, rectp(ctr.x + ay[0] * (i % 2 - .5) * (w + .6) + ax[0] * (i // 2 - 2) * 1.2, ctr.y + ay[1] * (i % 2 - .5) * (w + .6) + ax[1] * (i // 2 - 2) * 1.2, w, d, rx + math.pi / 2)) for i in range(12)]; margin = .55 if kd != "rug" else 0
        if both and how in ("w", "c"):      # open plan: the kitchen keeps one end, the sitting area the other
            if how == "c" and kd in ("rug", "island"): cand = [(tuple(mid + ax * al * f * (-1 if kd in KI else 1)), rt) for f in (.24, .2, .28, .16, .1) for rt in (rx if kd == "rug" else rx + math.pi / 2, rx)]; cand = [(c, rt, rectp(*c, w, d, rt)) for c, rt in cand]
            else: cand.sort(key=lambda c: bias(kd, c[0]) > .4)
        if kd == "rug":
            cand = [(c, rt, p) for c, rt, p in cand if inn.contains(p)][:1]
            if cand and big > 14: c, rt, p = cand[0]; rug = tuple(c); commit(kd, w, d, c, rt, p, solid=False)
            continue
        for c, rt, p in cand[:90]:
            if ok(p, margin):
                commit(kd, w, d, c, rt, p)
                if kd == "bed": bed = (c, rt)
                break

def lights(q, g, out, RP, F, k, R):
    g.at("lighting"); add = lambda p, kind, cd, room: out["lights"].append(dict(position=[float(x) for x in p], kind=kind, lm=cd, room=room))
    sunny = {x for w in q["walls"] for o in w["ops"] if o["type"] == "window" or o.get("leaf") in ("glass", "sliding", "pair", "none") for x in w["rooms"]}
    for r in q["rooms"]:
        if not r["enclosed"] or not r["solid"] or r["kind"] in ("void", "walled", "court", "open"): continue
        P = RP[r["id"]]; inn = P.buffer(-.5); n = min(9, max(1, round(r["area"] / 18))); x0, y0, x1, y1 = P.bounds; c = P.centroid if P.contains(P.centroid) else P.representative_point(); pts = [(c.x, c.y)]
        if n > 1:
            nx = max(1, round(math.sqrt(n * (x1 - x0) / max(.1, y1 - y0)))); ny = max(1, math.ceil(n / nx)); g_ = [(x0 + (x1 - x0) * (i + .5) / nx, y0 + (y1 - y0) * (j + .5) / ny) for i in range(nx) for j in range(ny)]; pts = [p for p in g_ if inn.contains(Point(p))] or pts
        for x, y in pts[:12]:
            if any(st["poly"].buffer(.2).contains(Point(x, y)) for st in q["stairs"]) or any(math.dist((x, y), cc[:2]) < .4 for cc in q["columns"]): continue
            zc = r["ceil"] if r["ceiling"] else F.z(x, y, zmin=r["z"] + 2)
            if not r["ceiling"]:
                up = [q2["z"] - .3 for q2 in q["rooms"] if q2["level"] > r["level"] and q2["solid"] and RP[q2["id"]].contains(Point(x, y))]; zc = min(up) if up else zc
                if zc is None: zc = min(r["ceil"], r["z"] + 3.4) if not q.get("over") else None
                if zc is None: continue
            pend = zc - r["z"] > 2.75 and r["kind"] == "room"
            add(FU.pendant(g, x, y, zc, min(max(.55, zc - r["z"] - 2.35), 6), .22 if zc - r["z"] < 4 else .34, k) if pend else FU.ceiling(g, x, y, zc, k), "pendant" if pend else "ceiling", (900 if pend else 700) * min(9., max(1., (zc - r["z"]) / 4.5) ** 2) * (1 if r["id"] in sunny else 2.2), r["id"])
    lit = {l["room"] for l in out["lights"]}      # open terraces, courts and halls with nothing to hang from: low lanterns along the edge
    for r in q["rooms"]:
        if not r["solid"] or r["id"] in lit or r["kind"] in ("void", "walled", "pool", "lift") or r["area"] < 6 or r["level"] > 0 and not r["enclosed"]: continue
        inn = RP[r["id"]].buffer(-.4)
        for ring in polys(inn):
            L_ = ring.exterior.length; m_ = min(12, max(2, round(L_ / 6)))
            for i in range(m_ * 2 if len(ring.exterior.coords) > 9 else m_):
                b = ring.exterior.interpolate((i + .5) / m_ * L_ if i < m_ else (i - m_ + .22) / m_ * L_)
                if i >= m_ and sum(l["room"] == r["id"] for l in out["lights"]) >= m_: break
                if any(f["poly"].distance(b) < .25 for f in out["furniture"]) or any(math.dist((b.x, b.y), c[:2]) < c[2] + .25 for c in q["columns"]) or any(math.dist((b.x, b.y), d["position"][:2]) < d["width"] / 2 + .5 for d in out["doors"]) or any(st["poly"].distance(b) < .3 for st in q["stairs"]) or (not out["pools"].is_empty and out["pools"].distance(b) < .2): continue
                z = r["z"]; g.lathe((b.x, b.y, 0), [(.075, z), (.075, z + .03), (.03, z + .04), (.03, z + .5)], "bronze", 5 if k else 10); g.lathe((b.x, b.y, 0), [(.05, z + .5), (.06, z + .54), (.06, z + .66), (.03, z + .7)], "lamp", 5 if k else 10); add((b.x, b.y, z + .85), "lantern", 380 * (6 if r["area"] > 60 and F.z(b.x, b.y, zmin=r["z"] + 2) is not None else 1), r["id"])
    for d in out["doors"]:
        if d["exterior"] and d["level"] == 0:
            n = np.array(d["normal"]); s = np.array([-n[1], n[0]]); done = 0
            for sg in (1, -1):
                p = np.array(d["position"][:2]) + s * sg * (d["width"] / 2 + .33); 
                hit = any(x["kind"] == "wall" and x["z0"] < 1.6 and x["z1"] > 2.2 and LineString([x["a"], x["b"]]).distance(Point(p)) < .03 and x["w"] is not None for x in out["solids"])
                if hit and (d["main"] or not done): done += 1; e = p + n * (d["wall_t"] / 2); add(FU.sconce(g, (e[0], e[1], d["position"][2] + 1.95), n, k), "sconce", 420, "outside")
