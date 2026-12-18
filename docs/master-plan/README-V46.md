# Black Mountain: V46-A architecture increment (tasks A4, A5; P1 support for D1)

Internal review material. Nothing here is surveyed, engineered, entitled, placed on a parcel, or approved by the owner or founder. Code and permit statements are objectives for professional review.

## Files

| File | What it is |
|---|---|
| `facility_kit.py` | Blender-free concept-plan kit: rooms as rectangles, explicit doors with unit normals, windows, massing OBJ, plan/elevation sheets, and the checks (area ±3 %, 1.525 m minimum room dimension, door fits its wall, 1.5 m door approach, reachability, step-free ground floors, lifts vs stairs). |
| `phase1_massing_v46.py` → `phase1-massing-v46.json` | **A5.** All nine V42 Phase 1 packages taken through plan and massing (16 buildings). Every area is read from `phase1-designs-v42.json`; plan totals match to 0.0 m². Thresholds are re-checked against the plan, and the hay barn is ≥ 15 m from the stable. |
| `phase2_designs_v46.py` → `phase2-designs-v46.json` | **A4.** 14 Phase 2 packages (C, D, E, F, G, J, L, M, B, N, O, P, Q, K). Envelopes are checked against the twin's phase-2 placeholders (width, depth, storeys ±3 %). Every package reconciles with the twin's conceptual area to 0 m², except Majestic, where the 1,408 m² residual is stage A, the existing study. Each Tier 2 package names its CUP use. The temple is process only. HQ, restaurants, Living Water systems and agrivoltaics are ranch-level entries with alternatives, none chosen. |
| `education-topics-v46.json` | Eight topics (regenerative farming, permaculture, sustainable construction, water conservation, renewable energy, native ecology, community stewardship, creative production), with general sourced facts. Anchors in both package files reference these ids. |
| `oak-lineages-v46.json` | D1 support: lineages, the re-measurements made this session (V42 and V35-C rebuilt), what must survive any choice, and finding OAK-V46-DOORW. **Does not choose.** |
| `oak-conditional-improvements-v46.json` | Nine reversible Oak items (stone coursing, crown ring, bronze, pond edge, outdoor living, furnishings, lighting, landscape, door width). All `enabled: false` until D1. |
| `component-specs-v46.json` | Reusable component parameter specs in the existing `bm_component` vocabulary. |
| `test_facility_packages_v46.py` | 14 tests. 8 of them are negative cases that prove each check fails when it should. |

## Reproduce

```sh
python3 docs/master-plan/phase1_massing_v46.py OUT      # writes OUT/*.obj, OUT/phase1_sheet_*.png
python3 docs/master-plan/phase2_designs_v46.py OUT      # writes OUT/*.obj, OUT/phase2_sheet_*.png
python3 -m pytest -q docs/master-plan/test_facility_packages_v46.py
```

OBJ and PNG files are not committed (public repository).

## How Codex consumes it (when back)

1. For each `packages[].buildings[]`, build walls from `rooms[].rect_m` (building local frame, Z up, front = −Y), the slab from `exterior_m`, the roof from `roof` + `eave`/`ridge`, and openings from `doors[]` (`at_xy`, `clear_width_m`, `clear_height_m`, `normal`, `leaf`) and `windows[]`. Place the building in the package by `package_position`. The OBJ is a reference to compare bounds against, not a production asset.
2. Name objects using the existing convention (one object per component, `bm_component` from `component-specs-v46.json`).
3. Runtime anchors: `doors[].normal` is a unit vector from `between[0]` into `between[1]`. Open thresholds have `leaf: "none"`, which matches the infra `door: {leaf: "none"}` rule.

**Blender tests still required (not run here):**
- **Phase packages.** Import each package OBJ and check that its bounds equal `exterior_m` within 0.05 m. Run the bmprod floating and intersection checks with 0 unclassified rows, the route test from each `experience.entrances[]` to every room at 0.3, 1.0 and 1.7 m, and a LOD-0 triangle budget per consumer.
- **Oak (P1).** Rebuild `110622d`, run bmprod `inspect_master` (0 geometry errors), confirm 26/26 door crossings clear in the Spatial probes and 0 zero-area faces, and render the 13 Cycles views.
- **Majestic (P2/P4).** `python -m bmprod run majestic-studios` on `c301e53`. Expect ≤ 3 floating objects and about 175 intersecting pairs, matching the classes in `models/majestic-studios/qa/v42_findings.json`. Send every warning row (all checks, not only floating).
- **Living Water (P2/P4).** `python -m bmprod run living-water`. Strict preflight must pass with the runtime glass (no transmission or IOR), and the missing-floor-definitions waiver must be removed. Send every warning row.

## How the Worlds owners can use it

`packages[].experience` gives the arrival sequence, entrances with outward normals, accessible routes (objective: ≤ 5 % running slope), room connections, stairs and lifts, cameras (position, target, FOV), landmarks, interaction opportunities and education anchors (topic id + anchor point + component). These are design-side hints in the package frame. They create no game identity, mission record or award, and no `worlds-residence/*` crosswalk.

## Unchanged and still open

D1–D6, RV-FOUNDERS-COUNT, RV-WATER, RV-RESORT-CAPACITY, RV-STUDIOS-SCALE, RV-TEMPLE-USE, RV-LIVING-WATER-ID, RV-HQ, the bench-clipping items, and every parcel, acreage, water, wildfire, geotechnical and entitlement question. Sensitive cultural locations are not published.
