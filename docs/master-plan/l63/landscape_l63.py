"""Task 10: integrated sanctuary landscape concept for the whole ranch, derived from the site pack layers.

Classification uses polygon centroids and line midpoints against the program territories (a concept-level method,
not a survey). Output: landscape-l63.geojson (EPSG:4326), landscape-l63-summary.json, MP-L63-LANDSCAPE.svg/.pdf.
Nothing here places a building."""
import json, math
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
J = lambda f: json.loads((ROOT / f).read_text())
FR = J("pack.json")["frame"]
AC = 4046.8564224


def to_m(lng, lat): return ((lng - FR["origin_lng"]) * FR["metres_per_deg_lng"], (lat - FR["origin_lat"]) * FR["metres_per_deg_lat"])
def rings(g):
    if g["type"] == "Polygon": return [g["coordinates"]]
    if g["type"] == "MultiPolygon": return g["coordinates"]
    return []
def lines(g):
    if g["type"] == "LineString": return [g["coordinates"]]
    if g["type"] == "MultiLineString": return g["coordinates"]
    return []
def area_m2(poly):
    P = np.array([to_m(*p[:2]) for p in poly[0]]); x, y = P[:, 0], P[:, 1]
    a = .5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    for hole in poly[1:]:
        H = np.array([to_m(*p[:2]) for p in hole]); a -= .5 * abs(np.dot(H[:, 0], np.roll(H[:, 1], -1)) - np.dot(H[:, 1], np.roll(H[:, 0], -1)))
    return a
def centroid(poly):
    P = np.array([p[:2] for p in poly[0]]); return P.mean(0)
def pip(pt, ring):
    x, y = pt; ins = False
    for i in range(len(ring)):
        (x0, y0), (x1, y1) = ring[i][:2], ring[i - 1][:2]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-15) + x0: ins = not ins
    return ins
def length_m(line): P = np.array([to_m(*p[:2]) for p in line]); return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def main():
    prog = J("program.geojson")["features"]; terr = {f["properties"]["letter"]: f for f in prog}
    def territory(pt):
        for k, f in terr.items():
            if any(pip(pt, poly[0]) for poly in rings(f["geometry"])): return k
        return None
    parcels = [f for f in J("county.geojson")["features"] if f["properties"]["layer"] == "parcel"]
    def on_ranch(pt): return any(pip(pt, poly[0]) for f in parcels for poly in rings(f["geometry"]))
    hab = J("habitat.geojson")["features"]; dr = J("drainage.geojson")["features"]; hz = J("hazards.geojson")["features"]
    wk = J("walkable.geojson")["features"]; wa = J("water.geojson")["features"]; be = J("benches.geojson")["features"]; co = J("contours.geojson")["features"]
    sites = J("sites.geojson")["features"]
    slides = [poly for f in hz if f["properties"]["layer"] == "landslide" for poly in rings(f["geometry"])]
    crit = [poly for f in hab if f["properties"]["layer"] == "critical_habitat" for poly in rings(f["geometry"])]
    arch = [poly for f in hab if f["properties"]["layer"] == "archaeological_sensitivity" for poly in rings(f["geometry"])]
    def in_any(pt, polys): return any(pip(pt, p[0]) for p in polys)
    out = []; acres = defaultdict(float); lens = defaultdict(float)
    ZONE = {"MRI": ("riparian", "Riparian woodland: protect; 30-50 m stream buffers; no structures, no new dams"),
            "COW": ("oak_woodland", "Coast live oak woodland: conserve; trails only; acorn-sourced regeneration and understory restoration"),
            "MCH": ("chaparral", "Mixed chaparral: conservation habitat; fuel-managed edges only where they protect buildings"),
            "CRC": ("chaparral", "Chamise-redshank chaparral: conservation habitat; fire-managed edges"),
            "CSC": ("coastal_scrub", "Coastal sage scrub: conserve and restore; pollinator habitat"),
            "AGS": ("grassland", "Annual grassland: managed rotational grazing and native bunchgrass restoration; fire fuel control"),
            "CRP": ("cropland", "Existing cropland: regenerative cropping and orchards"), "URB": ("developed", "Existing developed land"),
            "WAT": ("water", "Open water: protect")}
    for f in hab:
        p = f["properties"]
        if p["layer"] != "vegetation": continue
        for poly in rings(f["geometry"]):
            c = centroid(poly)
            if not on_ranch(c): continue
            z, why = ZONE.get((p.get("whr_type") or "").strip(), ("unclassified", "Unclassified vegetation: survey first"))
            t = territory(c)
            if z == "grassland" and t in ("H", "I", "Q", "N"): z, why = "agroforestry", "Grassland in an agricultural territory: silvopasture and food-forest candidate (see benches)"
            if in_any(c, crit): z, why = "critical_habitat", "Critical habitat (California red-legged frog): protect; no disturbance; biologist-led"
            a = area_m2(poly) / AC; acres[z] += a
            out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="landscape_zone", zone=z, rule=why, territory=t, acres=round(a, 2), source_whr=p.get("whr_type"), authority="proposal", evidence="concept")))
    # corridors along streams and ridgelines
    for f in dr:
        p = f["properties"]
        for ln in lines(f["geometry"]):
            mid = ln[len(ln) // 2][:2]
            if not on_ranch(mid): continue
            buf = {1: 15, 2: 30, 3: 50}[p["class"]]; L = length_m(ln); lens["stream_corridor_m"] += L
            out.append(dict(type="Feature", geometry={"type": "LineString", "coordinates": ln}, properties=dict(layer="habitat_corridor", kind="stream", stream_class=p["class"], buffer_each_side_m=buf,
                            rule="Habitat corridor: no structures or grading inside the buffer; native riparian planting; crossings only by clear-span bridges (see L63-LP-08)", length_m=round(L), authority="proposal", evidence="concept")))
    for f in hab:
        if f["properties"]["layer"] == "ridgeline":
            for ln in lines(f["geometry"]):
                L = length_m(ln); lens["ridge_corridor_m"] += L
                out.append(dict(type="Feature", geometry={"type": "LineString", "coordinates": ln}, properties=dict(layer="habitat_corridor", kind="ridgeline", buffer_each_side_m=60,
                                rule="Ridgeline corridor and view protection (county ridgeline): no buildings on the skyline; dark-sky core", length_m=round(L), authority="proposal", evidence="concept")))
    ff = []
    # trails and accessible routes
    for f in wk:
        p = f["properties"]
        if p.get("layer") == "path":
            for ln in lines(f["geometry"]):
                L = length_m(ln); k = "trail" if p.get("walkable") else "steep_path"; lens[k + "_m"] += L
                out.append(dict(type="Feature", geometry={"type": "LineString", "coordinates": ln}, properties=dict(layer="trail", kind=k, name=p.get("name"), max_grade_pct=p.get("max_grade_pct"), length_m=round(L),
                                rule="Trail on existing alignment; natural surface; closed seasonally where it crosses habitat corridors", authority="proposal", evidence="concept")))
        elif p.get("layer") == "grade_segment" and "≤ 5" in str(p.get("access_class")):
            for ln in lines(f["geometry"]):
                L = length_m(ln); lens["accessible_route_m"] += L
                out.append(dict(type="Feature", geometry={"type": "LineString", "coordinates": ln}, properties=dict(layer="trail", kind="accessible_route", grade_pct=p.get("grade_pct"), length_m=round(L),
                                rule="Accessible route candidate (running grade ≤ 5 %): firm, stable 1.5 m path with passing places", authority="proposal", evidence="concept")))
    # water: protect existing, add cisterns at territory anchors, no in-stream dams
    for f in wa:
        p = f["properties"]
        if p["layer"] == "wetland":
            for poly in rings(f["geometry"]):
                c = centroid(poly)
                if on_ranch(c): out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="water_system", kind=p.get("kind"), rule="Existing wetland or pond: protect with a 30 m planted buffer; no fill", authority="proposal", evidence="concept")))
    for f in sites:
        p = f["properties"]
        if p.get("anchor") and p.get("letter") not in ("R",):
            out.append(dict(type="Feature", geometry={"type": "Point", "coordinates": p["anchor"]}, properties=dict(layer="water_system", kind="cistern_cluster", territory=p["letter"],
                            rule="Rainwater cisterns serving this territory's roofs; fire reserve kept full first (VCFD); overflow to rain gardens, never to stream channels directly", authority="proposal", evidence="concept")))
    # accessible community spaces near arrival
    sp = J("pack.json")["spawn"]; spm = to_m(sp["lng"], sp["lat"])
    for f in be:
        for poly in rings(f["geometry"]):
            c = centroid(poly); cm = to_m(*c); t = territory(c)
            if t in ("L", "J", "P", "C", "D") and math.dist(cm, spm) < 2000:
                a = area_m2(poly) / AC; acres["accessible_community"] += a
                out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="community_space", territory=t, acres=round(a, 2), distance_to_arrival_m=round(math.dist(cm, spm)),
                                rule="Accessible community landscape: gentle bench within 2 km of arrival; gathering lawns, shade groves, sensory and teaching gardens; accessible routes to it", authority="proposal", evidence="concept")))
    # cultural and archaeological sensitivity
    for poly in arch:
        out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="cultural_care", rule="Archaeologically sensitive: no ground disturbance before archaeological survey and tribal consultation", authority="proposal", evidence="concept")))
    # conservation sanctuary territory
    R = terr["R"]; acres["conservation_territory_R"] = R["properties"]["acres"]
    for poly in rings(R["geometry"]):
        out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="conservation_core", territory="R", rule="Conservation Sanctuary core: habitat first, dark-sky core, low-impact trails, cells and viewpoints only where the habitat survey allows", authority="proposal", evidence="concept")))
    ranch_ac = sum(f["properties"].get("acres_gis") or 0 for f in parcels)
    # raster accounting on a 15 m grid inside the parcel rings, so zone areas add up to the ranch
    from matplotlib.path import Path as MP_
    bb = J("pack.json")["aoi"]["bbox"]; gx0, gy0 = to_m(bb[0], bb[1]); gx1, gy1 = to_m(bb[2], bb[3]); st = 15.
    xs = np.arange(gx0 + st / 2, gx1, st); ys = np.arange(gy0 + st / 2, gy1, st); X, Y = np.meshgrid(xs, ys); G = np.stack([X.ravel(), Y.ravel()], 1)
    def mask(polys):
        m = np.zeros(len(G), bool)
        for poly in polys:
            R_ = np.array([to_m(*p[:2]) for p in poly[0]]); bbm = (G[:, 0] >= R_[:, 0].min()) & (G[:, 0] <= R_[:, 0].max()) & (G[:, 1] >= R_[:, 1].min()) & (G[:, 1] <= R_[:, 1].max())
            if bbm.any(): m[bbm] |= MP_(R_).contains_points(G[bbm])
        return m
    on = mask([poly for f in parcels for poly in rings(f["geometry"])])
    zone_of = np.full(len(G), "unclassified", object)
    for f in hab:
        p = f["properties"]
        if p["layer"] != "vegetation": continue
        z = ZONE.get((p.get("whr_type") or "").strip(), ("unclassified", ""))[0]
        if z == "unclassified": continue
        mm = mask(rings(f["geometry"])) & (zone_of == "unclassified"); zone_of[mm] = z
    tcode = np.full(len(G), "", object)
    for k, f in terr.items(): tcode[mask(rings(f["geometry"])) & (tcode == "")] = k
    bench = mask([poly for f in be for poly in rings(f["geometry"])]); slide = mask(slides); critm = mask(crit); archm = mask(arch)
    zone_of[critm] = "critical_habitat"
    cell = st * st / AC
    ra = {z: round(float(((zone_of == z) & on).sum() * cell), 1) for z in sorted(set(zone_of[on]))}
    ffm = on & bench & ~slide & ~critm & np.isin(tcode, ["H", "I", "Q", "L", "N", "B", "P", "J"]) & np.isin(zone_of, ["grassland", "cropland", "unclassified", "coastal_scrub", "agroforestry"])
    comm = on & bench & ~slide & np.isin(tcode, ["L", "J", "P", "C", "D"])
    raster = dict(grid_m=st, ranch_acres=round(float(on.sum() * cell), 1), zones=ra, food_forest_candidate=round(float(ffm.sum() * cell), 1),
                  accessible_community_candidate=round(float(comm.sum() * cell), 1), on_landslide=round(float((on & slide).sum() * cell), 1),
                  archaeologically_sensitive=round(float((on & archm).sum() * cell), 1), conservation_territory_R=round(float((on & (tcode == "R")).sum() * cell), 1),
                  bench_under_20pct=round(float((on & bench).sum() * cell), 1))
    # food-forest output: benches that hold candidate cells (area from the raster)
    for f in be:
        for poly in rings(f["geometry"]):
            mm = mask([poly]) & ffm
            a = float(mm.sum() * cell)
            if a >= 1.0:
                ff.append(poly)
                out.append(dict(type="Feature", geometry={"type": "Polygon", "coordinates": poly}, properties=dict(layer="food_forest", acres_candidate=round(a, 1),
                                rule="Food forest / agroforestry candidate cells inside this bench (slope under 20 %, agricultural or village territory, not landslide, not critical habitat, not oak woodland or riparian): seven-layer guilds and keyline swales", authority="proposal", evidence="concept")))
    # keyline swales: contour runs inside food-forest benches
    for f in co:
        for ln in lines(f["geometry"]):
            run = []
            for pt in ln + [None]:
                if pt is not None and any(pip(pt[:2], p[0]) for p in ff): run.append(pt); continue
                if len(run) >= 3:
                    L = length_m(run); lens["keyline_swale_m"] += L
                    out.append(dict(type="Feature", geometry={"type": "LineString", "coordinates": run}, properties=dict(layer="water_system", kind="keyline_swale", elev_m=f["properties"]["elev_m"], length_m=round(L),
                                    rule="On-contour swale and berm to slow and sink run-off into the food forest; spillways to the next swale; no swales on mapped landslides", authority="proposal", evidence="concept")))
                run = []
    summ = dict(schema="bm-landscape-concept/1", revision="L63", status="Concept landscape strategy. Not a survey, not a permit plan, nothing placed.",
                area_basis=dict(county_gis_acres=round(ranch_ac, 1), county_roll_acres=3380.2, brief_acres="~3,600 (not matched by the 63 parcels in the pack; see L63-D30)"),
                method="Vegetation polygons, benches and lines classified by centroid or midpoint against program territories and the 63 parcel rings; areas by shoelace in the pack frame.",
                acres=raster, acres_by_centroid_polygons={k: round(v, 1) for k, v in sorted(acres.items())}, lengths_m={k: round(v) for k, v in sorted(lens.items())},
                hazards=dict(fire="The pack maps a CAL FIRE Very High Fire Hazard Severity Zone (SRA); every built territory needs fuel-managed edges, access and water storage (L59-D11).",
                             landslide="Mapped landslide deposits are excluded from food forests and swales.", critical_habitat="California red-legged frog critical habitat is protected with no disturbance."),
                principles=["Habitat first: conservation core, riparian and ridge corridors connect the Conservation Sanctuary to the valley.",
                            "Water slowly: keyline swales, rain gardens and cisterns; no in-stream dams; wetlands buffered.",
                            "Food where the land is gentle: food forests only on benches under 20 % slope in agricultural and village territories.",
                            "Everyone can arrive: accessible routes ≤ 5 % and accessible community landscapes near the arrival point.",
                            "Fire-wise: grazing and fuel-managed edges around built territories; non-combustible 1.5 m zones at every building.",
                            "Cultural care: archaeologically sensitive land is left undisturbed until surveyed with tribal consultation."],
                features=len(out))
    (HERE / "landscape-l63.geojson").write_text(json.dumps(dict(type="FeatureCollection", name="lemuria-sanctuary-landscape-l63", crs="EPSG:4326", features=out), separators=(",", ":")))
    (HERE / "landscape-l63-summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    draw_map(out, parcels, terr, summ, cells=dict(ff=G[ffm], comm=G[comm & ~ffm], st=st))
    return summ


def draw_map(feats, parcels, terr, summ, cells=None):
    bb = J("pack.json")["aoi"]["bbox"]; x0, y0 = to_m(bb[0], bb[1]); x1, y1 = to_m(bb[2], bb[3])
    W, Hh = 600, 600 * (y1 - y0) / (x1 - x0); s = W / (x1 - x0); ox, oy = 14, 40
    def P(lng, lat):
        x, y = to_m(lng, lat); return ox + (x - x0) * s, oy + Hh - (y - y0) * s
    def path(r): return "M " + " L ".join(f"{a:.2f} {b:.2f}" for a, b in (P(*p[:2]) for p in r)) + " Z"
    def pl(r): return " ".join(f"{a:.2f},{b:.2f}" for a, b in (P(*p[:2]) for p in r))
    col = {"riparian": "#6f9f8a", "oak_woodland": "#7f9a5f", "chaparral": "#a9a274", "coastal_scrub": "#c2b98a", "grassland": "#e3dcae", "agroforestry": "#d6c98a", "cropland": "#e8d79c",
           "developed": "#cfc8bd", "water": "#9cc3d0", "critical_habitat": "#5c8796", "unclassified": "#eeeae0"}
    el = [f'<rect width="841" height="594" fill="#fff"/>', f'<text x="14" y="22" font-size="8" font-weight="bold" font-family="Helvetica">LEMURIA SANCTUARY LANDSCAPE CONCEPT · BLACK MOUNTAIN RANCH (L63-06)</text>',
          f'<text x="14" y="31" font-size="3.4" font-family="Helvetica">Whole-ranch strategy from the site pack: habitat corridors, food forests, trails, water systems, conservation zones and accessible community spaces. Concept only; nothing placed.</text>']
    clip = "".join(f'<path d="{path(poly[0])}"/>' for f in parcels for poly in rings(f["geometry"]))
    el.append(f'<clipPath id="ranch">{clip}</clipPath><g clip-path="url(#ranch)">')
    for f in feats:
        p = f["properties"]
        if p["layer"] == "landscape_zone": el.append(f'<path d="{path(f["geometry"]["coordinates"][0])}" fill="{col.get(p["zone"], "#eee")}" stroke="none" opacity=".9"/>')
    for f in feats:
        p = f["properties"]
        if p["layer"] == "conservation_core": el.append(f'<path d="{path(f["geometry"]["coordinates"][0])}" fill="none" stroke="#2f5d3a" stroke-width=".9" stroke-dasharray="3 1.5"/>')
        elif p["layer"] in ("food_forest", "community_space"): pass
        elif p["layer"] == "cultural_care": el.append(f'<path d="{path(f["geometry"]["coordinates"][0])}" fill="url(#hatch)" stroke="#7a3e8a" stroke-width=".25"/>')
    cw = cells["st"] * s
    for key, c in (("ff", "#c9a227"), ("comm", "#d9822b")):
        for x, y in cells[key]:
            X, Y = ox + (x - x0) * s - cw / 2, oy + Hh - (y - y0) * s - cw / 2
            el.append(f'<rect x="{X:.2f}" y="{Y:.2f}" width="{cw + .05:.2f}" height="{cw + .05:.2f}" fill="{c}"/>')
    el.append('</g>')
    for f in feats:
        p = f["properties"]; g = f["geometry"]
        if p["layer"] == "habitat_corridor":
            w = (p["buffer_each_side_m"] * 2) * s
            c = "#3d7fa6" if p["kind"] == "stream" else "#6b4f9c"
            el.append(f'<polyline points="{pl(g["coordinates"])}" fill="none" stroke="{c}" stroke-opacity=".28" stroke-width="{w:.2f}" stroke-linecap="round"/>')
            el.append(f'<polyline points="{pl(g["coordinates"])}" fill="none" stroke="{c}" stroke-width=".25"/>')
        elif p["layer"] == "water_system" and p["kind"] == "keyline_swale":
            el.append(f'<polyline points="{pl(g["coordinates"])}" fill="none" stroke="#1f5f8b" stroke-width=".3"/>')
        elif p["layer"] == "trail":
            c, w, d = {"trail": ("#b3261e", .35, "1.2 .7"), "steep_path": ("#b3261e", .2, ".4 .6"), "accessible_route": ("#111", .55, "")}[p["kind"]]
            el.append(f'<polyline points="{pl(g["coordinates"])}" fill="none" stroke="{c}" stroke-width="{w}" {"stroke-dasharray=" + chr(34) + d + chr(34) if d else ""}/>')
        elif p["layer"] == "water_system" and g["type"] == "Point":
            X, Y = P(*g["coordinates"]); el.append(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="1.6" fill="#1f5f8b"/><text x="{X + 2:.2f}" y="{Y - 1.5:.2f}" font-size="2.6" font-family="Helvetica">{p["territory"]}</text>')
        elif p["layer"] == "water_system" and g["type"] == "Polygon":
            el.append(f'<path d="{path(g["coordinates"][0])}" fill="#9cc3d0" stroke="#1f5f8b" stroke-width=".2"/>')
    for f in parcels:
        for poly in rings(f["geometry"]): el.append(f'<path d="{path(poly[0])}" fill="none" stroke="#1d1b18" stroke-width=".15"/>')
    for k, f in terr.items():
        for poly in rings(f["geometry"])[:1]:
            c = centroid(poly); X, Y = P(*c); el.append(f'<text x="{X:.1f}" y="{Y:.1f}" font-size="4.2" font-weight="bold" fill="#1d1b18" opacity=".7" text-anchor="middle" font-family="Helvetica">{k}</text>')
    # legend
    lx, ly = 630, 45
    items = [("Oak woodland", col["oak_woodland"]), ("Riparian", col["riparian"]), ("Chaparral", col["chaparral"]), ("Coastal sage scrub", col["coastal_scrub"]), ("Grassland (grazing, restoration)", col["grassland"]),
             ("Agroforestry candidate", col["agroforestry"]), ("Critical habitat (red-legged frog)", col["critical_habitat"]), ("Food forest on benches &lt; 20 %", "#c9a227"), ("Accessible community landscape", "#d9822b")]
    el.append(f'<text x="{lx}" y="{ly}" font-size="4" font-weight="bold" font-family="Helvetica">LEGEND</text>')
    for i, (n, c) in enumerate(items):
        el.append(f'<rect x="{lx}" y="{ly + 4 + i * 6}" width="8" height="4" fill="{c}"/><text x="{lx + 11}" y="{ly + 7.3 + i * 6}" font-size="3" font-family="Helvetica">{n}</text>')
    yy = ly + 4 + len(items) * 6 + 3
    for n, sty in (("Stream corridor (buffer drawn to scale)", 'stroke="#3d7fa6" stroke-width="2.5" stroke-opacity=".4"'), ("Ridgeline corridor", 'stroke="#6b4f9c" stroke-width="2.5" stroke-opacity=".4"'),
                   ("Keyline swale", 'stroke="#1f5f8b" stroke-width=".5"'), ("Trail on existing path", 'stroke="#b3261e" stroke-width=".6" stroke-dasharray="1.2 .7"'),
                   ("Accessible route ≤ 5 %", 'stroke="#111" stroke-width=".8"'), ("Conservation Sanctuary core (R)", 'stroke="#2f5d3a" stroke-width=".9" stroke-dasharray="3 1.5"')):
        el.append(f'<line x1="{lx}" y1="{yy}" x2="{lx + 8}" y2="{yy}" {sty}/><text x="{lx + 11}" y="{yy + 1.2}" font-size="3" font-family="Helvetica">{n}</text>'); yy += 6
    yy += 4; el.append(f'<text x="{lx}" y="{yy}" font-size="4" font-weight="bold" font-family="Helvetica">AREAS (acres)</text>'); yy += 5
    for k, v in {**summ["acres"]["zones"], **{x: summ["acres"][x] for x in ("food_forest_candidate", "accessible_community_candidate", "conservation_territory_R", "on_landslide", "archaeologically_sensitive")}}.items(): el.append(f'<text x="{lx}" y="{yy}" font-size="3" font-family="Helvetica">{k.replace("_", " ")}: {v:,.1f}</text>'); yy += 4.2
    yy += 2; el.append(f'<text x="{lx}" y="{yy}" font-size="4" font-weight="bold" font-family="Helvetica">LENGTHS (km)</text>'); yy += 5
    for k, v in summ["lengths_m"].items(): el.append(f'<text x="{lx}" y="{yy}" font-size="3" font-family="Helvetica">{k.replace("_m", "").replace("_", " ")}: {v / 1000:,.1f}</text>'); yy += 4.2
    yy += 3
    for t in (f"Ranch: {summ['area_basis']['county_gis_acres']:,} ac (county GIS; {summ['acres']['ranch_acres']:,} on the 15 m grid); the brief's ~3,600 ac is not matched (L63-D30).", "North up. Scale bar 1 km. Frame: pack.json.", "CONCEPT ONLY. Not a survey; nothing placed."):
        el.append(f'<text x="{lx}" y="{yy}" font-size="2.7" font-family="Helvetica">{t}</text>'); yy += 4
    bx, by = 20, oy + Hh + 8; k = 1000 * s
    el.append(f'<rect x="{bx}" y="{by}" width="{k:.2f}" height="1.5" fill="#111"/><text x="{bx}" y="{by - 1}" font-size="3" font-family="Helvetica">0</text><text x="{bx + k:.2f}" y="{by - 1}" font-size="3" font-family="Helvetica">1 km</text>')
    defs = '<defs><pattern id="hatch" width="2" height="2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="2" stroke="#7a3e8a" stroke-width=".35"/></pattern></defs>'
    (HERE / "MP-L63-LANDSCAPE.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="841mm" height="594mm" viewBox="0 0 841 594">{defs}' + "".join(el) + "</svg>")


if __name__ == "__main__":
    s = main(); print(json.dumps(s["acres"], ensure_ascii=False), json.dumps(s["lengths_m"]), s["features"])
