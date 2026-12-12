# V35-C → Codex V35-A / V34-B handoff

This handoff is for the V35-C branch `v35/c-oak-organic`. It is based on `v35/a-oak-master` at `b1f90e9`. The V35-A files (`models/v35-oak/*`, `scripts/v35-oak-organic.json`, `scripts/verify_v35_oak.py`) and `production/` are **not modified**. Neither V35-C nor this handoff adds a renderer or a Blender adapter.

## What V35-C hands over

`build_oak_v35c.py OUT` writes the adapter inputs in the format of V35-A `extract.py` (`groups.json`, `mats.txt`, `program.json`, `scene.bin`). It also writes `rooms.json`, `openings.json`, `components.json`, `materials.json` and `planting.json`.

Compatibility with `models/v35-oak/master.py`:

- The 25 V34 groups keep their **indices**. Interiors are still 13, 14, 15 and 23.
- Three groups are appended at 25–27. Their names start with `Landscape`, so they land in the Landscape collection.
- Some groups were renamed to describe their new content:
  - 5 → `Upper facades | glazing, stone, roof closure`
  - 7 → `Gallery | …`
  - 8 → `Great room | glulam ribs, oculus curb and skylight`
  - 9 → `Roof assembly | continuous sedum envelope, cedar soffit, fascia`
  - 10 → `Wing roofs | upper ceilings and cantilever columns`
  - 15 → `Wing interiors | …`
  - 22 → `Landscape | Engelmann oaks and western sycamores`
  - 23 → `Interior | potted toyon`
  - 24 → `Landscape | native chaparral and coastal sage scrub`
- Materials 0–35 are unchanged. Materials 36–57 are appended.
- `master.py` and `verify_v35_oak.py` contain nothing specific to 25 groups or 36 materials.

## One change needed on the V35-A side

`master.py` checks its inputs against `pins.json` next to itself. The V34-B engine stages that file from `model_dir`, so V35-C inputs fail that check by design.

Proposed minimal change, for the owner of V35-A to make: read pins from `$BMPROD_PINS` when it is set, otherwise from the adjacent `pins.json`. Then add a job alongside `scripts/v35-oak-organic.json`:

```json
{"id":"bm-estate/oak-sanctuary","name":"Oak Sanctuary organic production","version":"v35c-r1","model_dir":"models/v35-oak",
 "stages":[
  {"id":"organic-master","kind":"blender-script","label":"Import V35-C arrays","workspace":"organic","script":"master.py",
   "env":{"BMPROD_PINS":"{repo}/models/oak-sanctuary/v35c/pins.json"},"outputs":["oak-organic.blend"]},
  {"id":"organic-materials","kind":"toolkit","tool":"qa_materials","after":["organic-master"],"open":"{ws:organic}/oak-organic.blend","gate":"blocking"},
  {"id":"organic-geometry","kind":"toolkit","tool":"inspect_master","after":["organic-master"],"open":"{ws:organic}/oak-organic.blend",
   "params":{"expected":{"enclosed_area_m2":[1114.7,1114.8]},"rooms":["OAK-RM-G01","…18 ids from rooms.json"],"floating":{"enabled":true,"allow":["pendant","Roof assembly","Gallery","cantilever columns"]},
             "intersections":{"enabled":true,"ignore":[["Roof assembly","Upper facades"],["Roof assembly","Gallery"],["Roof assembly","fireplace"],["glulam ribs","Roof assembly"]]}}}]}
```

`{repo}` and `env` are resolved by `bmprod/jobs.py`. `inspect_master` currently only checks that `rooms` is non-empty, so pass the 18 room IDs from `rooms.json`. Inputs go to `$BMPROD_HOME/input` with `python3 -I models/oak-sanctuary/v35c/build_oak_v35c.py "$BMPROD_HOME/input"` (the directory must be fresh).

## Findings for V35-A

1. **The V34 scene digest is environment-dependent.** In this session (NumPy 2.5.3), the unmodified V34 generator reproduces the upstream `scene.bin` digest `1880f021…b81b9` byte-for-byte. Your pin `78d42f80…f3204` came from NumPy 2.5.5. The other three files match your pins. The source is therefore not at fault; the pin depends on the build environment. Record the NumPy build with every pin.
2. **The gate failure on V34 reproduces exactly** with the gate's definitions:

   | Object | Degenerate faces | Non-manifold edges |
   |---|---|---|
   | Ground façades | 5 | — |
   | Upper façades | 6 | — |
   | Wing roofs | 4 | 3 (at X = 0, z = 6.9) |
   | Great-room furniture | 296 | — |
   | **Total** | **311** | **3** |

   V35-C: 0 / 0. It also has 0 zero-length edges and 0 winding faults in Architecture and Interiors.
3. **Floating and intersection checks** can be re-enabled for V35-C. Each object is now a single coherent mesh. The intended contacts are listed in the allow and ignore lists above.

## Not done here

Blender is not available in this session, so the V34-B stages were not run. Nothing was rendered.
