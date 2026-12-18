"""V46-A task A5: the nine Phase 1 packages taken through concept plan and massing.

Input  docs/master-plan/phase1-designs-v42.json (V42-A packages; every area is READ from it, none retyped).
Output OUTDIR/<package>.obj (Z up, m, package local), OUTDIR/phase1_sheet_<package>.png (plans + front
elevation), and docs/master-plan/phase1-massing-v46.json (bm-phase-massing/1) with, per package:
buildings (rooms with rectangles, doors with normals, windows, covered areas, exterior dimensions,
roof, materials), the area and threshold re-check, an experience block (arrival, entrances, routes,
cameras, interaction and education anchors) and a placement envelope.

    python3 docs/master-plan/phase1_massing_v46.py OUTDIR

Fails if: any room's plan area misses the schedule by > 3 %; a package's enclosed plan total misses the
V42 package by > 3 %; a permit threshold is exceeded by the PLAN area; a door does not fit its wall or has
no 1.5 m approach; a room is unreachable; a ground room is not step-free from the accessible entrance;
the hay barn is < 15 m from the stable; an education anchor names an unknown topic.
Status: concept for internal review. Thresholds and code objectives need professional validation; no
placement, survey, engineering or entitlement.
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from facility_kit import Room, Building, layout, check, to_record, write_obj, sheet, experience, placement, AREA_TOL

SRC = json.loads((HERE / "phase1-designs-v42.json").read_text())
PKG = {i["id"].split("/")[1]: i for i in SRC["items"]}
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "phase1_massing"); OUT.mkdir(parents=True, exist_ok=True)

def A(pkg, prefix):
    """area of the V42 room whose name starts with prefix (fails if missing or ambiguous)"""
    m = [r for r in PKG[pkg]["rooms"] if r["name"].startswith(prefix)]
    assert len(m) == 1, (pkg, prefix, [r["name"] for r in m]); return m[0]["area_m2"]

def split(total, parts):
    """split a V42 room into named sub-rooms by fractions; the last takes the rounding remainder"""
    s = sum(f for _, f in parts); out = []; acc = 0
    for k, (n, f) in enumerate(parts):
        a = round(total * f / s, 2) if k < len(parts) - 1 else round(total - acc, 2); acc += a; out.append((n, a))
    return out

P = {}  # package -> (buildings, extras)

# --- L farm stand ------------------------------------------------------------
fs = Building("bm-program/l-farm-stand/stand", "Farm stand", 4.4, [[
    (None, [Room("FS-01", "Sales room", A("l-farm-stand", "Sales room"), note="north-lit; produce tables on the arrival side")]),
    (None, [Room("FS-02", "Cold display and store", A("l-farm-stand", "Cold display"), "cold", "walk-in cooler")])]],
    [("FS-01", "ext:front", "public", "pair", "main entrance under the porch"), ("FS-01", "FS-02", "standard", "insulated", "cooler door"),
     ("FS-02", "ext:back", "standard", "insulated", "delivery door")],
    roof="gable", floor_to_floor=3.4, materials=["oak", "limestone plinth", "zinc", "glass"], use="small agricultural sales",
    porch=[("front", 8.0, 3.0, "oak porch, 24 m2 covered, not enclosed")])
P["l-farm-stand"] = ([fs], dict(
    arrival=(0, -30), seq=["SR-150 turn-in", "valley-oak allée", "bioswale parking for 20", "porch steps-free ramp at 1:20", "sales room"],
    landmarks=["valley-oak allée", "porch with produce crates", "farm fields behind"],
    inter=[("FS-01", "browse", "produce tables with seasonal crops and their farm origin"), ((0, -7.0, 0.9), "sit", "porch bench in the shade")],
    edu=[("regenerative-farming", "FS-01", "produce tables", "What is in season and how it was grown on the market farm"),
         ("water-conservation", (0, -9.0), "bioswale parking", "The planted swale beside the parking that slows and cleans runoff")],
    story="A small oak-and-stone building on the highway that says 'working farm' before anything else.",
    cams=["approach from SR-150", "sales room interior", "cooler"], light="porch: shielded downlights <= 3000 K; interior north light by day",
    place=(5.0, "slab on grade on a stone plinth, finished floor 0.15 m above grade with a 1:20 approach",
           "SR-150 frontage; parking and turn-in to Caltrans encroachment standards", ["Caltrans scenic highway setback", "OS-20 lot only per framework", "enclosed area <= 400 sf (ZC)"],
           "valley-oak allée, bioswale parking, native meadow")))

# --- L trailhead -------------------------------------------------------------
rr = split(A("l-trailhead", "Restroom"), [("Restroom A (single-user, accessible)", 1), ("Restroom B (single-user, accessible)", 1)])
th = Building("bm-program/l-trailhead/restroom", "Trailhead restroom", 3.0, [[
    (None, [Room("TH-01", rr[0][0], rr[0][1], "wet")]), (None, [Room("TH-02", rr[1][0], rr[1][1], "wet")])]],
    [("TH-01", "ext:front", "accessible", "hinged", ""), ("TH-02", "ext:front", "accessible", "hinged", "")],
    roof="shed", floor_to_floor=3.0, materials=["rammed earth", "oak", "corten"], use="trailhead restroom", glazing="clerestory",
    open_structures=[("Shade shelter", 6.0, 6.0, 0.0, -8.0, "36 m2 open steel-and-oak roof, not enclosed")])
P["l-trailhead"] = ([th], dict(
    arrival=(0, -30), seq=["parking", "trail map wall", "shade shelter", "restrooms", "trail start"],
    landmarks=["trail map wall", "steel-and-oak shade roof", "bike racks and water station"],
    inter=[((0, -8.0, 1.4), "read", "trail map wall with routes, distances and fire-season closures"), ((2.5, -8.0, 0.9), "refill", "water station")],
    edu=[("native-ecology", (0, -8.0), "trail map wall", "The habitats along each trail: oak woodland, chaparral, creek corridor"),
         ("community-stewardship", (0, -8.0), "fire-season notice", "Defensible space and fire-season trail closures")],
    story="Rammed-earth walls show their layers: the building is made from the ground the trails cross.",
    cams=["trailhead at morning", "restroom front"], light="no exterior light after dusk except shielded step lights",
    place=(8.0, "rammed earth on a concrete footing; restroom floor at grade", "public arrival road; on-site wastewater (county EH)", ["septic siting per county EH", "Dark Sky"],
           "oak shade, bike racks, water station")))

# --- H market barn -----------------------------------------------------------
side = [("MB-02", "Workshop"), ("MB-03", "Seed and dry store"), ("MB-04", "Farm office and crew room"), ("MB-05", "Restrooms and showers")]
mb = Building("bm-program/h-market-barn/barn", "Market farm barn", 18.0, [[
    (None, [Room("MB-01", "Equipment bay (3 drive-through bays)", A("h-market-barn", "Equipment bay"), "service")]),
    (None, [Room(i, n, A("h-market-barn", n), "wet" if "Restroom" in n else "room") for i, n in side])]],
    [("MB-01", "ext:front", "barn", "sliding", "bay 1", .17), ("MB-01", "ext:front", "barn", "sliding", "bay 2", .5), ("MB-01", "ext:front", "barn", "sliding", "bay 3", .83),
     ("MB-01", "ext:back", "barn", "sliding", "bay 1 through", .17), ("MB-01", "ext:back", "barn", "sliding", "bay 2 through", .5), ("MB-01", "ext:back", "barn", "sliding", "bay 3 through", .83),
     ("MB-02", "ext:front", "vehicle", "roller", "workshop yard door"), ("MB-02", "MB-01", "standard", "hinged", ""), ("MB-03", "MB-02", "standard", "hinged", ""),
     ("MB-03", "ext:right", "standard", "hinged", "seed delivery"), ("MB-04", "ext:right", "accessible", "hinged", "crew and visitor entrance"),
     ("MB-04", "MB-05", "accessible", "hinged", ""), ("MB-05", "ext:back", "standard", "hinged", "field crew entrance")],
    roof="gable", floor_to_floor=6.0, eave=5.8, ridge=9.6, materials=["glulam oak", "zinc standing seam with PV", "corten", "glass"], use="agricultural structure")
# --- H packing shed ----------------------------------------------------------
cold = split(A("h-packing", "Cold rooms"), [("Cold room 1", 1), ("Cold room 2", 1), ("Cold room 3", 1)])
pk = Building("bm-program/h-packing/shed", "Packing and processing shed", 12.0, [[
    (None, [Room("PK-03", "Dispatch dock (covered loading)", A("h-packing", "Dispatch"), "service")]),
    (None, [Room("PK-01", "Wash and pack line", A("h-packing", "Wash"), "room", "food-safe finishes, floor drains")]),
    (None, [Room(f"PK-0{4 + k}", n, a, "cold") for k, (n, a) in enumerate(cold)])]],
    [("PK-01", "ext:front", "double", "hinged", "crew entrance"), ("PK-01", "PK-03", "double", "strip curtain", ""),
     ("PK-03", "ext:left", "vehicle", "roller", "truck dock"), ("PK-01", "PK-04", "standard", "insulated", ""), ("PK-01", "PK-05", "standard", "insulated", ""),
     ("PK-01", "PK-06", "standard", "insulated", "")],
    roof="shed", floor_to_floor=5.0, materials=["cedar board-and-batten", "insulated steel frame", "zinc", "glass"], use="food processing", glazing="clerestory", pos=(40.0, 0.0, 0))
# --- H greenhouses -----------------------------------------------------------
gh = []
for k in range(3):
    nm = ["Greenhouse 1", "Greenhouse 2", "Greenhouse 3"][k]
    gh.append(Building(f"bm-program/h-greenhouses/gh{k + 1}", nm, 9.6, [[(None, [Room(f"GH-0{k + 1}", nm, A("h-greenhouses", nm), "room")])]],
                       [(f"GH-0{k + 1}", "ext:left", "double", "sliding", "headhouse end"), (f"GH-0{k + 1}", "ext:right", "double", "sliding", "field end")],
                       roof="vault", floor_to_floor=3.2, eave=2.6, ridge=4.6, glazing="full", materials=["galvanised steel hoops", "polycarbonate (Class A covering TBC)"],
                       use="agricultural structure", pos=(0.0, 34.0 + 12.0 * k, 0)))
P["h-market-farm"] = ([mb, pk] + gh, dict(
    arrival=(-30, -30), seq=["SR-150 farm gate", "gravel yard", "barn crew entrance", "packing shed", "greenhouse row", "fields"],
    landmarks=["barn gable with PV roof seen from the highway", "greenhouse row", "hedgerows"],
    inter=[("MB-01", "inspect", "tractor and implements in the equipment bay"), ("PK-01", "work", "wash-and-pack line: from field crate to market box"),
           ("GH-01", "propagate", "seed trays in the propagation house"), ((20.0, 20.0, 0.9), "compost", "compost yard turning bays")],
    edu=[("regenerative-farming", (20.0, 20.0), "compost yard", "Compost returns crop residue to the fields"),
         ("regenerative-farming", "GH-01", "propagation house", "Starting transplants under cover extends the season"),
         ("permaculture", (-25.0, 0.0), "hedgerow", "Native hedgerow of toyon and coffeeberry as windbreak and pollinator habitat"),
         ("water-conservation", "GH-02", "drip-irrigated beds", "Drip lines feed each plant at the root"),
         ("renewable-energy", "MB-01", "barn roof PV", "The barn roof carries the farm's solar array"),
         ("water-conservation", "PK-01", "rainwater to cistern", "Roof water from the shed is stored for wash-down")],
    story="Big timber, plain metal and working light: the farm buildings show how food is grown and handled.",
    cams=["barn and fields from the highway", "barn: equipment bay interior", "barn: workshop", "packing shed approach", "packing: wash line",
          "packing: cold room", "greenhouse 1 approach", "greenhouse 1 interior"],
    light="yard: fully shielded pole lights on motion sensors, <= 3000 K; greenhouses unlit at night (Dark Sky)",
    place=(3.0, "slabs on grade; greenhouses on pier footings; finished floors 0.15 m above yard, flush thresholds at barn bays",
           "SR-150 farm gate; truck turning in yard; fire apparatus access to every building", ["FEMA floodplain on the highway strip: confirm finished-floor elevations",
           "ag structure / processing thresholds per framework (reading of 'up to 20,000 sf' open)", "active well setback"], "hedgerows, windbreak, gravel yard, compost yard")))

# --- I farmworker homes -------------------------------------------------------
def home2(i, name, area, pos):
    hall = 14.4; beds = (14.4, 8.0, 9.6); lkd = round(area - hall - sum(beds), 2)
    return Building(f"bm-program/i-farmworker-homes/home{i}", name, 8.0, [[
        (None, [Room(f"H{i}-01", "Living, kitchen and dining", lkd)]), (None, [Room(f"H{i}-02", "Hall", hall, "circulation")]),
        (None, [Room(f"H{i}-03", "Bedroom 1", beds[0]), Room(f"H{i}-04", "Bathroom (step-free)", beds[1], "wet"), Room(f"H{i}-05", "Bedroom 2", beds[2])])]],
        [(f"H{i}-01", "ext:front", "accessible", "hinged", "front door to the courtyard"), (f"H{i}-01", f"H{i}-02", "open", "none", ""),
         (f"H{i}-02", f"H{i}-03", "standard", "hinged", ""), (f"H{i}-02", f"H{i}-04", "accessible", "pocket", ""), (f"H{i}-02", f"H{i}-05", "standard", "hinged", ""),
         (f"H{i}-02", "ext:back", "accessible", "hinged", "garden door")],
        roof="gable", floor_to_floor=3.0, materials=["clay plaster over timber frame", "oak", "zinc", "terracotta"], use="farmworker dwelling", pos=pos,
        porch=[("front", 6.0, 2.4, "deep porch")])
def home3(i, name, area, pos):
    hall = 18.0; beds = (15.0, 8.8, 15.8); bed3 = 15.45; lkd = round(area - hall - sum(beds) - bed3, 2)
    return Building(f"bm-program/i-farmworker-homes/home{i}", name, 9.0, [[
        (None, [Room(f"H{i}-01", "Living, kitchen and dining", lkd), Room(f"H{i}-06", "Bedroom 3", bed3)]), (None, [Room(f"H{i}-02", "Hall", hall, "circulation")]),
        (None, [Room(f"H{i}-03", "Bedroom 1", beds[0]), Room(f"H{i}-04", "Bathroom (step-free)", beds[1], "wet"), Room(f"H{i}-05", "Bedroom 2", beds[2])])]],
        [(f"H{i}-01", "ext:front", "accessible", "hinged", "front door to the courtyard"), (f"H{i}-01", f"H{i}-02", "open", "none", "", .3),
         (f"H{i}-02", f"H{i}-06", "standard", "hinged", ""), (f"H{i}-02", f"H{i}-03", "standard", "hinged", ""), (f"H{i}-02", f"H{i}-04", "accessible", "pocket", ""),
         (f"H{i}-02", f"H{i}-05", "standard", "hinged", ""), (f"H{i}-02", "ext:back", "accessible", "hinged", "garden door", .5)],
        roof="gable", floor_to_floor=3.0, materials=["clay plaster over timber frame", "oak", "zinc", "terracotta"], use="farmworker dwelling", pos=pos,
        porch=[("front", 6.0, 2.4, "deep porch")])
fw = [home2(1, "Home 1 (2 bed)", A("i-farmworker-homes", "Home 1"), (-7.0, 13.0, 0)), home2(2, "Home 2 (2 bed)", A("i-farmworker-homes", "Home 2"), (7.0, 13.0, 0)),
      home3(3, "Home 3 (3 bed)", A("i-farmworker-homes", "Home 3"), (-7.0, -13.5, 180)), home3(4, "Home 4 (3 bed)", A("i-farmworker-homes", "Home 4"), (7.0, -13.5, 180))]
sh = split(A("i-farmworker-homes", "Shared laundry"), [("Gathering room", 28), ("Laundry", 12)])
fw.append(Building("bm-program/i-farmworker-homes/shared", "Shared laundry and gathering room", 5.0, [[
    (None, [Room("SH-01", sh[0][0], sh[0][1])]), (None, [Room("SH-02", sh[1][0], sh[1][1], "service")])]],
    [("SH-01", "ext:front", "double", "hinged", "to the courtyard"), ("SH-01", "SH-02", "accessible", "hinged", ""), ("SH-02", "ext:back", "standard", "hinged", "drying yard")],
    roof="gable", floor_to_floor=3.0, materials=["clay plaster", "oak", "zinc"], use="farmworker shared room", pos=(19.0, 0.0, 270)))
P["i-farmworker-homes"] = (fw, dict(
    arrival=(-26, 0), seq=["farm road", "shared parking under oaks", "courtyard gate", "courtyard garden and shade tree", "home porches"],
    landmarks=["courtyard shade tree", "porches facing the courtyard", "Lion Canyon creek buffer beyond"],
    inter=[("SH-01", "gather", "shared table for meals and meetings"), ((0, 0, 0.9), "tend", "courtyard kitchen garden beds")],
    edu=[("permaculture", (0, 0), "courtyard kitchen garden", "Zone 1 garden: herbs and vegetables a step from every door"),
         ("sustainable-construction", "H1-01", "clay plaster walls", "Thick clay plaster evens out temperature and humidity"),
         ("native-ecology", (-26, 20), "riparian buffer", "The homes stay back from the creek so steelhead habitat stays shaded and clean")],
    story="Farmworker homes at the same material standard as the estates: dignity is part of the design brief.",
    cams=["courtyard at evening", "home 1 living", "home 1 bedroom 1"], light="porch lights shielded, 2700 K; courtyard path lights at knee height",
    place=(10.0, "slab on grade, step-free thresholds (<= 13 mm)", "farm road to 030-235; fire apparatus within 45 m of every door",
           ["build back from the FEMA Zone A creek strip and steelhead critical habitat", "max 4 farmworker units per lot (ZC); a 5th unit or complex needs a PD permit",
            "bona-fide agriculture on the same lot (RV-P1-FARMWORKER-LOT)"], "courtyard garden, shade tree, riparian buffer restoration")))

# --- N private stable ---------------------------------------------------------
st_total = A("n-private-stable", "Stable"); stall = 3.6 * 3.6; aisle = 3.6 * 14.4; groom = round(st_total - 8 * stall - aisle, 2)
stalls_l = [Room(f"ST-L{k + 1}", f"Stall L{k + 1}", round(stall, 2), "room") for k in range(4)]
stalls_r = [Room(f"ST-R{k + 1}", f"Stall R{k + 1}", round(stall, 2), "room") for k in range(4)]
stb = Building("bm-program/n-private-stable/stable", "Private stable", 14.4, [[
    (3.6, stalls_l), (3.6, [Room("ST-A", "Aisle", round(aisle, 2), "circulation")]), (3.6, stalls_r),
    (None, [Room("ST-G", "Grooming, wash-down and first-aid bay", groom, "room", "part of the V42 stable area")]),
    (None, [Room("ST-T", "Tack and feed room", A("n-private-stable", "Tack"), "service")])]],
    [("ST-A", "ext:front", "aisle", "sliding", "aisle door"), ("ST-A", "ext:back", "aisle", "sliding", "paddock end")] +
    [(s.id, "ST-A", "stall", "sliding", "") for s in stalls_l] + [("ST-A", s.id, "stall", "sliding", "") for s in stalls_r] +
    [("ST-G", "ext:front", "double", "sliding", "yard"), ("ST-G", "ext:back", "double", "sliding", "paddock"), ("ST-G", "ST-T", "accessible", "hinged", ""),
     ("ST-T", "ext:right", "accessible", "hinged", "feed delivery")],
    roof="gable", floor_to_floor=4.2, materials=["oak frame", "cedar board-and-batten", "zinc"], use="private animal keeping",
    open_structures=[("Covered wash rack", 4.0, 4.0, 4.0, -10.2, "covered, not enclosed"),
                     ("Hay barn (open sides)", 15.0, 10.0, 0.0, 0.0, "150 m2 covered; placed in the package, see pos")])
# hay barn as its own open structure building so separation can be measured
stb.open_structures = stb.open_structures[:1]
hay = Building("bm-program/n-private-stable/hay-barn", "Hay barn (open sides)", 10.0, [[(None, [Room("HB-01", "Hay storage (open sides)", 150.0, "open")])]],
               [("HB-01", "ext:front", "open", "none", "open side", .5)], roof="gable", floor_to_floor=5.0, walls=False, glazing="none",
               materials=["steel frame", "zinc"], use="hay storage", pos=(0.0, 0.0, 0))
P["n-private-stable"] = ([stb, hay], dict(
    arrival=(0, -28), seq=["Sulphur Mountain Rd gate", "stable yard", "aisle door", "paddocks", "pond trail"],
    landmarks=["stable gable and cupola", "paddocks on the grassland", "restored 0.8-ac pond"],
    inter=[("ST-G", "groom", "grooming and wash-down bay"), ("ST-L1", "visit", "stall door with horse name board"), ("ST-T", "prepare", "tack and feed room")],
    edu=[("community-stewardship", "ST-T", "hay stored away from the stable", "Why hay is kept 15 m from the horses: fire separation"),
         ("native-ecology", (0, 40), "restored pond", "The 0.8-ac pond restored for wildlife and the paddock water cycle")],
    story="Working-ranch vernacular: board-and-batten, metal roofs, deep shade.",
    cams=["stable aisle", "paddocks to the pond", "grooming bay"], light="aisle lights on timers, shielded, 3000 K; no yard floodlights",
    place=(5.0, "slab on grade with stall mats; aisle level with the yard", "Sulphur Mountain Rd; truck and trailer turning in the yard",
           ["horse numbers per Art. 7 limits (animal units per lot)", "public equestrian centre = CUP (Phase 2)", "landslide mapping on N (structures.geojson flag)"],
           "paddocks on grassland, round pen, 40 x 60 m open-air private arena, pond restoration")))

# --- K accessory energy ------------------------------------------------------
en = Building("bm-program/k-accessory-energy/enclosure", "Battery and inverter enclosure (per cluster)", 3.0,
              [[(None, [Room("KE-01", "Battery and inverter room", A("k-accessory-energy", "Battery"), "service", "non-combustible")])]],
              [("KE-01", "ext:front", "double", "hinged", "service doors, outward opening")], roof="flat", floor_to_floor=3.0, glazing="none",
              materials=["concrete", "corten louvres", "zinc"], use="accessory energy",
              open_structures=[("Ground-mounted array (where roofs are short)", 20.0, 6.0, 0.0, -12.0, "low racks; >= 3 m clear of the enclosure")])
P["k-accessory-energy"] = ([en], dict(
    arrival=(0, -25), seq=["service track", "gravel apron", "enclosure doors"], landmarks=["louvred corten enclosure", "low array"],
    inter=[("KE-01", "read", "system display: PV output, battery state, outage mode")],
    edu=[("renewable-energy", "KE-01", "battery and inverter enclosure", "How the cluster stores midday sun for the evening"),
         ("renewable-energy", (0, -12), "ground array", "Panels on low racks where roofs are not enough")],
    story="Honest infrastructure: small, screened and readable.", cams=["enclosure approach"], light="none at night except a shielded service light",
    place=(10.0, "concrete slab with containment curb", "service track; fire apparatus access", ["NFPA 855 / fire-code separations (3 m to buildings assumed)",
           "the 350-055 microgrid hub is Tier 2 (CUP), not this package"], "gravel apron, wildlife-permeable fence")))

# --- R trails and meditation stations -----------------------------------------
ms = Building("bm-program/r-trails-and-stations/station", "Meditation station (one of five)", 3.0,
              [[(None, [Room("MS-01", "Station platform (open)", 9.0, "open", "stone bench, no walls")])]],
              [("MS-01", "ext:front", "open", "none", "trail side"), ("MS-01", "ext:back", "open", "none", "view side")],
              roof="shed", floor_to_floor=2.8, walls=False, glazing="none", materials=["dry-stone seat", "oak roof", "limestone"], use="natural park shelter")
P["r-trails-and-stations"] = ([ms], dict(
    arrival=(0, -40), seq=["trailhead", "trail through oak woodland", "station on a knoll", "view"], landmarks=["oak roof on the skyline below the ridge", "stone bench"],
    inter=[("MS-01", "rest", "sit and look out; the bench faces the long view")],
    edu=[("native-ecology", "MS-01", "view interpretation", "What you see from here: woodland, chaparral, creek corridor"),
         ("community-stewardship", (0, -6), "trail marker", "Stay on trail: protecting wetlands, steelhead habitat and dark skies")],
    story="Five quiet stations; each is a roof, a bench and a view.", cams=["station at sunrise", "trail through oak woodland"], light="unlit (Dark Sky)",
    place=(20.0, "four pin footings; no grading beyond the platform", "trail only; no vehicle access", ["avoid wetlands and steelhead habitat",
           "below the ridgeline", "no structure in mapped sensitive resource areas (protected; not published here)"], "trail corridor, native planting restored after footings")))

# ------------------------------------------------------------------ run
# position the hay barn >= 15 m clear of the stable
layout(stb); layout(hay); hay.pos = (stb.W / 2 + 15.0 + hay.W / 2 + 0.01, 0.0, 0)
errors, packages = [], []
PKG_OF = {"l-farm-stand": ["l-farm-stand"], "l-trailhead": ["l-trailhead"], "h-market-farm": ["h-market-barn", "h-packing", "h-greenhouses"],
          "i-farmworker-homes": ["i-farmworker-homes"], "n-private-stable": ["n-private-stable"], "k-accessory-energy": ["k-accessory-energy"],
          "r-trails-and-stations": ["r-trails-and-stations"]}
LIMITS = SRC["limits_m2"]
for key, (blds, x) in P.items():
    recs = []
    for b in blds:
        layout(b); rep, e = check(b); errors += e; recs.append(to_record(b, rep))
    # package totals per V42 package
    totals = []
    for v42 in PKG_OF[key]:
        mine = [b for b in blds if b.id.split("/")[1] == v42]
        plan = round(sum((r.rect[2] - r.rect[0]) * (r.rect[3] - r.rect[1]) for b in mine for r in __import__("facility_kit").rooms_of(b).values() if r.kind != "open"), 1)
        want = PKG[v42]["enclosed_or_covered_m2"]
        ok = (abs(plan / want - 1) <= AREA_TOL) if want else plan == 0
        if not ok: errors.append(f"{v42}: plan enclosed {plan} vs V42 {want}")
        thr = None
        if PKG[v42].get("threshold_check"):
            t = PKG[v42]["threshold_check"]; lim = t["limit_m2"]
            each = [round(b.W * b.depth, 1) for b in mine] if v42 == "h-greenhouses" else [plan]
            thr = {"limit": t["limit"], "limit_m2": lim, "plan_m2": each, "ok": all(a <= lim for a in each)}
            if not thr["ok"]: errors.append(f"{v42}: plan {each} over {lim}")
        totals.append({"package": f"bm-program/{v42}", "v42_enclosed_m2": want, "plan_enclosed_m2": plan, "ok": ok, "threshold_recheck": thr})
    exp, e = experience(blds, x["arrival"], x["seq"], x["landmarks"], x["inter"], x["edu"], x["story"], x["cams"], x["light"]); errors += e
    pl = placement(blds, *x["place"])
    packages.append({"id": f"bm-program/{key}", "v42_packages": [f"bm-program/{v}" for v in PKG_OF[key]], "element": PKG[PKG_OF[key][0]]["element"],
                     "permit_path": [PKG[v]["permit_path"] for v in PKG_OF[key]], "totals": totals, "buildings": recs, "experience": exp, "placement": pl,
                     "massing_obj": f"OUTDIR/{key}.obj"})
    write_obj(OUT / f"{key}.obj", blds, f"{key} V46-A phase-1 concept massing from phase1-designs-v42.json")
    sheet(OUT / f"phase1_sheet_{key}.png", f"{key} — V46-A concept plans and front elevations (not approved, not placed)", blds)

sep = hay.pos[0] - hay.W / 2 - stb.W / 2
if sep < 15.0: errors.append(f"hay barn {sep:.2f} m from stable < 15 m")
fw_units = len([b for b in fw if "/home" in b.id])
if fw_units > LIMITS["farmworker_units_per_lot"]: errors.append("more than 4 farmworker units")
doc = {"schema": "bm-phase-massing/1", "revision": "V46-A", "phase": 1, "source": "docs/master-plan/phase1-designs-v42.json (V42-A)",
       "status": "concept plans and massing for internal review; not placed, engineered or entitled; code objectives need professional validation",
       "checks": {"area_tolerance": AREA_TOL, "min_room_dimension_m": 1.525, "door_approach_m": 1.5, "hay_barn_separation_m": round(sep, 2), "farmworker_units": fw_units},
       "consumers": {"codex": "rebuild each building from rooms[].rect_m, exterior_m, roof and doors[]; OBJ is a reference, not a production asset",
                     "worlds": "experience.* are hints for the existing Worlds owners; no game identity or mission record is created here"},
       "packages": packages, "review_items_carried": [r["id"] for r in SRC["review_items"]]}
if errors:
    print("\n".join(errors)); sys.exit(1)
(HERE / "phase1-massing-v46.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
for p in packages:
    print(p["id"], [(t["package"].split("/")[1], t["v42_enclosed_m2"], t["plan_enclosed_m2"]) for t in p["totals"]], len(p["buildings"]), "buildings")
print("hay barn separation", round(sep, 2), "m; farmworker units", fw_units)
