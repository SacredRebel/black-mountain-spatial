"""V41-A: Black Mountain complete architectural program, derived from the pack's own sources.

Reads docs/program.json (allocation v0.1), parcels.csv, structures.geojson and scenarios.json
(the twin's conceptual phases), adds the architectural brief for every program element, and
writes master-program-v41.json. Every figure that comes from a source file is computed here;
every design statement is labelled as a proposal. Discrepancies between sources are detected,
not resolved, and are emitted as review items.

    python3 docs/master-plan/build_master_program.py      # writes docs/master-plan/master-program-v41.json
"""
import csv, json, math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
program = json.loads((ROOT / "docs/program.json").read_text())
parcels = {r["APN10"]: r for r in csv.DictReader(open(ROOT / "parcels.csv"))}
structures = json.loads((ROOT / "structures.geojson").read_text())["features"]
scenarios = json.loads((ROOT / "scenarios.json").read_text())
sites = {f["properties"]["letter"]: f["properties"] for f in json.loads((ROOT / "sites.geojson").read_text())["features"]}

PHASE = {"phase1": 1, "phase2": 2, "phase3": 3}
built = defaultdict(lambda: defaultdict(lambda: {"count": 0, "footprint_m2": 0.0, "floor_area_m2": 0.0, "types": Counter()}))
for f in structures:
    p = f["properties"]; t = p.get("territory"); ph = PHASE.get(p.get("scenario"))
    if not t or not ph or p.get("type") in (None, "drive"):
        continue
    w, d, n = p.get("width_m") or 0, p.get("depth_m") or 0, p.get("storeys") or 0
    b = built[t][ph]; b["count"] += 1; b["types"][p["type"]] += 1
    b["footprint_m2"] += w * d; b["floor_area_m2"] += w * d * n

# ---- architectural brief per allocation letter (proposal; for internal review) -------------
BRIEF = {
 "A": dict(slug="founders-estates", language="Ten individually designed founding residences, each a distinct organic / adobe-inspired family (see models/estate-grammar/estate_designs_v41.json); low, earth-coloured, set into benches below the skyline, oak woodland preserved around every pad.",
           buildings=["ten founding residences (Oak Sanctuary + nine families)", "ADU / JADU per legal lot", "shared estate gatehouse and fire-water tank"],
           landscape="oak woodland retained; 100 ft defensible space rings (Zone 0 non-combustible, Zone 1 lean-clean-green, Zone 2 reduced fuel) per pad; native meadow between estates.",
           pipeline_ids=["bm-estate/oak-sanctuary", "bm-estate/<nine family slugs, unassigned>"]),
 "B": dict(slug="earth-village-pods", language="Earth-sheltered pods on small benches: rammed earth and planted roofs facing south, each pod a home + ADU + JADU + up to four caretaker units grouped around a shared garden.",
           buildings=["12 pod clusters (1 dwelling + ADU + JADU + caretaker units each, by right)"], landscape="contour swales, chaparral left wild beyond the defensible ring, shared kitchen gardens.", pipeline_ids=[]),
 "C": dict(slug="wellness-resort", language="Retreat lodge with sleeping facilities, spa and cabins in coastal oak woodland: clay plaster, oak and stone, low courtyard lodge with a bathing garden; cabins on piers between oaks.",
           buildings=["retreat lodge (reception, dining, lounges)", "spa and bathing garden", "12 retreat cabins", "staff and service court"], landscape="oak canopy kept; bathing garden with native sedge and fern planting; quiet paths to G.", pipeline_ids=[]),
 "D": dict(slug="international-healing-center", language="Healing campus of treatment pavilions around therapeutic gardens and a farm-to-table kitchen hall; single-storey, daylight-led, step-free throughout.",
           buildings=["kitchen and gathering hall", "3 treatment pavilions", "therapeutic gardens"], landscape="former cropland turned into therapeutic, sensory and kitchen gardens; shade groves.", pipeline_ids=[]),
 "E": dict(slug="retreat-center", language="Two contrasting retreat settings: an oak-hollow hall for silence and a ridge-top sanctuary for views, both small-footprint and below the ridgeline.",
           buildings=["retreat hall", "6 retreat cabins"], landscape="ridge: dark-sky compliant, low chaparral; hollow: oak glade restoration.", pipeline_ids=[]),
 "F": dict(slug="majestic-studios", language="Farm-integrated production campus: soundstage with LED volume, production wing, edit and control suites; limestone and dark metal, screened from SR-150.",
           buildings=["soundstage + LED volume", "production wing (lobby, production studio, edit suite, control room, talent room)", "support"], landscape="forecourt planters, tree curbs, cropland edge kept productive.", pipeline_ids=["bm-estate/majestic-studios (synthetic study; parcel placement not approved)"]),
 "G": dict(slug="temple-of-the-white-buffalo-and-indigenous-wisdom-center", language="Ceremonial heart of the ranch. Form, materials, orientation and use are NOT designed here: they are to be developed with Barbareño/Ventureño Chumash representatives and AB 52 consultation from the first sketch. This package fixes only the site logic, access, capacity questions and the review process.",
           buildings=["ceremonial / temple structure (design by consultation)", "Indigenous Wisdom Center (interpretive and teaching use)"], landscape="14.6-ac bench kept open; native grassland and oak restoration by tribal guidance; on-foot approach from estates, resort and pods.", pipeline_ids=[]),
 "H": dict(slug="regenerative-agriculture", language="Working farm architecture: timber-frame barn, greenhouses, packing and processing under the 20,000 sf ZC threshold; agrivoltaic solar on later phases.",
           buildings=["barn", "3 greenhouses", "farmworker dwellings", "orchards and food forest", "agrivoltaic arrays (phase 2-3)"], landscape="market farm fields, hedgerows for pollinators, windbreaks, food forest on the 245 bench.", pipeline_ids=[]),
 "I": dict(slug="farm-community", language="Farm headquarters and farmworker housing as a dignified courtyard hamlet, set back from the FEMA Zone A creek strip and steelhead habitat.",
           buildings=["farm HQ and packing barn", "4 farmworker dwellings (ZC) / complex (PD)"], landscape="riparian buffer restoration along Lion Canyon creek; shared courtyard garden.", pipeline_ids=[]),
 "J": dict(slug="strategic-partner-campuses", language="Four small campuses for allied organisations, retreat / interpretive type uses only under OS zoning; one shared design code (roof forms, materials, parking under oaks).",
           buildings=["4 partner halls", "phase 3 cluster homes (rezone + SOAR)"], landscape="open grassland kept on 350-125; oak edges.", pipeline_ids=[]),
 "K": dict(slug="energy-and-data-infrastructure", language="Interconnection, battery and microgrid hub beside the SCE 66 kV line; utilitarian but screened; rooftop and ground solar at every cluster.",
           buildings=["solar arrays", "battery / microgrid enclosures"], landscape="screen planting, fire-safe gravel apron, wildlife-permeable fencing.", pipeline_ids=[]),
 "L": dict(slug="lemuria-village-and-arrival", language="Arrival on SR-150: visitor centre, farm stand and commons on the OS-20 frontage; agrihood and resort arrival on -075. A commercial village is Tier 3 only.",
           buildings=["farm stand (<= 400 sf ZC)", "arrival plaza / commons", "phase 3 village shops (rezone)"], landscape="entry allée of valley oaks, bioswale parking, farm frontage kept productive.", pipeline_ids=[]),
 "M": dict(slug="chalets-ridge-retreat", language="Three view chalets tucked below the ridgeline: low, dark, earth-sheltered on the uphill side; Dark Sky lighting.",
           buildings=["3 chalets"], landscape="ridge chaparral; strict defensible space; no skyline breaks.", pipeline_ids=[]),
 "N": dict(slug="equestrian-and-ranch-life", language="Stable and arena with a working-ranch vernacular: board-and-batten, corrugated metal, deep shade porches.",
           buildings=["stable", "arena (phase 2, CUP for a public centre)"], landscape="paddocks on grassland, 0.8-ac pond restored, trail hub.", pipeline_ids=[]),
 "O": dict(slug="water-and-recreation", language="Restore and modestly enlarge the existing 3.1-ac pond; boathouse, swimming and event lawn. No new central lake.",
           buildings=["boathouse", "swim deck", "event lawn"], landscape="littoral planting, regeneration zone, shade groves.", pipeline_ids=["bm-estate/living-water (synthetic study; NOT mapped to O — needs owner approval)"]),
 "P": dict(slug="healing-gardens", language="Riparian botanical and healing gardens with boardwalks and a garden pavilion along Lion Canyon creek.",
           buildings=["garden pavilion", "2 greenhouses"], landscape="riparian restoration, boardwalk above the floodplain, CDFW agreement for any streambed work.", pipeline_ids=[]),
 "Q": dict(slug="research-and-demonstration", language="Light research structures for agroforestry, soil and water plots.",
           buildings=["2 research shelters"], landscape="demonstration agroforestry plots.", pipeline_ids=[]),
 "R": dict(slug="conservation-sanctuary-and-trails", language="~1,300 ac of trails, wildlife corridor, sacred and meditation stations; no buildings beyond trailheads and shelters.",
           buildings=["trailheads", "meditation stations", "fire-management roads"], landscape="chaparral and oak woodland conservation; carbon / habitat credit monitoring plots.", pipeline_ids=[]),
}
# Requested elements with no allocation letter of their own: carried as review items, not placed.
UNALLOCATED = [
 dict(slug="lemuria-headquarters", name="Lemuria headquarters", note="No allocation in program v0.1. Offices are not a permitted OS use. Candidates to discuss (not proposed here): within L (-075 arrival) as accessory to the retreat CUP, or within J. Owner decision."),
 dict(slug="sacred-gathering-and-meditation-spaces", name="Sacred gathering and meditation spaces", note="Distributed: G (ceremonial heart), E (retreat), R (trail meditation stations), C (resort). Outdoor events beyond by-right thresholds need a CUP (Sec. 8107-46.3)."),
 dict(slug="future-residences", name="Future residences beyond the founding ten", note="Phase 3 cluster homes in A (40) and J (24) in structures.geojson require a General Plan amendment, rezone and SOAR vote (Tier 3)."),
 dict(slug="data-facilities", name="Data facilities", note="Not a listed OS use in the land framework; only accessory energy and storage are by right. Any data facility beyond accessory IT needs a land-use determination."),
 dict(slug="living-water-systems", name="Living Water systems (ranch-wide)", note="Water supply (13 wells, 10 active; Casitas MWD will-serve not automatic), storage for fire flow, on-site wastewater (no sewer district), stormwater and pond restoration. The synthetic Living Water pavilion study is not this system."),
]

def pd(p): return parcels[p]
out_elements, reviews = [], []
bench_over = defaultdict(list)
for e in program:
    L = e["id"]; b = BRIEF[L]
    roll = round(sum(float(pd(p)["Roll acres"]) for p in e["parcels"]), 2)
    mapped = round(sum(float(pd(p)["Mapped acres"]) for p in e["parcels"]), 2)
    phases = {ph: {"structures": v["count"], "types": dict(v["types"]), "footprint_m2": round(v["footprint_m2"]),
                   "conceptual_floor_area_m2": round(v["floor_area_m2"])} for ph, v in sorted(built[L].items())}
    first = min(phases) if phases else (1 if L == "R" else None)   # R: trails/natural park by ZC, no structures
    wells = sum(int((pd(p).get("DWR water wells on parcel") or "0").split()[0] or 0) for p in e["parcels"] if (pd(p).get("DWR water wells on parcel") or "0").split()[0].isdigit())
    out_elements.append({
        "letter": L, "id": f"bm-program/{b['slug']}", "name": e["role"], "concept_lots": e["lots"],
        "parcels": [f"{p[:3]}-{p[3]}-{p[4:7]}-{p[7:]}" for p in e["parcels"]],
        "acres": {"stated": e["acres"], "roll": roll, "mapped": mapped},
        "gentle_ground_ac": e["ac_under20"], "largest_bench_ac": e["bench_max"],
        "fire_hazard": sorted({pd(p)["Fire hazard severity"] for p in e["parcels"]}),
        "permit_path": e["permit"], "first_phase": first,
        "phases_from_twin": phases,
        "architecture": {"language": b["language"], "buildings": b["buildings"], "landscape": b["landscape"],
                         "status": "proposal for internal review; not designed, surveyed, engineered or entitled"},
        "pipeline_identities": b["pipeline_ids"],
        "site_anchor": {k: sites[L][k] for k in ("anchor", "anchor_elev_m", "anchor_slope_pct", "bench_ac")} if L in sites else None,
    })
    if abs(roll - mapped) / max(roll, 1) > .02:
        reviews.append({"id": f"RV-ACRES-{L}", "element": L, "kind": "acreage", "detail": f"roll {roll} ac vs mapped {mapped} ac ({mapped - roll:+.1f} ac); a boundary survey decides."})
    if L in sites and (sites[L]["bench_ac"] or 0) > e["acres"]:
        bench_over[(sites[L]["bench_id"], sites[L]["bench_ac"])].append(f"{L} ({e['acres']} ac)")

for (bid, bac), where in bench_over.items():
    reviews.append({"id": f"RV-BENCH-{bid}", "element": ",".join(w[0] for w in where), "kind": "spatial-contract",
                    "detail": f"sites.geojson reports bench {bid} = {bac} ac for {', '.join(where)}: the bench is one contiguous <15 % patch running across territories, so bench_ac is not the territory's buildable area. Use program.json bench_max (<20 %, per territory) for siting until the sites layer clips benches to territories."})
# Specific, source-checked review items
p335 = pd("0350030335")
reviews += [
 {"id": "RV-FOUNDERS-COUNT", "element": "A", "kind": "entitlement / capacity",
  "detail": f"structures.geojson and scenarios.json phase 1 place 10 estate homes in A as 'Tier 1, by right'. The land framework allows one dwelling per legal lot: A has 4 legal lots today. Lots 01-07 need a tentative map of 035-0-030-335 (discretionary). Roll {p335['Roll acres']} ac / 40 = {float(p335['Roll acres']) / 40:.2f} lots; mapped {p335['Mapped acres']} ac / 40 = {float(p335['Mapped acres']) / 40:.2f}, i.e. 6 lots if mapped acreage governs, which gives 9 founding estates, not 10."},
 {"id": "RV-FOUNDERS-SIZE", "element": "A", "kind": "massing",
  "detail": "Twin estate_home massing is 24 x 15 m, 2 storeys (720 m2 conceptual). Oak Sanctuary is 1,114.84 m2 enclosed on a 66 x 34 m crescent. Twin massing needs updating once estate sizes are approved; not changed here."},
 {"id": "RV-WATER", "element": "ranch", "kind": "water",
  "detail": "Supply is unproven beyond the 559 ac over the Upper Ojai basin; Casitas MWD allocation-limited; fire-flow storage and on-site wastewater for every cluster. scenarios.json demand factors (300 gpd/unit, 120 gpd/key) are placeholders."},
 {"id": "RV-RESORT-CAPACITY", "element": "C", "kind": "capacity",
  "detail": "Concept boards: 300 rooms; framework: retreat with sleeping facilities + B&B + spa by CUP; twin: lodge + 12 cabins (phase 2) and hotel wings (phase 3, SOAR). Capacity is an owner decision after the county's interpretation of 'retreat'."},
 {"id": "RV-STUDIOS-SCALE", "element": "F", "kind": "entitlement",
  "detail": "Concept: 100 ac / 10 stages. Parcel 055 is 40 ac; twin shows 2 stages in phase 2 and 4 more in phase 3. A studio complex with stages needs rezone + SOAR; a permanent filming facility needs a CUP. One Cultural Heritage Site of Merit point falls on 055."},
 {"id": "RV-TEMPLE-USE", "element": "G", "kind": "entitlement / consultation",
  "detail": "Place of worship is not a listed OS use; framework suggests accessory-to-retreat CUP or private structure. Design and naming require tribal consultation; nothing in this package is a design for the temple."},
 {"id": "RV-PHASE-B-M", "element": "B,M", "kind": "phasing",
  "detail": "Land framework Tier 1 (by right) includes one home per lot on the pod (B) and chalet (M) parcels; the twin places pods and chalets in phase 2. Phase shown here follows the twin; owner to confirm."},
 {"id": "RV-HQ", "element": "-", "kind": "missing allocation", "detail": "Headquarters has no allocation (see unallocated_elements)."},
 {"id": "RV-LIVING-WATER-ID", "element": "O", "kind": "identity mapping", "detail": "bm-estate/living-water is a synthetic pavilion study with geographicPlacement null. No approved mapping to territory O or any parcel."},
 {"id": "RV-DATA", "element": "K", "kind": "entitlement", "detail": "Data facilities are not a listed OS use."},
]

tot_roll = round(sum(float(r["Roll acres"]) for r in parcels.values()), 1)
tot_mapped = round(sum(float(r["Mapped acres"]) for r in parcels.values()), 1)
assigned = [p for e in program for p in e["parcels"]]
summary_by_phase = {}
for s in scenarios["scenarios"]:
    if s["id"] in PHASE:
        m = s["metrics"]
        summary_by_phase[PHASE[s["id"]]] = {"name": s["name"], "title": s.get("title"), "tier": s.get("tier"),
            **{k: m[k] for k in ("buildings", "dwelling_units", "lodging_keys", "floor_area_sf", "water_gpd", "energy_kwh_day", "solar_kw", "daily_trips", "fuel_mod_ac", "oak_in_fuel_mod_ac", "open_land_pct") if k in m}}
doc = {
 "schema": "bm-master-program/1", "revision": "V41-A", "authority": "proposal", "evidence": "derived from pack sources + architectural brief",
 "sources": {"allocation": "docs/program.json (v0.1, for discussion)", "parcels": "parcels.csv", "phases": "structures.geojson + scenarios.json (twin conceptual phases)", "sites": "sites.geojson"},
 "ranch": {"parcels": len(parcels), "roll_acres": tot_roll, "mapped_acres": tot_mapped, "parcels_assigned_once": len(assigned) == len(set(assigned)) == len(parcels)},
 "phases": {1: "Tier 1 — ministerial (by right)", 2: "Tier 2 — conditional use permits (master CUP + programmatic EIR suggested by the framework)", 3: "Tier 3 — General Plan amendment, rezone and SOAR vote (long-range option, not plan of record)"},
 "phase_metrics_from_twin": summary_by_phase,
 "elements": out_elements, "unallocated_elements": UNALLOCATED, "review_items": reviews,
 "not_done": ["survey, geotechnical, fire-access and water studies (framework section 11 next steps)", "any parcel-level siting of the ten estates", "tribal consultation", "professional architectural, structural, MEP and code review"],
}
(HERE / "master-program-v41.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(len(out_elements), "elements,", len(reviews), "review items; ranch", tot_roll, "roll ac /", tot_mapped, "mapped ac")
