"""L61 interaction specifications.

For each of the 47 types: production/<...>/interaction-l61.json with
  worlds_interaction   the exact node the Lemuria Worlds explorer reads from glTF extras (residence-walk.ts
                       ResidenceInteraction): markers, doors, colliders, obstacles, levels, stairs, rooms, raised, site.
                       glTF frame: x right, y up, z = -Y. L08 copies it into nodes[].extras.
  rooms                function, verbs, daylight, accessibility, education anchors
  accessible_circulation  measured routes from the main door to every room on the entry level, furniture in place
  destinations         entry anchors, terraces, education
Nothing here is XP, reward, account or placement data.
"""
from __future__ import annotations
import json, math, re, sys
from pathlib import Path
import numpy as np, cv2, heapq
HERE = Path(__file__).resolve().parent; MP = HERE.parent; C = 0.05
IDX = json.loads((HERE / "production-index-l61.json").read_text()); TOP = {t["id"]: t for t in json.loads((MP / "education-topics-v46.json").read_text())["topics"]}
# production use -> room `use` words that Worlds' roomInsights already knows; None keeps the plain name and gets no invented insight
USE = [(r"living|lounge|great|family|salon", "living"), (r"bed(?!ding)|sleep|suite|cabin", "bed"), (r"kitchen|dining|pantry", "kitchen"), (r"court", "court"), (r"terrace|porch|loggia|deck", "terrace"), (r"library|office|study|desk", "study"),
       (r"studio|workshop|stage|edit|mix|practice", "studio"), (r"farm ?stand|sales|market", "stand"), (r"hall|gather|commons|council|community", "commons"), (r"visitor|welcome|reception|foyer|entry|lobby|arrival", "visitor"), (r"gallery|exhibit", "gallery"), (r"corridor|bridge|walk|link|passage|landing", "link")]
FUNCTION = {"living": "gather, sit, read", "bed": "sleep and rest", "kitchen": "cook and eat together", "court": "outdoor room", "terrace": "outdoor room", "study": "read and work", "studio": "make and practise", "stand": "sell farm produce", "commons": "meet, teach and eat together", "visitor": "arrive and find the way", "gallery": "show work", "link": "move between rooms"}


def use_of(r):
    t = f"{r['use']} {r['name']}".lower()
    if r["kind"] == "wet": return "bath"
    if r["kind"] in ("service", "cold"): return "service"
    if r["kind"] == "stair": return "stair"
    return next((u for rx, u in USE if re.search(rx, t)), "link" if r["kind"] == "circulation" else "room")


def boxes_for_segment(a, b, t, z0, z1, kind):
    """Axis-aligned boxes (glTF) covering a wall strip; a slanted wall is split into short boxes no wider than needed."""
    L = math.dist(a, b)
    if L < .02: return []
    ax = abs(a[0] - b[0]) < 1e-3 or abs(a[1] - b[1]) < 1e-3; n = 1 if ax else max(1, math.ceil(L / .12)); out = []
    if not ax and kind == "wall" and L > .5: e = .3 * t + .06; a, b = [a[i] + (b[i] - a[i]) * e / L for i in (0, 1)], [b[i] - (b[i] - a[i]) * e / L for i in (0, 1)]      # box corners overhang a slanted end
    for k in range(n):
        p = [a[i] + (b[i] - a[i]) * k / n for i in (0, 1)]; q = [a[i] + (b[i] - a[i]) * (k + 1) / n for i in (0, 1)]; h = t / 2
        ex, ey = (h if abs(p[1] - q[1]) >= abs(p[0] - q[0]) or not ax else 0), (h if abs(p[0] - q[0]) >= abs(p[1] - q[1]) or not ax else 0)
        if ax: ex, ey = (h, 0) if abs(p[0] - q[0]) < 1e-3 else (0, h)
        else: ex = ey = h * .6
        out.append({"min": [round(min(p[0], q[0]) - ex, 3), round(z0, 3), round(-max(p[1], q[1]) - ey, 3)], "max": [round(max(p[0], q[0]) + ex, 3), round(z1, 3), round(-min(p[1], q[1]) + ey, 3)], "kind": kind})
    return out


def rect_in(poly):
    """Largest axis-aligned rectangle inside a convex-ish polygon (exact for rectangles)."""
    P = [tuple(q) for q in poly]; x0, y0, x1, y1 = min(q[0] for q in P), min(q[1] for q in P), max(q[0] for q in P), max(q[1] for q in P); A = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2
    if abs(A - (x1 - x0) * (y1 - y0)) < .01: return x0, y0, x1, y1
    s = .1; nx, ny = int((x1 - x0) / s), int((y1 - y0) / s); m = np.zeros((ny, nx), np.uint8); cv2.fillPoly(m, [np.round(np.array([[(x - x0) / s - .5, (y - y0) / s - .5] for x, y in P]) * 16).astype(np.int32)], 1, shift=4); m = cv2.erode(m, np.ones((3, 3), np.uint8)); h = np.zeros(nx, int); best = (0, None)
    for j in range(ny):
        h = np.where(m[j] > 0, h + 1, 0); st = []
        for i in range(nx + 1):
            v = h[i] if i < nx else 0; k = i
            while st and st[-1][1] >= v:
                k, w = st.pop(); a = w * (i - k)
                if a > best[0]: best = (a, (k, j - w + 1, i, j + 1))
            st.append((k, v))
    a, b, c, d = best[1]; return x0 + a * s, y0 + b * s, x0 + c * s, y0 + d * s


def G(x, y, z=0.0): return [round(x, 3), round(z, 3), round(-y, 3)]
def rectg(r): return {"x0": round(r[0], 3), "x1": round(r[2], 3), "z0": round(-r[3], 3), "z1": round(-r[1], 3)}


def lap(r, e=.02): return {"x0": round(r["x0"] - e, 3), "x1": round(r["x1"] + e, 3), "z0": round(r["z0"] - e, 3), "z1": round(r["z1"] + e, 3)}   # floors overlap the flight a little, so no sliver of void is left


def item_poly(it):
    if "bbox_m" in it: a, b, c, d = it["bbox_m"]; return [[a, b], [c, b], [c, d], [a, d]]
    if "poly_m" in it: return it["poly_m"]
    if "c_m" in it: r = it.get("r_m") or .3; return [[it["c_m"][0] + r * math.cos(k * math.pi / 8), it["c_m"][1] + r * math.sin(k * math.pi / 8)] for k in range(16)]


class Level:
    """Raster of one floor: free = the points where a body of radius r can stand."""
    def __init__(s, p, l, inter):
        s.p, s.l = p, l; q = [v for f in p["floors"] for r in f["rooms"] for v in r["poly_m"]]; s.x0, s.y0 = min(v[0] for v in q) - 4, min(v[1] for v in q) - 4; s.nx, s.ny = int((max(v[0] for v in q) + 4 - s.x0) / C), int((max(v[1] for v in q) + 4 - s.y0) / C)
        f = next(f for f in p["floors"] if f["level"] == l); s.floor = s.Z(); 
        for r in f["rooms"]:
            if r["kind"] != "void": s.fill(s.floor, r["poly_m"])
        s.inside = cv2.morphologyEx(s.floor, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); block = s.Z()
        for b in inter["colliders"] + inter["obstacles"]:
            y = f["ffl_z_m"]
            if b["max"][1] > y + .25 and b["min"][1] < y + 1.9: s.fill(block, [[b["min"][0], -b["max"][2]], [b["max"][0], -b["max"][2]], [b["max"][0], -b["min"][2]], [b["min"][0], -b["min"][2]]])
        s.block = block; s.ground = np.ones_like(s.floor) if l == 0 else s.inside
    def Z(s): return np.zeros((s.ny, s.nx), np.uint8)
    def fill(s, m, P): cv2.fillPoly(m, [np.round(np.array([[(x - s.x0) / C - .5, (y - s.y0) / C - .5] for x, y in P]) * 16).astype(np.int32)], 1, shift=4)
    def free(s, r):
        k = int(round(r / C)); return ((s.ground > 0) & (cv2.dilate(((s.block > 0) | (s.ground == 0)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))) == 0)).astype(np.uint8)
    def cell(s, x, y): return min(s.ny - 1, max(0, int((y - s.y0) / C))), min(s.nx - 1, max(0, int((x - s.x0) / C)))
    def pt(s, c): return s.x0 + (c[1] + .5) * C, s.y0 + (c[0] + .5) * C


def flood(F, st):
    D = np.full(F.shape, np.inf); D[st] = 0; h = [(0.0, st)]
    N = [(1, 0, C), (-1, 0, C), (0, 1, C), (0, -1, C)] + [(a, b, C * 2 ** .5) for a in (1, -1) for b in (1, -1)]
    while h:
        d, (i, j) = heapq.heappop(h)
        if d > D[i, j]: continue
        for a, b, c in N:
            u, v = i + a, j + b
            if 0 <= u < F.shape[0] and 0 <= v < F.shape[1] and F[u, v] and d + c < D[u, v] - 1e-9: D[u, v] = d + c; heapq.heappush(h, (d + c, (u, v)))
    return D


def spot(L, F, poly):
    """Standing place: the free point of the room farthest from any obstacle."""
    m = L.Z(); L.fill(m, poly); g = m & F
    if not g.any(): return None
    d = cv2.distanceTransform(F, cv2.DIST_L2, 3) * (g > 0); i, j = np.unravel_index(int(d.argmax()), d.shape); return L.pt((i, j))


def stairs_node(p, st):
    """Worlds stairs are straight flights between two levels. A half-turn stair is split at its landing, which becomes
    a level of its own; the explorer walks it, and its one-hop guided route needs a multi-hop planner (request to L07)."""
    return [{"name": f["id"], "bottom": G(*f["from"], f["z0_m"]), "top": G(*f["to"], f["z1_m"]), "width": f["width_m"], "risers": f["risers"], "riser": f["riser_m"], "going": f["going_m"], "rect": rectg((min(q[0] for q in f["outline"]), min(q[1] for q in f["outline"]), max(q[0] for q in f["outline"]), max(q[1] for q in f["outline"])))} for f in st["flights"]]


GAP = 1.25   # Worlds plans on a 0.25 m grid with a 0.38 m body, so a collision gap under 0.76 + 0.25 m can be missed


def wall_boxes(W, doors, game):
    col = []
    for w in W:                                                                                          # walls with door gaps
        L = math.dist(w["a"], w["b"])
        if L < .02: continue
        u = ((w["b"][0] - w["a"][0]) / L, (w["b"][1] - w["a"][1]) / L); cuts = []
        for o in doors:
            if o["level"] != w["level"]: continue
            dx, dy = o["at_xy"][0] - w["a"][0], o["at_xy"][1] - w["a"][1]; t = dx * u[0] + dy * u[1]
            if abs(dx * u[1] - dy * u[0]) < .08 and -o["width_m"] / 2 < t < L + o["width_m"] / 2: slant = min(abs(u[0]), abs(u[1])) > .02; g = (max(o["width_m"], GAP + (.25 if slant else 0)) if game else o["width_m"]) / 2; cuts.append((t - g, t + g, o["z1_m"]))
        cuts.sort(); x = 0.0; at = lambda t: (w["a"][0] + u[0] * t, w["a"][1] + u[1] * t)
        for a, b, h in cuts:
            if a > x + .02: col += boxes_for_segment(at(x), at(a), w["thickness_m"], w["z0_m"], w["z1_m"], "wall")
            if h < w["z1_m"] - .05: col += boxes_for_segment(at(max(0, a)), at(min(L, b)), w["thickness_m"], h, w["z1_m"], "lintel")
            x = max(x, b)
        if x < L - .02: col += boxes_for_segment(at(x), at(L), w["thickness_m"], w["z0_m"], w["z1_m"], "guard" if w["type"] == "guard" else "wall")
    return col


def build(p):
    env = p["envelope"]; ftf = env["floor_to_floor_m"]; rooms = {r["id"]: r for r in p["rooms"]}; W = p["walls"]; obs = []; doors = [o for o in p["openings"] if o["type"] == "door"]; col = wall_boxes(W, doors, False)
    for it in p["furniture_items"]:
        P = item_poly(it)
        if not P or it["kind"] in ("rug", "shower") or it["z1_m"] - it["z0_m"] < .25: continue
        z0, z1 = it["z0_m"], it["z1_m"]
        if it["z0_m"] < rooms[it["room"]]["ffl_z_m"] - .1: z0, z1 = rooms[it["room"]]["ffl_z_m"], rooms[it["room"]]["ffl_z_m"] + .3   # pools and plunges: kept out of the walk
        if len(P) != 16 and not all(abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6 for a, b in zip(P, P[1:] + P[:1])):      # turned furniture: small boxes, not one big one
            bx = [min(q[k] for q in P) for k in (0, 1)] + [max(q[k] for q in P) for k in (0, 1)]; g = .15
            for i in range(math.ceil((bx[2] - bx[0]) / g)):
                for j in range(math.ceil((bx[3] - bx[1]) / g)):
                    c = (bx[0] + (i + .5) * g, bx[1] + (j + .5) * g)
                    if cv2.pointPolygonTest(np.array(P, np.float32), c, False) >= 0: obs.append({"min": [round(c[0] - g / 2, 3), round(z0, 3), round(-c[1] - g / 2, 3)], "max": [round(c[0] + g / 2, 3), round(z1, 3), round(-c[1] + g / 2, 3)], "kind": it["kind"]})
            continue
        obs.append({"min": [round(min(q[0] for q in P), 3), round(z0, 3), round(-max(q[1] for q in P), 3)], "max": [round(max(q[0] for q in P), 3), round(z1, 3), round(-min(q[1] for q in P), 3)], "kind": it["kind"]})
    levels = [{"index": f["level"], "y": f["ffl_z_m"], "name": "ground floor" if f["level"] == 0 else "upper floor", **({"floors": [rectg(rect_in(r["poly_m"])) for r in f["rooms"] if r["kind"] not in ("void", "stair") or f["level"] == 0]} if f["level"] else {})} for f in p["floors"]]
    stairs = []; half = []
    for st in p["stairs"]:
        fl = stairs_node(p, st)
        if len(fl) == 1: fl[0].update({"from": st["levels"][0], "to": st["levels"][1]}); stairs += fl
        else:
            mid = len(levels); la = st["landings"][0]; r = (min(q[0] for q in la["outline"]), min(q[1] for q in la["outline"]), max(q[0] for q in la["outline"]), max(q[1] for q in la["outline"])); levels.append({"index": mid, "y": la["z_m"], "name": "stair landing", "floors": [lap(rectg(r)), lap(fl[1]["rect"])]}); fl[0].update({"from": st["levels"][0], "to": mid}); fl[1].update({"from": mid, "to": st["levels"][1]}); stairs += fl; half.append(st["room"])
        # upper floor around the stair head: the landing strip at the top
        top = [q for f in p["floors"] if f["level"] == st["levels"][1] for q in f["rooms"] if q["kind"] == "stair"]
        for q in top:
            R = rect_in(q["poly_m"]); F2 = st["flights"][-1]; a, b = F2["from"], F2["to"]; ax = abs(a[0] - b[0]) > abs(a[1] - b[1])
            strip = ((b[0], R[1], R[2], R[3]) if b[0] > a[0] else (R[0], R[1], b[0], R[3])) if ax else ((R[0], b[1], R[2], R[3]) if b[1] > a[1] else (R[0], R[1], R[2], b[1]))
            if min(strip[2] - strip[0], strip[3] - strip[1]) > .3 and R[0] - .1 <= b[0] <= R[2] + .1 and R[1] - .1 <= b[1] <= R[3] + .1: levels[st["levels"][1]]["floors"].append(lap(rectg(strip)))
    main_d = next((t["door"] for t in p["transitions"] if t["main"] and t["level"] == 0), None) or next((t["door"] for t in p["transitions"] if t["level"] == 0), None); ent = next((o for o in doors if o["id"] == main_d), None) or doors[0]
    wd = []
    for o in sorted(doors, key=lambda o: (o["id"] != ent["id"], o["id"])):
        ext = str(o["between"][1]).startswith("ext:"); n = o["normal"]
        wd.append({"name": o["id"], "position": G(*o["at_xy"], o["z0_m"]), "normal": [n[0], -n[1]], "width": o["width_m"], "height": round(o["z1_m"] - o["z0_m"], 3), "interaction": "enter" if o["id"] == ent["id"] else "outside" if ext else "pass", "level": o["level"], "leaf": o.get("leaf") or "hinged"})
    xs = [v for f in p["floors"] for r in f["rooms"] for v in r["poly_m"]]; site = (min(v[0] for v in xs) - 10, min(v[1] for v in xs) - 10, max(v[0] for v in xs) + 10, max(v[1] for v in xs) + 10)
    n, a = ent["normal"], ent["at_xy"]; ix = {"markers": {"entry": G(a[0] + n[0] * 4, a[1] + n[1] * 4), "exit": G(a[0] + n[0] * 2, a[1] + n[1] * 2), "insideSpawn": G(a[0] - n[0] * 1.0, a[1] - n[1] * 1.0)}, "doors": wd, "colliders": col, "obstacles": obs, "levels": levels, "stairs": stairs, "rooms": [], "raised": [], "site": rectg(site)}
    # rooms, standing spots, accessible routes (measured on the true door widths; the game gap is applied at the end)
    LV = {f["level"]: Level(p, f["level"], ix) for f in p["floors"]}; names = {}; specs = []; free35 = {l: v.free(.40) for l, v in LV.items()}; acc = free35
    for l, v in LV.items():                                       # at a door the numeric clear width decides, not the grid
        near = v.Z(); [cv2.circle(near, v.cell(*o["at_xy"])[::-1], int(.6 / C), 1, -1) for o in doors if o["level"] == l and o["width_m"] >= .815]; free35[l] |= v.free(.35) & near
    L0 = LV[0]; start = L0.cell(a[0] + n[0] * 1.2, a[1] + n[1] * 1.2); D = flood(acc[0], start) if ent["level"] == 0 and acc[0][start] else None; W0 = D
    an = {}
    for e in p["education_anchors"]: an.setdefault(e["room"], []).append(e["topic"])
    wins = [o for o in p["openings"] if o["type"] in ("window", "roof-window")]; routes = []
    for f in p["floors"]:
        for r in f["rooms"]:
            if r["kind"] == "void": continue
            q = rooms[r["id"]]; l = f["level"]; F = free35[l]; m = LV[l].Z(); LV[l].fill(m, r["poly_m"]); reach = None
            if l == 0 and W0 is not None: F = (F & np.isfinite(W0)).astype(np.uint8)
            if r["kind"] == "stair":                              # stand on the landing, not on the flight
                F = F.copy()
                for st in p["stairs"]:
                    if l in st["levels"]: [cv2.fillPoly(F, [np.round(np.array([[(x - LV[l].x0) / C, (y - LV[l].y0) / C] for x, y in fl["outline"]])).astype(np.int32)], 0) for fl in st["flights"] + st["landings"][:1 if len(st["flights"]) > 1 else 0]]
                if l > 0:                                             # upstairs only the strip beside the stair head is floor
                    k = LV[l].Z()
                    for R in levels[l].get("floors", []):
                        if R["x1"] - R["x0"] > .9 and R["z1"] - R["z0"] > .9: LV[l].fill(k, [[R["x0"] + .4, -R["z1"] + .4], [R["x1"] - .4, -R["z1"] + .4], [R["x1"] - .4, -R["z0"] - .4], [R["x0"] + .4, -R["z0"] - .4]])
                    F &= k
            s = spot(LV[l], F, r["poly_m"]); nm = q["name"][:64]; nm = re.sub(r"[^\w '’&,.()/-]", "", nm); names[nm] = names.get(nm, 0) + 1; nm = nm if names[nm] == 1 else f"{nm} {names[nm]}"; u = use_of(q)
            ix["rooms"].append({"name": nm, "use": u, "level": l, "rect": rectg(rect_in(r["poly_m"])), "spot": G(*s, f["ffl_z_m"]) if s else None, "id": r["id"]})
            if l == 0 and D is not None:
                d = D[(m > 0) & np.isfinite(D)]; reach = round(float(d.min()) + .5, 1) if d.size else None; routes.append({"room": r["id"], "accessible": bool(d.size), "walk_m": reach})
            ac = q["area_m2"]; dw = [o for o in doors if r["id"] in o["between"] and o["level"] == l]; gl = sum(o["width_m"] * (o["z1_m"] - o["z0_m"]) for o in wins if _in_room(o, r["poly_m"], l))
            turn = cv2.distanceTransform((LV[l].block == 0).astype(np.uint8) & (m), cv2.DIST_L2, 5).max() * C * 2
            specs.append({"id": r["id"], "name": q["name"], "level": l, "use": u, "function": FUNCTION.get(u, {"bath": "wash", "service": "store and run the building", "stair": "change level"}.get(u, "general room")), "verbs": ["enter", "observe"] + (["tour"] if u not in ("service", "bath", "stair") else []), "area_m2": round(ac, 1), "ceiling_z_m": q["ceiling_z_m"],
                          "doors": [{"id": o["id"], "clear_width_m": o["width_m"], "to": o["between"][1] if o["between"][0] == r["id"] else o["between"][0], "leaf": o.get("leaf")} for o in dw], "min_door_clear_m": min((o["width_m"] for o in dw), default=None),
                          "daylight": {"window_m2": round(gl, 2), "window_to_floor": round(gl / ac, 3) if ac else None}, "largest_clear_circle_m": round(float(turn), 2), "turning_1_525m": bool(turn >= 1.5), "accessible_route_m": reach, "topics": sorted(set(an.get(r["id"], []))), "standing_point_m": [round(s[0], 2), round(s[1], 2), f["ffl_z_m"]] if s else None})
    entry = [{"door": t["door"], "main": t["door"] == ent["id"], "level": t["level"], "name": t["name"], "approach_m": t["sequence"][0]["at_m"], "landing_m": t["sequence"][1]["at_m"], "threshold_m": t["sequence"][2]["at_m"], "arrives_in": t["sequence"][3]["room"], "ramp": t.get("ramp")} for t in p["transitions"]]
    outdoor = [{"id": s["id"], "name": s["name"]} for s in specs if s["use"] in ("court", "terrace")] + [{"id": f["id"], "name": f["kind"]} for f in p["landscape_features"] if f["kind"] in ("court", "pool", "rill")]
    ix["colliders"] = wall_boxes(W, doors, True)
    return {"schema": "bm-arch-interaction/1", "revision": "L61", "type_id": p["identity"]["type_id"], "model_id": p["identity"]["model_id"], "instances": p["identity"]["instances"], "alternative": p["identity"]["alternative"], "status": "concept; practice content only, no XP, reward or placement",
            "worlds_interaction": ix, "entries": entry, "rooms": specs, "outdoor_rooms": outdoor, "stairs": [{"room": s["room"], "form": s["form"], "risers": s["risers"], "riser_m": s["riser_m"], "going_m": s["going_m"], "headroom_min_m": s["headroom_min_m"], "guard_m": s["guard_m"]} for s in p["stairs"]],
            "accessible_circulation": {"rule": "from the main door on the entry level with furniture in place: a 0.85 m clear corridor on a 0.05 m grid (grid tolerance on the 0.915 m design width), and every door on the way checked for 0.815 m clear or more", "routes": routes, "doors_under_0_815": [o["id"] for o in doors if o["width_m"] < .815], "not_reached": [r["room"] for r in routes if not r["accessible"]], "upper_levels": "stairs only; no lift is drawn" if env["levels"] > 1 and not any(r["kind"] == "lift" for r in p["rooms"]) else "lift drawn" if env["levels"] > 1 else "single level"},
            "contract_notes": [f"doors[].width is the true clear width; wall colliders leave at least {GAP} m at each door so the 0.25 m route grid always finds it"] + (["half-turn stair split at its landing (level index >= storeys); guided tour needs a multi-hop route"] if half else []) + (["non-rectangular rooms use the largest inscribed rectangle for room detection"] if any(len(r["poly_m"]) != 4 for f in p["floors"] for r in f["rooms"]) else []),
            "education": [{"id": e["id"], "topic": e["topic"], "title": TOP[e["topic"]]["title"], "room": e["room"], "at_m": e["at_m"]} for e in p["education_anchors"]]}


def _in_room(o, P, l):
    if o["level"] != l: return False
    n = o.get("normal"); q = o.get("c_xy") or [o["at_xy"][0] - n[0] * .3, o["at_xy"][1] - n[1] * .3]; c = np.array(P, np.float32); return cv2.pointPolygonTest(c, (float(q[0]), float(q[1])), False) >= 0


def main():
    rows = []
    for r in IDX["rows"]:
        f = HERE / r["production"]; d = build(json.loads(f.read_text())); out = f.with_name("interaction-l61.json"); out.write_text(json.dumps(d, separators=(",", ":"))); ac = d["accessible_circulation"]
        rows.append({"narrow_doors": ac["doors_under_0_815"], "type": r["type"], "type_id": d["type_id"], "interaction": str(out.relative_to(HERE)), "rooms": len(d["rooms"]), "doors": len(d["worlds_interaction"]["doors"]), "stairs": len(d["stairs"]), "topics": sorted({e["topic"] for e in d["education"]}), "accessible_not_reached": ac["not_reached"], "no_spot": [x["name"] for x in d["worlds_interaction"]["rooms"] if not x["spot"]], "upper": ac["upper_levels"]})
    (HERE / "interaction-index-l61.json").write_text(json.dumps({"schema": "bm-arch-interaction-index/1", "revision": "L61", "types": len(rows), "rows": rows}, indent=1)); return rows


if __name__ == "__main__":
    for r in main(): print(r["type"], r["rooms"], "rooms", "| not accessible:", r["accessible_not_reached"], "| no spot:", r["no_spot"], "| narrow:", r["narrow_doors"])
