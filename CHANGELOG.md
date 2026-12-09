# Changelog

## Unreleased: siting study and game map (B6, proposal)
- `scripts/siting_study.py`: every parcel's building ground (117 sites: 52 benches 2 ac+, 65 pads) scored for each of the 16 scorable programs on 23 recorded factors with recorded weights and gates, then a joint placement with neighbour terms. Verdict per program against `sites.geojson`: 4 keep (A, D refine, H, L), 7 flag (C, E, F, J, K, O, P), 5 move (B, I, M, N, Q); G gated, R protected. Outputs in `analysis/siting/` and `twin/data/siting.json`; write-up `docs/analysis/siting-study.md`.
- Twin: optional layers *Siting study → Proposed anchors* and *Game zones*, a **Game** tab (honest state ladder, quests on land facts, phases as chapters), deep links `#from= #zone= #quest= #view=` and an arrival card for the Playground globe and Lemuria Worlds. The twin loads as before without `siting.json`. Design: `docs/plans/gamified-map-design.md`, screenshots in `docs/plans/siting-shots/`.

## 0.3.0 — 2026-12-06 (T2 twin)
- Circulation: 20 m grade segments for roads and drives with accessibility and fire-apparatus classes; arrival → ceremonial bench route tests at 8.33 / 12 / 20 %.
- Conceptual water mains from active ranch wells and microgrid feeders from the K hub; unresolved water marked for B and Q.
- Landscape pieces: fields, orchards, healing gardens, village plaza, mineral pool, studio backlot. Porches, chimneys, furnished interiors.
- Twin: Data tab (frame error, sources, open questions), new layers, batched rendering (Phase 3: 630 → 94 draw calls, 3.0 → 1.4 M triangles), `#perf` readout.
- `pack.json` 0.3.0: reconciliation `fire-access-limit`, `water-source`, `hub-distance`. See `docs/plans/T2-twin-done.md`.

## 0.2.0 — 2026-12-06 (T1 twin)
- The living twin: `twin/index.html` + `twin/data/` — fly and walk the ranch on the 3DEP ground, four scenarios (Today, Phase 1 Tier 1, Phase 2 Tier 2, Phase 3 Tier 3), enterable buildings with room plans, inspect any ground or building, layers for land record, hazards, water, ecology and infrastructure, community notes (shared and live presence when published as a Claude artifact). See `docs/twin.md`.
- New layers: `drainage.geojson` (B4 first pass), `walkable.geojson` (B1 first pass), `sites.geojson` (B6 first pass), `structures.geojson` and `scenarios.json` (B8 conceptual massing, proposal).
- `pack.json` 0.2.0: new layers, `twin` entry, structures rule, reconciliation `landslide-benches` and `existing-structures`. `pack-layers.json` +4 drawables. `contract.json` twin bundle contract.
- `check_pack.py`: e-mail pattern needs a letter after the dot; `.bin` grids skipped as binary.

## 0.1.0 — 2026-09-27 (B0 survey)
- Pack skeleton in the sulphur-mountain-world conventions: `pack.json` (schema 1), `contract.json`, `pack-layers.json`.
- County record: 63 parcel rings + study attributes, roads, zoning + overlays, hazards, water/energy, habitat/culture; `parcels.csv` (74 columns).
- Ground: USGS 3DEP terrarium tiles z13–16 (209 tiles); 5 m grids dem / slope / aspect / hillshade / landforms / benches with display rasters; 100-ft contours; bench polygons.
- Proposal: 18 program territories A–R (`program.geojson`) and anchor points (`vision.geojson`) from the first-pass allocation of the concept boards. No structures.
- Docs: land & program framework (PDF + markdown), program allocation, entitlement ladder (Sec. 8105-4 OS column), parcel table, positioning, roadmap B0–B9, agent brief, data sources, concept-boards note.
