# Positioning — what this map is, where it sits, and how it is framed

## One property, two products, one pack

Black Mountain Ranch is 63 contiguous assessor parcels — 3,380 acres — on the south side of Upper
Ojai: the flat highway strip along SR-150, the oak benches of the mid-mountain, the Sulphur
Mountain crest and the walls of Lion Canyon. Two things are made from this one repository:

1. **The land framework** — the document investors and, later, county staff read
   (`docs/land-and-program-framework.md`, the PDF, the seven maps). It positions the project on
   real ground: what the land is, what constrains it, what the Open Space zone allows, and where
   each program element of the Lemuria Life Network vision can realistically go.
2. **The walkable world** — the ground the spatial-map engine renders from `pack.json`: terrain,
   the county record, the program territories, and (later) structures. It is the "enter portal"
   destination for this community.

Both come from the same layers, so a number on a page and a polygon under a visitor's feet
never disagree.

## Where it sits in the journey

    a link  →  the globe (Playground)  →  the map / atlas  →  the community  →  enter portal  →  this world  →  the editor
                node: black-mountain       parcels, layers,       onboarding,                     pack.json        builders,
                                           APNs, siting           roles                          → ground          admins

This pack is the last two steps. It does not know about the globe, the CRM or the roles; it
exposes a `pack.json` and deep links (`?community=black-mountain&pack=<url>&at=<id>`), and the
rest of the platform points at it. Property material stays here; platform material stays in the
platform repositories. Nothing from this repository is copied into them, and nothing of theirs
is copied here.

## How the vision is positioned (the honest frame)

The concept boards show a 300-room resort, a 10-stage studio, a commercial village, a central lake
and 200+ residences. The land and the zoning say something narrower, and the map says it first:

- **Tier 1 — buildable now.** One home per legal lot (63), ADUs, farmworker units on working
  farms, orchards and market farm, horses, trails, wells, rooftop solar. This is Phase 1.
- **Tier 2 — by conditional use permit.** Retreat lodging and spa, camps and glamping, the healing
  campus, the interpretive (Wisdom) centre, equestrian centre, botanic healing gardens, farm
  events, a permanent filming facility, the energy hub. Bundled into master CUPs with an EIR.
- **Tier 3 — General Plan amendment + SOAR vote.** Hotel, commercial village, studio complex,
  multi-family, the 200+ homes. A long-range option, not a plan of record.

The program map (`program.geojson`, Map 7) is drawn so that Tiers 1 and 2 stand on their own,
and every territory carries its permit path in its properties. That is what makes the world
credible when a planner or an investor walks it: the ground under every proposal is real, and
so is the rule that governs it.

## Why the pack is organised the way it is

- **Scale.** Sulphur Mountain is 9.5 acres at 1 m; Black Mountain is 3,380 acres. The pack starts
  at 5 m grids and z13–16 terrain for the whole ranch, and refines to 1 m / z17 only where a site
  is chosen (ROADMAP B1). Whole-ranch layers stay light; site layers are added per site.
- **Authority ranking is the same** as sulphur-mountain-world: survey > county > derived >
  proposal; the record is never rewritten; owner corrections go in `edits.geojson`.
- **Territories before structures.** `program.geojson` are dissolved parcel groups, not
  footprints. A site polygon on a bench (B6) comes before any massing (B8). Nothing in this pack
  should be read as a building.
- **Constraints are first-class layers**, not notes: fire, slope, landslides, floodplain,
  steelhead habitat, oaks, archaeology, overlays. A site that ignores them is not a site.
- **The county rings are the boundary for now** and say so in their properties. A survey
  (B7) replaces them as the authority the day it exists.

## What the map must never do

- Name a person. Owner of record, residents, buyers, investors: never in this repository.
- Commit imagery, scans or photographs of the land. Stream imagery by URL; keep scans private.
- Present a proposal as an entitlement. `authority: proposal` is carried on every such feature and
  the framework says "conceptual, subject to entitlement" on every page.
- Mix in platform code or platform data. This is a data pack; the engine lives in spatial-map.
