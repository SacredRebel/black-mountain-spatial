# Roadmap — Agent B, the land (Black Mountain)

One phase per commit series, `eco(Bn): …`. Each phase ends with `docs/plans/Bn-done.md`, a green
`scripts/check_pack.py`, and a STATUS.md update. Notion (Agent Phases, Agent = B — the land) is the
control surface once the architect opens the board; until then this file is.

| phase | what | done when |
|---|---|---|
| **B0 survey** ✔ | pack skeleton, county record, terrain z13–16, 5 m grids, benches, contours, program territories, docs | `pack.json` loads in the world with `?pack=`; check_pack green |
| **T1 twin** ✔ | first passes of B1 (roads with grade, arrival → temple walk), B4 (D8 drainage), B6 (one site per territory), B8 (conceptual massing in four scenarios) and the walkable twin `twin/index.html` | the community can walk the ranch, switch scenarios, enter buildings, read the ground and leave notes (`docs/plans/T1-twin-done.md`) |
| **T2 twin** ✔ | grades and accessibility, fire-access classes, conceptual water and power networks, farm / wellness / village / studio landscapes, interiors, Data tab, batched rendering | the twin shows what the ground allows and where the data stops (`docs/plans/T2-twin-done.md`) |
| **B1 ground** | 1 m 3DEP bake (z17) for the Phase 1 sites (030-335, -065, -245, -325/-345, -095, -115); `walkable.geojson` + `walk-graph.json` from county roads, private streets, fire roads and benches; a spawn-to-temple walk that never crosses > 30 % ground | a visitor can walk from the arrival lot to the temple bench on real ground |
| **B2 hazards refresh** | 2017 Thomas Fire perimeter (CAL FIRE FRAP), current FHSZ, Alquist-Priolo check, fire-road standard audit (width/grade) | `hazards.geojson` carries every fire since 1917 incl. 2017; `reconciliation.thomas-fire` closed |
| **B3 canopy** | lidar canopy height model → `trees.csv` (pack frame, dm integers) for the Phase 1 sites; oak inventory vs the county Tree Protection Ordinance thresholds; post-2017 vegetation update | trees drawn by the world on the estate and temple benches |
| **B4 water** | D8 drainage, flow accumulation, TWI, keylines and pond sites on the 5 m grid (port `drainage.py` / `land_layers.py` from sulphur-mountain-world); DWR well completion reports for the 13 wells; Casitas will-serve enquiry noted | `drainage.geojson`, `twi`, `flow_accum` grids published with sidecars |
| **B5 sky** | horizon, sun hours (annual / Jun / Dec), sky events and alignments for the temple bench (030-115) and the estates; Santa Ana / sea-breeze exposure grids | `sky-events.json`, `alignments.geojson` |
| **B6 sites** | each territory refined to a site polygon on its bench, drawn on the aerial with the constraints on; `positions.csv`; snap guides and a 30 ft grid | 18 site polygons with acreage, slope, access, permit path |
| **B7 survey & title** | transcribe recorded maps and the title report's easements (fire roads, SCE corridor, Sulphur Mountain Road); `survey.geojson`; reconcile with county rings | survey outranks county; drift documented |
| **B8 structures** | only when the owner says go: massing per site through spatial-map's massing template, LODs, budget, defensible-space rings, collision mesh | `models/` non-empty; `docs/massing-template.md` |
| **B9 pack 1.0** | `contract.json` 1.0, CHANGELOG, mirror on the asset host, `black-mountain` registered in the atlas and the globe by the architect | `?community=black-mountain` resolves without `?pack=` |

## Standing rules for every phase

- read `docs/agent-brief.md` first; `docs/positioning.md` says why the pack is shaped this way
- never a person's name, never imagery or scans in the repository, never the atlas registry
- the record is never rewritten; corrections go in `edits.geojson`
- every generated file has its script beside it; every layer has authority, evidence, units
- commits: author and committer `Sacred Rebel <paulmuresan77@gmail.com>`; no co-author trailers
