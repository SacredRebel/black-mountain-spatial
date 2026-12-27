# Changelog

## Unreleased (L83-02 the Signature Estate, rooms finished)

- Sofas, armchairs, beds, cabinets, kitchen, showers and curtains of the Signature Estate are remade in the same places, within the same number of triangles. Walls, doors, rooms and the walk are unchanged (`docs/master-plan/l83-02/estate`).

## Unreleased (L83-02 the temple, carved)

- The Temple of Resonance has fluted columns with leaf capitals, 28 windows that let daylight in, a carved plate over each door, a star floor and timber-lined walls. Its seven chambers and four courts share the columns and planting, and lobby roofs no longer show inside. Walls to walk into, far models, doors, seats and instruments are unchanged (`docs/master-plan/l83-02`).

## Unreleased (M10 arriving on foot)

- "Black Mountain is a proposal" is one small line under the goal instead of a card in the way. A press opens the whole card, word for word. It shows for 20 seconds on each visit until it has been opened once.
- On touch screens the hint for two thumbs stands above the walking stick, beside the body.

## Unreleased (M6 everything in the game)
- **Nothing throws you out of the map any more.** Every link is sorted in one place (`twin/ways-out.mjs`): drawings and plans open in a viewer inside the game with zoom, drag and "Save the file" (`twin/viewer.mjs`); the map as text opens inside too; another Lemuria world goes through the portal; an outside address asks once, inside the game. Place, view and route are kept when you come back.
- Windows, forms, the guided walk, the architecture study and the building record wear the menu's look (`twin/window.mjs`), with focus, pressed, chosen, error and sent states. The partner welcome card and Skip too; words, entrance and lock are unchanged.
- **Arriving from another Lemuria world:** `?walk=1` (with `place=<id>`) puts you on your feet without the start screen. `text=1.15|1.3`, `calm=1`, `contrast=1` carry the player's comfort in and out; anything else is ignored. The portal picture stays until the land is drawn.
- Z crouches. The view chosen in Settings is kept. Nobody walks or rides onto a pond. A horse stops short of a wall and keeps off porches and steps. The camera stays out of tree trunks and stone.
- **A way to every door.** Steps stand at the real door and no longer lead up to a wall without one (`twin/flights.mjs`); a gravel path and shrubs lead to it from the nearest drive (`twin/door-paths.mjs`). The shrubs, trees and path slabs that the village's and residences' models bring along come down to the land and leave the steps free (`twin/garden.mjs`). Mark's models are not changed.
- The fifteen Retreat houses are the same house outside and inside. "Go inside" opens the real rooms of the visitor centre and the shops.
- One name for each building on the sign, in the title, in messages and in its record, without catalogue codes. A first find names its planning state ("Concept, no building permit").
- Trees planted beside buildings show again; they had been missing since 21 December.
- Checks: `node --test tests/door-paths.test.mjs tests/garden.test.mjs`, `SIZE=390x844 node tests/m6-in-game-browser.mjs`, `node tests/m6-land-browser.mjs`, `node tests/m6-welcome-browser.mjs`, `node tests/solid-in-browser.mjs`.

## Unreleased (M7 wave opening)
- **The map opens with a wave of light.** A flower of life in crystal light, a spiral that keeps turning outward, and a wave that uncovers the real land as it passes (`twin/wave.mjs`, `twin/wave-light.mjs`). It plays while the land loads, on its own thread, and ends in the start view. No video, no second map, no new package; 22 KB of code.
- Once per visit. Any key, click or tap ends it at once; with "Less motion" the land fades in calmly. An address that leads to a place opens without it. Without a graphics chip the start is as it was. `?wave=1` always plays it, `?wave=0` never.
- After the wave the title and signs stand over the real land. The painted picture stays wherever the wave does not play or is skipped before the land is there (`overLand()` in `twin/menu-map.mjs` is the one switch).
- The aerial photograph fades in over the start instead of jumping, and waits while the wave runs.
- The place names from the air stay hidden while the start is open.
- Checks: `node --test tests/wave.test.mjs`, `SIZE=390x664 node tests/wave-browser.mjs`.

## Unreleased (M5 solid buildings)
- **Every building on the map is solid, as it is drawn.** Candidate sites, concept drawings and placed houses stop you at their walls. Feet stand on the drawn base, climb its steps, and walk up a garden's bank and over its terraces. A ledge higher than a step stops you from below; from above you may always step off, and whoever starts inside something can walk out. Tree crowns and shrubs stop nobody. Whoever is set down at a place whose own spot lies in a base stands at the nearest free spot.
- Round the twelve temple rooms the feet follow the slope as it is drawn (they walked up to 3.5 m above it at the corners). Their own floors and walls are unchanged.
- Beside a building the feet stand on the ground as it is drawn there, cut down to the pad (`regions.drawn`); they stood on the survey height above it, up to 0.6 m in the air.
- Every flight of steps goes down to the ground at its own foot, with the same steps, and starts where the model's own terrace or stone path ends; stone stands under what reaches over the base (`twin/flights.mjs`). At about 20 of 106 buildings the front steps ended in the air or under a terrace. When finer ground or the detailed copy arrives they are made again. Checks: `node --test tests/flights.test.mjs`, `node tests/solid-in-browser.mjs doors` (every base reached on foot from its arrival place, then the forward key alone).
- Being set down somewhere on the map no longer counts as walking through a portal that lies in between.
- Horses and vehicles keep off bases and gardens. The guided walk goes round what stands on its path.
- The shape comes from the drawn triangles (`twin/solid.mjs`), read once per building, a few milliseconds per picture, when you come near. Checks: `node --test tests/solid-shape.test.mjs`, `node tests/solid-in-browser.mjs [phone] [sites|play|rooms|doors]`.

## Unreleased (M3 walk and ride)
- Mouse: a drag only looks around; a plain click captures the mouse; Esc frees it and a held key keeps walking.
- Letting go stands still within a quarter of a second, from a sprint too. A worn stick, an odd device, a text field, or a card over a guided stroll no longer walk you on. Check: `node tests/m3-input-browser.mjs`.
- The body walks, runs, sprints, jumps and lands on Lemuria Worlds' captured motion clips, turned by the ground it really covers: a planted foot now moves about 1 cm a step (41 cm before). Until the clips are there the old formula walks. Checks: `node tests/m3-foot-browser.mjs`, `node tests/m3-bodies-browser.mjs`.
- **Horses that wait for you.** One horse stands by the arrival and two by the riding arena, part of the Vision and as much a concept as the rest of it. Walk up and the game offers `E Ride`; `E` gets you off beside it, and it waits there. It uses the ride and its rules as they were.

## Unreleased (ranch gate and partner welcome)
- In Vision a ranch gate stands where the mapped driveway enters from the highway. It is open and never blocks the walk; Today is unchanged.
- A private link (`#welcome=`) opens an encrypted character and a short entrance at the gate. Without the right key the map is the same as before. See `docs/welcome/CLAIM.md`.

## Unreleased (L70-01 open world)
- **Your own character.** The person in the map is the one made in Playground and Lemuria Worlds: same body, colours or linen look, on foot and on every ride, on phones too. It is kept on the device (appearance only) and goes back to Worlds with you. Without one, it is the person Worlds starts with.
- **A real horse.** A modelled bay with its own coat, mane and tail, western saddle, bridle and reins held in the rider's hands. It walks, trots and canters by speed, with each hoof planted while it carries weight. About 1 MB, fetched only when someone rides. Riders sit astride, cyclists pedal, drivers hold the wheel.
- In the new game screen Explore is the first button in Places, and in the dock once you are on foot; the Globe › Ranch › place steps are at the top of its panel.
- **Explore** in the twin: find any of 311 places, see a route with its length, time, climb and limits, then travel it on foot, by car, bicycle or horse, or glide over it. Globe, ranch, place and inside are steps you can go back through with the browser's Back. Code: `twin/world/`.
- One joined route network: 2,166 junctions, every destination reachable, every arrival point checked. Each stretch says whether it exists, is proposed, or is open ground with no path.
- Three views of the land: existing, proposed, and future concepts.
- Architecture gallery for 27 designs without an approved place, in its own scene. None is on the land.
- The 2 m ground squares were half a metre off the lidar. Rebuilt: error 0.26 m → 0.05 m. No building moved.
- New layers: `hydrography.geojson` (USGS), `track-candidates.geojson` (39 possible old tracks, not verified), and steep faces, gullies and rocks measured from the lidar.
- `pack.json` reconciliation: `parcel-64` added; `trail-length` and `central-lake` updated. See `docs/l70-open-world.md`.

## Unreleased (L68 integration)
- Ten sacred-architecture masterworks (L66-04) and thirteen civic, farm and lake concepts (L66-05) on candidate sites, all labelled Concept. Two places held for consultation are not placed. The Signature Estate (L66) is in the repository but has no site, so it is not on the map.
- A masterwork stands on graded earth banks, level with the highest ground under its whole garden. "Walk inside" shows only for a place marked `walkable` in `twin/data/placements.json`; the masterworks and civic concepts are not marked yet.
- Going in or out of a building never turns the view, by E, the prompt, "Step outside" or on foot. You come out where you went in. The view no longer swings round while you walk at a slant, and the stub of an inner wall that blocked the front door of small homes is gone. `tests/walk-heading.test.mjs` checks all 163 enterable buildings.
- Links to Lemuria Worlds go to https://worlds.lemuria.life; the first address is still accepted.
- `models/study-packs/pack.json` and `twin/data/creations.json` exist and are empty, so the page no longer asks for missing files.

## Unreleased (L63 realistic view, merged with the play kit and the sacred collection)
- Merged into one page: the realistic view (land, trees, sun, sky, shadows) and main's play kit (five cameras, jump, dash, sprint, phone buttons, sound) and the 60 L63-06 sacred concepts. Concept blocks, plinths and placed models are lit by the day's shadows; trees are hidden under concept sites as under buildings.
- 60 concepts of the L63-06 collection on candidate sites (`twin/data/concept-sites.json`, `docs/master-plan/l63/site_collection_l63.mjs`): 51 inside the program territory the collection gives each, 9 on the nearest territory that passes the land checks (M, N and O are almost all mapped landslide), each labelled "Concept · candidate site · not surveyed, not permitted".
- Twin play kit: five camera views, double jump, dash, sprint and crouch, phone buttons, footsteps and wind.
- Twin: real aerial photograph on the ground and on the mountains around, streamed from USGS by the viewer's browser and never stored here. Without it the page shows a modelled ground.
- 216,192 trees and shrubs placed from the 2018 lidar returns, with recorded height and crown width. Species are inferred from height and greenness.
- Sun, sky, shadows, haze, grass, pond water and building materials; four times of day, plus "Study map" for the earlier coloured view.
- "Save picture" writes a 4K image with its concept status and sources printed on it.
- Light mode for phones and for computers without a graphics card (`?quality=max` or `?quality=light` to choose). Ground squares now load without waiting for a frame.

## 0.4.0 — 2026-12-22 (L63 living earth)
- Ground: twin heights and drape rebuilt from the USGS 2018 1 m lidar (they sat about 6 m off, with invented fill at the edges); 130 squares streamed at 5 m and 2 m. No structure moved.
- New layers: `boundary`, `circulation`, `existing-buildings`, `landforms`, `zones`, `waterscape`, each feature with its status.
- `structure-registry.json`: stable identities and design status for the 199 records, none approved; seven overlap existing buildings.
- Twin: living layers, design preview at true size, Places tab, `?place=` links. `destination.json` for discovery.
- `pack.json` 0.4.0: reconciliation `acreage-3600`, `ground-registration-6m`, `trail-length`, `structure-designs`, `concepts-on-existing-buildings`, `pads-on-lidar`. See `docs/l63-living-earth-engine.md`.

## 0.3.0 — 2026-12-06 (T2 twin)
- Circulation: 20 m grade segments for roads and drives with accessibility and fire-apparatus classes; arrival → ceremonial bench route tests at 8.33 / 12 / 20 %.
- Conceptual water mains from active ranch wells and microgrid feeders from the K hub; unresolved water marked for B and Q.
- Landscape pieces: fields, orchards, healing gardens, village plaza, mineral pool, studio backlot. Porches, chimneys, furnished interiors.
- Twin: Data tab (frame error, sources, open questions), new layers, batched rendering (Phase 3: 630 → 94 draw calls, 3.0 → 1.4 M triangles), `#perf` readout.
- `pack.json` 0.3.0: reconciliation `fire-access-limit`, `water-source`, `hub-distance`. See `docs/plans/T2-twin-done.md`.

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
