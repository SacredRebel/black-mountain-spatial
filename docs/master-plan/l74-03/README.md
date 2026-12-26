# L74-03 — Architectural asset factory

An integration candidate for Paul. Nothing in the app, the map data or the live site is changed by this folder.

Every building is a concept design: not surveyed, engineered, approved, permitted or placed.

## What is here

- `factory/` — the generator, its checks and the packaging scripts. It reads the L59, L60 and L63 drawings in this repository and writes finished assets.
- `registry/asset-registry.csv` and `.json` — one row per model with files behind it.
- `registry/reconciliation-163.csv` — each of the 163 building records, what the map shows today and which candidate fits.
- `registry/validation.json` — the result of the file checks for every asset.
- `INTEGRATION.md` — steps for Paul, and the decisions that belong to Mark.
- `RECEIPT.md` — sources, counts, test results and what is still open.

The built files are on the branch `l74-03/asset-files`: masters, runtime, far, collision and navigation models, pictures, and the material library up to 2K. It has no shared history with `main`, so that hundreds of megabytes never land there by a merge. The textured `-hero.glb` files and the 4K and 8K maps ship as zip files, or the factory makes them again.

## What each asset folder holds

| File | Purpose |
|---|---|
| `<id>.blend` | Editable master: architecture, joinery, furniture, day and night lights, cameras, anchors, collision and navigation in separate collections. Textures are linked at `../../../tex` |
| `<id>-hero.glb` | Textured model, 1K maps for village, sanctuary and signature estates, 512 for the rest. Each door leaf is its own node with its pivot at the hinge |
| `<id>.glb` | Runtime model in the Worlds material names, with the `interaction` node |
| `<id>-lod1.glb` | Far model, at most two draws |
| `<id>-collision.glb`, `<id>-nav.glb` | Walls, floors, stairs and furniture to collide with; floor area reachable by a 0.22 m radius body |
| `<id>.json` | Dimensions, rooms, doors, lights, hashes, and every correction made to the drawing |
| `<id>-day.webp`, `-night.webp`, `-interior.webp` | Cycles thumbnails |

Units are metres, +Y up, front to +Z, grade at 0, finished floor at +0.30.

## Make them again

Python 3.13 with `bpy==5.3.1 shapely mapbox_earcut numpy pillow requests pytest`.

```
python textures.py TEX --hero8k          # 18 CC0 materials from Poly Haven, 512 px to 4K, three also at 8K
export L74_TEX=TEX
python batch.py OUT                      # all 112; resumes where it stopped; --only REGEX --force for some
python validate.py OUT                   # file checks, no Blender needed
python reimport.py OUT 0 1               # opens every master and re-imports every GLB
python navcheck.py 0 1                   # walks every plan, no files needed
L74_SAMPLE=OUT/village/l74-ch-a-cluster-home-hearth pytest test_validate.py
python cinematic.py MASTER.blend CONTEXT OUT_DIR
```
