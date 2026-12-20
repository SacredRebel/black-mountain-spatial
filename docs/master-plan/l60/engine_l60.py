"""L60 engine extension: production geometry for Blender (L08) and review data for the Digital Twin and Worlds.

Wraps the L58 engine and the L59 extension without changing either. Adds, per building type:
  * per-wing roof assemblies (roofs_l60), furniture by declared use (`furnish_as`) with rotation-aware layout for
    non-orthogonal rooms (Earth Sanctuary crescent) and explicit wellness fittings;
  * production-l60.json: bm-arch-production/1 + extension "l60" (additive; every L59 key is kept as is):
      type / instance identities, room index (FFL, ceiling, finishes, schedule vs plan), stair geometry (flights,
      treads, landings, guards), furniture with heights and materials, education anchors, exterior-to-interior
      transitions, a navigation graph (rooms as nodes, doors as portals with z) and review camera stations;
  * A-050 axonometric line drawing (computed from the same faces; a drawing, not a render).
Frames as L58: building local, metres, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y).
Geographic placement is never written here (see review_l60.py).
"""
from __future__ import annotations
import hashlib, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE.parent / "l59")); sys.path.insert(0, str(HERE))
import drawing_engine as E  # noqa: E402
import engine_l59 as X  # noqa: E402
import roofs_l60 as RF  # noqa: E402
try:
    import furniture_l59 as FL  # noqa: E402
except Exception:  # pragma: no cover
    FL = None
G = E.G
REV = "L60"
RF.install()

# roof items flagged glass (greenhouse) produce glass faces
_pitched = RF.pitched
def _pitched_glass(it):
    F = _pitched(it)
    if it.get("glass"):
        for f in F:
            if f["kind"] == "roof": f["kind"] = "glass"
    return F
RF.pitched = _pitched_glass

# ------------------------------------------------------------------ furniture
HEIGHT = {"bed": 0.55, "nightstand": 0.55, "wardrobe": 2.1, "armchair": 0.85, "sofa": 0.85, "table": 0.75, "table6": 0.75, "island": 0.92, "counter": 0.92,
          "desk": 0.75, "shelving": 2.0, "wc": 0.42, "lavatory": 0.85, "shower": 0.0, "bench": 0.45, "seat": 0.45, "cushion": 0.15, "treatment-table": 0.8,
          "planter": 0.6, "rug": 0.01, "pool": -1.4, "plunge": -1.2, "steam": 2.4, "sauna-bench": 0.9, "rest-lounger": 0.4, "turning-circle": 0.0}
MATERIAL = {"bed": "oak frame, linen", "wardrobe": "oak joinery", "sofa": "oak frame, wool", "armchair": "oak frame, wool", "table": "oak", "table6": "oak",
            "island": "limestone top on oak", "counter": "limestone top on oak", "desk": "oak", "shelving": "oak", "wc": "vitreous china", "lavatory": "stone basin",
            "shower": "slip-resistant stone", "bench": "oak", "seat": "oak and wool", "cushion": "wool", "pool": "travertine-lined pool", "plunge": "travertine-lined plunge",
            "steam": "tiled steam room", "sauna-bench": "thermally modified aspen", "rest-lounger": "oak and linen", "planter": "terracotta", "rug": "wool"}
CLEAR_ONLY = {"turning-circle"}


def _named(m):
    """Shallow copy of m whose rooms carry their furnishing use as name (V41 names are kept in the record)."""
    mm = dict(m); mm["rooms"] = [dict(r, name=r.get("furnish_as") or r["name"]) for r in m["rooms"]]
    return mm


def _axis_aligned(poly):
    return len(poly) == 4 and all(abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6 for a, b in zip(poly, poly[1:] + poly[:1]))


def _rot(p, c, a): x, y = p[0] - c[0], p[1] - c[1]; return [c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)]


def _inside(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c


def _wellness(r):
    """Explicit fittings for wellness rooms (V41 notes): pools, plunge, steam, sauna benches."""
    x0, y0, x1, y1 = E.bbox(r["poly"]); W, D = x1 - x0, y1 - y0; n = (r["name"] + " " + r.get("note", "")).lower(); out = []
    long_x = W >= D
    if "warm pool" in n or ("pool" in n and W * D > 60):
        pw, pl = (6.0, 3.0) if long_x else (3.0, 6.0)
        out.append({"kind": "pool", "bb": [x0 + 0.8, y0 + 0.8, x0 + 0.8 + pw, y0 + 0.8 + pl]})
        out.append({"kind": "plunge", "bb": [x1 - 0.8 - (2.4 if long_x else 2.0), y0 + 0.8, x1 - 0.8, y0 + 0.8 + (2.0 if long_x else 2.4)]})
        out.append({"kind": "steam", "bb": [x1 - 0.8 - 2.4, y1 - 0.8 - 2.0, x1 - 0.8, y1 - 0.8]})
        for k in range(2): out.append({"kind": "rest-lounger", "bb": [x0 + 0.8 + k * 1.0, y1 - 0.8 - 2.0, x0 + 1.5 + k * 1.0, y1 - 0.8]})
    elif "sauna" in n:
        out.append({"kind": "sauna-bench", "bb": [x0 + 0.3, y1 - 2.6, x0 + 2.6, y1 - 0.3]})
        out.append({"kind": "plunge", "bb": [x1 - 2.6, y0 + 0.4, x1 - 0.4, y0 + 2.4]})
        out.append({"kind": "bench", "bb": [x0 + 0.4, y0 + 0.4, x0 + 2.2, y0 + 0.85]})
    elif W * D >= 18:
        out.append({"kind": "plunge", "bb": [x0 + 0.5, y0 + 0.5, x0 + 2.5, y0 + 2.5]})
        out.append({"kind": "rest-lounger", "bb": [x1 - 1.3, y0 + 0.5, x1 - 0.6, y0 + 2.5]})
        out.append({"kind": "bench", "bb": [x0 + 0.5, y1 - 0.95, x0 + 2.3, y1 - 0.5]})
    return out


_FCACHE = {}


def furnish_l60(m):
    k = (m["id"], E.type_key(m))
    if k not in _FCACHE: _FCACHE[k] = _furnish_l60(m)
    return _FCACHE[k]


def _furnish_l60(m):
    mm = _named(m); pre = {}
    for r in mm["rooms"]:
        if r.get("furniture") is not None: continue
        nm = r["name"].lower()
        if nm in ("wellness", "sauna") and _axis_aligned(r["poly"]):
            rr = dict(r, name=next(x["name"] for x in m["rooms"] if x["id"] == r["id"]), note=r.get("note", ""))
            if nm == "sauna": rr["name"] += " sauna"
            r["furniture"] = _wellness(rr); pre[r["id"]] = True
        elif not _axis_aligned(r["poly"]) and r["kind"] not in ("circulation", "stair", "void"):
            # rotate the room to its first edge, lay it out as a rectangle, rotate the items back, keep those inside
            p = r["poly"]; a = math.atan2(p[1][1] - p[0][1], p[1][0] - p[0][0]); c = [sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)]
            rp = [_rot(q, c, -a) for q in p]; x0, y0, x1, y1 = E.bbox(rp)
            # inscribed rectangle of the (trapezoidal) sector: shrink to the inner extent of the slanted sides
            ins = 0.15 * min(x1 - x0, y1 - y0)
            rect = [[x0 + ins, y0], [x1 - ins, y0], [x1 - ins, y1], [x0 + ins, y1]]
            ds = []
            for d in m["doors"]:
                if r["id"] in d["between"] and d["level"] == r["level"]:
                    ds.append(dict(d, at=_rot(d["at"], c, -a), normal=[d["normal"][0] * math.cos(-a) - d["normal"][1] * math.sin(-a), d["normal"][0] * math.sin(-a) + d["normal"][1] * math.cos(-a)]))
            items, _, _ = E._rect_items(dict(r, poly=rect), ds)
            out = []
            for it in items:
                if "bb" in it:
                    bx0, by0, bx1, by1 = it["bb"]
                    q = [_rot(pt, c, a) for pt in ((bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1))]
                    if all(_inside(pt, p) for pt in q): out.append({"kind": it["kind"], "poly": [[round(v, 4) for v in pt] for pt in q]})
                elif "c" in it:
                    cc = _rot(it["c"], c, a)
                    if _inside(cc, p): out.append({"kind": it["kind"], "c": [round(cc[0], 4), round(cc[1], 4)], "r": it["r"]})
            r["furniture"] = out; pre[r["id"]] = True
    explicit = {r["id"]: r["furniture"] for r in mm["rooms"] if r["id"] in pre}
    for r in mm["rooms"]:
        if r["id"] in pre: r["furniture"] = []
    furn, rep = (FL.furnish_l59 if FL else E.furnish)(mm)
    furn = dict(furn); furn.update(explicit)
    rep = dict(rep); rep["l60_explicit_rooms"] = sorted(pre); rep["items"] = sum(len(v) for v in furn.values())
    return furn, rep


# ------------------------------------------------------------------ stairs
RISER_MAX, GOING, WIDTH = 0.175, 0.28, 1.1


def stairs(m):
    """Stair geometry inside each stair room that connects level k to k+1 (same plan rectangle on both levels):
    straight flight when the room is long enough, otherwise a half-turn (U) stair with a mid landing."""
    ftf = m["floor_to_floor"]; out = []
    for r in [r for r in m["rooms"] if r["kind"] == "stair" and r["level"] < m["levels"] - 1]:
        x0, y0, x1, y1 = E.bbox(r["poly"]); W, D = x1 - x0, y1 - y0
        n = math.ceil(ftf / RISER_MAX - 1e-9); rh = ftf / n; GO = min(0.30, max(GOING, round(0.635 - 2 * rh, 3))); run = (n - 1) * GO; along_x = W >= D; Lr, Sr = (W, D) if along_x else (D, W)
        z0 = r["level"] * ftf; flights = []; landings = []
        def P(u, v): return [round(x0 + u, 3), round(y0 + v, 3)] if along_x else [round(x0 + v, 3), round(y0 + u, 3)]
        if Lr >= run + 1.2 + 0.1:
            u0 = (Lr - run - 1.2) / 2; v0 = (Sr - WIDTH) / 2
            flights.append({"id": f"{r['id']}:F1", "from": P(u0, v0 + WIDTH / 2), "to": P(u0 + run, v0 + WIDTH / 2), "width_m": WIDTH, "risers": n, "riser_m": round(rh, 4), "going_m": GO,
                            "z0_m": round(z0, 3), "z1_m": round(z0 + ftf, 3), "outline": [P(u0, v0), P(u0 + run, v0), P(u0 + run, v0 + WIDTH), P(u0, v0 + WIDTH)]})
            landings.append({"id": f"{r['id']}:L-top", "z_m": round(z0 + ftf, 3), "outline": [P(u0 + run, v0), P(u0 + run + 1.2, v0), P(u0 + run + 1.2, v0 + WIDTH), P(u0 + run, v0 + WIDTH)]})
            form = "straight"
        else:
            n1 = n // 2; n2 = n - n1; r1, r2 = (n1 - 0) * GO, (n2 - 1) * GO; ww = min(WIDTH, (Sr - 0.1) / 2)
            u0 = max(0.0, (Lr - max(r1, r2) - ww) / 2)
            flights.append({"id": f"{r['id']}:F1", "from": P(u0, ww / 2), "to": P(u0 + r1, ww / 2), "width_m": round(ww, 3), "risers": n1, "riser_m": round(rh, 4), "going_m": GO,
                            "z0_m": round(z0, 3), "z1_m": round(z0 + n1 * rh, 3), "outline": [P(u0, 0), P(u0 + r1, 0), P(u0 + r1, ww), P(u0, ww)]})
            landings.append({"id": f"{r['id']}:L-mid", "z_m": round(z0 + n1 * rh, 3), "outline": [P(u0 + max(r1, r2), 0), P(u0 + max(r1, r2) + ww, 0), P(u0 + max(r1, r2) + ww, Sr), P(u0 + max(r1, r2), Sr)]})
            flights.append({"id": f"{r['id']}:F2", "from": P(u0 + r2, Sr - ww / 2), "to": P(u0, Sr - ww / 2), "width_m": round(ww, 3), "risers": n2, "riser_m": round(rh, 4), "going_m": GO,
                            "z0_m": round(z0 + n1 * rh, 3), "z1_m": round(z0 + ftf, 3), "outline": [P(u0, Sr - ww), P(u0 + r2, Sr - ww), P(u0 + r2, Sr), P(u0, Sr)]})
            form = "half-turn"
        blondel = 2 * rh + GO; fits = all(min(E.bbox(f["outline"])[2] - E.bbox(f["outline"])[0], E.bbox(f["outline"])[3] - E.bbox(f["outline"])[1]) >= 0.9 for f in flights)
        out.append({"room": r["id"], "form": form, "levels": [r["level"], r["level"] + 1], "risers": n, "riser_m": round(rh, 4), "going_m": GO, "blondel_m": round(blondel, 3),
                    "headroom_min_m": 2.05, "handrails": "both sides, 0.865-0.965 m above nosings", "guard_m": 1.07, "flights": flights, "landings": landings,
                    "checks": {"riser_le_0.175": rh <= RISER_MAX + 1e-6, "blondel_0.62_0.65": 0.62 <= blondel <= 0.65 + 1e-9, "clear_width_ge_0.9": fits,
                               "inside_room": all(x0 - 1e-3 <= q[0] <= x1 + 1e-3 and y0 - 1e-3 <= q[1] <= y1 + 1e-3 for f in flights + landings for q in f["outline"])}})
    return out


# ------------------------------------------------------------------ education anchors
TOPIC_RULES = [
    (r"greenhouse|garden|orchard|farm|hay|barn|potting|cold store|cellar", "regenerative-farming"),
    (r"greenhouse|kitchen garden|garden studio|courtyard porch", "permaculture"),
    (r"rammed earth|straw|hemp|clay plaster|planted roof|sedum|earth", "sustainable-construction"),
    (r"pool|plunge|rill|water|cistern|rain|bath", "water-conservation"),
    (r"solar|pv|battery|sawtooth|inverter|energy", "renewable-energy"),
    (r"oak|woodland|forest|native|trail|station", "native-ecology"),
    (r"council|gathering|hall|community|assembly|meditation", "community-stewardship"),
    (r"studio|stage|music|library|gallery|art|workshop|edit|mix", "creative-production"),
]


def anchors(m):
    """Educational anchors: a topic id from education-topics-v46.json, a room or component, a point (local m, z at eye
    level). Facts stay with the topic text; nothing site-specific is claimed. No cultural content."""
    out = []; seen = set()
    mats = " ".join(m["materials"]).lower(); ftf = m["floor_to_floor"]
    for r in m["rooms"]:
        if r["kind"] in ("void", "stair", "lift"): continue
        text = f"{r['name']} {r.get('furnish_as', '')} {r.get('note', '')}".lower()
        for rx, topic in TOPIC_RULES:
            if re.search(rx, text) and (topic, r["id"]) not in seen:
                c = [sum(p[0] for p in r["poly"]) / len(r["poly"]), sum(p[1] for p in r["poly"]) / len(r["poly"])]
                out.append({"id": f"EA-{len(out) + 1:02d}", "topic": topic, "room": r["id"], "component": r["name"], "at_m": [round(c[0], 3), round(c[1], 3), round(r["level"] * ftf + 1.5, 3)]})
                seen.add((topic, r["id"])); break
    for rx, topic in TOPIC_RULES:
        if re.search(rx, mats + " " + json.dumps(m["roof"]).lower()) and not any(a["topic"] == topic and a["room"] == "envelope" for a in out):
            if topic in ("sustainable-construction", "renewable-energy", "water-conservation"):
                out.append({"id": f"EA-{len(out) + 1:02d}", "topic": topic, "room": "envelope", "component": "envelope: " + next((x for x in m["materials"] if re.search(rx, x.lower())), "roof"),
                            "at_m": [0.0, round(-m["D"] / 2 - 2.0, 3), 1.5]})
    return out


# ------------------------------------------------------------------ transitions and navigation
def transitions(m, ents):
    """Exterior to interior sequence for each exterior door: approach point 6 m out, 1.5 m level landing,
    threshold, first room; the canopy from the L59 entrance schedule where one exists; plinth ramps."""
    out = []; ftf = m["floor_to_floor"]; plinth = m.get("plinth_m", 0.0)
    for d in m["doors"]:
        if not d["between"][1].startswith("ext:"): continue
        n = d["normal"]; at = d["at"]; z = d["level"] * ftf
        e = next((x for x in ents if x["door"] == d["id"]), None)
        seq = [{"step": "approach", "at_m": [round(at[0] + n[0] * 6, 3), round(at[1] + n[1] * 6, 3), round(z, 3)]},
               {"step": "landing", "at_m": [round(at[0] + n[0] * 0.75, 3), round(at[1] + n[1] * 0.75, 3), round(z, 3)], "size_m": [1.5, 1.5], "max_slope": 0.02},
               {"step": "threshold", "at_m": [at[0], at[1], round(z, 3)], "max_step_m": 0.013, "clear_width_m": d["width_m"]},
               {"step": "room", "room": d["between"][0], "at_m": [round(at[0] - n[0] * 1.2, 3), round(at[1] - n[1] * 1.2, 3), round(z, 3)]}]
        t = {"door": d["id"], "level": d["level"], "name": d["between"][1][4:], "main": "main" in d.get("note", ""), "sequence": seq, "canopy": e["canopy"] if e else None, "note": d.get("note", "")}
        if plinth and d["level"] == 0:
            t["ramp"] = {"rise_m": plinth, "gradient": "1:20", "length_m": round(plinth * 20, 2), "landings_every_m": 9.0,
                         "note": "step-free from finished grade to the plinth; placed along the arrival route at siting"}
        out.append(t)
    return out


def nav_graph(m):
    ftf = m["floor_to_floor"]
    nodes = [{"id": r["id"], "level": r["level"], "kind": r["kind"], "z_m": round(r["level"] * ftf, 3),
              "c_m": [round(sum(p[0] for p in r["poly"]) / len(r["poly"]), 3), round(sum(p[1] for p in r["poly"]) / len(r["poly"]), 3)], "walkable": r["kind"] != "void"} for r in m["rooms"]]
    edges = [{"door": d["id"], "a": d["between"][0], "b": d["between"][1], "at_m": [d["at"][0], d["at"][1], round(d["level"] * ftf, 3)], "clear_width_m": d["width_m"],
              "clear_height_m": d["height_m"], "probe_rule": "hit only if z_m <= probe_z <= z_m + clear_height_m"} for d in m["doors"]]
    for st in stairs(m):
        lo = E.bbox(next(x for x in m["rooms"] if x["id"] == st["room"])["poly"])
        def ov(b): return min(b[2], lo[2]) - max(b[0], lo[0]) > 0.5 and min(b[3], lo[3]) - max(b[1], lo[1]) > 0.5
        up = next((r for r in m["rooms"] if r["kind"] == "stair" and r["level"] == st["levels"][1] and ov(E.bbox(r["poly"]))), None)
        if up: edges.append({"stair": st["room"], "a": st["room"], "b": up["id"], "rise_m": ftf})
    # reachability from the main entrance
    adj = {}
    for e in edges: adj.setdefault(e["a"], set()).add(e["b"]); adj.setdefault(e["b"], set()).add(e["a"])
    starts = [d["between"][0] for d in m["doors"] if d["between"][1].startswith("ext:")]
    start = next((d["between"][0] for d in m["doors"] if d["between"][1].startswith("ext:") and "main" in d.get("note", "")), starts[0] if starts else None)
    seen = set(); stack = list(starts)
    while stack:
        x = stack.pop()
        if x in seen: continue
        seen.add(x); stack += list(adj.get(x, ()))
    unreached = [n["id"] for n in nodes if n["walkable"] and n["id"] not in seen]
    return {"nodes": nodes, "edges": edges, "start": start, "entrances": sorted(set(starts)), "unreached_from_main_entrance": unreached,
            "rule": "unreached = walkable rooms with no door path from any exterior door (stairs count as edges)"}


def review_views(m, ents):
    """Camera stations for L08 review renders and Atlas view sets (Codex renders; nothing is rendered here).
    Eye height 1.6 m; exterior three-quarter views at 1.5 x the larger plan dimension; one interior view per major room."""
    ftf = m["floor_to_floor"]; R = 1.5 * max(m["W"], m["D"]); out = []
    for k, (ang, lab) in enumerate(((225, "front-left"), (315, "front-right"), (45, "back-right"), (135, "back-left"))):
        a = math.radians(ang); out.append({"id": f"V-EXT-{k + 1}", "kind": "exterior", "label": lab, "eye_m": [round(R * math.cos(a), 2), round(R * math.sin(a), 2), 1.6],
                                           "target_m": [0.0, 0.0, round(m["eave"] / 2, 2)], "fov_deg": 50})
    for e in ents[:2]:
        d = next(x for x in m["doors"] if x["id"] == e["door"]); n = d["normal"]
        out.append({"id": f"V-ENT-{e['door']}", "kind": "arrival", "eye_m": [round(d["at"][0] + n[0] * 9, 2), round(d["at"][1] + n[1] * 9, 2), 1.6], "target_m": [d["at"][0], d["at"][1], 1.8], "fov_deg": 55})
    big = sorted([r for r in m["rooms"] if r["kind"] == "room"], key=lambda r: -E.area(r["poly"]))[:4]
    for r in big:
        x0, y0, x1, y1 = E.bbox(r["poly"]); z = r["level"] * ftf
        out.append({"id": f"V-INT-{r['id']}", "kind": "interior", "room": r["id"], "eye_m": [round(x0 + 0.25 * (x1 - x0), 2), round(y0 + 0.25 * (y1 - y0), 2), round(z + 1.6, 2)],
                    "target_m": [round(x0 + 0.8 * (x1 - x0), 2), round(y0 + 0.8 * (y1 - y0), 2), round(z + 1.4, 2)], "fov_deg": 70})
    for v in out:
        v["eye_gltf"] = [v["eye_m"][0], v["eye_m"][2], -v["eye_m"][1]]; v["target_gltf"] = [v["target_m"][0], v["target_m"][2], -v["target_m"][1]]
    return out


# ------------------------------------------------------------------ identities
def type_id(m): return f"bmt:{m['id']}@{E.type_key(m)}"


def production_l60(m, F, sk, ents, furn, instances, alternative=None, extra=None):
    base = X.production(m, F, sk, ents)
    ftf = m["floor_to_floor"]
    rooms = []
    for r in m["rooms"]:
        top = r.get("wall_top") or (m["eave"] if r["level"] == m["levels"] - 1 else (r["level"] + 1) * ftf)
        a = E.area(r["poly"])
        rooms.append({"id": r["id"], "name": r["name"], "kind": r["kind"], "level": r["level"], "ffl_z_m": round(r["level"] * ftf, 3), "ceiling_z_m": round(top - (0 if r["level"] == m["levels"] - 1 else E.SLAB), 3),
                      "area_m2": round(a, 3), "schedule_m2": r.get("schedule_m2"), "l60_addition": bool(r.get("l60_addition")), "use": r.get("furnish_as") or r["name"],
                      "finishes": E.finishes(r)})
    fitems = []
    for rid, its in furn.items():
        r = next((x for x in m["rooms"] if x["id"] == rid), None)
        if not r: continue
        for k, it in enumerate(its):
            if it["kind"] in CLEAR_ONLY: continue
            h = HEIGHT.get(it["kind"], 0.75); z0 = r["level"] * ftf
            rec = {"id": f"{rid}:{it['kind']}:{k + 1}", "room": rid, "kind": it["kind"], "level": r["level"], "z0_m": round(z0 + min(0.0, h), 3), "z1_m": round(z0 + max(0.0, h), 3),
                   "material": MATERIAL.get(it["kind"], "oak")}
            if "bb" in it: rec["bbox_m"] = [round(v, 3) for v in it["bb"]]
            elif "poly" in it: rec["poly_m"] = it["poly"]
            elif "c" in it: rec["c_m"] = it["c"]; rec["r_m"] = it.get("r")
            fitems.append(rec)
    base.update({"extension": "l60", "revision": REV,
                 "identity": {"type_id": type_id(m), "type_key": E.type_key(m), "model_id": m["id"], "instances": instances, "alternative": alternative,
                              "v41_id": m.get("v41_id"), "founder_name": m.get("founder_name")},
                 "local_frame": {"origin": "footprint centre at FFL L0", "units": "m", "axes": "X right, Y back (front = -Y), Z up", "gltf": "(x, z, -y)", "georeferenced": False,
                                 "plinth_m": m.get("plinth_m", 0.0)},
                 "envelope": {"W_m": m["W"], "D_m": m["D"], "levels": m["levels"], "floor_to_floor_m": ftf, "eave_m": m["eave"], "top_m": m["ridge"], "roof": m["roof"]},
                 "rooms": rooms, "stairs": stairs(m), "furniture_items": fitems, "education_anchors": anchors(m), "transitions": transitions(m, ents),
                 "navigation": nav_graph(m), "review_views": review_views(m, ents), "landscape_features": m.get("landscape_features", []),
                 "geometry_language": {"overlay_primitives": len(m.get("geometry_overlay", [])), "geometry": m.get("geometry", {}), "notes": m.get("geometry_notes", [])},
                 "deviations": m.get("deviations", []), "status": "concept design for review; not approved, placed or permitted"})
    if extra: base.update(extra)
    return base


# ------------------------------------------------------------------ A-050 axonometric line drawing
def axon_sheet(m, F):
    sh = E.Sheet("Axonometric (30 / 30, computed from the plan model; line drawing, not a render)", "A-050", m)
    a = math.radians(30)
    def pr(p): x, y, z = p; return (x * math.cos(a) - y * math.cos(a), (x + y) * math.sin(a) * 0.5 + z)
    faces = [f for f in F if f["kind"] in ("wall", "roof", "glass", "door", "porch", "post", "greenhouse")]
    pts = [pr(p) for f in faces for p in f["pts3"]]
    x0, y0, x1, y1 = E.bbox(pts); sh.fit(x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    def depth(f): return sum(p[0] + p[1] for p in f["pts3"]) / len(f["pts3"]) - 0.01 * sum(p[2] for p in f["pts3"]) / len(f["pts3"])
    for f in sorted(faces, key=lambda f: -depth(f)):
        sh.poly([pr(p) for p in f["pts3"]], fill=E.FACE_FILL.get(f["kind"], "#ddd"), stroke="#333", sw=0.12)
    return sh, ["Painter-ordered parallel projection of the same faces used for elevations and sections; viewed from front-left.",
                "Line drawing for proportion review only: materials, light and landscape are for L08 Blender renders.",
                f"Envelope {m['W']:.1f} x {m['D']:.1f} m, top +{m['ridge']:.2f} m."]


def apply_solar_overhang(m):
    """Set the eave overhang the L59 solar rule needs for this model's tallest top-level window (rounded up to
    0.05 m, never below the 0.6 m default) on every pitched item at the default and every flat eave item."""
    oc = X.overhang_check(m)
    if not oc: return None
    need = max(E.OVERHANG, math.ceil(oc["required_overhang_m"] * 20 - 1e-9) / 20)
    for it in m["roof"].get("items", []):
        if it["type"] == "pitched" and abs(it.get("overhang", E.OVERHANG) - E.OVERHANG) < 1e-9: it["overhang"] = need
        elif it["type"] == "flat" and "rect" in it and not it.get("no_eave"): it["overhang"] = need
    m["overhang_m"] = need
    return need


def build(m, outdir, src, instances, alternative=None, extra=None):
    X.REV = REV; E.REV = REV
    keep = E.OVERHANG
    if m.get("overhang_m"): E.OVERHANG = m["overhang_m"]
    try:
        rec = X.build(m, outdir, src, furnish_l60)
        furn, _ = furnish_l60(m); F = E.faces(m); sk = X.skylights(m, F); ents = X.entrances(m)
    finally:
        E.OVERHANG = keep
    sh, notes = axon_sheet(m, F); (outdir / "A-050.svg").write_text(sh.svg(notes, src)); rec["sheets"] = ["A-050.svg"] + rec["sheets"]
    prod = production_l60(m, F, sk, ents, furn, instances, alternative, extra)
    (outdir / "production-l60.json").write_text(json.dumps(prod, indent=1))
    rec["production_l60"] = "production-l60.json"; rec["identity"] = prod["identity"]
    (outdir / "drawings.json").write_text(json.dumps(rec, indent=1))
    return rec, prod


def digest(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]
