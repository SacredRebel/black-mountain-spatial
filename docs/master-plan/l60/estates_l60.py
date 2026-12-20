"""L60: plan studies for the nine non-Oak founding estates (founder directive L60-06 P2).

Source: models/estate-grammar/estate_designs_v41.json (V41-A room schedules, parti, roof, palette) and
massing_v42.json (typology). Room ids, names and areas are the V41 ids unchanged; every scheduled room's plan
area is within 3 % of its schedule. Rooms the V41 net schedule leaves to the 1.177 walls-and-circulation factor
(corridors, stair landings, small stores) are added, flagged `l60_addition`, and counted separately.

These are CONCEPT PLAN STUDIES. They do not answer D2 (founder visual review), D3 (9 or 10 estates) or D4
(order); nothing is placed, approved or permitted. Oak Sanctuary is NOT redrawn here: D1 (R4 / R10 / V42 line)
is open and Codex owns its masters.

Naming: the founder list's "Ceremonial Axis" is V41 `bm-estate/lemuria-signature-estate` (typology
"ceremonial processional axis"); both names are kept (decision L60-D13).
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "l58"))
sys.path.insert(0, str(ROOT / "models" / "lemuria-language"))
import planbuilder_l60 as PB  # noqa: E402
import lemuria_geometry as G  # noqa: E402

V41 = json.loads((ROOT / "models" / "estate-grammar" / "estate_designs_v41.json").read_text())
EST = {e["id"]: e for e in V41["estates"]}
SRC = "estate_designs_v41.json (V41-A) + massing_v42.json; L60 plan study"
FOUNDER_NAME = {"bm-estate/lemuria-signature-estate": "Ceremonial Axis (founder list) = Lemuria Signature Estate (V41)"}

FURNISH_AS = {"ENTRY": "foyer", "PWD": "wc", "KIT": "kitchen", "DIN": "dining", "SCUL": "pantry", "LDY": "laundry", "MECH": "store room",
              "PRI": "primary bedroom", "PRIB": "bath", "DRS": "dressing", "GREAT": "living", "LIB": "library", "MEDI": "meditation room",
              "STU": "studio", "MEDIA": "lounge", "OFF": "office", "CELL": "store room", "FAM": "living", "VSTU": "studio", "HALL": "meditation hall",
              "YOGA": "practice room", "WSTU": "studio", "SAU": "sauna", "MUS": "studio", "SPA": "wellness", "WEL": "wellness", "GSTU": "workshop",
              "GH": "greenhouse", "COLD": "cold store", "PORCH": "terrace", "GATE": "welcome lounge"}


def kind_of(sfx, zone, name):
    n = name.lower()
    if sfx == "STAIR": return "stair"
    if sfx == "COLD": return "cold"
    if sfx in ("PWD",) or sfx.endswith("B") and sfx.startswith(("PRI", "GS")): return "wet"
    if zone == "circulation": return "circulation"
    if zone == "service": return "service"
    return "room"


def S(e, sfx, door="auto", fa=None, area=None):
    """Room tuple for wing() from the V41 schedule of estate e."""
    pre = e["room_schedule"][0]["id"].split("-")[0]
    r = next(x for x in e["room_schedule"] if x["id"] == f"{pre}-{sfx}")
    f = fa or FURNISH_AS.get(sfx) or ("bedroom" if sfx.startswith("GS") and not sfx.endswith("B") else "bath" if sfx.endswith("B") else None)
    return (r["id"], r["name"], kind_of(sfx, r["zone"], r["name"]), area or r["area_m2"], f, door)


def sched(e, sfx):
    pre = e["room_schedule"][0]["id"].split("-")[0]
    return next(x for x in e["room_schedule"] if x["id"] == f"{pre}-{sfx}")


def split(e, sfx, parts):
    """Split one V41 room (e.g. two glazed bridges, cloister ranges) into suffixed parts a/b/c; areas sum to the schedule."""
    r = sched(e, sfx); tot = sum(parts)
    return [(f"{r['id']}{chr(97 + k)}", f"{r['name']} ({chr(97 + k)})", kind_of(sfx, r["zone"], r["name"]), r["area_m2"] * p / tot, FURNISH_AS.get(sfx), "auto") for k, p in enumerate(parts)]


def mats(e):
    pal = e["design_language"]["palette"]
    out = []
    for p in pal:
        out.append({"limestone": "limestone", "oak": "oak glulam and oak boards", "glass": "insulated glass", "zinc": "zinc standing seam", "bronze": "bronze metalwork",
                    "travertine": "travertine floor", "sandstone": "sandstone", "terracotta": "terracotta tile", "sedum": "sedum planted roof (on membrane)",
                    "rammed-earth": "rammed earth", "clay-plaster": "clay plaster", "slate": "slate (riven) roof and cladding", "corten": "corten steel"}.get(p, p))
    return out


def base_package(e, m, arrival_side=(0, -1), landscape=()):
    ent = [{"building": m["id"], "door": d["id"], "at": d["at"], "outward_normal": d["normal"], "accessible": True}
           for d in m["doors"] if d["between"][1].startswith("ext:") and "main" in d.get("note", "")]
    ys = [p[1] for r in m["rooms"] for p in r["poly"]]
    arr = [ent[0]["at"][0] if ent else 0.0, round(min(ys) - 18, 2)]
    fp = [[-m["W"] / 2 - 1, -m["D"] / 2 - 1], [m["W"] / 2 + 1, -m["D"] / 2 - 1], [m["W"] / 2 + 1, m["D"] / 2 + 1], [-m["W"] / 2 - 1, m["D"] / 2 + 1]]
    pid = "bm-l60/estates/" + e["id"].split("/")[-1]
    return {"id": pid, "element_name": f"{e['name']} (L60 estate plan study)", "phase": "founding estate (unassigned)",
            "status": "L60 concept plan study under founder directive L60-06 P2; unassigned; D2 / D3 / D4 open; not approved, placed or permitted",
            "buildings": [{"id": m["id"], "name": m["name"], "l58_model": m, "footprint_package_xy": fp}],
            "experience": {"arrival_point": arr, "entrances": ent,
                           "routes": [{"id": "route:main", "points": [arr, [ent[0]["at"][0], ent[0]["at"][1] - 6], ent[0]["at"]]}] if ent else []}}


def common(e, P, **kw):
    pid = e["id"].replace("bm-estate/", "bm-l60/estate/")
    m = PB.to_model(P, package="bm-l60/estates/" + e["id"].split("/")[-1], use="single-family residence (founding estate; OS zone single-family dwelling per L58 matrix)",
                    source=SRC, materials=mats(e), **kw)
    m["v41_id"] = e["id"]; m["founder_name"] = FOUNDER_NAME.get(e["id"], e["name"])
    m["design_language"] = {k: e["design_language"][k] for k in ("typology", "tagline", "signature_moments", "roof")}
    m["v41_targets"] = {"target_enclosed_m2": e["conceptual_dimensions"]["target_enclosed_m2"], "net_room_area_m2": e["conceptual_dimensions"]["net_room_area_m2"],
                        "net_by_level_m2": e["conceptual_dimensions"]["net_by_level_m2"], "envelope_m": e["conceptual_dimensions"]["envelope_m"]}
    return m


# =============================================================================== 1. Aqua Sanctuary
def aqua():
    e = EST["bm-estate/aqua-sanctuary"]; P = PB.Plan("bm-l60/estate/aqua-sanctuary", "Aqua Sanctuary")
    L = 26.1; D_live = 214 / L * 1.0
    # west: living pavilion along +y; court gallery (L60) on the court (east) side
    P.wing(0, (0, -6), (0, 1), (-1, 0), [[S(e, "PWD"), S(e, "MECH", door=None)], S(e, "GREAT"), S(e, "DIN", door="AQ-GREAT"), S(e, "KIT", door="AQ-DIN"),
                                         [S(e, "LDY"), S(e, "SCUL", door="AQ-KIT")]],
           L=L, spine=("AQ-GALW", "Court gallery (west)", 1.8, None, True), wall_top=3.2)
    P.door("AQ-GALW", "AQ-DIN"); P.door("AQ-GALW", "AQ-KIT")
    # east: sleeping pavilion; baths back-to-back between bedrooms; library over the rill at the north end
    P.wing(0, (12, -6), (0, 1), (1, 0), [S(e, "GS2"), [S(e, "GS2B", door="AQ-GS2"), S(e, "GS1B", door="AQ-GS1")], S(e, "GS1"),
                                         [S(e, "DRS", door="AQ-PRI"), S(e, "PRIB", door="AQ-PRI")], S(e, "PRI"), S(e, "MEDI", door="AQ-PRI"), S(e, "LIB")],
           L=L, spine=("AQ-GALE", "Court gallery (east)", 1.8, None, True), wall_top=3.2)
    # front: entry between two glazed bridges (V41 'glazed bridges (2)' split a / b)
    ga, gb = split(e, "GBRG", [1, 1])
    P.rect(ga[0], ga[1], "circulation", 0, 0, -6, w=3.0, area=ga[3], schedule=ga[3], wall_top=3.0, note="glazed bridge (V41 AQ-GBRG part a)")
    P.rect(gb[0], gb[1], "circulation", 0, 9, -6, w=3.0, area=gb[3], schedule=gb[3], wall_top=3.0, note="glazed bridge over the rill (V41 AQ-GBRG part b)")
    P.rect("AQ-ENTRY", sched(e, "ENTRY")["name"], "room", 0, 3, -4, w=6.0, area=24, wall_top=3.6, furnish_as="foyer")
    # north: wellness pavilion closes the court between the two galleries
    P.rect("AQ-WEL", sched(e, "WEL")["name"], "room", 0, -1.8, 20.1, w=15.6, area=72, wall_top=3.4, furnish_as="wellness", note=sched(e, "WEL")["note"])
    for a, b in (("AQ-ENTRY", ga[0]), ("AQ-ENTRY", gb[0]), (ga[0], "AQ-GALW"), (gb[0], "AQ-GALE"), ("AQ-GALW", "AQ-WEL"), ("AQ-GALE", "AQ-WEL")):
        P.door(a, b, leaf="pocket" if "GALW" in b or "GALE" in b else "hinged")
    P.ext("AQ-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="main entrance across the limestone slab over the rill", name="front")
    P.ext("AQ-GREAT", (-1, 0), cls="double", leaf="sliding", w=3.6, t=0.5, note="full-height sliding glass to the west garden (the court side is the glazed gallery)", name="garden")
    P.ext("AQ-WEL", (0, -1), cls="double", leaf="sliding", w=2.4, note="wellness to the pool court", name="court")
    P.ext("AQ-MECH", (-1, 0), cls="standard", w=0.915, note="service yard", name="service")
    P.ext("AQ-PRI", (1, 0), cls="accessible", leaf="sliding", w=1.8, note="primary suite to its garden", name="garden")
    P.win_rules.update({"AQ-GALW": (3.0, 0.0, 2.7, 8), "AQ-GALE": (3.0, 0.0, 2.7, 8), ga[0]: (2.4, 0.0, 2.6, 2), gb[0]: (2.4, 0.0, 2.6, 2)})
    over = [G.poly([(0, 0), (12, 0), (12, 20.1), (0, 20.1)]), G.poly([(4, 1), (8, 1), (8, 19.1), (4, 19.1)]),       # court and pool
            G.poly([(10.6, -14), (10.6, 17.9), (26, 17.9)], False)] + G.golden_rectangle((6, 10.05), 12.42, vertical=True)["primitives"][:3]
    roof = {"type": "assembly", "items": [
        {"id": "R-W", "type": "pitched", "profile": "butterfly", "span": "x", "rect": [-10.0, -6, 0, 20.1], "eave": 3.2, "ridge": 4.6, "overhang": 0.6},
        {"id": "R-E", "type": "pitched", "profile": "butterfly", "span": "x", "rect": [12, -6, 21.69, 20.1], "eave": 3.2, "ridge": 4.6, "overhang": 0.6},
        {"id": "R-N", "type": "pitched", "profile": "butterfly", "span": "y", "rect": [-1.8, 20.1, 13.8, 24.715], "eave": 3.4, "ridge": 4.6, "overhang": 0.6},
        {"id": "R-ENTRY", "type": "flat", "rect": [3, -4, 9, 0], "z": 3.9},
        {"id": "R-BRIDGES", "type": "flat", "rect": [0, -6, 3, 0], "z": 3.3}, {"id": "R-BRIDGES-2", "type": "flat", "rect": [9, -6, 12, 0], "z": 3.3}]}
    m = common(e, P, levels=1, ftf=3.6, eave=3.2, ridge=4.6, roof=roof, overlay=over,
               notes=["Three pavilions (living west, sleeping east, wellness north) enclose a 12 x 20.1 m pool court; 1.8 m glazed galleries line the court (L60 circulation).",
                      "The rill (gold polyline) runs from the arrival through bridge b, along the court and under the library before leaving east.",
                      "Pool 4 x 18 m: V41 '4 x 26 m pool court' is shortened to fit the court the three pavilions enclose (recorded deviation).",
                      "Plinth +1.2 m above finished grade: step-free arrival by a 1:20 ramp along the rill (exterior transition T1)."],
               geometry={"court_m": [12, 20.1], "pool_m": [4, 18], "rill_w_m": 0.8, "plinth_m": 1.2, "golden_rectangle_court": "court 12.42 x 20.1 ~ 1 : phi"},
               extra={"plinth_m": 1.2, "landscape_features": [{"id": "pool", "kind": "pool", "poly": [[4, 1], [8, 1], [8, 19.1], [4, 19.1]], "z_m": -1.4},
                                                              {"id": "rill", "kind": "rill", "points": [[10.6, -14], [10.6, 17.9], [26, 17.9]], "w_m": 0.8, "z_m": -0.15},
                                                              {"id": "court", "kind": "court", "poly": [[0, 0], [12, 0], [12, 20.1], [0, 20.1]], "z_m": 0}]})
    m["deviations"] = ["pool 4 x 18 m (V41 4 x 26 m)", "library sits over the rill at the east pavilion's north end, not cantilevered 1.5 m (cantilever is a structural option at design development)"]
    return e, m


# =============================================================================== 2. Golden Solar Estate
def golden():
    e = EST["bm-estate/golden-solar-estate"]; P = PB.Plan("bm-l60/estate/golden-solar-estate", "Golden Solar Estate")
    # public half: double-loaded on the north gallery; south bank faces the loggia (front = south = -y)
    La = P.wing(0, (0, 0), (1, 0), (0, -1), [S(e, "ENTRY"), S(e, "GREAT"), S(e, "DIN"), S(e, "KIT"), S(e, "STU")], depth=8.0,
                spine=(sched(e, "GAL")["id"], sched(e, "GAL")["name"], None, 46), wall_top=3.6,
                far=[S(e, "PWD"), S(e, "SCUL"), S(e, "LDY"), S(e, "MECH", door=None), S(e, "MEDIA"), S(e, "OFF")])
    P.door("GS-MECH", "GS-LDY")
    # sleeping half: single-loaded on a north corridor (L60); baths back-to-back between bedrooms
    gw = 46 / La
    P.wing(0, (La, 0), (1, 0), (0, -1), [S(e, "GS2"), [S(e, "GS2B", door="GS-GS2"), S(e, "GS1B", door="GS-GS1")], S(e, "GS1"),
                                         [S(e, "DRS", door="GS-PRI"), S(e, "PRIB", door="GS-PRI")], S(e, "PRI")], depth=8.0,
           spine=("GS-HALL", "Sleeping wing corridor", gw, None, True), wall_top=3.0)
    P.door("GS-GAL", "GS-HALL", leaf="pocket")
    P.ext("GS-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="main entrance from the loggia", name="front")
    P.ext("GS-GREAT", (0, -1), cls="double", leaf="sliding", w=3.6, note="great room to the south loggia", name="loggia")
    P.ext("GS-STU", (0, -1), cls="accessible", leaf="sliding", w=1.8, note="studio to the loggia", name="loggia")
    P.ext("GS-PRI", (0, -1), cls="accessible", leaf="sliding", w=1.8, note="primary suite to the dry orchard", name="garden")
    P.ext("GS-MECH", (0, 1), cls="standard", w=0.915, note="service yard", name="service")
    P.win_rules.update({"GS-GAL": (1.8, 0.9, 2.4, 6)})
    Lb = (26 + 20 + 26 + 42 + 40) / 8.0
    farD = (6 + 16 + 14 + 14 + 26 + 16) / La
    roof = {"type": "assembly", "items": [
        {"id": "R-SAW", "type": "pitched", "profile": "sawtooth", "teeth": 2, "span": "y", "rect": [0, -8.0 - gw, La, farD], "eave": 3.6, "ridge": 5.2, "overhang": 0.6},
        {"id": "R-SLEEP", "type": "flat", "rect": [La, -8.0 - gw, La + Lb, 0], "z": 3.4, "planted": True}]}
    cov = [{"at": [La / 2, -8.0 - gw - 3.0], "w_m": La, "d_m": 6.0}]
    over = G.golden_rectangle((La / 2, -(8.0 + gw) / 2 + farD / 2), 8.0 + gw + farD)["primitives"][:5]
    m = common(e, P, levels=1, ftf=3.6, eave=3.4, ridge=5.2, roof=roof, overlay=over, covered=cov,
               notes=["One east-west bar: public half double-loaded on the north gallery (V41 GS-GAL 46 m²), sleeping half on an L60 corridor; 6 m south loggia.",
                      "Sawtooth: two north-light teeth across the public half's depth over 5.1 m structural bays (V41 'six 7 m bays' read as six structural bays).",
                      "South-facing slopes carry the PV concept (about 60 kWp per V41; yield not claimed); sleeping wing under a flat sedum roof.",
                      "Front = south: orientation is fixed by the solar concept and must be kept at placement (rotation +/- 15 deg)."],
               geometry={"bar_m": [round(La + Lb, 2), round(8.0 + gw + farD, 2)], "loggia_depth_m": 6.0, "sawtooth_teeth": 2, "orientation": "front (-Y) faces true south +/- 15 deg"},
               extra={"orientation_constraint": {"front_faces": "south", "tolerance_deg": 15}})
    return e, m


# =============================================================================== 3. Earth Sanctuary (crescent)
def earth():
    e = EST["bm-estate/earth-sanctuary"]; P = PB.Plan("bm-l60/estate/earth-sanctuary", "Earth Sanctuary")
    c = (0.0, -30.0); r0 = 30.0; dI = 6.5; wC = 1.5
    inner = [[S(e, "GS1")], [S(e, "GS1B", door="ES-GS1"), S(e, "STU", door="ES-GREAT")], [S(e, "GREAT")], [S(e, "DIN", door="ES-GREAT")], [S(e, "KIT")],
             [S(e, "MEDI", door="ES-PRI")], [S(e, "PRI")], [S(e, "DRS", door="ES-PRI"), S(e, "PRIB", door="ES-PRI")]]
    outer = [[S(e, "LDY")], [S(e, "MECH", door="ES-LDY")], [S(e, "PWD")], [S(e, "ENTRY")], [S(e, "SCUL")], [S(e, "CELL")]]
    # inner band (south-facing rooms) between r0 and r0 + dI; corridor r1..r1+wC; outer band r2..r2+dO against the earth
    r1 = r0 + dI; r2 = r1 + wC
    def sector_quad(ra, rb, ta, tb): return [[c[0] + ra * math.cos(ta), c[1] + ra * math.sin(ta)], [c[0] + ra * math.cos(tb), c[1] + ra * math.sin(tb)],
                                             [c[0] + rb * math.cos(tb), c[1] + rb * math.sin(tb)], [c[0] + rb * math.cos(ta), c[1] + rb * math.sin(ta)]]
    def dtheta(a, ra, rb): return 2 * a / (rb * rb - ra * ra)          # exact for a quad? use chord-quad area below
    def quad_area(ra, rb, dt): return 0.5 * (rb * rb - ra * ra) * math.sin(dt)
    def solve_dt(a, ra, rb): return math.asin(min(1.0, 2 * a / (rb * rb - ra * ra)))
    # total angle from the inner band
    tot_in = sum(sum(x[3] for x in col) for col in inner)
    span = sum(solve_dt(sum(x[3] for x in col), r0, r1) for col in inner)
    t = math.pi / 2 + span / 2; cuts = [t]
    for col in inner:
        dt = solve_dt(sum(x[3] for x in col), r0, r1); ta, tb = t, t - dt
        rb_ = r1
        for k, rt in enumerate(col):          # stack radially: first nearest the corridor (outer side of the band)
            ra_ = r0 if k == len(col) - 1 else math.sqrt(rb_ * rb_ - 2 * rt[3] / math.sin(dt))
            P.room(rt[0], rt[1], rt[2], 0, sector_quad(ra_, rb_, tb, ta), schedule=rt[3], furnish_as=rt[4], wall_top=3.6)
            if rt[5] == "auto" and k == 0: P.door("ES-CORR", rt[0])
            elif rt[5] not in (None, "auto"): P.door(rt[5], rt[0])
            rb_ = ra_
        t = tb; cuts.append(t)
    t_end = t
    # corridor: one polygon following the same angular cuts on both edges (L60)
    dO = 4.2; r3 = r2 + dO
    ospan = sum(solve_dt(sum(x[3] for x in col), r2, r3) for col in outer)
    tt = math.pi / 2 + ospan / 2; ocuts = [tt]
    for col in outer:
        dt = solve_dt(sum(x[3] for x in col), r2, r3); rt = col[0]
        P.room(rt[0], rt[1], rt[2], 0, sector_quad(r2, r3, tt - dt, tt), schedule=rt[3], furnish_as=rt[4], wall_top=3.0)
        if rt[5] == "auto": P.door("ES-CORR", rt[0])
        elif rt[5]: P.door(rt[5], rt[0])
        tt -= dt; ocuts.append(tt)
    # corridor outer edge: inner-band cut angles outside the service band, the service band's own cuts inside it
    ocuts = [a for a in cuts if a > ocuts[0] + 1e-9] + ocuts + [a for a in cuts if a < ocuts[-1] - 1e-9]
    allc = sorted(set([round(x, 9) for x in cuts + ocuts]), reverse=True)
    edge_in = [[c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)] for a in cuts]
    edge_out = [[c[0] + r2 * math.cos(a), c[1] + r2 * math.sin(a)] for a in reversed(ocuts)]
    P.room("ES-CORR", "Earth gallery (clerestory-lit corridor)", "circulation", 0, edge_in + edge_out, wall_top=3.0, addition=True,
           note="L60 circulation along the earth-backed side; inside the V41 walls-and-circulation factor 1.177")
    P.ext("ES-ENTRY", (0, 1), cls="double", leaf="pair", w=1.83, note="main entrance at the foot of the spiral rammed-earth ramp (from uphill, north)", name="front")
    P.ext("ES-GREAT", (0, -1), cls="double", leaf="sliding", w=3.6, note="great room to the south terrace", name="terrace")
    P.ext("ES-PRI", (0, -1), cls="accessible", leaf="sliding", w=1.8, note="primary suite to the contour garden", name="garden")
    P.ext("ES-GS1", (0, -1), cls="accessible", leaf="sliding", w=1.8, note="guest suite to the contour garden", name="garden")
    P.no_window.update({"ES-LDY", "ES-MECH", "ES-SCUL", "ES-CELL", "ES-PWD", "ES-DRS", "ES-GS1B"})
    P.win_rules["ES-CORR"] = None
    # earth on the north: outer band walls are retaining walls (no windows); clerestory scoops become skylights
    over = [G.circle(c, r0), G.circle(c, r1), G.circle(c, r2), G.circle(c, r3)] + [G.poly([c, [c[0] + r3 * math.cos(a), c[1] + r3 * math.sin(a)]], False) for a in (math.pi / 2 + span / 2, math.pi / 2, math.pi / 2 - span / 2)]
    items = []
    for k, (a0, a1) in enumerate(zip(allc[:-1], allc[1:])):
        quad = sector_quad(r0 - 0.6, r3, a1, a0)
        items.append({"id": f"R-PLANT-{k + 1:02d}", "type": "flat", "poly": quad, "z": 3.6 if True else 3.0, "planted": True})
    roof = {"type": "assembly", "items": items}
    m = common(e, P, levels=1, ftf=3.6, eave=3.6, ridge=4.05, roof=roof, overlay=over,
               notes=[f"Crescent on circles about one centre (r {r0:.1f} / {r1:.1f} / {r2:.1f} / {r3:.2f} m, gold): rooms face south across the open side; the earth gallery and service band are backed into the slope.",
                      f"Arc span {math.degrees(span):.1f} deg; every room is a radial sector sized to its V41 area.",
                      "Intensive planted roof (300-450 mm native bunchgrass) continuous with grade on the north; clerestory scoops = skylights in the gallery.",
                      "North wall of the service band is a retaining wall: waterproofing, drainage and geotechnical design required (landslide deposits mapped on mid-mountain benches)."],
               geometry={"centre_local": list(c), "radii_m": [r0, r1, r2, round(r3, 3)], "span_deg": round(math.degrees(span), 2)},
               extra={"earth_sheltered": {"retained_side": "north (+Y)", "retained_height_m": 3.6, "roof_soil_mm": [300, 450]}})
    return e, m


# =============================================================================== 4. Mountain Panorama
def mountain():
    e = EST["bm-estate/mountain-panorama"]; P = PB.Plan("bm-l60/estate/mountain-panorama", "Mountain Panorama")
    ftf = 3.4; dU, dG = 7.3, 8.6
    st_w = 22 / dG
    Lu = st_w + (324 - 54) / dU; gw = 54 / Lu
    # upper (view bar): GAL spine on the west; view end at +Y
    P.wing(1, (0, 0), (0, 1), (1, 0), [P.add("MP-STAIR-U", "Stair", "stair", st_w * dU), S(e, "GS3"), [S(e, "GS3B", door="MP-GS3"), S(e, "GS2B", door="MP-GS2")], S(e, "GS2"), S(e, "VSTU"),
                                       [S(e, "DRS", door="MP-PRI"), S(e, "PRIB", door="MP-PRI")], S(e, "PRI"), S(e, "GREAT")],
           depth=dU, spine=(sched(e, "GAL")["id"], sched(e, "GAL")["name"], None, 54), wall_top=ftf + 2.8)
    # ground (plinth dug into the slope): L60 corridor on the same line; wider bank; ends 6 m short of the bar (cantilever)
    P.wing(0, (0, 0), (0, 1), (1, 0), [S(e, "STAIR"), S(e, "ENTRY"), [S(e, "PWD"), S(e, "SCUL", door="MP-KIT")], S(e, "KIT", door=None), S(e, "DIN"), S(e, "FAM"), S(e, "WEL"),
                                       [S(e, "LDY"), S(e, "MECH", door="MP-LDY")], [S(e, "GS1"), S(e, "GS1B", door="MP-GS1")]],
           depth=dG, spine=("MP-HALL", "Plinth corridor", gw, None, True), wall_top=ftf)
    P.door("MP-HALL", "MP-KIT")
    P.ext("MP-GAL", (0, -1), cls="double", leaf="pair", w=1.2, note="main entrance: step-free arrival at the upper level from uphill", name="front")
    P.ext("MP-ENTRY", (1, 0), cls="double", leaf="pair", w=1.83, note="lower entrance from the downhill drive (V41 MP-ENTRY on the ground level)", name="lower")
    P.ext("MP-GREAT", (0, 1), cls="double", leaf="sliding", w=4.8, note="great room to the view terrace under the 2.5 m oversail", name="view")
    P.ext("MP-WEL", (1, 0), cls="accessible", leaf="sliding", w=1.8, note="wellness to the lower terrace", name="terrace")
    P.ext("MP-FAM", (1, 0), cls="accessible", leaf="sliding", w=1.8, note="family room to the lower terrace", name="terrace")
    P.win_rules.update({"MP-GAL": (2.4, 0.9, 2.6, 10), "MP-HALL": None})
    Lg = 287 / dG; xg = gw + dG; xu = gw + dU
    shed_lo, shed_hi = ftf + 2.8, ftf + 4.2
    roof = {"type": "assembly", "items": [
        {"id": "R-SHED", "type": "pitched", "profile": "shed", "span": "y", "rise": 1, "rect": [0, 0, xu, Lu], "eave": shed_lo, "ridge": shed_hi, "overhang": 0.6},
        {"id": "R-PLINTH", "type": "flat", "rect": [xu, 0, xg, Lg], "z": ftf + 0.3, "planted": True}]}
    cov = [{"at": [xu / 2, Lu + 1.25], "w_m": xu, "d_m": 2.5}]
    pitch = math.degrees(math.atan((shed_hi - shed_lo) / Lu))
    over = [G.poly([(0, Lg), (xu, Lg)], False)] + G.golden_rectangle((xu / 2, Lu / 2), xu, vertical=True)["primitives"][:1]
    m = common(e, P, levels=2, ftf=ftf, eave=shed_lo, ridge=shed_hi, roof=roof, overlay=over, covered=cov,
               notes=[f"Upper view bar {xu:.2f} x {Lu:.2f} m on gallery MP-GAL; plinth {xg:.2f} x {Lg:.2f} m dug into the slope; cantilever {Lu - Lg:.2f} m (V41: 6 m).",
                      f"Shed roof rises {shed_lo - ftf:.1f} -> {shed_hi - ftf:.1f} m above the upper floor toward the view: pitch {pitch:.1f} deg, BELOW the 3 deg standing-seam minimum (see L60-D17).",
                      "Two step-free entrances: upper (uphill) into the gallery, lower (downhill) into V41 MP-ENTRY; stair at the uphill end. Platform lift optional (L60-D17).",
                      "View end oversail 2.5 m drawn as a covered terrace; the 6 m cantilever needs a structural steel or CLT truss (structural engineer)."],
               geometry={"bar_m": [round(xu, 3), round(Lu, 3)], "plinth_m": [round(xg, 3), round(Lg, 3)], "cantilever_m": round(Lu - Lg, 3), "shed_pitch_deg": round(pitch, 2)},
               extra={"slope_section": {"uphill_end": "-Y (grade = upper FFL +3.4)", "downhill": "+Y / +X (grade = ground FFL)"}})
    return e, m


# =============================================================================== 5. Sacred Geometry Estate (nine square)
def sacred():
    e = EST["bm-estate/sacred-geometry-estate"]; P = PB.Plan("bm-l60/estate/sacred-geometry-estate", "Sacred Geometry Estate")
    p = 9.7; h = p / 2; o = 3 * h       # bay pitch 9.7 m (V41: 9.1 m bays + 0.6 m walls); outer edge +/- 14.55
    cw = 2.15                            # cloister range depth
    clo = split(e, "CLO", [1, 1, 1])
    P.rect("SG-HALL", sched(e, "HALL")["name"], "room", 0, -h, -h, w=p, d=p, schedule=92, wall_top=7.4, furnish_as="meditation hall", note=sched(e, "HALL")["note"])
    P.rect("SG-GREAT", sched(e, "GREAT")["name"], "room", 0, -h, h, w=p, d=p, schedule=92, wall_top=5.0, furnish_as="living")
    # south mid bay: cloister range (next to the hall), yoga + entry passage band, entry vestibule on the axis at the front
    P.rect(clo[0][0], clo[0][1], "circulation", 0, -h, -h - cw, w=p, d=cw, schedule=clo[0][3], wall_top=5.0)
    band = p - cw - 24 / p
    P.rect("SG-YOGA", sched(e, "YOGA")["name"], "room", 0, -h, -h - cw - band, w=40 / band, d=band, schedule=40, wall_top=5.0, furnish_as="practice room")
    P.rect("SG-PASS", "Axis passage", "circulation", 0, -h + 40 / band, -h - cw - band, w=p - 40 / band, d=band, wall_top=5.0, addition=True, note="L60 circulation: entry to cloister")
    P.rect("SG-ENTRY", sched(e, "ENTRY")["name"], "room", 0, -h, -o, w=p, d=24 / p, schedule=24, wall_top=5.0, furnish_as="foyer", note="vestibule on the axis")
    # west mid bay: cloister range + kitchen and dining
    P.rect(clo[1][0], clo[1][1], "circulation", 0, -h - cw, -h, w=cw, d=p, schedule=clo[1][3], wall_top=5.0)
    P.wing(0, (-h - cw, -h), (0, 1), (-1, 0), [S(e, "DIN", door=clo[1][0]), S(e, "KIT", door=clo[1][0])], depth=p - cw, L=p, wall_top=5.0)
    P.door("SG-KIT", "SG-DIN")
    # east mid bay: cloister range + library + powder / mechanical / store
    P.rect(clo[2][0], clo[2][1], "circulation", 0, h, -h, w=cw, d=p, schedule=clo[2][3], wall_top=5.0)
    P.wing(0, (h + cw, -h), (0, 1), (1, 0), [S(e, "LIB", door=clo[2][0]), [S(e, "PWD", door=clo[2][0]), S(e, "MECH", door=None)]], depth=p - cw, L=p, wall_top=5.0,
           filler=("SG-STORE", "Store", "service"))
    # cloister corner links (L60) close the ring around the hall
    for k, (x, y) in enumerate(((-h - cw, -h - cw), (h, -h - cw), (-h - cw, h), (h, h))):
        P.rect(f"SG-LINK{k + 1}", "Cloister corner", "circulation", 0, x, y, w=cw, d=cw, wall_top=5.0, addition=True, note="L60 cloister corner link")
    # NE corner: dressing room as the suite lobby along the link line, primary bedroom and bath beyond
    P.rect("SG-DRS", sched(e, "DRS")["name"], "room", 0, h + cw, h, w=p - cw, d=cw, schedule=16.5 if False else None, wall_top=3.2, furnish_as="dressing")
    next(r for r in P.rooms if r["id"] == "SG-DRS")["schedule_m2"] = 16
    P.wing(0, (h, h + cw), (1, 0), (0, 1), [S(e, "PRIB", door=None), S(e, "PRI", door=None)], L=p, depth=p - cw, wall_top=3.2,
           filler=("SG-PCLO", "Suite closet", "service"))
    P.door("SG-DRS", "SG-PRI"); P.door("SG-PRI", "SG-PCLO"); P.door("SG-PRI", "SG-PRIB")
    # SW corner: guest suites
    P.wing(0, (-h - cw, -o), (0, 1), (-1, 0), [S(e, "GS2"), [S(e, "GS2B", door="SG-GS2"), S(e, "GS1B", door="SG-GS1")], S(e, "GS1")], depth=p - cw, L=p, wall_top=3.2,
           filler=("SG-GLIN", "Guest linen", "service"))
    P.rect("SG-GHALL", "Guest hall", "circulation", 0, -h - cw, -o, w=cw, d=p - cw, wall_top=3.2, addition=True, note="L60 guest hall")
    # NW corner: scullery and laundry along the kitchen; the rest of the bay is the walled kitchen-garden court
    sd = 30 / (p - cw)
    P.rect("SG-SCUL", sched(e, "SCUL")["name"], "service", 0, -o, h, w=16 / sd, d=sd, schedule=16, wall_top=3.2, furnish_as="pantry")
    P.rect("SG-LDY", sched(e, "LDY")["name"], "service", 0, -o + 16 / sd, h, w=14 / sd, d=sd, schedule=14, wall_top=3.2, furnish_as="laundry")
    for a, b in (("SG-ENTRY", "SG-PASS"), ("SG-PASS", clo[0][0]), (clo[0][0], "SG-YOGA"), (clo[0][0], "SG-HALL"), ("SG-HALL", "SG-GREAT"),
                 (clo[0][0], "SG-LINK1"), (clo[0][0], "SG-LINK2"), (clo[1][0], "SG-LINK1"), (clo[1][0], "SG-LINK3"), (clo[2][0], "SG-LINK2"), (clo[2][0], "SG-LINK4"),
                 ("SG-LINK3", "SG-GREAT"), ("SG-LINK4", "SG-GREAT"), ("SG-LINK4", "SG-DRS"), ("SG-LINK1", "SG-GHALL"),
                 ("SG-GHALL", "SG-GS2"), ("SG-KIT", "SG-SCUL"), ("SG-SCUL", "SG-LDY")):
        P.door(a, b, cls="double" if "HALL" in a + b and "SG-HALL" in (a, b) else "accessible", leaf="pair" if (a, b) == ("SG-HALL", "SG-GREAT") else "hinged",
               w=1.83 if (a, b) in (("SG-HALL", "SG-GREAT"), (clo[0][0], "SG-HALL")) else 0.915)
    P.door("SG-GHALL", "SG-GS1")
    P.ext("SG-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="main entrance on the meditation axis", name="front")
    P.ext("SG-GREAT", (0, 1), cls="double", leaf="pair", w=2.4, note="axis continues to the north walled garden", name="garden")
    P.ext("SG-LDY", (0, 1), cls="standard", w=0.915, note="kitchen-garden court", name="court")
    P.ext("SG-PRI", (1, 0), cls="accessible", leaf="sliding", w=1.8, note="primary suite to the east walled garden", name="garden")
    P.ext("SG-LIB", (1, 0), cls="accessible", leaf="hinged", w=0.915, note="library to the meditation garden court (SE)", name="garden")
    P.ext("SG-MECH", (1, 0), cls="standard", w=0.915, note="service door to the east yard", name="service"); P.door("SG-MECH", "SG-STORE")
    P.no_window.update({"SG-HALL"})
    P.win_rules.update({"SG-HALL": None})
    over = ([G.poly([(-o, -o), (o, -o), (o, o), (-o, o)])] + [G.poly([(x, -o), (x, o)], False) for x in (-h, h)] + [G.poly([(-o, y), (o, y)], False) for y in (-h, h)] +
            [G.circle((0, 0), h), G.circle((0, 0), h * 2 ** 0.5), G.poly([(0, -o - 12), (0, o + 12)], False)] + G.seed_of_life((0, 0), h / 2)["primitives"])
    roof = {"type": "assembly", "items": [
        {"id": "R-T1", "type": "flat", "poly": [[-o, -o], [o, -o], [o, o], [-o, o]], "z": 3.6},
        {"id": "R-T2", "type": "flat", "poly": [[-h - cw, -o], [h + cw, -o], [h + cw, o], [-h - cw, o]], "z": 5.4, "fascia_from": 3.6},
        {"id": "R-T2b", "type": "flat", "poly": [[-o, -h - cw], [o, -h - cw], [o, h + cw], [-o, h + cw]], "z": 5.4, "fascia_from": 3.6},
        {"id": "R-T3", "type": "flat", "poly": [[-h, -h], [h, -h], [h, h], [-h, h]], "z": 7.8, "fascia_from": 5.4},
        {"id": "R-OCULUS", "type": "oculus", "c": [0, 0], "r": 1.5, "z": 7.85}]}
    m = common(e, P, levels=1, ftf=3.6, eave=3.2, ridge=7.8, roof=roof, overlay=over,
               notes=["Nine-square on a 9.7 m centreline pitch (V41: 9.1 m bays + 0.6 m walls); hall at the centre, great room on the north axis bay, cloister ranges (V41 SG-CLO 64 m², split a/b/c) on three sides.",
                      "Corners: primary suite NE, guest suites SW, walled kitchen-garden court NW, meditation garden court SE: the courts are the two open squares of the nine.",
                      "Roof tiers 3.2 / 5.0 / 7.4 m (V41) to flat parapets +0.4; 3.0 m oculus over the hall. Gold: nine-square grid, the hall circle and its sqrt2 circle, seed of life, the axis.",
                      "Proportion and symbolism only; no energetic or wellbeing effect is claimed."],
               geometry={"bay_pitch_m": p, "grid": "3 x 3", "tiers_m": [3.2, 5.0, 7.4], "oculus_d_m": 3.0, "axis": "N-S through entry, hall and great room"},
               extra={"landscape_features": [{"id": "court-nw", "kind": "court", "poly": [[-o, h + 30 / (p - cw)], [-h - cw, h + 30 / (p - cw)], [-h - cw, o], [-o, o]], "z_m": 0},
                                             {"id": "court-se", "kind": "court", "poly": [[h, -o], [o, -o], [o, -h], [h, -h]], "z_m": 0}]})
    return e, m


# =============================================================================== 6. Forest Sanctuary (five gabled pavilions on a raised walkway)
def forest():
    e = EST["bm-estate/forest-sanctuary"]; P = PB.Plan("bm-l60/estate/forest-sanctuary", "Forest Sanctuary")
    W = 7.5; ftf = 3.3; walk = sched(e, "WALK"); Lw = 64 / 1.8
    P.rect(walk["id"], walk["name"], "circulation", 0, 0, 0, w=Lw, d=1.8, schedule=64, wall_top=3.0, note=walk["note"])
    # P1 entry pavilion (north of the walkway) with the primary loft over it
    P.wing(0, (0, 1.8), (0, 1), (1, 0), [S(e, "STAIR", door="FS-WALK"), [S(e, "ENTRY", door="FS-STAIR"), P.add("FS-BOOT", "Boot and coat room", "service", 8, "store room", door="FS-STAIR")],
                                         [S(e, "PWD", door="FS-ENTRY"), S(e, "SCUL", door="FS-ENTRY")], [S(e, "LDY", door="FS-SCUL"), S(e, "MECH", door="FS-LDY")]], depth=W, wall_top=4.2)
    P.wing(1, (0, 1.8), (0, 1), (1, 0), [P.add("FS-STAIR-U", "Stair", "stair", 18, door=None), S(e, "PRI", door="FS-STAIR-U"),
                                         [S(e, "DRS", door="FS-PRI"), S(e, "PRIB", door="FS-PRI")]], depth=W, wall_top=4.2)
    # P2 living (south), open to the ridge
    P.wing(0, (4.5, 0), (0, -1), (1, 0), [S(e, "GREAT", door="FS-WALK")], depth=W, wall_top=2.7)
    # P3 kitchen + dining (north) with the woodland studio mezzanine
    P.wing(0, (14.0, 1.8), (0, 1), (1, 0), [S(e, "DIN", door="FS-WALK"), S(e, "KIT", door="FS-DIN"), P.add("FS-STAIR3", "Stair", "stair", 12, door="FS-KIT")], depth=W, wall_top=4.2)
    k3 = (30 + 42) / W
    P.wing(1, (14.0, 1.8 + k3 + 12 / W), (0, -1), (1, 0), [P.add("FS-STAIR3-U", "Stair", "stair", 12, door=None), S(e, "WSTU", door="FS-STAIR3-U"),
                                                            P.add("FS-VOID3", "Open to below", "void", (30 + 42 + 12) - 12 - 32, door=None)], depth=W, wall_top=4.2)
    # P4 guest pavilion (south) with the guest loft
    P.wing(0, (18.0, 0), (0, -1), (1, 0), [P.add("FS-STAIR2", "Stair hall", "stair", 12, door="FS-WALK"), [S(e, "GS1", door="FS-STAIR2"), S(e, "GS1B", door="FS-GS1")]], depth=W, wall_top=4.2)
    P.wing(1, (18.0, 0), (0, -1), (1, 0), [P.add("FS-STAIR2-U", "Stair", "stair", 12, door=None), [S(e, "GS2", door="FS-STAIR2-U"), S(e, "GS2B", door="FS-GS2")],
                                           P.add("FS-VOID4", "Open to below", "void", 49 - 12 - 35, door=None)], depth=W, wall_top=4.2)
    # P5 sauna pavilion (south, at the end of the walkway)
    P.wing(0, (Lw - W, 0), (0, -1), (1, 0), [S(e, "SAU", door="FS-WALK")], depth=W, wall_top=2.7)
    P.ext("FS-ENTRY", (-1, 0), cls="double", leaf="pair", w=1.83, note="main entrance from the arrival glade", name="front")
    P.ext("FS-WALK", (1, 0), cls="accessible", w=0.915, note="walkway end to the woodland path", name="woodland")
    P.ext("FS-GREAT", (0, -1), cls="double", leaf="sliding", w=3.6, note="living pavilion gable to its glade", name="glade")
    P.ext("FS-SAU", (0, -1), cls="accessible", w=0.915, note="sauna to the cold plunge deck", name="deck")
    P.win_rules.update({"FS-WALK": (2.4, 0.0, 2.6, 12)})
    def gable(id_, x0, y0, x1, y1, eave, ridge): return {"id": id_, "type": "pitched", "profile": "gable", "span": "x", "rect": [x0, y0, x1, y1], "eave": eave, "ridge": ridge, "overhang": 0.3, "gable_overhang": 0}
    rise = (W / 2) * math.tan(math.radians(50))
    l1 = 100 / W; l3 = (30 + 42 + 12) / W; l4 = (12 + 37) / W
    roof = {"type": "assembly", "items": [
        gable("R-P1", 0, 1.8, W, 1.8 + l1, 4.2, 4.2 + rise), gable("R-P2", 4.5, -82 / W, 4.5 + W, 0, 2.7, 2.7 + rise), gable("R-P3", 14.0, 1.8, 14.0 + W, 1.8 + l3, 4.2, 4.2 + rise),
        gable("R-P4", 18.0, -l4, 18.0 + W, 0, 4.2, 4.2 + rise), gable("R-P5", Lw - W, -30 / W, Lw, 0, 2.7, 2.7 + rise),
        {"id": "R-WALK", "type": "flat", "rect": [0, 0, Lw, 1.8], "z": 3.2}]}
    m = common(e, P, levels=2, ftf=ftf, eave=4.2, ridge=round(4.2 + rise, 3), roof=roof,
               overlay=[G.poly([(0, 0.9), (Lw, 0.9)], False)] + [G.circle((x, y), 3.0) for x, y in ((11, -9), (24.5, 10), (26.5, -9), (3.5, -6))],
               notes=["Five 7.5 m gabled pavilions off a raised glazed walkway (V41 FS-WALK 64 m², 1.8 m wide): entry + primary loft, living, kitchen + studio mezzanine, guest + loft, sauna.",
                      f"50 deg gables (rise {rise:.2f} m over the 7.5 m span), riven slate, no overhang on the gable ends. Living pavilion open to its ridge at {2.7 + rise:.2f} m (V41 text 6.0 m: 50 deg on 7.5 m sets the ridge; L60-D18).",
                      "Pavilions are drawn orthogonal; each one's rotation 'to its own view between trunks' is a placement parameter fixed by the tree survey (D12). Gold circles mark indicative clearings.",
                      "Screw-pile foundations under walkway and pavilions; no trenching inside tree protection zones."],
               geometry={"pavilion_w_m": W, "gable_deg": 50, "walkway_m": [round(Lw, 2), 1.8]},
               extra={"placement_parameters": {"pavilion_rotation_deg": {"P1": 0, "P2": 0, "P3": 0, "P4": 0, "P5": 0}, "set_by": "tree survey (D12) at placement"}})
    m["deviations"] = [f"living pavilion ridge {2.7 + rise:.2f} m (V41 6.0 m)", "two L60 stairs added (guest loft, studio mezzanine): V41 schedules one stair for two lofts"]
    return e, m


# =============================================================================== 7. Crystal Light Residence (light court)
def crystal():
    e = EST["bm-estate/crystal-light-residence"]; P = PB.Plan("bm-l60/estate/crystal-light-residence", "Crystal Light Residence")
    ftf = 3.5; c = 4.5; cr = 1.5; i = c + cr                  # court 9 x 9; L60 glazed corridor ring 1.5 m
    # glazed corridor ring around the light court (L60)
    for rid, x0, y0, w, d in (("CL-CORS", -i, -i, 2 * i, cr), ("CL-CORN", -i, c, 2 * i, cr), ("CL-CORW", -i, -c, cr, 2 * c), ("CL-CORE", c, -c, cr, 2 * c)):
        P.rect(rid, "Court corridor", "circulation", 0, x0, y0, w=w, d=d, wall_top=ftf, addition=True, note="L60 glazed corridor around the light court")
    # side wings: west kitchen + scullery; east stair (prism glass on the court edge) + powder + laundry + mechanical
    dW = 58 / (2 * i); dE = (24 + 6 + 14 + 14) / (2 * i)
    P.wing(0, (-i, -i), (0, 1), (-1, 0), [S(e, "SCUL", door=None), S(e, "KIT", door="CL-CORW")], depth=dW, L=2 * i, wall_top=ftf)
    P.door("CL-KIT", "CL-SCUL")
    P.wing(0, (i, -i), (0, 1), (1, 0), [S(e, "MECH", door=None), S(e, "LDY", door="CL-CORE"), S(e, "PWD", door="CL-CORE"), S(e, "STAIR", door="CL-CORE")], depth=dE, L=2 * i, wall_top=ftf)
    P.door("CL-LDY", "CL-MECH")
    X0, X1 = -i - dW, i + dE; Wd = X1 - X0
    dS = (11 + 26 + 24 + 28) / Wd; dN = (30 + 80) / Wd
    P.wing(0, (X0, -i), (1, 0), (0, -1), [S(e, "GS1B", door="CL-GS1"), S(e, "GS1"), S(e, "ENTRY"), S(e, "MUS")], depth=dS, L=Wd, wall_top=ftf)
    P.wing(0, (X0, i), (1, 0), (0, 1), [S(e, "DIN"), S(e, "GREAT")], depth=dN, L=Wd, wall_top=ftf)
    for a, b in (("CL-CORS", "CL-GS1"), ("CL-CORS", "CL-ENTRY"), ("CL-CORS", "CL-MUS"), ("CL-CORN", "CL-GREAT"),
                 ("CL-CORS", "CL-CORW"), ("CL-CORS", "CL-CORE"), ("CL-CORN", "CL-CORW"), ("CL-CORN", "CL-CORE"), ("CL-DIN", "CL-GREAT"), ("CL-KIT", "CL-DIN")):
        P.door(a, b, leaf="pocket" if a.startswith("CL-COR") and b.startswith("CL-COR") else "hinged")
    # upper: north wing over the ground north wing + east wing over the ground east wing; gallery ART on the court side
    upN = [S(e, "GS2", door=None), [S(e, "GS2B", door=None), S(e, "SPA", door="CL-PRI")], S(e, "PRI", door=None), [S(e, "DRS", door="CL-PRI"), S(e, "PRIB", door="CL-PRI")]]
    P.wing(1, (X0, i), (1, 0), (0, 1), upN, L=Wd, wall_top=ftf + 3.5)
    art = sched(e, "ART"); aw = i - X0; ad = 58 / aw
    P.rect(art["id"], art["name"], "circulation", 1, X0, i - ad, w=aw, d=ad, schedule=58, wall_top=ftf + 3.5,
           note=f"gallery over the court corridor, cantilevering {ad - cr:.2f} m over the light court")
    st = next(r for r in P.rooms if r["id"] == "CL-STAIR")
    P.room("CL-STAIR-U", "Stair", "stair", 1, st["poly"], wall_top=ftf + 3.5, addition=True, note="L60 upper landing of V41 CL-STAIR")
    for rid in ("CL-GS2", "CL-PRI"): P.door("CL-ART", rid)
    P.door("CL-STAIR-U", "CL-ART"); P.door("CL-GS2", "CL-GS2B")
    P.ext("CL-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="main entrance on the south axis", name="front")
    P.ext("CL-GREAT", (0, 1), cls="double", leaf="sliding", w=3.6, note="great room to the north garden", name="garden")
    P.ext("CL-MECH", (1, 0), cls="standard", w=0.915, note="service yard", name="service")
    P.win_rules.update({"CL-CORS": (3.0, 0.0, 2.7, 4), "CL-CORN": (3.0, 0.0, 2.7, 4), "CL-CORW": (3.0, 0.0, 2.7, 3), "CL-CORE": (3.0, 0.0, 2.7, 3), "CL-ART": (2.4, 0.0, 2.6, 6)})
    yN1 = i + (26 + 31 + 40 + 42) / Wd
    over = [G.poly([(-c, -c), (c, -c), (c, c), (-c, c)]), G.circle((0, 0), c), G.circle((0, 0), c * 2 ** 0.5)] + G.flower_of_life((0, 0), c / 2, rings=1)["primitives"]
    roof = {"type": "assembly", "items": [
        {"id": "R-S", "type": "flat", "rect": [X0, -i - dS, X1, -c], "z": ftf + 0.4},
        {"id": "R-W", "type": "flat", "rect": [X0, -c, -c, c], "z": ftf + 0.4},
        {"id": "R-N", "type": "flat", "rect": [X0, c, X1, yN1], "z": 2 * ftf + 0.4},
        {"id": "R-E", "type": "flat", "rect": [c, -c, X1, c], "z": 2 * ftf + 0.4},
        {"id": "R-MON-N", "type": "pitched", "profile": "shed", "span": "y", "rise": -1, "rect": [X0 + 2, yN1 - 3.0, X1 - 2, yN1 - 0.6], "eave": 2 * ftf + 0.4, "ridge": 2 * ftf + 1.6, "overhang": 0.0},
        {"id": "R-MON-S", "type": "pitched", "profile": "shed", "span": "y", "rise": -1, "rect": [X0 + 2, -i - dS + 0.6, X1 - 2, -i - dS + 3.0], "eave": ftf + 0.4, "ridge": ftf + 1.6, "overhang": 0.0}]}
    m = common(e, P, levels=2, ftf=ftf, eave=2 * ftf, ridge=2 * ftf + 1.6, roof=roof, overlay=over,
               notes=["Compact block around a 9 x 9 m light court open to the sky over a water mirror; a 1.5 m glazed corridor (L60) rings the court at ground level.",
                      "Upper floor on the north and east wings (V41): gallery CL-ART overlooks the court; prism-glass stair on the court edge of the east wing (V41: in the court).",
                      "Clerestory monitors (north glass) over the wings; court double height 7.0 m to the upper parapet. Gold: court square, inscribed and sqrt2 circles, flower of life.",
                      "Water mirror depth 0.15 m, drained (no deep water): child-safety and maintenance are design objectives."],
               geometry={"court_m": [9, 9], "corridor_ring_m": cr, "wings_depth_m": {"S": round(dS, 3), "N": round(dN, 3), "W": round(dW, 3), "E": round(dE, 3)}},
               extra={"landscape_features": [{"id": "light-court", "kind": "court", "poly": [[-c, -c], [c, -c], [c, c], [-c, c]], "z_m": 0},
                                             {"id": "water-mirror", "kind": "pool", "poly": [[-3, -3], [3, -3], [3, 3], [-3, 3]], "z_m": -0.15}]})
    m["deviations"] = ["prism-glass stair on the court edge of the east wing (V41: in the court)"]
    return e, m


# =============================================================================== 8. Regenerative Garden Estate (farmstead U)
def garden():
    e = EST["bm-estate/regenerative-garden-estate"]; P = PB.Plan("bm-l60/estate/regenerative-garden-estate", "Regenerative Garden Estate")
    d = 6.5; cw = 1.4
    P.rect("RG-PORCH", sched(e, "PORCH")["name"], "room", 0, 0, 0, w=16, area=32, wall_top=2.9, furnish_as="terrace", note="screened court-side porch")
    Ls = P.wing(0, (-d - cw, 0), (1, 0), (0, -1), [S(e, "GREAT", door=None), S(e, "ENTRY", door=None), S(e, "DIN", door=None), S(e, "KIT", door=None),
                                                  [S(e, "PWD", door=None), S(e, "SCUL", door="RG-KIT")]], depth=d, wall_top=2.92)
    Lw = P.wing(0, (0, 0), (0, 1), (-1, 0), [S(e, "GS2"), [S(e, "GS2B", door="RG-GS2"), S(e, "GS1B", door="RG-GS1")], S(e, "GS1"),
                                             [S(e, "DRS", door="RG-PRI"), S(e, "PRIB", door="RG-PRI")], S(e, "PRI")], depth=d,
                spine=("RG-HALL", "Sleeping wing hall", cw, None, True), wall_top=2.8)
    xe = 16.0; Le = P.wing(0, (xe, 0), (0, 1), (1, 0), [[S(e, "LDY", door=None), S(e, "MECH", door="RG-LDY")], S(e, "COLD", door="RG-LDY"), S(e, "GSTU", door="RG-COLD"), S(e, "GH", door="RG-GSTU")],
                           depth=Ls - d - cw - xe if Ls - d - cw - xe > 5 else 6.5, wall_top=2.8)
    for a, b in (("RG-GREAT", "RG-HALL"), ("RG-GREAT", "RG-PORCH"), ("RG-ENTRY", "RG-PORCH"), ("RG-GREAT", "RG-ENTRY"), ("RG-ENTRY", "RG-DIN"), ("RG-DIN", "RG-KIT"),
                 ("RG-PORCH", "RG-HALL"), ("RG-PORCH", "RG-LDY"), ("RG-PWD", "RG-ENTRY") if False else ("RG-KIT", "RG-PWD")):
        P.door(a, b, cls="double" if "PORCH" in a + b and "GREAT" in a + b else "accessible", leaf="sliding" if "PORCH" in a + b else "hinged",
               w=2.4 if "PORCH" in a + b and "GREAT" in a + b else 0.915)
    P.ext("RG-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="main entrance from the farm lane", name="front")
    P.ext("RG-GH", (0, 1), cls="accessible", leaf="sliding", w=1.8, note="greenhouse to the orchard", name="orchard")
    P.ext("RG-GSTU", (-1, 0), cls="accessible", leaf="pair", w=1.83, note="garden studio to the kitchen-garden court", name="court")
    P.ext("RG-LDY", (1, 0), cls="standard", w=0.915, note="mudroom door from the farm yard", name="yard")
    P.ext("RG-PRI", (0, 1), cls="accessible", leaf="sliding", w=1.8, note="primary suite to the orchard", name="orchard")
    P.win_rules["RG-GH"] = (4.8, 0.6, 2.6, 4); P.win_rules["RG-HALL"] = (1.8, 0.6, 2.4, 6); P.win_rules["RG-PORCH"] = (3.6, 0.0, 2.4, 4)
    de = Ls - d - cw - xe if Ls - d - cw - xe > 5 else 6.5
    rs = (d / 2) * math.tan(math.radians(35))
    def gable(id_, rect, span, eave, **k): return {"id": id_, "type": "pitched", "profile": "gable", "span": span, "rect": rect, "eave": eave, "ridge": round(eave + (min(rect[2] - rect[0], rect[3] - rect[1]) / 2) * math.tan(math.radians(35)), 3), "overhang": 0.6, **k}
    gh_y0 = Le - 40 / de
    roof = {"type": "assembly", "items": [
        gable("R-S", [-d - cw, -d, -d - cw + Ls, 0], "y", 2.92), gable("R-W", [-d - cw, 0, 0, Lw], "x", 2.8), gable("R-E", [xe, 0, xe + de, gh_y0], "x", 2.8),
        {"id": "R-GH", "type": "pitched", "profile": "gable", "span": "x", "rect": [xe, gh_y0, xe + de, Le], "eave": 2.8, "ridge": round(2.8 + de / 2 * math.tan(math.radians(35)), 3), "overhang": 0.15, "glass": True},
        {"id": "R-PORCH", "type": "flat", "rect": [0, 0, 16, 2.0], "z": 2.9}]}
    over = [G.poly([(0, 2), (16, 2), (16, 16), (0, 16)])] + G.mandala((8, 9), [1.2, 3.0, 4.8], 8)["primitives"]
    m = common(e, P, levels=1, ftf=3.0, eave=2.8, ridge=round(2.92 + rs, 3), roof=roof, overlay=over,
               notes=["U of 35 deg gabled wings around a 16 x 14 m kitchen-garden court (gold, with a Fibonacci mandala bed plan); open side to the orchard (north).",
                      "South wing: great room, entry, dining, kitchen open to the ridge (V41 5.2 m); west: sleeping wing on an L60 hall; east: laundry/mudroom, cold store, garden studio, greenhouse closing the NE corner.",
                      "V41 RG-PORCH (32 m²) is the screened porch along the court side of the south wing.",
                      "Rainwater from all gables to two cisterns (sized at placement; no yield claimed)."],
               geometry={"court_m": [16, 14], "gable_deg": 35, "kitchen_ridge_m": round(2.92 + rs, 3)},
               extra={"landscape_features": [{"id": "kitchen-garden", "kind": "court", "poly": [[0, 2], [16, 2], [16, 16], [0, 16]], "z_m": 0}]})
    return e, m


# =============================================================================== 9. Ceremonial Axis = Lemuria Signature Estate
def signature():
    e = EST["bm-estate/lemuria-signature-estate"]; P = PB.Plan("bm-l60/estate/lemuria-signature-estate", "Ceremonial Axis (Lemuria Signature Estate)")
    Wm = 12.0
    gal = split(e, "GAL", [1, 1]); gl = 35 / 1.5
    y0 = 0.0
    P.wing(0, (-Wm / 2, y0), (0, 1), (1, 0), [S(e, "ENTRY", door=None), S(e, "GREAT", door="LS-ENTRY"),
                                              [S(e, "SCUL", door="LS-KIT"), S(e, "KIT", door="LS-GREAT"), S(e, "DIN", door="LS-GREAT")],
                                              [S(e, "LDY", door="LS-KIT"), S(e, "MECH", door="LS-LDY"), S(e, "PWD", door="LS-DIN")]], depth=Wm, wall_top=4.4)
    P.door("LS-KIT", "LS-DIN"); P.door("LS-PWD", "LS-SCUL") if False else None
    # garden galleries and gate pavilion on the axis (south)
    P.rect(gal[0][0], gal[0][1], "circulation", 0, -Wm / 2, y0 - gl, w=1.5, d=gl, schedule=gal[0][3], wall_top=3.2)
    P.rect(gal[1][0], gal[1][1], "circulation", 0, Wm / 2 - 1.5, y0 - gl, w=1.5, d=gl, schedule=gal[1][3], wall_top=3.2)
    P.rect("LS-GATE", sched(e, "GATE")["name"], "room", 0, -Wm / 2, y0 - gl - 40 / Wm, w=Wm, area=40, wall_top=4.4, furnish_as="welcome lounge")
    # wings: private (west) and guest (east), each across its own court from the main block, linked by glazed bridges (L60)
    court = 8.0; d = 6.5; cw = 1.4; yC = 24 / Wm + 110 / Wm / 2; yG = yC - 1.0
    Lp0 = 166 / d; Lg0 = 151 / d
    Lp = P.wing(0, (-Wm / 2 - court, yC - Lp0 / 2), (0, 1), (-1, 0), [S(e, "WEL"), [S(e, "DRS", door="LS-PRI"), S(e, "PRIB", door="LS-PRI")], S(e, "PRI")], depth=d,
                spine=("LS-PHALL", "Private wing hall", cw, None, True), wall_top=3.2)
    Lg = P.wing(0, (Wm / 2 + court, yC - Lg0 / 2), (0, 1), (1, 0), [S(e, "GS1"), [S(e, "GS1B", door="LS-GS1"), S(e, "GS2B", door="LS-GS2")], S(e, "GS2"), S(e, "LIB"),
                                                         S(e, "GS3"), [P.add("LS-LIN", "Linen", "service", 8, "store room"), S(e, "GS3B", door="LS-GS3")]], depth=d,
                spine=("LS-GHALL", "Guest wing hall", cw, None, True), wall_top=3.2)
    P.rect("LS-LINKW", "Glazed link (private court)", "circulation", 0, -Wm / 2 - court, yG, w=court, d=2.0, wall_top=3.2, addition=True, note="L60 link across the private court")
    P.rect("LS-LINKE", "Glazed link (guest court)", "circulation", 0, Wm / 2, yG, w=court, d=2.0, wall_top=3.2, addition=True, note="L60 link across the guest court")
    for a, b in (("LS-GATE", gal[0][0]), ("LS-GATE", gal[1][0]), (gal[0][0], "LS-ENTRY"), (gal[1][0], "LS-ENTRY"),
                 ("LS-GREAT", "LS-LINKW"), ("LS-LINKW", "LS-PHALL"), ("LS-GREAT", "LS-LINKE"), ("LS-LINKE", "LS-GHALL")):
        P.door(a, b, cls="accessible", leaf="hinged")
    P.door("LS-ENTRY", "LS-GREAT", cls="double", leaf="pair", w=1.83)
    P.ext("LS-GATE", (0, -1), cls="double", leaf="pair", w=2.4, note="main entrance: gate pavilion on the axis", name="front")
    P.ext("LS-ENTRY", (0, -1), cls="double", leaf="pair", w=1.83, note="entry from the ceremonial garden on the axis", name="garden")
    P.ext("LS-GREAT", (0, 1), cls="double", leaf="pair", w=2.4, note="axis continues north to the view", name="axis")
    P.ext("LS-MECH", (1, 0), cls="standard", w=0.915, note="service yard", name="service")
    P.ext("LS-WEL", (0, 1), cls="accessible", leaf="sliding", w=1.8, note="wellness to the private court", name="court")
    P.win_rules.update({gal[0][0]: (2.4, 0.0, 2.6, 8), gal[1][0]: (2.4, 0.0, 2.6, 8), "LS-LINKW": (2.4, 0.0, 2.6, 2), "LS-LINKE": (2.4, 0.0, 2.6, 2)})
    yE = 24 / Wm; yGr = yE + 110 / Wm; yEnd = (24 + 110 + 88 + 34) / Wm
    roof = {"type": "assembly", "items": [
        {"id": "R-GATE", "type": "flat", "rect": [-Wm / 2, y0 - gl - 40 / Wm, Wm / 2, y0 - gl], "z": 4.8},
        {"id": "R-GALW", "type": "flat", "rect": [-Wm / 2, y0 - gl, -Wm / 2 + 1.5, y0], "z": 3.6}, {"id": "R-GALE", "type": "flat", "rect": [Wm / 2 - 1.5, y0 - gl, Wm / 2, y0], "z": 3.6},
        {"id": "R-ENTRY", "type": "flat", "rect": [-Wm / 2, 0, Wm / 2, yE], "z": 4.8, "fascia_from": 3.6},
        {"id": "R-GREAT", "type": "flat", "rect": [-Wm / 2, yE, Wm / 2, yGr], "z": 6.6, "fascia_from": 4.8},
        {"id": "R-SERV", "type": "flat", "rect": [-Wm / 2, yGr, Wm / 2, yEnd], "z": 4.8},
        {"id": "R-WP", "type": "flat", "rect": [-Wm / 2 - court - cw - d, yC - Lp / 2, -Wm / 2 - court, yC + Lp / 2], "z": 3.6, "planted": True},
        {"id": "R-WG", "type": "flat", "rect": [Wm / 2 + court, yC - Lg / 2, Wm / 2 + court + cw + d, yC + Lg / 2], "z": 3.6, "planted": True},
        {"id": "R-LW", "type": "flat", "rect": [-Wm / 2 - court, yG, -Wm / 2, yG + 2.0], "z": 3.4}, {"id": "R-LE", "type": "flat", "rect": [Wm / 2, yG, Wm / 2 + court, yG + 2.0], "z": 3.4}]}
    axis = G.poly([(0, y0 - gl - 40 / Wm - 10), (0, yEnd + 10)], False)
    over = [axis, G.poly([(-Wm / 2 + 1.5, y0 - gl), (Wm / 2 - 1.5, y0 - gl), (Wm / 2 - 1.5, y0), (-Wm / 2 + 1.5, y0)])] + G.mandala((0, -gl / 2), [1.2, 3.0, 4.2], 8, petals=6)["primitives"] + G.vesica((0, y0 - gl - 40 / Wm), 2.4, 90)["primitives"]
    m = common(e, P, levels=1, ftf=3.6, eave=3.2, ridge=6.6, roof=roof, overlay=over,
               notes=[f"North-south axis {yEnd + gl + 40 / Wm:.1f} m from gate to service court (V41: 84 m incl. forecourt and north garden): gate pavilion, ceremonial garden between two galleries (V41 LS-GAL 70 m², split a/b), entry hall, great room.",
                      "Private (west) and guest (east) wings stand across their own 8 m courts, reached by glazed links (L60) from the great room; planted wing roofs.",
                      "Stepped flat roofs rising to the great room (V41 6.2 m; parapet +0.4). Gold: the axis, the garden mandala (Fibonacci radii, 6 vesica petals) and the gate vesica.",
                      "Symbolic and proportional language only; no ceremonial or cultural use is implied without consultation."],
               geometry={"axis_length_drawn_m": round(yEnd + gl + 40 / Wm, 2), "garden_m": [Wm - 3.0, round(gl, 2)], "court_w_m": court},
               extra={"landscape_features": [{"id": "ceremonial-garden", "kind": "court", "poly": [[-Wm / 2 + 1.5, y0 - gl], [Wm / 2 - 1.5, y0 - gl], [Wm / 2 - 1.5, y0], [-Wm / 2 + 1.5, y0]], "z_m": 0}]})
    return e, m


ESTATES = [aqua, golden, earth, mountain, sacred, forest, crystal, garden, signature]


def models():
    out = []
    for f in ESTATES:
        e, m = f(); out.append((e, m))
    return out


def packages():
    return [base_package(e, m) for e, m in models()]


if __name__ == "__main__":
    import drawing_engine as E
    for e, m in models():
        errs, _ = E.validate(m)
        sch = [r for r in m["rooms"] if r.get("schedule_m2")]
        add = [r for r in m["rooms"] if r.get("l60_addition")]
        tot = sum(E.area(r["poly"]) for r in m["rooms"] if r["kind"] != "void")
        print(f"{m['id']:<48} rooms {len(m['rooms']):>3} sched {len(sch):>2}/{len(e['room_schedule'])} doors {len(m['doors']):>3} win {len(m['windows']):>3} "
              f"gross {tot:7.1f} (V41 target {e['conceptual_dimensions']['target_enclosed_m2']}) add {sum(E.area(r['poly']) for r in add):6.1f} errs {len(errs)}")
        for x in errs[:6]: print("    ", x)
