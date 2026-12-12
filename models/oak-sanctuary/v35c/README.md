# Oak Sanctuary · V35-C organic production

This is a concept proposal on a synthetic site. It has no parcel placement and has not been professionally reviewed. It is not for construction.

V35-C continues the V34-ARCH organic pilot (`301b7e2`) as the parametric source for the `bm-estate/oak-sanctuary` identity. It keeps the following:

- metric units, two storeys and 3.5 m floor-to-floor;
- **1,114.73 m²** measured enclosed area (target 1,114.84);
- the V34 group order, so that V35-A `models/v35-oak/master.py` categorises objects by index;
- V34 material indices 0–35.

This folder holds source only. Generated binaries stay outside the repository.

## Files

| File | Role |
|---|---|
| `build_oak_v35c.py` | Generator. Every change from V34 is marked `V35-C` inline. |
| `estate_data.py` | Physical material specs, opening assemblies, room schedule, native species register. All values are reference values, not product data. |
| `sections.py` | Section A-A at X = 0, south-gallery junction detail (V34 vs V35-C), and ground and upper plans. All are cut from the generated triangles. |
| `qa/validate.py` | Gate-equivalent checks per object. Uses the V34-B `bmtk/integrity.py` definitions and the V35-A object partition. |
| `qa/junction.py` | Measures the south gallery roof junction at X = 0. |
| `qa/furniture_check.py` | Checks that every room-assigned component lies inside its room, between floor and ceiling. |
| `pins.json` | SHA-256 of the four adapter inputs this source produces (see the environment below). |
| `HANDOFF-V35A.md` | Coordination with Codex V35-A and the V34-B engine. |

## Reproduce

```bash
umask 077; out="$(mktemp -d /tmp/oak-v35c.XXXXXXXX)"
python3 -I models/oak-sanctuary/v35c/build_oak_v35c.py "$out/model"          # ~30 s; --no-veg for a fast build
python3 models/oak-sanctuary/v35c/qa/validate.py "$out/model" "$out/validation.json"
python3 models/oak-sanctuary/v35c/qa/junction.py "$out/model"
python3 models/oak-sanctuary/v35c/qa/furniture_check.py "$out/model"
python3 -I models/oak-sanctuary/v35c/sections.py "$out/model" "$out/drawings" [V34_OUT]
```

Pinned environment: Python 3.13.18, NumPy 2.5.3, scikit-image 0.26.0, matplotlib 3.11.2, x86_64. Two independent builds were byte-identical. Expect a different `scene.bin` digest under another NumPy build: V35-A saw exactly this for V34 (`78d42f80…` under NumPy 2.5.5, against the upstream `1880f021…` that this environment reproduces).

## What changed from V34

1. **South gallery roof junction (V35-E).** At X = 0, V34 left a slot between the great-room shell eave (top +6.765 m, semi-axis 8.255 m) and the wing roof hole (soffit +7.400 m, semi-axis 8.300 m). The slot measured **0.635 m vertically and 0.045 m horizontally**. V35-C replaces both surfaces with one roof assembly built from one field:
   - a single sedum top and a single cedar soffit;
   - fascias welded to every free edge.

   The soffit springs from the vault at +6.80 m and rises over the annulus outside the drum into the wing soffit at +7.40 m. The assembly is a closed, consistently wound shell (0 open edges, 0 non-manifold edges, signed volume +396.5 m³).

   Joining the two roofs creates a valley along the drum. Left alone, that valley was level (+7.194 to +7.205 m). A tapered cricket now raises it to +7.50 m at the south, so it falls about 1.7 % both ways to the open north eave.

   The V34 wing roof had also been clipped at y = 16 m by its triangulation window. That clipping is removed.
2. **Envelope closure.**
   - The upper arrival walls, pond-side spandrels and gallery bulkheads rise to the roof soffit (20 mm bearing embed).
   - The drum glazing head meets the vault spring.
   - The upper gallery overlooks the light well through a laminated glass guard (1.10 m).
3. **Geometry faults, fixed in the primitives.** The fixes were:
   - marching-squares cuts snap to grid corners, and saddle cells are handled;
   - contour seam points are de-duplicated;
   - poles are welded on spheres and rounded boxes.

   Result: 311 → **0** sub-threshold faces and 3 → **0** non-manifold edges.
4. **Furniture.** The V34 kitchen island crossed the guest-suite partition by up to 0.80 m. Dining chairs had backs offset to the wrong side and no legs. Bolsters, tub-chair seats, books and a ceramic vessel floated or were sunk into their supports. All of these are fixed.
5. **Program completed.** Eighteen named rooms:
   - kitchen, dining, library and studio, wellness (plunge pool and steam room), entry hall;
   - primary suite (bedroom, bath and dressing), media lounge, gallery and landing;
   - three guest suites;
   - six bathrooms or WCs.

   Outside are the terraces with furniture and planters, and a zoned natural swimming pond:
   - swim zone 337 m², 2.0 m deep;
   - planted regeneration zone 337 m², 0.10–0.58 m deep;
   - submerged stone wall with its top 0.35 m below the water;
   - swim deck and bronze ladder.
6. **Native Californian planting.**
   - Coast live oak is retained.
   - Engelmann oak replaces the V34 olives.
   - Western sycamore grows at the pond margin.
   - Toyon, lemonade berry, manzanita, California sagebrush, black sage, buckwheat and deergrass make up the scrub and meadow.
   - Bulrush, Santa Barbara sedge and yerba mansa plant the regeneration zone.

   The planting register has 511 records, with indicative WUCOLS ratings.
7. **Metadata.** The build writes:
   - stable component IDs (`OAK-…`) carried by every triangle (`components.json`, triangle runs);
   - room definitions with boundary polygons (`rooms.json`);
   - 44 openings with position-derived IDs, rooms and assemblies (`openings.json`);
   - physical material specifications (`materials.json`).

## Honest limits

- No Blender was available in this session. The V34-B gate was not run. `qa/validate.py` applies the gate's definitions independently: area < 1e-8 m² on float32 coordinates, and edges with more than two faces, counted per object.
- Floating-object and intersection checks were not run. Intended contacts that such a check would flag:
  - wall tops embedded 20 mm into the soffit;
  - the chimney through the roof;
  - pendant cords into the vault.
- Opening and component IDs come from geometry (bearing, level and type) and from explicit names. They stay stable under unrelated edits; moving an opening changes its ID.
- Bathrooms and the kitchen are modelled at concept detail. There is no MEP, structure, Title 24, accessibility or fire-zone determination. The site and hazard zone are synthetic. See the WUI notes in `estate_data.py`.
