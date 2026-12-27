# L83-02: the Temple of Resonance and its district, carved

Twelve existing L72-06 buildings, made finer. **No new building, place or plan.** All stay concepts: not surveyed, not engineered, not permitted, not built.

![Before and after, same camera and sun](temple-before-after.webp)

## What changed

| Part | Before | Now |
|---|---|---|
| Temple windows | dark slabs on a closed wall | 28 real openings with splayed stone sides and bronze lattice; daylight reaches the floor |
| Columns, all buildings | shallow ripples in a block-wall picture | carved flutes (sixteen at 50 mm on the temple, twelve on small shafts), turned foot, two rows of leaves under the square top |
| Over each temple door | bare wall | a 2.9 m carved plate, drawn with the formula of the Resonance floor in Mark's L71-01 generator |
| Temple floor | plain paving | the eight-pointed star of L71-01, bound in bronze |
| Frieze | four thin tubes running through each other | four strands that pass over and under |
| Hall walls | bare plaster | pilasters and 2.5 m of timber battens at different depths |
| Lobby roofs, all buildings | came through the wall and showed inside | stop within the wall |
| Planting | rounded lumps | separate leaves and blades |

## What did not change

- The walls to walk into: equal to `walk-l72.json` in all twelve, box for box.
- The far models: byte for byte.
- Doors, seats, gong, bowls, sites, heights and names. No sign of any living tradition is used.
- The Temple of the White Buffalo and the Indigenous Wisdom Center stay held.

## Weight

The temple went from 152,966 to 151,414 triangles, 22 to 24 draws and 5.30 to 5.53 MB; its pictures take 36 MB on the card instead of 29. Eleven others are in [`register.json`](register.json); all twelve stay under the limits in `tests/l72-resonance.test.mjs`.

## For Paul: taking it into Worlds

`app/scripts/assets/temple-district.mjs` on `worlds/L81-05-sacred-integration` pins these files. Two values change:

1. `base`: replace commit `1811c89…` with this branch's commit.
2. `pins.models`: replace with the SHA-256 of `models-l72.json` at that commit (`sha256sum docs/master-plan/l72-06/models-l72.json`).

`pins.sites` and `pins.walk` stay. Nothing else is needed: same file names, same collider counts.

- Parts without a picture (bronze, glass, leaves) no longer carry texture coordinates.
- `glass` is see-through and now has a room behind it. If the renderer casts shadows, leave `glass` out, or the windows will not light the floor.
- Far columns are still sandstone and near ones pale limestone. Look at the change at 72 m.

## Checks

- `node --test tests/*.test.mjs`: 287 of 287, five of them new (`l83-temple-craft`).
- `node make.mjs out && node route.mjs && node adopt.mjs out` in `l72-06/source`: all step-free routes pass.
- **Not done:** the game itself, a phone, a graphics card. The pictures come from a small offline viewer, not the game's renderer. There is no `.blend`: no Blender here; the source is the generator.

## The four reels

Only the captions could be read, not the videos or the prompts, which are sent by direct message.

| Reel | Techniques named | Use here |
|---|---|---|
| DhcIL_nzf7C | L-systems, parallax occlusion mapping, skeletal animation, marching cubes, behaviour trees | L-systems for trees next; parallax only near and on desktop |
| DhYORTdzDAp | hydraulic erosion, crepuscular rays, interior mapping, quaternion rotation | erosion for Sky Sea stone; interior mapping for far village windows |
| DhaBMhwTrjd | twelve steps: Pixal3D, Direct3D-V3, GNM Head, Google Flow, GEM-X, Blender | a route for characters; each licence must be read first |
| DhZ-atpKWaC | none named | nothing to take |

The idea they share, one named technique instead of an adjective, is how this pass was made.
