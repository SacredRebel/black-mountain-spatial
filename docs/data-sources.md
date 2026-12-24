# Data sources and licensing

All fetched 27 September 2026 for the AOI (`pack.json` → `aoi.bbox`), reprojected to EPSG:4326
for GeoJSON and to the pack frame for grids. Overlapping polygons were unioned per class before
any area was measured. `scripts/fetch_county.py` pages through the county services (some cap
at 999 features per request; the vegetation layer was fetched in a 3×3 tiling and de-duplicated
by objectid).

## Ventura County GIS — `https://maps.ventura.org/arcgis/rest/services/`

| pack layer | service / layer | notes |
|---|---|---|
| county (parcels) | `SDs/Parcels/FeatureServer/0` | APN10, ACREAGE, values, deed doc/date |
| county (roads) | `DataDownloads/Transportation/MapServer/15` (+ `/4` private streets) | centrelines |
| zoning | `DataDownloads/LandUse/MapServer/2` (zone), `/1` general plan, `/0` area plans | `zone` string carries overlay suffixes |
| zoning (overlays) | `SDs/OverlayZones/MapServer` 1 CWPA, 2 HCC, 3 Mineral, 5 Dark Sky, 7 Scenic, 9 TRU | |
| zoning (SOAR, greenbelt, LCA) | `DataDownloads/RegulatoryBoundaries/MapServer` 3, 0, 1 | |
| hazards | `SDs/CV_Hazards/MapServer/6` fire severity; `SDs/PlanningGIS_Hazzards/MapServer` 5 transmission, 6 fire history, 22 slope; `SDs/PWACalFireSRA/0`; `SDs/PWA_Floodplain` 0/1; `DataDownloads/Hazards/MapServer` 0 faults, 1 expansive soils, 3 EQ landslides, 4 landslides, 5 liquefaction; `SDs/CriticalFacilities/0` fire stations | fire history stops before 2017 (gap) |
| water | `SDs/CV_PlanningGIs/MapServer/8` surface water; `SDs/PlanningGIS_Biological/12` NWI wetlands; `SDs/PlanningGIS_Resources/27` water wells, `/8` CalGEM wells, `/20` oil fields; `DataDownloads/WaterDistricts` 38 Casitas, 25 Ojai Basin GMA, 22 Ojai Water Conservation, 48 VRCWD; `DataDownloads/SewerDistricts/11`; `SDs/Groundwater` 0 basins, 1 GSAs | |
| habitat | `SDs/PlanningGIS_Biological` 3 CNDDB (flags only), 4 critical habitat, 10 vegetation (WHR 2008), 13 ESHA; `SDs/PlanningGIS_Resources` 3 archaeological sensitivity, 7 cultural heritage, 9 scenic highways, 22 paleontology, 24 ridgelines; `DataDownloads/NaturalResources` 0 farmland (FMMP), 2 vegetation, 3 soils (SSURGO) | |

County data is provided as-is; the county's disclaimer applies. **CNDDB geometry is not
redistributed** (CDFW licence); only per-parcel flags derived from the county's generalised
layer appear in `parcels.csv`.

## Federal (public domain)

- **USGS 3DEP** — `https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage`
  · 5 m F32 export in EPSG:3310 for the grids; EPSG:3857 exports per zoom for the terrain tiles.
- **USGS 3DEP lidar point cloud** `USGS_LPC_CA_SoCal_Wildfires_B3_2018_LAS_2019` (public EPT bucket), and the 1 arc-second DEM for the mountains around.
- **Sentinel-2** L2A scenes of 2024-04-02 and 2024-08-13 (Copernicus open licence) — greenness only; the scenes are not committed.
- **USDA NAIP** via USGS National Map — `https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer`
  (basemap of the study maps; streamed, not committed) and
  `https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer` (XYZ fallback for the world).
- **USGS National Hydrography Dataset** High Resolution, hydrologic unit 18070101 (staged product, read 2026-12-23) — `hydrography.geojson`.
- **USGS National Transportation Dataset / Census TIGER** (read 2026-12-23) — compared with the mapped tracks; it adds none, so nothing from it is stored.
- FEMA NFHL, CGS seismic hazard zones, CAL FIRE FHSZ, NOAA/USFWS critical habitat, USFWS NWI,
  CalGEM and DWR well locations — all via the county services above.

## County ordinance

Ventura County Non-Coastal Zoning Ordinance, 9-16-25 edition —
`https://docs.vcrma.org/images/pdf/planning/ordinances/VCNCZO_Current.pdf`. Sec. 8105-4
permitted-use matrix, OS column, extracted with `scripts/ordinance_scan.py` (pypdf layout mode)
into `docs/entitlement-ladder.md`. Legend: E exempt, ZC zoning clearance, ZCW ZC with signed
waivers, PD planned development permit, CUP conditional use permit, blank = not allowed.

## Not in this repository

Owner of record and every other person; the title report; purchased data; photographs and
scans of the land; the concept boards (referenced in `docs/concept-boards.md`, not reproduced);
imagery tiles.
