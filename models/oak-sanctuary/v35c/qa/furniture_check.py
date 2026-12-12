"""Furniture/fixture placement check: every vertex of each room-assigned component must lie inside
that room's raster mask (0.05 m) and between its floor and ceiling. Usage: furniture_check.py IN_DIR"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from validate import load
from matplotlib.path import Path as MPath
d = sys.argv[1]
groups, specs, xyz, faces = load(d)
comps = json.load(open(f"{d}/components.json"))["components"]
rooms = {r["code"]: r for r in json.load(open(f"{d}/rooms.json"))["rooms"]}
CEIL = {"ground": 3.2, "upper": 6.9}
out = []
for c in comps:
    rid = c.get("room")
    if not rid: continue
    r = rooms[rid]
    idx = np.concatenate([np.arange(a, b) for a, b in c["triangle_runs"]])
    v = xyz[np.unique(faces[idx, :3])].astype(float)
    inside = np.zeros(len(v), bool)
    for poly in r["boundary_polygons_xy"]:
        inside ^= MPath(np.array(poly)).contains_points(v[:, :2], radius=-0.0)
    z0 = r["floor_z_m"]; z1 = CEIL[r["level"]] if rid != "G01" else 9.0
    zbad = int(((v[:, 2] < z0 - 1e-3) | (v[:, 2] > z1 + 1e-3)).sum())
    out.append(dict(component=c["id"], room=rid, vertices=len(v), outside_room=int((~inside).sum()), outside_floor_ceiling=zbad,
                    max_outside_m=None))
bad = [o for o in out if o["outside_room"] or o["outside_floor_ceiling"]]
print(json.dumps({"checked": len(out), "failing": bad}, indent=1))
