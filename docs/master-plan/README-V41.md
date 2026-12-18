# Black Mountain: V41-A complete architectural program

This is a proposal for internal review. Nothing in it is surveyed, engineered, entitled or approved by the founder. Every figure that comes from a pack source is recomputed by a script in this folder. Every disagreement between sources is listed as a review item, not resolved.

## Files

| File | What it holds |
|---|---|
| `build_master_program.py` → `master-program-v41.json` | 18 allocation elements (A–R): parcels, acreage (stated / roll / mapped), first phase and per-phase built program taken from the twin, an architectural brief, pipeline ids. Also 5 requested elements with no allocation, and 13 review items. |
| `build_handoffs.py` → `asset-handoffs-v41.json` | 27 `bm-arch-handoff/1` records for the Blender (bmprod), Codex adapter, Spatial and Worlds consumers. Each record covers identity, source pin, dimensions, rooms, components, materials, openings, cameras and walkthrough, landscape, collision and accessibility, placement, and acceptance criteria. |
| `../../models/estate-grammar/estate_designs_v41.py` → `estate_designs_v41.json` | Packages for the nine Founders Estate families. The script fails if a rule breaks: seed program coverage, areas, stairs, step-free suite, distinctness, envelope coverage. |
| `../../models/living-water/qa/v41_findings.json` | Every Living Water floating and intersection finding, classified, before and after V41. |
| `../../models/majestic-studios/qa/` | Majestic room program and enclosure checks, before and after V41. |
| `../../models/_qa/` | Blender-free QA tools. `mockbpy` captures a generator's master state; `geomqa` re-implements the engine's floating and intersection checks and the route test; `enclosure` checks room reachability. |

## Phases

The phases follow the twin's scenarios and the framework's permit tiers.

- **Phase 1: Tier 1, ministerial.**
  - A: Founders Estates. See review item RV-FOUNDERS-COUNT.
  - H: regenerative agriculture.
  - I: farm community.
  - K: energy.
  - L: arrival / farm stand.
  - N: stable.
  - R: trails.
- **Phase 2: Tier 2, CUP.**
  - B: pods.
  - C: wellness resort.
  - D: International Healing Center.
  - E: retreat center.
  - F: Majestic Studios (permanent filming facility).
  - G: Temple of the White Buffalo and Indigenous Wisdom Center, designed only through tribal consultation.
  - J: partner campuses.
  - M: chalets.
  - O: water and recreation.
  - P: healing gardens.
  - Q: research.
- **Phase 3: Tier 3, General Plan amendment, rezone and SOAR vote.** Cluster homes, hotel wings, village shops, studio stages and backlot. This is a long-range option, not the plan of record.

Twin metrics by phase are in `master-program-v41.json` → `phase_metrics_from_twin`.

| Phase | Dwelling units | Lodging keys | Floor area | Water |
|---|---:|---:|---:|---:|
| 1 | 20 | 0 | 115k sf | 8.4k gpd |
| 2 | 35 | 42 | 352k sf | 27.7k gpd |
| 3 | 99 | 142 | 727k sf | 65.4k gpd |

## Review items that change the plan

- **RV-FOUNDERS-COUNT.**
  - The twin and scenarios place ten estate homes in Phase 1 as by-right development.
  - Under the framework, A has four legal lots today.
  - Lots 01–07 need a tentative map of 035-0-030-335. That parcel is 280.59 roll acres but only 267.7 mapped acres.
  - At a 40-acre minimum, the mapped area gives six lots, so the total would be nine founding estates.
- **RV-FOUNDERS-SIZE.** The twin's estate massing is 720 m². Oak is 1,115 m². The nine families come to 470–790 m².
- **Acreage.**
  - Territory A: 400.7 roll acres against 387.8 mapped.
  - Ranch: 3,380.2 roll acres against 3,365.6 mapped.
- **Bench sizes.** `sites.geojson` gives a bench of 781.8 acres to eight territories. That figure is one contiguous patch, not each territory's buildable area.
- **Phasing.** The framework puts pods and chalets in Tier 1; the twin puts them in Phase 2.
- **Capacity questions:**
  - water supply;
  - resort capacity;
  - studio scale;
  - temple use;
  - headquarters allocation;
  - data facilities;
  - the Living Water identity mapping.

## The nine estates

The estates are deliberately not variations of one house.

| Estate | Typology | Levels | Signature | Proposed m² |
|---|---|---:|---|---:|
| Aqua Sanctuary | water-linked pavilions over a rill | 1 | cross water between living, sleeping and bathing | 650 |
| Golden Solar Estate | sawtooth sun bar | 1 | north-light studio, PV sawtooth, sundial sun court | 630 |
| Earth Sanctuary | earth-sheltered rammed-earth crescent | 1 | roof is meadow, spiral ramp arrival, root cellar | 470 |
| Mountain Panorama | cantilevered view bar on a slate plinth | 2 | view withheld until the threshold | 720 |
| Sacred Geometry Estate | nine-square mandala | 1 | stepped meditation hall under an oculus | 750 |
| Forest Sanctuary | gabled pavilions among oaks | 2 | raised walkway, studio at canopy height, no oak removed | 620 |
| Crystal Light Residence | light-court house | 2 | water-mirror court, prism stair, gallery ring | 600 |
| Regenerative Garden Estate | farmstead courtyard compound | 1 | kitchen garden as the main room | 590 |
| Lemuria Signature Estate | ceremonial processional axis | 1 | ceremonial garden for 60 | 790 |

No estate is mapped to a parcel or a game identity. Geometry is built through the existing generator architecture only after Oak passes visual acceptance and the owners coordinate.

## V42-A additions

| File | What it holds |
|---|---|
| `phase1_designs_v42.py` → `phase1-designs-v42.json` | Nine Phase 1 building packages: farm stand, trailhead, market barn, packing shed, greenhouses, four farmworker homes, private stable, accessory energy, trails and meditation stations. The permit thresholds from the framework are checked in code. Tier 2 uses are moved out of Phase 1 and listed as review items. |
| `build_next_stage.py` → `next-stage-v42.json` | The next-stage task plan (`bm-task-plan/1`). Each task has an owner, exact inputs, an output, acceptance criteria and blockers. It covers 6 decisions, 4 production tasks, 7 architecture tasks and 1 consumer task. |
| `../../models/estate-grammar/estate_massing_v42.py` → `massing_v42.json` | Concept massing for the nine families, all on one scale. The script fails if a model's enclosed area misses the schedule by more than 15 %; currently all are within 0.1 %. It writes OBJs and a 3×3 comparison sheet (not committed; run it to get them). |

Massing exposed three inconsistent envelopes in the V41 packages:
- Sacred Geometry: the bays are 9.1 m, not 9.8 m.
- Crystal Light: about 21 m square, with the upper level on two wings only.
- Regenerative Garden: 34 × 30 m.

These are now corrected in `estate_designs_v41.py`.
