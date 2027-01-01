# Black Mountain Ranch — the world data pack

> **What this repository is.** Only Black Mountain: its land, its buildings and its map, a place inside the Lemuria game.
> The game itself is [lemuria-worlds](https://github.com/SacredRebel/lemuria-worlds): entrance, menu, characters, movement, keepers,
> portals and every other world. `twin/menu` and `twin/movement` are copies, made from there by script and never edited here
> (`app/scripts/menu-fingerprint.mjs` and `app/scripts/movement/fingerprint.mjs`, each with the path to this repository); a test fails when
> they differ. Lemuria Worlds also shows this map under its own address, `/black-mountain/twin/`; the map's own address keeps working.

63 assessor parcels · 3,380 acres · Ojai-Santa Paula Road (SR-150), Upper Ojai, Ventura County, California

This repository is one property's ground truth for the walkable world
([spatial-map](https://github.com/SacredRebel/spatial-map)): the county record of the land,
the ground it stands on, what constrains it, and what is proposed for it. The engine loads
`pack.json` by URL and renders the rest. One engine, one pack per property; the first pack is
[sulphur-mountain-world](https://github.com/SacredRebel/sulphur-mountain-world) and this pack
keeps its conventions (schema 1, the same frame formulas, the same raster contract, the same
edits grammar) so the same world can walk both.

Black Mountain is 360 times the size of Sulphur Mountain, so this pack starts one level up:
at the land — parcels, terrain, hazards, water, habitat, zoning and a first-pass program
allocation — and deliberately carried no structures at B0. Since 0.2.0 it carries **conceptual massing only**
(`structures.geojson`, `authority: proposal`) inside named scenarios; `models/` has no GLBs. The first product is the investor- and county-facing land framework in `docs/`;
the second is the ground the world walks on. Structures come when the owner says go
(`docs/plans/ROADMAP.md`, B8).

## What is in it

| file | authority | date | what |
|---|---|---|---|
| `pack.json` | — | 2026-09-27 | the manifest: frame, AOI, spawn, layer index, sources, reconciliation, rules |
| `county.geojson` | county | read 2026-09-27 | the 63 assessor parcel rings with the per-parcel study attributes (zone, slope, largest bench, wells, hazards, program letter), county road centrelines, the county private-street layer. The rings are the working boundary until a survey exists — never used to site a structure |
| `survey.geojson` | **survey** | — | empty: no survey of record transcribed yet. When one exists it goes here and outranks the county ring |
| `zoning.geojson` | county | 2026-09-27 | OS-40 / OS-160 / OS-20 / AE-40 zone designations; HCWC, Dark Sky, TRU, SRP, SOAR and scenic-corridor overlays |
| `hazards.geojson` | county / state / FEMA | 2026-09-27 | fire history, Very High fire severity, mapped landslides, CGS seismic zones, 100-yr floodplain, faults, fire stations |
| `water.geojson` | county / DWR / USFWS / CalGEM | 2026-09-27 | surface water, NWI wetlands and the two ponds, 13 water wells, 7 oil/gas wells, the SCE 66 kV line, Casitas MWD boundary, groundwater basin |
| `habitat.geojson` | county / NOAA | 2008 / 2026 | WHR vegetation grouped (oak, riparian, chaparral, grassland, cropland), steelhead critical habitat, archaeological sensitivity, ridgelines, cultural heritage points |
| `benches.geojson` · `contours.geojson` | derived | 2026-09-27 | every contiguous patch under 20 % slope of 2 ac or more, with its acreage; 100-ft contours |
| `program.geojson` · `vision.geojson` | **proposal** | 2026-09-27 | the 18 program territories (A–R) of the first-pass allocation and one point per element at its anchor parcel — placeholders until each has a model |
| `drainage.geojson` · `walkable.geojson` | derived | 2026-12-06 | modelled D8 streams (5 ha +); roads and private streets with grade, and the arrival → ceremonial bench walk |
| `sites.geojson` · `structures.geojson` · `scenarios.json` | **proposal** | 2026-12-06 | one site per territory; conceptual massing and access drives per scenario; the four scenarios with metrics and assumptions |
| `twin/` | derived / proposal | 2026-12-06 | the walkable twin and its bundle (`docs/twin.md`) |
| `boundary.geojson` · `zones.geojson` | county / **proposal** | 2026-12-22 | the 63 rings dissolved, with checks and the acreage finding; the territories grouped by proposed use |
| `circulation.geojson` · `existing-buildings.geojson` | OpenStreetMap / Microsoft, ODbL | 2026-12-22 | existing roads and tracks with lidar grades and boundary crossings; 14 existing footprints. Not field checked |
| `landforms.geojson` · `waterscape.geojson` | derived / mixed | 2026-12-22 | ridges and valleys from lidar; water with a status on every feature |
| `structure-registry.json` | **proposal** | 2026-12-22 | the 199 structure records: identity, ground check, design status, conflicts. None approved |
| `destination.json` | derived | 2026-12-22 | how this land describes itself to a finder (`docs/destination-discovery.md`) |
| `edits.geojson` | **owner** | — | empty: corrections applied on top of the record, in the sulphur-mountain-world grammar |
| `parcels.csv` | county / derived | 2026-09-27 | the 74-column per-parcel study table plus program letter |
| `analysis/grids/` | derived | 2026-09-27 | 5 m grids in the pack frame: dem, slope, aspect, hillshade, landforms, benches — uint16 PNG + sidecar (+ npz for dem, slope, landforms, benches) |
| `analysis/display/` · `pack-layers.json` | derived | 2026-09-27 | RGBA display rasters and the drawable-layer registry with legends |
| `analysis/maps/` | derived | 2026-09-27 | the seven study maps of the framework document |
| `terrain/` | USGS 3DEP | baked 2026-09-27 | the ground as terrarium tiles, z13–16, 209 tiles — the pyramid the world walks on |
| `docs/` | — | — | the land & program framework (PDF + markdown), program allocation, entitlement ladder, parcel table, positioning, plans, agent brief, data sources |
| `scripts/` | — | — | the generators: every layer here was made by a script kept beside it |

Imagery is streamed from its publisher by URL (Ventura County 2025 Urban Aerial where it
covers Upper Ojai, USGS NAIP otherwise) and is never copied here. The ground (USGS 3DEP,
public domain) is kept in `terrain/` so the world can stand on this property with nothing
but this repository.

## The living twin

`twin/index.html` walks this pack on its own ground: fly over or walk the 3,380 acres, switch between the
land as recorded and three future scenarios (by right, by CUP, by General Plan amendment), enter every
proposed building, read what governs any spot, and leave notes for the community. Serve the repository
(`python -m http.server`) and open `/twin/`. How it is built and what it does not claim: `docs/twin.md`.
The lidar ground, living layers and structure registry: `docs/l63-living-earth-engine.md`.
The open world (routes, travel, gallery, ground checks): `docs/l70-open-world.md`.

## How the layers rank

Survey beats county beats derived beats proposal. There is no survey yet, so the county
rings are the working boundary — they are good to a few metres, not to a foot. The record is
never rewritten: when the owner says the land differs from the record, the difference goes
in `edits.geojson` as its own dated, attributed feature and the world applies it on top.
`program.geojson` and `vision.geojson` are `authority: proposal` — a first pass for
discussion, not an entitlement and not a design.

## The frame

Every GeoJSON file is plain EPSG:4326. Grids are in a local metric frame so they stay
small: metres east and north of `frame.origin` in `pack.json`, converted with

    lng = origin_lng + x / metres_per_deg_lng
    lat = origin_lat + y / metres_per_deg_lat

`contract.json` carries the constants, a worked example, and the raster decode rule.
`docs/consuming-the-pack.md` shows the five things a consumer does with it.

## Running the world on this pack

    git clone https://github.com/SacredRebel/spatial-map ../spatial-map
    cd ../spatial-map && npm install
    PACK_DIR=../black-mountain-spatial node tests/serve.mjs      # serves this pack at /realpack/
    # open  /?community=black-mountain&pack=/realpack/&at=-119.189025,34.432715,180

`black-mountain` is not yet registered in the atlas (that is the architect's step, B9);
until then the world is pointed at the pack with `?pack=`.

## Rebuilding

    pip install numpy scipy shapely pyproj pillow matplotlib requests reportlab openpyxl pypdf
    python scripts/fetch_county.py     # county + federal layers → /tmp/bmr (not committed)
    python scripts/fetch_dem.py        # USGS 3DEP 5 m export
    python scripts/build_terrain.py    # terrain/ (z13–16)
    python scripts/land_layers.py      # analysis/grids, analysis/display
    python scripts/vector_terrain.py   # benches.geojson, contours.geojson
    python scripts/build_layers.py     # county/zoning/hazards/water/habitat/program/vision, parcels.csv
    python scripts/pack_manifest.py    # pack.json, pack-layers.json, contract.json
    python scripts/check_pack.py       # must be green before a push

## What is still missing

A survey. The 2017 Thomas Fire perimeter. A canopy model (the vegetation layer is 2008).
Drainage, wetness, sun and wind grids (Sulphur Mountain has them; the scripts port to the
5 m grid). A walkable network. And every structure — by decision, not omission.
See `docs/plans/ROADMAP.md`.

## Rules

- nothing here names a person: no owner names, no residents, no purchased data
- imagery is never committed; terrain and grids are derived from public-domain USGS data
- the county rings are never used for siting; the record is never rewritten
- the pack never writes the atlas registry; the architect places `black-mountain`
- commits are authored `Sacred Rebel <paulmuresan77@gmail.com>`, no co-author trailers
