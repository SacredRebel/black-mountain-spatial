"""L58 concept register: reconcile the architectural collection with the founder vision, the modelled quantities and
what exists in source. Writes concept-register-l58.json next to this file (reads drawings/index.json).

The 'agreed 30-concept collection' named in the L58 directive is not recorded in lemuria-life#33 (165 comments
read) or in black-mountain-spatial; this register lists every concept the sources do contain and asks the
founder to confirm the 30 (decision L58-D7)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
IDX = json.loads((HERE / "drawings" / "index.json").read_text())
PK = {p["id"]: p for p in IDX["packages"]}


def drawn(pid):
    p = PK.get(pid)
    if not p: return None
    return {"package_dir": f"drawings/{pid.split('/')[-1]}/", "types_drawn": len(p["types"]), "buildings": len(p["buildings"]),
            "rooms_m2_per_type": {t["drawn"].split("/")[-1]: next(b["total_rooms_m2"] for b in p["buildings"] if b["id"] == t["drawn"]) for t in p["types"]},
            "type_counts": {t["drawn"].split("/")[-1]: t["count"] for t in p["types"]}}


# (no, id, name, element, founder vision / ambition, modelled here, state, authorised for L58 work?, gate, source)
C = [
    (1, "oak-sanctuary", "Oak Sanctuary (flagship founding residence)", "A", "flagship of ten founding residences", "1 residence, 1,115.03 m2, 27 rooms + 2 residuals, 26 doors (V42 line)", "generator + plans + acceptance package; three lineages unreconciled", False, "D1 canonical lineage; D2 founder visual review; R4/R10 choice", "v42/arch-oak 110622d; v35/c-oak-organic 86b8951; Codex R10 (private)"),
    *[(2 + i, f"estate-{s}", n, "A", "ten individually designed founding residences", "room schedule + massing (V41/V42)", "design package and massing; no plans", False, "D2 and D4 (A3); D3 founders count 9 vs 10", "models/estate-grammar/estate_designs_v41.json, massing_v42.json")
      for i, (s, n) in enumerate([("aqua-sanctuary", "Aqua Sanctuary (water-linked pavilions)"), ("golden-solar", "Golden Solar Estate (sawtooth sun bar)"), ("earth-sanctuary", "Earth Sanctuary (earth-sheltered crescent)"),
                                  ("mountain-panorama", "Mountain Panorama (cantilevered view bar)"), ("sacred-geometry", "Sacred Geometry Estate (nine-square mandala)"), ("forest-sanctuary", "Forest Sanctuary (gabled pavilions among oaks)"),
                                  ("crystal-light", "Crystal Light Residence (light-court house)"), ("regenerative-garden", "Regenerative Garden Estate (farmstead courtyard)"), ("ceremonial-axis", "Ceremonial Axis Estate (processional axis)")])],
    (11, "earth-village-pods", "Earth Village pods (cob and earth homes)", "B", "earth-village pods (board)", "pod prototype", "L58 drawing set", True, None, "phase2-designs-v46.json b-pods"),
    (12, "retreat-resort", "Lemuria World Resort & Wellness: retreat lodge, spa, 12 cabins", "C", "300-room resort (board); 100-key alternative", "36 keys (lodge 24 + 12 cabins)", "L58 drawing set", True, "RV-RESORT-CAPACITY (36 / 100 / 300)", "phase2-designs-v46.json c-retreat"),
    (13, "healing-campus", "International Healing Center: kitchen hall + 3 treatment pavilions", "D", "healing campus", "4 buildings", "L58 drawing set", True, None, "phase2-designs-v46.json d-healing"),
    (14, "retreat-center", "Retreat Center: hall + 6 cabins", "E", "retreat centre", "7 buildings", "L58 drawing set", True, None, "phase2-designs-v46.json e-retreat"),
    (15, "majestic-studios", "Majestic Studios: stage A (existing study) + stage B + support", "F", "100-acre / 10-stage studio complex", "stage A 1,271.99 m2 enclosed (V41); stage B + support", "generator (stage A, Blender) + L58 drawing set (stage B, support)", True, "D5 identity / placement; RV-STUDIOS-SCALE", "models/majestic-studios; phase2 f-majestic"),
    (16, "temple-wisdom-center", "White Buffalo Temple & Indigenous Wisdom Center", "G", "temple and wisdom center", "none: process only", "no architecture by design", False, "AB 52 / SB 18 tribal consultation first; RV-TEMPLE-USE", "phase2 g-temple-process"),
    (17, "market-farm", "Regenerative agriculture: market barn, packing shed, 3 greenhouses", "H", "regenerative agriculture", "5 buildings", "L58 drawing set", True, None, "phase1-massing-v46.json h-market-farm"),
    (18, "farmworker-homes", "Farm community: 4 farmworker homes + shared building", "I", "farm community; 150 worker accommodation (ambition)", "4 units + shared", "L58 drawing set", True, "farm operation on the same lot; 150-bed ambition is Tier 3", "phase1 i-farmworker-homes"),
    (19, "partner-campuses", "Partner campus hall prototype (x4 sites)", "J", "four partner headquarters", "1 prototype, 4 sites in twin", "L58 drawing set (prototype)", True, "RV-HQ", "phase2 j-partner"),
    (20, "energy", "Energy: accessory battery enclosure + microgrid hub", "K", "energy and tech infrastructure", "2 buildings", "L58 drawing set", True, "hub is a Tier 2 CUP", "phase1 k-accessory-energy; phase2 k-energy-hub"),
    (21, "arrival-visitor", "Lemuria Village arrival: visitor centre", "L", "Lemuria Village (commercial village)", "visitor centre", "L58 drawing set", True, "no Tier 1 path (V42 review item)", "phase2 l-arrival"),
    (22, "farm-stand", "Farm stand", "L", "village market", "33.0 m2 (<= 400 sf threshold)", "L58 drawing set", True, None, "phase1 l-farm-stand"),
    (23, "trailhead", "Trailhead restroom and shelter", "L", "arrival", "1 building + shade shelter", "L58 drawing set", True, None, "phase1 l-trailhead"),
    (24, "chalets", "Chalets / ridge retreat", "M", "chalets", "chalet prototype", "L58 drawing set", True, "framework Tier 1 vs twin phase 2 (V41 item)", "phase2 m-chalets"),
    (25, "private-stable", "Private stable + hay barn", "N", "equestrian and ranch life", "2 buildings", "L58 drawing set", True, None, "phase1 n-private-stable"),
    (26, "equestrian-arena", "Covered riding arena", "N", "equestrian centre", "1 building", "L58 drawing set", True, None, "phase2 n-equestrian"),
    (27, "boathouse", "Pond boathouse (existing 3.1 ac pond)", "O", "lake and recreation (board: central lake; real: two ponds)", "1 building", "L58 drawing set", True, None, "phase2 o-water"),
    (28, "living-water", "Living Water Sanctuary pavilion", "O?", "Living Water", "open pavilion; L58 floor definitions 0 m2 enclosed", "generator (Blender) + L58 floor definitions", True, "D5 identity / placement; RV-LIVING-WATER-ID", "models/living-water"),
    (29, "healing-gardens", "Healing gardens: garden pavilion + 2 greenhouses", "P", "healing gardens", "3 buildings", "L58 drawing set", True, None, "phase2 p-gardens"),
    (30, "research", "Research and demonstration shed", "Q", "research plots", "1 building", "L58 drawing set", True, None, "phase2 q-research"),
    (31, "trails-stations", "Trails and meditation stations", "R", "conservation sanctuary, trails", "station prototype", "L58 drawing set", True, None, "phase1 r-trails-and-stations"),
    (32, "meditation-pavilion", "Hexagonal meditation pavilion (L58 study)", "unallocated: sacred gathering and meditation", "meditation environments", "1 prototype, 59.9 m2", "L58 geometric prototype + drawing set", True, "unplaced study; permit path per use", "prototypes_l58.py"),
    (33, "healing-cluster", "Seed-of-life healing cluster (L58 study)", "D / P", "wellness and healing environments", "1 prototype, 163.7 m2", "L58 geometric prototype + drawing set", True, "unplaced study", "prototypes_l58.py"),
    (34, "council-house", "Octagonal council house (L58 study)", "unallocated: community gathering", "community gathering spaces", "1 prototype, 173.8 m2 hall", "L58 geometric prototype + drawing set", True, "unplaced study; assembly use permit path", "prototypes_l58.py"),
]
PKG = {"earth-village-pods": "bm-program/b-pods", "retreat-resort": "bm-program/c-retreat", "healing-campus": "bm-program/d-healing", "retreat-center": "bm-program/e-retreat",
       "majestic-studios": "bm-program/f-majestic", "market-farm": "bm-program/h-market-farm", "farmworker-homes": "bm-program/i-farmworker-homes", "partner-campuses": "bm-program/j-partner",
       "energy": ["bm-program/k-accessory-energy", "bm-program/k-energy-hub"], "arrival-visitor": "bm-program/l-arrival", "farm-stand": "bm-program/l-farm-stand", "trailhead": "bm-program/l-trailhead",
       "chalets": "bm-program/m-chalets", "private-stable": "bm-program/n-private-stable", "equestrian-arena": "bm-program/n-equestrian", "boathouse": "bm-program/o-water",
       "healing-gardens": "bm-program/p-gardens", "research": "bm-program/q-research", "trails-stations": "bm-program/r-trails-and-stations",
       "meditation-pavilion": "bm-l58/meditation", "healing-cluster": "bm-l58/healing", "council-house": "bm-l58/council"}

AMBITION = [
    {"item": "resort keys", "founder": "300 rooms (board); 100-key alternative", "modelled": "36 keys", "gap": "Tier 3 hotel (GPA + rezone + SOAR vote) or a county reading of 'retreat' capacity", "decision": "RV-RESORT-CAPACITY"},
    {"item": "residences", "founder": "200+ homes", "modelled": "10 founding estates (9 if mapped acreage governs) + 4 farmworker units; 64 phase-3 cluster homes in the twin are Tier 3", "gap": "General Plan amendment and SOAR vote", "decision": "D3 / RV-FOUNDERS-COUNT"},
    {"item": "studio", "founder": "100-acre, 10-stage complex", "modelled": "stage A study + stage B + support building", "gap": "permanent studio complex needs rezone + SOAR vote", "decision": "RV-STUDIOS-SCALE, D5"},
    {"item": "worker accommodation", "founder": "150 workers", "modelled": "4 farmworker units", "gap": "<= 4 units per lot by right; more needs discretionary approval", "decision": "founder"},
    {"item": "partner headquarters", "founder": "four partner HQs", "modelled": "one hall prototype for 4 sites (retreat / interpretive uses)", "gap": "offices are not an OS use", "decision": "RV-HQ, D6"},
]


def main():
    rows = []
    for no, cid, name, el, amb, mod, state, ok, gate, src in C:
        pk = PKG.get(cid); dd = None
        if pk: dd = [drawn(p) for p in (pk if isinstance(pk, list) else [pk])]
        rows.append({"no": no, "id": cid, "name": name, "element": el, "founder_vision": amb, "modelled": mod, "state": state,
                     "independently_authorised_for_L58": ok, "gate_or_open_item": gate, "source": src, "l58_drawings": dd})
    drawn_n = sum(1 for r in rows if r["l58_drawings"])
    out = {"schema": "bm-concept-register/1", "revision": "L58",
           "note": "The agreed 30-concept list is not recorded in lemuria-life#33 or this repository. This register holds the 34 concepts the sources contain; the founder confirms the 30 (L58-D7). Grouped packages expand to individual buildings in drawings/index.json.",
           "summary": {"concepts": len(rows), "with_L58_drawing_sets": drawn_n, "gated_founder_decision": sum(1 for r in rows if not r["independently_authorised_for_L58"] and r["id"] != "temple-wisdom-center"),
                       "consultation_only": 1, "building_types_drawn": sum(len(p["types"]) for p in IDX["packages"]), "buildings_covered": sum(len(p["buildings"]) for p in IDX["packages"])},
           "concepts": rows, "ambition_vs_modelled": AMBITION}
    (HERE / "concept-register-l58.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
