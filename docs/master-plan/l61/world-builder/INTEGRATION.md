# Adopting the L61 component library in the Lemuria World Builder

Status: PROPOSAL for the Worlds owner. Nothing here has been applied to the lemuria-worlds checkout, and no
decision is made on the questions marked OPEN. the owner retains integration authority.

## What this is
`lemuria-components.mjs` is data plus pure functions. It has no dependencies, no state, no renderer and no
registry. The builder keeps its own Draft v1, its own `Model` renderer, its own footprint/collision code and
its own merge logic. The library only answers: what is the geometry and footprint of component X with
parameters P, and is this layout sensible.

Files (all in `docs/master-plan/l61/world-builder/`):
- `lemuria-components.mjs`: 24 components, `normalise`, `toPiece`, `footprintFor`, `suggestFor`, `layoutCheck`.
- `components-l61.json`: generated catalogue (`node export-components.mjs`), safe to import as data.
- `lemuria-components.test.mjs`: `tsx --test lemuria-components.test.mjs` (37 tests; `node --test` skips the
  real-builder compatibility test because the builder is TypeScript).
- `sheet-components.svg`: A3 plan sheet (`node draw-components.mjs`).

## Contract that stays unchanged
- Draft v1: `{version:1,name,status:'concept_only',pieces:[{id,kind,x,z,rotation,scale}]}`.
- Kinds stay `temple|garden|water|home|learning`; every component maps to one of them.
- `validateDraft`, `cleanDraft`, 40-piece limit, +-15 m, scale 0.5-2, `mergeLayouts`, `footprintBlocks`.
- `toPiece` always writes `scale: 1`. Scale is never used to fake a dimension; change a parameter instead.
- Units: metres, Y up, front = +Z, origin at grade under the footprint centre. This matches the builder's
  `rotation` convention (checked against `footprintBlocks`).

## Three call sites (sketches, not applied)
1. World-Builder add-asset panel (`WorldBuilder.tsx`, the "Add asset" button). Next to the kind select, list
   `COMPONENTS.filter(c => c.kind === kind)`. On add: `const piece = toPiece(c.id, params, {id, x:0, z:0, rotation:0})`.
   The existing `setDraft` and `editPiece` code is unchanged.
2. Footprints for walking and collision (`DraftWalk`, `world-footprints.ts`). Where the builder builds its
   `footprints` record from imported assets, add `[p.id, footprintFor(componentId, params)]` for component pieces.
   `footprintBlocks` already accepts `{width, depth}` and multiplies by `scale` (1 here).
3. Layout review (`CommunityDesignReview` or a status line under the canvas): `layoutCheck(draft, footprints)`
   returns `{ok, messages[]}` with codes `overlap`, `narrow-path`, `out-of-bounds`, `edge-beyond-bounds`,
   `too-many-pieces`. It reads the draft and never edits it.

Optional: `Model` can draw `generate(params).solids` (boxes, cylinders, vertical prisms; materials are plain
names such as `stone`, `timber`, `soil`) instead of the placeholder meshes. The solids are plain data, so the
builder's own three.js code stays the only renderer. `suggestFor(goal, input)` can feed a help panel.

## OPEN: where do parameters live? (needs the owners' decision)
Draft v1 has no field for parameters and `cleanDraft` drops unknown fields, so a piece saved today forgets
that it was, say, a 3.6 m raised bed. Until the owners decide, components are placed at default parameters,
and the footprint a piece gets is the default footprint. Options for a decision, not a recommendation:
- (a) draft v2 with `pieces[].component` and `pieces[].params` (needs a migration and a `validateDraft` change);
- (b) a side record keyed by piece id stored beside the draft (no draft change, but it can drift on merge);
- (c) keep defaults only and add more components instead of parameters.
Whichever is chosen also decides how `layout-merge.ts` treats parameter edits (it compares whole pieces).

## Limits and honesty
- Concept geometry for layout and teaching, not engineering or construction documentation. Structure, fire,
  drainage, pool safety and accessibility approval remain with the responsible professionals.
- Numbers come from stated rules of thumb (2R+G, 1:12 and 1:20, 0.915 m clear width, daylight 2.5 x head,
  summer-noon altitude at 34.45 N). Each is in the component's `principle` and `checks`.
- "Sacred geometry" means setting-out geometry only. No healing or energetic effect is claimed. No Indigenous
  motif is used; the ranch consultation constraints in `lemuria_geometry.py` still apply.
- Not decided here: component placement on the real site, cultural consultation outcomes, engineering and
  planning approvals.
