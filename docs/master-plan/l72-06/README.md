# L72-06 Temple of Resonance and Sanctuary District, on the map

Twelve buildings, modelled inside and out, each on a candidate site. **All are concepts: not surveyed, not engineered, not permitted, not built.** The approved position of the Temple of Resonance is still open.

| Building | Inside |
|---|---|
| Temple of Resonance | round hall under a lantern, tiered seats, sixteen lanterns, gong and bowls, four double-door lobbies |
| Earth, Water, Solar, Air, Resonance, Celestial and Silence Chambers | each with its own walls, frieze and fittings, and two opposed double-door entrances (Air is open) |
| Lotus Court | covered walk round an eight-lobed pool, planted corners |
| Thermal Courts | warm, tepid and cool courts with steps, rails and a transfer lift; changing house |
| Secluded Pavilions, Botanical Court | five screened pavilions; raised beds and a planted arbour |

## Why they stand apart

The plan is one campus. No single spot on the ranch passes the mapped rules for it, nor for the temple campus or the district alone; most of the tested ground is mapped landslide or liquefaction zone. `site_l72.mjs` therefore finds one site per building, within 300 m of the temple, checking every metre of each footprint. All are in Founders Estates (A), off the mapped archaeology layer. Territory G is excluded.

## Lineage

- The Temple follows the recovered L71-01 plan (16 m radius, 12 m eaves, four doors). The chamber roofs are lower than L71-01, so they stay under 35 ft.
- The L71-02 chamber models, L71-03 craft library and L71-06 district modules have **not** been recovered. Everything here is new L72-06 work and does not replace them.
- The craft pieces (benches, gongs, bowls, basins, lanterns, screens) are original and use no symbols from any living tradition.
- The Temple of Sound (L66-MW-02) is separate and unchanged. The Temple of the White Buffalo and the Indigenous Wisdom Center stay held, with no design.
- Left out: the sunken sanctuary (the map cannot show a floor 6 m down), and the observatory and amphitheatre (L66-MW-11 and 08 already cover them).

## What changed in the map

- `twin/data/placements.json`: twelve rows added, no other row touched.
- `twin/walk-models.mjs` and small hooks in `twin/index.html`: a row with `walk` has real floors and walls here, and its card says "Walk in". Other rows behave as before.
- Tests: `l72-resonance.test.mjs` and `l72-resonance-browser.mjs` are new. The building count in `m2-collection` goes from 107 to 119. `l68-integration` lists these rows as waiting for a Worlds page; `walk-heading` gets an empty list for the new hook.

## Rebuild

```sh
cd docs/master-plan/l72-06/source && node make.mjs out && node route.mjs     # models, then a wheelchair-width route check
node adopt.mjs out                                                             # same folder: publish them, if walls and routes are unchanged
python3 relief.py textures                                                     # same folder: the carved-stone picture (numpy, opencv)
node docs/master-plan/l72-06/site_l72.mjs --write                              # sites
node docs/master-plan/l72-06/manifest_l72.mjs --place                          # map rows
```

The near models were carved in [L83-02](../l83-02/README.md): `source/craft.mjs` and `source/temple-craft.mjs`.

## Read this before using it

- **Height:** the temple is 80 ft. It breaks the mapped 25 ft rule, and the 35 ft exception. Its card says so.
- **Ground:** it falls 3 to 8 m under each footprint. The banks are drawn, not engineered, and there is **no step-free way up them yet**, or between buildings.
- **Step-free** was checked only inside each building, 0.915 m wide, from the south edge of its own ground.
- **Archaeology:** being off a mapped layer is no substitute for a survey and tribal consultation.
- **Homes:** Founders Estates is the homes territory. Whether a temple belongs there is an open decision.
- **Worlds:** the rows name `/worlds/resonance?space=...`, which does not exist yet, so no link to it is shown.
- **Not tested** on a graphics card, phone or headset.
