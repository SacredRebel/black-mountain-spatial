# Changelog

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
