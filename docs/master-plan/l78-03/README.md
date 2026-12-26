# L78-03 — asset factory, second batch

Branch `l78-03/asset-factory`. The built files are on `l78-03/asset-files`, which is **not to be merged**.

| Look here | For |
|---|---|
| [`registry/production-registry.json`](registry/production-registry.json) (and `.csv`) | Every design, its stage C0 to C7, and why it stops there |
| [`RECEIPT.md`](RECEIPT.md) | What was recovered, built, checked, and what is still open |
| [`INTEGRATION.md`](INTEGRATION.md) | How Paul can take one asset into the game |
| [`previews/`](previews) | Contact sheets |
| [`pipeline/`](pipeline) | The scripts |

## Stages
C0 concept only · C1 editable geometry · C2 complete exterior · C3 complete interior · C4 furnished, with surface maps · C5 light enough to run, with a lighter version, collision and walking surface · C6 can be walked or met in the game · C7 accepted.

`production.py` opens every file and works the stage out from what passes. Nothing is typed in except the concepts that have no file. C7 fails for everything because no acceptance record exists.

## Run it again
```
python enrich.py OUT 0 1            existing buildings: maps, collision, walking surface, Blender master, pictures
python finish.py OUT 0 1            single things: furniture, instruments, plants, creatures, worlds
python complete.py OUT 0 1          adds a missing lighter version, collision or walking surface
python unreal.py WORK OUT 0 1       copies without WebP
python masters.py WORK 0 1          opens every file in Blender and compares it with its record
python production.py WORK WORLDS DEST       the registry
python test_production.py WORK WORLDS       damages eight assets and expects each to be caught
python package.py WORK REGISTRY OUT         the zip files
```
WORK holds the built files, WORLDS is a lemuria-worlds checkout after `npm run assets`.
