# L66: Lemuria Signature Estate, editable master, interiors, drawings, stills, film and runtime models

**Concept design. Not surveyed, engineered, approved, placed or permitted.** 8,431 sq ft, one storey, 27 rooms, on a ceremonial axis.

## What is what

| | |
|---|---|
| Recovered original | none. No `.blend`, GLB or render of this estate by L08 has been found. If one turns up, it takes precedence |
| Reconstructed | rooms, walls, doors, windows, skylights, roofs, drawn furniture, gardens: from `../l61/production/lemuria-signature-estate/production-l61.json` and the L61 landscape file |
| New in L66 | everything in `design-development-l66.json` under `added` and `changed_from_drawings`: clerestory, joinery, hearth, kitchen, dining, library and bath furniture, materials, lighting |
| Reference | L60 and L61 drawing sheets, L58 geometry language (seed of life, 0.6 m module) |

The ground, skyline and trees in the pictures are the mapped Black Mountain terrain and tree points at a view-only site (twin frame x 5860, y 2250). It is **not a placement**: D3 and D4 are open. See `library/lemuria-signature-estate.placement.json`.

## Files

| Path | Holds |
|---|---|
| `build_signature_l66.py`, `revisions_l66.py`, `kit_l66.py`, `plants_l66.py`, `textures_l66.py` | the editable source; one command writes the `.blend` |
| `render_l66.py`, `film_l66.py`, `drawings_l66.py`, `export_l66.py` | stills, walkthrough, plan and sections, runtime GLBs |
| `library/library.v1.json` | shared versioned index: every file with SHA-256, for Spatial and Worlds |
| `library/pack.json` | the same models as a study pack in the contract of `twin/asset-preflight.mjs` |
| `library/lemuria-signature-estate/` | LOD 0, LOD 1, collision, navigation (one anchor per room) |
| not here | the `.blend` master, textured GLB, drawing PDF (1:100), 17 stills and the film. `production/INTEGRATION.md` keeps these private; the owner has them and `library/library.v1.json` lists their hashes |
| `runtime-check-l66.json`, `test_l66.py` | measured results and tests |

## Rebuild

    pip install bpy==5.3.1 numpy pytest pillow              # Python 3.13
    python textures_l66.py TEX 2048
    python build_signature_l66.py OUT TEX                   # writes OUT/lemuria-signature-estate-l66.blend, about 7 s
    python render_l66.py OUT/lemuria-signature-estate-l66.blend STILLS 3840x2160 24 "INT 01" "EXT 01@dusk"
    python drawings_l66.py OUT/lemuria-signature-estate-l66.blend DRAWINGS
    python export_l66.py OUT/lemuria-signature-estate-l66.blend DELIVERY TEX
    python film_l66.py OUT/lemuria-signature-estate-l66.blend FILM 960x540 8
    node verify_runtime_l66.mjs DELIVERY library/pack.json  # needs three 0.170 on the module path
    python library_l66.py DELIVERY_ROOT
    L66_MASTER=... L66_ROOT=... python -m pytest -q test_l66.py

A rebuild was compared: the runtime GLBs, navigation and colliders came out byte-identical. The `.blend` hash differs each time.

## Versions

* **1.0.0**, commit `b505190`: as drawn.
* **1.1.0**: owner's revisions R1 and R2, open basins. Use this one; the drawing PDF that 1.0.0 carried in this public folder is withdrawn to private storage.

## Owner's revisions, 2026-12-23 (`revisions_l66.py`)

* **R1, garden doors.** Window W42 is now a 2.4 m pair of glazed doors (D42) with sidelights, in line with the front gate. The axis can be walked from the forecourt to the great room. The gate's second sofa and its bench moved out of the way.
* **R2, guest suite 1.** The wardrobe moved from in front of window W59 to the wall beside it.

The L61 drawings and contract are unchanged; L06 may want to carry both into the next drawing issue. D42 has no roof over its garden side beyond the drawn eaves.

## For review

* **Wellness.** The pool and plunge rectangles overlap by 0.10 m in the drawings. L66 trims the plunge.
* **Sections A to C** come from the model; no structure is designed.

## Which model each picture shows

The review of the 4K stills found the ground sheet lying over the indoor pool. It is now cut open at all four waters, and `test_water_shows_its_basin` guards it. Five stills without water (INT 01, INT 02, INT 09, EXT 01 dusk, EXT 02) and film frames 1 to 230 come from the master just before that fix (`b2c9e79f...`). The two masters were rendered at the still cameras with the same seed and compared: those five views differ only by scattered sampling noise. Each still's row in `library/library.v1.json` names its own master.

## Not done

8K stills (seven stills are 3840 x 2160, ten are 2560 x 1440, the 18.9 s film is 960 x 540), walking tests inside Lemuria Worlds itself, placement on the map, engineering of any kind. The other founding estates are in the L66-02 lane.
