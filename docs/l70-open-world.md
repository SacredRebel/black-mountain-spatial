# The open world (L70-01)

The twin at `twin/index.html` is still the one map. This adds a way to find a place, travel to it, go inside and come back.
From the air: **Places**, then **Ride, drive or get a route**. On foot: **Explore** in the dock. (The first view keeps to eight controls, as M1 asks.)

## What is where

| part | file |
|---|---|
| route finder, movement grid | `twin/world/router.mjs` (no page needed, tested in Node) |
| car, bicycle, horse, wing | `twin/world/travel.mjs` |
| the horse | `twin/assets/horse.glb` ← `scripts/l70/build_horse.mjs`, from the Rocketbox horse (MIT) that Lemuria Worlds uses |
| architecture gallery | `twin/world/gallery.mjs` |
| panel, journey, compass, layers | `twin/world/index.mjs` |
| network, places, arrival points | `twin/data/open-world.json`, `twin/data/open-world-grid.png` ← `scripts/l70/build_open_world.py` |
| steep faces, gullies, rocks, streams | `twin/data/open-world-land.json` ← `scripts/l70/build_land_features.py` |
| gallery designs | `twin/data/open-world-gallery.json` ← `scripts/l70/build_gallery.py` |
| possible old tracks | `track-candidates.geojson` ← `scripts/l70/find_track_candidates.py` |

`twin/index.html` changes in four small places: a hook for travel, a hook for the gallery, a switch that hides concept sites, and the import.
If `twin/world/` fails to load, the map works as before.

## Identities and status

Every place has a stable `uid`: `bmr:structure:b001`, `bmr:site:s-l66-mw-06`, `bmr:existing:…`. Structure ids are those of `structure-registry.json`.
Status is one of **existing**, **proposed** or **concept**. No place is marked approved, because no approval is on record.

## What a route means

Every stretch has a kind: highway, road, existing track, existing trail, proposed drive, proposed path, or open ground with no path.
Routes are mapped, not walked. Rights of way are not confirmed. "Gentlest way" lowers the steep length; it is not a certified accessible route,
because surface, width and side slope are unknown. Horses are kept to the track on conservation and wet ground; cars and bicycles are kept to roads, tracks and drives.

## The horse
The body, skeleton and coat are a Microsoft Rocketbox model (MIT, notice in `twin/assets/HORSE-LICENSE.txt`). The script smooths the skin, grows mane and tail in strands, fits saddle, pad, girth and bridle to the body, and makes idle, walk, trot and canter. It needs a `lemuria-worlds/app` checkout with its packages and built `horse.glb`; the same input gives the same file.
The distance covered sets the step, so hooves do not slide. Until the file arrives, or if it cannot, the visitor goes on foot.

## The visitor's character
`twin/visitor.mjs` reads the v1 `#character=` card that Playground and Lemuria Worlds send, and keeps it in this browser (`bmr-character-v1`: body, colours, look; never sent). `visitorModel()` picks the same body Worlds shows:

- a chosen body (Aarav or Ananya) in its colours;
- a linen look, sent as `outfit: lemurian-linen-…` and loaded from Lemuria Worlds;
- the simple figure, when that was chosen;
- Aarav in his own colours, when nothing was chosen.

The body is about 4.7 MB. Phones load it only once the person walks or rides; with data saving on, or if it fails, the simple figure in the same colours stands in. A model someone imported into Worlds themselves cannot travel to the map.
`poseFor()` in `twin/world/travel.mjs` seats the person on each ride from where hands and feet belong.

## Open questions

- **63 or 64 parcels.** The county's live record holds 63, the same as this pack. No parcel number for a 64th is known, so none is drawn (`parcel-64`).
- **Size.** 63 parcels come to 3,380.2 acres on the roll and 3,366.2 mapped (13.6 km²), not 3,600 (`acreage-3600`).
- **35 miles of trails.** 21.7 miles are mapped. The lidar search adds 39 leads, 8.3 km; it finds again 47 % of the hillside tracks already mapped, so it misses some and may include terraces and fuel breaks.
- **Lake.** USGS records one 3.5-acre reservoir. It is the mapped pond. No larger lake is drawn.
- **Soils.** Soil names are in `parcels.csv`; soil outlines are not in the pack yet.
- **Rocks.** The outcrops are measured from the lidar; the single stones on them are drawn by hand.
- **Ground.** The far 10 m and 20 m grids still carry the half-metre shift corrected in the close-up squares. It cannot be seen at that distance.

## Checking it

```
BMR_TMP=<cache> python scripts/l70/verify_terrain.py report.json      # every ground square, everything standing on it
node --test tests/*.test.mjs                                          # includes l70-router
export PW_ROOT=<folder with playwright and three@0.170> SPATIAL_EVIDENCE=<out>
export WORLDS_ROOT=<lemuria-worlds>/assets/export                     # its built models; without them 66 buildings show the plain block
for i in 0 1 2 3; do node tests/l70-traversal.mjs $i 4 & done; wait; node tests/l70-traversal.mjs merge
for w in 375 820 1366; do node tests/l70-journeys.mjs $w & done; wait
```

The traversal travels to each of the 163 enterable buildings and the ten masterworks, goes in, visits each floor, and comes out. Where a building's
own rooms are in Lemuria Worlds, it checks the link and does not open the page. Results: `evidence/l70/`.
