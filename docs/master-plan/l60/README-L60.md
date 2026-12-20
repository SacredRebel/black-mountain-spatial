# L60: architecture to living digital world

Architecture lane (L06). Branch `l60/arch-living-world` on main `243b1a5`. Main already contains L59 `5a5ca20` and the twin commits after it. The only newer work is Codex's `production/atlas-review` @ `24147195` (Atlas review jobs and Blender camera export), which is left untouched; L60 supplies camera stations for it.

This is internal review material. Nothing is approved, placed, permitted or certified. No Blender run. The L58 engine, L59 extension, V46 sources, Oak, `production/**` and `models/**` are unchanged.

Regenerate everything (about 6 minutes; furniture layout is the slow part):

```sh
python3 docs/master-plan/l60/build_all_l60.py --pdf
python3 docs/master-plan/l60/reconcile_l60.py
python3 docs/master-plan/l60/decisions_l60.py
python3 docs/master-plan/l60/presentation_l60.py --pdf
pytest docs/master-plan/l60
```

| Path | What it is |
|---|---|
| `estates_l60.py`, `planbuilder_l60.py` | Plan studies of the nine non-Oak founding estates from the V41 room schedules. Every V41 room is drawn within 3 % of its area, on its V41 level, with its V41 id. Corridors, stair landings and stores the V41 net schedule leaves to its 1.177 factor are added and flagged `l60_addition`. |
| `roofs_l60.py` | Per-wing roof assemblies: gable, shed, butterfly, sawtooth (with north glazing), flat and planted tiers with fascias, and the oculus. Faces are planar polygons, so Blender can take them directly. |
| `engine_l60.py` | Furniture by declared use (rotation-aware for the crescent; pools, plunge, steam and sauna fittings). It also writes the stair geometry, education anchors, exterior-to-interior transitions, the navigation graph, review camera stations, the A-050 axonometric line drawing and `production-l60.json`. |
| `drawings/estates/<estate>/` | One drawing set per estate. Sheets: A-050 axon, A-100/101 furnished plans, A-200/201 roof and skylights, A-301..304 elevations, A-401/402 sections, A-500 geometry overlay, A-601 wall section and solar overhang, A-602 entrance detail, and L-101 site concept. Also DXF, schedules, `production-l59.json`, `production-l60.json` and a bound PDF. |
| `production/<package>/<type>/production-l60.json` | The 38 L59 types (37 + LG-R1) with the L60 extension. Nothing is redrawn. It adds the OH-R1 overhang alternative where the solar rule failed, LG-R1 service zones, and the Partner Hall stacked-door contract. |
| `codex-handoff-l60.json` | `bm-arch-handoff/2` with extension `l60` for L08. Every L59 key is carried, including the Partner Hall stacked-door and Living Water floor contracts and the Oak R4/R10 preservation. |
| `reconciliation-l60.json` | 34 concepts → 47 types (38 + 9 estates) → 67 instances (58 + 9). Stable ids are `bmt:<model>@<type_key>` and `bmi:<building>`. Alternatives and the ten-estate founder collection are preserved. |
| `review-l60.json` | Digital Twin and Worlds review data. For each instance, `local` (building frame, envelope, production file, entrances, views) and `proposed_geographic_placement` (the existing twin proposal slot, or unassigned) are separate keys. |
| `decisions-l60.json`, `DECISIONS-L60.md` | D1–D12 carried with L60 notes (D1 now splits R4 / R10), plus the new L60-D13..D20. Table E gives the ranking inputs for D2 / D4. |
| `drawings/presentation/` | E-001 (nine plans at one scale, furnished), E-002 (nine axonometrics), E-003 (schedule board) and `ESTATES-L60-presentation.pdf` (60 pages). |
| `test_l60.py` | 18 checks, including negative cases, determinism, reachability, stairs, the additive contract and an upstream-untouched check. |

## Production contract additions (all additive to `bm-arch-production/1`)

`identity` (type id, instances, alternative), `local_frame` (never georeferenced) and `rooms` (FFL, ceiling, finishes, schedule vs plan). `stairs`: flights with outline, risers, going and z, landings, and checks (riser ≤ 0.175, Blondel 0.62–0.65, width ≥ 0.9, inside the room). `furniture_items` carry z ranges and materials, with pools as negative z. `education_anchors` use topic ids from `education-topics-v46.json`. `transitions` give the approach, landing, threshold and room points, the canopy and the plinth ramp. `navigation` holds the doors as z-filtered portals and the stairs as rise edges; its unreached list is empty for all 47 types. `review_views` are given local and in glTF.

## What L60 did not do

- **Oak Sanctuary is not redrawn.** D1 is open, and Codex owns the masters.
- **No Blender run or Atlas submission.** The camera stations are ready for L08.
- **No siting.** The estates are unassigned. Six twin types have more proposal slots than drawn instances (pods, chalets, stages, studio support, partner halls, research); these are recorded, not resolved.
- **No L02 geographic evidence was retrieved in this lane.** The geographic fields come only from `structures.geojson` (authority `proposal`).
- **Regulatory items stay open:** VCFD access and water, FHSZ, Zone 0, the Sec. 8102 grade definition and Sec. 8106-7.4.

Professional review is required throughout: structure, MEP, CASp, the fire authority and county planning.
