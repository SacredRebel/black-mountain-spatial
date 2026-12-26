# For Paul: bringing these in

Nothing here is applied. Take it in the order below, or in parts.

## 0. Get the files

```
git clone --depth 1 --single-branch -b l74-03/asset-files https://github.com/SacredRebel/black-mountain-spatial l74-files
python docs/master-plan/l74-03/factory/validate.py l74-files/assets --no-hero     # from l74-03/architectural-factory; needs numpy, shapely, pillow
```

## 1. New versions of buildings Lemuria Worlds already serves

`asset-registry.csv` has a `worlds_id` column: where it is filled, the candidate is a new version of that served building and should keep its id, page and place. Lemuria Worlds has its own way in (`docs/design/new-version-of-an-asset.md`):

```
cd app
node scripts/assets/swap.mjs <file.glb> --look                      # measure only
node scripts/assets/swap.mjs <file.glb> --for <worlds_id> --commit <sha> --path <path>
```

Checked here: `--look` reads these files. It did not settle on the visitor centre by itself and asked for `--for`, so always give the id.

The runtime model carries its own `interaction` node (rooms, doors, colliders, stairs, levels), so the building's own walk check (`drawn-check.mjs`, `residence-check.mjs`) must be run after the swap. It has **not** been run here.

## 2. The 85 records that show no model today

`registry/placements-candidate.json` holds rows in the format of `twin/data/placements.json`. The files need an address first. Place and turn are not decided: `turn` is 0 everywhere. 64 cluster homes share three models in rotation, so check neighbours for repeats.

## 3. Before anything goes live

- Main moved after this work began (`06f2186` to `80889a7`, the M5 round: solid buildings, steps to the ground). These models have drawn steps and ramps to grade at the entrances; the M5 foot checks have not been run on them.
- The runtime files that pass the building budget (14,000 triangles, 14 draws, 1.4 MB) are listed; four are over and named in `validation.json`.
- Hero files are for close views, film and stills. They are not made for the map: up to several dozen draws each.

## Decisions for Mark

| Building | What the drawing leaves open |
|---|---|
| Lemuria Headquarters (CE-01) | The stair arrives upstairs at no room: nine of the ten upper offices cannot be reached |
| Canopy Estate (LE-07) | The house stands on posts and no stair up to it is drawn |
| Quatrefoil Estate (LE-08) | The only outer entrance is across the pool |
| Vesica House (SG-05) | Closed pockets behind three doors; already held in the L70 receipt |
| Spiral Ramp Observatory House (SG-12) | The upper hall is reached by the outer spiral ramp, which the navigation mesh does not cover yet |
| Crystal Light Residence | The upper door opens over the stair flight; the upper floor is cut off |
| Forest Sanctuary | Two attic doors are 1.32 m and 1.13 m high under the roof slope; one guest suite is cut off |
| Golden Spiral House (SG-04) | The planted light well has no door. This looks intended |

Smaller corrections (a door moved clear of a stair, a stair shifted in its room, a doorway drawn twice) were made and are written into each asset's JSON under `corrections`.

**Held and not modelled:** Temple of the White Buffalo and Indigenous Wisdom Center. No written cultural permission is in the repositories. The Sanctuary of Stillness (SA-01) is modelled but still flagged for review by the consulting partners.

**New designs, to approve or replace:** Cluster Home Hearth, Porch and Court, the Garden Accessory Dwelling and the Resort Hotel Wing. The records had a size and no drawing; these five were designed in L74-03.
