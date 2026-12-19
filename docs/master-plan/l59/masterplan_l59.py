"""L59: master-plan coherence - how the program elements connect as one place, computed from repository evidence.

  python3 docs/master-plan/l59/masterplan_l59.py [--pdf]
  -> masterplan-coherence-l59.json, concept-reconciliation-l59.json, MASTERPLAN-L59.md, MP-001.svg (+ MP-001.pdf)

Evidence (read only, repo root): sites.geojson (site anchors: authority=proposal, evidence=derived), program.geojson,
walkable.geojson (grade_segment network: evidence=modelled), water.geojson (wells, ponds, SCE line), hazards.geojson
(VHFHSZ, FEMA floodplain, landslide), habitat.geojson (critical habitat: NOAA/USFWS via county), drainage.geojson
(streams), structures.geojson (twin massing by phase), l58 drawings (materials, roofs, envelopes).

Rules: no new location is created. Every distance is computed between site anchors already in sites.geojson; anything
without an anchor is listed as unplaced. Anchors are proposals from a siting model, not surveyed or approved sites.
Straight-line distances are geodesic (haversine); network distances are Dijkstra over walkable.geojson grade segments.
"""
from __future__ import annotations
import argparse, collections, heapq, json, math, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
L58 = HERE.parent / "l58"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "models" / "lemuria-language"))
import founder_reconciliation_l59 as FR  # noqa: E402
import lemuria_geometry as G  # noqa: E402

REV = "L59"
R_EARTH = 6371008.8
LAT0, LON0 = 34.425, -119.21
KX, KY = math.cos(math.radians(LAT0)) * math.pi * R_EARTH / 180, math.pi * R_EARTH / 180


def load(p): return json.loads(Path(p).read_text())


def hav(a, b):
    (lo1, la1), (lo2, la2) = a, b; p1, p2 = math.radians(la1), math.radians(la2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(h))


def xy(p): return ((p[0] - LON0) * KX, (p[1] - LAT0) * KY)


# ------------------------------------------------------------------ planar helpers (local equirectangular metres)
def rings_of(geom):
    t, c = geom["type"], geom["coordinates"]
    if t == "Polygon": return [c]
    if t == "MultiPolygon": return c
    return []


def lines_of(geom):
    t, c = geom["type"], geom["coordinates"]
    return [c] if t == "LineString" else c if t == "MultiLineString" else []


def pip(pt, poly_rings):
    """Point in polygon (with holes): poly_rings = [outer, hole...] in metres."""
    x, y = pt; inside = False
    for ring in poly_rings:
        n = len(ring)
        for i in range(n):
            (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: inside = not inside
    return inside


def seg_x(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) > 0) != (o(a, b, d) > 0) and (o(c, d, a) > 0) != (o(c, d, b) > 0)


def bb(pts): xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; return min(xs), min(ys), max(xs), max(ys)


def bb_hit(a, b): return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


class Area:
    """A polygon layer (list of polygons, each list of rings in metres) with bbox prefilter."""
    def __init__(self, feats):
        self.polys = []
        for f in feats:
            for p in rings_of(f["geometry"]):
                rs = [[xy(q) for q in r] for r in p]; self.polys.append((bb(rs[0]), rs))

    def contains(self, pt): return any(b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3] and pip(pt, rs) for b, rs in self.polys)

    def crossings(self, path):
        """Number of times a polyline (metres) enters any polygon + whether any vertex is inside."""
        n = 0; pb = bb(path); inside = any(self.contains(p) for p in path)
        for b, rs in self.polys:
            if not bb_hit(b, pb): continue
            for r in rs:
                for i in range(len(r) - 1):
                    eb = bb([r[i], r[i + 1]])
                    if not bb_hit(eb, pb): continue
                    for j in range(len(path) - 1):
                        if seg_x(path[j], path[j + 1], r[i], r[i + 1]): n += 1
        return n, inside

    def dist(self, pt):
        best = float("inf")
        for _, rs in self.polys:
            for r in rs:
                for i in range(len(r) - 1): best = min(best, pseg(pt, r[i], r[i + 1]))
        return 0.0 if self.contains(pt) else best


class Lines:
    def __init__(self, feats):
        self.segs = []
        for f in feats:
            for l in lines_of(f["geometry"]):
                m = [xy(q) for q in l]
                for i in range(len(m) - 1): self.segs.append((bb([m[i], m[i + 1]]), m[i], m[i + 1]))

    def crossings(self, path):
        pb = bb(path); n = 0
        for b, a, c in self.segs:
            if not bb_hit(b, pb): continue
            for j in range(len(path) - 1):
                if seg_x(path[j], path[j + 1], a, c): n += 1
        return n

    def dist(self, pt): return min(pseg(pt, a, c) for _, a, c in self.segs)


def pseg(p, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


# ------------------------------------------------------------------ walkable network
class Network:
    def __init__(self, feats):
        self.adj = collections.defaultdict(list); self.coord = {}
        for f in feats:
            p = f["properties"]
            if p.get("layer") != "grade_segment": continue
            a, b = (tuple(q) for q in f["geometry"]["coordinates"][:2])
            ka, kb = (round(a[0], 6), round(a[1], 6)), (round(b[0], 6), round(b[1], 6))
            L = hav(a, b); g = float(p.get("grade_pct") or 0.0)
            self.coord[ka], self.coord[kb] = a, b
            e = {"len": L, "grade": g, "kind": p.get("kind"), "access": p.get("access_class"), "fire": p.get("fire_class")}
            self.adj[ka].append((kb, e)); self.adj[kb].append((ka, e))
        self.nodes = list(self.coord)
        self.junctions = self._join(JOIN_M)
        self.comp = self._components()
        self.comp_size = collections.Counter(self.comp.values())

    def _components(self):
        comp = {}
        for s in self.nodes:
            if s in comp: continue
            st = [s]; comp[s] = s
            while st:
                u = st.pop()
                for v, _ in self.adj[u]:
                    if v not in comp: comp[v] = s; st.append(v)
        return comp

    def _join(self, tol):
        """Dead ends of the mapped layer that stop within `tol` m of a node of another component are joined
        (digitising gaps and T-junctions between road lines). Each join is a level link and is counted."""
        comp = self._components(); grid = collections.defaultdict(list); cell = tol
        for n in self.nodes:
            p = xy(self.coord[n]); grid[(int(p[0] // cell), int(p[1] // cell))].append((p, n))
        joins = []
        for n in [n for n in self.nodes if len(self.adj[n]) == 1]:
            p = xy(self.coord[n]); best = None
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for q, m in grid[(int(p[0] // cell) + i, int(p[1] // cell) + j)]:
                        if comp[m] == comp[n]: continue
                        d = math.hypot(p[0] - q[0], p[1] - q[1])
                        if d <= tol and (best is None or d < best[0]): best = (d, m)
            if best:
                e = {"len": best[0], "grade": 0.0, "kind": "junction", "access": "junction link", "fire": "junction link"}
                self.adj[n].append((best[1], e)); self.adj[best[1]].append((n, e)); joins.append(round(best[0], 2))
        return {"tolerance_m": tol, "links": len(joins), "max_m": max(joins, default=0)}

    def snap(self, pt):
        k = min(self.nodes, key=lambda n: hav(n, pt)); return k, hav(k, pt)

    def path(self, a, b, max_grade=None):
        dist = {a: 0.0}; prev = {}; pq = [(0.0, a)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == b: break
            if d > dist.get(u, 1e18): continue
            for v, e in self.adj[u]:
                if max_grade is not None and abs(e["grade"]) > max_grade: continue
                nd = d + e["len"]
                if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = (u, e); heapq.heappush(pq, (nd, v))
        if b not in dist: return None
        nodes, edges = [b], []
        while nodes[-1] != a: u, e = prev[nodes[-1]]; nodes.append(u); edges.append(e)
        nodes.reverse(); edges.reverse()
        return {"length_m": round(dist[b], 1), "nodes": nodes, "edges": edges}


# ------------------------------------------------------------------ program relations (purpose is design intent; geometry is computed)
GROUPS = {"residences": "ABM", "village": "L", "agriculture": "HIQ", "healing": "DP", "retreat": "CE", "water": "O",
          "creative": "F", "education_partners": "J", "temple_process": "G", "energy": "K", "trails_sanctuary": "R", "equestrian": "N"}
CONNECTIONS = [
    ("L", "C", "guest arrival: village to resort / retreat lodge", "arrival"),
    ("L", "A", "daily life: founding residences to village commons and farm stand", "daily"),
    ("L", "H", "market farm to village farm stand and visitor centre", "food"),
    ("H", "I", "farm operations: market farm to farm community (workers, packing)", "food"),
    ("H", "C", "farm-to-table supply to the resort kitchen", "food"),
    ("H", "D", "farm-to-table supply to the healing-campus kitchen hall", "food"),
    ("I", "Q", "farm community to research and demonstration plots", "learning"),
    ("D", "P", "healing campus to riparian healing gardens", "healing"),
    ("D", "C", "healing campus and resort wellness programme", "healing"),
    ("C", "E", "resort to retreat centre", "healing"),
    ("D", "G", "healing campus to the ceremonial bench", "ceremony"),
    ("L", "G", "arrival to the ceremonial bench (L57 route evidence exists)", "ceremony"),
    ("G", "N", "ceremonial bench and equestrian (shared bench)", "ceremony"),
    ("G", "O", "ceremonial bench to water and recreation", "ceremony"),
    ("O", "E", "water to retreat centre", "healing"),
    ("A", "C", "founding residences to the resort", "daily"),
    ("B", "J", "earth-village pods to partner campuses (teaching, work)", "learning"),
    ("B", "Q", "pods to research plots on the Lion Canyon fire road", "learning"),
    ("J", "P", "partner campuses to healing gardens (teaching gardens)", "learning"),
    ("J", "I", "partner campuses to the farm community (field education)", "learning"),
    ("F", "H", "studios and market farm on the same bench (screened from Hwy 150)", "production"),
    ("F", "L", "studio crew access via the Hwy 150 frontage", "production"),
    ("K", "B", "energy hub to the pods' microgrid", "energy"),
    ("K", "Q", "energy hub to research plots", "energy"),
    ("M", "E", "ridge chalets to the retreat centre (Sulphur Mountain Rd)", "daily"),
    ("M", "N", "ridge chalets to equestrian", "daily"),
    ("R", "P", "sanctuary trails to the healing gardens (creek corridor)", "trails"),
    ("R", "D", "sanctuary trails to the healing campus", "trails"),
]
PURPOSE_COL = {"arrival": "#b5452a", "daily": "#7b5ea7", "food": "#5a7d3c", "learning": "#2f6f8f", "healing": "#c08a1e",
               "ceremony": "#8a3f6b", "production": "#555555", "energy": "#d07a1a", "trails": "#3c8a5a"}
UNPLACED = {"living-water": "O (register: O?)", "council-house": "unallocated", "meditation-pavilion": "unallocated", "healing-cluster": "D / P"}
ACCESSIBLE = 8.33   # % running slope, ramp maximum; 5 % is an accessible route without ramp
JOIN_M = 10.0      # m: digitising-gap / T-junction tolerance for joining dead ends to another road line
FIRE = 16.0         # % the twin drive model's limit (structures.geojson drive rule); CFC App. D default is 10 %


def path_metrics(net, nodes, edges):
    L = sum(e["len"] for e in edges) or 1e-9
    over = lambda g: round(sum(e["len"] for e in edges if abs(e["grade"]) > g), 1)
    return {"length_m": round(L, 1), "max_grade_pct": round(max((abs(e["grade"]) for e in edges), default=0.0), 1),
            "m_over_5pct": over(5.0), "m_over_8.33pct": over(ACCESSIBLE), "m_over_10pct": over(10.0), "m_over_16pct": over(FIRE),
            "share_le_5pct": round(1 - over(5.0) / L, 3), "kinds_m": {k: round(v, 1) for k, v in sorted(collections.Counter({}).items())} or
            {k: round(sum(e["len"] for e in edges if e["kind"] == k), 1) for k in sorted({e["kind"] for e in edges})}}


def build(pdf=False):
    rec = FR.build()
    sites = {f["properties"]["letter"]: f["properties"] for f in load(ROOT / "sites.geojson")["features"]}
    prog = {f["properties"]["letter"]: f for f in load(ROOT / "program.geojson")["features"]}
    walk = load(ROOT / "walkable.geojson")["features"]; water = load(ROOT / "water.geojson")["features"]
    haz = load(ROOT / "hazards.geojson")["features"]; hab = load(ROOT / "habitat.geojson")["features"]
    drain = load(ROOT / "drainage.geojson")["features"]; struct = load(ROOT / "structures.geojson")["features"]

    net = Network(walk)
    steelhead = Area([f for f in hab if f["properties"].get("layer") == "critical_habitat" and "steelhead" in f["properties"].get("species", "").lower()])
    frog = Area([f for f in hab if f["properties"].get("layer") == "critical_habitat" and "frog" in f["properties"].get("species", "").lower()])
    flood = Area([f for f in haz if f["properties"]["layer"] == "floodplain"])
    vhf = Area([f for f in haz if f["properties"]["layer"] == "fire_severity"])
    slide = Area([f for f in haz if f["properties"]["layer"] == "landslide"])
    ponds = Area([f for f in water if f["properties"].get("kind") == "pond"])
    streams = Lines(drain); sce = Lines([f for f in water if f["properties"]["layer"] == "transmission_line"])
    wells = [(xy(f["geometry"]["coordinates"]), f["geometry"]["coordinates"], f["properties"].get("status")) for f in water if f["properties"]["layer"] == "water_well"]

    # ---- anchors and shared services
    anchors = {}
    for L, s in sorted(sites.items()):
        a = tuple(s["anchor"]); m = xy(a); node, snap = net.snap(a)
        act = sorted(hav(a, w[1]) for w in wells if w[2] == "Active")
        anchors[L] = {"letter": L, "name": s["name"], "anchor_lonlat": list(a), "anchor_elev_m": s["anchor_elev_m"], "anchor_slope_pct": s["anchor_slope_pct"],
                      "evidence": {"anchor": f"sites.geojson authority={s['authority']}, evidence={s['evidence']} (siting-model proposal, not a surveyed or approved site)"},
                      "network_snap_m": round(snap, 1), "network_component_size": net.comp_size[net.comp[node]],
                      "services": {"nearest_active_well_m": round(act[0], 0) if act else None, "active_wells_within_500m": sum(1 for d in act if d <= 500),
                                   "wells_evidence": "water.geojson water_well, DWR via county (measured); status from the registry, yield unknown",
                                   "sce_66kv_line_m": round(sce.dist(m), 0), "nearest_pond_m": round(ponds.dist(m), 0),
                                   "in_vhfhsz": vhf.contains(m), "in_fema_100yr": flood.contains(m), "in_mapped_landslide": slide.contains(m),
                                   "steelhead_critical_habitat_m": round(steelhead.dist(m), 0), "nearest_stream_m": round(streams.dist(m), 0),
                                   "hazard_evidence": "hazards.geojson (county / CAL FIRE / FEMA / CGS, measured); habitat.geojson critical_habitat (NOAA/USFWS via county)"}}

    # ---- connections
    conns = []
    for a, b, purpose, cat in CONNECTIONS:
        A, B = anchors[a], anchors[b]; straight = hav(A["anchor_lonlat"], B["anchor_lonlat"])
        line = [xy(A["anchor_lonlat"]), xy(B["anchor_lonlat"])]
        na, _ = net.snap(tuple(A["anchor_lonlat"])); nb, _ = net.snap(tuple(B["anchor_lonlat"]))
        p = net.path(na, nb); pa = net.path(na, nb, ACCESSIBLE); pf = net.path(na, nb, FIRE)
        c = {"from": a, "to": b, "purpose": purpose, "category": cat, "distance_m": round(straight, 1), "elev_change_m": round(B["anchor_elev_m"] - A["anchor_elev_m"], 1),
             "evidence": "geodesic between sites.geojson anchors (proposal/derived); network over walkable.geojson grade_segment (derived/modelled)",
             "straight_line": {"steelhead_habitat_crossings": steelhead.crossings(line)[0], "stream_crossings": streams.crossings(line)}}
        flags = []
        if p:
            pm = [xy(net.coord[n]) for n in p["nodes"]]
            def split(layer_fn):
                ex = pr = 0
                for i, e in enumerate(p["edges"]):
                    k = layer_fn([pm[i], pm[i + 1]])
                    if e["kind"] == "drive": pr += k
                    else: ex += k
                return ex, pr
            sh_ex, sh_pr = split(lambda seg: steelhead.crossings(seg)[0]); st_ex, st_pr = split(streams.crossings)
            c["network"] = path_metrics(net, p["nodes"], p["edges"]) | {"snap_m": [A["network_snap_m"], B["network_snap_m"]],
                                                                        "detour_ratio": round(p["length_m"] / max(straight, 1), 2),
                                                                        "steelhead_habitat_crossings": sh_ex + sh_pr, "steelhead_on_existing_roads": sh_ex, "steelhead_on_proposed_drives": sh_pr,
                                                                        "frog_habitat_crossings": frog.crossings(pm)[0],
                                                                        "stream_crossings": st_ex + st_pr, "streams_on_existing_roads": st_ex, "streams_on_proposed_drives": st_pr,
                                                                        "fema_crossings": flood.crossings(pm)[0]}
            c["network_accessible_le_8.33pct_m"] = pa["length_m"] if pa else None
            c["network_fire_le_16pct_m"] = pf["length_m"] if pf else None
            n = c["network"]
            if n["steelhead_on_proposed_drives"]: flags.append(f"proposed twin drive crosses steelhead critical habitat {n['steelhead_on_proposed_drives']}x: span / CDFW 1602 agreement")
            if n["steelhead_on_existing_roads"]: flags.append(f"route uses existing roads through steelhead critical habitat ({n['steelhead_on_existing_roads']} crossings): existing crossings to be verified, no new impact assumed")
            if n["streams_on_proposed_drives"]: flags.append(f"{n['streams_on_proposed_drives']} mapped stream crossings on proposed drives")
            if not pa: flags.append("no route within 8.33 % on the mapped network: accessible link needs shuttle or new graded path")
            elif n["max_grade_pct"] > ACCESSIBLE: flags.append(f"shortest route reaches {n['max_grade_pct']} %; accessible alternative {pa['length_m']} m")
            if not pf: flags.append("no route within 16 % on the mapped network: fire-apparatus access not shown")
            if max(A["network_snap_m"], B["network_snap_m"]) > 150: flags.append(f"anchor {max(A['network_snap_m'], B['network_snap_m'])} m off the mapped network: spur needed")
        else:
            flags.append("anchors on disconnected parts of the mapped network")
        if c["straight_line"]["steelhead_habitat_crossings"] and not (p and c["network"]["steelhead_habitat_crossings"]):
            flags.append("straight line crosses steelhead habitat; network route avoids it")
        if (a, b) == ("L", "G"):
            c["route_evidence"] = [{"id": f["properties"]["id"], "length_m": f["properties"]["length_m"], "max_grade_pct": f["properties"]["max_grade_pct"], "evidence": f"walkable.geojson {f['properties']['layer']}, {f['properties']['authority']}/{f['properties']['evidence']}"}
                                   for f in walk if f["properties"].get("layer") in ("route", "route_test")]
            flags.append("off-road least-cost routes exist in walkable.geojson (see route_evidence); the 12 % route is 2,272 m")
        c["flags"] = flags; conns.append(c)

    # ---- per-phase language
    idx = load(L58 / "drawings" / "index.json"); types = []
    for pk in idx["packages"]:
        for t in pk.get("types", []):
            d = load(L58 / "drawings" / pk["id"].split("/")[-1] / t["drawn"].split("/")[-1] / "drawings.json")
            env = d["envelope"]; ratio = G.nearest_ratio(env["W_m"], env["D_m"])
            roof = env["roof"]["type"]; centred = roof == "composite"
            arche = ("hex-pavilion" if "meditation" in pk["id"] else "hex-cluster" if "healing" in pk["id"] and pk["id"].startswith("bm-l58") else
                     "octagon-hall" if "council" in pk["id"] else "golden-bar" if ratio["nearest"] in ("phi", "phi^2", "1:phi", "2", "1:2") or ratio["ratio"] >= 1.45 else "compact (1:1 / 1:sqrt2 family)")
            types.append({"package": pk["id"], "type": t["drawn"], "instances": t["count"], "phase": pk["phase"] or 1, "roof": roof, "top_m": env["top_m"],
                          "W_m": env["W_m"], "D_m": env["D_m"], "ratio": ratio, "archetype": arche, "materials": [m["material"] for m in d["materials"]], "centred_form": centred})
    phases = []
    for ph in (1, 2):
        ts = [t for t in types if t["phase"] == ph]
        mats = collections.Counter(m for t in ts for m in t["materials"]); roofs = collections.Counter(t["roof"] for t in ts)
        phases.append({"phase": ph, "track": "phase 1 packages: Tier 1 forms" if ph == 1 else "phase 2 packages: mostly Tier 2 (CUP); see the L58 matrix", "source": "l58 drawing sets (V46 sources)", "types": len(ts), "buildings": sum(t["instances"] for t in ts),
                       "materials": dict(mats.most_common()), "roof_families": dict(roofs.most_common()),
                       "archetypes": dict(collections.Counter(t["archetype"] for t in ts).most_common()),
                       "proportions": dict(collections.Counter(t["ratio"]["nearest"] for t in ts).most_common()),
                       "height_range_m": [min(t["top_m"] for t in ts), max(t["top_m"] for t in ts)]})
    p3 = [f["properties"] for f in struct if f["properties"].get("layer") == "structure" and f["properties"].get("scenario") == "phase3"]
    phases.append({"phase": 3, "track": "Tier 3 vision (GPA + SOAR vote); conceptual massing only", "source": "structures.geojson scenario=phase3 (evidence: conceptual massing)",
                   "types": len({p["type"] for p in p3}), "buildings": len(p3), "materials": "not specified in the massing; proposal: the phase 1-2 palette below applies unchanged",
                   "roof_families": dict(collections.Counter(p["roof"] for p in p3).most_common()), "massing_types": dict(collections.Counter(p["type"] for p in p3).most_common()),
                   "height_range_m": [min(p["height_m"] for p in p3), max(p["height_m"] for p in p3)]})
    allmats = collections.Counter(m for t in types for m in t["materials"])
    shared = [m for m in allmats if any(m in t["materials"] for t in types if t["phase"] == 1) and any(m in t["materials"] for t in types if t["phase"] == 2)]
    language = {"principles": load(ROOT / "models" / "lemuria-language" / "lemuria-language.json")["principles"],
                "shared_materials_phase1_and_2": shared,
                "proposed_common_rules": [
                    "Palette: clay / lime plaster, oak and FSC timber, local stone, zinc or standing-seam metal roofs; earth walls where structure allows (the phase 1-2 drawn palette).",
                    "Roof families: gable bars for daily, farm and lodging buildings; vaults for greenhouses; centred pyramid / oculus roofs only for gathering, contemplation and healing (language principle 4).",
                    "Every arrival and gathering court uses the radial-court archetype (rings 3.0 / 4.8 / 7.8 / 12.6 m) from the L58 landscape sheets.",
                    "Long axes east-west and equator-facing glazing with overhangs from south_overhang() at 34.45 N; final orientation set at placement.",
                    "Planting zones per building: 0-1.5 m non-combustible, to 9 m lean (Zone 1), to 30.5 m reduced fuel (Zone 2); native fire-wise palette; oak and sycamore drip lines kept (L58 L-101, regulatory matrix).",
                    "Phase 3 (Tier 3) buildings, if ever entitled, use the same palette, roof families and archetypes so the vision reads as one place."],
                "status": "proposal for founder and owner review; no performance or wellbeing effect is claimed"}

    unplaced = [{"concept": k, "candidate_element": v, "placement": "unplaced: no anchor in sites.geojson or structures.geojson; no distance is computed"} for k, v in UNPLACED.items()]
    flagged = [c for c in conns if c["flags"]]
    out = {"schema": "bm-masterplan-coherence/1", "revision": REV,
           "method": {"straight_line": "haversine between site anchors", "network": "Dijkstra over walkable.geojson grade_segment (county roads, private streets, twin drives); anchors snapped to the nearest node",
                      "planar_tests": f"local equirectangular projection about ({LAT0}, {LON0}) for crossing / containment tests", "accessible_limit_pct": ACCESSIBLE, "fire_limit_pct": FIRE,
                      "junction_joins": net.junctions, "network_components": len(net.comp_size), "largest_component_nodes": max(net.comp_size.values()), "network_nodes": len(net.nodes)},
           "groups": {k: list(v) for k, v in GROUPS.items()}, "anchors": anchors, "connections": conns, "unplaced": unplaced,
           "phases": phases, "types": types, "language": language,
           "summary": {"anchors": len(anchors), "connections": len(conns), "flagged_connections": len(flagged),
                       "steelhead_crossings_on_network": sum(c.get("network", {}).get("steelhead_habitat_crossings", 0) for c in conns),
                       "connections_without_accessible_route": [f"{c['from']}-{c['to']}" for c in conns if c.get("network_accessible_le_8.33pct_m") is None],
                       "anchors_in_vhfhsz": [L for L, a in anchors.items() if a["services"]["in_vhfhsz"]],
                       "anchors_over_150m_off_network": [L for L, a in anchors.items() if a["network_snap_m"] > 150],
                       "unplaced": list(UNPLACED)},
           "gaps": ["Anchors are siting-model proposals; no location is surveyed, legal-lot verified or approved.",
                    "Living Water, the council house, the meditation pavilion and the healing cluster have no anchor: unplaced.",
                    "Network is the mapped county/private road layer plus twin drives; informal ranch tracks and trails not in walkable.geojson are not counted.",
                    "Well status is registry status, not yield; fire-flow and water-supply sufficiency are not verified (VCFD standards not verified in L58).",
                    "Grades are from the 10 m DEM segments (modelled); accessible route compliance needs survey."]}
    (HERE / "masterplan-coherence-l59.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    sheet(out, prog, steelhead, streams, walk)
    if pdf and shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(HERE / "MP-001.pdf"), str(HERE / "MP-001.svg")], check=True)
    (HERE / "MASTERPLAN-L59.md").write_text(markdown(out, rec))
    return out, rec


# ------------------------------------------------------------------ A3 sheet
def sheet(out, prog, steelhead, streams, walk):
    Wp, Hp = 420.0, 297.0; mx0, my0, mx1, my1 = 10, 10, 285, 250
    pts = [xy(q) for f in prog.values() for p in rings_of(f["geometry"]) for q in p[0]]
    x0, y0, x1, y1 = bb(pts); s = min((mx1 - mx0) / (x1 - x0), (my1 - my0) / (y1 - y0))
    scale = next(v for v in (5000, 10000, 12500, 15000, 20000, 25000, 50000) if 1000 / v <= s)
    k = 1000 / scale; ox = (mx0 + mx1) / 2 - (x0 + x1) / 2 * k; oy = (my0 + my1) / 2 + (y0 + y1) / 2 * k
    P = lambda m: (ox + m[0] * k, oy - m[1] * k)
    B = []
    def poly(ms, fill="none", stroke="#222", sw=0.2, closed=True, dash=None, op=1):
        s_ = " ".join(f"{a:.2f},{b:.2f}" for a, b in map(P, ms)); tag = "polygon" if closed else "polyline"
        B.append(f'<{tag} points="{s_}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op < 1 else "") + "/>")
    def text(at, t, size=2.0, anchor="middle", fill="#222", w="normal", paper=False):
        x, y = at if paper else P(at); t = str(t).replace("&", "&amp;").replace("<", "&lt;")
        B.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-family="Helvetica,Arial,sans-serif" text-anchor="{anchor}" fill="{fill}" font-weight="{w}">{t}</text>')
    B.append(f'<clipPath id="map"><rect x="{mx0}" y="{my0}" width="{mx1 - mx0}" height="{my1 - my0 - 8}"/></clipPath><g clip-path="url(#map)">')
    for L, f in sorted(prog.items()):
        col = f["properties"].get("color", "#ddd")
        for p in rings_of(f["geometry"]): poly([xy(q) for q in p[0]], fill=col, stroke="#fff", sw=0.15, op=0.35)
    for _, rs in steelhead.polys: poly(rs[0], fill="#9cc3d6", stroke="#4a8bab", sw=0.1, op=0.5)
    for f in walk:
        if f["properties"].get("layer") == "path":
            for l in lines_of(f["geometry"]): poly([xy(q) for q in l], stroke="#9a9488", sw=0.18, closed=False)
    for _, a, c in streams.segs: poly([a, c], stroke="#4a8bab", sw=0.12, closed=False)
    an = out["anchors"]
    for c in out["connections"]:
        a, b = xy(an[c["from"]]["anchor_lonlat"]), xy(an[c["to"]]["anchor_lonlat"])
        poly([a, b], stroke=PURPOSE_COL[c["category"]], sw=0.45, closed=False, dash="1.6,0.9" if c["flags"] else None, op=0.85)
    for L, a in an.items():
        m = xy(a["anchor_lonlat"]); x, y = P(m)
        B.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.1" fill="#fff" stroke="#222" stroke-width="0.35"/>'); text((x, y + 0.75), L, 2.2, w="bold", paper=True)
    B.append("</g>")
    # north arrow and scale bar (sheet is georeferenced: north up)
    B.append('<path d="M 275 18 L 278 26 L 275 24 L 272 26 Z" fill="#222"/>'); text((275, 15), "N", 2.6, w="bold", paper=True)
    sb = 1000; L_ = sb * k
    for i in range(5): B.append(f'<rect x="{20 + i * L_ / 5:.2f}" y="243" width="{L_ / 5:.2f}" height="1.4" fill="{"#222" if i % 2 == 0 else "#fff"}" stroke="#222" stroke-width="0.15"/>')
    text((20, 241.5), "0", 1.6, paper=True); text((20 + L_, 241.5), f"{sb} m", 1.6, paper=True)
    # legend + tables (right panel)
    X = 292; Y = 14
    text((X, Y), "Connections (purpose)", 2.6, "start", w="bold", paper=True); Y += 4
    for cat, col in PURPOSE_COL.items():
        B.append(f'<line x1="{X}" y1="{Y - 0.8}" x2="{X + 8}" y2="{Y - 0.8}" stroke="{col}" stroke-width="0.6"/>'); text((X + 10, Y), cat, 1.8, "start", paper=True); Y += 3.0
    text((X, Y), "dashed = flagged (habitat, grade or network gap)", 1.6, "start", fill="#555", paper=True); Y += 3
    text((X, Y), "blue fill = steelhead critical habitat; blue lines = mapped streams", 1.6, "start", fill="#555", paper=True); Y += 5
    for xo, v in zip((0, 12, 27, 42, 54), ("link", "straight m", "network m", "max %", "<=8.33 % m")):
        text((X + xo, Y), v, 1.6, "start", w="bold", paper=True)
    Y += 2.8
    for c in out["connections"]:
        n = c.get("network", {})
        acc = c.get("network_accessible_le_8.33pct_m")
        row = [f"{c['from']}-{c['to']}", f"{c['distance_m']:.0f}", f"{n['length_m']:.0f}" if n else "no link", f"{n['max_grade_pct']:.1f}" if n else "-", f"{acc:.0f}" if acc else "none", "!" if c["flags"] else ""]
        for xo, v in zip((0, 12, 27, 42, 54, 66), row):
            text((X + xo, Y), v, 1.55, "start", fill="#b5452a" if c["flags"] else "#222", paper=True)
        Y += 2.35
    Y += 2; text((X, Y), "Unplaced (no anchor): " + ", ".join(out["summary"]["unplaced"]), 1.6, "start", paper=True); Y += 4
    text((X, Y), "Language by phase", 2.2, "start", w="bold", paper=True); Y += 3
    for ph in out["phases"]:
        rf = ", ".join(f"{a} {b}" for a, b in list(ph["roof_families"].items())[:4])
        text((X, Y), f"Phase {ph['phase']}: {ph['buildings']} bldgs; roofs {rf}"[:78], 1.5, "start", paper=True); Y += 2.3
    # title block
    B.append(f'<rect x="5" y="5" width="{Wp - 10}" height="{Hp - 10}" fill="none" stroke="#222" stroke-width="0.5"/>')
    B.append(f'<rect x="5" y="{Hp - 42}" width="{Wp - 10}" height="37" fill="#faf8f3" stroke="#222" stroke-width="0.35"/>')
    text((9, Hp - 35), "LEMURIA · BLACK MOUNTAIN RANCH", 3.0, "start", w="bold", paper=True)
    text((9, Hp - 30), "Master-plan coherence: program anchors, connections, habitat and access (all phases)", 2.6, "start", w="bold", paper=True)
    s_ = out["summary"]
    for i, t in enumerate([f"{s_['anchors']} site anchors (sites.geojson, proposal/derived - not surveyed); {s_['connections']} connections, {s_['flagged_connections']} flagged.",
                           f"Network: walkable.geojson grade segments (modelled). No accessible (<= 8.33 %) route: {', '.join(s_['connections_without_accessible_route']) or 'none'}."[:150],
                           "Distances are computed; purposes are design intent. Founder vision (all phases) shown; nothing here is placed, approved or permitted.",
                           "Habitat: NOAA/USFWS critical habitat via county; streams: drainage.geojson. VHFHSZ, FEMA and landslide tested per anchor (JSON)."]):
        text((9, Hp - 24 + i * 3.4), t, 1.9, "start", paper=True)
    text((274, Hp - 35), f"Scale 1:{scale} at A3", 2.4, "start", paper=True); text((274, Hp - 30.5), "WGS84 lon/lat, local projection; north up", 2.0, "start", paper=True)
    text((274, Hp - 9), "CONCEPT - NOT A SURVEY OR PERMIT DRAWING", 1.8, "start", w="bold", paper=True)
    text((354, Hp - 33), "MP-001", 5.0, "start", w="bold", paper=True); text((354, Hp - 26), f"Revision {REV}", 2.4, "start", paper=True)
    text((354, Hp - 22), "L06 architecture lane (Claude)", 2.0, "start", paper=True)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wp}mm" height="{Hp}mm" viewBox="0 0 {Wp} {Hp}"><rect width="{Wp}" height="{Hp}" fill="#fff"/>' + "".join(B) + "</svg>")
    (HERE / "MP-001.svg").write_text(svg)


# ------------------------------------------------------------------ markdown
def markdown(out, rec):
    s = out["summary"]
    L = ["# L59 master plan: founder reconciliation and coherence across phases", "",
         "Architecture lane (L06, Claude). Internal review material: nothing is placed, approved or permitted. Every location is a site anchor already in `sites.geojson` "
         "(a siting-model proposal, `authority=proposal`, `evidence=derived`); nothing new is located. Regenerate with `python3 docs/master-plan/l59/masterplan_l59.py --pdf`.", "",
         FR.markdown(rec),
         "## 2. How the places connect (MP-001)", "",
         f"{s['connections']} connections between {s['anchors']} anchors; {s['flagged_connections']} carry a flag. Network: {out['method']['network_nodes']} nodes in {out['method']['network_components']} components "
         f"(largest {out['method']['largest_component_nodes']}).", "",
         "| Link | Purpose | Straight m | Network m | Max grade % | Within 8.33 % | Within 16 % | Steelhead x (existing/new) | Streams x (existing/new) | Flags |", "|---|---|---|---|---|---|---|---|---|---|"]
    for c in out["connections"]:
        n = c.get("network", {})
        L.append(f"| {c['from']}-{c['to']} | {c['purpose']} | {c['distance_m']:.0f} | {n.get('length_m', '-')} | {n.get('max_grade_pct', '-')} | "
                 f"{c.get('network_accessible_le_8.33pct_m') or 'none'} | {c.get('network_fire_le_16pct_m') or 'none'} | {n.get('steelhead_on_existing_roads', '-')}/{n.get('steelhead_on_proposed_drives', '-')} | {n.get('streams_on_existing_roads', '-')}/{n.get('streams_on_proposed_drives', '-')} | {'; '.join(c['flags'])} |")
    L += ["", "### Shared services at each anchor", "", "| Anchor | Elev m | Off network m | Nearest active well m | Wells <= 500 m | SCE line m | Pond m | Steelhead habitat m | VHFHSZ | FEMA | Landslide |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, a in out["anchors"].items():
        v = a["services"]
        L.append(f"| {k} {a['name']} | {a['anchor_elev_m']} | {a['network_snap_m']} | {v['nearest_active_well_m']} | {v['active_wells_within_500m']} | {v['sce_66kv_line_m']} | {v['nearest_pond_m']} | "
                 f"{v['steelhead_critical_habitat_m']} | {'yes' if v['in_vhfhsz'] else 'no'} | {'yes' if v['in_fema_100yr'] else 'no'} | {'yes' if v['in_mapped_landslide'] else 'no'} |")
    L += ["", "Unplaced: " + "; ".join(f"{u['concept']} ({u['candidate_element']})" for u in out["unplaced"]) + ". No distance is given for them.", "",
          "## 3. One language across three phases", "", "| Phase | Track | Buildings | Roof families | Archetypes / massing | Heights m |", "|---|---|---|---|---|---|"]
    for ph in out["phases"]:
        L.append(f"| {ph['phase']} | {ph['track']} | {ph['buildings']} | {', '.join(f'{a} {b}' for a, b in ph['roof_families'].items())} | "
                 f"{', '.join(f'{a} {b}' for a, b in (ph.get('archetypes') or ph.get('massing_types')).items())} | {ph['height_range_m'][0]}-{ph['height_range_m'][1]} |")
    L += ["", f"Materials shared by phase 1 and phase 2 drawings: {', '.join(out['language']['shared_materials_phase1_and_2'])}.", "", "Proposed common rules (for review):", ""]
    L += [f"- {r}" for r in out["language"]["proposed_common_rules"]]
    L += ["", "## Evidence gaps", ""] + [f"- {g}" for g in out["gaps"]] + [""]
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--pdf", action="store_true"); a = ap.parse_args()
    o, r = build(a.pdf); print(json.dumps(o["summary"], indent=1)); print(json.dumps(o["method"]))
