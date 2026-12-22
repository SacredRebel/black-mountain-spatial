# L61: architecture for a living Earth civilization

L06 architecture lane. Concept design for founder review. Nothing here is approved, placed, permitted or engineered. The owner keeps integration authority. L58, L59 and L60 files are unchanged.

## What is new

| Part | Result | Files |
|---|---|---|
| Identity | 47 drawing types, 67 instances, 10 founding estates, 10 game residences, 199 twin structures. No game residence is a founding estate. No structure is assigned to a drawing. | `identity-crosswalk-l61.json` |
| Geometry audit | The L59 and L60 export left out gable ends, fascias, glass roofs, oculi and porch posts. 103 geometry errors found. | `geometry-audit-l61.json` |
| Corrected geometry | `production-l61.json` for all 47 types; 174 logged corrections; 2 errors left, both one founder decision (D21). | `production/`, `production-index-l61.json`, `takeoff-l61.csv` |
| Corrected plans | 55 sheets with changes in red, 47 DXF | `drawings/buildings/` |
| Gardens and yards | 27 grounds for 9 estates, 7 farm and 11 community packages: garden plan, planting plan with schedules, section, DXF, geometry | `gardens/`, `drawings/<package>/` |
| Interaction | Room use, doors, stairs, daylight, measured accessible routes, education stops, and the exact node Lemuria Worlds reads | `production/**/interaction-l61.json` |
| Worlds test | The real Worlds explorer code walks 545 of 552 rooms; 47 of 47 front doors open | `worlds-walk-l61.mts`, `worlds-walk-l61.json` |
| World Builder | 24 parametric components for the existing builder; draft v1 contract unchanged | `world-builder/` |
| Design language | One page of rules, each tied to a check | `DESIGN-LANGUAGE-L61.md` |
| Originals | 12 Blender renders read from Drive and 5 L06 Oak images regenerated; all 17 match the hashes in lemuria-life#33 | `visual-ledger-l61.json` |
| Review page | Walk-through of 34 places drawn from these files, for founder review only | `review/` |
| Codex | Hashes, materials, dimensions and what to deliver back | `codex-handoff-l61.json` |

## Rebuild and test

```
python3 production_l61.py && python3 interaction_l61.py && python3 sheets_l61.py
python3 build_gardens_l61.py            # exits 1: two enclosed courts, D22 and D23
tsx worlds-walk-l61.mts                 # exits 1: 7 rooms, listed below
python3 identity_l61.py && python3 handoff_l61.py && python3 review_scenes_l61.py
python3 -m pytest -q test_l61.py
tsx --test world-builder/lemuria-components.test.mjs
```

## What is not solved

- Forest Sanctuary: two loft stairs do not work as drawn (D21). Six of the seven unwalked rooms are there.
- Earth Sanctuary, guest suite 1 bath: passes the 0.85 m drawing check but is too tight for the game's route grid.
- 52 rooms sit above a half-turn stair. Worlds' guided tour handles one flight at a time; the test chains its own functions. Request to L07.
- Wall colliders leave 1.25 m at doors so the game's 0.25 m route grid finds them. Real door widths are unchanged in `doors[].width`.
- Aqua's pool court and Signature's ceremonial garden are reached only through the house (D22, D23).
- L60 elevations and sections are not redrawn; they stay valid except at corrected roofs and openings.
- Three retreat cabins about 300 m away, Majestic, energy, trail and restroom buildings have no grounds drawn.
- Checks are concept design rules on a 5 to 10 cm grid, not a code review. Structure, fire, geotechnical, water, pool safety and accessibility need professionals.
- White Buffalo Temple and Wisdom Center: consultation only, nothing designed. Placement, D1 to D20 and Oak's lineage stay open.
- No Blender was run in this lane. No render of the nine other estates exists yet. The Codex .blend masters were not found.
