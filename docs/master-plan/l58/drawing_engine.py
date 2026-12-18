"""L58 drawing engine: one authoritative building model -> plans, furniture, roof plan, four elevations,
two sections, schedules, services, structure, material specs, geometry overlays, SVG/DXF/JSON.

Input is the V46 facility-kit record (bm-arch-handoff/1 building, rectangles) or an L58 polygon model
(geometric prototypes). Both are converted to the same polygon model, and every drawing is computed from
that model, so plans, sections, elevations and schedules cannot disagree.

Frames: building local, metres, Z up, origin footprint centre, front facade toward -Y (as facility_kit).
Nothing here is georeferenced: there is no north arrow, only 'front'. Orientation is set at placement.

Standard library only (+ rsvg-convert, optional, to bind SVG sheets into PDF sets).
"""
from __future__ import annotations
import hashlib, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "models" / "lemuria-language"))
import lemuria_geometry as G  # noqa: E402

REV = "L58"
EXT_WALL, INT_WALL, SLAB, OVERHANG = 0.35, 0.12, 0.30, 0.6
PAPER = (420.0, 297.0)                    # A3 landscape, mm
FRAME = (12.0, 12.0, 408.0, 250.0)        # drawing area x0, y0, x1, y1 (mm from top-left)
SCALES = [20, 50, 100, 200, 250, 500, 1000]
KIND_FILL = {"room": "#f1e8d6", "circulation": "#e4e3dc", "service": "#dcd5c6", "stair": "#cfc5b3", "lift": "#cfc5b3",
             "wet": "#d3e3e6", "cold": "#d9e8f2", "open": "#f7f3ea", "void": "#ffffff"}
FACE_FILL = {"wall": "#e8dcc4", "roof": "#8f8476", "glass": "#a9c6c9", "door": "#6b5a48", "slab": "#bdb3a3", "post": "#6b5a48", "porch": "#a89a86", "greenhouse": "#cfe3e2"}
STATUS = "CONCEPT DESIGN - NOT FOR CONSTRUCTION - NOT A PERMIT DRAWING"


# =================================================================== model
def rect_poly(r):
    x0, y0, x1, y1 = r; return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def from_facility(rec, package_id):
    """V46 facility-kit building record -> L58 polygon model."""
    ex = rec["exterior_m"]; W, D = ex["length_W"], ex["depth_D"]
    nlev = 1 + max(r["level"] for r in rec["rooms"])
    rooms = [{"id": r["id"], "name": r["name"], "kind": r["kind"], "level": r["level"], "poly": rect_poly(r["rect_m"]),
              "schedule_m2": r["area_m2"], "note": r.get("note", "")} for r in rec["rooms"]]
    wins = []
    for k, w in enumerate(rec.get("windows", [])):
        room = next(r for r in rooms if r["id"] == w["room"]); lv = room["level"]
        c = w["centre"]; at, n = {"front": ([c, -D / 2], [0, -1]), "back": ([c, D / 2], [0, 1]),
                                   "left": ([-W / 2, c], [-1, 0]), "right": ([W / 2, c], [1, 0])}[w["facade"]]
        z0 = lv * ex["floor_to_floor"]
        wins.append({"id": f"W{k + 1:02d}", "room": w["room"], "level": lv, "facade": w["facade"], "at": at, "normal": n,
                     "width_m": w["width_m"], "sill_m": round(w["sill_m"] - z0, 3), "head_m": round(w["head_m"] - z0, 3)})
    doors = [{"id": d["id"].split(":")[-1], "source_id": d["id"], "between": d["between"], "class": d["class"], "leaf": d["leaf"],
              "width_m": d["clear_width_m"], "height_m": d["clear_height_m"], "at": d["at_xy"], "normal": d["normal"], "level": d["level"],
              "note": d.get("note", "")} for d in rec["doors"]]
    return {"id": rec["id"], "package": package_id, "name": rec["name"], "use": rec.get("use", ""), "source": "V46 facility kit",
            "floor_to_floor": ex["floor_to_floor"], "levels": nlev, "eave": ex["eave"], "ridge": ex["ridge"], "W": W, "D": D,
            "roof": {"type": rec["roof"]}, "glazing": rec.get("glazing", "punched"), "materials": rec.get("materials", []),
            "rooms": rooms, "doors": doors, "windows": wins, "covered": rec.get("covered_not_enclosed", []),
            "package_position": rec.get("package_position", {"x": 0, "y": 0, "rot_deg": 0}), "walls": True}


def level_rooms(m, lv): return [r for r in m["rooms"] if r["level"] == lv]


def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; return min(xs), min(ys), max(xs), max(ys)


def area(poly): return G.polygon_area([tuple(p) for p in poly])


def edges(poly): return [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]


def _cover(e, f, eps=1e-3):
    """Interval of e (param 0..1) covered by collinear segment f, or None."""
    (ax, ay), (bx, by) = e; (cx, cy), (dx, dy) = f
    ex, ey = bx - ax, by - ay; L2 = ex * ex + ey * ey
    if L2 < 1e-9: return None
    for px, py in ((cx, cy), (dx, dy)):
        if abs(ex * (py - ay) - ey * (px - ax)) / math.sqrt(L2) > eps: return None
    t0 = ((cx - ax) * ex + (cy - ay) * ey) / L2; t1 = ((dx - ax) * ex + (dy - ay) * ey) / L2
    lo, hi = max(0.0, min(t0, t1)), min(1.0, max(t0, t1))
    return (lo, hi) if hi - lo > eps / math.sqrt(L2) else None


def walls(m, lv):
    """Wall pieces of a level: [{'a','b','ext','rooms'}]. A room edge piece not shared with another room is exterior."""
    rs = level_rooms(m, lv); out = []; seen = set()
    for r in rs:
        for e in edges(r["poly"]):
            cov = []
            for o in rs:
                if o is r: continue
                for f in edges(o["poly"]):
                    c = _cover(e, f)
                    if c: cov.append((c, o["id"]))
            cuts = sorted({0.0, 1.0} | {t for (c, _) in cov for t in c})
            (ax, ay), (bx, by) = e
            for t0, t1 in zip(cuts, cuts[1:]):
                if t1 - t0 < 1e-6: continue
                tm = (t0 + t1) / 2; nb = [oid for (c, oid) in cov if c[0] - 1e-9 <= tm <= c[1] + 1e-9]
                a = [round(ax + (bx - ax) * t0, 4), round(ay + (by - ay) * t0, 4)]; b = [round(ax + (bx - ax) * t1, 4), round(ay + (by - ay) * t1, 4)]
                key = tuple(sorted([tuple(a), tuple(b)]))
                if key in seen: continue
                seen.add(key)
                both = [r["id"]] + nb
                # a wall to a void (open to below) is a balustrade, not a wall
                ext = not nb
                kinds = {x["kind"] for x in rs if x["id"] in both}
                # interior edge between a void (open to below) and circulation is a 1.07 m guard; other edges are walls
                out.append({"a": a, "b": b, "ext": ext, "rooms": both, "guard": (not ext) and "void" in kinds and "circulation" in kinds})
    return out


def level_outline_bbox(m, lv):
    return bbox([p for r in level_rooms(m, lv) for p in r["poly"]])


# =================================================================== validation
def validate(m):
    errs, notes = [], []
    for r in m["rooms"]:
        a = area(r["poly"])
        if r.get("schedule_m2") and abs(a / r["schedule_m2"] - 1) > 0.03: errs.append(f"{r['id']}: plan {a:.2f} vs schedule {r['schedule_m2']}")
    for d in m["doors"]:
        lv = d["level"]; ok = False
        for w in walls(m, lv):
            (ax, ay), (bx, by) = w["a"], w["b"]; L = math.hypot(bx - ax, by - ay)
            if L < 1e-6: continue
            t = ((d["at"][0] - ax) * (bx - ax) + (d["at"][1] - ay) * (by - ay)) / L ** 2
            dist = abs((bx - ax) * (d["at"][1] - ay) - (by - ay) * (d["at"][0] - ax)) / L
            if dist < 0.01 and t * L >= d["width_m"] / 2 - 1e-3 and (1 - t) * L >= d["width_m"] / 2 - 1e-3: ok = True; break
        if not ok: errs.append(f"{d['id']}: door not inside a single wall piece on level {lv}")
        if d["class"] in ("accessible", "public", "double") and d["width_m"] < 0.815: errs.append(f"{d['id']}: clear width {d['width_m']} < 0.815 m")
    return errs, notes


# =================================================================== furniture
def _rect_items(r, doors):
    """Furniture for a rectangular room by name rules. Returns (items, dropped). Items: {'kind','poly'|'circle'}."""
    x0, y0, x1, y1 = bbox(r["poly"]); W, D = x1 - x0, y1 - y0; n = r["name"].lower(); k = r["kind"]
    keep = []  # door approach zones (1.5 x 1.5) inside this room, plus swing
    for d in doors:
        if r["id"] not in d["between"]: continue
        px, py = d["at"]; nx, ny = d["normal"]; s = -1 if d["between"][0] == r["id"] else 1   # into this room
        ix, iy = nx * s, ny * s; tx, ty = -ny, nx; h = max(0.75, d["width_m"] / 2 + 0.3)
        pts = [(px + tx * h, py + ty * h), (px - tx * h, py - ty * h), (px - tx * h + ix * 1.5, py - ty * h + iy * 1.5), (px + tx * h + ix * 1.5, py + ty * h + iy * 1.5)]
        keep.append(bbox(pts))
    def free(b):
        return all(b[2] <= q[0] + 1e-6 or b[0] >= q[2] - 1e-6 or b[3] <= q[1] + 1e-6 or b[1] >= q[3] - 1e-6 for q in keep) and \
            b[0] >= x0 + 0.05 and b[1] >= y0 + 0.05 and b[2] <= x1 - 0.05 and b[3] <= y1 - 0.05
    items, dropped = [], []
    def put(kind, cands):
        for b in cands:
            if free(b) and all(not (b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1]) for q in [i["bb"] for i in items]):
                items.append({"kind": kind, "bb": b}); return True
        dropped.append(kind); return False
    i_ = 0.12  # inset from the wall centreline (half wall + gap)
    walls_c = [("back", lambda w, d, off: (x0 + off, y1 - i_ - d, x0 + off + w, y1 - i_)), ("front", lambda w, d, off: (x0 + off, y0 + i_, x0 + off + w, y0 + i_ + d)),
               ("left", lambda w, d, off: (x0 + i_, y0 + off, x0 + i_ + d, y0 + off + w)), ("right", lambda w, d, off: (x1 - i_ - d, y0 + off, x1 - i_, y0 + off + w))]
    def along(w, d, step=0.3):
        out = []
        for side, f in walls_c:
            L = W if side in ("back", "front") else D
            offs = [(L - w) / 2] + [i_ + o * step for o in range(int(max(0, L - w - 2 * i_) / step) + 1)]
            out += [f(w, d, o) for o in offs if o >= 0]
        return out
    if k in ("stair", "lift", "void", "circulation", "open"): return items, dropped, keep
    if "stall" in n or "arena" in n or "hay" in n or "dock" in n or "bay" in n or "stage floor" in n or "pool" in n or "bathing" in n: return items, dropped, keep
    if "greenhouse" in n:
        nb = max(1, int((D - 0.9) / 2.1))
        for i in range(nb): put("bench", [(x0 + 0.9, y0 + 0.9 + i * 2.1, x1 - 0.9, y0 + 0.9 + i * 2.1 + 1.2)])
        return items, dropped, keep
    if any(s in n for s in ("bedroom", "guest key", "sleeping", "primary bedroom")):
        put("bed", along(1.6, 2.1)); put("nightstand", along(0.5, 0.45)); put("nightstand", along(0.5, 0.45)); put("wardrobe", along(1.8, 0.6))
        if W * D > 22: put("armchair", along(0.8, 0.8))
    elif k == "wet" or any(s in n for s in ("bath", "restroom", "wc", "shower", "changing", "sauna")):
        put("wc", along(0.45, 0.7)); put("lavatory", along(0.6, 0.48))
        if "shower" in n or "bath" in n: put("shower", along(1.5, 0.9))
        if W >= 1.525 and D >= 1.525: items.append({"kind": "turning-circle", "c": [(x0 + x1) / 2, (y0 + y1) / 2], "r": 0.7625})
    elif "kitchen" in n or "pantry" in n or "refreshment" in n:
        put("counter", along(min(W, D, 6.0) if W * D > 12 else min(W, 3.0), 0.65)); put("counter", along(min(max(W, D) - 1.5, 6.0), 0.65))
        if W * D > 28: put("island", [((x0 + x1) / 2 - 1.2, (y0 + y1) / 2 - 0.5, (x0 + x1) / 2 + 1.2, (y0 + y1) / 2 + 0.5)])
    elif "living, kitchen" in n:
        put("counter", along(min(W, 3.6), 0.65)); put("table", [((x0 + x1) / 2 - 0.9, (y0 + y1) / 2 - 0.45, (x0 + x1) / 2 + 0.9, (y0 + y1) / 2 + 0.45)]); put("sofa", along(2.2, 0.9))
    elif "dining" in n or "gathering hall" in n:
        nx_, ny_ = max(1, int((W - 1.2) / 3.0)), max(1, int((D - 1.2) / 2.4))
        for i in range(nx_):
            for j in range(ny_): put("table6", [(x0 + 1.2 + i * 3.0, y0 + 1.2 + j * 2.4, x0 + 1.2 + i * 3.0 + 1.8, y0 + 1.2 + j * 2.4 + 0.9)])
    elif any(s in n for s in ("lounge", "lobby", "reception", "foyer", "library", "living", "relaxation", "green room", "welcome", "terrace", "landing")):
        if "reception" in n: put("desk", along(2.4, 0.7))
        put("sofa", along(2.2, 0.9)); put("armchair", along(0.8, 0.8)); put("armchair", along(0.8, 0.8))
        if W * D > 30: put("sofa", along(2.2, 0.9))
    elif any(s in n for s in ("treatment", "colour", "hair", "dressing")):
        put("treatment-table" if "treatment" in n else "desk", [((x0 + x1) / 2 - 0.35, (y0 + y1) / 2 - 0.95, (x0 + x1) / 2 + 0.35, (y0 + y1) / 2 + 0.95)] if "treatment" in n else along(1.6, 0.6))
        put("counter", along(1.8, 0.5))
    elif any(s in n for s in ("hall", "practice", "meditation", "gathering room", "learning", "garden room")):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; R = min(W, D) / 2 - 1.2
        rings = [R, R - 1.2] if R > 3.5 else [R]
        for rr in rings:
            if rr < 1.2: continue
            nseat = max(6, int(2 * math.pi * rr / 0.75))
            for s_ in range(nseat):
                a = 2 * math.pi * s_ / nseat; px, py = cx + rr * math.cos(a), cy + rr * math.sin(a)
                put("seat", [(px - 0.25, py - 0.25, px + 0.25, py + 0.25)])
    elif any(s in n for s in ("office", "studio", "seminar", "meeting", "reading", "writers", "edit", "mix", "control", "production", "sample", "staff room", "sales", "workshop", "lab", "research", "crew")):
        nx_, ny_ = max(1, int((W - 1.0) / 2.6)), max(1, int((D - 1.0) / 2.0))
        for i in range(nx_):
            for j in range(ny_): put("desk", [(x0 + 0.9 + i * 2.6, y0 + 0.9 + j * 2.0, x0 + 0.9 + i * 2.6 + 1.6, y0 + 0.9 + j * 2.0 + 0.8)])
    elif k in ("service", "cold") or any(s in n for s in ("store", "linen", "tack", "laundry", "room")):
        put("shelving", along(min(max(W, D) - 1.6, 4.0), 0.6))
    return items, dropped, keep


def furnish(m):
    out = {}; report = {"rooms": 0, "items": 0, "dropped": [], "door_zone_conflicts": 0}
    for r in m["rooms"]:
        if r.get("furniture") is not None:  # polygon prototypes carry their own
            out[r["id"]] = r["furniture"]; report["items"] += len(r["furniture"]); continue
        items, dropped, keep = _rect_items(r, [d for d in m["doors"] if d["level"] == r["level"]])
        for it in items:
            if "bb" in it and any(it["bb"][0] < q[2] - 1e-6 and it["bb"][2] > q[0] + 1e-6 and it["bb"][1] < q[3] - 1e-6 and it["bb"][3] > q[1] + 1e-6 for q in keep):
                report["door_zone_conflicts"] += 1
        out[r["id"]] = items; report["rooms"] += 1; report["items"] += len(items)
        report["dropped"] += [f"{r['id']}:{x}" for x in dropped]
    return out, report


# =================================================================== 3D faces
def faces(m):
    """Faces [{'kind','pts3'}] for elevations, sections and roof plan. Openings are drawn as separate faces 2 cm proud."""
    F = []; ftf = m["floor_to_floor"]; top = m["levels"] - 1
    for lv in range(m["levels"]):
        z0 = lv * ftf; z1 = m["eave"] if lv == top else (lv + 1) * ftf
        for r in level_rooms(m, lv):
            if r["kind"] == "void": continue
            F.append({"kind": "slab", "pts3": [[x, y, z0] for x, y in r["poly"]]})
            F.append({"kind": "slab", "pts3": [[x, y, z0 - SLAB] for x, y in r["poly"]]})
        for w in walls(m, lv):
            (ax, ay), (bx, by) = w["a"], w["b"]
            if not m.get("walls", True) and w["ext"]: continue
            tops = [r.get("wall_top") for r in level_rooms(m, lv) if r["id"] in w["rooms"] and r.get("wall_top")]
            zt = z0 + 1.07 if w["guard"] else (max(tops) if tops and len(tops) == len(w["rooms"]) else z1)
            F.append({"kind": ("greenhouse" if m.get("glazing") == "full" else "wall") if w["ext"] else "iwall", "pts3": [[ax, ay, z0], [bx, by, z0], [bx, by, zt], [ax, ay, zt]], "ext": w["ext"]})
        for o in [d for d in m["doors"] if d["level"] == lv] + [w for w in m["windows"] if w["level"] == lv]:
            is_door = "between" in o
            if is_door and not o["between"][1].startswith("ext:"): continue
            px, py = o["at"]; nx, ny = o["normal"]; tx, ty = -ny, nx; h = o["width_m"] / 2
            zb, zt = (z0, z0 + o["height_m"]) if is_door else (z0 + o["sill_m"], z0 + o["head_m"])
            px, py = px + nx * 0.02, py + ny * 0.02
            F.append({"kind": "door" if is_door else "glass", "pts3": [[px - tx * h, py - ty * h, zb], [px + tx * h, py + ty * h, zb], [px + tx * h, py + ty * h, zt], [px - tx * h, py - ty * h, zt]]})
    F += roof_faces(m)
    for c in m.get("covered", []):
        if "side" in c:
            L, dd = c["length_m"], c["depth_m"]; s = -1 if c["side"] == "front" else 1; y = s * m["D"] / 2; zz = ftf - 0.35
            F.append({"kind": "porch", "pts3": [[-L / 2, y, zz], [L / 2, y, zz], [L / 2, y + s * dd, zz], [-L / 2, y + s * dd, zz]]})
            for x in (-L / 2 + 0.15, L / 2 - 0.15):
                F.append({"kind": "post", "pts3": [[x - .1, y + s * (dd - .15), 0], [x + .1, y + s * (dd - .15), 0], [x + .1, y + s * (dd - .15), zz], [x - .1, y + s * (dd - .15), zz]]})
        else:
            w, d = c["w_m"], c["d_m"]; cx, cy = c["at"]
            F.append({"kind": "porch", "pts3": [[cx - w / 2, cy - d / 2, 3.0], [cx + w / 2, cy - d / 2, 3.0], [cx + w / 2, cy + d / 2, 3.0], [cx - w / 2, cy + d / 2, 3.0]]})
            for px in (cx - w / 2 + .2, cx + w / 2 - .2):
                F.append({"kind": "post", "pts3": [[px - .12, cy - d / 2 + .2, 0], [px + .12, cy - d / 2 + .2, 0], [px + .12, cy - d / 2 + .2, 3.0], [px - .12, cy - d / 2 + .2, 3.0]]})
    return F


def roof_faces(m):
    R = m["roof"]; t = R["type"]; e, r = m["eave"], m["ridge"]; o = OVERHANG; F = []
    if t == "composite":   # L58 prototypes: list of pyramids (with optional oculus) and flat roofs
        for it in R["items"]:
            if it["type"] == "band":   # sloped veranda ring between two concentric polygons
                A = G.regular_polygon(it["sides"], it["r_in"], it.get("c", (0, 0)), it.get("rot_deg", 0)); B = G.regular_polygon(it["sides"], it["r_out"], it.get("c", (0, 0)), it.get("rot_deg", 0))
                for i in range(it["sides"]):
                    j = (i + 1) % it["sides"]; F.append({"kind": "roof", "pts3": [[*A[i], it["z_in"]], [*B[i], it["z_out"]], [*B[j], it["z_out"]], [*A[j], it["z_in"]]]})
                for i in range(it["sides"]):
                    F.append({"kind": "post", "pts3": [[B[i][0] - .1, B[i][1], 0], [B[i][0] + .1, B[i][1], 0], [B[i][0] + .1, B[i][1], it["z_out"]], [B[i][0] - .1, B[i][1], it["z_out"]]]})
                continue
            if it["type"] == "flat":
                F.append({"kind": "roof", "pts3": [[x, y, it["z"]] for x, y in it["poly"]]}); continue
            n = it["sides"]; ov = it.get("overhang", o); c = it.get("c", (0, 0)); ze = it.get("eave", e); apex = it.get("apex", r)
            Re = it["eave_circumradius"] + ov / math.cos(math.pi / n); rot = it.get("rot_deg", 0.0); oc = it.get("oculus_r", 0.0)
            P = G.regular_polygon(n, Re, c, rot); Q = G.regular_polygon(n, oc, c, rot) if oc else None
            drop = ov * (apex - ze) / max(0.1, it["eave_circumradius"] - oc)   # roof plane continues past the wall line
            for i in range(n):
                a, b = P[i], P[(i + 1) % n]
                if Q: F.append({"kind": "roof", "pts3": [[*a, ze - drop], [*b, ze - drop], [*Q[(i + 1) % n], apex], [*Q[i], apex]]})
                else: F.append({"kind": "roof", "pts3": [[*a, ze - drop], [*b, ze - drop], [c[0], c[1], apex]]})
            if oc: F.append({"kind": "glass", "pts3": [[*q, apex + 0.05] for q in Q]})
        return F
    W, D = m["W"], m["D"]; xa, xb = -W / 2 - o, W / 2 + o
    if t == "flat":
        F.append({"kind": "roof", "pts3": [[-W / 2, -D / 2, e + .4], [W / 2, -D / 2, e + .4], [W / 2, D / 2, e + .4], [-W / 2, D / 2, e + .4]]}); return F
    if t == "dome":
        F.append({"kind": "roof", "pts3": [[-W / 2, -D / 2, e], [W / 2, -D / 2, e], [W / 2, D / 2, e], [-W / 2, D / 2, e]]})
        R0 = min(W, D) / 2; nseg, nr = 24, 5
        for i in range(nseg):
            a0, a1 = 2 * math.pi * i / nseg, 2 * math.pi * (i + 1) / nseg
            for j in range(nr):
                p0, p1 = math.pi / 2 * j / nr, math.pi / 2 * (j + 1) / nr
                q = lambda a, p: [R0 * math.cos(p) * math.cos(a), R0 * math.cos(p) * math.sin(a), e + (r - e) * math.sin(p)]
                F.append({"kind": "roof", "pts3": [q(a0, p0), q(a1, p0), q(a1, p1), q(a0, p1)]})
        return F
    if t == "gable": prof = [(-D / 2 - o, e - .25), (0, r), (D / 2 + o, e - .25)]
    elif t == "shed": prof = [(-D / 2 - o, r), (D / 2 + o, e - .25)]
    elif t == "butterfly": prof = [(-D / 2 - o, r), (0, e - .1), (D / 2 + o, r)]
    else: prof = [(D / 2 * math.cos(a), e + (r - e) * math.sin(a)) for a in [math.pi * (1 - k / 8) for k in range(9)]]
    for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
        F.append({"kind": "roof", "pts3": [[xa, ya, za], [xb, ya, za], [xb, yb, zb], [xa, yb, zb]]})
    # gable / end infill between eave and roof profile, on the end walls
    def zprof(y):
        for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
            if min(ya, yb) - 1e-9 <= y <= max(ya, yb) + 1e-9: return za + (zb - za) * (y - ya) / (yb - ya) if yb != ya else za
        return e
    ys = sorted({-D / 2, D / 2} | {y for y, _ in prof if -D / 2 < y < D / 2})
    for x in (-W / 2, W / 2):
        pts = [[x, y, e] for y in ys] + [[x, y, zprof(y)] for y in reversed(ys)]
        if max(p[2] for p in pts) - e > 0.05: F.append({"kind": "wall", "pts3": pts, "ext": True})
    if t == "shed":
        for y in (-D / 2, D / 2): pass
    return F


def _proj(p, view):
    x, y, z = p
    return {"front": (x, z, y), "back": (-x, z, -y), "left": (-y, z, x), "right": (y, z, -x), "top": (x, y, z)}[view]


def elevation_prims(m, view, F=None):
    F = F or faces(m); P = []
    for f in F:
        if f["kind"] in ("slab", "iwall"): continue
        q = [_proj(p, view) for p in f["pts3"]]
        dep = sum(p[2] for p in q) / len(q) - (0.05 if f["kind"] in ("glass", "door") else 0)
        P.append((dep, f["kind"], [(p[0], p[1]) for p in q]))
    P.sort(key=lambda t: -t[0])   # far first
    return [(k, pts) for _, k, pts in P if G.polygon_area(pts) > 1e-4]


def section_prims(m, axis, c, F=None):
    """axis 'x': cut plane y = c looking +Y (long section). axis 'y': cut plane x = c looking -X... (cross section).
    Returns (beyond faces painter-sorted, cut segments)."""
    F = F or faces(m); beyond, cuts = [], []
    view = "front" if axis == "x" else "left"
    for f in F:
        P3 = f["pts3"]; dcoord = (lambda p: p[1] - c) if axis == "x" else (lambda p: p[0] - c)
        ds = [dcoord(p) for p in P3]
        if all(d > 1e-6 for d in ds):
            q = [_proj(p, view) for p in P3]
            beyond.append((sum(p[2] for p in q) / len(q), f["kind"], [(p[0], p[1]) for p in q]))
        if min(ds) < -1e-6 and max(ds) > 1e-6:
            pts = []
            for i in range(len(P3)):
                a, b, da, db = P3[i], P3[(i + 1) % len(P3)], ds[i], ds[(i + 1) % len(P3)]
                if (da < 0) != (db < 0):
                    t = da / (da - db); p = [a[k] + (b[k] - a[k]) * t for k in range(3)]; q = _proj(p, view); pts.append((q[0], q[1]))
            if len(pts) >= 2: cuts.append((f["kind"], pts[:2]))
    beyond.sort(key=lambda t: -t[0])
    return [(k, pts) for _, k, pts in beyond if G.polygon_area(pts) > 1e-4], cuts


# =================================================================== SVG sheet writer
class Sheet:
    def __init__(self, title, number, m, scale_hint_extent=None):
        self.title, self.number, self.m = title, number, m; self.body = []; self.scale = 100; self.ox = self.oy = 0.0

    def fit(self, x0, y0, x1, y1, area=FRAME):
        ax0, ay0, ax1, ay1 = area; W, H = ax1 - ax0 - 16, ay1 - ay0 - 20
        for s in SCALES:
            if (x1 - x0) * 1000 / s <= W and (y1 - y0) * 1000 / s <= H: self.scale = s; break
        else: self.scale = SCALES[-1]
        self.ox = (ax0 + ax1) / 2 - (x0 + x1) / 2 * 1000 / self.scale; self.oy = (ay0 + ay1) / 2 + 4 + (y0 + y1) / 2 * 1000 / self.scale
        return self.scale

    def P(self, x, y): return self.ox + x * 1000 / self.scale, self.oy - y * 1000 / self.scale

    def L(self, v): return v * 1000 / self.scale

    def poly(self, pts, fill="none", stroke="#222", sw=0.25, closed=True, dash=None, op=1.0):
        s = " ".join(f"{a:.2f},{b:.2f}" for a, b in (self.P(*p) for p in pts))
        tag = "polygon" if closed else "polyline"
        self.body.append(f'<{tag} points="{s}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op < 1 else "") + "/>")

    def line(self, a, b, stroke="#222", sw=0.25, dash=None): self.poly([a, b], stroke=stroke, sw=sw, closed=False, dash=dash)

    def circle(self, c, r, fill="none", stroke="#222", sw=0.25, dash=None):
        x, y = self.P(*c); self.body.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{self.L(r):.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def arc(self, c, r, a0, a1, stroke="#222", sw=0.2, dash=None):
        pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / 24)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / 24))) for k in range(25)]
        self.poly(pts, stroke=stroke, sw=sw, closed=False, dash=dash)

    def text(self, at, s, size=2.2, anchor="middle", fill="#222", model=True, weight="normal", rot=0):
        x, y = self.P(*at) if model else at
        s = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        self.body.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" font-family="Helvetica,Arial,sans-serif" fill="{fill}" font-weight="{weight}"{tr}>{s}</text>')

    def prim(self, p, stroke="#b5452a", sw=0.18, dash=None):
        if p["t"] == "circle": self.circle(p["c"], p["r"], stroke=stroke, sw=sw, dash=dash)
        elif p["t"] == "poly": self.poly(p["pts"], stroke=stroke, sw=sw, closed=p["closed"], dash=dash)
        elif p["t"] == "arc": self.arc(p["c"], p["r"], p["a0"], p["a1"], stroke=stroke, sw=sw, dash=dash)

    def dim(self, a, b, off, horizontal=True, label=None):
        """Dimension line between model points a and b, offset `off` metres (paper-consistent ticks)."""
        if horizontal:
            y = a[1] + off; A, B = (a[0], y), (b[0], y); self.line(a, (a[0], y + (0.15 if off > 0 else -0.15) * self.scale / 100), sw=0.1, stroke="#555"); self.line(b, (b[0], y + (0.15 if off > 0 else -0.15) * self.scale / 100), sw=0.1, stroke="#555")
        else:
            x = a[0] + off; A, B = (x, a[1]), (x, b[1]); self.line(a, (x + (0.15 if off > 0 else -0.15) * self.scale / 100, a[1]), sw=0.1, stroke="#555"); self.line(b, (x + (0.15 if off > 0 else -0.15) * self.scale / 100, b[1]), sw=0.1, stroke="#555")
        self.line(A, B, sw=0.12, stroke="#333")
        for p in (A, B):
            x, y = self.P(*p); self.body.append(f'<line x1="{x - 0.9:.2f}" y1="{y + 0.9:.2f}" x2="{x + 0.9:.2f}" y2="{y - 0.9:.2f}" stroke="#333" stroke-width="0.25"/>')
        L = abs(b[0] - a[0]) if horizontal else abs(b[1] - a[1])
        if L < 1e-3: return
        lab = label or f"{L:.2f}".rstrip("0").rstrip(".") if L * 1000 / self.scale > 4 else ""
        mx, my = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
        if horizontal: self.text((mx, my), label or f"{L:.2f}", size=1.8, model=True) if L * 1000 / self.scale > 6 else None
        else:
            x, y = self.P(mx, my)
            if L * 1000 / self.scale > 6: self.text((x - 0.8, y), label or f"{L:.2f}", size=1.8, model=False, rot=-90)

    def svg(self, notes=(), src=""):
        Wp, Hp = PAPER; m = self.m
        tb = [f'<rect x="5" y="5" width="{Wp - 10}" height="{Hp - 10}" fill="none" stroke="#222" stroke-width="0.5"/>',
              f'<rect x="5" y="{Hp - 42}" width="{Wp - 10}" height="37" fill="#faf8f3" stroke="#222" stroke-width="0.35"/>',
              f'<line x1="270" y1="{Hp - 42}" x2="270" y2="{Hp - 5}" stroke="#222" stroke-width="0.25"/>',
              f'<line x1="350" y1="{Hp - 42}" x2="350" y2="{Hp - 5}" stroke="#222" stroke-width="0.25"/>']
        def t(x, y, s, size=2.4, w="normal", anchor="start"):
            s = str(s).replace("&", "&amp;").replace("<", "&lt;")
            tb.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="Helvetica,Arial,sans-serif" font-weight="{w}" text-anchor="{anchor}">{s}</text>')
        t(9, Hp - 35, "LEMURIA · BLACK MOUNTAIN RANCH", 3.0, "bold"); t(9, Hp - 30, f"{m['name']}  ({m['id']})", 2.6)
        t(9, Hp - 25.5, self.title, 2.6, "bold")
        for i, n in enumerate(list(notes)[:4]): t(9, Hp - 21 + i * 3.4, n, 2.0)
        t(274, Hp - 35, f"Scale 1:{self.scale} at A3" if self.scale else "Not to scale", 2.4); t(274, Hp - 30.5, "metres · building local frame", 2.0)
        t(274, Hp - 26.5, "front = -Y · no north until placed", 2.0); t(274, Hp - 22.5, f"source: {src}"[:52], 1.7)
        t(274, Hp - 9, STATUS[:44], 1.7, "bold"); t(274, Hp - 6.5, STATUS[44:], 1.7, "bold")
        t(354, Hp - 33, self.number, 5.0, "bold"); t(354, Hp - 26, f"Revision {REV}", 2.4); t(354, Hp - 22, "L06 architecture lane (Claude)", 2.0)
        t(354, Hp - 9, "Professional review required", 1.9)
        # scale bar
        if self.scale:
            sb = [1, 2, 5, 10, 20, 50][min(5, max(0, int(math.log10(self.scale)) * 2 - 2))]; L = sb * 1000 / self.scale
            x0, y0 = 300, Hp - 15
            for k in range(5):
                tb.append(f'<rect x="{x0 + k * L / 5:.2f}" y="{y0}" width="{L / 5:.2f}" height="1.4" fill="{"#222" if k % 2 == 0 else "#fff"}" stroke="#222" stroke-width="0.15"/>')
            t(x0, y0 - 1, "0", 1.6); t(x0 + L, y0 - 1, f"{sb} m", 1.6)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wp}mm" height="{Hp}mm" viewBox="0 0 {Wp} {Hp}">'
                f'<rect width="{Wp}" height="{Hp}" fill="#fff"/>' + "".join(self.body) + "".join(tb) + "</svg>")


# =================================================================== sheets
def plan_sheet(m, lv, furn, overlay=False):
    rs = level_rooms(m, lv); x0, y0, x1, y1 = level_outline_bbox(m, lv); ftf = m["floor_to_floor"]
    sh = Sheet(f"{'Geometry overlay · ' if overlay else ''}Level {lv} plan (FFL +{lv * ftf:.2f})", f"A-{(1 if not overlay else 5)}{lv:02d}", m)
    sh.fit(x0 - 4, y0 - 5, x1 + 4, y1 + 3)
    for r in rs: sh.poly(r["poly"], fill=KIND_FILL.get(r["kind"], "#eee"), stroke="none", sw=0)
    for it in [i for r in rs for i in furn.get(r["id"], [])]:
        if "bb" in it:
            a, b, c, d = it["bb"]; sh.poly([(a, b), (c, b), (c, d), (a, d)], fill="#ffffff", stroke="#8a8172", sw=0.15)
        elif "c" in it: sh.circle(it["c"], it["r"], stroke="#7aa", sw=0.12, dash="0.6,0.6")
        elif "poly" in it: sh.poly(it["poly"], fill="#ffffff", stroke="#8a8172", sw=0.15)
    for r in rs:
        if r["kind"] == "stair":
            a, b, c, d = bbox(r["poly"]); horiz = (c - a) >= (d - b); n = int(((c - a) if horiz else (d - b)) / 0.28)
            for k in range(1, n):
                if horiz: sh.line((a + k * 0.28, b), (a + k * 0.28, d), stroke="#777", sw=0.1)
                else: sh.line((a, b + k * 0.28), (c, b + k * 0.28), stroke="#777", sw=0.1)
            sh.line(((a + c) / 2 - (0.35 * (c - a) if horiz else 0), (b + d) / 2 - (0 if horiz else 0.35 * (d - b))), ((a + c) / 2 + (0.35 * (c - a) if horiz else 0), (b + d) / 2 + (0 if horiz else 0.35 * (d - b))), stroke="#444", sw=0.2)
        if r["kind"] == "lift":
            a, b, c, d = bbox(r["poly"]); sh.line((a + .2, b + .2), (c - .2, d - .2), sw=0.12); sh.line((a + .2, d - .2), (c - .2, b + .2), sw=0.12)
        if r["kind"] == "void":
            a, b, c, d = bbox(r["poly"]); sh.line((a, b), (c, d), sw=0.12, dash="1,1"); sh.line((a, d), (c, b), sw=0.12, dash="1,1")
    W = walls(m, lv)
    for w in W:
        t = EXT_WALL if w["ext"] else (0.05 if w["guard"] else INT_WALL)
        sh.line(w["a"], w["b"], stroke="#1e1e1e", sw=sh.L(t))
    for d in [d for d in m["doors"] if d["level"] == lv]:
        px, py = d["at"]; nx, ny = d["normal"]; tx, ty = -ny, nx; h = d["width_m"] / 2
        ext = d["between"][1].startswith("ext:"); t = (EXT_WALL if ext else INT_WALL) + 0.04
        a, b = (px - tx * h, py - ty * h), (px + tx * h, py + ty * h)
        sh.line(a, b, stroke="#ffffff", sw=sh.L(t))
        sh.line((a[0] - nx * t / 2, a[1] - ny * t / 2), (a[0] + nx * t / 2, a[1] + ny * t / 2), sw=0.2); sh.line((b[0] - nx * t / 2, b[1] - ny * t / 2), (b[0] + nx * t / 2, b[1] + ny * t / 2), sw=0.2)
        leaf = d["leaf"]; s = 1
        if ext: s = 1 if d["class"] in ("public", "double") else -1
        else:
            ra = next((r for r in m["rooms"] if r["id"] == d["between"][0]), None)
            s = 1 if ra and ra["kind"] == "circulation" else -1
        sx, sy = nx * s, ny * s
        if leaf in ("none",): pass
        elif leaf in ("sliding", "pocket", "roller", "elephant door", "strip curtain"):
            sh.line((a[0] + sx * 0.08, a[1] + sy * 0.08), (b[0] + sx * 0.08 + tx * 0.3, b[1] + sy * 0.08 + ty * 0.3), sw=0.25, stroke="#444")
        else:
            leaves = [(a, 1)] if leaf not in ("pair",) and d["class"] not in ("double", "public") else [(a, .5), (b, .5)]
            for (hx, hy), fr in leaves:
                L = 2 * h * fr; sign = 1 if (hx, hy) == a else -1
                tip = (hx + sx * L, hy + sy * L); sh.line((hx, hy), tip, sw=0.2)
                a0 = math.degrees(math.atan2(sy, sx)); a1 = math.degrees(math.atan2(ty * sign, tx * sign))
                if a1 - a0 > 180: a1 -= 360
                if a0 - a1 > 180: a1 += 360
                sh.arc((hx, hy), L, min(a0, a1), max(a0, a1), sw=0.12, dash="0.8,0.5")
        sh.text((px + sx * -0.6 + tx * 0, py + sy * -0.6), d["id"], size=1.5, fill="#b5452a")
    for w in [w for w in m["windows"] if w["level"] == lv]:
        px, py = w["at"]; nx, ny = w["normal"]; tx, ty = -ny, nx; h = w["width_m"] / 2
        a, b = (px - tx * h, py - ty * h), (px + tx * h, py + ty * h)
        sh.line(a, b, stroke="#ffffff", sw=sh.L(EXT_WALL) - 0.1)
        for off in (-0.08, 0.0, 0.08): sh.line((a[0] + nx * off, a[1] + ny * off), (b[0] + nx * off, b[1] + ny * off), stroke="#3c6e74", sw=0.12)
        sh.text((px + nx * 0.9, py + ny * 0.9 - 0.2), w["id"], size=1.4, fill="#3c6e74")
    for r in rs:
        a, b, c, d = bbox(r["poly"]); cx, cy = sum(p[0] for p in r["poly"]) / len(r["poly"]), sum(p[1] for p in r["poly"]) / len(r["poly"])
        if sh.L(c - a) < 9 or sh.L(d - b) < 6:
            sh.text((cx, cy), r["id"], size=1.5); continue
        nm = r["name"] if len(r["name"]) < 30 else r["name"][:28] + "…"
        maxc = int(sh.L(c - a) / (1.9 * 0.58))
        if len(nm) > maxc: nm = nm[:max(4, maxc - 1)] + "…"
        sh.text((cx, cy + 0.0), nm, size=1.9, weight="bold"); sh.text((cx, cy), "", size=1)
        x, y = sh.P(cx, cy)
        dims = f" · {c - a:.2f} × {d - b:.2f}" if len(r["poly"]) == 4 else ""
        sh.text((x, y + 2.6), f"{r['id']} · {area(r['poly']):.1f} m²{dims}", size=1.55, model=False)
    # dimensions: overall and chains from room edges on the front and left facades
    xs = sorted({round(p[0], 3) for r in rs for p in r["poly"] if abs(p[1] - y0) < 1e-3}); ys = sorted({round(p[1], 3) for r in rs for p in r["poly"] if abs(p[0] - x0) < 1e-3})
    k = sh.scale / 100
    for a, b in (zip(xs, xs[1:]) if len(xs) > 2 else []): sh.dim((a, y0), (b, y0), -1.2 * k)
    sh.dim((x0, y0), (x1, y0), -2.4 * k)
    for a, b in (zip(ys, ys[1:]) if len(ys) > 2 else []): sh.dim((x0, a), (x0, b), -1.2 * k, horizontal=False)
    sh.dim((x0, y0), (x0, y1), -2.4 * k, horizontal=False)
    sh.text(((x0 + x1) / 2, y0 - 3.6 * k), "FRONT ↓", size=2.0, fill="#777")
    notes = [f"Areas to wall centrelines (facility-kit convention); level schedule {sum(r.get('schedule_m2') or area(r['poly']) for r in rs if r['kind'] != 'void'):.1f} m².",
             "Door swings: exterior assembly doors out, others in; 1.5 m approach zones kept clear of furniture.",
             "Furniture is indicative layout, not a specification."]
    if overlay:
        if len(rs[0]["poly"]) == 4 and all(len(r["poly"]) == 4 for r in rs):
            rl = G.regulating_lines(x0, y0, x1, y1)
            for p in rl["diagonals"]: sh.prim(p, stroke="#b5452a", sw=0.15, dash="1.2,0.8")
            for p in rl["golden_lines"]: sh.prim(p, stroke="#c08a1e", sw=0.3)
            for p in rl["end_squares"]: sh.prim(p, stroke="#5a7d3c", sw=0.2, dash="2,1")
            S = min(x1 - x0, y1 - y0); gr = G.golden_rectangle(((x0 + x1) / 2, (y0 + y1) / 2), S if (x1 - x0) / (y1 - y0) >= G.PHI else (x1 - x0) / G.PHI, vertical=(y1 - y0) > (x1 - x0))
            for p in gr["primitives"]: sh.prim(p, stroke="#7b5ea7", sw=0.14, dash="0.5,0.5")
            hm = G.plan_harmony([bbox(r["poly"]) for r in rs if r["kind"] != "void"], (x0, y0, x1, y1))
            notes = [f"Envelope {x1 - x0:.2f} × {y1 - y0:.2f} m: ratio {hm['envelope']['ratio']} (nearest {hm['envelope']['nearest']}, {hm['envelope']['deviation_pct']:+.1f} %).",
                     f"Gold: golden cuts {G.regulating_lines(x0, y0, x1, y1)['golden_cuts_m']} m; partitions on cuts {hm['partitions_on_golden_cuts']} (±0.3 m). Purple: golden rectangle and spiral.",
                     f"Room dimensions on the 0.6 m Fibonacci module: {hm['room_dims_on_0.6m_module_pct']} %. Green: end squares; red: diagonals.",
                     "Descriptive regulating-line analysis; no performance or wellbeing effect is claimed."]
        for p in m.get("geometry_overlay", []): sh.prim(p, stroke="#c08a1e", sw=0.22)
        if m.get("geometry_notes"): notes = m["geometry_notes"][:4]
    return sh, notes


def roof_sheet(m, F):
    sh = Sheet("Roof plan", "A-200", m); top = [f for f in F if f["kind"] in ("roof", "porch")]
    pts = [p[:2] for f in top for p in f["pts3"]] or [[-m["W"] / 2, -m["D"] / 2], [m["W"] / 2, m["D"] / 2]]
    x0, y0, x1, y1 = bbox(pts); sh.fit(x0 - 4, y0 - 5, x1 + 4, y1 + 3)
    for f in sorted(top, key=lambda f: max(p[2] for p in f["pts3"])):
        p3 = f["pts3"]; n = _normal(p3); shade = 0.55 + 0.35 * max(-1, min(1, -0.5 * n[0] + 0.6 * n[1] + 0.6 * n[2]))
        g = int(150 * shade + 60); sh.poly([p[:2] for p in p3], fill=f"rgb({g},{int(g * .95)},{int(g * .88)})", stroke="#333", sw=0.2)
        if f["kind"] == "roof" and abs(n[2]) < 0.995 and area([p[:2] for p in p3]) > 1:
            cx, cy = sum(p[0] for p in p3) / len(p3), sum(p[1] for p in p3) / len(p3); L = 0.12 * math.sqrt(area([p[:2] for p in p3]))
            dx, dy = n[0], n[1]; nn = math.hypot(dx, dy) or 1; dx, dy = dx / nn * L, dy / nn * L
            sh.line((cx - dx / 2, cy - dy / 2), (cx + dx / 2, cy + dy / 2), stroke="#222", sw=0.2)
            sh.circle((cx + dx / 2, cy + dy / 2), 0.08 * sh.scale / 100, fill="#222", sw=0.1)
            slope = math.degrees(math.acos(min(1, abs(n[2]))))
            sh.text((cx, cy - 0.9 * sh.scale / 100), f"{slope:.0f}°", size=1.6)
    rt = m["roof"]["type"]
    if rt in ("gable", "shed", "butterfly", "vault"):
        for x in (x0 + 0.15, x1 - 0.15):
            for y in (y0 + 0.15, y1 - 0.15): sh.circle((x, y), 0.1, fill="#3c6e74", stroke="#3c6e74")
        sh.line((x0, y0), (x1, y0), stroke="#3c6e74", sw=0.4); sh.line((x0, y1), (x1, y1), stroke="#3c6e74", sw=0.4)
    return sh, [f"Roof type {rt}; eave +{m['eave']:.2f}, top +{m['ridge']:.2f} m; overhang {OVERHANG} m.",
                "Arrows point downslope; blue: gutters and downpipes to rainwater storage (sized at placement).",
                f"Roof plan area {roof_plan_area(F):.1f} m² (catchment); ignition-resistant Class A roof assembly objective (WUI)."]


def _normal(p3):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = p3[0], p3[1], p3[2]
    u, v = (bx - ax, by - ay, bz - az), (cx - ax, cy - ay, cz - az)
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); L = math.sqrt(sum(c * c for c in n)) or 1
    n = [c / L for c in n]
    return n if n[2] >= 0 else [-c for c in n]


def roof_plan_area(F):
    return sum(area([p[:2] for p in f["pts3"]]) for f in F if f["kind"] == "roof" and abs(_normal(f["pts3"])[2]) > 0.05)


def elevation_sheet(m, view, F):
    sh = Sheet(f"{view.capitalize()} elevation", {"front": "A-301", "back": "A-302", "left": "A-303", "right": "A-304"}[view], m)
    P = elevation_prims(m, view, F); pts = [p for _, ps in P for p in ps]
    x0, y0, x1, y1 = bbox(pts); sh.fit(x0 - 3, -2.5, x1 + 3, y1 + 2)
    for k, ps in P: sh.poly(ps, fill=FACE_FILL.get(k, "#ddd"), stroke="#333", sw=0.18)
    sh.line((x0 - 2, 0), (x1 + 2, 0), sw=0.5)
    for z, lab in sorted({(0.0, "FFL L0 ±0.00"), (m["eave"], f"eave +{m['eave']:.2f}"), (m["ridge"], f"top +{m['ridge']:.2f}")} |
                         {(lv * m["floor_to_floor"], f"FFL L{lv} +{lv * m['floor_to_floor']:.2f}") for lv in range(1, m["levels"])}):
        sh.line((x1 + 0.5, z), (x1 + 2.2, z), sw=0.15, stroke="#555"); sh.text((x1 + 2.4, z + 0.1), lab, size=1.6, anchor="start")
    sh.dim((x0, 0), (x1, 0), -1.2 * sh.scale / 100)
    return sh, [f"Viewed from the {view}; painter projection of the same model as the plans.", "Materials: " + ", ".join(m["materials"])[:150],
                "Grade shown flat: the building steps with the pad grade at placement."]


def section_sheet(m, axis, F):
    if axis == "x":   # long section through the largest room's centre
        big = max([r for r in m["rooms"] if r["level"] == 0], key=lambda r: area(r["poly"])); c = sum(p[1] for p in big["poly"]) / len(big["poly"]) + 0.013
        if abs(c) < 1.0: c = -m["D"] / 4 + 0.013          # keep the cut off the ridge so the roof reads beyond
        title, num = f"Section A-A (long, cut at y = {c:.2f})", "A-401"
    else:
        big = max([r for r in m["rooms"] if r["level"] == 0], key=lambda r: area(r["poly"])); c = sum(p[0] for p in big["poly"]) / len(big["poly"]) + 0.013
        title, num = f"Section B-B (cross, cut at x = {c:.2f})", "A-402"
    sh = Sheet(title, num, m); beyond, cuts = section_prims(m, axis, c, F)
    pts = [p for _, ps in beyond for p in ps] + [p for _, ps in cuts for p in ps]
    if not pts: return None, []
    x0, y0, x1, y1 = bbox(pts); sh.fit(x0 - 3, -2.5, x1 + 3, y1 + 2)
    for k, ps in beyond: sh.poly(ps, fill="#f2eee6" if k != "roof" else "#d9d2c6", stroke="#9a9488", sw=0.12)
    for k, (a, b) in cuts:
        sw = {"wall": EXT_WALL, "iwall": INT_WALL, "slab": 0.06, "roof": 0.25}.get(k, 0.05)
        sh.line(a, b, stroke="#111", sw=max(0.35, sh.L(sw)))
    sh.line((x0 - 2, 0), (x1 + 2, 0), sw=0.5); sh.line((x0 - 2, -SLAB), (x1 + 2, -SLAB), sw=0.1, dash="1,1")
    for lv in range(m["levels"]):
        z = lv * m["floor_to_floor"]; sh.line((x1 + 0.5, z), (x1 + 2.2, z), sw=0.15); sh.text((x1 + 2.4, z + 0.1), f"FFL L{lv} +{z:.2f}", size=1.6, anchor="start")
    sh.line((x1 + 0.5, m["eave"]), (x1 + 2.2, m["eave"]), sw=0.15); sh.text((x1 + 2.4, m["eave"] + 0.1), f"eave +{m['eave']:.2f}", size=1.6, anchor="start")
    sh.line((x1 + 0.5, m["ridge"]), (x1 + 2.2, m["ridge"]), sw=0.15); sh.text((x1 + 2.4, m["ridge"] + 0.1), f"top +{m['ridge']:.2f}", size=1.6, anchor="start")
    return sh, ["Heavy lines: cut walls, slabs and roof; light: elements beyond the cut.", f"Slab {SLAB} m; exterior wall {EXT_WALL} m, interior {INT_WALL} m (concept thicknesses).",
                "Foundations, insulation layers and structure depths are for the structural and energy consultants."]


# =================================================================== schedules, systems
MATERIAL_SPEC = [
    (r"clay plaster|lime", {"assembly": "clay or lime plaster on mineral board / masonry", "wui": "non-combustible finish", "note": "vapour-open; breathable interior finish"}),
    (r"rammed earth|earth|cob", {"assembly": "stabilised rammed earth or earth block, insulated cavity", "wui": "non-combustible", "note": "thermal mass; engineered mix and seismic reinforcement required"}),
    (r"oak|timber|wood|cedar|glulam", {"assembly": "timber frame or glulam (FSC); exterior wood only as ignition-resistant or heavy timber", "wui": "CBC Ch. 7A / CRC R337 compliant product or heavy timber dimensions", "note": "reclaimed ranch oak only where arborist-approved"}),
    (r"stone|limestone|sandstone", {"assembly": "local stone veneer or rubble masonry on structural backup", "wui": "non-combustible", "note": "source from site excavation where possible"}),
    (r"zinc|steel|metal|copper|bronze|corten", {"assembly": "standing-seam or sheet metal roof / cladding on solid deck", "wui": "Class A roof assembly", "note": "ember-resistant vents (ASTM E2886) at eaves"}),
    (r"glass|glaz|polycarbonate", {"assembly": "insulated glazing, one tempered pane (WUI); greenhouse: tempered glass or twin-wall polycarbonate per occupancy", "wui": "tempered / fire-rated glazing per Ch. 7A", "note": "bird-safe frit on large panes"}),
    (r"concrete|slab|lime-crete|limecrete", {"assembly": "low-carbon concrete (SCM-blended) or limecrete slab", "wui": "non-combustible", "note": "thermal mass floor where solar gain is designed"}),
    (r"straw|hemp", {"assembly": "straw-bale or hempcrete infill with lime render", "wui": "plastered straw bale per CRC Appendix AS; verify WUI acceptance", "note": "low embodied carbon"}),
]


def material_specs(m):
    out = []
    for mat in m["materials"]:
        spec = next((s for rx, s in MATERIAL_SPEC if re.search(rx, mat, re.I)), {"assembly": "to be specified", "wui": "verify", "note": ""})
        out.append({"material": mat, **spec, "status": "design objective; product selection by the design team"})
    return out


def structure(m):
    spans = []
    for r in m["rooms"]:
        if r["kind"] in ("void",): continue
        a, b, c, d = bbox(r["poly"]); spans.append((min(c - a, d - b), r["id"]))
    sp, rid = max(spans)
    system = ("timber joists / rafters at 0.6 m on load-bearing walls" if sp <= 6.0 else
              "glulam beams on a 4.8 / 7.8 m Fibonacci grid" if sp <= 12.6 else
              "glulam trusses or portal frames at 4.8 m centres" if sp <= 24.0 else "long-span glulam arches or steel trusses with timber purlins")
    return {"max_clear_span_m": round(sp, 2), "governing_room": rid, "concept_system": system,
            "lateral": "plywood / CLT shear walls or braced frames; earth walls need engineered reinforcement",
            "foundation": "stepped concrete strip / pier foundations following the pad grade; geotechnical report required",
            "status": "concept only; a licensed structural engineer must design and verify"}


def services(m, F):
    wet = [r for r in m["rooms"] if r["kind"] == "wet" or re.search(r"kitchen|laundry|pantry|bath|sauna|shower|pool|wash", r["name"], re.I)]
    svc = [r for r in m["rooms"] if re.search(r"mech|plant|laundry and mechanical|battery|switchgear|machine|inverter", r["name"], re.I)]
    cxy = None
    if wet:
        cxy = [round(sum(sum(p[0] for p in r["poly"]) / len(r["poly"]) for r in wet) / len(wet), 2), round(sum(sum(p[1] for p in r["poly"]) / len(r["poly"]) for r in wet) / len(wet), 2)]
    roofs = [f for f in F if f["kind"] == "roof"]
    pv = [{"face": i, "area_m2": round(area([p[:2] for p in f["pts3"]]) / max(0.05, abs(_normal(f["pts3"])[2])), 1), "normal": [round(c, 3) for c in _normal(f["pts3"])]} for i, f in enumerate(roofs)]
    cat = roof_plan_area(F)
    return {"wet_rooms": [r["id"] for r in wet], "plumbing_core_centroid_m": cxy,
            "mechanical_rooms": [r["id"] for r in svc] or ["none scheduled: heat pump and battery to an exterior enclosure or the package energy room"],
            "heating_cooling": "air- or ground-source heat pumps; heat-recovery ventilation where envelopes are tight; ceiling fans",
            "hot_water": "heat-pump water heating; solar thermal optional",
            "electrical": "PV on roof faces + battery storage; package microgrid where designed (element K)",
            "water": {"rain_catchment_m2": round(cat, 1), "yield_litres_per_100mm_rain": round(cat * 100 * 0.85, 0),
                      "note": "runoff coefficient 0.85 assumed; potable use needs treatment and county approval; tank sized to fire flow and storage rules at placement"},
            "wastewater": "onsite wastewater treatment system (OWTS) per county Local Agency Management Program; greywater to subsurface irrigation where permitted",
            "pv_roof_faces": pv, "pv_note": "faces are in the building frame; usable PV area is set after orientation (equator-facing faces preferred)",
            "status": "preliminary service strategy; MEP engineer to design"}


def schedules(m):
    rooms = [{"id": r["id"], "name": r["name"], "level": r["level"], "kind": r["kind"], "area_m2": round(area(r["poly"]), 2),
              "schedule_m2": r.get("schedule_m2"), "dims_m": ([round(bbox(r["poly"])[2] - bbox(r["poly"])[0], 2), round(bbox(r["poly"])[3] - bbox(r["poly"])[1], 2)] if len(r["poly"]) == 4 else None),
              "ceiling_m": round((m["eave"] if r["level"] == m["levels"] - 1 else m["floor_to_floor"] * (r["level"] + 1)) - m["floor_to_floor"] * r["level"] - SLAB, 2),
              "finishes": finishes(r)} for r in m["rooms"]]
    doors = [{"id": d["id"], "source_id": d.get("source_id"), "level": d["level"], "between": d["between"], "class": d["class"], "leaf": d["leaf"],
              "clear_width_m": d["width_m"], "clear_height_m": d["height_m"], "at_xy": d["at"], "z_m": round(d["level"] * m["floor_to_floor"], 3),
              "normal": d["normal"], "fire_note": "exterior: solid-core or tempered, WUI-compliant" if d["between"][1].startswith("ext:") else "",
              "hardware": "lever handles, 0.85-1.2 m; push/pull on assembly doors" + ("; panic hardware if occupant load >= 50" if d["class"] in ("public", "double") else "")} for d in m["doors"]]
    wins = [{"id": w["id"], "room": w["room"], "level": w["level"], "facade": w["facade"], "width_m": w["width_m"], "sill_m": w["sill_m"], "head_m": w["head_m"],
             "height_m": round(w["head_m"] - w["sill_m"], 2), "at_xy": w["at"], "z_sill_m": round(w["level"] * m["floor_to_floor"] + w["sill_m"], 3),
             "glazing": "insulated, one tempered pane (WUI)" + ("; safety glazing (low sill)" if w["sill_m"] < 0.45 else "")} for w in m["windows"]]
    lv = [{"level": i, "rooms_m2": round(sum(area(r["poly"]) for r in level_rooms(m, i) if r["kind"] != "void"), 2),
           "gross_m2": round(sum(area(r["poly"]) for r in level_rooms(m, i)), 2)} for i in range(m["levels"])]
    return rooms, doors, wins, lv


def finishes(r):
    n, k = r["name"].lower(), r["kind"]
    if k == "wet": return {"floor": "slip-resistant stone or tile", "walls": "lime plaster / tile to 2.1 m", "ceiling": "moisture-resistant lime plaster"}
    if k in ("service", "cold"): return {"floor": "sealed concrete", "walls": "washable mineral paint", "ceiling": "exposed structure"}
    if "stall" in n or "arena" in n: return {"floor": "rubber pavers / engineered footing", "walls": "timber lining to 1.4 m", "ceiling": "exposed structure"}
    return {"floor": "oak or limecrete with radiant heat", "walls": "clay plaster", "ceiling": "exposed timber / lime plaster"}


# =================================================================== DXF (R12 ASCII)
class DXF:
    def __init__(self): self.e = []; self.layers = set()

    def line(self, a, b, layer): self.layers.add(layer); self.e += ["0", "LINE", "8", layer, "10", f"{a[0]:.4f}", "20", f"{a[1]:.4f}", "30", "0", "11", f"{b[0]:.4f}", "21", f"{b[1]:.4f}", "31", "0"]

    def poly(self, pts, layer, closed=True):
        for i in range(len(pts) - (0 if closed else 1)): self.line(pts[i], pts[(i + 1) % len(pts)], layer)

    def circle(self, c, r, layer): self.layers.add(layer); self.e += ["0", "CIRCLE", "8", layer, "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0", "40", f"{r:.4f}"]

    def arc(self, c, r, a0, a1, layer): self.layers.add(layer); self.e += ["0", "ARC", "8", layer, "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0", "40", f"{r:.4f}", "50", f"{a0 % 360:.3f}", "51", f"{a1 % 360:.3f}"]

    def text(self, at, s, h, layer): self.layers.add(layer); self.e += ["0", "TEXT", "8", layer, "10", f"{at[0]:.4f}", "20", f"{at[1]:.4f}", "30", "0", "40", f"{h:.3f}", "1", re.sub(r"[^\x20-\x7e]", "", str(s))]

    def dumps(self):
        lay = ["0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(self.layers))]
        for i, l in enumerate(sorted(self.layers)): lay += ["0", "LAYER", "2", l, "70", "0", "62", str(1 + i % 7), "6", "CONTINUOUS"]
        lay += ["0", "ENDTAB", "0", "ENDSEC"]
        head = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "6", "0", "ENDSEC"]
        return "\n".join(head + lay + ["0", "SECTION", "2", "ENTITIES"] + self.e + ["0", "ENDSEC", "0", "EOF"]) + "\n"


def dxf_building(m, furn, F):
    d = DXF(); gap = max(m["W"], 10) + 12
    for lv in range(m["levels"]):
        ox = lv * gap; T = lambda p: (p[0] + ox, p[1])
        for r in level_rooms(m, lv):
            cx, cy = sum(p[0] for p in r["poly"]) / len(r["poly"]), sum(p[1] for p in r["poly"]) / len(r["poly"])
            d.text(T((cx - 1, cy)), f"{r['id']} {r['name']} {area(r['poly']):.1f} m2", 0.25, "A-ANNO-ROOM")
            for it in furn.get(r["id"], []):
                if "bb" in it: a, b, c, e = it["bb"]; d.poly([T((a, b)), T((c, b)), T((c, e)), T((a, e))], "A-FURN")
                elif "c" in it: d.circle(T(it["c"]), it["r"], "A-ANNO-CLEAR")
        for w in walls(m, lv): d.line(T(w["a"]), T(w["b"]), "A-WALL-EXT" if w["ext"] else ("A-GUARD" if w["guard"] else "A-WALL-INT"))
        for o in [x for x in m["doors"] if x["level"] == lv]:
            px, py = o["at"]; nx, ny = o["normal"]; tx, ty = -ny, nx; h = o["width_m"] / 2
            d.line(T((px - tx * h, py - ty * h)), T((px + tx * h, py + ty * h)), "A-DOOR"); d.text(T((px, py)), o["id"], 0.2, "A-DOOR-ID")
        for o in [x for x in m["windows"] if x["level"] == lv]:
            px, py = o["at"]; nx, ny = o["normal"]; tx, ty = -ny, nx; h = o["width_m"] / 2
            d.line(T((px - tx * h + nx * .05, py - ty * h + ny * .05)), T((px + tx * h + nx * .05, py + ty * h + ny * .05)), "A-GLAZ")
        d.text(T((-m["W"] / 2, -m["D"] / 2 - 2)), f"LEVEL {lv} PLAN  FFL +{lv * m['floor_to_floor']:.2f}", 0.5, "A-ANNO-TITL")
    ox = m["levels"] * gap
    for f in [f for f in F if f["kind"] in ("roof", "porch")]: d.poly([(p[0] + ox, p[1]) for p in f["pts3"]], "A-ROOF")
    d.text((ox - m["W"] / 2, -m["D"] / 2 - 2), "ROOF PLAN", 0.5, "A-ANNO-TITL")
    for k, view in enumerate(("front", "back", "left", "right")):
        oy = -(m["ridge"] + 8) * (k + 1) - m["D"]
        for kind, ps in elevation_prims(m, view, F): d.poly([(p[0], p[1] + oy) for p in ps], f"A-ELEV-{kind.upper()}")
        d.text((-m["W"] / 2, oy - 1.5), f"{view.upper()} ELEVATION", 0.5, "A-ANNO-TITL")
    for p in m.get("geometry_overlay", []):
        if p["t"] == "circle": d.circle(p["c"], p["r"], "A-GEOM-OVERLAY")
        elif p["t"] == "poly": d.poly(p["pts"], "A-GEOM-OVERLAY", p["closed"])
        elif p["t"] == "arc": d.arc(p["c"], p["r"], p["a0"], p["a1"], "A-GEOM-OVERLAY")
    return d.dumps()


# =================================================================== landscape
def landscape_sheet(pkg, models, mandala_r=(3.0, 4.8, 7.8, 12.6)):
    """Package landscape plan: footprints, defensible-space zones, accessible routes, arrival mandala."""
    fake = {"name": pkg.get("element_name", pkg["id"]), "id": pkg["id"]}
    sh = Sheet("Landscape and site-concept plan (package local frame)", "L-101", fake)
    fps = [b["footprint_package_xy"] for b in pkg.get("buildings", []) if b.get("footprint_package_xy")]
    exp = pkg.get("experience") or {}
    arr = exp.get("arrival_point") or [0, -20]
    allp = [p for f in fps for p in f] + [arr]
    x0, y0, x1, y1 = bbox(allp); pad = 34
    sh.fit(x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    for f in fps:
        a, b, c, d = bbox(f)
        sh.poly([(a - 30.5, b - 30.5), (c + 30.5, b - 30.5), (c + 30.5, d + 30.5), (a - 30.5, d + 30.5)], fill="#f3f6ec", stroke="#c7d3b0", sw=0.15, dash="2,1")
    for f in fps:
        a, b, c, d = bbox(f)
        sh.poly([(a - 9, b - 9), (c + 9, b - 9), (c + 9, d + 9), (a - 9, d + 9)], fill="#eaf0de", stroke="#9fb37f", sw=0.15)
    for f in fps:
        a, b, c, d = bbox(f)
        sh.poly([(a - 1.5, b - 1.5), (c + 1.5, b - 1.5), (c + 1.5, d + 1.5), (a - 1.5, d + 1.5)], fill="#e3ddd0", stroke="#8a8172", sw=0.15)
    md = G.mandala(tuple(arr[:2]), list(mandala_r), 8, petals=6)
    for p in md["primitives"]: sh.prim(p, stroke="#c08a1e", sw=0.22)
    for r in exp.get("routes", []):
        sh.poly([tuple(p[:2]) for p in r["points"]], stroke="#7b5ea7", sw=sh.L(1.5) if sh.L(1.5) > 0.3 else 0.3, closed=False, op=0.6)
    for f in fps: sh.poly(f, fill="#cbbfa8", stroke="#222", sw=0.35)
    for b in pkg.get("buildings", []):
        if b.get("footprint_package_xy"):
            a, bb, c, d = bbox(b["footprint_package_xy"]); sh.text(((a + c) / 2, (bb + d) / 2), b["name"][:26], size=1.8, weight="bold")
    for e in exp.get("entrances", []):
        sh.circle(e["at"][:2], 0.6, fill="#b5452a", stroke="#b5452a")
    sh.text((arr[0], arr[1] - mandala_r[-1] - 2), "arrival court: mandala rings at Fibonacci radii 3.0 / 4.8 / 7.8 / 12.6 m, 8 spokes, 6 vesica petals", size=1.7, fill="#8a6a1e")
    notes = ["Zones: 0-1.5 m non-combustible (Zone 0), to 9 m lean planting (Zone 1), to 30.5 m reduced fuel (Zone 2); final zones per VCFD at placement.",
             "Purple: accessible routes (<= 5 % running, <= 2 % cross slope, 1.5 m wide). Red dots: entrances.",
             "Planting: native, fire-wise palette (coast live oak retained, Ceanothus, Salvia, Epilobium, native bunchgrasses); food planting inside Zone 1.",
             "Package local frame, not georeferenced; oak drip lines, creek setbacks and slopes are applied at placement."]
    return sh, notes


# =================================================================== build one building
def stacked_doors(m):
    """Doors at the same plan position on different levels (the Partner Hall 'cross-floor false hit').
    Consumers must filter door probes by z_m (= level x floor_to_floor) and by clear height."""
    out = []; ds = m["doors"]
    for i, a in enumerate(ds):
        for b in ds[i + 1:]:
            if a["level"] != b["level"] and math.dist(a["at"], b["at"]) < 0.05:
                out.append({"doors": [a["id"], b["id"]], "at_xy": a["at"], "z_m": [round(a["level"] * m["floor_to_floor"], 3), round(b["level"] * m["floor_to_floor"], 3)],
                            "probe_rule": "accept a door hit only if probe z is within [z_m, z_m + clear_height_m] of that door"})
    return out


def type_key(m):
    s = json.dumps({"rooms": [(r["name"], r["kind"], r["level"], r["poly"]) for r in m["rooms"]], "doors": [(d["at"], d["width_m"], d["leaf"]) for d in m["doors"]],
                    "roof": m["roof"], "e": m["eave"], "r": m["ridge"], "W": m["W"], "D": m["D"]}, sort_keys=True)
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def build(m, outdir, src):
    outdir.mkdir(parents=True, exist_ok=True)
    errs, _ = validate(m); furn, frep = furnish(m); F = faces(m)
    sheets = []
    for lv in range(m["levels"]): sheets.append(plan_sheet(m, lv, furn))
    sheets.append(roof_sheet(m, F))
    for v in ("front", "back", "left", "right"): sheets.append(elevation_sheet(m, v, F))
    for ax in ("x", "y"):
        s = section_sheet(m, ax, F)
        if s[0]: sheets.append(s)
    for lv in range(m["levels"]): sheets.append(plan_sheet(m, lv, furn, overlay=True))
    files = []
    for sh, notes in sheets:
        fn = outdir / f"{sh.number}.svg"; fn.write_text(sh.svg(notes, src)); files.append(fn.name)
    (outdir / "model.dxf").write_text(dxf_building(m, furn, F))
    rooms, doors, wins, lv = schedules(m)
    rec = {"schema": "bm-arch-drawings/1", "revision": REV, "id": m["id"], "package": m["package"], "name": m["name"], "use": m["use"], "source": src,
           "frame": "building local, m, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y)",
           "envelope": {"W_m": m["W"], "D_m": m["D"], "levels": m["levels"], "floor_to_floor_m": m["floor_to_floor"], "eave_m": m["eave"], "top_m": m["ridge"], "roof": m["roof"]},
           "areas": {"by_level": lv, "total_rooms_m2": round(sum(l["rooms_m2"] for l in lv), 2), "roof_plan_m2": round(roof_plan_area(F), 2)},
           "room_schedule": rooms, "door_schedule": doors, "window_schedule": wins,
           "walls_by_level": [[{"a": w["a"], "b": w["b"], "exterior": w["ext"], "guard": w["guard"], "thickness_m": EXT_WALL if w["ext"] else INT_WALL} for w in walls(m, i)] for i in range(m["levels"])],
           "furniture": {k: [{"kind": i["kind"], **({"bbox_m": [round(v, 3) for v in i["bb"]]} if "bb" in i else {"c": i.get("c"), "r": i.get("r")} if "c" in i else {"poly": i.get("poly")})} for i in v] for k, v in furn.items() if v},
           "furniture_check": frep, "structure": structure(m), "services": services(m, F), "materials": material_specs(m),
           "geometry": m.get("geometry") or (G.plan_harmony([bbox(r["poly"]) for r in level_rooms(m, 0) if r["kind"] != "void"], level_outline_bbox(m, 0)) if all(len(r["poly"]) == 4 for r in m["rooms"]) else {}),
           "accessibility": {"accessible_entrances": [d["id"] for d in m["doors"] if d["between"][1].startswith("ext:") and (d["class"] != "standard" or d["leaf"] == "none")],
                             "turning_circle_m": 1.525, "door_clear_min_m": 0.815, "note": "concept objectives (CBC 11A/11B per occupancy); verified by CASp at design development"},
           "stacked_doors": stacked_doors(m),
           "validation": {"errors": errs, "ok": not errs}, "sheets": files, "model_dxf": "model.dxf"}
    (outdir / "drawings.json").write_text(json.dumps(rec, indent=1))
    for name, rows in (("rooms", rooms), ("doors", doors), ("windows", wins)):
        if rows:
            keys = list(rows[0].keys())
            (outdir / f"schedule-{name}.csv").write_text(",".join(keys) + "\n" + "".join(",".join('"' + json.dumps(r[k]).strip('"').replace('"', "'") + '"' for k in keys) + "\n" for r in rows))
    return rec
