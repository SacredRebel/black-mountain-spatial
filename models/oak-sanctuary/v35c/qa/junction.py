"""South gallery roof junction at X=0, measured from generated triangles.
V34: free edges of 'Great room | sculptural roof shell' and 'Wing roofs | flowing shell'.
V35-C: continuity of 'Roof assembly' section loop through the former seam.
Usage: python3 junction.py IN_DIR"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from validate import load, slice_x

groups, specs, xyz, faces = load(sys.argv[1])
def tris(prefix):
    out = []
    for i, (n, s) in enumerate(groups):
        e = groups[i + 1][1] if i + 1 < len(groups) else len(faces)
        if n.startswith(prefix): out.append(faces[s:e, :3])
    return np.concatenate(out) if out else None

def loop_stats(segs):
    pts = np.round(segs.reshape(-1, 2), 6)
    u, inv, cnt = np.unique(pts, axis=0, return_inverse=True, return_counts=True)
    return int((cnt == 1).sum())

def z_at(segs, y):
    hits = []
    for (a, b) in segs:
        if (a[0] - y) * (b[0] - y) <= 0 and a[0] != b[0]:
            t = (y - a[0]) / (b[0] - a[0]); hits.append(a[1] + t * (b[1] - a[1]))
    return sorted(round(float(h), 4) for h in hits)

X0 = 5e-4
out = {"plane": "X = 0 (cut at +0.5 mm to avoid vertices lying on the plane)", "analytic_v34": {"wing_soffit_m": 7.400, "shell_top_at_eave_m": 6.765, "vertical_m": 0.635,
       "wing_hole_semi_axis_m": 8.300, "shell_eave_semi_axis_m": 8.255, "horizontal_m": 0.045}}
roof = tris("Roof assembly")
if roof is None:
    sh = np.concatenate([tris("Great room | sculptural"), tris("Great room | vaulted")]); wg = tris("Wing roofs")
    S = slice_x(xyz, sh, X0); W = slice_x(xyz, wg, X0); W = W[W[..., 1].min(1) > 6.95]
    S = S[(S[..., 0].max(1) < 1) & (S[..., 0].min(1) > -6)]; W = W[(W[..., 0].max(1) < 1) & (W[..., 0].min(1) > -6)]
    sy = S[..., 0].min(); wy = W[..., 0][W[..., 0] > -3.5].max()
    out["mesh"] = {"shell_free_edge_y_m": round(float(sy), 4), "wing_free_edge_y_m": round(float(wy), 4),
                   "shell_top_at_edge_m": round(float(S[..., 1][np.isclose(S[..., 0], sy)].max()), 4),
                   "wing_soffit_at_edge_m": round(float(W[..., 1][np.isclose(W[..., 0], wy)].min()), 4)}
    out["mesh"]["horizontal_separation_m"] = round(abs(out["mesh"]["wing_free_edge_y_m"] - out["mesh"]["shell_free_edge_y_m"]), 4)
    out["mesh"]["vertical_separation_m"] = round(out["mesh"]["wing_soffit_at_edge_m"] - out["mesh"]["shell_top_at_edge_m"], 4)
    out["status"] = "open: two independent roof surfaces with a slot between free edges"
else:
    R = slice_x(xyz, roof, X0)
    out["section_open_endpoints"] = loop_stats(R)
    out["roof_surfaces_at_former_seam"] = {f"y={y}": z_at(R, y) for y in (-2.80, -2.755, -2.20, -5.0, 0.0)}
    ys = R[..., 0].ravel()
    out["roof_extent_y_m"] = [round(float(ys.min()), 3), round(float(ys.max()), 3)]
    out["status"] = "closed" if out["section_open_endpoints"] == 0 else "OPEN"
print(json.dumps(out, indent=1))
