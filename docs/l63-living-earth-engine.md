# L63-02 · Black Mountain living earth

What was recovered, what was built, what the evidence supports, and what still needs a person. Branch `l63/living-earth-engine`,
built on the Worlds round-trip branch `l63/worlds-map-roundtrip` (PR #15).

## The boundary: 3,380 acres, not 3,600

| measure | acres |
|---|---|
| County assessor roll, 63 parcels | 3,380.2 |
| Mapped area of the same 63 rings | 3,366.2 |
| Ground surface following the slopes (5 m lidar) | about 3,794 |
| Marketing figure | 3,600 |

The 63 rings are valid, do not overlap and leave no holes. They form three parts: 3,364.3, 1.28 and 0.61 acres. Published listings
say 3,600 acres and also "63 parcels", the same count as here. **The other 219.8 acres have no located land, so none is drawn.**
A title report or survey settles it. The rings are the county record, not a survey.

## The ground

The source is the USGS 1 m lidar of 2018, which covers the whole map with no gaps.

- The earlier twin heights sat about 6 m off the lidar, and the outer 200 m was invented fill. Both height grids and the shaded
  picture were rebuilt. No structure moved: a full rebuild gives the same 199 positions.
- 130 squares of 500 m stream in around the camera at 5 m and 2 m cells. A computer holds at most 44, a phone 12.
- If a square cannot load, the coarser ground stays in place.
- Under a visible concept structure the drawn ground stops at its pad. In the Today view the land is shown as measured.

`analysis/grids`, benches, contours and drainage still carry the 6 m shift. Rebuilding them would move scripted structures, so
that is left as a decision.

## The twelve tasks

| # | task | result | where |
|---|---|---|---|
| 1 | Reconcile datasets | done; open differences listed below | `pack.json` reconciliation |
| 2 | Validated boundary | done for the 63 parcels; 3,600 acres not supported | `boundary.geojson` |
| 3 | Continuous terrain | done from lidar | `twin/data/terrain*.png`, `regions/` |
| 4 | Partitioning and loading | done | `twin/terrain-regions.mjs` |
| 5 | Roads, slopes, ridges, valleys, access | mapped and derived, not field checked; 24 boundary crossings, access rights unknown | `circulation.geojson`, `landforms.geojson` |
| 6 | Land-use layers | done as a scenario: whole parcels grouped by proposed use | `zones.geojson` |
| 7 | Water with status | 1 pond and 37 courses exist; 7 features proposed; the concept lake is not established and not drawn | `waterscape.geojson` |
| 8 | 199 records | each has a stable identity and a design status; none approved | `structure-registry.json` |
| 9 | Residences and sanctuaries | 72 records can preview a drawn type at true size; no estate or sanctuary has an assigned place | `twin/data/design-shells.json` |
| 10 | Select, preview, enter, return | done; walk-in models exist in Worlds for 10 records | twin inspector |
| 11 | Destination discovery | done, no new globe | `docs/destination-discovery.md` |
| 12 | Verification | automated, desktop and phone viewport, software graphics only | `tests/l63-*` |

## The 199 records

| design status | records |
|---|---|
| Matches a drawn type in programme and size: candidate, not approved | 72 |
| Matches in programme, size differs: no preview | 4 |
| Estate homes: nine drawn designs and Oak Sanctuary, none assigned | 10 |
| Massing only, no drawing | 99 |
| Ground features (fields, orchards, gardens, plazas) | 14 |

By kind: 163 buildings, 22 utilities, 14 landscape. The repository holds no 3D model files; previews are built from the L60
production drawings.

**Conflicts found, nothing moved:**
- Seven concepts overlap existing buildings: b071, b113, b152, b154, b159, b165, b166.
- Two cross a parcel line: b031, b056.
- Eight pads sit up to 0.7 m below the highest ground under them: b030, b032, b093, b106, b108, b177, b196, b199.

## Needed from others

| who | what |
|---|---|
| L06 architecture | Approve or reject the 72 candidate types; assign the estate designs and sanctuaries, or say they stay unplaced; resolve the seven overlaps |
| L07 globe | Read `destination.json` if it is useful; nothing was written to the atlas |
| L08 assets | Model files for approved types, metres, origin at footprint centre, front toward local −Y |
| L09 worlds | Extend the walk-in list beyond b029, b105, b115–b122 only after L06 approves |
| L10 | Review: the acreage finding, the 6 m decision, a run on real devices |
| Owner | Title report or survey; an inventory of the 14 existing buildings; which tracks carry legal access |

## Rebuild

    pip install rasterio pyarrow pyproj shapely scipy numpy pillow matplotlib
    export BMR_TMP=/tmp/bmr
    python3 scripts/l63/fetch_sources.py        # lidar and map data; nothing raw is committed
    python3 scripts/l63/build_ground.py
    python3 scripts/l63/build_drape.py
    python3 scripts/l63/build_living_earth.py
    python3 scripts/l63/build_registry.py
    python3 scripts/l63/manifest.py
    python3 scripts/check_pack.py

Do not run `scripts/build_twin.py` on its own afterwards: it writes the old heights back.

The realistic view (needs `laspy[lazrs]` and `scikit-image`; about 6 minutes, 230 million lidar points):

```
export BMR_TMP=/tmp/bmr
python3 scripts/l63/fetch_canopy.py
python3 scripts/l63/fetch_nature.py
python3 scripts/l63/build_nature.py
```

## Tool plan

| need | chosen | why | fallback |
|---|---|---|---|
| Ground | USGS 3DEP 1 m lidar from the public bucket | public domain, covers everything | the pack's terrain tiles, same source |
| Roads, water, footprints | Overture Maps | dated release, attribution built in | direct OpenStreetMap extract |
| Streaming | small module on the existing three.js scene | keeps layers, picking and walking as they are | 3D Tiles if the land grows past one frame |
| Previews | shells cut from the L60 production files | same source as the drawings | L08 model files when approved |

Considered and rejected: a second globe (one already exists), Google 3D Tiles (needs a key and may not be stored), generated
buildings or scenery (would read as real).
