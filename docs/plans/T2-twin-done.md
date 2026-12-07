# T2 — the living twin, second pass (V13 batch 3 + batch 5 for Black Mountain)

**Agent B — the land (Black Mountain)** · `SacredRebel/black-mountain-spatial` · 2026-12-06
Builds on T1 (merged, `a59f231`). Nothing outside this repository was changed: no Worlds, Playground or
shared-contract code. `contract.json` changes are additive (`pack_version` 0.3.0).

## What changed

| area | change |
|---|---|
| circulation (B1) | 5,047 grade segments (20 m) over 48.3 km of mapped roads and every proposed drive, each with a walking-accessibility class (≤ 5 / 8.33 / 12 / 20 %) and a fire-apparatus class (≤ 10 / 15 / 20 %). Route tests from the arrival lot to the ceremonial bench at 8.33 %, 12 % and 20 %. |
| fire access | per drive: share of length steeper than 10, 15, 20 %. Classes use the California Fire Code Appendix D default (10 %); the governing Ventura County code could not be retrieved, and the twin says so wherever it shows them. |
| water & energy | conceptual water mains from the nearest **active DWR well on a ranch parcel** (9 of them) to each cluster's tank; clusters with none within 1.5 km are marked unresolved (B, Q). Microgrid feeders grown as one network from the K hub, each cluster joining the nearest point already on it. |
| agriculture, wellness, village, studios | new landscape pieces on the ground: 6 market-farm fields and 2 orchards (Phase 1), a mineral pool, 3 healing gardens, the village plaza (Phase 2), the studio backlot (Phase 3). They clear trees where they sit and are not counted as impervious. |
| architecture | porches on every home type, chimneys on estate residences and chalets; furnished interiors: living rooms (sofa, table, rug), kitchens (L-counter and island), dining (table and chairs), bedrooms (bed, side tables, wardrobe), baths, studies. |
| data honesty | a **Data** tab: coordinate frame and its measured error (≤ 3.15 m east–west), heights, boundary status, every open question from `pack.json` → reconciliation, the unresolved water clusters, circulation findings and caveats, sources with dates and licences. |
| rendering | far buildings batched into one mesh per scenario and material, with a per-building hide flag so a walk-in interior replaces exactly its own shell; the layer canvas blended inside the terrain shader (one mesh instead of two); tree canopies at 20 triangles. `#perf` shows fps, draws, triangles, memory, time to ready. |

## Findings the twin now shows

- **No step-free route** from the arrival lot to the ceremonial bench stays under 8.33 % on the 10 m grid. At ≤ 12 % one exists (2,272 m); at ≤ 20 %, 1,542 m. No mapped road links the two, so every route is cross-country until a path is built.
- Of the 48.3 km of mapped roads and private streets: 55.8 % ≤ 5 %, 14.6 % 5–8.33 %, 12.1 % 8.33–12 %, 12.3 % 12–20 %, 5.1 % steeper.
- Proposed drives: 39.5 % of Phase 1 drive length is steeper than 10 % (4.6 % steeper than 15 %); by Phase 2, 56.1 % / 20.6 % / 3.8 % (> 20 %).
- Water: the B (earth village) and Q (research) clusters have no active ranch well within 1.5 km. Yield and water rights are unknown for all nine wells.
- Energy: the K hub is ~6 km from the valley clusters; Phase 1 needs ~7.5 km of feeder to run them from K. Per-cluster solar first may be the better step (`reconciliation.hub-distance`).

## Measured (headless Chromium, SwiftShader software GL)

| | T1 (`a59f231`) | T2 | change |
|---|---|---|---|
| draw calls, Today, overview | 25 | 24 | |
| draw calls, Phase 1 | 137 | 51 | −63 % |
| draw calls, Phase 2 | 360 | 85 | −76 % |
| draw calls, Phase 3 | 630 | 94 | −85 % |
| triangles, Phase 3 overview (desktop) | 3.02 M | 1.36 M | −55 % |
| triangles, Phase 3 (phone, 20 m mesh) | — | 0.41 M (80 draws) | |
| scene objects | 1,182 | 331 | −72 % |
| geometries in memory, Phase 3 | 602 | 62 | |
| transfer (all files) | 2.32 MB | 2.71 MB | twin.json +0.4 MB for grades and utilities |
| time to interactive (local server) | — | 1.16 s desktop, 0.63 s phone viewport | |

Frame rate in SwiftShader (1–9 fps) is CPU rendering and says nothing about real devices; the counts above
are device-independent. **Not measured:** real phones, a GPU browser, physical XR. Simulated XR was not run.

## Checks

| check | result |
|---|---|
| `python scripts/check_pack.py` | green — 29 layers, 19 drawables |
| placed vs asked | 199 / 199 |
| page errors, desktop 1400×860 and phone 390×844 | none |
| hidden shell when entering a building | estate residence: interior shows, exterior shell gone, collisions hold |
| ground pieces | fields, orchard, plaza, pool, gardens render on the terrain; trees cleared beneath |
| layers | walking grade, fire grade, water, power, route tests, unresolved markers draw and follow the scenario |

Screenshots (`T2-shots/`): `phase3-valley-batched.jpg`, `circulation-water-power.jpg`, `data-panel.jpg`,
`estate-kitchen.jpg`, `phone-scenario.jpg`.

## Still open

- Thomas Fire 2017 perimeter (CAL FIRE FRAP) — this environment cannot reach the service; `reconciliation.thomas-fire`.
- Existing structures (B7), survey of record, canopy model (B3).
- Masterplan imagery and architectural references: the concept boards are not kept in this repository by
  decision (`docs/concept-boards.md`); no reference imagery was recovered or added. Building forms stay
  generic and labelled conceptual.
- Fire-access limit and the exceptions VCFD would grant.

## Asks for the architect

1. The V13 brief asks for coordination before shared contracts change. This pass added only to this pack
   (`contract.json` → `twin`, `pack.json` layers); nothing in Worlds or Playground was touched.
2. Worlds production-deployment verification (V13 batch 5) belongs to the Worlds lane; not diagnosed here.
