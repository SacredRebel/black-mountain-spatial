# Architectural creation pipeline

Words in, a walkable building out. Someone describes a building or speaks a change; the engine turns it into a floor plan, solid geometry, furnished rooms, a garden and walking data; Blender makes the editable master, the renders, the film and the live files; a person approves it before it joins a shared world.

It is a set of small parts with plain files between them. Any part can be rerun, replaced or tested alone.

| Step | Part | Reads | Writes |
|---|---|---|---|
| Brief from text or speech | `engine/brief.mjs` | words | `brief.json` |
| Reference pictures (colours only, rights required) | `engine/refs.mjs` | a picture | a line in the brief |
| Site and terrain | `engine/site.mjs` | the ranch data, `docs/master-plan/l63/site_l63.mjs` | `site.json` |
| Floor plan | `engine/plan.mjs` | the brief | rooms along one gallery, curved or straight |
| Geometry and materials | `engine/shell.mjs`, `solids.mjs` | the plan | named solids |
| Interiors | `engine/interior.mjs` | the plan | furniture that fits and clears the doors |
| Landscape | `engine/landscape.mjs` | the plan | pool, beds, trees |
| Collision and walkable mesh | `engine/nav.mjs` | all of the above | the `interaction` data Lemuria Worlds reads |
| Design checks | `engine/check.mjs` | the design | passes, failures, notes, and what was not checked |
| Drawings | `engine/drawings.mjs` | the design | plan and section SVG |
| Versions | `engine/versions.mjs` | briefs | history and a table of differences |
| Blender master | `blender/build_master.py` | `model.json`, `site.json` | `.blend` |
| Renders and film | `blender/render.py` | the `.blend` | 4K pictures and frames, each with a sidecar |
| Live files | `blender/export_game.py`, `engine/lod1.mjs` | `model.json` | GLB, far GLB, tabletop USDZ |
| File checks | `engine/asset.mjs` | the GLBs | `asset-check.json` |
| Approval | `engine/review.mjs` | `review.json` | yes or no, with reasons |
| Provenance | `cli.mjs manifest` | everything | `provenance.json` with every SHA-256 |

The engine is plain JavaScript with no dependencies. The studio page (`twin/architect/`) and the command line run the same code, so what a person walks through while designing is what Blender builds.

## Use it

```sh
cd production/archgen
node cli.mjs new "A crescent building called ..."      # prints what it understood and what it did not
node cli.mjs refine <id> "make the library bigger"     # shows the difference; add --yes to keep it
node cli.mjs site <id>
node cli.mjs build <id> --out /tmp/out                  # model.json, drawings, collision, checks
python blender/build_master.py /tmp/out/model.json creations/<id>/site.json /tmp/tex /tmp/out/<id>.blend
python blender/export_game.py /tmp/out/model.json /tmp/tex /tmp/out <id>
node cli.mjs validate <id> --out /tmp/out && node cli.mjs manifest <id> --out /tmp/out && node cli.mjs register <id> --out /tmp/out
node cli.mjs pin <id> --commit <full sha>              # assets/creations.json for Lemuria Worlds
```

Playground: `handoff/playground-render.patch` adds a link from the planned Render module to the studio. It is for the owner of `playground-app` to apply once the studio is live.

`.github/workflows/l67-archgen.yml` does all of this on GitHub's runners with Blender 5.3.1. The file `stage` says how much: `preview`, `final` (4K and the film) or `none`. Results go to the branch `l67/creations-output`.

## Approval

`register` puts a building in review. It is then visible only on its review link: `twin/?review=<id>`, `twin/architect/?creation=<id>`, and `/worlds/creations?building=<id>&review=<id>` in a Worlds review build.

To approve, a person on the list in `twin/data/creations.json` says so in a GitHub comment. Then `creations/<id>/review.json` gets `state: "approved"`, `reviewer`, `date`, `evidence` (the comment link) and `understood.professional_review_required: true`, and `node cli.mjs publish <id>` runs. It refuses if any file has changed since the review, if the reviewer is not on the list, or if the record has no evidence. Worlds checks the same record again before it includes the building.

The gate stops mistakes and shortcuts in the tools. It is not a login: anyone who can push to this repository can edit these files, so protect `main` with a required review. Files merged to `main` are also reachable by anyone who knows their address, even while a building is in review.

## A language model or another tool

A model may write `brief.json`, or call `refine` with a sentence. Either way `validateBrief` decides whether it is a legal brief, so nothing downstream trusts the author. No model is connected today: the parser is a fixed grammar that runs offline, costs nothing and says what it did not understand.

## What this does not do

- It does not design structure, foundations, fire safety, services or energy, and it does not check building codes, accessibility law or permits. A licensed professional has to.
- The site is a suggestion screened against mapped rules. There is no survey, approval or assigned place.
- It draws one family of buildings: one storey, rooms along one gallery, curved 100° to 300° or straight. A new family is a new `plan.mjs`.
- `blender/vendor/` holds unchanged copies from the L66 estate work, so this branch does not depend on that one.
