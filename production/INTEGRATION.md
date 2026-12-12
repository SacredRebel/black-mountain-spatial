# Application integration: consuming Black Mountain production outputs

For the application-integration lane. This explains how the website, Worlds and
Playground apps get architectural outputs from the production engine (`production/`)
**through the loaders and routes they already have**. It adds no renderer, identity
system, database or hosted service.

The status of every item is in the private coordination issue (SacredRebel/lemuria-life#33).
This public file references private assets by identity and SHA-256 only.

## 1. What exists

| Identity (detailed estate) | Production file | Generator (unchanged) | Runtime files |
|---|---|---|---|
| `bm-estate/oak-sanctuary` | `productions/oak-sanctuary.json` | `models/oak-sanctuary/` (V18 → V21-B → V21-C) | `oak-sanctuary.glb`, `oak-sanctuary-mobile.glb`, `oak-sanctuary-collision.glb`, `oak-estate-study-ground.glb`, `oak-estate-study-ground-collision.glb`, `navigation.json` |
| `bm-estate/oak-sanctuary` (organic, v34-organic-r1) | `productions/oak-sanctuary-v34-organic.json` | V34-ARCH organic generator, pinned | owned by the architecture and Codex lanes |
| `bm-estate/majestic-studios` (v20-r2) | `productions/majestic-studios.json` | `models/majestic-studios/build_majestic.py` (with the V40-C bevel clamp) | `majestic-studios.desktop.glb`, `majestic-studios.mobile-vr.glb`, `majestic-studios.collision.glb`, `majestic-studios.navigation.json` |
| `bm-estate/living-water` | `productions/living-water.json` | `models/living-water/build_living_water.py` | `living-water.glb`, `living-water-mobile.glb`, `living-water-collision.glb`, `navigation.json` |

Each production also produces:
- Q1 previews, clay, wireframe and cutaway images.
- Q3 Cycles renders.
- Eye-level walkthrough films (MP4) with stills and contact sheets.
- Conceptual plans, sections, elevations and schedules.
- QA reports.

`manifests/production-assets.json` lists every registered file with its category, bytes,
SHA-256, source commit and review status. As of 2026-12-12 it holds 175 records:

| Identity | Version | Files | Size | Review |
|---|---|---:|---:|---|
| `bm-estate/oak-sanctuary` | v21c-r1 | 61 | 39.2 MB | 60 pending, 1 superseded |
| `bm-estate/majestic-studios` | **v20-r2** (V40-C bevel clamp) | 41 | 27.7 MB | 41 pending |
| `bm-estate/majestic-studios` | v20-r1 | 41 | 27.7 MB | 41 superseded (history) |
| `bm-estate/living-water` | v20-r1 | 32 | 24.3 MB | 32 pending |

Registry checks report 0 missing, 0 stale, 0 duplicates and 0 broken dependencies. Every
file is still `local-only` (see section 2).

**Identities.** `bm-estate/*` (detailed estates) and `worlds-residence/*` (the compact
Worlds residences) are separate namespaces. Nothing maps one to the other until the owner
approves a crosswalk (`registry.add_crosswalk`, which refuses without a GitHub approval URL). Never
treat `bm-estate/oak-sanctuary` and `worlds-residence/residence-01-oak-court` as the same
asset.

## 2. Where the bytes are

- **Committed here (public):** source code only: generators, engine, production files,
  this guide and the hash manifest.
- **Private binaries** (`.blend` masters, renders, films, drawings): the founder-approved
  destination is the private release `SacredRebel/lemuria-life` tag
  `bmprod-private-review-v36` (#33 comment 7642710124).
  - The Codex lane owns that upload.
  - It is on hold until the application lane confirms that no external tag or release
    automation, deployment or billing fires (#33 comment 7642905477).
  - Until then, every record is `local-only` in the session that made it.
  - CI artifacts are not storage.
- **Regeneration.** Everything is reproducible from source. See section 5: masters and
  GLBs match exactly in triangles and bounds; renders are re-rendered.

Check any file you receive against the manifest:

```bash
sha256sum <file>     # compare with manifests/production-assets.json
```

## 3. Runtime GLBs: existing study-pack path (website and Worlds)

```bash
# 1. lay out runtime files (re-verifies every SHA-256; media excluded unless accepted)
python -m bmprod delivery oak-sanctuary    --out /private/delivery
python -m bmprod delivery majestic-studios --out /private/delivery
python -m bmprod delivery living-water     --out /private/delivery
# 2. the EXISTING builder: GLB preflight, catalog validation, collision placement
node scripts/build-study-packs.mjs /private/delivery 1.0.0
```

- The delivery copies each generator source the pack hashes: `build_source` from the
  navigation file, else the production's `delivery_source`.
- Result: `models/study-packs/pack.json` (`black-mountain-studies`) and
  `synthetic-pack.json`, which are the format the existing study viewer and Worlds
  loaders already read.
- Verified on 2026-12-12 with all three residences (Majestic re-verified on v20-r2). Every GLB passed preflight, the
  catalog validated, and every navigation anchor was placed on collision:

| Asset | Role | Bytes | Triangles |
|---|---|---:|---:|
| oak-sanctuary | lod-0 / lod-1 / collision | 3,689,016 / 804,612 / 202,944 | 79,316 / 16,330 / 3,850 |
| oak-sanctuary | ground / ground-collision | 246,736 / 180,688 | 9,800 / 9,800 |
| majestic-studios (v20-r2) | lod-0 / lod-1 / collision | 7,227,792 / 2,441,596 / 63,200 | 109,616 / 43,908 / 1,140 |
| living-water | lod-0 / lod-1 / collision | 3,675,768 / 1,794,296 / 131,776 | 86,084 / 52,208 / 1,952 |

Packs say `authority: "proposal"` / `"synthetic"` with `placement: null`. Keep these
labels in the UI. Nothing here is surveyed, georeferenced, acquired or entitled.

## 4. Renders, films and drawings

- **Publication gate:**
  - `bmprod delivery` copies media only when its review status is `accepted` and its
    rights status is not `owner-review-required`.
  - `--review-copy` makes a private review copy, labelled as one in
    `<site>.delivery.json`.
  - Nothing is accepted yet. Acceptance is a person's visual review:
    `bmprod registry review --asset <id> --status accepted --by <name>`.
- **Labels.** Every image has a JSON sidecar giving engine, samples, resolution,
  camera, master SHA-256 and source commit. Show the category label from the sidecar,
  never a stronger one:
  - `geometry-render`: Cycles or Workbench render of the actual model.
  - `clay-render` and `wireframe-evidence`.
  - `architectural-cutaway`.
  - `walkthrough-film` and `walkthrough-still`: prerecorded camera paths, **not** live
    navigation.
  - `documentation`: conceptual drawings, not for construction.

  The Q3 renders are of the current low-poly study models: **not photorealistic** and
  not concept art. Never present a gameplay capture as an architectural render.
- **Review page.** `bmprod report --identity bm-estate/ --production oak-sanctuary
  --production majestic-studios --production living-water` writes one self-contained,
  private HTML page with every image, film, drawing, QA result and open task. Use it
  for owner review; do not host it.

## 5. Reproduce everything (any agent with the repository)

```bash
pip install bpy==5.3.1 numpy pillow pytest        # Blender as a Python module (CPU Cycles)
apt-get install -y libegl1 libgl1-mesa-dri libgles2 ffmpeg   # Workbench/EEVEE + films
cd production
export BMPROD_HOME=~/.cache/bm-production        # outputs live outside the repository
python -m bmprod doctor
python -m bmprod run oak-sanctuary                # likewise majestic-studios, living-water
python -m bmprod run oak-sanctuary --stage render-variants   # optional lighting variants
python -m bmprod registry verify
python -m bmprod report --identity bm-estate/
python -m pytest -q tests
```

- **Run times on 4 CPU cores, no GPU:**
  - Masters and validation take minutes.
  - The three Q3 renders take about 5–10 minutes.
  - Walkthrough frames take about 4–5 s each with Workbench.
  - Reruns are incremental. Unchanged images and walkthrough frames are reused by
    fingerprint.
- **Byte identity:**
  - Regenerated masters and GLBs match the recorded triangle counts and bounds.
  - `.blend` and GLB bytes from Blender 5.3 differ from the original 4.3 bytes, which
    remain unrecovered.
  - Renders depend on the master's bytes, so compare them by their sidecar provenance,
    not by pixel hash.

## 6. Open items (owners)

- **Storage (Codex lane, with the application lane's automation check):** upload to
  `bmprod-private-review-v36`, then `bmprod registry push` / `verify` shows `durable`.
- **Owner:** visual acceptance of each render and film.
- **Architecture lane:**
  - Enclosed-floor collections, room names and opening data for Majestic and Living
    Water.
  - Oak `build_oak.py:116` still bevels thin furnishings past half their depth (waived).
    Majestic is fixed by the V40-C clamp: v20-r2 has 0 degenerate faces, and its waiver is removed.
  - The organic Oak completion (`v35/arch-oak-completion`) and its circulation
    blockers.
- **Owner:** crosswalks between `bm-estate/*` and `worlds-residence/*`, if wanted.
