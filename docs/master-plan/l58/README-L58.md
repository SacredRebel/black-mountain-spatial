# L58: Lemuria architectural language, complete drawing sets, defects

Architecture lane (L06, Claude). Branch `l58/arch-language-drawings` on V46 `9b17b425`. This is internal review material. It claims no founder or owner approval, no placement, no permit path and no Blender run.

## What is here

| Path | What it is |
|---|---|
| `models/lemuria-language/lemuria_geometry.py` | The language as mathematics: a 0.6 m Fibonacci module, golden series, vesica, seed and flower of life, hex lattice, octagon cut from a square, golden rectangle and spiral, mandala rings and spokes, regulating-line analysis, and the sun and overhang rules for latitude 34.45° N. It uses the standard library only. |
| `models/lemuria-language/lemuria-language.json` | The principles, archetypes, parameters and cultural notes, plus the claims policy: no healing or energetic effect is claimed. |
| `docs/master-plan/l58/drawing_engine.py` | One polygon model per building. From it come every level plan (walls, doors with swings, windows, room tags, dimension chains and indicative furniture), the roof plan, four elevations, two sections and a geometry overlay per level. It also writes room, door and window schedules (CSV and JSON), the structure concept, the preliminary services strategy, material and WUI specs, the accessibility summary, an R12 DXF and the stacked-door list. |
| `docs/master-plan/l58/prototypes_l58.py` | Three unplaced studies organised by geometry: a hexagonal meditation pavilion, a seed-of-life healing cluster and an octagonal council house. |
| `docs/master-plan/l58/build_all.py` | Regenerates everything: `python3 docs/master-plan/l58/build_all.py --pdf` (rsvg-convert binds the PDFs). |
| `docs/master-plan/l58/drawings/` | 24 packages, 37 building types drawn and 57 buildings covered (identical types, such as cabins, are drawn once and listed as instances). Each package also has an L-101 landscape sheet and a bound PDF set. |
| `docs/master-plan/l58/concept-register-l58.json` | The collection reconciled against the founder vision and the modelled quantities (34 concepts). |
| `docs/master-plan/l58/codex-handoff-l58.json` | Rebuild rules and acceptance criteria for L08 Codex, by type and instance. |
| `docs/master-plan/l58/regulatory/` and `regulatory-matrix-l58.json` | L06.6 Ventura County research, checked 2026-12-18, with 28 sources and a `not_verified` list. `regulatory_l58.py` maps every concept to its OS use rows and tier, and checks each drawn building's height against the OS height standard. |
| `models/living-water/build_living_water.py` and `living-water.floors.json` | Floor definitions for Living Water. |
| `docs/master-plan/l58/test_l58.py` | 7 checks, including negative cases. |

Sources are pinned and were not modified: `phase1-massing-v46.json` and `phase2-designs-v46.json`. All room areas, ids and door ids are carried through unchanged, and the test checks this.

## Status of each drawing type
- **Plans, sections, elevations, roof plans and schedules** are computed from the same model. A section cannot disagree with a plan.
- **Furniture** is an indicative layout. 865 items are placed with 0 conflicts with door approach zones. 66 items did not fit and are listed in each `drawings.json`.
- **Structure, services, materials and landscape** are design objectives. A licensed engineer, an MEP engineer, a CASp and the fire authority must verify them.
- **Gated, not drawn:** the Oak Sanctuary (D1 and D2), the nine estates (D2, D3 and D4) and the Temple and Indigenous Wisdom Center (tribal consultation).

## Defects
- **Partner Hall cross-floor hit.** Root cause found. The hall has 8 doors that share plan position with a door on the other floor. `door_schedule[].z_m` and `stacked_doors` now give consumers the height filter. The plan is unchanged.
- **Living Water floor definitions.** Living Water is an open pavilion, so its enclosed area is 0 m². There are three annular floor zones of 13.3, 230.5 and 106.2 m² (350.0 m² in total). They are in a hidden `Floor definitions` collection that no export includes. The mock-bpy QA run shows 17 non-info floating findings and 393 intersection pairs, the same as before the change. Removing the production waiver is for the V34-B lane to do; the proposal is in `living-water.floors.json`.
- **Retreat lodge guest keys** (new review item L58-RV-LODGE-ENSUITE). The V46 schedule has 24 keys of 31.5–42 m² with no en-suite bathroom rooms. The next lodge revision should carve them out within each key's area.
- **Gated, not changed:** Oak R4 vs R10, the Oak powder-room door at 0.80 m (OAK-C9), narrow widths and Majestic component consistency. All four need D1 or the Blender warning rows (P4).

## Regulatory coordination (research, not a legal determination)
**Corrections to the repo documents.** These are not edited here, because those documents belong to other lanes:
- The NCZO edition is now 11-17-26.
- A permanent filming facility is **not** an OS use. Majestic Studios as a permanent campus is therefore Tier 3.
- Solar and wind generation need a PD; battery storage needs a CUP.
- Commercial wireless facilities need a CUP.
- "63 lots" is an upper bound until each lot has a Certificate of Compliance.
- SR-150 is eligible as a scenic highway but not designated.
- Tree protection covers sycamores as well as oaks.
- CBC Ch. 7A is replaced by Title 24 Part 7 (the WUI Code).
- The Ojai Valley Area Plan sets 5 % building coverage.

**Effect on the L58 work:**
- The **council house** and the **meditation pavilion** can be built only as accessory buildings within a retreat CUP, or the meditation pavilion as a building in a natural park (PD). Assembly and worship are not OS uses.
- 13 building types are flagged on height. The OS limit is 25 ft, 35 ft with 15 ft side setbacks, and 15 ft for accessory buildings.
  - **Majestic stage B, at 14.4 m, exceeds 35 ft.**
  - Others need the 35 ft exception or the height a permit allows.
  - The private stable, hay barn and research shed exceed the 15 ft accessory limit unless they are treated as principal agricultural structures. Sec. 8106-7.4 has not been read.

**Not verified:** VCFD road and water standards, each parcel's FHSZ class and zoning suffix, Zone 0 from a primary source, and Sec. 8107-1.7 and Sec. 8107-50.
