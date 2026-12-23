# The living twin — Black Mountain on its own ground

`twin/index.html` is a walkable, geographically grounded twin of Black Mountain Ranch built only from
this pack. You can fly over the 3,380 acres, walk them at eye height, switch between the land as
recorded and three future scenarios, walk into every proposed building, read what governs any spot
of ground, and leave notes for the community on the place they are about.

The mapped ground and record are derived from real sources (USGS 3DEP 5 m ground, the county record, FEMA, CGS, CAL FIRE,
DWR, NWI, CalGEM, NOAA). Every displayed structure is a concept; existing buildings are not inventoried in the model: `authority: proposal`, placed by
script, not surveyed, not engineered, not entitled.

## Run it

    python scripts/build_twin.py        # regenerates the twin bundle and the four new pack layers
    python scripts/twin_manifest.py     # registers them in pack.json, pack-layers.json, contract.json
    python scripts/check_pack.py        # green
    python -m http.server 8000          # then open http://localhost:8000/twin/

Since 0.4.0 the heights and drape come from `scripts/l63/`. After `build_twin.py`, run the steps in
`docs/l63-living-earth-engine.md` again or the old heights come back.

three.js 0.170.0 loads from jsDelivr and the font loads from Google Fonts. The standalone viewer stores notes locally; the optional Claude artifact integration is a separate environment. The page needs WebGL.

## The screen

The first view is the land, the place name with its **Proposal** chip, the switch **Today | Vision**, and a dock of four: **Walk** (Fly over while on foot), **Places**, **Layers** and **Tools**. On phones and tablets the dock shows icons only; on computers the names sit under them. Each opens one sheet:

| | holds |
|---|---|
| **Places** | the search, Go to (nine stops as cards with a picture of their ground), the Guided walk, and the full list of places and communities |
| **Layers** | aerial photo, model or study map; the light (morning, midday, afternoon, golden hour); then every layer |
| **Tools** | Inspect, Numbers (with the four phases), Notes, Data, Guide, Add a note, Save picture, and Sound on foot |
| **Proposal chip** | the full text: what the map is, *Proposal · not surveyed · not entitled*, the note for Today or Vision, the text-based explorer and the Lemuria links |

The first visit opens with the proposal notice. `Esc` or the × closes a sheet.

## What you can do

| | |
|---|---|
| **Fly over** | Drag to pan, right-drag or two fingers to orbit, wheel or pinch to zoom. Territory letters A–R float over their anchors; click one for its program. |
| **Walk** | `V` or the Walk button. Click the view to steer with the mouse (or drag), `W A S D` / arrows to move, `Shift` to run, `Q`/`R` to turn. On a phone: the joystick moves, dragging looks. Heights follow the ground; buildings and interior walls are solid. |
| **Play on foot** | `C` (or the camera button) steps through five views: behind, close, first person, cinematic, drone. `Space` jumps (twice in the air), `X` dashes, `Shift` sprints, `Ctrl` crouches. Phones get jump, sprint, dash and camera buttons. Footsteps and wind; the sound button mutes. |
| **Concept sites** | The 60 L63-06 sacred-architecture concepts as massing blocks on candidate sites in their program territories (phase 1 and later). Each card shows why the spot was suggested, its size and Mark's drawings. *Concept · candidate site · not surveyed, not permitted.* |
| **Guided walk** | The 1.46 km least-cost walk from the arrival lot on SR-150 to the ceremonial bench (G): 125 m of climb, no step steeper than 29.5 %. |
| **Places** | Search areas, viewpoints, existing features, concept structures and unplaced designs. Links work: `?place=b105`. |
| **Preview a design** | On 72 records, *Preview the drawn design here* shows the drawn exterior at true size with its floor plan. Not assigned, not approved. |
| **Go to…** | Nine stops: arrival lot, ceremonial bench, Founders Estates, studio bench, market farm, the pond, the retreat bench, Lion Canyon gardens, the ridge chalets. The minimap jumps anywhere. |
| **Scenarios** | `1`–`4` or the bar at the top. Each includes the one before it. Buildings, access drives, trees cleared for them and the metrics change together. |
| **Enter a building** | Walk up to a front door (`E` or tap the prompt), or Inspect → *Walk inside*. Rooms are laid out from the building's program with labels and furniture blocks; two- and three-storey buildings have level buttons. |
| **Inspect** | Click any ground: elevation, slope, parcel (APN, zoning, General Plan, gentle acres, wells, oak, fire, nearest road), program territory and permit path, vegetation, overlays, bench, nearest modelled drainage, hazards, critical habitat, wetlands, fires that burned it. Click a building: footprint, height, floor area, units or keys, pad and grade change, permit tier, rooms and its constraint flags. |
| **Layers** | Land record (parcels, territories, zoning, overlays, building ground, contours), hazards (fire severity, fire history, floodplain, landslide and liquefaction, faults), water (modelled drainage, wetlands and ponds, water wells, oil and gas wells), ecology (vegetation, critical habitat, ridgelines, archaeological sensitivity), infrastructure (roads, the 66 kV line, new drives, 100-ft fuel modification, the walk). |
| **Data** | Coordinate frame and its measured error, heights, boundary status, every open question, unresolved water, circulation findings, sources with dates and licences. |
| **Circulation** | Walking grade (accessibility classes), fire-apparatus grade, route tests at 12 % and 20 %, conceptual water mains and microgrid feeders, unresolved-water markers. |
| **Performance** | Add `#perf` to the address for fps, draw calls, triangles, memory and time to ready. |
| **Notes** | *Add a note* on any spot or building: idea, concern, question, proposed change, ecology observation. Each note keeps the scenario it was written in. Published as a Claude artifact, notes are shared with everyone the owner shares it with and walkers see each other live; opened from this repository, notes stay in the browser and copy out as GeoJSON in the `edits.geojson` spirit (`authority: community`). |

## The four scenarios

| | name | permit tier | what stands | modeled structures | units / keys | floor area |
|---|---|---|---|---|---|---|
| Today | the land as recorded | — | nothing drawn (existing structures are not in the record: B7) | 0 | 0 / 0 | 0 |
| Phase 1 · Foundation | proposal; legal lots unresolved | Tier 1 assumptions | ten estate residences + ADUs, market farm and farm HQ, farmworker dwellings, tanks, accessory solar + storage, a stable, the farm stand | 41 | 20 / 0 | 115,367 sf |
| Phase 2 · Expansion | conditional use permit | Tier 2 (+ Tier 1) | earth-village pods, ridge chalets, retreat lodge + spa + cabins, healing campus, ceremonial dome + wisdom centre, filming facility, partner campuses, energy hub, equestrian centre, boathouse, healing gardens, research sheds | 112 | 35 / 42 | 352,453 sf |
| Phase 3 · Full vision | GPA + SOAR vote | Tier 3 | resort hotel wings, commercial village, studio complex, 64 cluster homes | 199 | 99 / 142 | 727,123 sf |

The phase names follow the Lemuria masterplan (Foundation, Expansion, mature ecosystem); the tiers follow
`docs/entitlement-ladder.md`. Metrics per scenario — impervious acres, fuel-modification acres and the oak
woodland inside it, buildings in the Very High fire zone and on mapped landslides, water, energy, solar,
daily trips, ranch left open — are in `scenarios.json` with every assumption written out.

## How buildings are placed (and what that does not mean)

For each territory the script finds the largest patch of buildable ground (a bench under 20 % or ground
under 15 %, outside the FEMA 100-year floodplain, 30 m from modelled streams and NWI wetlands, clear of
roads) and takes its most interior point as the site anchor (`sites.geojson`). Buildings of each scenario
are placed nearest-first around the anchor, long side along the contour, on a pad at the highest ground
under the footprint, with spacing per type. Access drives are least-cost paths from the anchor to the
nearest road with no step steeper than 16 % (22 % where nothing else reaches).

Mapped landslide deposits cover most of the mid-mountain benches. They are not excluded — they are where
the gentle ground is — but every building on one is flagged, and the twin says *geotechnical study first*.
The whole ranch is a Very High fire hazard severity zone; every habitable building carries that flag.

None of this is a site plan. It is a way for the community to see, at true scale and on true ground, what
each tier of the vision would put where, and what it would cost the land.

## Files

| file | what |
|---|---|
| `twin/index.html` | the twin (one page, no build step) |
| `twin/data/twin.json` | layers in pack-frame metres, buildings, drives, walk, scenarios, tours |
| `twin/data/terrain10.png`, `terrain20.png` | lossless height grids (10 m desktop, 20 m phones), north row first, v = R×256 + G |
| `twin/data/drape.jpg` | derived cartography: WHR vegetation × hillshade, NWI wetlands, modelled drainage, ponds, roads. No imagery |
| `drainage.geojson`, `walkable.geojson`, `sites.geojson`, `structures.geojson`, `scenarios.json` | the pack layers behind it (B4, B1, B6, B8 first passes) |
| `scripts/build_twin.py`, `scripts/twin_manifest.py` | the generators |

### The realistic view
| File | What it does |
|---|---|
| `twin/aerial.mjs`, `twin/aerial-worker.mjs` | Streams the USGS aerial photograph at run time. Nothing is stored; the credit shows while it is on. |
| `twin/nature.mjs` | Measured trees and shrubs, pond, ground texture, the mountains around. |
| `twin/walk-nature.mjs` | Close to the walker: grass, stones, and the planted oaks of the retreat bench concept. Its own sun and random trees were retired when the two were joined. |
| `twin/daylight.mjs` | Sun position, sky, shadows, haze. |
| `twin/data/trees.bin`, `ground.jpg`, `cover.jpg`, `far.png`, `nature.json` | Built by `scripts/l63/build_nature.py`. |

What is measured and what is not:
- **Measured:** where trees stand, their height and crown width (lidar, 2018), the shape of the land, and the photograph.
- **Inferred:** tree species, bark, leaves and grass. The photograph and the lidar are from different years, so a tree may have gone or grown.
- **Not inspected:** the existing buildings are plain blocks at lidar height on their mapped outlines.
- **Concept only:** materials, windows and roofs on proposed buildings are illustration, not a design or an approval.
- The pictures use a fixed April sun and are not a shadow study.

### Reading scenario and water counts

`scenarios[].adds` is the requested programme; `placed_adds` is the actual grouping of modelled structures, including any solar placement fallback. Neither is approved siting. Phase 1's ten-estate ambition does not establish ten legal building lots. Today counts only modelled features; missing existing buildings are not zero real buildings. `well_inventory` separates point-in-parcel registry counts from the 10 m grid-mask candidates used by modelled routing. Active registry status does not establish an operational well, yield, or water rights. Derived drainage has unknown flow regime; it is not a permanent stream inventory. The `sites.geojson` bench acreage is a parent-patch attribute, not the usable acreage of a territory.

The viewer opens on Today for a first-time visitor; a saved phase selection is retained. Counts in the Scenario panel are cumulative modeled structures (including infrastructure), not actual ranch buildings. Requested and modeled incremental placement differences are shown separately, and the Data panel distinguishes registered well points from modelled routing candidates. Switching to an earlier phase exits an interior that is no longer visible. Touch cancellation and loss of focus clear movement input.
