# T1 — the living twin (first passes of B1, B4, B6 and B8)

**Agent B — the land (Black Mountain)** · `SacredRebel/black-mountain-spatial` · 2026-12-06
**Authority:** the ground and record layers are as read; drainage and walkable are derived; sites,
structures and scenarios are `proposal` — conceptual massing for discussion.

## Why this phase

The next objective is a geographically grounded, walkable Black Mountain where the community can switch
between the land as it is and alternative futures, enter proposed buildings, understand infrastructure and
ecology, and collaborate. That needs four roadmap phases at once, each to a first-pass depth: a walk
network (B1), drainage (B4), sites (B6) and massing (B8). The owner's go for B8 was given on 2026-12-06 for
conceptual massing shown inside named scenarios; `models/` stays empty of GLBs until there are designs.

## Delivered

| file | phase | what |
|---|---|---|
| `drainage.geojson` | B4 | 151 modelled streams (D8 on the priority-flooded 10 m DEM, ≥ 5 ha upslope), upslope area and size class |
| `walkable.geojson` | B1 | 187 road and private-street lines with length and steepest grade; the arrival → ceremonial bench walk: 1,459 m, 124.7 m climb, steepest step 29.5 % |
| `sites.geojson` | B6 | 18 territory sites: the bench used and its anchor, elevation and slope, the placement rule |
| `structures.geojson` | B8 | 185 conceptual buildings (type, scenario, footprint, storeys, height, pad, tier, fire / landslide / oak flags) and 17 access drives |
| `scenarios.json` | B8 | Today, Phase 1 (Tier 1), Phase 2 (Tier 2), Phase 3 (Tier 3) with metrics and assumptions |
| `twin/` | — | the walkable twin and its bundle (2.6 MB) — see `docs/twin.md` |
| `scripts/build_twin.py`, `scripts/twin_manifest.py` | — | generators; deterministic, no network |
| `scripts/check_pack.py` | — | e-mail pattern now needs a letter after the dot (a `three@0.170.0` pin is not an address); `.bin` height grids skipped like other binaries |

## Checks

| check | result |
|---|---|
| `python scripts/check_pack.py` | green — 29 layers, 19 drawables, 209 terrain tiles, 15 GeoJSON |
| every new feature carries `authority` + `evidence` | yes (gate) |
| buildings placed vs asked | 185 / 185 (solar overflows K into H and F) |
| buildings in the 100-yr floodplain, within 30 m of a modelled stream or wetland | 0 (placement rule) |
| habitable buildings in the Very High fire zone | all (27 / 84 / 163) — the whole ranch is VHFHSZ |
| habitable buildings on mapped landslide deposits | 1 / 25 / 51 — flagged in the twin |
| walk route steepest step | 29.5 % (rule: ≤ 30 %) |
| twin loads, desktop 1400 × 860, headless Chromium (SwiftShader) | no page errors; screenshots below |
| twin at 390 × 844 phone viewport | loads on the 20 m mesh, joystick walk, collapsed panels |
| interiors | entered the estate residence, retreat lodge and ceremonial dome; walls collide, level switch works |

Screenshots (`T1-shots/`): `today.jpg`, `phase2-ceremonial-bench.jpg`, `phase3-valley.jpg`,
`inside-estate-residence.jpg`, `inside-retreat-lodge.jpg`, `guided-walk.jpg`, `scenario-metrics.jpg`,
`phone-390.jpg`. Not checked: real phones, a headset, a GPU browser (SwiftShader only).

## Scenario metrics (cumulative)

| | Phase 1 | Phase 2 | Phase 3 |
|---|---|---|---|
| buildings | 33 | 99 | 185 |
| dwelling units / lodging keys | 20 / 0 | 35 / 42 | 99 / 142 |
| floor area | 115,367 sf | 352,453 sf | 727,123 sf |
| new drives | 2.05 km | 9.86 km | 9.86 km |
| new impervious | 5.5 ac | 23.3 ac | 29.6 ac |
| fuel modification (100 ft) | 34.1 ac | 117.6 ac | 189.6 ac |
| oak woodland inside it | 0.7 ac | 7.8 ac | 10.5 ac |
| water demand | 8,400 gpd | 27,700 gpd | 65,400 gpd |
| daily trips | 189 | 924 | 2,542 |

Planning placeholders, not engineering; the assumptions are in `scenarios.json`.

## Notes

- Vegetation is WHR 2008 (pre-Thomas Fire), so the trees the twin scatters in oak and riparian polygons are
  indicative. B3's canopy model replaces them.
- The drape is derived cartography, not imagery. Streaming the county 2025 aerial onto the twin is an engine
  step (the URL is in `pack.json` → `imagery`).
- The DEM has edge-fill streaks along its south and west margins (outside the ranch, inside the 300 m pad).
- The walk route runs cross-country; it does not yet prefer the ranch roads (`on_road_m` 0). B1 proper
  builds the full walk graph from the fire roads and private streets.
- Existing buildings are not in any county layer; Today shows none (`reconciliation.existing-structures`).

## Asks for the architect

1. **Engine.** The twin is a self-contained preview so the community can use it now. The same layers
   (`structures.geojson`, `scenarios.json`, `drainage.geojson`, `walkable.geojson`, `sites.geojson`) are
   registered in `pack.json` / `pack-layers.json` for spatial-map; the building contract is in
   `contract.json` → `twin`.
2. **Worlds lane.** lemuria-worlds' Black Mountain twin (`app/src/worlds/black-mountain/`) says it is not
   georeferenced. This pack now offers a georeferenced bundle (`twin/data/twin.json`, schema 1) it can read
   by URL; its phase cards map to `phase1`–`phase3` here. Their lane decides; nothing here writes to theirs.
3. **Collaboration.** Notes written in the published twin are community input, not record. When a note
   becomes a decision, it lands in `edits.geojson` as a dated, attributed owner feature.
