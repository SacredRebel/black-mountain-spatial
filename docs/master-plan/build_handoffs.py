"""V41-A P4: one architectural handoff record per asset for the existing Blender (bmprod),
Codex adapter, Spatial pack and Worlds consumers. No renderer, no new identity system: ids are
the existing bm-estate/* and bm-program/* strings; Worlds residence ids stay separate.

    python3 docs/master-plan/build_handoffs.py   ->  docs/master-plan/asset-handoffs-v41.json
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
est = json.loads((ROOT / "models/estate-grammar/estate_designs_v41.json").read_text())
mp = json.loads((ROOT / "docs/master-plan/master-program-v41.json").read_text())
maj = json.loads((ROOT / "models/majestic-studios/qa/program.v41.json").read_text())
lw = json.loads((ROOT / "models/living-water/qa/v41_findings.json").read_text())

COMMON_ACCEPT = ["0 geometry errors in bmprod inspect_master", "every warning classified (no unclassified findings)",
                 "all walkthrough routes clear at 0.3 / 1.0 / 1.7 m", "every room reachable (enclosure check)",
                 "materials 0 missing; PBR targets within spec", "founder visual acceptance recorded on #33 (not implied by any check)"]
records = []
records.append({
 "id": "bm-estate/oak-sanctuary", "source": {"branch": "v41/arch-oak-acceptance", "parent": "e91e0213587cba73190868d578ee9b2cb588949e",
  "generator": "models/oak-sanctuary/v34/build_oak_v34.py", "revision": "V41-A 0.3"},
 "state": "generator complete; Blender import pending on V41; three source lineages to reconcile",
 "conceptual_dimensions": {"enclosed_m2": 1115.03, "levels": 2, "floor_to_floor_m": 3.5},
 "room_schedule": "generator OUT/program.json (27 named + 2 residual)", "component_metadata": "OUT/components.json (bm-organic-components/1, 109 objects)",
 "materials": "OUT/materials_spec.json (bm-material-spec/1, 50)", "openings_and_circulation": "OUT/program.json doors (26) + plan_data.json; stair 20R x 0.175",
 "cameras_and_walkthrough": "models/oak-sanctuary/v34/views/*.txt (13); walkthrough gallery -> great room -> kitchen -> primary suite",
 "landscape": "SPEC_V35.md planting, pond, terraces", "collision_and_accessibility": "bmprod oak-sanctuary-v34-organic job; step-free guest suite 1",
 "placement": "synthetic; no parcel", "visual_acceptance": COMMON_ACCEPT + ["see acceptance/acceptance_v41.json render_review"]})
records.append({
 "id": "bm-estate/majestic-studios", "source": {"branch": "v41/arch-program", "parent": "c91ca4576b4bba06b36de6424de495b22c6ea1ab", "generator": "models/majestic-studios/build_majestic.py"},
 "state": "V41 adds Enclosed floors, 7 named rooms, 8 openings and the edit-suite doorway; Blender regeneration pending",
 "conceptual_dimensions": {"enclosed_m2": maj["enclosed_area_m2"], "levels": 1},
 "room_schedule": [{"id": r["id"], "name": r["name"], "area_m2": r["area_m2"]} for r in maj["rooms"]],
 "openings_and_circulation": maj["openings"], "component_metadata": "collections 01-07 + 'Enclosed floors' (FLOOR | <id> | <name>)",
 "materials": "generator material() calls (Principled; no image textures)", "cameras_and_walkthrough": "arrival / volume / production cameras; routes arrival-to-volume, lobby-to-production (+ edit suite link proposed)",
 "landscape": "forecourt planters and tree curbs", "collision_and_accessibility": "07 | Collision proxies; doorway 1.0 m min",
 "placement": "synthetic; territory F parcel 055 NOT approved", "visual_acceptance": COMMON_ACCEPT,
 "production_config_proposal": {"owner": "V34-B (production/**)", "file": "production/productions/majestic-studios.json",
   "change": ["remove waiver missing-floor-definitions after a clean regeneration", "validate-geometry.params.expected.enclosed_area_m2 = [1265, 1280]",
              "validate-geometry.params.rooms = models/majestic-studios/qa/program.v41.json rooms[]", "route_paths add 'corridor-to-edit-suite' once the generator emits an anchor at (12.0, 11.1)"]}})
records.append({
 "id": "bm-estate/living-water", "source": {"branch": "v41/arch-program", "parent": "c91ca4576b4bba06b36de6424de495b22c6ea1ab", "generator": "models/living-water/build_living_water.py"},
 "state": "V41 geometry fixes; findings classified (see models/living-water/qa/v41_findings.json)",
 "qa": {k: {kk: v[kk] for kk in ("floating_warnings", "intersecting_pairs", "by_disposition")} for k, v in lw["runs"].items()},
 "conceptual_dimensions": {"promenade_diameter_m": 21.7, "finished_floor_m": .35, "guard_top_m": 1.42},
 "room_schedule": "pavilion: covered promenade, oculus court (open-air); no enclosed rooms by design", "openings_and_circulation": "two bridge apertures (south, east); bridge clear width 2.85 m",
 "landscape": "lagoon, shoreline basalt, river grasses, live oaks", "collision_and_accessibility": "06 | Hidden collision study; guard collision raised to +1.45",
 "placement": "synthetic; NOT mapped to territory O", "visual_acceptance": COMMON_ACCEPT + ["glass guards read as clear, not mirrored", "ring beam visible beneath the rafters"],
 "production_config_proposal": {"owner": "V34-B", "file": "production/productions/living-water.json",
   "change": ["no allow-list change needed: rafters are now named 'Roof | radial oak rafter'", "optional engine improvement: treat terrain enclosing an object's base as support (would clear 4 grade-embedded slab warnings)"]}})
for p in est["estates"]:
    records.append({
     "id": p["id"], "source": {"branch": "v41/arch-program", "spec": "models/estate-grammar/estate_designs_v41.json", "seed": p["source_seed"]},
     "state": "design package only; geometry to be built through the existing generator architecture AFTER Oak visual acceptance and owner coordination",
     "conceptual_dimensions": p["conceptual_dimensions"], "room_schedule": f"estate_designs_v41.json:{p['id']}.room_schedule ({len(p['room_schedule'])} rooms)",
     "component_metadata": p["pipeline"]["component_tags_required"], "materials": list(p["materials"]),
     "openings_and_circulation": p["openings_and_circulation"], "cameras_and_walkthrough": {"cameras": p["pipeline"]["cameras"], "walkthrough": p["pipeline"]["walkthrough"]},
     "landscape": p["landscape"]["concept"], "collision_and_accessibility": p["pipeline"]["collision_and_accessibility"],
     "placement": p["placement"], "visual_acceptance": p["visual_acceptance_criteria"]})
for e in mp["elements"]:
    if e["letter"] in ("A", "F", "O"):
        continue
    records.append({"id": e["id"], "source": {"spec": "docs/master-plan/master-program-v41.json"}, "state": "program brief only (no geometry)",
                    "first_phase": e["first_phase"], "placement": {"parcels": e["parcels"], "anchor": e["site_anchor"]},
                    "conceptual_dimensions": e["phases_from_twin"], "visual_acceptance": COMMON_ACCEPT})
doc = {"schema": "bm-arch-handoff/1", "revision": "V41-A",
       "rules": ["no parallel rendering engine: geometry goes through generator -> Codex adapter / bmprod -> GLB -> existing Spatial/Worlds loaders",
                 "bm-estate/* and worlds-residence/* stay distinct; any crosswalk needs an owner approval URL",
                 "no parcel placement without owner approval; every record says 'synthetic' until then",
                 "binaries are not committed to the public repository"],
       "records": records}
(Path(__file__).parent / "asset-handoffs-v41.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(len(records), "handoff records")
