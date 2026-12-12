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

## Batch 2 (V34-ARCH + V34-B convergence, 2026-12-11)

Same model, same program (1,114.73 m² measured), revised in place. Run `render_batch2.sh`.

- **Roof junction closed.** Where the wing-roof band reaches the great-room shell, the shell soffit now rises smoothly from the +6.80 m spring line to the wing-roof soffit (+7.2 to +7.5 m around the rim; +7.40 m at the south gallery), and takes the wing roof's thickness. The wing roof is clipped to the same ellipse (`s > 1.25`) as the shell edge (`s = 1.27`), so the two surfaces overlap by about 0.13 m. Checked at 2,444 rim samples where both roofs exist: soffit and top surfaces agree within 0.01 m. The gallery void walls rise to +7.40 m into the shell. The rim fascia remains only where the shell edge is free. See `JN_S`, `JN_CLIP`, `jn_w` in `build_oak_v34.py` and section A-A.
- **Kitchen and dining (ground, east):** curved natural-oak pantry walls, a quartzite counter with a full-height splash, a sculpted plaster hood, floating shelves with light lines, a walnut island with quartzite waterfall ends, sink and bronze tap, four stools and three rattan pendants. Also an oval walnut dining table for eight under a four-pendant cluster.
- **Primary suite (upper, west):** a bed on a curved headboard wall, a dressing room behind it with wardrobes and a marble-topped island, and reading chairs at the pond glazing.
- **Luxury baths, in both apse ends (primary upper west, guest ground east):** a marble floor and cladding, a floating walnut double vanity with a mirror and concealed light, a walk-in shower with a low-iron glass screen, a marble bench and a bronze rain head, and a freestanding oval stone tub on the pond glazing with a bronze floor filler.
- **Defect fixed from batch 1:** two terrace olive trees, at (-17.5, 13.5) and (16.8, 13.2), stood inside the apse wings and grew through the spa and the bath rooms. They now stand on the pond terraces at 3.0 m.
- **New views:** `07_kitchen_dining`, `08_primary_suite`, `09_primary_bath`, `10_poolside` and `12_cutaway_upper`.
- **Still not detailed:** WC compartments, the wellness spa interior, the library, guest suites 2-3, the garage and service court, the outdoor kitchen and the fire features.
- **Renderer:** still `pt.c`, not Cycles. The batch 2 session had no Blender, because `pip install bpy` is blocked by network policy there. The OBJ (`--obj`) is the hand-off to a Blender-capable session, which imports it with `production/` (V34-B) and saves the `.blend` master.

## Artifact storage

Rendered PNGs, the scene binary, the OBJ and the plan drawings exist in the producing session and in the founder's chat. There is no approved private storage location yet, so they are **not** in any repository, release or LFS store. Everything can be regenerated from this source with the commands above. This blocker is recorded in lemuria-life #33.
