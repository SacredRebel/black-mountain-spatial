"""V42-A: Phase 1 (Tier 1, ministerial) non-residential and support building packages.

The ten founding estates are in models/estate-grammar. This file covers what Phase 1 also needs:
the arrival farm stand and trailhead (L), the market farm (H), farmworker housing (I), private
horse keeping (N), accessory solar and storage (K) and trails and meditation stations (R).
Every permit threshold quoted is taken from docs/land-and-program-framework.md and is CHECKED
here; anything the framework puts in Tier 2 is moved out of Phase 1 and listed as a review item.

    python3 docs/master-plan/phase1_designs_v42.py   ->  docs/master-plan/phase1-designs-v42.json
Status: concept proposals for internal review. No parcel placement inside a territory, no survey,
no engineering, no entitlement. Thresholds and code objectives need professional validation.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SF = 0.09290304
LIMITS = {"small_ag_sales_m2": 400 * SF, "ag_structure_m2": 20000 * SF, "food_processing_m2": 20000 * SF, "winery_m2": 2000 * SF, "farmworker_units_per_lot": 4}
FW = "docs/land-and-program-framework.md"

def B(id, element, name, kind, permit, rooms, structure, materials, landscape, notes=(), cams=(), stories=1, ceiling=3.0, limit=None, units=None):
    area = round(sum(r[1] for r in rooms), 1)
    return dict(id=f"bm-program/{id}", element=element, name=name, kind=kind, permit_path=permit, phase=1, stories=stories,
                rooms=[{"name": n, "area_m2": a, "note": t} for n, a, t in rooms], enclosed_or_covered_m2=area, ceiling_m=ceiling,
                structure=structure, materials=materials, landscape=landscape, notes=list(notes),
                pipeline={"collections": ["Architecture", "Interiors", "Landscape", "Blocking geometry"], "cameras": list(cams)},
                limit=limit, units=units)

ITEMS = [
 B("l-farm-stand", "L", "Arrival farm stand", "small agricultural sales", "ZC (small ag sales facility <= 400 sf)",
   [("Sales room with produce tables", 26.0, "north-lit, open on the arrival side"), ("Cold display and store", 7.0, "walk-in cooler"), ("Covered porch (not enclosed)", 0.0, "3 m deep oak porch, 24 m2 covered, not counted")],
   "timber frame on a stone plinth; Class A metal roof", ["oak", "limestone", "zinc", "glass"],
   "valley-oak allée from SR-150, bioswale parking for 20, native meadow, Dark Sky lighting",
   notes=["enclosed area kept under the 400 sf ZC threshold; anything larger is a CUP (Tier 2)"], cams=["approach from SR-150", "porch at market time"],
   limit=("small_ag_sales_m2", "enclosed")),
 B("l-trailhead", "L", "Arrival trailhead and restroom", "trailhead", "ZC (natural park / trails) — restroom and septic subject to county EH",
   [("Restroom (2 accessible stalls)", 14.0, "on-site wastewater"), ("Shade shelter (open)", 0.0, "36 m2 open shelter, not enclosed")],
   "rammed-earth restroom, steel-and-oak shade roof", ["rammed-earth", "oak", "corten"], "trail map wall, bike racks, water station, oak shade",
   cams=["trailhead at morning"]),
 B("h-market-barn", "H", "Market farm barn", "agricultural structure", "ZC (ag structure <= 20,000 sf)",
   [("Equipment bay", 320.0, "3 drive-through bays"), ("Workshop", 80.0, ""), ("Seed and dry store", 60.0, ""), ("Farm office and crew room", 45.0, "accessory to the farm"), ("Restrooms and showers", 25.0, "crew")],
   "glulam timber frame, 18 m clear span, Class A standing-seam roof with PV", ["oak", "zinc", "corten", "glass"],
   "hedgerows of natives for pollinators, windbreak of toyon and coffeeberry, gravel yard", cams=["barn and fields from the highway", "equipment bay interior"],
   limit=("ag_structure_m2", "each")),
 B("h-packing", "H", "Packing and processing shed", "food processing", "ZC (processing of locally grown food <= 20,000 sf)",
   [("Wash and pack line", 180.0, "food-safe finishes, floor drains"), ("Cold rooms (3)", 60.0, ""), ("Dispatch dock", 40.0, "covered loading")],
   "insulated steel frame clad in board-and-batten; north clerestory", ["cedar", "zinc", "glass"], "loading apron, rainwater to cistern",
   limit=("food_processing_m2", "each")),
 B("h-greenhouses", "H", "Three production greenhouses", "agricultural structure", "ZC (ag structures <= 20,000 sf)",
   [("Greenhouse 1 (propagation)", 300.0, "ventilated, shade cloth"), ("Greenhouse 2 (production)", 300.0, ""), ("Greenhouse 3 (production)", 300.0, "")],
   "galvanised steel hoops with polycarbonate (Class A covering to confirm with VCFD)", ["glass", "zinc"], "drip-irrigated beds, compost yard",
   limit=("ag_structure_m2", "each")),
 B("i-farmworker-homes", "I", "Farmworker homes (4) around a courtyard", "farmworker dwellings", "ZC (up to 4 farmworker units per lot, bona-fide agriculture)",
   [("Home 1 (2 bed)", 88.0, "step-free"), ("Home 2 (2 bed)", 88.0, ""), ("Home 3 (3 bed)", 104.0, ""), ("Home 4 (3 bed)", 104.0, ""), ("Shared laundry and gathering room", 40.0, "")],
   "single-storey clay-plaster over timber frame; deep porches; Class A metal roofs", ["clay-plaster", "oak", "zinc", "terracotta"],
   "shared courtyard garden and shade tree; set back from the Lion Canyon creek strip (FEMA Zone A, steelhead habitat)", units=4,
   notes=["dignified, permanent housing at the same material standard as the estates", "a 5th unit or a complex needs a PD permit"], cams=["courtyard at evening"]),
 B("n-private-stable", "N", "Private stable and hay barn", "animal keeping", "Exempt (horses per Art. 7 limits); public equestrian centre = CUP (Tier 2)",
   [("Stable (8 stalls 3.6 x 3.6 m, aisle 3.6 m)", 230.0, ""), ("Tack and feed room", 30.0, ""), ("Hay barn (open sides)", 0.0, "150 m2 covered, non-enclosed; hay stored away from the stable for fire"), ("Wash rack (covered)", 0.0, "")],
   "timber frame, board-and-batten, Class A roof; hay barn separated >= 15 m from the stable", ["oak", "cedar", "zinc"],
   "paddocks on the 14-ac grassland, 0.8-ac pond restored, round pen, trail hub; arena 40 x 60 m open-air (private)",
   notes=["horse numbers per Art. 7 limits; check animal-unit count per lot"], cams=["stable aisle", "paddocks to the pond"]),
 B("k-accessory-energy", "K", "Accessory solar and storage, per cluster", "accessory energy", "Exempt / ZC (accessory solar + backup batteries)",
   [("Battery and inverter enclosure", 18.0, "per cluster, non-combustible, 3 m from buildings"), ("Ground-mounted array (open)", 0.0, "where roofs are insufficient")],
   "steel-and-concrete enclosure, louvred; arrays on low racks", ["corten", "zinc"], "gravel apron, wildlife-permeable fencing",
   notes=["the interconnection / microgrid hub on 350-055 is 'renewable energy production and storage facility' = CUP (Tier 2); moved out of Phase 1"]),
 B("r-trails-and-stations", "R", "Trails, trailheads and five meditation stations", "natural park", "ZC (natural park / trails); fire vegetation management Exempt",
   [("Meditation station shelters (5 x 9 m2, open)", 0.0, "stone bench, oak roof, no walls"), ("Ridge trailhead kiosk", 0.0, "")],
   "dry-stone seats and oak shade roofs on minimal footings", ["limestone", "oak"], "trail corridors avoid wetlands and steelhead habitat; Dark Sky",
   cams=["station at sunrise", "trail through oak woodland"]),
]

errors, review = [], []
for it in ITEMS:
    if it["limit"]:
        key, mode = it["limit"]; lim = LIMITS[key]
        areas = [r["area_m2"] for r in it["rooms"]] if (mode == "each" and "greenhouse" in it["id"]) else [it["enclosed_or_covered_m2"]]
        for a in areas:
            if a > lim: errors.append(f"{it['id']}: {a} m2 exceeds {key} {lim:.1f} m2")
        it["threshold_check"] = {"limit": key, "limit_m2": round(lim, 1), "checked_m2": areas, "ok": all(a <= lim for a in areas), "source": FW}
    if it["units"] and it["units"] > LIMITS["farmworker_units_per_lot"]: errors.append(f"{it['id']}: more than 4 farmworker units")
_h = sum(i["enclosed_or_covered_m2"] for i in ITEMS if i["element"] == "H")
review = [
 {"id": "RV-P1-AG-AGGREGATE", "detail": "The framework states 'ag structures up to 20,000 sq ft' without saying per structure or per lot. The H barn, packing shed and greenhouses total %.0f m2 (%.0f sf), %s 20,000 sf, so this program %s under either reading. Confirm the reading with the county." % (
     _h, _h / SF, "under" if _h / SF <= 20000 else "over", "fits" if _h / SF <= 20000 else "does not fit")},
 {"id": "RV-P1-VISITOR-CENTRE", "detail": "The arrival 'visitor centre' in the framework narrative has no Tier 1 path (an interpretive centre is a CUP). Phase 1 arrival is farm stand + trailhead only."},
 {"id": "RV-P1-ENERGY-HUB", "detail": "structures.geojson places K in phase 1; only accessory solar and batteries are Tier 1. The microgrid hub is Tier 2 (CUP)."},
 {"id": "RV-P1-FARMWORKER-LOT", "detail": "Farmworker units need a bona-fide agricultural operation on the same lot (030-235 for I). Confirm the farm operation is on that lot, not only on 030-065."},
]
doc = {"schema": "bm-phase-designs/1", "revision": "V42-A", "phase": 1, "status": "concept proposals; not placed, engineered or entitled",
       "limits_m2": {k: round(v, 1) for k, v in LIMITS.items()}, "items": ITEMS, "review_items": review,
       "excluded_from_phase_1": ["visitor centre (CUP)", "equestrian centre open to the public (CUP)", "microgrid / storage facility (CUP)", "farm events and tastings (CUP)"]}
if errors: print("\n".join(errors)); sys.exit(1)
(HERE / "phase1-designs-v42.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(len(ITEMS), "phase-1 packages;", "; ".join(f"{i['id'].split('/')[1]} {i['enclosed_or_covered_m2']} m2" for i in ITEMS))
print(review[0]["detail"])
