"""Build the L63 collection: per concept a specification, GLB, plan DXF, render jobs and two A1 sheets.

python3 build_l63.py            # specs, models, DXF, sheets, index (renders referenced if present)
python3 build_l63.py --renders  # also write render scenes and views to out/ (run render_l63.sh afterwards)
"""
import hashlib, json, math, sys, re
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_l63 import MATERIALS, PHI, area, centroid, ccw
from plan_l63 import Design, build3d, plan_data, LEVEL_Z, x_furnish
import drawings_l63 as DR
import concepts_l63 as CO

HERE = Path(__file__).resolve().parent; MP = HERE.parent; OUT = HERE / "out"
CATS = {"sacred_residence": "Sacred geometry residences", "luxury_estate": "Luxury regenerative estates", "eco_village": "Eco-village and community housing",
        "sanctuary": "Sanctuaries and meditation spaces", "wellness": "Wellness and retreat", "community": "Community and education",
        "agriculture": "Agriculture and greenhouses", "landscape_pavilion": "Landscape pavilions and viewpoints"}
PROGRAM = {f["properties"]["letter"]: f["properties"] for f in json.loads((MP.parents[1] / "program.geojson").read_text())["features"]}
STATUS = "CONCEPT DESIGN. Not placed, not permit-ready, not structurally certified, not engineered. For founder review and modelling only."
H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def folder(c): return HERE / "concepts" / c["category"] / (c["aid"].lower() + "-" + slug(c["name"]))


# ------------------------------------------------------------------ derived text
def roof_area(D):
    a = 0.
    for rf in D.roofs:
        if rf["kind"] == "facets":
            for f in rf["facets"]:
                f = np.asarray(f); a += area(f[:, :2])
        elif rf["kind"] in ("dome",): a += math.pi * rf["r"] ** 2
        elif rf["kind"] == "vault": a += rf["L"] * rf["W"]
        elif rf["kind"] == "slab": a += area(rf["poly"])
    return a


def glazing_by_orientation(D, PD):
    out = {"N": [0., 0.], "E": [0., 0.], "S": [0., 0.], "W": [0., 0.]}
    for w in PD["walls"]:
        if not w["ext"]: continue
        p, q = np.array(w["p"]), np.array(w["q"]); d = q - p; L = np.linalg.norm(d)
        n = np.array([d[1], -d[0]]) / L  # outward normal (room on the left)
        ang = math.degrees(math.atan2(n[0], n[1])) % 360  # azimuth from north
        k = "N" if ang < 45 or ang >= 315 else "E" if ang < 135 else "S" if ang < 225 else "W"
        out[k][0] += L * (w["z1"] - w["z0"])
        out[k][1] += sum((o["s1"] - o["s0"]) * (o["head"] - o["sill"]) for o in w["openings"] if o["kind"] in ("window", "glazing", "glass", "clerestory"))
    return {k: dict(wall_m2=round(v[0], 1), glazing_m2=round(v[1], 1), ratio=round(v[1] / v[0], 2) if v[0] else 0) for k, v in out.items()}


def accessibility(D, PD, c):
    lv = sorted({r["level"] for r in D.rooms if r["kind"] in ("room", "walled", "open")})
    doors = [d for d in PD["doors"]]; narrow = [d for d in doors if d["s1"] - d["s0"] < .915]
    names = " ".join(r["name"].lower() for r in D.rooms)
    t = ["Step-free arrival: finished floor at +0.00 with the surrounding grade at -0.15; the approach is graded at 1:20 or flatter, with a level 1.5 × 1.5 m landing outside each entrance and flush thresholds (13 mm max)."]
    t.append(f"Door clear widths: {len(doors)} doors drawn, all ≥ 915 mm" + ("." if not narrow else f"; {len(narrow)} below 915 mm must be widened."))
    if len(lv) > 1 and "ramp" not in c.get("geometry", "").lower():
        t.append("Upper level is reached by stair as drawn; an accessible route to it needs a platform lift (space to be reserved beside the stair), or the ground level must hold a complete accessible suite (bed, bath with roll-in shower, kitchen).")
    if "ramp" in c.get("geometry", "").lower(): t.append("Vertical circulation is by ramp at 1:14 (under the 1:12 maximum) with level landings at least every 760 mm of rise, handrails both sides and 1.5 m clear width.")
    if any(k in names for k in ("bath", "wc", "washroom")): t.append("At least one bathroom on the entry level is planned for a 1.5 m turning circle and a roll-in shower; grab-bar blocking in all bathroom walls.")
    if c["category"] in ("sanctuary", "community", "wellness"): t.append("Public use: CBC Chapter 11B applies (accessible parking, routes, seating spaces, assistive listening where amplified).")
    if c["category"] == "landscape_pavilion": t.append("Paths to the structure in stabilised DG or paving, firm and stable, 1.5 m wide, running slope ≤ 1:20 and cross slope ≤ 2 %; a wheelchair space beside each bench.")
    if c.get("access"): t.append(c["access"])
    return t


def regulatory(D, c):
    t = ["Ventura County Non-Coastal Zoning Ordinance: the use must be permitted in the zone of the parcel finally chosen (OS, AE or RA zones occur on the ranch), with height, setbacks and lot coverage checked (see L60-D14 on the OS height standard).",
         "California Building Standards Code, Title 24: CBC or CRC as applicable, Part 6 energy (Title 24 energy compliance), Part 11 CALGreen.",
         "Wildland-urban interface: CBC Chapter 7A / CRC R337 ignition-resistant construction; the site pack maps a CAL FIRE Very High Fire Hazard Severity Zone (State Responsibility Area) on the ranch, to be confirmed for the chosen parcel. Defensible space zones 0 (0-1.5 m), 1 (to 9 m) and 2 (to 30 m).",
         "Ventura County Fire: fire apparatus access, turnarounds and water supply for firefighting (see L59-D11).",
         "Structural: licensed structural engineer for gravity and lateral design (Southern California is a high-seismic region; design category to be set by site class).",
         "Geotechnical: soils report and slope stability; landslide deposits are mapped on parts of the ranch (pack hazards layer).",
         "Water and wastewater: Ventura County Environmental Health for wells and onsite wastewater treatment (OWTS); rainwater and greywater systems to Title 24 Part 5 plumbing code.",
         "CEQA environmental review for any discretionary permit; biological survey before siting (habitat layer); oak protection under the county tree ordinance (see L59-D12).",
         "Outdoor lighting: shielded, warm-colour fixtures; check the county's Ojai Valley outdoor lighting rules (dark sky)."]
    mats = set(c["materials"])
    if "rammed_earth" in mats: t.append("Rammed earth is an alternative material: engineering per CBC 104.11 / CRC R104.11, mix testing and reinforcement by the engineer.")
    if "cob" in mats: t.append("Earth plaster over straw bale or cob: CRC Appendix AS (straw bale) or AU (cob) as applicable.")
    if "sedum" in mats: t.append("Green roofs: saturated load in the structural design, root barrier and waterproofing warranty; irrigation only for establishment.")
    if D.pools: t.append("Pools and ponds: California Swimming Pool Safety Act barriers for residential pools; public pools under Title 24 Chapter 3B and county health permits; natural pools need a water-quality plan.")
    if any(rf["kind"] in ("dome", "vault") for rf in D.roofs): t.append("Shell or vault roofs: special structural review of buckling, thrust and connections.")
    if c["category"] in ("sanctuary", "community", "wellness") and D.gfa() > 50:
        t.append("Assembly or public occupancy: occupant load, exits and travel distances, fire alarm and, where required, automatic sprinklers.")
    if c["category"] == "agriculture": t.append("Agricultural buildings: classification as agricultural (CBC Appendix C or county exemption) versus occupied workplace; see L59-D10 on buildings over 15 ft.")
    if "Arroyo" in c["name"] or "arroyo" in c["function"]: t.append("Stream crossing: hydraulic study, CDFW Lake and Streambed Alteration Agreement (Fish and Game Code 1602), and possibly Clean Water Act permits.")
    if c.get("cultural"): t.append("Cultural review: " + c["cultural"])
    return t


def environment(D, c, glz):
    ra = roof_area(D); rain = ra * .5 * .8
    t = [f"Sun: at 34.4° N the noon sun stands at 79° in June and 32° in December. A 0.9 m eave fully shades 2.4 m-tall south glass at summer noon and lets winter sun reach about 2 m into the room.",
         f"Glazing (window-to-wall by orientation): N {glz['N']['ratio']}, E {glz['E']['ratio']}, S {glz['S']['ratio']}, W {glz['W']['ratio']}. West glass should get external shading (screens or deciduous planting).",
         f"Rain: about {ra:.0f} m² of roof; at roughly 500 mm a year (to be confirmed from site records) and 80 % capture that is about {rain:.0f} m³ a year for a cistern (fire reserve first).",
         "Ventilation: cross ventilation through opposite openings; high openings (lantern, clerestory or ridge) for stack ventilation on hot days.",
         "Energy: all-electric with heat pumps, rooftop or ground-mounted PV on the microgrid (Energy & Tech Infrastructure), and battery storage; no gas.",
         "Materials: low embodied carbon first (earth, timber, lime); local stone; no PVC cladding; non-combustible within 1.5 m of every wall."]
    if "rammed_earth" in c["materials"] or "cob" in c["materials"]: t.append("Thermal mass: earth walls even out the large daily temperature swing of the valley; insulate where heated rooms face north.")
    if "sedum" in c["materials"]: t.append("Living roofs slow run-off, cool the roof and give pollinator habitat.")
    return t


def modelling(D, c, files):
    t = [f"Import {files['glb']} (glTF 2.0, metres, Y-up; plan frame X east, Y north, Z up, glTF = (x, z, -y)). Object names carry bm_component tags (wall, floor, roof, column, stair, pool, terrace, planting, detail).",
         "Rebuild in Blender from the specification if preferred: every dimension and parameter is in this file; keep the setting-out rule exact (do not adjust radii, angles or ratios to fit).",
         "Replace the procedural render materials with PBR materials matching each specification (ambientCG or Poly Haven CC0); keep material keys in object custom properties.",
         "Add what the concept model omits: door leaves and hardware, mullion profiles, gutters and downpipes, fascia details, furniture, lighting.",
         "Budgets: LOD0 ≤ 400 k triangles for estates and halls (≤ 150 k for houses and pavilions); LOD1 at 25 %; collision mesh of walls and floors only.",
         "Do not place the asset on the terrain: hand it to L02 for siting; keep the origin at the plan origin of this file.",
         "Deliver back: .blend hash, GLB/LOD/collision hashes, triangle counts, bounds in metres, renders as PNG with the source commit."]
    if any(rf["kind"] == "dome" for rf in D.roofs): t.append("Domes are modelled as spherical caps with 40 segments; use at least 128 and a real rib or gridshell pattern in production.")
    if D.extra: t.append("Ramps, pergolas, seat rings and decks are generated as simple solids; model their real members (stringers, rafters, balusters) at final size.")
    return t


def placement(c):
    p = PROGRAM.get(c["territory"], {})
    return (f"UNPLACED. Candidate program territory {c['territory']} - {p.get('name', '?')} (program.geojson), for L02 to test against terrain, hazards, habitat, zoning and fire access. "
            "No parcel, coordinates or orientation are fixed; the drawings assume the front faces south.")


# ------------------------------------------------------------------ dedup against the existing 47 types
def existing_descriptors():
    idx = json.loads((MP / "l61/production-index-l61.json").read_text()); out = []
    for r in idx["rows"]:
        p = json.loads((MP / "l61" / r["production"]).read_text())
        polys = [rm["poly_m"] for f in p["floors"] for rm in f["rooms"]]
        out.append(dict(type=r["type"].split("/")[-1], desc=descriptor(polys, sum(rm["area_m2"] for rm in p["rooms"]))))
    return out


def descriptor(polys, gfa):
    A = np.array([q for pp in polys for q in pp], float); mn, mx = A.min(0), A.max(0); w, h = mx - mn
    hull = convex_hull(A); ha = area(hull); per = sum(np.linalg.norm(np.array(hull[i]) - np.array(hull[i - 1])) for i in range(len(hull)))
    return dict(gfa=round(gfa, 1), aspect=round(max(w, h) / max(min(w, h), .1), 2), compact=round(4 * math.pi * ha / per ** 2, 3), rooms=len(polys))


def convex_hull(P):
    P = sorted(map(tuple, P))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def ddist(a, b):
    return math.sqrt((math.log((a["gfa"] + 10) / (b["gfa"] + 10))) ** 2 + (math.log(a["aspect"] / b["aspect"])) ** 2 + (4 * (a["compact"] - b["compact"])) ** 2 + (math.log((a["rooms"] + 1) / (b["rooms"] + 1)) / 2) ** 2)


# ------------------------------------------------------------------ camera views
def views(D, M):
    (x0, y0), (x1, y1) = D.footprint_bbox(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hz = D.max_height()
    ext = max(x1 - x0, y1 - y0, 8); R = ext * 1.0 + 6; a = math.radians(212)
    hero = dict(pos=(cx + R * math.sin(a), cy + R * math.cos(a), max(1.7, ext * .2 + 1.2)), target=(cx, cy, max(1.2, hz * .35)), fov=42, sun=(238, 30), sunI=4.2)
    main = next((r for r in D.rooms if r["id"] == getattr(D, "main", None)), None) or max(D.rooms, key=lambda r: area(r["poly"]))
    mc = np.array(centroid(main["poly"])); z = LEVEL_Z[main["level"]]
    P = np.array(main["poly"]); span = P.max(0) - P.min(0)
    eye = mc + np.array([0, min(span[1] * .32, 4.0)]); tgt = mc + np.array([0, -span[1]])
    interior = dict(pos=(eye[0], eye[1], z + 1.55), target=(tgt[0], tgt[1], z + 1.35), fov=74, sun=(200, 34), sunI=4.6)
    # orthographic-like south elevation
    W = (x1 - x0) * 1.12 + 4; Hh = hz * 1.25 + 2; dist = 4000.
    elev = dict(pos=(cx, cy - dist, hz * .45), target=(cx, cy, hz * .45), fov=math.degrees(2 * math.atan(W * 10 / 16 / 2 / dist)), sun=(205, 36), sunI=4.3,
                ext=(cx - W / 2, cx + W / 2, hz * .45 - W / 2 * 10 / 16, hz * .45 + W / 2 * 10 / 16))
    return dict(hero=hero, interior=interior, elev=elev)


def view_txt(v, size, fog=2400):
    return (f"pos {v['pos'][0]:.3f} {v['pos'][1]:.3f} {v['pos'][2]:.3f}\ntarget {v['target'][0]:.3f} {v['target'][1]:.3f} {v['target'][2]:.3f}\n"
            f"fov {v['fov']:.4f}\nsize {size[0]} {size[1]}\nsun {v['sun'][0]} {v['sun'][1]}\nsunI {v['sunI']}\nfog {fog}\n")


# ------------------------------------------------------------------ sheets
def sheet_drawings(c, D, PD, M0, files, f, vs):
    sh = DR.Sheet()
    sh.add('<rect x="8" y="8" width="825" height="578" fill="none" stroke="#1d1b18" stroke-width=".5"/>')
    two = any(r["level"] == 1 for r in D.rooms)
    if two:
        s0, _ = DR.draw_plan(sh, D, PD, 0, 14, 14, 228, 450); DR.draw_plan(sh, D, PD, 1, 246, 14, 228, 450, scale=s0)
    else:
        DR.draw_plan(sh, D, PD, 0, 14, 14, 460, 450)
    if (f / files["hero"]).exists(): DR.image(sh, files["hero"], 486, 14, 341, 213, "Concept render (L06 path tracer, not Blender)")
    if (f / files["elev"]).exists():
        DR.image(sh, files["elev"], 486, 233, 341, 136, None)
        DR.elevation_overlay(sh, D, 486, 233, 341, 136 * 341 / 341, (vs["elev"]["ext"][0], vs["elev"]["ext"][1], vs["elev"]["ext"][2] + (vs["elev"]["ext"][3] - vs["elev"]["ext"][2]) * (1 - 136 / 213.1) / 2, vs["elev"]["ext"][3] - (vs["elev"]["ext"][3] - vs["elev"]["ext"][2]) * (1 - 136 / 213.1) / 2), "SOUTH ELEVATION (orthographic render)")
    yc = centroid(D.R(D.main)['poly'])[1] + .01 if getattr(D, 'main', None) else None
    DR.draw_section(sh, D, M0, 486, 374, 341, 120, ycut=yc)
    DR.draw_construction(sh, D, 14, 470, 200, 110)
    # title block
    x, y = 486, 500
    sh.add(f'<rect x="{x}" y="{y}" width="341" height="80" fill="#f7f4ec" stroke="#1d1b18" stroke-width=".3"/>')
    sh.text(x + 4, y + 9, f"{c['aid']}  ·  {c['name']}", 5.2, weight="bold")
    sh.text(x + 4, y + 16, CATS[c["category"]] + "  ·  LEMURIA · BLACK MOUNTAIN RANCH", 2.8)
    sh.para(x + 4, y + 22, c["function"], 200, 2.5)
    s = c["_summary"]
    rows = [("Enclosed floor area", f"{s['gfa_m2']:.1f} m²"), ("Covered incl. porches", f"{s['covered_m2']:.1f} m²"), ("Footprint extents", f"{s['extent_m'][0]:.1f} × {s['extent_m'][1]:.1f} m"),
            ("Top of structure", f"+{s['height_m']:.2f} m"), ("Levels", str(s["levels"])), ("Rooms / doors / windows", f"{s['rooms']} / {s['doors']} / {s['windows']}")]
    for i, (k, v) in enumerate(rows):
        sh.text(x + 210, y + 9 + i * 5.2, k, 2.3, fill=DR.GREY); sh.text(x + 335, y + 9 + i * 5.2, v, 2.5, "end", "bold")
    sh.para(x + 4, y + 44, "Placement: " + placement(c), 200, 2.1)
    sh.add(f'<rect x="{x}" y="{y + 68}" width="341" height="12" fill="#b3261e"/>')
    sh.text(x + 4, y + 76, STATUS, 2.6, fill="#fff", weight="bold")
    sh.text(x + 337, y + 64, "Sheet A-100  ·  L63-06 architecture lane (L06)  ·  rev L63", 2.1, "end", fill=DR.GREY)
    (f / "A-100.svg").write_text(sh.svg())


def sheet_data(c, D, PD, files, f, spec):
    sh = DR.Sheet()
    sh.add('<rect x="8" y="8" width="825" height="578" fill="none" stroke="#1d1b18" stroke-width=".5"/>')
    sh.text(14, 22, f"{c['aid']}  ·  {c['name']}  ·  DESIGN DATA", 6, weight="bold")
    col = [(14, 270), (290, 270), (566, 262)]
    y = 32
    def block(ci, y, title, body, size=3.6):
        x, w = col[ci]; sh.text(x, y, title.upper(), 3.9, weight="bold", fill=DR.RED)
        if isinstance(body, list):
            yy = y + 4.5
            for b in body: yy = sh.para(x + 3, yy, "• " + b, w - 3, size) + .8
            return yy + 3
        return sh.para(x, y + 4.5, body, w, size) + 3
    y0 = block(0, y, "Function", c["function"])
    y0 = block(0, y0, "Sacred geometry construction", c["geometry"])
    y0 = block(0, y0, "Exterior", c["exterior"]); y0 = block(0, y0, "Interior", c["interior"]); y0 = block(0, y0, "Landscape relationship", c["landscape"])
    y0 = block(0, y0, "Structural design assumptions", c["structure"] + " All structure is assumed for concept sizing only and must be designed by licensed engineers.")
    y1 = block(1, y, "Parameters", [f"{k}: {v['value']} {v['unit']}" + (f" ({v['why']})" if v["why"] else "") for k, v in D.params.items()] or ["see geometry"])
    y1 = block(1, y1, "Accessibility", spec["accessibility"], 3.2)
    y1 = block(1, y1, "Preliminary environmental strategy", spec["environmental_strategy"], 3.2)
    # palette
    x, w = col[2]; sh.text(x, y, "MATERIAL PALETTE", 2.9, weight="bold", fill=DR.RED); yy = y + 5
    for k in c["materials"]:
        m = MATERIALS[k]; r, g, b = [int(min(1, v ** (1 / 2.2)) * 255) for v in m["base"]]
        sh.add(f'<rect x="{x}" y="{yy}" width="14" height="9" fill="rgb({r},{g},{b})" stroke="#1d1b18" stroke-width=".15"/>')
        sh.text(x + 17, yy + 3.2, m["name"], 3.2, weight="bold"); yy = sh.para(x + 17, yy + 7.4, m["spec"], w - 17, 2.8) + 2.4
    yy = block(2, yy + 2, "Regulatory and engineering review (required)", spec["regulatory_and_engineering_review"], 2.9)
    if (f / files["interior"]).exists() and yy < 470: DR.image(sh, files["interior"], 290, max(y1 + 2, 470) if y1 < 470 else y1 + 2, 270, 0) if False else None
    yi = max(y1 + 2, 400)
    if (f / files["interior"]).exists() and yi < 560: DR.image(sh, files["interior"], 290, yi, 270, min(168, 580 - yi), "Interior study (L06 path tracer)")
    sh.add(f'<rect x="14" y="572" width="813" height="10" fill="#b3261e"/>'); sh.text(18, 579, STATUS + "  Sheet A-500.", 2.6, fill="#fff", weight="bold")
    (f / "A-500.svg").write_text(sh.svg())


# ------------------------------------------------------------------ main
def build_one(c, existing, renders=False):
    D = Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D)
    PD = plan_data(D)
    if D.main:
        mr = D.R(D.main)
        if mr["kind"] == "room": D.extra.append((x_furnish(mr["poly"], LEVEL_Z[mr["level"]], "hall" if mr["h"] > 4 else "living"), 0, 0, 0))
    M, _ = build3d(D, site=True, seed=sum(map(ord, c["aid"])) % 97)
    M0, _ = build3d(D, site=False)
    f = folder(c); f.mkdir(parents=True, exist_ok=True)
    files = dict(glb="model-l63.glb", dxf="plan-l63.dxf", spec="spec-l63.json", hero="render-hero.jpg", interior="render-interior.jpg", elev="elevation-south.jpg")
    (x0, y0), (x1, y1) = D.footprint_bbox()
    lv = sorted({r["level"] for r in D.rooms})
    rooms = [dict(id=r["id"], name=r["name"], kind=r["kind"], level=r["level"], ffl_m=LEVEL_Z[r["level"]], clear_height_m=r["h"], area_m2=round(area(r["poly"]), 2),
                  floor=r["floor"], glazed=r["glass"], poly_m=[[round(x, 4), round(y, 4)] for x, y in r["poly"]]) for r in D.rooms]
    glz = glazing_by_orientation(D, PD)
    summary = dict(gfa_m2=round(D.gfa(), 1), covered_m2=round(D.covered(), 1), extent_m=[round(x1 - x0, 2), round(y1 - y0, 2)], height_m=round(D.max_height(), 2),
                   levels=len(lv), rooms=len([r for r in D.rooms if r["kind"] in ("room", "walled")]), doors=len(PD["doors"]), windows=len(PD["windows"]), roof_m2=round(roof_area(D), 1))
    c["_summary"] = summary
    my = descriptor([r["poly"] for r in D.rooms if r["kind"] in ("room", "walled", "open")] or [r["poly"] for r in D.rooms], max(D.gfa(), D.covered()))
    near = sorted(((ddist(my, e["desc"]), e["type"]) for e in existing))[:3]
    spec = {
        "schema": "bm-arch-concept/1", "revision": "L63", "asset_id": c["aid"], "name": c["name"], "category": c["category"], "category_label": CATS[c["category"]],
        "status": STATUS, "intended_function": c["function"], "summary": summary,
        "metric_dimensions": dict(extent_x_m=summary["extent_m"][0], extent_y_m=summary["extent_m"][1], top_of_structure_m=summary["height_m"],
                                  levels={str(l): LEVEL_Z[l] for l in lv}, wall_thickness_m=dict(exterior=D.t_ext, interior=D.t_int)),
        "sacred_geometry_construction": dict(logic=c["geometry"], parameters=D.params,
                                             construction=[dict(kind=k[0], **({"centre": k[1], "radius": k[2]} if k[0] == "circle" else {"points": k[1]} if k[0] == "poly" else {"a": k[1], "b": k[2]})) for k in D.cons]),
        "floor_plan": dict(rooms=rooms, doors=[dict(wall=d["wall"], link=d["link"], kind=d["kind"], width_m=round(d["s1"] - d["s0"], 3), head_m=round(d["head"], 2)) for d in PD["doors"]],
                           windows=[dict(wall=w["wall"], kind=w["kind"], width_m=round(w["s1"] - w["s0"], 2), sill_m=round(w["sill"], 2), head_m=round(w["head"], 2)) for w in PD["windows"]],
                           walls=[dict(p=[round(v, 4) for v in w["p"]], q=[round(v, 4) for v in w["q"]], level=w["level"], exterior=w["ext"], thickness_m=w["t"], z0=w["z0"], z1=round(w["z1"], 3), rooms=w["rooms"],
                                       openings=len(w["openings"])) for w in PD["walls"]]),
        "roofs": [{k: (v if k != "facets" else [[[round(t, 4) for t in p] for p in fc] for fc in v]) for k, v in rf.items() if k not in ("ends",)} for rf in D.roofs],
        "exterior_design": c["exterior"], "interior_design": c["interior"],
        "materials": [dict(key=k, name=MATERIALS[k]["name"], specification=MATERIALS[k]["spec"]) for k in c["materials"]],
        "landscape_relationship": c["landscape"], "landscape_elements": dict(pools=[dict(poly_m=[[round(x, 3), round(y, 3)] for x, y in p], depth_m=d) for p, d in D.pools],
                                                                         trees=[dict(x=round(x, 2), y=round(y, 2), height_m=h, kind=k) for x, y, h, k in D.trees]),
        "structural_design_assumptions": c["structure"] + " Concept assumptions only; not engineered.",
        "environmental_strategy": environment(D, c, glz), "glazing_by_orientation": glz,
        "proposed_placement_status": placement(c), "candidate_territory": c["territory"],
        "accessibility": accessibility(D, PD, c),
        "modeling_instructions_L08": modelling(D, c, files),
        "regulatory_and_engineering_review": regulatory(D, c),
        "deduplication": dict(nearest_registered=c["nearest"], why_distinct=c["distinct"], nearest_by_shape=[dict(type=t, distance=round(d, 3)) for d, t in near], shape=my),
        "cultural_provenance": c.get("cultural", "No protected cultural or religious form is used; geometry is general mathematics."),
        "files": files,
    }
    (f / files["spec"]).write_text(json.dumps(spec, indent=1, ensure_ascii=False))
    keep = lambda o: o.get("bm_component") not in ("terrain",) and not o["name"].startswith("SITE_")
    M.write_glb(f / files["glb"], {"asset_id": c["aid"], "name": c["name"], "status": STATUS, "frame": "metres; glTF Y-up = (x, z, -y) of plan frame"}, keep=keep)
    DR.plan_dxf(D, PD, f / files["dxf"])
    vs = views(D, M)
    if renders:
        o = OUT / c["aid"]; o.mkdir(parents=True, exist_ok=True)
        M.write_scene(o / "scene.bin", o / "mats.txt")
        Mg, _ = build3d(D, site=False); gnd = 400
        Mg.object("ground"); Mg.slab([(-gnd, -gnd), (gnd, -gnd), (gnd, gnd), (-gnd, gnd)], -.6, -.16, "meadow")
        Mg.write_scene(o / "scene_elev.bin", o / "mats.txt")
        big = c["category"] in ("luxury_estate", "community") or summary["gfa_m2"] > 500
        (o / "hero.txt").write_text(view_txt(vs["hero"], (1440, 900)))
        (o / "interior.txt").write_text(view_txt(vs["interior"], (1000, 625)))
        (o / "elev.txt").write_text(view_txt(vs["elev"], (1280, 800), fog=1e9))
    sheet_drawings(c, D, PD, M0, files, f, vs); sheet_data(c, D, PD, files, f, spec)
    return dict(asset_id=c["aid"], name=c["name"], category=c["category"], territory=c["territory"], folder=str(f.relative_to(HERE)), summary=summary,
                nearest_registered=c["nearest"], nearest_by_shape=near[0][1], spec_sha256=H(f / files["spec"]), glb_sha256=H(f / files["glb"]), dxf_sha256=H(f / files["dxf"]),
                triangles=len(M0.T))


def main():
    renders = "--renders" in sys.argv; only = [a for a in sys.argv[1:] if a.startswith("L63-")]
    existing = existing_descriptors(); rows = []
    for c in CO.REG:
        if only and c["aid"] not in only: continue
        rows.append(build_one(c, existing, renders)); print(c["aid"], rows[-1]["summary"]["gfa_m2"], rows[-1]["triangles"], flush=True)
    if not only:
        names = [r["name"] for r in rows]; assert len(set(names)) == len(names), "duplicate names"
        (HERE / "collection-l63.json").write_text(json.dumps(dict(schema="bm-arch-collection/1", revision="L63", status=STATUS, count=len(rows),
                                                                    by_category={k: sum(r["category"] == k for r in rows) for k in CATS}, concepts=rows), indent=1, ensure_ascii=False))


if __name__ == "__main__": main()
