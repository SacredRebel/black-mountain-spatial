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
| `build_signature_l66.py`, `kit_l66.py`, `plants_l66.py`, `textures_l66.py` | the editable source; one command writes the `.blend` |
| `render_l66.py`, `film_l66.py`, `drawings_l66.py`, `export_l66.py` | stills, walkthrough, plan and sections, runtime GLBs |
| `library/library.v1.json` | shared versioned index: every file with SHA-256, for Spatial and Worlds |
| `library/pack.json` | the same models as a study pack in the contract of `twin/asset-preflight.mjs` |
| `library/lemuria-signature-estate/` | LOD 0, LOD 1, collision, navigation (one anchor per room) |
| `drawings/`, `renders/` | PDF set at 1:100, review-size stills |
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

## For review

* **Axis.** The gate meets the garden with fixed window W42, so the ceremonial axis is a view, not a walk. Garden doors at W42 would open it. Built as drawn.
* **Wellness.** The pool and plunge rectangles overlap by 0.10 m in the drawings. L66 trims the plunge.
* **Guest suite 1.** The wardrobe stands 0.72 m in front of window W59. Built as drawn.
* **Sections A to C** come from the model; no structure is designed.

## Not done

8K stills, walking tests inside Lemuria Worlds itself, placement on the map, engineering of any kind. The other founding estates are in the L66-02 lane.
