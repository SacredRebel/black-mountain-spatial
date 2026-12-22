"""L61 audit of the actual production geometry (production-l59.json / production-l60.json) of all 47 types.

Reads, never writes, the L59 / L60 files. Tests what a Blender build would hit:
  planar roof faces; openings on a wall, inside its height and not overlapping; every enclosed room covered by a roof
  or a floor above; courts open to the sky; roof meeting the wall head (gap in metres); level-0 envelope against the
  declared W x D; L60 carrying every L59 key; stairs rising the full storey. Also writes the quantity takeoff.
"""
from __future__ import annotations
import csv, json, math, sys
from pathlib import Path
import numpy as np, cv2
HERE = Path(__file__).resolve().parent; MP = HERE.parent; IDX = json.loads((MP / "l60" / "index-l60.json").read_text()); C = 0.1


def types():
    for e in IDX["estates"]: yield e["model"], MP / "l60" / e["dir"] / "house" / "production-l60.json", None
    for t in IDX["existing_types"]: yield t["type"] + ("@LG-R1" if t["alternative"] else ""), MP / "l60" / t["production"], t["alternative"]


def newell(P):
    n = [0, 0, 0]
    for a, b in zip(P, P[1:] + P[:1]): n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    L = math.sqrt(sum(v * v for v in n)); return [v / L for v in n] if L else n, L / 2


def feature_poly(f):
    if f.get("poly"): return f["poly"]
    if f.get("rect"): a, b, c, d = f["rect"]; return [[a, b], [c, b], [c, d], [a, d]]
    for v in f.values():
        if isinstance(v, list) and len(v) == 4 and all(isinstance(x, (int, float)) for x in v): a, b, c, d = v; return [[a, b], [c, b], [c, d], [a, d]]


def audit(p):
    F = []; add = lambda sev, code, el, msg, val=None: F.append({"severity": sev, "code": code, "element": el, "message": msg, "value": val}); env = p["envelope"]
    ext = [q for f in p["floors"] for r in f["rooms"] for q in r["poly_m"]] + [q[:2] for f in p["roof_faces"] for q in f["pts3"]]; x0, y0 = min(q[0] for q in ext) - 1, min(q[1] for q in ext) - 1; nx, ny = int((max(q[0] for q in ext) + 1 - x0) / C) + 1, int((max(q[1] for q in ext) + 1 - y0) / C) + 1
    def fill(P): m = np.zeros((ny, nx), np.uint8); cv2.fillPoly(m, [np.round(np.array([[(q[0] - x0) / C - .5, (q[1] - y0) / C - .5] for q in P]) * 16).astype(np.int32)], 1, shift=4); return m
    top = np.full((ny, nx), -1.0); low = np.full((ny, nx), 99.0); roof_area = plan_area = glass_roof = 0.0
    for i, f in enumerate(p["roof_faces"]):
        if f["kind"] not in ("roof", "glass", "porch"): continue
        n, A = newell(f["pts3"]); c = [sum(q[k] for q in f["pts3"]) / len(f["pts3"]) for k in range(3)]; dev = max(abs(sum(n[k] * (q[k] - c[k]) for k in range(3))) for q in f["pts3"])
        if dev > 0.005: add("error", "ROOF-NONPLANAR", f.get("item") or f"face {i}", f"face is {dev * 1000:.0f} mm out of plane", round(dev, 4))
        if abs(n[2]) < .02: continue
        roof_area += A if f["kind"] == "roof" else 0; glass_roof += A if f["kind"] == "glass" else 0; m = fill(f["pts3"]) > 0
        yy, xx = np.nonzero(m); z = c[2] - (n[0] * ((xx + .5) * C + x0 - c[0]) + n[1] * ((yy + .5) * C + y0 - c[1])) / n[2]; top[yy, xx] = np.maximum(top[yy, xx], z); low[yy, xx] = np.minimum(low[yy, xx], z)
    rooms = {r["id"]: r for r in p["rooms"]}; lv = {f["level"]: f for f in p["floors"]}; up = {l: np.zeros((ny, nx), np.uint8) for l in lv}
    for l, f in lv.items():
        for r in f["rooms"]:
            if r["kind"] != "void": up[l] |= fill(r["poly_m"])
    for l, f in lv.items():
        above = np.zeros((ny, nx), np.uint8)
        for k in up:
            if k > l: above |= up[k]
        for r in f["rooms"]:
            m = fill(r["poly_m"]); m = cv2.erode(m, np.ones((3, 3), np.uint8)) > 0; a = m.sum() * C * C
            if a < .3: continue
            open_ = (m & (top < 0) & (above == 0)).sum() * C * C
            thru = (m & (low < rooms[r["id"]]["ceiling_z_m"] - .35) & (low > f["ffl_z_m"] + .05) & (top >= 0)).sum() * C * C
            if r["kind"] != "void" and l == max(lv) and thru > .5 and l > 0: add("error", "ROOF-THROUGH-ROOM", r["id"], f"a roof passes through {thru:.1f} m2 of the room", round(float(thru), 2))
            if r["kind"] != "void" and open_ > .02 * a + .05: add("error", "ROOM-UNCOVERED", r["id"], f"{open_:.1f} of {a:.1f} m2 has no roof or floor above", round(float(open_), 2))
    # gap between an exterior wall head and the roof directly over it, unless an infill face closes it
    inf = [f["pts3"] for f in p["roof_faces"] if f["kind"] in ("wall", "glass") and abs(newell(f["pts3"])[0][2]) < .02]
    for i, w in enumerate(p["walls"]):
        L = math.dist(w["a"], w["b"])
        if w["type"] != "exterior" or L < .4: continue
        nxv, nyv = (w["b"][1] - w["a"][1]) / L, -(w["b"][0] - w["a"][0]) / L; worst = 0
        for t in (.1, .3, .5, .7, .9):
            q = (w["a"][0] + (w["b"][0] - w["a"][0]) * t, w["a"][1] + (w["b"][1] - w["a"][1]) * t); z = []
            for s in (.15, -.15):
                j, k = int((q[0] + nxv * s - x0) / C), int((q[1] + nyv * s - y0) / C)
                if 0 <= k < ny and 0 <= j < nx and top[k, j] >= 0: z.append(low[k, j])
                if any(l > w["level"] and up[l][k, j] for l in up): z.append(w["z1_m"])
            if len(z) < 1: continue
            g = min(z) - w["z1_m"]
            if g > .15 and any(min(v[2] for v in P) <= w["z1_m"] + .1 and max(v[2] for v in P) >= min(z) - .25 and _d(q, min(P, key=lambda v: (v[0], v[1])), max(P, key=lambda v: (v[0], v[1]))) < .75 for P in inf): g = 0
            worst = max(worst, g)
        if worst > .15: add("review", "WALL-ROOF-GAP", f"wall {i} ({', '.join(w['rooms'])})", f"{worst:.2f} m open between the wall head and the roof over {L:.1f} m", round(float(worst), 2))
    for f in p["landscape_features"]:
        P = feature_poly(f)
        if not P: continue
        m = cv2.erode(fill(P), np.ones((3, 3), np.uint8)) > 0; cov = (m & (top >= 0)).sum() / max(1, m.sum()); inside = (m & (up[min(up)] > 0)).sum() / max(1, m.sum())
        if f["kind"] == "court" and cov > .35 and inside < .1: add("error" if cov > .6 else "review", "COURT-ROOFED", f["id"], f"{cov * 100:.0f} % of the open court lies under roof faces", round(float(cov), 3))
    # openings
    W = p["walls"]; by = {}
    for o in p["openings"]:
        if o["type"] == "skylight" or "at_xy" not in o: continue
        best = None
        for i, w in enumerate(W):
            if w["level"] != o["level"]: continue
            (ax, ay), (bx, by_) = w["a"], w["b"]; L = math.hypot(bx - ax, by_ - ay)
            if L < .05: continue
            ux, uy = (bx - ax) / L, (by_ - ay) / L; t = (o["at_xy"][0] - ax) * ux + (o["at_xy"][1] - ay) * uy; d = abs(-(o["at_xy"][0] - ax) * uy + (o["at_xy"][1] - ay) * ux)
            if d < .05 and -.05 <= t <= L + .05 and (best is None or min(t, L - t) > best[3]): best = (i, t, L, min(t, L - t))
        if best is None: add("error", "OPENING-NO-WALL", o["id"], "no wall under the opening centre"); continue
        w = W[best[0]]
        if o["z1_m"] > max(w["z1_m"], p.get("_closed", {}).get(best[0], 0)) + .02: add("error", "OPENING-ABOVE-WALL", o["id"], f"head {o['z1_m']:.2f} m is above the wall top {w['z1_m']:.2f} m", round(o["z1_m"] - w["z1_m"], 3))
        by.setdefault(best[0], []).append((best[1] - o["width_m"] / 2, best[1] + o["width_m"] / 2, o))
        if best[3] < o["width_m"] / 2 - .02:                 # may run onto a collinear neighbour: test by coverage
            n = o["normal"]; hit = 0
            for s in (-.48, .48):
                q = (o["at_xy"][0] - n[1] * o["width_m"] * s, o["at_xy"][1] + n[0] * o["width_m"] * s)
                hit += any(v["level"] == o["level"] and _d(q, v["a"], v["b"]) < .06 for v in W)
            if hit < 2: add("error", "OPENING-OFF-WALL", o["id"], f"{o['width_m']:.2f} m opening runs past the end of its wall")
    for i, L in by.items():
        L.sort(key=lambda t: t[0])
        for a, b in zip(L, L[1:]):
            if b[0] < a[1] - .02 and min(a[2]["z1_m"], b[2]["z1_m"]) > max(a[2]["z0_m"], b[2]["z0_m"]) + .02: add("error", "OPENINGS-OVERLAP", f"{a[2]['id']}+{b[2]['id']}", f"overlap {a[1] - b[0]:.2f} m on one wall", round(a[1] - b[0], 3))
    # envelope
    q = [v for f in p["floors"] for r in f["rooms"] for v in r["poly_m"]]; w, d = max(v[0] for v in q) - min(v[0] for v in q), max(v[1] for v in q) - min(v[1] for v in q)
    if abs(w - env["W_m"]) > .05 or abs(d - env["D_m"]) > .05: add("review", "ENVELOPE", "footprint", f"rooms span {w:.2f} x {d:.2f} m, envelope says {env['W_m']:.2f} x {env['D_m']:.2f} m")
    for s in p["stairs"]:
        r = sum(f["risers"] for f in s["flights"]) * s["riser_m"]
        if abs(r - env["floor_to_floor_m"]) > .02: add("error", "STAIR-RISE", s["room"], f"flights rise {r:.2f} m, storey is {env['floor_to_floor_m']:.2f} m")
        F2 = s["flights"][-1]; up = [r for f in p["floors"] if f["level"] == s["levels"][1] for r in f["rooms"] if r["kind"] == "stair" and _in(F2["to"], r["poly_m"])]
        for r in up:                                              # can a person step from the stair head to an upper door?
            sx = (F2["to"][0] - F2["from"][0], F2["to"][1] - F2["from"][1]); ax = 0 if abs(sx[0]) > abs(sx[1]) else 1; sg = 1 if sx[ax] > 0 else -1; ds = [o for o in p["openings"] if o["type"] == "door" and o["level"] == s["levels"][1] and r["id"] in o["between"]]
            wid = max(q[1 - ax] for q in r["poly_m"]) - min(q[1 - ax] for q in r["poly_m"]); side = (wid - F2["width_m"]) / 2 if len(s["flights"]) == 1 else 0
            if ds and side < .915 and not any((o["at_xy"][ax] - F2["to"][ax]) * sg > (.0 if abs(o["normal"][ax]) > .5 else o["width_m"] / 2 - .06) for o in ds): add("error", "STAIR-ARRIVAL", s["room"], f"the flight arrives away from every upper door and only {side:.2f} m is left beside it")
    # takeoff
    def wl(w): return math.dist(w["a"], w["b"])
    def oa(ty, ext_): return sum(o["width_m"] * (o["z1_m"] - o["z0_m"]) for o in p["openings"] if o["type"] == ty and "width_m" in o and (ty != "door" or str(o["between"][1]).startswith("ext:") == ext_))
    ew = [w for w in W if w["type"] == "exterior"]; iw = [w for w in W if w["type"] == "interior"]; gross = sum(w_["area_m2"] for w_ in p["rooms"] if w_["kind"] != "void"); g = oa("window", 1); de = oa("door", True); di = oa("door", False); eg = sum(wl(w) * (w["z1_m"] - w["z0_m"]) for w in ew); ig = sum(wl(w) * (w["z1_m"] - w["z0_m"]) for w in iw)
    t = {"floor_m2": round(gross, 1), "slab_m3": round(gross * p["floors"][0]["slab_thickness_m"], 1), "ext_wall_net_m2": round(eg - g - de, 1), "ext_wall_m3": round(sum(wl(w) * (w["z1_m"] - w["z0_m"]) * w["thickness_m"] for w in ew) * (1 - (g + de) / max(eg, 1e-9)), 1),
         "int_wall_net_m2": round(ig - di, 1), "windows_m2": round(g, 1), "ext_doors_m2": round(de, 1), "int_doors_m2": round(di, 1), "roof_m2": round(roof_area, 1), "roof_glass_m2": round(glass_roof, 1), "glazing_to_floor": round(g / gross, 3), "ext_wall": p["materials"]["exterior_wall"], "roof": p["materials"]["roof"], "int_wall": p["materials"]["interior_wall"], "floor": p["materials"]["floor"]}
    return F, t


def _in(q, P): return cv2.pointPolygonTest(np.array(P, np.float32), (float(q[0]), float(q[1])), True) > -.05


def _d(q, a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; t = max(0, min(1, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / L ** 2)); return math.hypot(q[0] - a[0] - t * (b[0] - a[0]), q[1] - a[1] - t * (b[1] - a[1]))


def carried(p, path):
    """Every L59 key equal in the L60 file."""
    s = path.parts; q = MP / "l59" / "drawings" / "packages" / s[-3] / s[-2] / "production-l59.json"
    if "estates" in s: q = path.with_name("production-l59.json")
    if not q.exists(): return None
    o = json.loads(q.read_text()); return [k for k, v in o.items() if k not in ("revision",) and p.get(k) != v]


def main(write=True):
    rows, take = [], []
    for tid, path, alt in types():
        p = json.loads(path.read_text()); F, t = audit(p); ch = carried(p, path)
        rows.append({"type": tid, "type_id": p["identity"]["type_id"], "production": str(path.relative_to(MP)), "l59_keys_changed": ch, "errors": sum(f["severity"] == "error" for f in F), "review": sum(f["severity"] == "review" for f in F), "findings": F}); take.append({"type": tid, "instances": len(p["identity"]["instances"]), **t})
    doc = {"schema": "bm-arch-geometry-audit/1", "revision": "L61", "types": len(rows), "errors": sum(r["errors"] for r in rows), "review": sum(r["review"] for r in rows), "by_code": {}, "rows": rows}
    for r in rows:
        for f in r["findings"]: doc["by_code"][f["code"]] = doc["by_code"].get(f["code"], 0) + 1
    if write:
        (HERE / "geometry-audit-l61.json").write_text(json.dumps(doc, indent=1))
    return doc


if __name__ == "__main__":
    d = main(); print(d["types"], "types; errors", d["errors"], "review", d["review"], d["by_code"])
    for r in d["rows"]:
        if r["l59_keys_changed"]: print("  L59 keys changed", r["type"], r["l59_keys_changed"])
        for f in r["findings"]: print("  ", f["severity"][:3], r["type"].split("/", 1)[1], f["code"], f["element"], f["message"])
