# L83-02: Lemuria Signature Estate, rooms finished

The house players already open from Places (1.2.0), with its furniture remade. **Same plan, walls, doors, rooms and walk.** Concept design: not surveyed, engineered, permitted or built, and without a place on the land.

![Before on the left, after on the right, same cameras and light](rooms-before-after.webp)

## What was wrong

The compact model had been thinned by a program. Sofas, beds and throws were torn (the dark cracks on the left), cabinets were flat sheets, and tree bark took 43,920 triangles while a bedroom had 2,427.

## What changed

| Piece | Now |
|---|---|
| 9 sofas | boxed seat cushions, 145 mm thick, crown 35 mm, sat-in dents of 18 to 30 mm, 6 mm sewn cord on the arris; back cushions lean 12 degrees |
| 12 armchairs | oak frame: 36 mm legs, 60 mm arm rests, rails; loose cushions |
| 4 beds | channelled headboard, duvet that hangs in folds at three sides, turned-back edge, fringed throw, four pillows with drawn corners |
| Cabinet leaves, 4 bedrooms, kitchen, scullery, dressing, bath | 62 mm frame, bead, panel sunk 9 mm, 4 mm eased edge, 5 mm gaps; the old pulls still sit on them |
| Kitchen | tops with an 8 mm eased edge and a shadow line under them, deep drawers under the hob, island in four slabs with 3 mm joints, hand-made tiles each a little proud and a little turned |
| Two showers | the same tile, upright; folded towels, one over the tub |
| 5 windows | linen on a bronze rod, pinched at the head, fuller at the hem, 0.17 m from the wall at most |
| Chimney, rugs | 12 mm dressed arris; fringe |

Paid for by the trees (wood at a third of its triangles, same shape), lamp globes, and the round window grilles, now flat 20 mm bar.

| In the game's file | Before | Now |
|---|---|---|
| Triangles | 249,713 | 249,436 |
| Draws | 98 | 98 |
| File | 8.06 MB | 8.84 MB (the test allows 9.2) |
| File, compressed | 3.04 MB | 2.95 MB |

These come from the game's own `import-signature.mjs`, run on both files with a stand-in for the 1.1.0 file it reads the old room outlines from.

## For Paul: taking it into Worlds

`app/scripts/assets/signature.json`: three values change.

1. `commit`: the commit of this branch.
2. `folder`: `docs/master-plan/l83-02/estate/models`
3. `model[1]`: `sha256sum lod-1.glb`, also in [`register.json`](register.json).

`collision` and `navigation` are the same bytes, so their hashes stay. The importer skips a house that already says 1.2.0: build the estates again first, or the old rooms stay.

## Checks

- `node --test tests/*.test.mjs`, five new in `l83-estate-rooms`.
- Walls, floors, ceilings, windows, roof, joinery and all 40 door leaves: the same 27,562 triangles, corner for corner.
- Remade furniture stands at most 0.06 m outside what stops the walker. The clear floor around the standing places is as before, except 1.16 m instead of 1.29 in the primary bedroom and 1.32 instead of 1.40 in guest suite 2, where the duvet now hangs over the edge.
- **Not done:** the game itself, a phone, a graphics card. The pictures come from a small offline viewer with plain colours; the game adds wood, stone and linen pictures by surface name.

## Make it again

```sh
git show 35ed7c6b627d0abf1b015baf5d65343a1cc59375:docs/master-plan/l69-b/models/lod-1.glb > in.glb
python3 docs/master-plan/l83-02/estate/source/craft_estate.py in.glb out.glb      # numpy, scipy; same bytes each time
```

`source/shapes.py` holds the reusable pieces (dressed block, cushion, sewn cord, pillow, cloth, cabinet leaf, tiles, flat ring, edge-collapse simplifier). `source/cameras.txt` holds the views.
