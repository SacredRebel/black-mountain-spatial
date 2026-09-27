# Consuming the pack

Load `pack.json` for the frame and layer index, `pack-layers.json` for drawables, `contract.json`
for the field promises. Five worked examples with **real published numbers**.

## 1. Load the manifest

```js
const pack   = await fetch('pack.json').then(r => r.json());
const layers = await fetch('pack-layers.json').then(r => r.json());
const slope  = layers.layers.find(L => L.id === 'slope_classes');   // image drawable
const prog   = layers.layers.find(L => L.id === 'program');         // geojson drawable, style_by "letter"
```

## 2. Place a raster from `bounds_lnglat`

`bounds_lnglat` is `[west, south, east, north]` in EPSG:4326; stretch the PNG into that rectangle
(equirectangular is fine at this scale). Every grid shares `[-119.246337, 34.403138, -119.178308, 34.4452818]` — 1251 × 935 px. PNG row 0 is north.

## 3. Decode a value

Uint16 greyscale; `65535` is nodata: `value = value_min + (pixel / 65534) * (value_max - value_min)`.

Worked example from `analysis/grids/dem.json` / `dem.png`:

| | |
|---|---|
| png_row, png_col | 400, 600 |
| pixel | 17970 |
| decoded | **379.962 m** |
| npz row `i = nrows − 1 − png_row` = 534 | **379.960 m** (Δ < 0.02 m, the 16-bit step over a 700 m range) |

## 4. Read a territory

`program.geojson`: each Feature is one program element. `letter` (A–R) and `id` match
`vision.geojson` and Map 7; `parcels[]` are the APNs; `permit_path` is the ordinance reading.
Style by `letter` with the legend in `pack-layers.json`, or by `color` carried on the feature.

## 5. Sample the ground

`terrain/{z}/{x}/{y}.png`, terrarium: `elevation_m = (R * 256 + G + B / 256) − 32768`, z13–16.
`scripts/terrain.py` does this from Python (`elevation_lnglat(lng, lat)`), falling back a zoom
when a tile is missing.

## Frame round-trip

```
origin_lng = -119.246337, origin_lat = 34.403138
metres_per_deg_lng = 91946.072, metres_per_deg_lat = 110929.688
east_m = 3000, north_m = 2000
lng = origin_lng + east_m / metres_per_deg_lng = -119.21370917877017
lat = origin_lat + north_m / metres_per_deg_lat = 34.4211674386116
```

Invert with the same constants to recover east/north within float noise.
