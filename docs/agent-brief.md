# Agent brief — Agent B, the land (Black Mountain)

You are working in `SacredRebel/black-mountain-spatial`, the world data pack for Black Mountain
Ranch. Read this, then `docs/positioning.md`, then `docs/plans/ROADMAP.md`, then the current
`docs/plans/STATUS.md`. Do the next phase in the roadmap unless the architect says otherwise.

## What you may and may not do

- You own this repository only. You never write to `spatial-map` (the engine), the atlas, the
  Playground, or any other property pack. If the engine needs a change, write it up in
  `docs/plans/Bn-done.md` under "asks for the architect".
- You never write the atlas registry. Publish data here; the architect places it.
- Nothing here names a person. No owner names, no residents, no purchased data, no scans or
  photographs of the land, no imagery tiles. `scripts/check_pack.py` fails a commit that does.
- The record is never rewritten: county, USGS and survey layers are kept as read; corrections
  go in `edits.geojson` in the sulphur-mountain-world grammar.
- Everything derived has its generator in `scripts/` and carries `authority`, `evidence`,
  `units` (and a sidecar for every grid). A layer without provenance is not a layer.
- No houses, no structures, no massing until the roadmap reaches B8 and the owner says go.
- Commits: `git -c user.name="Sacred Rebel" -c user.email="paulmuresan77@gmail.com" commit …`
  — author and committer both, no co-author trailers, message `eco(Bn): what changed`.

## Environment

    python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install numpy scipy shapely pyproj pillow matplotlib requests reportlab openpyxl pypdf
    python scripts/check_pack.py                        # green before you start and before you push

Data fetches write to `/tmp/bmr/` (or `%TEMP%\bmr`): county layers, the 5 m DEM, the aerial.
None of that is committed. The county services and USGS endpoints are listed in
`docs/data-sources.md`; `scripts/fetch_county.py` pages through them for the AOI.

## Running the world on the pack

    git clone https://github.com/SacredRebel/spatial-map ../spatial-map && cd ../spatial-map && npm install
    PACK_DIR=../black-mountain-spatial node tests/serve.mjs
    # browser: /?community=black-mountain&pack=/realpack/&at=-119.189025,34.432715,180

`spatial-map/scripts/shot.mjs "<url>" out.png` takes a headless screenshot — attach one to every
`Bn-done.md` as proof the ground still loads.

## How a phase is done

1. Read the phase row in ROADMAP.md. Write `docs/plans/Bn-plan.md` (what, files, checks) — short.
2. Build with scripts kept in `scripts/`; regenerate only what the phase touches.
3. Update `pack.json` (layer entries with authority/evidence/units/generator), `pack-layers.json`
   (drawables with bounds and legend), `contract.json` (compatibility ids), `CHANGELOG.md`.
4. `python scripts/check_pack.py` green. Screenshot from the world.
5. `docs/plans/Bn-done.md`: delivered, checks table, notes, asks for the architect. Update STATUS.md.
6. One commit series `eco(Bn): …`, push to `main`.

## Where the numbers come from

Every figure in `docs/land-and-program-framework.md` is reproducible from `parcels.csv` and the
layers here. If you change a layer, regenerate the docs with `scripts/build_docs.py` (and the PDF
with `scripts/build_pdf.py`) rather than editing numbers by hand.
