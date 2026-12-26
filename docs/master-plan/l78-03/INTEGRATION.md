# For Paul: taking an asset in

Nothing here is merged, deployed or placed on the map.

1. **Choose** from `registry/production-registry.json`. `reached` is the stage and `missing` says what stops it.
2. **Take the file** from branch `l78-03/asset-files`, folder `<family>/<id>/`, or from the zip of the same name.

| File | Use |
|---|---|
| `<id>.glb` | What the game loads; materials carry the canon names |
| `<id>-lod1.glb` | From far away |
| `<id>-collision.glb`, `<id>-nav.glb` | Solid shapes and walking surface, for engines that need meshes |
| `<id>-hero.glb` | With surface maps; for stills and other engines |
| `<id>.blend` | Editable master, pictures packed |
| `<id>.json` | Size, rooms, doors, source, licence, hashes |

3. **Bring it in** by the route in lemuria-worlds, `docs/design/new-version-of-an-asset.md` (`swap.mjs`). For the 330 finished existing models the game already has the same shape, so there is nothing to swap unless you want the collision or walking meshes.
4. **Do not add `-hero` files to the game as they are.** They are heavier than the budgets.

**Hold back:** the five new designs until Mark approves them, the Lost Star Calendar until its text is reviewed, and anything with a `hold` in the registry.

**Goes together with L79-01:** `lemuria-worlds`, branch `worlds/L79-01-physical-detail`, changes how these materials are drawn. Neither branch needs the other.
