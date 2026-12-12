"""Independent geometry validation for Oak Sanctuary scene.bin + groups.json.

Applies the V34-B production gate's definitions (production/bmtk/integrity.py) per object,
using the V35-A master.py partition of groups into objects/collections:
  degenerate face: area < 1e-8 m^2 on float32 coordinates
  zero-length edge: < 1e-6 m
  non-manifold edge: an edge (vertex-index pair) used by more than two faces
  inconsistent winding: a two-face edge traversed in the same direction by both faces
Also measures the south gallery roof junction at X=0 by slicing the roof groups.
Usage: python3 qa/validate.py IN_DIR OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np

AREA_EPS, LEN_EPS = 1e-8, 1e-6


def load(d):
    d = Path(d)
    groups, specs = json.loads((d / "groups.json").read_text())
    with (d / "scene.bin").open("rb") as f:
        magic, nv, nt, nm = map(int, np.fromfile(f, "<i4", 4))
        xyz = np.fromfile(f, "<f4", nv * 3).reshape(nv, 3)
        np.fromfile(f, "<f4", nv * 5)
        faces = np.fromfile(f, "<i4").reshape(nt, 4)
    return groups, specs, xyz, faces


def category(i, name):  # identical to models/v35-oak/master.py
    return ("Enclosed floors" if i < 2 else "Landscape" if name.startswith("Landscape")
            else "Interiors" if i in (13, 14, 15, 23) else "Architecture")


def edge_stats(tri):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    key = np.sort(e, 1)
    k = key[:, 0].astype(np.int64) << 32 | key[:, 1]
    uniq, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    # winding: for 2-face edges, directions must be opposite
    direction = np.where(e[:, 0] < e[:, 1], 1, -1)
    dsum = np.zeros(len(uniq), int)
    np.add.at(dsum, inv, direction)
    two = cnt == 2
    return {"edges": int(len(uniq)), "boundary": int((cnt == 1).sum()), "non_manifold": int((cnt > 2).sum()),
            "inconsistent_winding": int((two & (dsum != 0)).sum())}, uniq, cnt


def tri_area(xyz, tri):
    p = xyz[tri].astype(np.float64)
    return .5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)


def validate(d, cats=("Architecture", "Interiors")):
    groups, specs, xyz, faces = load(d)
    nt = len(faces)
    report, totals = [], {"degenerate_faces": 0, "non_manifold_edges": 0, "zero_length_edges": 0, "inconsistent_winding": 0}
    for i, (name, start) in enumerate(groups):
        end = groups[i + 1][1] if i + 1 < len(groups) else nt
        tri = faces[start:end, :3]
        cat = category(i, name)
        a = tri_area(xyz, tri)
        es, uniq, cnt = edge_stats(tri)
        ev = np.stack([uniq >> 32, uniq & 0xFFFFFFFF], 1)
        elen = np.linalg.norm(xyz[ev[:, 0]].astype(np.float64) - xyz[ev[:, 1]], axis=1)
        row = {"index": i, "object": name, "collection": cat, "triangles": int(len(tri)),
               "degenerate_faces": int((a < AREA_EPS).sum()), "zero_length_edges": int((elen < LEN_EPS).sum()), **es}
        if len(tri) and es["boundary"] == 0 and es["non_manifold"] == 0 and es["inconsistent_winding"] == 0:
            P = xyz[tri].astype(np.float64)
            row["closed_shell_signed_volume_m3"] = round(float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6), 4)
        if es["non_manifold"]:
            nm = ev[cnt > 2]
            row["non_manifold_locations"] = [[round(float(c), 3) for c in (xyz[u] + xyz[v]) / 2] for u, v in nm[:12]]
        report.append(row)
        if cat in cats:
            totals["degenerate_faces"] += row["degenerate_faces"]
            totals["non_manifold_edges"] += es["non_manifold"]
            totals["zero_length_edges"] += row["zero_length_edges"]
            totals["inconsistent_winding"] += es["inconsistent_winding"]
    return {"gate_collections": list(cats), "totals": totals, "objects": report,
            "mesh": {"vertices": int(len(xyz)), "triangles": int(nt)}}


def slice_x(xyz, tri, x0=0.0):
    """Intersect triangles with plane X=x0; return list of 2D segments (y,z)."""
    p = xyz[tri].astype(np.float64)
    s = p[:, :, 0] - x0
    hit = (s.min(1) < 0) & (s.max(1) > 0)
    segs = []
    for P, S in zip(p[hit], s[hit]):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (S[a] < 0) != (S[b] < 0):
                t = S[a] / (S[a] - S[b])
                q = P[a] + t * (P[b] - P[a])
                pts.append((q[1], q[2]))
        if len(pts) == 2:
            segs.append(pts)
    return np.array(segs).reshape(-1, 2, 2)


if __name__ == "__main__":
    res = validate(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
    print(json.dumps(res["totals"]))
    for r in res["objects"]:
        if r["collection"] in res["gate_collections"] and (r["degenerate_faces"] or r["non_manifold"]):
            print(f"  {r['index']:2d} {r['object'][:52]:52s} deg={r['degenerate_faces']:4d} nm={r['non_manifold']}")
