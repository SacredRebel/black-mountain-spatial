# Lemuria • L63-08 production review

Open Architecture.jpg and Landscape.jpg for renders of the exported GLBs. Each view is individually framed. The models are unplaced concept designs for review, without terrain, surveyed orientation, engineering or permit approval.

## Handoff

| Lane | Files | Use |
|---|---|---|
| L02 | registry.json, handoff-l02-l63.json, spec/ | Local bounds in metres and original territorial intent. No site transforms. |
| L07 | models/ID/model.glb, lod1.glb and collision.glb | Load one visual level at a time. Use the collision file as hidden static triangle geometry. Load by local ID with no rescaling. |
| L09 | Components.blend, models/ID/master.blend, scripts, validation.json, budgets.csv | Editable masters and component collections. The two priority folders contain walk-model and walk-collision test maps. |
| L10 | L10/, handoff-l10-l63.json, priority master cameras | Stills, eight-second runtime clips, source shot guidance. Registry hashes connect outputs to the saved models. |

The source of record is SacredRebel/black-mountain-spatial at 394863811281fd02532b707c95eea2696fbc58ad, docs/master-plan/l63. Its collection-register-l63.json is explicitly read-only. registry.json is a local derivative keyed to 24 exact L06 IDs, plus 50 new provisional landscape IDs. It is not a deployed registry. L02 and L10 upstream handoffs cover the wider collection. Only IDs listed in the derivative have files in this release. Paul retains integration authority.

### Navigation and runtime

Blender is metric, X right, Y back, Z up, front −Y. glTF is (x,z,−y), Y up, front +Z. Origins are at the local design datum. Bounds include overhangs, pool bottoms and planting. The web exports use standard glTF 2.0 and embedded JPEG base color, with scalar roughness and metallic values. No decoder extensions are required. Hinged leaves are open. Each leaf has its own pivot and close_deg in extras for rotation about local Y. Door logic and moving colliders belong to the host application.

L63-SG-01 Octave Hearth House and L63-SA-01 Sanctuary of Stillness were tested from the approach, on the built mesh, then independently on model.glb and collision.glb. The latter sanctuary is the selected lead of the six L06 sanctuary designs. Its central status is unconfirmed. The room coverage test measures reachable area, not access to every floor pixel. It uses a 40 mm grid, 270 mm radius, 1.85 m height and 70 mm step tolerance on a single level. Green is reachable, tan is other floor, brown is obstructed. Planting is excluded. This is a geometric test, without controller physics, accessibility certification or a Worlds deployment. Remaining 22 designs have file QA only. Their smaller rooms, furniture clearances, exterior thresholds, pool edges and vertical routes require scene review. Structural collision covers floor, wall, glazing, columns, terraces and modeled stair surfaces, excluding loose furnishings and doors. Landscape collision files are simplified mesh proxies, optional for foliage. Test before enabling them for player physics.

### Design and material decisions

* L06 plans and specifications drive the builds. SHA-256 for every selected spec was checked against l08.json. The originals kit_l63.py, plan_l63.py, concepts_l63.py and sg01_full_l63.py are included. prepare.py derives a wall sweep that handles stacked openings independently. The change keeps clerestories from sealing the doors beneath them.
* The house uses the L06 extended furnishing schedule with built-up joinery, an open entrance route in place of the console, a landing and exterior terrace approaches. The sanctuary has separated cedar seats, radial aisles, a split court and a connected approach instead of a continuous slab across the pools. Other rooms use procedural furnishings by room type. Some sanctuary assets are deliberately open-air gardens, terraces or groves. Dawn Terrace has extra slat benches. Review geometry includes framing, hardware and shading details where applicable. These are not construction details. Drainage, building systems, glazing behavior and furnishing schedules have not been signed off.
* palette.jpg is generated locally from L06 material colors and procedural grain, stone, metal and planting patterns. No third-party photographs or unlicensed downloads were used. It is a review palette, not a calibrated scan library. The production Blender texture is 2048 × 1024. Compact GLB atlases are 512 × 256. Original project material names are preserved in material extras. Source ownership and licensing remain with the original rights holders. Species names describe stylized regional plant studies, not verified botanical models.
* Architectural LOD1 stays below one quarter of model triangles. Assess silhouette, open surfaces, transparent sorting, light leaks and frame time on the target device. LS35 retains 28 of 72 triangles because of its stair profile. Distinct GLBs embed their own atlas copy. Mesh compression and KTX2 are not used.
* Cycles stills use a temporary neutral ground and sky with CPU denoising. The two motion clips are rendered directly from the model GLBs using a separate ModernGL camera pass with a cut from court to entry. The Blender camera tracks are editable alternatives. Assets are concept-review quality.

### Rebuild in a working copy

Linux, Blender 4.3.2 with Python 3, NumPy, Pillow and SciPy available to the embedded interpreter, Python with the same packages, FFmpeg and Node. For media install moderngl 5.13 and oidn 0.2.1 with CPU support. Use the kit directory as the current directory. The source snapshot is bundled, no live repository or account is needed.

```bash
npm ci --ignore-scripts
python prepare.py
python atlas.py
blender -b --factory-startup --python-exit-code 1 -P components.py
bash run.sh L63-SG-01 L63-SA-01
bash run.sh L63-SG-{02..12} L63-SA-{02..06} L63-CE-{01..06} LS{01..50}
bash validate.sh
python gallery.py review
for id in L63-SG-01 L63-SA-01
do
  blender -b --python-exit-code 1 -P film.py -- "$id" cycles
  blender -b --python-exit-code 1 -P film.py -- "$id" hall
  python flight.py "$id"
done
python post.py
python catalog.py
```

Use a fresh output folder for rerenders. post.py skips existing final PNGs. Each Blender job writes a separate asset directory. Validation checks mesh data, finite positions, materials, metric units and names, reopens the Blender files, and uses Khronos glTF Validator on every export. Generated binaries may have different hashes across runs. The source checksums, dimensions and geometric tests are the repeatability checks. The design handoffs and README-L63.md describe the upstream collection, including files outside this subset.
