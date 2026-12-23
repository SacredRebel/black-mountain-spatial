# L70: ten sacred residences

Concept. Not surveyed, engineered, approved or entitled. Models of the L63 sacred residences that were still plain blocks on the map.
The plans are L63's (`../l63/concepts_l63.py`) and are unchanged; the furniture is new.

| File | What it is |
|---|---|
| `export_residences.py` | Turns the L63 plans into building sources. `--check` proves the files are reproducible. |
| `worlds-source/` | One source per home: rooms, walls, doors, stairs, roofs, furniture, and what was simplified. |
| `models/` | A near `.glb` and a far `-lod1.glb` per home, built by Lemuria Worlds. Metres, ground at 0, origin at the centre of the walls, front door towards +Z. The walk-in data is in the near model's `interaction` node. |
| `manifest.json` | SHA-256, triangles, bytes, footprint and height against the L63 site, walk-in counts, source commits. |
| `proposed-placements.json` | Proposed map rows. Nothing reads this file. |
| `deliver.py` | Writes the three above. With `--apply` it also writes the rows into `twin/data`. |
| `worlds-integration.patch` | The register, district name and test counts Lemuria Worlds needs when the rows go live. |

## Not ready for the map
- **L63-SG-05 Vesica House: no model.** As drawn, both doors of the lens hall and the kitchen's outside door open into closed pockets where the wings touch, and no outer room has a window to open air. Fixing that changes the plan.
- **L63-SG-12 Spiral Ramp Observatory: model, but no map row.** Its spot was checked for a 12 m building. With the ramp the floor is 16.8 m, and anything much over 12 m there reaches ground mapped as landslide or liquefaction zone. Its upper floor also has no door or window as drawn, so it is closed and the ramp is not walkable.

## Worth knowing
- L63-SG-10 Pentagonal Tower House is 10.8 m (35.4 ft) with its raised floor, just over the 35 ft exception. The map's check rounds to 35 and says "cannot tell". Its stair is steep: 180 mm risers on 175 mm treads.
- L63-SG-08 Sunflower Pavilions stands at the 33.3% slope limit. A few centimetres more floor would fail the check.
- L63-SG-03: the front door was drawn on the courtyard wall, on top of another door. It is on the living hall's outer wall here.
- Two doors moved about half a metre along their own wall so a person can pass (L63-SG-08 studio, L63-SG-10 bath). Each source lists its simplifications.

## Putting it live (Paul's side)
1. Merge the Lemuria Worlds branch and publish it, so the model addresses answer.
2. Here: `python3 deliver.py <lemuria-worlds checkout with models built> --apply`.
3. In Lemuria Worlds: apply `worlds-integration.patch`, point `CIVIC_SITES` in `build-living-earth.mjs` at the new `placements.json` (commit and SHA-256), run `npm run assets`, then `node scripts/structures.mjs <this checkout>`.
