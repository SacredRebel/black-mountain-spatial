# L66-04 Sacred architecture and geometric masterworks

Ten contemplative spaces, designed from mathematics and modelled inside and out. **All are concepts: not surveyed, not engineered, not permitted, not built.** Two more were asked for and are [held for consultation](consultation/README.md) with no design.

| Space | Geometry that shapes it | Origin |
|---|---|---|
| 02 Temple of Sound | nine bowed walls, woven dome, tube lengths worked out from notes | new |
| 04 Central Ceremonial Sanctuary | dodecagon under a shallow dome | develops L63-SA-01 |
| 05 Reciprocal Meditation Pavilions | beams that rest only on each other, floor areas in golden ratio | new |
| 06 Mountain Observation Sanctuary | logarithmic spiral | new |
| 07 Water Contemplation Garden | thirteen basins at the golden angle | new |
| 08 Open-Air Amphitheatre | rows raised by a sightline calculation | new |
| 09 Community Gathering Sanctuary | vesica plan, catenary roof net | new |
| 10 Botanical Meditation Labyrinth | seven rings, one 461 m path, our own sequence | new |
| 11 Celestial Observation Pavilion | equatorial sundial at the site's latitude | new |
| 12 Sculpture and Sacred Geometry Trail | eight mathematical bodies | new |

## What is here

- `concepts/<name>/` holds the full model (`.glb`), a light far copy, a plan and a section cut from the model, and `spec.json`.
- `manifest-l66-04.json` lists every file with its hash. Lemuria Worlds downloads from it and the living map reads the same files.
- `source/` builds everything. `geometry_l66.py` is the mathematics, `gn_l66.py` the 15 live Geometry Nodes groups, `spaces_l66.py` and `spaces2_l66.py` the ten spaces.
- `sites-l66-04.json` records the candidate site for each space and every rule it was screened against.
- `RECOVERY.md` says what came from earlier work.

## Rebuild

```sh
pip install bpy==5.3.1 numpy pillow scipy
python source/textures_l66.py TEX 512
node site_l66.mjs --write
python source/build_l66.py --tex TEX                      # models, drawings, specs
python source/build_l66.py --tex TEX --blend L66-04.blend # editable master, all node groups live
node manifest_l66.mjs --write --place
python source/render_l66.py temple-of-sound exterior,interior,detail --tex TEX --out OUT --res 3840x2160
```

The editable `.blend` is generated, not committed: open it and change a node input to change a building.

## Read this before using a number

- **Acoustics** are a textbook formula applied to three enclosed rooms. Nothing was measured or simulated. All three rooms come out too reverberant for easy speech and need an acoustic consultant.
- **Sunrise lines and skylines** come from the 10 m terrain grid. Trees and buildings are ignored.
- **Sites** passed the map's own land checks. Five are mapped as archaeologically sensitive (02, 04, 07, 09, 11). Several sit outside the territory that would suit them best, because no spot there passed.
- **The ground** around each model is drawn level. The sites slope 3 to 23 percent on average, so real siting needs grading or a stepped design.
- **Seats** are counted from the model for 04 and 08. The 100 at 09 is a planning figure.
- **Planting** is generic. No botanist has checked a species list.
- **The 35 ft height** needs the county's exception; 25 ft is the base limit.
