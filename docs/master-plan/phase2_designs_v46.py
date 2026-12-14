"""V46-A task A4: Phase 2 (Tier 2) architectural packages.

Program source: docs/master-plan/master-program-v41.json (elements, permit paths, review items) and
docs/land-and-program-framework.md (use table, tiers). Building envelopes are taken from the twin's
phase-2 structures (structures.geojson, scenario 'phase2'): every building type here is checked against
the twin's width, depth and storeys so the twin and the packages cannot drift apart silently. Capacities
(keys, stages, cabins) are the twin's PLACEHOLDERS and are labelled as such; alternatives are listed where
the program is unresolved, never chosen.

    python3 docs/master-plan/phase2_designs_v46.py OUTDIR
writes OUTDIR/<package>.obj, OUTDIR/phase2_sheet_<package>.png and docs/master-plan/phase2-designs-v46.json
(bm-phase-designs/1, same family as phase1-designs-v42.json, plus plans, experience and placement).

Fails if: a building differs from its twin envelope by > 3 % in width, depth or storeys; a CUP use is not
named on a Tier 2 package; the temple package contains any building, room or massing; a twin placeholder
capacity (keys) is not met by the plan; any facility_kit check fails (areas, dimensions, doors, approach,
reachability, step-free ground floors); an education anchor names an unknown topic.
Status: concept proposals for internal review. No placement, survey, engineering, entitlement or
owner/founder decision is implied. Professional review required.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(HERE))
from facility_kit import Room, Building, layout, check, to_record, write_obj, sheet, experience, placement, rooms_of

MP = json.loads((HERE / "master-program-v41.json").read_text())
EL = {e["letter"]: e for e in MP["elements"]}
TW = {}
for f in json.loads((ROOT / "structures.geojson").read_text())["features"]:
    p = f["properties"]
    if p.get("scenario") == "phase2" and p.get("type"): TW.setdefault((p["territory"], p["type"]), []).append(p)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "phase2_designs"); OUT.mkdir(parents=True, exist_ok=True)


def G(strips):
    """strips = [(width, [(id, name, kind, depth[, note]), ...]), ...] -> kit strips with area = width x depth"""
    return [(w, [Room(r[0], r[1], round(w * r[3], 2), r[2], r[4] if len(r) > 4 else "") for r in rooms]) for w, rooms in strips]


def corridor_doors(levels, cls="open"):
    """open doors between consecutive corridor pieces on each level (pieces are rooms of kind circulation sharing a wall)"""
    out = []
    for lv in levels:
        cs = [r for _, rooms in lv for r in rooms if r.kind == "circulation"]
        for a, b in zip(cs[:-1], cs[1:]): out.append((a.id, b.id, cls, "none", "corridor"))
    return out


def keyed_strip(prefix, k0, w, front=7.0, corr=2.0, back=7.0, acc=False):
    return (w, [(f"{prefix}K{k0:02d}", f"Guest key {k0}" + (" (accessible)" if acc else ""), "room", front),
                (f"{prefix}C{k0:02d}", "Corridor", "circulation", corr),
                (f"{prefix}K{k0 + 1:02d}", f"Guest key {k0 + 1}" + (" (accessible)" if acc else ""), "room", back)])


TWIN_TYPE = {}  # building id -> (territory, twin type)
def twin(b, terr, typ): TWIN_TYPE[b.id] = (terr, typ); return b

# ============================================================== C  retreat lodge, spa, cabins
g = [(13.5, [("LG-DIN", "Dining room (accessory to the retreat)", "room", 9.0), ("LG-KIT", "Kitchen", "service", 7.0)]),
     (10.5, [("LG-LOB", "Reception and lobby", "room", 9.0), ("LG-LNG", "Lounge and library", "room", 7.0)]),
     (4.5, [("LG-S1", "Stair 1", "stair", 7.0), ("LG-C0", "Corridor", "circulation", 2.0), ("LG-HK", "Housekeeping and linen", "service", 7.0)]),
     keyed_strip("LG-G", 1, 5.0), keyed_strip("LG-G", 3, 5.0), keyed_strip("LG-G", 5, 5.0), keyed_strip("LG-G", 7, 6.0, acc=True),
     (4.5, [("LG-S2", "Stair 2", "stair", 7.0), ("LG-C9", "Corridor and lift lobby", "circulation", 6.5), ("LG-LF", "Lift", "lift", 2.5)])]
u = [keyed_strip("LG-U", 1, 4.5), keyed_strip("LG-U", 3, 4.5), keyed_strip("LG-U", 5, 4.5), keyed_strip("LG-U", 7, 5.25),
     (5.25, [("LG-ULN", "Upper lounge", "room", 7.0), ("LG-UC", "Corridor", "circulation", 2.0), ("LG-UTR", "Terrace room", "room", 7.0)]),
     (4.5, [("LG-US1", "Stair 1", "stair", 7.0), ("LG-UC0", "Corridor", "circulation", 2.0), ("LG-UHK", "Linen", "service", 7.0)]),
     keyed_strip("LG-U", 9, 5.0), keyed_strip("LG-U", 11, 5.0), keyed_strip("LG-U", 13, 5.0), keyed_strip("LG-U", 15, 6.0, acc=True),
     (4.5, [("LG-US2", "Stair 2", "stair", 7.0), ("LG-UC9", "Corridor and lift lobby", "circulation", 6.5), ("LG-ULF", "Lift", "lift", 2.5)])]
gl, ul = G(g), G(u)
key_doors = []
for lv in (gl, ul):
    for _, rooms in lv:
        c = [r for r in rooms if r.kind == "circulation"]
        for r in rooms:
            if r.kind in ("room", "stair", "lift", "service") and c and r.id not in ("LG-DIN", "LG-KIT", "LG-LOB", "LG-LNG"):
                key_doors.append((r.id, c[0].id, "accessible" if "accessible" in r.name or r.kind == "lift" else "standard", "hinged", ""))
lodge = twin(Building("bm-program/c-retreat/lodge", "Retreat lodge", 16.0, [gl, ul],
    [("LG-LOB", "ext:front", "public", "pair", "main entrance from the arrival court"), ("LG-LOB", "LG-DIN", "open", "none", ""), ("LG-LOB", "LG-LNG", "open", "none", ""),
     ("LG-DIN", "LG-KIT", "double", "swing", "servery"), ("LG-KIT", "ext:back", "double", "hinged", "service court"), ("LG-DIN", "ext:left", "double", "sliding", "dining terrace"),
     ("LG-LOB", "LG-C0", "open", "none", ""), ("LG-C9", "ext:right", "accessible", "hinged", "garden and cabin path entrance")] +
    corridor_doors([gl, ul]) + key_doors,
    roof="gable", floor_to_floor=3.4, materials=["clay plaster", "oak", "limestone", "zinc standing seam"], use="retreat with sleeping facilities"), "C", "lodge")
spa = twin(Building("bm-program/c-retreat/spa", "Spa and bathhouse", 20.0, [G([
    (8.0, [("SP-REC", "Spa reception and tea lounge", "room", 8.0), ("SP-CHG", "Changing (private cubicles, all-gender)", "wet", 12.0)]),
    (9.0, [("SP-SAU", "Sauna and steam", "wet", 5.0), ("SP-RLX", "Relaxation room", "room", 6.0), ("SP-BTH", "Bathing hall (warm mineral pool)", "room", 9.0)]),
    (2.0, [("SP-COR", "Treatment corridor", "circulation", 20.0)]),
    (4.5, [(f"SP-T{k}", f"Treatment room {k}", "room", 5.0) for k in range(1, 5)]),
    (8.5, [("SP-STF", "Staff room and office", "room", 8.0), ("SP-PLT", "Pool plant and laundry", "service", 12.0)])])],
    [("SP-REC", "ext:front", "public", "pair", "spa entrance"), ("SP-REC", "SP-CHG", "accessible", "hinged", ""), ("SP-CHG", "SP-BTH", "accessible", "hinged", ""),
     ("SP-BTH", "SP-COR", "accessible", "hinged", ""), ("SP-BTH", "ext:back", "double", "sliding", "bathing garden and mineral pool"),
     ("SP-COR", "ext:front", "accessible", "hinged", "treatment entrance")] + [("SP-COR", f"SP-T{k}", "accessible", "hinged", "") for k in range(1, 5)] +
    [("SP-RLX", "SP-COR", "accessible", "hinged", ""), ("SP-RLX", "SP-BTH", "accessible", "hinged", ""), ("SP-SAU", "SP-RLX", "standard", "glass", "cool-down"),
     ("SP-STF", "ext:front", "accessible", "hinged", "staff"), ("SP-STF", "SP-PLT", "standard", "hinged", ""), ("SP-PLT", "ext:back", "double", "hinged", "service")],
    roof="flat", floor_to_floor=4.2, materials=["limestone", "clay plaster", "oak screens", "planted roof"], use="geothermal / mineral spa with accessory eating establishment"), "C", "spa")
def cabin(bid, name, terr, pos):
    return twin(Building(bid, name, 6.0, [G([(5.4, [(f"{bid[-3:]}-SL", "Sleeping and sitting room", "room", 6.0)]),
                                           (3.6, [(f"{bid[-3:]}-EN", "Entry and wardrobe", "room", 2.4), (f"{bid[-3:]}-BA", "Bathroom (accessible)", "wet", 3.6)])])],
        [(f"{bid[-3:]}-EN", "ext:front", "accessible", "hinged", "path"), (f"{bid[-3:]}-EN", f"{bid[-3:]}-SL", "accessible", "hinged", ""),
         (f"{bid[-3:]}-BA", f"{bid[-3:]}-SL", "accessible", "pocket", ""), (f"{bid[-3:]}-SL", "ext:back", "accessible", "sliding", "deck")],
        roof="gable", floor_to_floor=3.0, materials=["oak", "clay plaster", "zinc", "steel piers"], use="retreat cabin (1 key)", pos=pos,
        porch=[("back", 6.0, 2.4, "deck among the oaks")]), terr, "cabin")
c_cabins = [cabin(f"bm-program/c-retreat/cabin{k + 1:02d}", f"Retreat cabin {k + 1}", "C", (-50 + 20 * (k % 6), 42 + 22 * (k // 6), 0)) for k in range(12)]
lodge.pos = (0.0, 0.0, 0); spa.pos = (52.0, 2.0, 0)

# ============================================================== D  International Healing Center
hall = twin(Building("bm-program/d-healing/kitchen-hall", "Kitchen and gathering hall", 14.0, [G([
    (16.0, [("KH-HAL", "Dining and gathering hall", "room", 14.0)]),
    (10.0, [("KH-WC", "Restrooms (accessible)", "wet", 4.0), ("KH-KIT", "Farm-to-table kitchen", "service", 7.0), ("KH-STO", "Cold and dry store", "cold", 3.0)])])],
    [("KH-HAL", "ext:front", "public", "pair", "main entrance"), ("KH-HAL", "ext:back", "double", "sliding", "garden terrace"), ("KH-HAL", "KH-WC", "accessible", "hinged", ""),
     ("KH-HAL", "KH-KIT", "double", "swing", "servery"), ("KH-KIT", "KH-STO", "standard", "insulated", ""), ("KH-STO", "ext:back", "double", "hinged", "deliveries"),
     ("KH-KIT", "ext:right", "standard", "hinged", "kitchen garden")],
    roof="gable", floor_to_floor=4.0, materials=["clay plaster", "oak", "zinc", "terracotta floor"], use="retreat kitchen and dining (accessory)", pos=(0.0, 0.0, 0)), "D", "kitchen_hall")
def pavilion(bid, name, pos, terr="D"):
    s = bid.split("/")[-1][:3].upper()
    return twin(Building(bid, name, 14.0, [G([
        (5.0, [(f"{s}-ENT", "Entry and reception", "room", 6.0), (f"{s}-WC", "Restroom (accessible)", "wet", 4.0), (f"{s}-STO", "Store", "service", 4.0)]),
        (10.0, [(f"{s}-GRP", "Group practice room", "room", 14.0)]),
        (2.0, [(f"{s}-COR", "Corridor", "circulation", 14.0)]),
        (5.0, [(f"{s}-T1", "Treatment room 1", "room", 14 / 3), (f"{s}-T2", "Treatment room 2", "room", 14 / 3), (f"{s}-T3", "Treatment room 3", "room", 14 / 3)])])],
        [(f"{s}-ENT", "ext:front", "public", "pair", ""), (f"{s}-ENT", f"{s}-GRP", "double", "hinged", ""), (f"{s}-ENT", f"{s}-WC", "accessible", "hinged", ""),
         (f"{s}-STO", "ext:back", "accessible", "hinged", ""), (f"{s}-GRP", f"{s}-COR", "accessible", "hinged", ""), (f"{s}-COR", "ext:front", "accessible", "hinged", "quiet entrance"),
         (f"{s}-GRP", "ext:back", "double", "sliding", "therapeutic garden")] + [(f"{s}-COR", f"{s}-T{k}", "accessible", "hinged", "") for k in (1, 2, 3)],
        roof="gable", floor_to_floor=3.8, materials=["clay plaster", "oak", "zinc", "lime-washed timber ceilings"], use="retreat wellness pavilion (no medical use)", pos=pos), terr, "pavilion")
d_pav = [pavilion(f"bm-program/d-healing/pav{k + 1}", f"Wellness pavilion {k + 1}", (-40 + 40 * k, 34.0, 0)) for k in range(3)]

# ============================================================== E  retreat centre (hollow + ridge settings)
rhall = twin(Building("bm-program/e-retreat/hall", "Retreat hall", 14.0, [G([
    (6.0, [("RH-FOY", "Foyer and shoe room", "room", 5.0), ("RH-WC", "Restrooms (accessible)", "wet", 4.0), ("RH-TEA", "Tea kitchen", "service", 5.0)]),
    (16.0, [("RH-HAL", "Meditation and gathering hall", "room", 14.0)]),
    (6.0, [("RH-LIB", "Quiet library", "room", 7.0), ("RH-MAT", "Mat and cushion store", "service", 7.0)])])],
    [("RH-FOY", "ext:front", "public", "pair", ""), ("RH-FOY", "RH-HAL", "double", "hinged", ""), ("RH-FOY", "RH-WC", "accessible", "hinged", ""),
     ("RH-TEA", "RH-HAL", "standard", "hinged", ""), ("RH-HAL", "ext:back", "double", "sliding", "view terrace"), ("RH-HAL", "RH-LIB", "accessible", "hinged", ""),
     ("RH-HAL", "RH-MAT", "standard", "hinged", "")],
    roof="gable", floor_to_floor=4.4, materials=["rammed earth", "oak", "zinc"], use="retreat (no sleeping in the hall)"), "E", "retreat_hall")
e_cabins = [cabin(f"bm-program/e-retreat/cabin{k + 1:02d}", f"Retreat cabin {k + 1} ({'oak hollow' if k < 3 else 'ridge'})", "E", (-30 + 20 * (k % 3), 30 + 0 * k if k < 3 else 30, 0)) for k in range(6)]
for k, c in enumerate(e_cabins): c.pos = (-30 + 20 * (k % 3), 30.0, 0) if k < 3 else (-30 + 20 * (k % 3), 300.0, 0)  # two settings, far apart

# ============================================================== F  Majestic Studios phase 2 (permanent filming facility)
stage = twin(Building("bm-program/f-majestic/stage-b", "Sound stage B", 32.0, [G([
    (36.0, [("SB-FLR", "Stage floor", "room", 32.0, "acoustic box; LED volume optional")]),
    (8.0, [("SB-DOK", "Scene dock", "service", 12.0), ("SB-LCK", "Sound lock", "circulation", 4.0), ("SB-GRP", "Grip and electric", "service", 8.0), ("SB-CTL", "Stage control", "room", 8.0)])])],
    [("SB-DOK", "ext:right", "vehicle", "roller", "truck access"), ("SB-FLR", "SB-DOK", "vehicle", "elephant door", "scenery"), ("SB-LCK", "ext:right", "accessible", "hinged", "crew entrance"),
     ("SB-LCK", "SB-FLR", "double", "acoustic", ""), ("SB-GRP", "SB-FLR", "double", "hinged", ""), ("SB-CTL", "SB-FLR", "accessible", "acoustic", ""), ("SB-FLR", "ext:left", "double", "acoustic", "egress")],
    roof="flat", floor_to_floor=14.0, eave=14.0, glazing="none", materials=["limestone rainscreen", "dark metal", "acoustic block"], use="permanent filming facility", pos=(0.0, 0.0, 0)), "F", "stage")
sg = [(8.0, [("SS-LOB", "Crew lobby", "room", 6.0), ("SS-C1", "Corridor", "circulation", 2.0), ("SS-WC", "Restrooms and showers", "wet", 6.0)]),
      (4.0, [("SS-ST", "Stair", "stair", 6.0), ("SS-C2", "Corridor and lift lobby", "circulation", 5.5), ("SS-LF", "Lift", "lift", 2.5)]),
      (8.0, [("SS-WAR", "Wardrobe", "room", 6.0), ("SS-C3", "Corridor", "circulation", 2.0), ("SS-HMU", "Hair and makeup", "room", 6.0)]),
      (6.0, [("SS-DR1", "Dressing room 1", "room", 6.0), ("SS-C4", "Corridor", "circulation", 2.0), ("SS-DR2", "Dressing room 2", "room", 6.0)]),
      (8.0, [("SS-PRO", "Production office", "room", 6.0), ("SS-C5", "Corridor", "circulation", 2.0), ("SS-GRN", "Green room", "room", 6.0)])]
su = [(8.0, [("SU-OF1", "Office suite 1", "room", 6.0), ("SU-C1", "Corridor", "circulation", 2.0), ("SU-OF2", "Office suite 2", "room", 6.0)]),
      (4.0, [("SU-ST", "Stair", "stair", 6.0), ("SU-C2", "Corridor and lift lobby", "circulation", 5.5), ("SU-LF", "Lift", "lift", 2.5)]),
      (8.0, [("SU-ED2", "Edit suite 2", "room", 6.0), ("SU-C3", "Corridor", "circulation", 2.0), ("SU-COL", "Colour suite", "room", 6.0)]),
      (6.0, [("SU-MIX", "Sound mix", "room", 6.0), ("SU-C4", "Corridor", "circulation", 2.0), ("SU-MAC", "Machine room", "service", 6.0)]),
      (8.0, [("SU-WRT", "Writers' room", "room", 6.0), ("SU-C5", "Corridor", "circulation", 2.0), ("SU-MTG", "Meeting room", "room", 6.0)])]
sgl, sul = G(sg), G(su)
sup_doors = [("SS-LOB", "ext:front", "public", "pair", "crew entrance"), ("SS-C1", "ext:left", "accessible", "hinged", "stage yard")] + corridor_doors([sgl, sul])
for lv in (sgl, sul):
    for _, rooms in lv:
        c = [r for r in rooms if r.kind == "circulation"][0]
        for r in rooms:
            if r is not c: sup_doors.append((r.id, c.id, "accessible", "hinged", ""))
support = twin(Building("bm-program/f-majestic/support", "Studio support building", 14.0, [sgl, sul], sup_doors, roof="flat", floor_to_floor=3.6,
                        materials=["limestone", "dark metal", "glass"], use="permanent filming facility support", pos=(0.0, -30.0, 0)), "F", "studio_support")

# ============================================================== J  partner campus hall (prototype x4, one design code)
jg = G([(12.0, [("PH-HAL", "Gathering and teaching hall (double height)", "room", 16.0)]),
        (8.0, [("PH-FOY", "Foyer", "room", 7.0), ("PH-C1", "Corridor", "circulation", 2.0), ("PH-WC", "Restrooms", "wet", 7.0)]),
        (4.5, [("PH-ST", "Stair", "stair", 7.0), ("PH-C2", "Corridor and lift lobby", "circulation", 6.5), ("PH-LF", "Lift", "lift", 2.5)]),
        (9.5, [("PH-SM1", "Seminar room 1", "room", 7.0), ("PH-C3", "Corridor", "circulation", 2.0), ("PH-SM2", "Seminar room 2", "room", 7.0)])])
ju = G([(12.0, [("PH-VOID", "Open to the hall below", "void", 16.0)]),
        (8.0, [("PH-LIB", "Reading room", "room", 7.0), ("PH-UC1", "Corridor", "circulation", 2.0), ("PH-OFF", "Partner office", "room", 7.0)]),
        (4.5, [("PH-UST", "Stair", "stair", 7.0), ("PH-UC2", "Corridor and lift lobby", "circulation", 6.5), ("PH-ULF", "Lift", "lift", 2.5)]),
        (9.5, [("PH-ST1", "Studio 1", "room", 7.0), ("PH-UC3", "Corridor", "circulation", 2.0), ("PH-ST2", "Studio 2", "room", 7.0)])])
jd = [("PH-FOY", "ext:front", "public", "pair", ""), ("PH-HAL", "PH-FOY", "double", "hinged", ""), ("PH-HAL", "ext:back", "double", "sliding", "oak terrace"),
      ("PH-HAL", "ext:front", "double", "hinged", "egress")] + corridor_doors([jg, ju])
for lv in (jg, ju):
    for _, rooms in lv:
        cs = [r for r in rooms if r.kind == "circulation"]
        for r in rooms:
            if cs and r not in cs and r.id != "PH-FOY": jd.append((r.id, cs[0].id, "accessible", "hinged", ""))
jd.append(("PH-FOY", "PH-C1", "open", "none", ""))
partner = twin(Building("bm-program/j-partner/hall", "Partner campus hall (prototype)", 16.0, [jg, ju], jd, roof="gable", floor_to_floor=3.6,
                        materials=["clay plaster", "oak", "zinc", "shared J design code"], use="retreat / interpretive-centre type use"), "J", "partner_hall")

# ============================================================== L  visitor centre and commons (interpretive centre)
vis = twin(Building("bm-program/l-arrival/visitor", "Visitor centre and commons", 16.0, [G([
    (8.0, [("VC-WC", "Restrooms (accessible)", "wet", 6.0), ("VC-STF", "Staff and store", "service", 5.0), ("VC-CAF", "Refreshment counter and pantry", "service", 5.0, "scope set by the CUP")]),
    (12.0, [("VC-WEL", "Welcome hall", "room", 16.0)]),
    (12.0, [("VC-GAL", "Exhibition gallery", "room", 10.0), ("VC-LRN", "Learning room", "room", 6.0)])])],
    [("VC-WEL", "ext:front", "public", "pair", "from the plaza"), ("VC-WEL", "ext:back", "double", "hinged", "farm view terrace"), ("VC-WEL", "VC-WC", "accessible", "hinged", ""),
     ("VC-WEL", "VC-CAF", "accessible", "hinged", ""), ("VC-STF", "ext:left", "accessible", "hinged", "service"), ("VC-WEL", "VC-GAL", "open", "none", ""), ("VC-GAL", "VC-LRN", "double", "hinged", ""),
     ("VC-LRN", "ext:right", "double", "hinged", "school-group entrance")],
    roof="gable", floor_to_floor=4.2, materials=["oak", "limestone", "zinc", "glass"], use="interpretive centre", pos=(0.0, 0.0, 0)), "L", "visitor")

# ============================================================== M  ridge chalet (x3, by right; twin phase 2)
chalet = twin(Building("bm-program/m-chalets/chalet", "Ridge chalet (prototype)", 10.0, [
    G([(8.0, [("CH-LIV", "Living and dining", "room", 10.0)]), (6.0, [("CH-KIT", "Kitchen", "room", 4.0), ("CH-BA", "Bathroom (accessible)", "wet", 3.0), ("CH-ST", "Stair", "stair", 3.0)])]),
    G([(8.0, [("CH-PB", "Primary bedroom", "room", 6.0), ("CH-PBA", "Primary bathroom", "wet", 4.0)]), (6.0, [("CH-B2", "Bedroom 2", "room", 4.0), ("CH-LND", "Landing and study", "room", 3.0), ("CH-UST", "Stair", "stair", 3.0)])])],
    [("CH-LIV", "ext:front", "accessible", "hinged", "view terrace side"), ("CH-LIV", "CH-KIT", "open", "none", ""), ("CH-LIV", "CH-BA", "accessible", "pocket", ""),
     ("CH-LIV", "CH-ST", "open", "none", ""), ("CH-KIT", "ext:right", "standard", "hinged", "uphill garden"), ("CH-UST", "CH-LND", "open", "none", ""),
     ("CH-LND", "CH-B2", "standard", "hinged", ""), ("CH-LND", "CH-PB", "standard", "hinged", ""), ("CH-PB", "CH-PBA", "standard", "pocket", "")],
    roof="gable", floor_to_floor=3.2, materials=["stone base (uphill side earth-sheltered)", "dark timber", "dark zinc"], use="single-family dwelling"), "M", "chalet")

# ============================================================== B  earth pod home (x12, by right per lot; twin phase 2)
pod = twin(Building("bm-program/b-pods/pod", "Earth pod home (prototype)", 15.0, [G([
    (6.0, [("PD-LIV", "Living, kitchen and dining", "room", 12.0), ("PD-LAU", "Laundry and mechanical", "service", 3.0)]),
    (4.0, [("PD-ENT", "Entry", "room", 4.5), ("PD-HAL", "Hall", "circulation", 6.5), ("PD-BA", "Bathroom (step-free)", "wet", 4.0)]),
    (5.0, [("PD-B1", "Bedroom 1", "room", 7.5), ("PD-B2", "Bedroom 2", "room", 7.5)])])],
    [("PD-ENT", "ext:front", "accessible", "hinged", "south-facing entry"), ("PD-ENT", "PD-LIV", "open", "none", ""), ("PD-ENT", "PD-HAL", "open", "none", ""),
     ("PD-HAL", "PD-LIV", "open", "none", ""), ("PD-HAL", "PD-B1", "standard", "hinged", ""), ("PD-HAL", "PD-B2", "standard", "hinged", ""), ("PD-HAL", "PD-BA", "accessible", "pocket", ""),
     ("PD-LIV", "PD-LAU", "standard", "hinged", ""), ("PD-LIV", "ext:front", "double", "sliding", "garden"), ("PD-LAU", "ext:left", "standard", "hinged", "service")],
    roof="dome", floor_to_floor=3.2, eave=2.6, ridge=5.2, materials=["rammed earth", "cob", "planted earth roof", "lime plaster"], use="single-family dwelling (earth-sheltered)"), "B", "pod_home")

# ============================================================== N  covered riding arena (public equestrian centre)
arena = twin(Building("bm-program/n-equestrian/arena", "Covered riding arena", 30.0, [G([
    (60.0, [("AR-FLR", "Riding arena (covered)", "room", 30.0)]),
    (4.0, [("AR-VIE", "Viewing gallery", "room", 18.0), ("AR-WC", "Restrooms", "wet", 6.0), ("AR-STO", "Arena store", "service", 6.0)])])],
    [("AR-FLR", "ext:front", "barn", "sliding", "horse entrance", .25), ("AR-FLR", "ext:back", "barn", "sliding", "paddock entrance", .25), ("AR-FLR", "ext:left", "barn", "sliding", "tractor"),
     ("AR-VIE", "ext:right", "public", "pair", "visitors"), ("AR-VIE", "AR-FLR", "open", "none", "rail"), ("AR-VIE", "AR-WC", "accessible", "hinged", ""), ("AR-STO", "AR-FLR", "double", "sliding", "")],
    roof="gable", floor_to_floor=7.0, eave=6.0, ridge=10.5, glazing="clerestory", materials=["glulam", "zinc", "board-and-batten"], use="equestrian centre"), "N", "arena")

# ============================================================== O  pond: boathouse
boat = twin(Building("bm-program/o-water/boathouse", "Swim and boathouse", 9.0, [G([
    (10.0, [("BH-BOT", "Boat and paddle store", "service", 9.0)]),
    (8.0, [("BH-CHG", "Changing (private cubicles)", "wet", 4.5), ("BH-LG", "Lifeguard and first aid", "room", 4.5)])])],
    [("BH-BOT", "ext:back", "barn", "sliding", "to the slipway"), ("BH-BOT", "ext:front", "double", "hinged", ""), ("BH-CHG", "ext:front", "accessible", "hinged", ""),
     ("BH-CHG", "BH-LG", "accessible", "hinged", ""), ("BH-LG", "ext:back", "accessible", "hinged", "swim deck")],
    roof="gable", floor_to_floor=3.4, materials=["oak", "cedar", "zinc"], use="natural park recreation"), "O", "boathouse")

# ============================================================== P  healing gardens: pavilion + greenhouses
gp = twin(Building("bm-program/p-gardens/pavilion", "Garden pavilion", 14.0, [G([
    (14.0, [("GP-ROOM", "Garden room (classes and tea)", "room", 14.0)]),
    (8.0, [("GP-POT", "Potting and tool room", "service", 7.0), ("GP-WC", "Restrooms (accessible)", "wet", 4.0), ("GP-STO", "Store", "service", 3.0)])])],
    [("GP-ROOM", "ext:front", "public", "pair", ""), ("GP-ROOM", "ext:back", "double", "sliding", "gardens"), ("GP-ROOM", "GP-POT", "double", "hinged", ""),
     ("GP-ROOM", "GP-WC", "accessible", "hinged", ""), ("GP-STO", "ext:right", "accessible", "hinged", "")],
    roof="gable", floor_to_floor=3.8, materials=["oak", "clay plaster", "zinc", "glass"], use="botanic garden"), "P", "pavilion")
pgh = [twin(Building(f"bm-program/p-gardens/gh{k + 1}", f"Garden greenhouse {k + 1}", 9.0, [G([(30.0, [(f"PG-{k + 1}", f"Garden greenhouse {k + 1}", "room", 9.0)])])],
                     [(f"PG-{k + 1}", "ext:left", "double", "sliding", ""), (f"PG-{k + 1}", "ext:right", "double", "sliding", "")], roof="vault", floor_to_floor=3.2, eave=2.6, ridge=4.4,
                     glazing="full", materials=["steel", "glass"], use="botanic garden greenhouse", pos=(-20 + 40 * k, 30.0, 0)), "P", "greenhouse") for k in range(2)]

# ============================================================== Q  research shed (x2)
rs = twin(Building("bm-program/q-research/shed", "Research shed (prototype)", 10.0, [G([
    (12.0, [("RS-PRP", "Sample prep and seed room", "room", 10.0)]),
    (8.0, [("RS-TOL", "Tool and equipment store", "service", 6.0), ("RS-WC", "Restroom (accessible)", "wet", 4.0)])])],
    [("RS-PRP", "ext:front", "double", "hinged", ""), ("RS-PRP", "RS-TOL", "double", "hinged", ""), ("RS-PRP", "RS-WC", "accessible", "hinged", ""), ("RS-TOL", "ext:right", "vehicle", "roller", "")],
    roof="gable", floor_to_floor=3.6, materials=["timber frame", "zinc", "polycarbonate clerestory"], use="agricultural research structure (no laboratory occupancy)"), "Q", "research")

# ============================================================== K  microgrid hub
hub = twin(Building("bm-program/k-energy/hub", "Battery and microgrid hub", 10.0, [G([
    (14.0, [("MH-BAT", "Battery room", "service", 10.0, "separated per NFPA 855; to be engineered")]),
    (8.0, [("MH-SWG", "Switchgear and interconnection", "service", 6.0), ("MH-CTL", "Control and monitoring", "room", 4.0)])])],
    [("MH-BAT", "ext:front", "double", "hinged", "outward"), ("MH-BAT", "ext:back", "double", "hinged", "outward"), ("MH-SWG", "ext:front", "double", "hinged", ""),
     ("MH-SWG", "MH-CTL", "accessible", "hinged", ""), ("MH-CTL", "ext:back", "accessible", "hinged", "")],
    roof="flat", floor_to_floor=4.0, glazing="none", materials=["concrete", "corten screen"], use="energy storage facility"), "K", "battery")

# ============================================================== packages
TOP = "docs/land-and-program-framework.md section 9"
def edu(*a): return list(a)
PACKAGES = [
 dict(id="c-retreat", el="C", buildings=[lodge, spa] + c_cabins,
      cup=["Retreat with sleeping facilities (CUP)", "Geothermal / mineral spa with accessory eating establishment (CUP)", "B&B inn (CUP) as an alternative legal form"],
      capacity={"keys_twin_placeholder": 24 + 12, "lodge_keys": 24, "cabin_keys": 12, "guests_at_2_per_key": 72},
      alternatives=[{"id": "C-ALT-1", "label": "twin placeholder (designed here)", "keys": 36, "note": "lodge 24 + 12 cabins; matches structures.geojson phase 2"},
                    {"id": "C-ALT-2", "label": "100-key retreat (V43-F alternative)", "keys": 100, "note": "needs the county's reading of 'retreat' capacity; not designed"},
                    {"id": "C-ALT-3", "label": "300-room concept-board figure", "keys": 300, "note": "a hotel: Tier 3 (GPA, rezone, SOAR vote); not designed"}],
      review=["RV-RESORT-CAPACITY", "RV-WATER", "RV-BENCH-2353"],
      x=dict(arrival=(0, -40), seq=["Utility Rd from SR-150", "oak arrival court", "lodge porte-cochère", "reception", "corridors to keys", "cabin paths among oaks", "spa and bathing garden"],
             landmarks=["lodge gable and long porch", "bathing garden with mineral pool", "cabins on piers between oaks"],
             inter=[("LG-LOB", "check-in", "reception desk"), ("LG-DIN", "dine", "farm-to-table dining from the ranch's own farm"), ("LG-LNG", "read", "library of local natural history"),
                    ("SP-BTH", "bathe", "warm mineral pool"), ("SP-T1", "book", "treatment booking point"), ((52.0, 22.0, 0.0), "bathe", "outdoor mineral pool in the bathing garden")],
             edu=edu(("water-conservation", "SP-PLT", "pool plant", "How the pools are filtered and topped up with as little water as possible"),
                     ("sustainable-construction", "LG-LOB", "clay plaster and oak", "Why the lodge is built of earth, oak and stone"),
                     ("native-ecology", (0.0, 30.0), "oak preservation", "Cabins stand on piers so oak roots are not cut"),
                     ("community-stewardship", (0.0, -30.0), "Dark Sky lighting", "Low, shielded, warm lights keep the night sky dark")),
             story="A low courtyard lodge in coastal oak woodland: clay, oak and stone; nothing taller than the trees.",
             cams=["lodge approach", "reception", "dining", "spa approach", "bathing hall", "changing", "cabin 1 deck"],
             light="paths: knee-height shielded fixtures, 2700 K; no up-lighting of trees",
             place=(12.0, "slab on grade for lodge and spa; cabins on steel piers outside oak root zones", "Utility Rd; fire apparatus road to lodge and spa; cabins within hose-pull distance or sprinklered",
                    ["coastal oak woodland: siting around protected oaks (Tree Protection Ordinance)", "Very High fire hazard severity zone (SRA)", "fire-flow storage (tank) and on-site wastewater required"],
                    "oak canopy kept; bathing garden with native sedge and fern; quiet paths to G"))),
 dict(id="d-healing", el="D", buildings=[hall] + d_pav,
      cup=["Retreat / camp use (CUP): wellness and practice, no medical clinic and no residential care of 7+"],
      capacity={"pavilions": 3, "treatment_rooms": 9, "hall_seats_concept": 120},
      alternatives=[{"id": "D-ALT-1", "label": "International Healing Center as retreat wellness campus (designed here)", "note": "fits the OS use table"},
                    {"id": "D-ALT-2", "label": "licensed medical or residential care facility", "note": "not permitted in OS; would need a rezone; not designed"}],
      review=["RV-WATER"],
      x=dict(arrival=(0, -30), seq=["Lion Canyon Fire Rd", "shade-grove parking", "kitchen hall", "garden walk", "pavilions"], landmarks=["kitchen hall chimney", "shade groves", "therapeutic gardens"],
             inter=[("KH-HAL", "dine", "shared farm-to-table meals"), ("PAV-GRP", "practise", "movement and breath sessions"), ((0.0, 17.0, 0.0), "walk", "sensory garden loop")],
             edu=edu(("regenerative-farming", "KH-KIT", "farm-to-table kitchen", "Food from the ranch's fields to the table"),
                     ("permaculture", (0.0, 17.0), "therapeutic and kitchen gardens", "Sensory and kitchen gardens on former cropland"),
                     ("water-conservation", (-20.0, 17.0), "drip-irrigated beds", "Gardens on drip and roof water")),
             story="Daylight, gardens and quiet: single-storey and step-free throughout.", cams=["kitchen hall approach", "dining hall", "pavilion 1 approach", "group room", "treatment room"],
             light="garden paths unlit after 22:00; shielded 2700 K", place=(8.0, "slab on grade, step-free", "Lion Canyon Fire Rd to fire standard", ["former cropland bench; landslide and fault study prudent"],
                    "therapeutic, sensory and kitchen gardens; shade groves"))),
 dict(id="e-retreat", el="E", buildings=[rhall] + e_cabins,
      cup=["Retreats, camps, campgrounds (CUP)"], capacity={"cabin_keys": 6, "settings": ["oak hollow (030-135)", "ridge sanctuary (030-185)"]},
      alternatives=[{"id": "E-ALT-1", "label": "hall in the hollow, cabins split 3 + 3", "note": "designed here"}, {"id": "E-ALT-2", "label": "hall on the ridge", "note": "visual impact below the ridgeline to test; not designed"}],
      review=["RV-WATER"],
      x=dict(arrival=(0, -30), seq=["fire road", "walk-in only from the parking glade", "foyer and shoe room", "meditation hall", "cabin paths"], landmarks=["hall roof among oaks", "ridge view terrace"],
             inter=[("RH-HAL", "meditate", "silent sitting"), ("RH-LIB", "read", "quiet library")],
             edu=edu(("native-ecology", (0.0, 12.0), "oak glade restoration", "Restoring an oak glade"), ("community-stewardship", (0.0, -12.0), "Dark Sky", "The ridge stays dark at night")),
             story="Silence first: a rammed-earth hall in an oak hollow and three cabins on the ridge.", cams=["hall approach", "meditation hall", "foyer"],
             light="minimal; no light visible from the ridge after 22:00", place=(15.0, "slab on grade (hall); cabins on piers", "fire roads to standard; ridge access via Sulphur Mountain Rd",
                    ["below the ridgeline", "landslide mapping at E (structures.geojson)"], "low chaparral on the ridge; oak glade in the hollow"))),
 dict(id="f-majestic", el="F", buildings=[stage, support],
      cup=["Permanent filming facility (CUP)"], capacity={"stages_phase2_twin": 2, "stages_designed_here": 1, "note": "stage A is the existing Majestic Studios study (models/majestic-studios); this is stage B and support"},
      alternatives=[{"id": "F-ALT-1", "label": "farm-integrated production campus, 2 stages (designed here with the existing study)", "note": "CUP"},
                    {"id": "F-ALT-2", "label": "studio complex, 6 stages and backlot", "note": "Tier 3 (rezone + SOAR); not designed"}],
      review=["RV-STUDIOS-SCALE"],
      x=dict(arrival=(0, -60), seq=["fire road truck access", "crew parking", "support building lobby", "stage yard", "stage B sound lock"], landmarks=["limestone stage box", "dark metal support bar"],
             inter=[("SB-FLR", "film", "stage floor and LED volume set"), ("SS-HMU", "prepare", "hair and makeup"), ("SU-ED2", "edit", "edit suite")],
             edu=edu(("creative-production", "SB-FLR", "LED volume", "How an LED volume lights and backs a scene"), ("creative-production", "SB-LCK", "sound lock", "Why a stage needs a sound lock"),
                     ("creative-production", "SU-MIX", "sound mix", "Mixing dialogue, music and effects")),
             story="Same language as the existing Majestic study: limestone and dark metal, screened from SR-150.", cams=["stage yard", "stage floor", "support lobby", "hair and makeup"],
             light="stage yard: shielded, motion-controlled, 3000 K", place=(5.0, "slab on grade; stage floor level +/- 3 mm", "truck access 1.4 km from Hwy 150 on the fire road",
                    ["Cultural Heritage Site of Merit point on 055: keep clear (location protected, not published)", "screened from the scenic highway"], "forecourt planters, cropland edge kept productive"))),
 dict(id="g-temple-process", el="G", buildings=[], cup=["Interpretive centre (CUP)", "temple: accessory to a retreat CUP or a private structure (framework)"],
      capacity={"note": "none set; questions only"}, alternatives=[], review=["RV-TEMPLE-USE"],
      process={"status": "process only: NO form, plan, massing, materials, orientation or name is proposed",
               "twin_placeholder": "structures.geojson 'Ceremonial dome (concept)' 28 x 28 m is a volume reservation in the twin, not a design; recommend it is not rendered as architecture",
               "steps": ["owner decision to start consultation", "AB 52 / tribal consultation with Barbareño/Ventureño Chumash representatives from the first sketch",
                         "cultural resources study under confidentiality (locations never published in this public repository)",
                         "program, capacity, access and protocol questions answered by the consulting tribe(s)", "only then: a design brief, authored or co-authored as agreed"],
               "site_logic_known": ["14.6-ac bench, active well, 87 m from the Utility Rd (framework)", "reached on foot from estates, resort and pods"],
               "open_questions": ["is a built temple wanted at all, or a landscape", "who may enter and when", "visitor numbers and parking (if any)", "naming"]},
      x=None),
 dict(id="j-partner", el="J", buildings=[partner], cup=["Retreat / interpretive-centre type uses (CUP); schools and colleges not permitted in OS"],
      capacity={"halls": 4, "designed": "one prototype + shared design code"}, alternatives=[{"id": "J-ALT-1", "label": "one hall per partner site (4)", "note": "twin"}],
      review=["RV-HQ"],
      code={"roofs": "gable 35-40 deg in zinc", "walls": "clay plaster or rammed earth", "height": "2 storeys max, ridge <= 10 m", "parking": "under existing oaks, permeable",
            "lighting": "Dark Sky", "oak rule": "no building within the drip line of a protected oak"},
      x=dict(arrival=(0, -30), seq=["fire road", "oak parking", "foyer", "hall", "seminar rooms"], landmarks=["double-height hall gable"],
             inter=[("PH-HAL", "gather", "partner gatherings and talks"), ("PH-LIB", "read", "partner library")],
             edu=edu(("community-stewardship", "PH-FOY", "partner programmes", "What each partner organisation does on the land")),
             story="Four halls, one family resemblance.", cams=["hall approach", "gathering hall", "seminar room"], light="shielded 3000 K",
             place=(10.0, "slab on grade", "fire roads", ["open grassland kept on 350-125"], "oak edges"))),
 dict(id="l-arrival", el="L", buildings=[vis], cup=["Interpretive centre (CUP)"], capacity={"note": "visitor numbers set by the CUP"},
      alternatives=[{"id": "L-ALT-1", "label": "visitor centre + plaza (designed here)", "note": "CUP"}, {"id": "L-ALT-2", "label": "commercial village with shops and dining", "note": "Tier 3; not designed"}],
      review=["RV-P1-VISITOR-CENTRE"], landscape_extra=[{"name": "Village plaza", "w_m": 40, "d_m": 28, "note": "twin phase-2 plaza; paving, shade trees, seating; not a building"}],
      x=dict(arrival=(0, -40), seq=["SR-150", "valley-oak allée", "plaza", "welcome hall", "gallery", "farm view terrace"], landmarks=["plaza shade trees", "welcome hall porch"],
             inter=[("VC-WEL", "orient", "ranch model and map of the whole Black Mountain vision"), ("VC-GAL", "explore", "exhibits"), ("VC-LRN", "learn", "group workshops")],
             edu=edu(("native-ecology", "VC-GAL", "exhibition", "The ranch's habitats"), ("water-conservation", "VC-GAL", "water exhibit", "Where the ranch's water comes from and how it is saved"),
                     ("renewable-energy", "VC-GAL", "energy exhibit", "How the ranch is powered"), ("regenerative-farming", "VC-WEL", "farm view terrace", "The market farm next door")),
             story="The front door of the ranch: oak, stone and a view of working fields.", cams=["plaza approach", "welcome hall", "gallery"], light="plaza: shielded 3000 K, off after closing",
             place=(5.0, "slab on grade", "SR-150 frontage; Caltrans encroachment", ["OS-20 lots", "scenic highway"], "valley-oak allée, bioswale parking"))),
 dict(id="m-chalets", el="M", buildings=[chalet], cup=[], tier_note="1 dwelling per lot: ZC (by right); placed in phase 2 by the twin (RV-PHASE-B-M)",
      capacity={"chalets": 3}, alternatives=[], review=["RV-PHASE-B-M"],
      x=dict(arrival=(0, -25), seq=["Sulphur Mountain Rd", "uphill parking", "entry at living level", "view terrace"], landmarks=["dark roof below the ridgeline"],
             inter=[("CH-LIV", "look", "long view south")], edu=edu(("community-stewardship", (0.0, -8.0), "defensible space", "Ridge homes and fire: the three zones")),
             story="Low, dark and dug in on the uphill side.", cams=["approach", "living"], light="Dark Sky: no exterior light visible from below",
             place=(25.0, "uphill side earth-sheltered; stepped foundation", "Sulphur Mountain Rd", ["ridgeline / scenic standards", "Dark Sky", "only 0.4-1.4 ac gentle ground per lot"], "ridge chaparral; strict defensible space"))),
 dict(id="b-pods", el="B", buildings=[pod], cup=[], tier_note="per lot by right: dwelling + ADU + JADU + up to 4 caretaker units (ZC); only the dwelling prototype is designed",
      capacity={"pods": 12, "units_per_pod_max": 7}, alternatives=[], review=["RV-PHASE-B-M"],
      x=dict(arrival=(0, -25), seq=["fire road", "pod lane", "shared garden", "entry"], landmarks=["planted dome roofs"],
             inter=[("PD-LIV", "live", "south-facing living room")], edu=edu(("sustainable-construction", "PD-LIV", "rammed earth and cob", "Earth walls and a planted roof"),
                                                                          ("water-conservation", (0.0, -12.0), "contour swale", "Swales that hold rain on the slope")),
             story="Earth-sheltered pods on small benches; the rest of each lot stays wild.", cams=["pod approach", "living"], light="2700 K shielded",
             place=(15.0, "earth-sheltered on the uphill side", "Lion Canyon side fire roads", ["landslide mapping at B (structures.geojson)", "idle oil well on 350-075 (CalGEM)"], "contour swales, chaparral beyond the ring"))),
 dict(id="n-equestrian", el="N", buildings=[arena], cup=["Equestrian centre (CUP)"], capacity={"note": "public use and events set by the CUP"},
      alternatives=[{"id": "N-ALT-1", "label": "covered arena (twin, designed here)", "note": "CUP"}, {"id": "N-ALT-2", "label": "open-air private arena only (Phase 1)", "note": "exempt; see phase 1"}],
      review=[], x=dict(arrival=(0, -40), seq=["Sulphur Mountain Rd", "trailer parking", "viewing gallery"], landmarks=["arena roof"],
             inter=[("AR-FLR", "ride", "arena"), ("AR-VIE", "watch", "viewing gallery")], edu=edu(("community-stewardship", "AR-VIE", "manure composting", "Stable waste to compost for the farm")),
             story="Working-ranch vernacular at a bigger scale.", cams=["arena approach", "arena interior"], light="arena: shielded, off by 21:00",
             place=(5.0, "slab and arena footing", "Sulphur Mountain Rd", ["landslide mapping at N"], "paddocks, pond"))),
 dict(id="o-water", el="O", buildings=[boat], cup=[], tier_note="natural park: ZC; pond enlargement: grading permit + CDFW / Army Corps if it touches a stream",
      capacity={"pond_existing_ac": 3.1}, alternatives=[{"id": "O-ALT-1", "label": "restore only", "note": ""}, {"id": "O-ALT-2", "label": "restore and modestly enlarge", "note": "permits above"}],
      review=["RV-LIVING-WATER-ID"], landscape_extra=[{"name": "Swim deck", "note": "timber deck on piles at the boathouse"}, {"name": "Event lawn", "note": "outdoor events beyond Sec. 8107-46.3 need a CUP"}],
      x=dict(arrival=(0, -30), seq=["fire road", "shade grove", "boathouse", "swim deck"], landmarks=["boathouse on the pond", "littoral planting"],
             inter=[("BH-CHG", "change", "changing"), ((0.0, 8.0, 0.0), "swim", "natural swimming from the deck")],
             edu=edu(("water-conservation", (0.0, 8.0), "littoral planting", "Plants at the pond edge clean the water"), ("native-ecology", (10.0, 10.0), "regeneration zone", "A no-swim zone for wildlife")),
             story="A restored pond, not a new lake.", cams=["boathouse approach", "swim deck"], light="unlit at night",
             place=(10.0, "piers near the water", "fire road", ["no work in a stream without CDFW / Army Corps", "Living Water identity mapping not approved (RV-LIVING-WATER-ID)"], "littoral planting, shade groves"))),
 dict(id="p-gardens", el="P", buildings=[gp] + pgh, cup=["Botanic garden / arboretum (CUP)"], capacity={}, alternatives=[], review=[],
      x=dict(arrival=(0, -30), seq=["Black Canyon Fire Rd", "garden gate", "pavilion", "boardwalk"], landmarks=["boardwalk above the floodplain"],
             inter=[("GP-ROOM", "learn", "garden classes"), ("GP-POT", "pot", "potting bench")],
             edu=edu(("native-ecology", (0.0, 50.0), "boardwalk", "Riparian restoration along Lion Canyon creek"), ("permaculture", "GP-POT", "propagation", "Growing natives for restoration")),
             story="Gardens that heal land and people.", cams=["pavilion approach", "garden room"], light="unlit after dusk",
             place=(10.0, "slab on grade above the floodplain", "Black Canyon Fire Rd", ["CDFW streambed agreement for riparian work", "FEMA floodplain"], "riparian restoration"))),
 dict(id="q-research", el="Q", buildings=[rs], cup=[], tier_note="agricultural uses: Exempt/ZC; laboratories/offices not permitted in OS", capacity={"sheds": 2}, alternatives=[], review=[],
      x=dict(arrival=(0, -20), seq=["fire road", "plots", "shed"], landmarks=["plot grid"], inter=[("RS-PRP", "sample", "soil and seed samples")],
             edu=edu(("regenerative-farming", "RS-PRP", "soil samples", "Measuring soil carbon and water holding"), ("permaculture", (0.0, -12.0), "agroforestry plots", "Trees and crops together")),
             story="Light structures among demonstration plots.", cams=["shed approach"], light="none", place=(15.0, "slab", "fire road", ["steep lots: small benches only"], "demonstration plots"))),
 dict(id="k-energy-hub", el="K", buildings=[hub], cup=["Renewable energy production and energy storage facility (CUP)"], capacity={"note": "size to an interconnection study"}, alternatives=[],
      review=["RV-P1-ENERGY-HUB", "RV-DATA"], x=dict(arrival=(0, -20), seq=["service road", "apron", "control room"], landmarks=["screen planting"],
             inter=[("MH-CTL", "monitor", "ranch energy dashboard")], edu=edu(("renewable-energy", "MH-CTL", "microgrid control", "How the ranch balances solar, batteries and the grid")),
             story="Utilitarian, screened, readable.", cams=["hub approach"], light="security light only", place=(10.0, "slab with containment", "service road", ["SCE 66 kV line clearances", "NFPA 855 separations"], "fire-safe apron"))),
]

# ranch-level items that are not buildings here
NON_BUILDING = {
 "lemuria-headquarters": {"status": "unallocated (RV-HQ); owner decision D6", "alternatives": [
     {"id": "HQ-ALT-1", "label": "administration accessory to the retreat CUP, in the L visitor centre (staff and store room expanded)", "note": "offices alone are not an OS use"},
     {"id": "HQ-ALT-2", "label": "within one J partner hall as the Lemuria partner", "note": "retreat / interpretive framing"},
     {"id": "HQ-ALT-3", "label": "off-ranch office", "note": "no entitlement needed on the ranch"}], "chosen": None},
 "restaurants-and-gathering": {"status": "no commercial restaurant in Tiers 1-2", "where_designed": [
     "c-retreat lodge dining room (accessory to the retreat CUP)", "c-retreat spa: 'accessory eating establishment' under the spa CUP", "d-healing kitchen and gathering hall",
     "l-arrival refreshment counter (scope set by the interpretive-centre CUP)", "e-retreat and j-partner halls (gathering)"],
     "tier3": "a public restaurant or commercial village dining is Tier 3 (GPA, rezone, SOAR vote)"},
 "living-water-systems": {"status": "ranch-wide infrastructure programme, not a building; the synthetic Living Water pavilion stays a separate study (RV-LIVING-WATER-ID, D5)",
     "components": ["wells (13; 10 active) and pump houses", "fire-flow and domestic storage tanks per cluster (twin places them in C, F)", "on-site wastewater per cluster (no sewer district)",
                    "rainwater harvest at every roof", "bioswales and stormwater detention", "pond restoration (O)"],
     "open": ["RV-WATER: supply beyond the Upper Ojai basin unproven; Casitas MWD allocation-limited; demand factors are placeholders"]},
 "agrivoltaics": {"status": "H phase-2 solar arrays (5, twin) are arrays not buildings; agricultural co-use; scale under the K CUP / interconnection study"},
}

errors, out = [], []
for P in PACKAGES:
    recs = []
    for b in P["buildings"]:
        layout(b); rep, e = check(b); errors += e
        terr, typ = TWIN_TYPE[b.id]; t = TW[(terr, typ)][0]
        dev = {"W": round(b.W / t["width_m"] - 1, 3), "D": round(b.depth / t["depth_m"] - 1, 3), "storeys": len(b.levels) - t["storeys"]}
        if abs(dev["W"]) > .03 or abs(dev["D"]) > .03 or dev["storeys"]: errors.append(f"{b.id}: twin envelope {t['width_m']}x{t['depth_m']}x{t['storeys']} vs {b.W:.2f}x{b.depth}x{len(b.levels)}")
        r = to_record(b, rep); r["twin_envelope"] = {"type": typ, "w_m": t["width_m"], "d_m": t["depth_m"], "storeys": t["storeys"], "count_in_twin": len(TW[(terr, typ)]), "deviation": dev}
        recs.append(r)
    if P["el"] not in ("B", "M", "O", "Q") and not P["cup"]: errors.append(f"{P['id']}: Tier 2 package without a named CUP use")
    if P["id"] == "g-temple-process" and P["buildings"]: errors.append("temple package must not contain buildings")
    if P["id"] == "c-retreat":
        keys = sum(1 for b in P["buildings"] for r in rooms_of(b).values() if r.name.startswith("Guest key")) + len(c_cabins)
        twin_keys = sum(p["keys"] for k, v in TW.items() if k[0] == "C" for p in v)
        P["capacity"]["keys_planned"] = keys
        if keys != twin_keys: errors.append(f"c-retreat keys {keys} vs twin {twin_keys}")
    e = EL[P["el"]]
    rec = {"id": f"bm-program/{P['id']}", "element": P["el"], "element_name": e["name"], "phase": 2, "permit_path_framework": e["permit_path"],
           "cup_uses_named": P["cup"], "tier_note": P.get("tier_note"), "capacity": P["capacity"], "alternatives": P["alternatives"], "review_items": P["review"],
           "architecture_brief_v41": e["architecture"]["language"], "buildings": recs,
           "enclosed_m2": round(sum(sum(l) for r in recs for l in [r["checks"]["schedule_m2_by_level"]]), 1),
           "twin_phase2_conceptual_floor_area_m2": (e.get("phases_from_twin") or {}).get("2", {}).get("conceptual_floor_area_m2")}
    # reconciliation with the twin: prototypes x their twin count, twin types with no building here, voids
    inst = {}
    for b in P["buildings"]:
        terr, typ = TWIN_TYPE[b.id]; inst.setdefault((terr, typ), []).append(b)
    planned = 0.0; lines = []
    for (terr, typ), bs in inst.items():
        n_twin = len(TW[(terr, typ)]); per = sum(sum(l) for l in [[sum(r.area for r in lv["rooms"] if r.kind != "void") for lv in b.levels] for b in bs[:1]])
        n_here = len(bs); mult = n_twin if n_here == 1 else n_here
        if P["id"] == "f-majestic" and typ == "stage": mult = 1   # stage A = existing Majestic study, not repeated here
        planned += per * mult; lines.append({"type": typ, "per_building_m2": round(per, 1), "count": mult, "twin_count": n_twin})
    twin_ca = (e.get("phases_from_twin") or {}).get("2", {}).get("conceptual_floor_area_m2") or 0
    nb = [{"type": k[1], "count": len(v), "twin_m2": round(sum(p["width_m"] * p["depth_m"] * p["storeys"] for p in v), 1)} for k, v in TW.items() if k[0] == P["el"] and k not in inst]
    voids = round(sum(r.area for b in P["buildings"] for r in rooms_of(b).values() if r.kind == "void") * (len(TW[TWIN_TYPE[P["buildings"][0].id]]) if P["buildings"] and P["el"] == "J" else 1), 1)
    rec["reconciliation_with_twin"] = {"planned_enclosed_m2_with_counts": round(planned, 1), "by_type": lines, "twin_types_not_buildings_here": nb, "voids_m2": voids,
        "twin_conceptual_m2": twin_ca, "residual_m2": round(twin_ca - planned - sum(x["twin_m2"] for x in nb) - voids, 1),
        "note": "twin conceptual area = w x d x storeys of its placeholders" + ("; residual = twin stage A (44 x 32 m placeholder), which is the existing Majestic Studios study (1,271.99 m2 enclosed, models/majestic-studios) and is not repeated here" if P["id"] == "f-majestic" else "")}
    for k in ("process", "code", "landscape_extra"):
        if k in P: rec[k] = P[k]
    if P["x"]:
        x = P["x"]
        rec["experience"], ee = experience(P["buildings"], x["arrival"], x["seq"], x["landmarks"], x["inter"], x["edu"], x["story"], x["cams"], x["light"]); errors += ee
        rec["placement"] = placement(P["buildings"], *x["place"])
        write_obj(OUT / f"{P['id']}.obj", P["buildings"], f"{P['id']} V46-A phase-2 concept massing")
        uniq = {}; [uniq.setdefault(b.name.split(" (")[0].rstrip("0123456789 "), b) for b in P["buildings"]]
        sheet(OUT / f"phase2_sheet_{P['id']}.png", f"{e['name']} — V46-A concept plans (types shown once; not approved, not placed)", list(uniq.values()))
    out.append(rec)

doc = {"schema": "bm-phase-designs/1", "revision": "V46-A", "phase": 2, "task": "A4",
       "status": "concept proposals for internal review; envelopes follow the twin's phase-2 placeholders; not placed, engineered or entitled",
       "sources": ["docs/master-plan/master-program-v41.json", "docs/land-and-program-framework.md", "structures.geojson (scenario phase2)", "docs/master-plan/education-topics-v46.json"],
       "rules": ["no capacity, parcel placement, cultural facility or entitlement is approved here", "alternatives are listed, never chosen",
                 "temple: process only, pending tribal consultation", "architectural ids only; no game-residence crosswalk"],
       "packages": out, "ranch_level": NON_BUILDING}
if errors:
    print("\n".join(errors)); sys.exit(1)
(HERE / "phase2-designs-v46.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
for r in out:
    rc = r.get("reconciliation_with_twin", {})
    print(f"{r['id']:<30} {len(r['buildings']):>3} bldg  planned {rc.get('planned_enclosed_m2_with_counts', 0):>8} m2  twin {r['twin_phase2_conceptual_floor_area_m2']}  non-bldg {sum(x['twin_m2'] for x in rc.get('twin_types_not_buildings_here', []))}  void {rc.get('voids_m2')}  residual {rc.get('residual_m2')}")
