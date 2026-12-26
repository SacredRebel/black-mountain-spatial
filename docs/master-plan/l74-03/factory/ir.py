"""One building description (IR) from every drawing schema in this repository. No coordinates are invented here:
walls, openings, rooms, roofs, stairs and drawn furniture are the drawings' own numbers.

  l60(path)      production-l60.json: 38 programme types and nine founding estates (schema bm-arch-production/1)
  l63(module)    the sixty L63 concepts, from their own parametric source
Frame: metres, X right, Y back (front = -Y), Z up, 0 = finished floor. Export adds the 0.30 m plinth of the asset canon.
"""
import hashlib, json, math, re, sys
from pathlib import Path
import numpy as np

MP = Path(__file__).resolve().parents[2]
FAMILY_L60 = {"b-pods": "village", "c-retreat": "wellness-resort", "e-retreat": "wellness-resort", "d-healing": "healing", "healing": "healing", "f-majestic": "majestic-studios",
              "h-market-farm": "agriculture", "i-farmworker-homes": "residential", "j-partner": "village", "k-accessory-energy": "infrastructure", "k-energy-hub": "infrastructure",
              "l-arrival": "village", "l-farm-stand": "village", "l-trailhead": "village", "m-chalets": "residential", "meditation": "sanctuary", "council": "village",
              "n-equestrian": "agriculture", "n-private-stable": "agriculture", "o-water": "recreation", "p-gardens": "botanical", "q-research": "education", "r-trails-and-stations": "recreation"}
FAMILY_L63 = {"sacred_residence": "sacred-residence", "luxury_estate": "luxury-estate", "eco_village": "village", "sanctuary": "sanctuary", "wellness": "wellness-resort",
              "community": "education-community", "agriculture": "agriculture", "landscape_pavilion": "botanical"}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def surface(text, exterior=True):
    """Drawing wording -> library material."""
    t = text.lower()
    for k, m in (("rammed", "rammed_earth"), ("polycarb", "polycarbonate"), ("limestone", "limestone"), ("sandstone", "fieldstone"), ("dry-stone", "fieldstone"), ("stone base", "fieldstone"),
                 ("slate", "roof_slate"), ("cedar", "cedar"), ("concrete", "concrete"), ("steel", "painted_steel"), ("hoop", "painted_steel"), ("glulam", "timber"), ("oak", "timber"),
                 ("clay plaster", "earth_plaster" if exterior else "plaster"), ("timber", "cedar"), ("glass", "glass")):
        if k in t: return m
    return "plaster"

def roof_surface(text):
    t = text.lower()
    for k, m in (("polycarb", "polycarbonate"), ("hoop", "polycarbonate"), ("bronze", "bronze"), ("dark", "roof_metal_dark"), ("slate", "roof_slate"), ("terracotta", "roof_terracotta"), ("sedum", "roof_sod"), ("green", "roof_sod"), ("copper", "copper")):
        if k in t: return m
    return "roof_metal"

def area(P): return .5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
def ccw(P): P = [tuple(map(float, p[:2])) for p in P]; return P if area(P) > 0 else P[::-1]
def inside(pt, P):
    c = False; n = len(P)
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
        if (y0 > pt[1]) != (y1 > pt[1]) and pt[0] < (x1 - x0) * (pt[1] - y0) / (y1 - y0) + x0: c = not c
    return c

def floor_mat(kind, use, base="oak_floor"):
    u = use.lower()
    if kind == "wet" or re.search(r"bath|wc|shower|laund|wash|pool|steam|spa|plunge|therm", u): return "travertine"
    if re.search(r"plant|store|mech|garage|workshop|barn|stall|arena|stage|loading|pack|wash|tool|cold|grow|hay|feed|dock|boat", u): return "concrete"
    if re.search(r"entry|foyer|kitchen|gallery|corridor|court|porch|lobby|reception|terrace|mud", u): return "travertine"
    return base

def _merge_walls(W):
    """Joins collinear pieces of one wall so that an opening never straddles a drawing joint."""
    W = [dict(w) for w in W]; again = True
    while again:
        again = False
        for i, u in enumerate(W):
            for j, v in enumerate(W):
                if j <= i or (u["level"], u["ext"], u["t"], u["m_out"]) != (v["level"], v["ext"], v["t"], v["m_out"]) or abs(u["z1"] - v["z1"]) > .02 or abs(u["z0"] - v["z0"]) > .02: continue
                if set(u["rooms"]) != set(v["rooms"]): continue
                for A in (0, 1):
                    for B in (0, 1):
                        p, q = (u["a"], u["b"])[A], (v["a"], v["b"])[B]
                        if math.dist(p, q) > .02: continue
                        o, r = (u["b"], u["a"])[A], (v["b"], v["a"])[B]
                        d1, d2 = np.subtract(p, o), np.subtract(r, q); n = np.linalg.norm(d1) * np.linalg.norm(d2)
                        if n > 0 and d1 @ d2 / n > .99999:
                            W[i] = {**u, "a": tuple(o), "b": tuple(r)}; del W[j]; again = True; break
                    if again: break
                if again: break
            if again: break
    return W

def clear_doors(walls):
    """Where a drawing schedules a window across a doorway the door keeps its width and the window gives way."""
    note = []; hit = lambda p, q: p["s0"] < q["s1"] + .06 and q["s0"] < p["s1"] + .06 and p["z0"] < q["z1"] - .01 and q["z0"] < p["z1"] - .01
    for w in walls:
        D = [o for o in w["ops"] if o["type"] == "door"]; keep = []
        for o in w["ops"]:
            if o["type"] == "window":
                a0, b0 = o["s0"], o["s1"]; seg = [(a0, b0)]
                for d in D:
                    if hit(o, d): seg = [x for a, b in seg for x in ((a, min(b, d["s0"] - .08)), (max(a, d["s1"] + .08), b)) if x[1] - x[0] > .02]
                L = max(seg, key=lambda x: x[1] - x[0], default=(0, 0))
                if L[1] - L[0] < min(.35, b0 - a0 - .02): note.append(dict(window=o["id"], action="omitted: the doorway takes its place")); continue
                if L != (a0, b0): note.append(dict(window=o["id"], action=f"narrowed from {b0 - a0:.2f} to {L[1] - L[0]:.2f} m beside the doorway")); o["s0"], o["s1"] = L
            keep.append(o)
        keep.sort(key=lambda o: o["s0"])
        for p, q in zip(keep, keep[1:]):
            if hit(p, q): m = (min(p["s1"], q["s1"]) + max(p["s0"], q["s0"])) / 2; p["s1"], q["s0"] = min(p["s1"], m - .03), max(q["s0"], m + .03)
        w["ops"] = keep
    return note

def _wells(stairs):
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    out = []
    for st in stairs:
        if "run" in st: r = st["run"]; out.append((LineString([r["a"], r["b"]]).buffer(r["w"] / 2, cap_style=2), r["z0"], r["z1"]))
        else: out.append((unary_union([Polygon(f["outline"]) for f in st["flights"] + [l for l in st["landings"] if l["z_m"] < max(f["z1_m"] for f in st["flights"]) - .1]]), min(f["z0_m"] for f in st["flights"]), max(f["z1_m"] for f in st["flights"])))
    return out

def repair_doors(q):
    """Generic, recorded corrections. Nothing is redesigned: a door only slides along its own wall, or, where a source put
    the front door on the court side of a closed ring, moves to the outer wall of the same room."""
    from shapely.geometry import Polygon, box
    from shapely.affinity import affine_transform
    fix = q.setdefault("corrections", []); W = q["walls"]; RP = {r["id"]: Polygon(r["poly"]).buffer(0) for r in q["rooms"]}; K = {r["id"]: r["kind"] for r in q["rooms"]}
    for w in W: w["len"] = math.dist(w["a"], w["b"])
    for w in W:      # one doorway drawn twice
        D = [o for o in w["ops"] if o["type"] == "door"]
        for i, p in enumerate(D):
            for o in D[i + 1:]:
                if set(p["between"]) == set(o["between"]) and p in w["ops"] and o in w["ops"] and o["s0"] < p["s1"] + .1 and p["s0"] < o["s1"] + .1: p["s0"], p["s1"] = min(p["s0"], o["s0"]), max(p["s1"], o["s1"]); p["main"] |= o["main"]; w["ops"].remove(o); fix.append(dict(door=o["id"], action=f"merged with {p['id']}: the same doorway drawn twice"))
    def zone(w, s0, s1, d=.95):
        a = w["a"]; ux, uy = (w["b"][0] - a[0]) / w["len"], (w["b"][1] - a[1]) / w["len"]; return affine_transform(box(s0 + .06, -d, s1 - .06, d), [ux, -uy, uy, ux, a[0], a[1]])
    def free(w, s0, s1, me): return s0 > .16 and s1 < w["len"] - .16 and not any(o is not me and o["type"] == "door" and o["s0"] < s1 + .12 and s0 < o["s1"] + .12 for o in w["ops"])
    for w in W:      # a front door that opens into a closed court
        for o in list(w["ops"]):
            if o["type"] == "door" and any(str(x).startswith("ext") for x in o["between"]) and any(K.get(x) in ("court", "walled") for x in w["rooms"]):
                me = next((x for x in o["between"] if x in RP), None); wd = max(o["s1"] - o["s0"], 1.0); best = None
                for v in W:
                    if v is w or not v["ext"] or v["level"] != w["level"] or me not in v["rooms"] or any(K.get(x) in ("court", "walled") for x in v["rooms"]) or v["len"] < wd + .4: continue
                    for k in range(1, 20):
                        c = v["len"] * k / 20
                        if free(v, c - wd / 2, c + wd / 2, o):
                            sc = (-v["len"], abs(k - 10))
                            if best is None or sc < best[0]: best = (sc, v, c)
                if best:
                    _, v, c = best; w["ops"].remove(o); o["s0"], o["s1"], o["z0"] = c - wd / 2, c + wd / 2, v["z0"]; o["z1"] = min(max(o["z1"], v["z0"] + 2.1), v["z1"] - .06); v["ops"].append(o); fix.append(dict(door=o["id"], action=f"front door of {me} moved from the court side to its outer wall; the source left the ring without a way in"))
    def arrival(w):      # where the nearest stair starts (lower floor) or lands (upper floor)
        P = [(math.dist(p, ((w["a"][0] + w["b"][0]) / 2, (w["a"][1] + w["b"][1]) / 2)), p) for st in q["stairs"] for fs in [st.get("flights") or [dict(**{"from": st["run"]["a"], "to": st["run"]["b"]}, z0_m=st["run"]["z0"], z1_m=st["run"]["z1"])]] for p, z in ((fs[0]["from"], fs[0]["z0_m"]), (fs[-1]["to"], fs[-1]["z1_m"])) if abs(z - w["z0"]) < .4]
        return min(P)[1] if P else None
    for st in q["stairs"]:      # the half landing was drawn towards the doors: turn the stair end for end in its own room
        if len(st.get("flights", [])) != 2 or st.get("room") not in RP: continue
        f = st["flights"][0]; L = math.dist(f["from"], f["to"]); u = ((f["to"][0] - f["from"][0]) / L, (f["to"][1] - f["from"][1]) / L); al = lambda p: p[0] * u[0] + p[1] * u[1]; r = [al(p) for p in RP[st["room"]].exterior.coords]; c2 = min(r) + max(r)
        up = {x["id"] for x in q["rooms"] if x["kind"] == "stair" and RP[x["id"]].intersection(RP[st["room"]]).area > .8 * RP[x["id"]].area}
        dd = [al((w["a"][0] + (w["b"][0] - w["a"][0]) * (o["s0"] + o["s1"]) / 2 / w["len"], w["a"][1] + (w["b"][1] - w["a"][1]) * (o["s0"] + o["s1"]) / 2 / w["len"])) for w in W for o in w["ops"] if o["type"] == "door" and up & set(o["between"])]
        end = max(al(p) for x in st["landings"] for p in x["outline"])
        if dd and min(dd) > end + .3:
            mv = lambda p: [p[0] + u[0] * (c2 - 2 * al(p)), p[1] + u[1] * (c2 - 2 * al(p))]
            for x in st["flights"] + st["landings"]:
                x["outline"] = [mv(p) for p in x["outline"]]
                if "from" in x: x["from"], x["to"] = mv(x["from"]), mv(x["to"])
            fix.append(dict(stair=st["room"], action="stair turned end for end within its own room: as drawn, its half landing stood between the doors and the first tread"))
    for st in q["stairs"]:      # too little floor in front of the first tread: the stair moves back within its own room
        if "flights" not in st or st.get("room") not in RP: continue
        f = st["flights"][0]; L = math.dist(f["from"], f["to"]); u = ((f["to"][0] - f["from"][0]) / L, (f["to"][1] - f["from"][1]) / L); R = RP[st["room"]]; al = lambda p: p[0] * u[0] + p[1] * u[1]; r = [al(p) for p in R.exterior.coords]; pts = [p for x in st["flights"] + st["landings"] for p in x["outline"]]; strip = min(al(p) for p in pts) - min(r); room = max(r) - max(al(p) for p in pts) - .10; near = [w for w in W for o in w["ops"] if o["type"] == "door" and st["room"] in o["between"] and any(zone(w, o["s0"], o["s1"], .7).intersection(g).area > .06 for g, *_ in _wells([st]))]
        d = min(room, 1.12 - strip)
        if near and strip < 1.1 and d > .05:
            mv = lambda p: [p[0] + u[0] * d, p[1] + u[1] * d]
            for x in st["flights"] + st["landings"]:
                x["outline"] = [mv(p) for p in x["outline"]]
                if "from" in x: x["from"], x["to"] = mv(x["from"]), mv(x["to"])
            fix.append(dict(stair=st["room"], action=f"stair moved {d:.2f} m within its own room so that its doors open onto a floor"))
    for st in q["stairs"]:      # a straight flight that lands against a wall: slide it back along its own line
        if "run" not in st: continue
        from shapely.geometry import LineString, Point
        r = st["run"]; L = math.dist(r["a"], r["b"]); u = ((r["b"][0] - r["a"][0]) / L, (r["b"][1] - r["a"][1]) / L); up = [RP[x["id"]] for x in q["rooms"] if abs(x["z"] - r["z1"]) < .3 and RP[x["id"]].distance(Point(r["b"])) < .3]; lo = [RP[x["id"]] for x in q["rooms"] if abs(x["z"] - r["z0"]) < .3 and RP[x["id"]].distance(Point(r["a"])) < .3]
        if not up or not lo: continue
        hd = LineString([r["b"], (r["b"][0] + u[0] * 3, r["b"][1] + u[1] * 3)]).intersection(up[0]).length; tl = LineString([r["a"], (r["a"][0] - u[0] * 4, r["a"][1] - u[1] * 4)]).intersection(lo[0]).length; d = min(1.25 - hd, tl - 1.15)
        if hd < .9 and d > .3:
            for e in ("a", "b"): r[e] = (r[e][0] - u[0] * d, r[e][1] - u[1] * d)
            fix.append(dict(stair="run", action=f"stair slid back {d:.2f} m along its own line: as drawn its last tread met the outer wall"))
    for w in W:      # a door over a stairwell
        for o in w["ops"]:
            if o["type"] != "door": continue
            wells = [g for g, z0, z1 in _wells(q["stairs"]) if z0 - .4 < w["z0"] < z1 + .4]; tops = [Polygon(l["outline"]) for st in q["stairs"] for l in st.get("landings", []) if abs(l["z_m"] - w["z0"]) > 1.] if w["level"] == 0 else []; wells += tops
            if not wells or not any(zone(w, o["s0"], o["s1"], .7).intersection(g).area > .06 for g in wells): continue
            end = arrival(w); goal = (lambda c: math.dist((w["a"][0] + (w["b"][0] - w["a"][0]) * c / w["len"], w["a"][1] + (w["b"][1] - w["a"][1]) * c / w["len"]), end)) if end else (lambda c: abs(c - mid)); wd = o["s1"] - o["s0"]; mid = (o["s0"] + o["s1"]) / 2; best = None; side = [RP[x] for x in o["between"] if x in RP]
            for ww in (wd, 1.0, .92, .86, .82):
                if ww > wd + .001: continue
                for k in range(int(w["len"] / .04) + 1):
                    c = k * .04 + (w["len"] % .04) / 2; z = zone(w, c - ww / 2, c + ww / 2, .7)
                    if free(w, c - ww / 2, c + ww / 2, o) and not any(z.intersection(g).area > .01 for g in wells) and all(z.intersection(p).area > .3 * z.area for p in side) and (best is None or goal(c) + .6 * (wd - ww) < goal(best[0]) + .6 * (wd - best[1]) - 1e-6): best = (c, ww)
            if best: c, ww = best; fix.append(dict(door=o["id"], action=f"moved {abs(c - mid):.2f} m along its wall to clear the stair flight" + (f", width {wd:.2f} to {ww:.2f} m" if ww < wd - .01 else ""))); o["s0"], o["s1"] = c - ww / 2, c + ww / 2
            else: fix.append(dict(door=o["id"], action="opens over a stair flight and has no clear place on its wall: needs a plan decision", open=True))
    fix += _heads(q); q["overlaps"] = q.get("overlaps", []) + clear_doors(W)
    if fix and q["furniture"]:      # drawn furniture gives way to a corrected door or stair
        moved = {f["door"] for f in fix if "door" in f}; LV = {r["id"]: r["level"] for r in q["rooms"]}; Z = [(w["level"], zone(w, o["s0"], o["s1"], .8)) for w in W for o in w["ops"] if o["id"] in moved and o["type"] == "door"]; ST = [g for st, (g, *_) in zip(q["stairs"], _wells(q["stairs"]))] if any("stair" in f for f in fix) else []; keep = []
        for i in q["furniture"]:
            p = box(*i["bbox"]) if "bbox" in i else None; l = LV.get(i["room"])
            if p is not None and i["kind"] != "rug" and (any(l == zl and p.intersection(z).area > .02 for zl, z in Z) or any(p.intersection(g).area > .02 and K.get(i["room"]) == "stair" for g in ST)): fix.append(dict(furniture=i["id"], action=f"drawn {i['kind']} left out: it stood in the corrected doorway")); continue
            keep.append(i)
        q["furniture"] = keep
    return q

def _heads(q):
    """Attic walls are drawn to the eaves but stand up to the roof: their doors get the drawn head back, as far as the roof allows."""
    from shapely.geometry import Point, Polygon
    F = [(Polygon([p[:2] for p in f]), np.array(f, float)) for r in q["roofs"] for f in r.get("faces", [])]; done = []
    def roof(x, y):
        Z = []
        for g, p in F:
            if g.is_valid and g.buffer(.01).covers(Point(x, y)):
                n = np.cross(p[1] - p[0], p[2] - p[0])
                if abs(n[2]) > 1e-6: Z.append(p[0][2] - (n[0] * (x - p[0][0]) + n[1] * (y - p[0][1])) / n[2])
        return min(Z, default=None)
    for w in q["walls"]:
        for o in w["ops"]:
            if o["type"] != "door" or o.get("head", 0) < o["z1"] + .3: continue
            e = [roof(*(np.array(w["a"]) + (np.array(w["b"]) - w["a"]) * s / w["len"])) for s in (o["s0"], o["s1"])]
            if None in e: continue
            z = min(o["head"], min(e) - .1)
            if z > o["z1"]: o["z1"] = float(z)
            if z - o["z0"] < 1.9: done.append(dict(door=o["id"], action=f"only {z - o['z0']:.2f} m high under the roof slope as drawn: needs a plan decision", open=True))
    return done

def _infill(roof, walls):
    """Bands between roof tiers, monitor ends and sawtooth glazing, from the L60 generator's own roof code; the saved drawing keeps only the roof planes.
    Faces that stand on a drawn outer wall are left out: that wall already rises to the roof."""
    if roof.get("type") != "assembly": return [], []
    from shapely.geometry import LineString, Point
    sys.path.insert(0, str(MP / "l60")); import roofs_l60 as RL; W = [LineString([w["a"], w["b"]]) for w in walls if w["ext"]]; ends, glass = [], []
    for it in roof["items"]:
        for f in RL.roof_faces({"roof": {"type": "assembly", "items": [it]}}):
            if f["kind"] == "roof" or it["type"] == "oculus": continue
            p = [tuple(map(float, v)) for v in f["pts3"]]; xy = np.array([v[:2] for v in p]); m = Point((xy.min(0) + xy.max(0)) / 2)
            if f["kind"] == "wall" and it.get("fascia_from") is None and any(w.distance(m) < .3 for w in W): continue
            (glass if f["kind"] == "glass" else ends).append(p)
    return ends, glass

def l60(path, aid=None, name=None):
    path = Path(path); d = json.loads(path.read_text()); rid = d["id"]; estate = "/estates/" in str(path)
    pk = path.parts[-3]; ty = path.parts[-2]
    if estate: aid, fam = aid or "estate-" + pk, "signature-estate"; name = name or pk.replace("-", " ").title()
    else: aid, fam = aid or f"drawn-{pk}-{ty}", FAMILY_L60[pk]
    roofm = roof_surface(d["materials"]["roof"]); FL = d["floors"]; rooms, R = [], {}
    meta = {r["id"]: r for r in d["rooms"]}; agri = d["envelope"]["roof"]["type"] in ("vault", "dome") or fam in ("agriculture",) or "stage-b" in aid or "boathouse" in aid
    for f in FL:
        for r in f["rooms"]:
            m = meta.get(r["id"], {}); use = m.get("use") or m.get("name") or r["id"]
            q = dict(id=r["id"], name=m.get("name", r["id"]), poly=ccw(r["poly_m"]), level=f["level"], z=f["ffl_z_m"], ceil=f["ceiling_z_m"], kind=r["kind"], use=use, floor=floor_mat(r["kind"], use),
                     area=abs(area(r["poly_m"])), solid=r.get("is_floor", True) and r["kind"] != "void", ceiling=not agri and r["kind"] not in ("void", "open"), enclosed=r["kind"] != "open")
            rooms.append(q); R[r["id"]] = q
    walls = []
    for w in d["walls"]:
        a, b = tuple(w["a"]), tuple(w["b"])
        if math.dist(a, b) < .02: continue
        ext = w["type"] == "exterior"; rr = [x for x in w["rooms"] if x in R]
        nx = np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.dist(a, b); mid = (np.array(a) + b) / 2
        left = any(inside(mid + nx * (w["thickness_m"] / 2 + .05), R[x]["poly"]) for x in rr)
        if ext and not left: a, b = b, a      # the room lies on the left of an outer wall
        walls.append(dict(a=a, b=b, z0=w["z0_m"], z1=w["z1_m"], t=w["thickness_m"], ext=ext, guard=w["type"] == "guard", level=w["level"], rooms=rr,
                          m_out=surface(w["material"], ext) if ext else "plaster", m_in="plaster" if surface(w["material"], ext) not in ("polycarbonate", "painted_steel", "concrete") or not ext else surface(w["material"], ext), ops=[]))
    walls = _merge_walls(walls); lost = []; sky = []; ents = {e["door"]: e for e in d["entrances"]}; furniture = []
    for o in d["openings"]:
        if o["type"] == "skylight": sky.append(dict(id=o["id"], c=o["c_xy"], size=o["size_m"], z=o["z_m"], room=o["room"])); continue
        p, n = np.array(o["at_xy"]), np.array(o["normal"]); best = None
        for w in walls:
            if w["level"] != o["level"]: continue
            a, b = np.array(w["a"]), np.array(w["b"]); L = np.linalg.norm(b - a); u = (b - a) / L; s = (p - a) @ u; off = abs((p - a) @ np.array([-u[1], u[0]]))
            if off < .12 and abs(u @ n) < .1 and -.05 < s < L + .05 and (best is None or off < best[0]): best = (off, w, s, L)
        if not best: lost.append(o["id"]); continue
        _, w, s, L = best; hw = min(o["width_m"] / 2, L / 2 - .02); s = min(max(s, hw + .02), L - hw - .02)
        rec = dict(id=o["id"], type=o["type"], s0=s - hw, s1=s + hw, z0=o["z0_m"], z1=min(o["z1_m"], w["z1"] - .06), head=o["z1_m"], drawn_width=o["width_m"])
        if o["type"] == "door":
            bt = o["between"]; e = ents.get(o["id"]); out = [x for x in bt if x not in R]
            rec.update(leaf=o.get("leaf", "hinged"), between=bt, main=bool(e and e["main"]), exterior=bool(out) or w["ext"], canopy=(e or {}).get("canopy"), step_free=True)
        w["ops"].append(rec)
    over = []
    for i in d["furniture_items"]:
        q = dict(id=i["id"], kind=i["kind"], room=i["room"], z0=i["z0_m"], z1=i["z1_m"], level=i["level"], drawn=True)
        if i.get("bbox_m"): q["bbox"] = i["bbox_m"]
        else: q["poly"] = i["poly_m"]
        furniture.append(q)
    pitched = [f for f in d["roof_faces"]]
    roofs = [dict(kind="facets", faces=[[tuple(p) for p in f["pts3"]] for f in pitched], t=.24 if roofm != "polycarbonate" else .03, m=roofm, soffit="cedar" if roofm != "polycarbonate" else "polycarbonate", vault=d["envelope"]["roof"]["type"] in ("vault", "dome"))] if pitched else []
    env = d["envelope"]
    if roofs: e_, g_ = _infill(env["roof"], walls); m_ = next((w["m_out"] for w in walls if w["ext"]), "plaster"); roofs[0].update(ends=e_, end_m=m_, glazing=g_)
    return dict(id=aid, name=name or _title(d, ty), family=fam, drawing_id=rid, type_id=d.get("identity", {}).get("type_id"), lineage="L59/L60 drawings", status="concept design; not surveyed, engineered, approved, permitted or placed",
                source=dict(file=str(path.relative_to(MP.parents[1])), sha256=sha(path)), rooms=rooms, walls=walls, roofs=roofs, skylights=sky, stairs=d["stairs"], furniture=furniture, columns=[], raw=[],
                landscape=d["landscape_features"], agri=agri, lost_openings=lost, overlaps=over, drawn=dict(W=env["W_m"], D=env["D_m"], levels=env["levels"], top=env["top_m"], doors=sum(o["type"] == "door" for o in d["openings"]), windows=sum(o["type"] == "window" for o in d["openings"])))

NAMES = {"b-pods/pod": "Earth Village Pod", "c-retreat/cabin01": "Retreat Cabin (Resort)", "e-retreat/cabin01": "Retreat Cabin (Retreat Center)", "c-retreat/lodge": "Retreat Lodge", "c-retreat/lodge-r1": "Retreat Lodge LG-R1 (en-suite)", "c-retreat/spa": "Resort Spa",
         "council/house": "Council House", "d-healing/kitchen-hall": "Healing Campus Kitchen Hall", "d-healing/pav1": "Healing Pavilion", "e-retreat/hall": "Retreat Hall", "f-majestic/stage-b": "Majestic Studios Stage B", "f-majestic/support": "Majestic Studios Support Building",
         "h-market-farm/barn": "Market Barn", "h-market-farm/gh1": "Market Greenhouse 1", "h-market-farm/gh2": "Market Greenhouse 2", "h-market-farm/gh3": "Market Greenhouse 3", "h-market-farm/shed": "Packing Shed", "healing/cluster": "Healing Cluster",
         "i-farmworker-homes/home1": "Farmworker Home (two bedroom)", "i-farmworker-homes/home3": "Farmworker Home (three bedroom)", "i-farmworker-homes/shared": "Farm Community Shared House", "j-partner/hall": "Partner Hall", "k-accessory-energy/enclosure": "Accessory Energy Enclosure", "k-energy-hub/hub": "Energy Hub",
         "l-arrival/visitor": "Visitor Centre", "l-farm-stand/stand": "Farm Stand", "l-trailhead/restroom": "Trailhead Restroom", "m-chalets/chalet": "Ridge Chalet", "meditation/pavilion": "Meditation Pavilion", "n-equestrian/arena": "Equestrian Arena", "n-private-stable/hay-barn": "Hay Barn",
         "n-private-stable/stable": "Private Stable", "o-water/boathouse": "Boathouse", "p-gardens/gh1": "Garden Greenhouse 1", "p-gardens/gh2": "Garden Greenhouse 2", "p-gardens/pavilion": "Garden Pavilion", "q-research/shed": "Research and Demonstration Shed", "r-trails-and-stations/station": "Trail Station"}
def _title(d, ty): return NAMES.get("/".join(d["id"].split("/")[-2:]), d["id"].split("/")[-1].replace("-", " ").title())

L63_MAT = {"rammed_earth": "rammed_earth", "limestone": "limestone", "lime": "plaster", "cob": "earth_plaster", "oak_floor": "oak_floor", "cedar": "cedar", "glulam": "timber", "terracotta": "roof_terracotta", "travertine": "travertine", "glass": "glass", "bronze": "bronze",
           "zinc": "roof_metal", "copper": "copper", "sedum": "roof_sod", "water": "water", "poolbed": "fieldstone", "meadow": "roof_sod", "gravel": "gravel", "boulder": "fieldstone", "bark": "bark", "leaf_oak": "leaf", "leaf_olive": "leaf", "leaf_sycamore": "leaf", "linen": "linen", "steel": "painted_steel", "polycarb": "polycarbonate", "warm_light": "lamp", "thatch": "timber_light"}
_L63 = None
def l63_all():
    global _L63
    if _L63 is None:
        sys.path.insert(0, str(MP / "l63")); import concepts_l63 as CO; _L63 = {c["aid"]: c for c in CO.REG}
    return _L63

def l63(aid):
    l63_all()
    if aid.startswith("L74"): import designs; c = designs.REG[aid]
    else: c = l63_all()[aid]
    import plan_l63 as PL, kit_l63 as KT; D = PL.Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D)
    M, PD = PL.build3d(D, site=False); spec = next((MP / "l63/concepts").glob(f"*/{aid.lower()}-*/spec-l63.json"), Path(__file__).with_name("designs.py")); (x0, y0), (x1, y1) = D.footprint_bbox(); ox, oy = (x0 + x1) / 2, (y0 + y1) / 2
    rooms = []; mm = lambda m: L63_MAT.get(m, "plaster"); S = lambda p: (float(p[0] - ox), float(p[1] - oy))
    for r in D.rooms:
        z = PL.LEVEL_Z[r["level"]]
        rooms.append(dict(id=r["id"], name=r["name"], poly=ccw([S(p) for p in r["poly"]]), level=r["level"], z=z, ceil=z + r["h"], kind=r["kind"], use=r["use"], floor=mm(r["floor"]), area=abs(area(r["poly"])), solid=r["kind"] not in ("pool", "void"), ceiling=False, enclosed=r["kind"] == "room"))
    walls = []; ids = {r["id"] for r in rooms}; k = 0; main_done = False
    for w in PD["walls"]:
        ops = []
        for o in w["openings"]:
            k += 1; door = o["kind"] not in ("window", "glazing", "clerestory", "aperture")
            rec = dict(id=f"{'D' if door else 'W'}{k:03d}", type="door" if door else "window", s0=o["s0"], s1=o["s1"], z0=w["z0"] + o["sill"], z1=w["z0"] + o["head"], kind=o["kind"])
            if door:
                ext = "out" in o["link"] or w["ext"]; rec.update(leaf={"door": "pair" if o["s1"] - o["s0"] > 1.3 else "hinged", "glass": "sliding" if o["s1"] - o["s0"] > 2.2 else ("pair" if o["s1"] - o["s0"] > 1.3 else "glass")}.get(o["kind"], "none"), between=["ext" if q == "out" else q for q in o["link"]], main=ext and not main_done and "out" in o["link"], exterior=ext, canopy=None, step_free=w["level"] == 0)
                main_done |= rec["main"]
            ops.append(rec)
        walls.append(dict(a=S(w["p"]), b=S(w["q"]), z0=w["z0"], z1=w["z1"], t=w["t"], ext=w["ext"], guard=False, level=w["level"], rooms=[x for x in w["rooms"] if x in ids], m_out=mm(D.m_ext if w["ext"] else D.m_int), m_in=mm(D.m_ext_in if w["ext"] else D.m_int), ops=sorted(ops, key=lambda o: o["s0"])))
    overlaps = []; P, N, UV, T, O = M.arrays(); keys = KT.MAT_KEYS; raw = []; P = P - np.array([ox, oy, 0], np.float32); lamps = []
    for oi, ob in enumerate(M.objects):
        if ob.get("bm_component") in ("wall", "floor") or (ob["name"].startswith("ROOF") and ob["name"].endswith("_facets")): continue
        t = T[O == oi]
        for mi in sorted({int(q[3]) for q in t}):
            tt = t[t[:, 3] == mi][:, :3]; m = mm(keys[mi])
            if m == "lamp": lamps.append(P[np.unique(tt)].mean(0).tolist())
            raw.append(dict(name=ob["name"], cat={"floor": "structure", "roof": "roof", "column": "structure", "stair": "stair", "pool": "site", "terrace": "site", "planting": "planting"}.get(ob.get("bm_component"), "detail"), m=m, P=P, T=tt, N=N, UV=UV))
    # the L63 facets are top surfaces with their thickness below; every roof here is stored by its underside
    roofs = [dict(kind="facets", faces=[[(*S(p), float(p[2]) - rf.get("t", .3)) for p in f] for f in rf["facets"]], ends=[[(*S(p), float(p[2])) for p in e] for e in rf.get("ends", [])], end_m=mm(rf.get("end_m", D.m_ext)), t=rf.get("t", .3), m=mm(rf["m"]), soffit=mm(rf.get("soffit", "cedar")), vault=False, light=rf["m"] in ("glass", "polycarb")) for rf in D.roofs if rf["kind"] == "facets"]
    over = [dict(kind=rf["kind"], c=S((rf["cx"], rf["cy"])), z0=float(rf["z0"])) for rf in D.roofs if rf["kind"] in ("dome", "vault")]
    stairs = [dict(room=None, run=dict(a=S(s["a"]), b=S(s["b"]), w=s["w"], z0=s["z0"], z1=s["z1"], n=s["n"])) for s in D.stairs]
    if stairs:
        for q in raw:
            if q["cat"] == "stair": q["drop"] = True
        raw = [q for q in raw if not q.get("drop")]
    HOLD = {"L63-SG-05": "Drawn plan has closed pockets behind three doors (L70 receipt); needs an owner decision on the plan"}
    return dict(id=aid.lower() + "-" + slug(D.name), name=D.name, family=FAMILY_L63[D.category], drawing_id=aid, type_id=None, lineage="L63 concept collection" if aid.startswith("L63") else "NEW in L74-03: concept drawn for a programme type that had no drawing", status="concept design; not surveyed, engineered, approved, permitted or placed",
                source=dict(file=str(spec.relative_to(MP.parents[1])), sha256=sha(spec)), rooms=rooms, walls=walls, roofs=roofs, over=over, skylights=[], stairs=stairs, furniture=[], columns=[(*S((x, y)), float(r), float(z0), float(z1)) for x, y, r, z0, z1, _ in D.cols], raw=raw, lamps=lamps, landscape=[dict(kind="pool", poly=[S(p) for p in pp], z_m=-dd) for pp, dd in D.pools], agri=D.category == "agriculture",
                overlaps=overlaps, lost_openings=[f"{l['a']}-{l['b']}" for l in PD.get("unplaced_links", [])], hold=HOLD.get(aid), drawn=dict(W=float(x1 - x0), D=float(y1 - y0), levels=len({r["level"] for r in rooms}), top=float(D.max_height()), doors=sum(o['type'] == 'door' for w in walls for o in w['ops']), windows=sum(o['type'] == 'window' for w in walls for o in w['ops']) + len([n for n in overlaps if 'omitted' in n['action']])))

def catalogue():
    """Every recoverable drawn design, in production order: village, sanctuary, estates, then the rest."""
    out = [("l60", str(p)) for p in sorted((MP / "l60/production").glob("*/*/production-l60.json"))] + [("l60", str(p)) for p in sorted((MP / "l60/drawings/estates").glob("*/house/production-l60.json"))] + [("l63", a) for a in l63_all()]
    l63_all(); import designs; out += [("l63", a) for a in designs.REG]
    return out
def trim_roofs(q):
    """An eave that dips into a neighbouring room, below that room's own roof, stops at the wall between them."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    FR = [r for r in q["roofs"] if r.get("faces") and not r.get("vault")]; n = 0
    if len(FR) < 2: return q
    pl = lambda f: Polygon([p[:2] for p in f]).buffer(0); U = [unary_union([pl(f) for f in r["faces"]]) for r in FR]
    def plane(f): P = np.array(f, float); c = P.mean(0); v = np.linalg.svd(P - c)[2][2]; return c, v
    def zat(r, x, y):
        from shapely.geometry import Point
        return min((c[2] - (v[0] * (x - c[0]) + v[1] * (y - c[1])) / v[2] for f in r["faces"] if pl(f).buffer(.02).contains(Point(x, y)) for c, v in [plane(f)] if abs(v[2]) > .05), default=None)
    out = []
    for i, r in enumerate(FR):
        cut = []
        for m in q["rooms"]:
            if not m["enclosed"] or m["area"] < 1: continue
            R = Polygon(m["poly"]).buffer(0); x = R.intersection(U[i])
            if x.area < .05 or x.area > .5 * R.area: continue
            for j, w in enumerate(FR):
                if j == i or R.intersection(U[j]).area < .8 * R.area: continue
                p = x.representative_point(); a, b = zat(r, p.x, p.y), zat(w, p.x, p.y)
                if a is not None and b is not None and a < b - .02 and a > m["z"]: cut.append(R); break
        if not cut: out.append(r["faces"]); continue
        C = unary_union(cut); new = []
        for f in r["faces"]:
            g = pl(f)
            if g.intersection(C).area < 1e-3: new.append(f); continue
            c, v = plane(f); d = g.difference(C); n += 1
            for p in getattr(d, "geoms", [d]):
                if p.geom_type == "Polygon" and p.area > .01:
                    if p.interiors: new = None; break
                    new.append([(x, y, float(c[2] - (v[0] * (x - c[0]) + v[1] * (y - c[1])) / v[2])) for x, y in list(p.exterior.coords)[:-1]])
            if new is None: break
        out.append(new or r["faces"])
    for r, f in zip(FR, out): r["faces"] = f
    if n: q["overlaps"] = q.get("overlaps", []) + [dict(roof="eaves", action=f"{n} roof facets trimmed at the wall: as drawn, a lower eave ran into the room next door")]
    return q

def load(kind, ref): return trim_roofs(repair_doors({"l60": l60, "l63": l63}[kind](ref)))

if __name__ == "__main__":
    for k, r in catalogue():
        q = load(k, r); no = sum(len(w["ops"]) for w in q["walls"])
        print(f"{q['id']:52s} {q['family']:20s} rooms {len(q['rooms']):3d} walls {len(q['walls']):3d} openings {no:3d}/{q['drawn']['doors'] + q['drawn']['windows']:3d} lost {q['lost_openings']} furn {len(q['furniture'])}")
