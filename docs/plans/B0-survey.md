# B0 — pack survey

**Agent B — the land (Black Mountain)** · `SacredRebel/black-mountain-spatial`
**Date:** 2026-09-27
**Authority of this document:** written survey and first data pack. No models built. Program
territories and points are **proposed**, not surveyed, not entitled.

This is the Black Mountain counterpart of sulphur-mountain-world's `C0-survey.md`. The pack
keeps that repository's schema (`pack.json` schema 1, frame formulas, raster contract, edits
grammar, `pack-layers.json` registry) so one engine walks both.

## 1. What each file is, and how `pack.json` ties them

| Path | Role | Authority |
|---|---|---|
| `pack.json` | Manifest: id `black-mountain`, frame, AOI, spawn, layer index, sources, reconciliation, rules | — |
| `county.geojson` | 63 assessor parcel rings + study attributes; county roads; private streets | county |
| `survey.geojson` | empty — no survey of record yet | **survey** |
| `zoning.geojson` | zone designations + HCWC / DKS / TRU / SRP / SOAR / scenic overlays | county |
| `hazards.geojson` | fire history & severity, landslides, seismic zones, floodplain, faults, fire stations | county / state / FEMA |
| `water.geojson` | surface water, wetlands & ponds, water wells, oil/gas wells, 66 kV line, districts, basin | county / DWR / USFWS / CalGEM |
| `habitat.geojson` | vegetation (2008), steelhead critical habitat, archaeology, ridgelines, cultural points | county / NOAA |
| `benches.geojson` · `contours.geojson` | building ground (< 20 %, 2 ac +) and 100-ft contours | derived |
| `program.geojson` · `vision.geojson` | 18 territories A–R and their anchor points | **proposal** |
| `edits.geojson` | owner corrections on top of the record | **owner** |
| `parcels.csv` | 74 columns per parcel + program letter | county / derived |
| `analysis/grids/` | 5 m dem, slope, aspect, hillshade, landforms, benches (uint16 PNG + sidecar; npz for four) | derived |
| `analysis/display/` | RGBA drawables listed in `pack-layers.json` | derived |
| `analysis/maps/` | the seven study maps (JPEG) | derived |
| `terrain/` | USGS 3DEP terrarium tiles z13–16 (209 tiles) + index | USGS / baked |
| `docs/` | framework, allocation, ladder, parcels, positioning, plans, brief, sources | — |
| `scripts/` | the generators | — |

**How they rank:** survey > county > derived > proposal. The county rings are the boundary
until a survey exists and are never used for siting. The record is never rewritten.

**`pack.json` also carries:** `frame` (origin −119.246337, 34.403138; metres per degree at
the origin), `aoi.bbox` (the rings padded 300 m — every grid and tile covers it), `spawn`
(the arrival lot 035-0-030-325 on SR-150, heading 180 — south, up the mountain),
`reconciliation[]` (no survey; TRU 606 vs 326 ac; Thomas Fire missing; vegetation 2008;
idle well; the concept's central lake), `rules[]`.

## 2. Exact structure of `vision.geojson`

```text
FeatureCollection
  features[]: Feature
    geometry: Point [lng, lat]        // EPSG:4326 — the anchor parcel's representative point
    properties:
      id             string   kebab-case, stable (from the program role)
      letter         string   A–R, matches program.geojson and Map 7
      name           string   display title
      type           string   residential | hospitality | wellness | creative | ceremonial |
                              agriculture | community | infrastructure | recreation | conservation
      mode           string   "vision" (nothing stands today)
      summary        string   why here / key constraints
      anchor_parcel  string   APN of the parcel with the largest bench in the territory
      authority      "proposal"
      evidence       "derived"
```

`program.geojson` carries the same `id`/`letter` on a Polygon/MultiPolygon (the dissolved
parcels) with `concept_lots`, `parcels[]`, `acres`, `ac_under20`, `bench_max_ac`, `color`,
`why_here`, `permit_path`.

## 3. The 18 territories (from the framework, Section 8)

| | element | concept lots | parcels | acres | gentle ground |
|---|---|---|---|---|---|
| A | Founders Estates | 01–10 | 030-335, -215, -125, -225 | 401 | 139 ac (bench 75) |
| B | Earth Village Pods | 11–22 | 350-065 … -255 (12) | 493 | 74 ac |
| C | Lemuria World Resort & Wellness | 23–25 | 030-095, -085 | 80 | 38 ac (bench 21) |
| D | Healing Campus | 26–27 | 030-105 | 40 | 18 ac |
| E | Retreat Center | 28–29 | 030-135, -185 | 80 | 13 ac |
| F | Majestic Studios | 30–33 | 030-055 | 40 | 39 ac (bench 39) |
| G | White Buffalo Temple & Indigenous Wisdom Center | 34–35 | 030-115 | 40 | 18 ac |
| H | Regenerative Agriculture | 36–39 | 030-065, -245 | 80 | 67 ac (bench 40) |
| I | Farm Community | 40–41 | 030-235 | 40 | 28 ac |
| J | Partner Campuses | 42–45 | 030-285, -295, -305, 350-125 | 167 | 47 ac |
| K | Energy & Tech Infrastructure | 46–47 | 350-055, -335, -045 | 84 | 22 ac |
| L | Lemuria Village (arrival) | 48–50 | 030-325, -345, -075 | 59 | 51 ac (bench 28) |
| M | Chalets / Ridge Retreat | 51–53 | 030-145, -155, -165 | 120 | 5 ac |
| N | Equestrian & Ranch Life | 54–55 | 030-175, -195 | 80 | 24 ac |
| O | Water & Recreation | 56 | 030-205 | 40 | 19 ac (3.1-ac pond) |
| P | Healing Gardens | 57–58 | 030-255, -265 | 89 | 10 ac |
| Q | Research & Demonstration | 59–60 | 350-035, -015 | 80 | 10 ac |
| R | Conservation Sanctuary | 61–63 | 020-010 + 16 Lion Canyon lots | 1,366 | 72 ac |

## 4. The frame (worked example)

    origin_lng = -119.246337   metres_per_deg_lng = 91946.072
    origin_lat =   34.403138   metres_per_deg_lat = 110929.688
    east 3000 m, north 2000 m  →  lng -119.213710…, lat 34.421168…   (contract.json)

Grids: 1251 × 935 cells of 5 m; `bounds_lnglat` in `analysis/grids/index.json`.
Terrain: z13–16 Web Mercator terrarium (`terrain/index.json`).

## 5. What B0 did not do (and why)

- No models — by decision ("skip houses and structures for now").
- No lidar trees — the county vegetation polygons stand in; a canopy model is B3.
- No walkable network — B1, from the road and fire-road centrelines plus the benches.
- No sun / wind / water grids — B4 and B5 port `land_layers.py` / `drainage.py` from
  sulphur-mountain-world to the 5 m grid.
- No survey — B7. The rings are honest about it in their properties.

Agent B never writes the atlas registry. Publishing `black-mountain` in the atlas and the globe
is the architect's step (B9).
