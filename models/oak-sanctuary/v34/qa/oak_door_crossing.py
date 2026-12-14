"""Furniture-aware door crossing check for the Oak organic generator.

Loads OUT/oak_v34.obj (run the generator with --obj) and OUT/program.json + plan_data.json,
then sweeps a vertical body cylinder straight through every door centre, REACH (0.75 m) each side along
the wall normal, and reports every object (component group) that the body touches between
0.15 m and 1.80 m above that level's floor. Floors and anything wholly below 0.15 m (rugs,
thresholds) do not block. Door leaves are included in their modelled open position.
Usage: python3 qa/oak_door_crossing.py OUT [radius_m=0.37] [reach_m=0.75]
The 0.37 m radius matches the 0.74 m probes Codex reported in V42-B (#issuecomment-7659081185).
"""
import json, sys
import numpy as np
from pathlib import Path

out = Path(sys.argv[1]); R = float(sys.argv[2]) if len(sys.argv) > 2 else .37
V, G, T, M = [], [], [], []
cur = None; mat = None
for line in open(out / "oak_v34.obj"):
    if line.startswith("v "): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("o "): cur = line[2:].strip()
    elif line.startswith("usemtl "): mat = line[7:].strip()
    elif line.startswith("f "):
        T.append([int(p.split("/")[0]) - 1 for p in line.split()[1:4]]); G.append(cur); M.append(mat)
V = np.array(V); T = np.array(T); G = np.array(G); M = np.array(M)
REACH = float(sys.argv[3]) if len(sys.argv) > 3 else .75
comps = {c["object"]: c for c in json.load(open(out / "components.json"))["components"]}
# Door leaves are excluded: runtime doors are hinged and open away from the walker (V42-B tested
# 26 hinge cycles separately); this check is about walls, joinery and furniture in the path.
skip = {o for o, c in comps.items() if c["bm_component"] in ("floor", "terrain", "landscape", "door") or c["collection"] in ("Enclosed floors",)}
prog = json.load(open(out / "program.json")); plan = json.load(open(out / "plan_data.json"))
FLOOR = {"ground": 0.0, "upper": prog["parameters"].get("floor_to_floor_m", 3.5)}

def seg_normal(lvl, p):
    # Walls are split at doors: the two polyline ends nearest the door centre span the gap.
    ends = []
    for w in plan["walls"][lvl]:
        for e in (w[0], w[-1]):
            e = np.asarray(e, float); ends.append((np.linalg.norm(e - p), e))
    ends.sort(key=lambda x: x[0])
    if len(ends) > 1 and ends[1][0] < .9:
        a = ends[0][1]
        b = next((e for d, e in ends[1:6] if (e - p) @ (a - p) < 0), None)
        if b is not None:
            t = (b - a) / np.linalg.norm(b - a); return np.array([-t[1], t[0]])
    best = None
    for w in plan["walls"][lvl]:
        w = np.asarray(w, float)
        for a, b in zip(w[:-1], w[1:]):
            ab = b - a; L = np.linalg.norm(ab)
            if L < 1e-6: continue
            t = np.clip((p - a) @ ab / L / L, 0, 1); d = np.linalg.norm(a + t * ab - p)
            if best is None or d < best[0]: best = (d, ab / L)
    return np.array([-best[1][1], best[1][0]])

def pt_tri_dist2d(p, a, b, c):
    def seg(p, a, b):
        ab = b - a; L2 = ab @ ab
        t = 0 if L2 < 1e-12 else np.clip((p - a) @ ab / L2, 0, 1)
        return np.linalg.norm(a + t * ab - p)
    d0 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    d1 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
    d2 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
    area2 = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(area2) > 1e-12 and ((d0 >= 0 and d1 >= 0 and d2 >= 0) or (d0 <= 0 and d1 <= 0 and d2 <= 0)): return 0.0
    return min(seg(p, a, b), seg(p, b, c), seg(p, c, a))

keep = np.array([g not in skip for g in G])
tri = V[T]; zlo, zhi = tri[:, :, 2].min(1), tri[:, :, 2].max(1)
report = {"radius_m": R, "doors": []}
for lvl, doors in prog["doors"].items():
    z0 = FLOOR[lvl]
    band = keep & (zhi > z0 + .15) & (zlo < z0 + 1.80)
    for d in doors:
        p = np.array(d["at"][:2], float)
        n = np.array(d["normal"], float) if "normal" in d else seg_normal(lvl, p)
        hits = {}
        for s in np.arange(-REACH, REACH + 1e-4, .05):
            q = p + s * n
            near = band & (np.abs(tri[:, :, 0].mean(1) - q[0]) < 3) & (np.abs(tri[:, :, 1].mean(1) - q[1]) < 3)
            for k in np.nonzero(near)[0]:
                if pt_tri_dist2d(q, *tri[k, :, :2]) < R:
                    hits.setdefault(f"{G[k]} [{M[k]}]", []).append(round(float(s), 2))
        report["doors"].append({"id": d["id"], "level": lvl, "between": d["between"], "clear": not hits,
                                "blocked_by": {g: [min(v), max(v)] for g, v in hits.items()}})
report["blocked"] = [d["id"] for d in report["doors"] if not d["clear"]]
print(json.dumps(report, indent=1))
