# Oak Sanctuary V34-ARCH organic pilot

Concept proposal on a synthetic study with no parcel placement. Not for construction. No professional review yet.

This folder holds the reproducible **source** for the V34 organic refinement of the Oak Sanctuary estate. Generated binaries are not committed here, because this repository is public. That covers the scene, OBJ, renders, plans, SVG and PNG files. See *Artifact storage* below.

## What it is

- `build_oak_v34.py` is a parametric, metric model generator written in Python with NumPy and scikit-image. It writes one coherent model, and every render and drawing comes from it.
  - The plan is a crescent of two-storey wings wrapped around a natural swimming pond. The wings have apse-like rounded stone ends.
  - At the centre is an elliptical double-height great room, 17.0 × 13.0 m. It has a cedar-slatted vault on 28 glulam ribs, an elliptical skylight oculus (5.1 × 3.9 m) and 6.73 m curved glazing.
  - The upper terraces are 3.0 m cantilevers with glass balustrades. The roof shells are thin and lift toward the pond, with cedar soffits and sedum tops.
  - Other elements: a curved organic stair (20 risers), and a monumental stacked-limestone fireplace.
  - Furnishings: a curved sofa, tub chairs, a travertine table and handwoven rattan pendants.
  - Landscape: a pond with an absorption-modelled water body, boulders and a waterfall, coast live oaks, olives, shrubs and deer grass, plus synthetic distant hills.
  - The program is kept from V18 and V21 (PR #12 `fac0ef3`, `build_oak.py`): two storeys, 3.5 m floor-to-floor and **1,114.84 m² enclosed**. The model measures **1,114.73 m² (11,999 ft²)** from its own slab triangles: 689.3 m² ground and 425.5 m² upper.
  - Design change for review: the 36 × 18 m rectilinear footprint becomes the curved crescent. The ground/upper split moves from 648/467 to 689/425 because the great room is double height.
- `pt.c` is an original CPU path tracer written for this pilot, because Blender, Cycles and a GPU are not available in the producing session.
  - It has an SAH BVH, a sun with a soft cone, an analytic sky with a cloud layer, GGX microfacet dielectric and metal, thin architectural glass, refractive water with Beer–Lambert absorption, alpha-tested foliage with translucency, and emissive next-event estimation.
  - It also has aerial perspective, two-point architectural perspective, an albedo/normal/depth-guided à-trous denoiser, and clay, wireframe and cutaway (`cutz`) modes.
- `post.py` handles firefly suppression, ACES-fitted tone mapping, bloom and vignette.
- `plans.py` draws the ground and upper plans, section A-A and the room/opening/material schedules from the same fields.
- `views/` holds the camera files for every delivered image.

## V35-C completion (revision V35-C 0.2)

The residence is now architecturally complete as a concept. See **`SPEC_V35.md`** for the full specification.

- **Gallery roof junction resolved.** The ring wall is replaced by a glulam colonnade and a curved ring beam. The wing roof runs continuously into the vault shell, with a bronze box gutter, and the upper gallery overlooks the great room.
- **Every room planned, walled, doored and furnished at metric scale.**
  - Ground floor: entry, powder room and coat store; library and studio; the wellness suite with steam room, sauna, cold plunge and treatment room; dining, kitchen, wine room and scullery; guest suite 1.
  - Upper floor: the gallery; the primary suite with bedroom, fireplace, dressing room, bath and morning room; the media lounge; guest suites 2 and 3.
  - A new cantilevered stair runs along the arrival wall. V34's stair clipped that wall.
- **Outdoors.** A pond regeneration zone and weir, swim deck, beach, hot pool, fire-pit lounge, and outdoor kitchen with pergola. Planting is denser.
- **Programme preserved.** 1,115.03 m² measured from the model triangles, against the 1,114.84 m² target.
- **Handoff to Blender (Codex V35-A importer, `production/` engine).** `--obj` writes 107 named objects. `components.json`, `materials_spec.json`, `program.json` and `plan_data.json` carry the tags and metric properties.
- `render_all.sh` renders the 13 review views. They come from the unchanged V34 CPU path tracer and are **not** Cycles finals.

## Reproduce

```sh
python3 build_oak_v34.py out            # ~10 s; add --obj for an editable OBJ/MTL with named groups
gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm
./pt out/scene.bin out/mats.txt views/01_exterior_hero.txt ext.raw 64 && python3 post.py ext.raw 01_exterior_hero.png 1.15
./pt out/scene.bin out/mats.txt views/02_great_room.txt int.raw 48 && python3 post.py int.raw 02_great_room.png 1.6
./pt ... views/03_clay.txt clay.raw 24 clay ; ./pt ... views/03_clay.txt wire.raw 8 wire
python3 plans.py docs
```

The generator is deterministic (fixed seeds). Render noise is seeded per image row. Byte-identical PNGs need the same compiler and CPU flags.

## Honest limits of this pilot

- The renders come from a hand-written CPU path tracer at 48–64 samples per pixel with denoising. They are study renders, not Cycles or V-Ray finals. Materials are procedural, with no photographic scanned textures and no licensed vegetation library. Close-up foliage and furniture still read as CG.
- Detailed rooms: the great room. Provisional: the wings, which have partitions, beds and a kitchen island only.
- Not yet modelled: bathrooms, kitchen joinery, the primary suite interior, the garage and service court, the outdoor kitchen, and the fire features.
- Known geometry deficiency (visible in section A-A): at the south gallery, the wing roof (+7.4 m) and the great-room shell overhang (+6.7 m) meet at different heights, leaving an unresolved slot. The next revision closes it, for example by extending the wing roof to the gallery void line.
- Hills, terrain and orientation are synthetic. Nothing is surveyed, georeferenced, sited, entitled or engineered. Every structural statement in `schedules.json` is a concept awaiting a licensed architect and engineers.

## Artifact storage

Rendered PNGs, the scene binary, the OBJ and the plan drawings exist in the producing session and in the founder's chat. There is no approved private storage location yet, so they are **not** in any repository, release or LFS store. Everything can be regenerated from this source with the commands above. This blocker is recorded in lemuria-life #33.

## V41-A (revision V41-A 0.3)

- Wine room door `DOOR-G-WINE` added; the room was fully enclosed in V35-C 0.2. Wine racks moved to the side walls.
- Batch-2 terrace-post guard carried over from `3da4ad7`. Two posts that stood outside the roof shell are removed.
- `qa/oak_connectivity.py` is a room-enclosure check that runs on `plan_data.json`.
- The acceptance package for founder review is `acceptance/ACCEPTANCE_V41.md` and `acceptance/acceptance_v41.json`. It is not an approval.

## V42-A (revision V42-A 0.4)

This revision fixes the door approaches Codex's V42-B probes found blocked, plus three more the same check found:
- **DOOR-G-8 (kitchen / scullery):** the scullery counter now starts clear of the door.
- **DOOR-U-8 (media room):** the media wall is recentred, the console shortened to 2.0 m, and the door is 0.90 m wide at 31.85°.
- **DOOR-U-12 and DOOR-G-11 (guest bedrooms):** the beds moved one bedside-table width away from the doors.
- **DOOR-G-6 (sauna):** the stove is now in the far corner.

Other changes:
- 3,678 zero-area triangles are removed at write time, and component triangle starts are remapped to match.
- `program.json` and `plan_data.json` doors now carry a unit `normal`.
- `qa/oak_door_crossing.py` is a new furniture-aware crossing check. With 0.37 m probes, 0 of 26 doors are blocked (V41-A had 5). Results are in `acceptance/door_crossing_v42.json`.

Still 1,115.03 m², 27 named rooms plus 2 residuals, 26 doors and 109 components.
