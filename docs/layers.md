# Layers — consumer contract

Every `pack.json` layer carries `kind`, `authority`, `evidence`, `units`. Grid rasters are plain
`ncols × nrows` 16-bit greyscale PNGs (`row_order: north_to_south`, `nodata: 65535`) with a
sidecar JSON; decode with `value = value_min + (pixel / 65534) * (value_max - value_min)`. The
`.npz` arrays (where committed) put **row 0 at the south**; the PNG puts row 0 at the north:
`png_row = nrows − 1 − i`. All grids share one frame: 1251 × 935 cells of 5 m from the pack
origin; `analysis/grids/index.json` has the bounds.

| layer | what | units | evidence | how to read |
|---|---|---|---|---|
| `county` | 63 parcel rings + study attributes; county roads; private streets | geometry | measured | GeoJSON, `layer` = parcel \| road |
| `survey` | empty until a survey exists | geometry | measured | GeoJSON |
| `zoning` | zone designations; overlays by `kind` (HCWC, DKS, TRU, SRP, SOAR, SCENIC) | geometry | measured | GeoJSON, `layer` = zone \| overlay |
| `hazards` | fire history (`year`), fire severity, landslides, seismic zones, floodplain, faults, fire stations | geometry | measured | GeoJSON, `layer` |
| `water` | surface water, wetlands/ponds (`kind`), water wells (`status`), oil/gas wells (`api`, `status`), 66 kV line, Casitas boundary, groundwater basin | geometry | measured | GeoJSON, `layer` |
| `habitat` | vegetation (`group`, `whr_type`, 2008), critical habitat (`species`), archaeological sensitivity (`class`), ridgelines, cultural points | geometry | measured / modelled | GeoJSON, `layer` |
| `benches` | contiguous ground < 20 % slope, 2 ac + | acres | modelled | GeoJSON polygons |
| `contours` | 100-ft contours (`index` every 500 ft) | ft | measured | GeoJSON lines |
| `program` | 18 territories A–R with lots, parcels, acres, permit path | geometry | derived, **proposal** | GeoJSON polygons |
| `vision` | one point per element at its anchor parcel | geometry | derived, **proposal** | GeoJSON points |
| `edits` | owner corrections (`op`, `layer`) | geometry | derived, **owner** | GeoJSON |
| `parcels` | 74 columns per parcel + program | mixed | measured / modelled | CSV |
| `dem` | ground elevation | m | measured | grid + npz |
| `slope` | slope | percent | modelled | grid + npz |
| `aspect` | downslope direction | deg from north | modelled | grid (PNG + sidecar) |
| `hillshade` | az 315 / alt 45 | 0–1 | modelled | grid (PNG + sidecar) |
| `landforms` | TPI class 1–6 | class | modelled | grid + npz |
| `benches_grid` | bench acreage per cell | acres | modelled | grid + npz |
| `terrain` | terrarium tiles z13–16 | m | measured | `terrain/{z}/{x}/{y}.png` |
| `imagery` | Ventura County 2025 aerial / USGS NAIP fallback | rgb | measured | streamed XYZ, never committed |
| `maps` | the seven study maps | image | modelled | JPEG plans, not georeferenced overlays |
| `models` | empty at v0.1 | — | — | by decision |

**Proposal layers.** `authority: proposal` (`program`, `vision`) are for discussion. They are not
measured ground, not sites, not entitlements, and must not feed defensible-space, water or
walkability computations as if they were structures.

Drawable layers (RGBA display PNGs + styled GeoJSON) are registered in `pack-layers.json` with
`bounds_lnglat`, `z` draw order, `opacity_default`, `style_by` and a legend of at least two stops
or categories.
