"""Room connectivity check for the Oak organic generator's plan_data.json.

Rasterises each level's wall polylines (doors are gaps in those polylines) at
CELL metres, dilates by half a wall plus a body-radius margin, flood-fills from
the entry label and reports every room label it cannot reach. Exterior space is
not masked, so a room reachable only from outside counts as reachable: this is
an *enclosure* check (rooms with no opening at all), not an egress analysis.
Usage: python3 oak_connectivity.py plan_data.json [body_radius_m]
"""
import json, sys
import numpy as np
from scipy import ndimage
from skimage.draw import line

CELL = .04
plan = json.load(open(sys.argv[1]))
body = float(sys.argv[2]) if len(sys.argv) > 2 else .20
start_label = {"ground": "Entry hall and gallery", "upper": "Gallery bridge and corridor"}
report = {"revision": plan["revision"], "cell_m": CELL, "body_radius_m": body, "levels": {}}
for lvl, walls in plan["walls"].items():
    pts = np.concatenate([np.asarray(w, float) for w in walls])
    lo = pts.min(0) - 6; hi = pts.max(0) + 6
    shape = tuple(((hi - lo) / CELL).astype(int) + 1)
    grid = np.zeros(shape, bool)
    for w in walls:
        w = (np.asarray(w, float) - lo) / CELL
        for a, b in zip(w[:-1], w[1:]):
            rr, cc = line(int(a[0]), int(a[1]), int(b[0]), int(b[1]))
            grid[rr, cc] = True
    r = int(round((.08 + body) / CELL))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    blocked = ndimage.binary_dilation(grid, structure=(xx**2 + yy**2) <= r * r)
    labels, _ = ndimage.label(~blocked)
    cell = lambda p: tuple(((np.asarray(p) - lo) / CELL).astype(int))
    lab = {name: p for name, p in plan["labels"][lvl]}
    src = labels[cell(lab[start_label[lvl]])]
    rows = []
    for name, p in plan["labels"][lvl]:
        c = cell(p); comp = labels[c]
        if comp == 0:   # label sits on a dilated wall: take the nearest free cell
            d, (i, j) = ndimage.distance_transform_edt(labels == 0, return_indices=True)
            comp = labels[i[c], j[c]]
        rows.append({"room": name, "reachable_from_start": bool(comp == src)})
    report["levels"][lvl] = {"start": start_label[lvl], "rooms": rows,
                             "unreachable": [x["room"] for x in rows if not x["reachable_from_start"]]}
print(json.dumps(report, indent=1))
