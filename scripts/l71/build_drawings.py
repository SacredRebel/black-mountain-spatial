#!/usr/bin/env python3
"""Buildings from Mark's L63-06 drawings, light enough for the map.

The collection has 60 drawn buildings. Those without a finished 3D model stood on the map as plain blocks. Mark's own
drawing program (docs/master-plan/l63) already knows every wall, window, door and roof of them, so this script runs it
unchanged and keeps only what can be seen from outside:

  far   outer wall faces, glass, roofs, floors of courts and terraces, pools            always on the map, one mesh
  near  the same with wall ends, window frames, roof undersides, pergola beams, steps   fetched when someone comes close

Nothing is designed here. Two things are read from the spec sheet instead of the program: the wall finish (the program
draws every wall in rammed earth; the sheet names the real one) and the door leaf, which the program leaves open.
These are still drawings, not finished models: the map says "early concept" on every one.

Run from the repository root:  python3 scripts/l71/build_drawings.py [--check]
Writes twin/data/drawings.json, drawings-far.bin, drawings-near.bin. Deterministic: --check rebuilds and compares.
"""
import json, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/master-plan/l63")); sys.dont_write_bytecode = True
import kit_l63 as K, plan_l63 as PL, concepts_l63 as CO  # noqa: E402

# the order is the material number in the files and in twin/drawings.mjs
KEYS = ["rammed_earth", "limestone", "lime", "cob", "cedar", "terracotta", "zinc", "copper", "sedum", "glass", "polycarb", "bronze", "travertine", "water", "gravel", "glulam"]
SAME = {"steel": "bronze", "meadow": "sedum", "oak_floor": "cedar", "poolbed": "gravel", "boulder": "limestone", "thatch_reed": "cedar", "linen": "lime", "hills": "sedum", "bark": "cedar", "leaf_oak": "sedum", "leaf_olive": "sedum", "leaf_sycamore": "sedum"}
WALLS = ("rammed_earth", "limestone", "lime", "cob", "cedar")
STEP = .002   # metres per step of a position: 2 mm, reaches 65 m


class Outside(K.Mesh):
    """Mark's mesh kit, keeping only what is seen from outside."""
    near, kinds, finish, own, m_ext, top_level, corners = False, {}, None, False, "rammed_earth", 0, frozenset()

    def _wall(s): return s.objects[s.obj] if s.objects else {}

    def wallseg(s, p, q, t, z0, z1, m_out, m_in=None, u0=0.):
        o = s._wall()
        if o.get("bm_component") != "wall": return super().wallseg(p, q, t, z0, z1, m_out, m_in, u0)
        if not o["exterior"] and not s.both(o): return   # inside the house
        if m_out == "bronze":
            if s.near: s.bar(p, q, t, z0, z1, m_out)
            return
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = np.linalg.norm(d)
        if L < 1e-4 or z1 - z0 < 1e-4: return
        d /= L; n = np.array([-d[1], d[0]]) * t / 2; m = s.finish or m_out; s.own = True
        if (*np.round(p, 3),) in s.corners: p = p - d * t / 2; u0 -= t / 2   # to the corner, where the program leaves a notch
        if (*np.round(q, 3),) in s.corners: q = q + d * t / 2
        L = np.linalg.norm(q - p); A, B, C, D = p - n, q - n, q + n, p + n
        def side(P, Q, a, b): s.face([(*P, z0), (*Q, z0), (*Q, z1), (*P, z1)], m, uv=[(a, z0), (b, z0), (b, z1), (a, z1)])
        side(A, B, u0, u0 + L)
        if s.both(o): side(C, D, u0 + L, u0)
        if s.near or s.both(o):
            s.face([(*A, z1), (*B, z1), (*C, z1), (*D, z1)], m); side(B, C, 0, t); side(D, A, 0, t)
        s.own = False

    def face(s, pts, m, uv=None):
        o = s._wall()
        if o.get("bm_component") == "wall" and not s.own and m not in ("glass", "bronze"):   # the piece between a wall and the sloping roof
            if not o["exterior"] or m != s.m_ext or s.level_of(o) < s.top_level: return   # its inner face, or under another storey
            m = s.finish or m
        if m == "glass" and o.get("bm_component") == "wall" and not s.near: pts = s.flush(pts, o["thickness_m"])
        super().face(pts, m, uv)

    def flush(s, pts, t):   # from afar a pane sits at the wall's outer face, so no reveal has to be drawn
        a = np.asarray(pts, float); d = (a[1] - a[0])[:2]; d /= np.linalg.norm(d); return a + np.array([d[1], -d[0], 0]) * (t / 2 - .02)

    def level_of(s, o): return int(o["name"].rsplit("_L", 1)[1])

    def both(s, o): return not any(s.kinds.get(r) == "room" for r in o["rooms"])   # a garden wall is seen from both sides

    def bar(s, p, q, t, z0, z1, m):   # a window bar: its outer face and two sides
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = np.linalg.norm(d)
        if L < 1e-4: return
        d /= L; n = np.array([-d[1], d[0]]) * t / 2
        A, B, C, D = p - n, q - n, q + n, p + n
        s.face([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], m)
        if z1 - z0 > L: s.face([(*B, z0), (*C, z0), (*C, z1), (*B, z1)], m); s.face([(*D, z0), (*A, z0), (*A, z1), (*D, z1)], m)
        else: s.face([(*A, z1), (*B, z1), (*C, z1), (*D, z1)], m)

    def dome(s, cx, cy, z0, R, rise, m_out, m_in, t=.18, n=40, rings=12, oculus=0.):
        k, before = (32, 8) if s.near else (18, 4), len(s.T)
        super().dome(cx, cy, z0, R, rise, m_out, "linen", t, k[0], k[1], oculus)
        inner = K.MAT_KEYS.index("linen")   # the inside shell is not seen
        keep = [i for i in range(before, len(s.T)) if s.T[i][3] != inner]
        s.T[before:] = [s.T[i] for i in keep]; s.O[before:] = [s.O[i] for i in keep]

    def vault(s, cx, cy, L, W, ang, z0, rise, m_out, m_in, t=.12, n=18):
        super().vault(cx, cy, L, W, ang, z0, rise, m_out, m_in, t, 16 if s.near else 8)

    def cyl(s, cx, cy, z0, z1, r0, r1, m, n=20, cap=True):
        k = n if n >= 36 else (8 if s.near else 5)
        super().cyl(cx, cy, z0, z1, r0, r1, m, min(k, 32 if s.near else 18) if n >= 36 else k, cap)

    def roof(s, facets, thick, m_top, m_soff="cedar", m_edge="bronze"):
        if s.near: return super().roof(facets, thick, m_top, m_soff, m_edge)
        n = len(s.T); super().roof(facets, thick, m_top, "linen", m_edge); s.drop(n, "linen")

    def drop(s, n, m):
        i = K.MAT_KEYS.index(m); keep = [k for k in range(n, len(s.T)) if s.T[k][3] != i]
        s.T[n:] = [s.T[k] for k in keep]; s.O[n:] = [s.O[k] for k in keep]

    def slab(s, poly, z0, z1, m_top, m_side=None, m_bot=None):
        o = s._wall(); c = o.get("bm_component")
        if c == "floor" and s.kinds.get(o.get("room")) == "room" and not s.near and o.get("level", 0) == 0:
            return   # the floor of a closed room
        n = len(s.T)
        roof = c == "roof"
        super().slab(poly, z0, z1, m_top, m_side, m_bot if roof and s.near else "linen")
        s.drop(n, "linen")

    def shrub(s, *a, **k): pass   # the map grows its own plants
    def tree(s, *a, **k): pass


def finish(spec):
    """The first wall material on the sheet; None keeps the program's."""
    return next((m["key"] for m in spec["materials"] if m["key"] in WALLS), None)


def building(c, spec, near):
    D = PL.Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D)
    kinds = {r["id"]: r["kind"] for r in D.rooms}
    Mesh = type("M", (Outside,), dict(near=near, kinds=kinds, finish=finish(spec), m_ext=D.m_ext, top_level=max(r["level"] for r in D.rooms),
                                  corners=frozenset((*np.round(e, 3),) for w in PL.plan_data(D)["walls"] for e in (w["p"], w["q"]))))
    PL.Mesh = Mesh; M, PD = PL.build3d(D, site=False)
    # door leaves: the drawing leaves the opening empty, the map cannot show an empty room behind it
    M.object("DOORS", bm_component="door")
    for w in PD["walls"]:
        if not w["ext"] or all(kinds.get(r) != "room" for r in w["rooms"]): continue
        p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L
        for o in w["openings"]:
            if o["kind"] in ("window", "glazing", "clerestory", "glass"): continue
            a, b = p + d * o["s0"], p + d * o["s1"]; z0, z1 = w["z0"] + o["sill"], w["z0"] + o["head"]
            wide = o["s1"] - o["s0"] > 1.3   # wide openings are folding glass, single ones a timber leaf
            leaf = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
            M.face(leaf if near else M.flush(leaf, w["t"]), "glass" if wide or o["kind"] == "aperture" else "cedar", uv=[(z0, 0), (z0, L), (z1, L), (z1, 0)] if not wide else None)
    (x0, y0), (x1, y1) = D.footprint_bbox(); mid = np.array([(x0 + x1) / 2, (y0 + y1) / 2, 0])
    P, N, UV, T, O = M.arrays(); comp = [M.objects[o].get("bm_component") for o in O]
    keys = [K.MAT_KEYS[t[3]] for t in T]; mat = [KEYS.index(SAME.get(k, k)) for k in keys]
    P = P.astype(float) - mid
    # a wall never stands through the roof over it (the program leaves its top a hand high in places)
    under = [(np.asarray(f, float) - mid) for rf in D.roofs if rf["kind"] == "facets" for f in rf["facets"]]
    wall_v = sorted({int(v) for i, t in enumerate(T) if comp[i] == "wall" for v in t[:3] if P[t[:3], 2].max() > 1.8})
    for f in under:
        n = np.cross(f[1] - f[0], f[2] - f[0])
        if abs(n[2]) < 1e-6: continue
        lo, hi = f[:, :2].min(0), f[:, :2].max(0); poly = [tuple(q[:2]) for q in f]
        for v in wall_v:
            x, y, z = P[v]
            if not (lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1]): continue
            top = f[0][2] - (n[0] * (x - f[0][0]) + n[1] * (y - f[0][1])) / n[2] - .06
            if top < z < top + 1.2 and K.point_in((x, y), poly): P[v, 2] = top
    # ground things sit just above the plinth the map builds under every site
    for i, t in enumerate(T):
        if keys[i] == "water": P[t[:3], 2] = -.015
    verts, order, tris = {}, [], []
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; fn = np.cross(B - A, C - A); ln = np.linalg.norm(fn, axis=1)
    for i, t in enumerate(T):
        if ln[i] < 1e-7: continue
        if keys[i] in ("poolbed",) or max(P[t[:3], 2]) < -.06: continue   # below the plinth
        f = fn[i] / ln[i]; ids = []
        for v in t[:3]:
            n = N[v] if np.linalg.norm(N[v]) > 1e-6 else f
            n = n / np.linalg.norm(n)
            k = (*np.round(P[v] / STEP).astype(int).tolist(), *np.round(n * 127).astype(int).tolist(), mat[i], *(int(round(((x + 300) % 600 - 300) * 100)) for x in UV[v]))
            if k not in verts: verts[k] = len(order); order.append(k)
            ids.append(verts[k])
        if len(set(ids)) == 3: tris.append(ids)
    V = np.array(order, np.int64); I = np.array(tris, np.uint32)
    assert abs(V[:, :3]).max() < 32767 and len(V) < 65536
    # plan frame (x east, y north, z up) -> the map's (x, up, -north)
    pos = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype("<i2"); nrm = np.stack([V[:, 3], V[:, 5], -V[:, 4], V[:, 6]], 1).astype("i1"); uv = np.clip(V[:, 7:9], -32767, 32767).astype("<i2")
    return pos, nrm, uv, I.astype("<u2")


def one(job):
    q, near = job
    return building(next(c for c in CO.REG if c["aid"] == q["asset_id"]), json.loads((ROOT / "docs/master-plan/l63" / q["folder"] / "spec-l63.json").read_text()), near)


def build():
    sites = [q for q in json.loads((ROOT / "twin/data/concept-sites.json").read_text())["sites"] if not q.get("model_site")]
    rows, bins = {}, {"far": bytearray(), "near": bytearray()}
    with ProcessPoolExecutor() as pool: made = iter(pool.map(one, [(q, near) for q in sites for near in (False, True)]))
    for q in sites:
        row = rows[q["asset_id"]] = {}
        for size in ("far", "near"):
            pos, nrm, uv, idx = next(made); out = bins[size]
            row[size] = [len(out), len(pos), len(idx) * 3]
            for a in (pos, nrm, uv, idx):
                out += a.tobytes()
                while len(out) % 4: out.append(0)
        row["top"] = round(float(pos[:, 1].max()) * STEP, 2)
    head = dict(schema="bm-drawn-buildings/1", step=STEP, uv_step=.01, materials=KEYS, source="docs/master-plan/l63, Mark's drawing program and spec sheets", note="far/near: [byte offset, vertices, indices]; blocks: positions i16x3, normal+material i8x4, uv i16x2, indices u16, each padded to 4 bytes", buildings=rows)
    return {"drawings.json": (json.dumps(head, separators=(",", ":")) + "\n").encode(), "drawings-far.bin": bytes(bins["far"]), "drawings-near.bin": bytes(bins["near"])}, rows


if __name__ == "__main__":
    files, rows = build(); bad = []
    for n, b in files.items():
        p = ROOT / "twin/data" / n
        if "--check" in sys.argv:
            if not p.exists() or p.read_bytes() != b: bad.append(n)
        else: p.write_bytes(b)
    import gzip
    print({n: (len(b), len(gzip.compress(b))) for n, b in files.items()}, "buildings", len(rows), "triangles", {k: sum(r[k][2] // 3 for r in rows.values()) for k in ("far", "near")})
    if "-v" in sys.argv:
        for k, r in rows.items(): print(k, r["far"][2] // 3, r["near"][2] // 3, r["top"])
    if bad: sys.exit("not what the drawings give today: " + ", ".join(bad))
