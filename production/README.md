# Black Mountain architectural production engine

Source-only production automation around the existing architectural generators in
`models/`. It runs them unchanged, validates what they produce, renders, documents,
registers and reports. It is not a world builder, game engine or application, and it
never writes into this repository: every output goes under `BMPROD_HOME`
(default `~/.cache/bm-production`), which must be outside the checkout.

| Part | Where | Runs in |
|---|---|---|
| Production CLI, stage engine, registry, sync, QA, report, delivery | `bmprod/` | any Python ≥ 3.11 |
| Blender toolkit (geometry, materials, lighting, vegetation, cameras, checks, docs, render, walkthrough) | `bmtk/` | inside Blender |
| Stage entry points | `bmtk/stages/*.py` | inside Blender |
| Production definitions | `productions/*.json` | read by `bmprod` |
| Synthetic fixture (software test only) | `fixtures/pavilion/` | inside Blender |
| Tests | `tests/` | `pytest` |

## Setup

```sh
python3 -m venv ~/.venv-bpy && ~/.venv-bpy/bin/pip install -r production/requirements.txt
# Workbench and EEVEE need an OpenGL/EGL context. On a headless Linux box without a GPU,
# Mesa's software EGL is enough (Cycles works without it):
sudo apt-get install -y libegl1 libgl1-mesa-dri libgles2
cd production && export BMPROD_HOME=~/bm-production   # private location, never inside the repo
~/.venv-bpy/bin/python -m bmprod doctor
```

`doctor` reports what actually runs: the Blender adapter (`pip install bpy` module or a
`blender` binary via `BMPROD_BLENDER`), version and build, Cycles, devices (GPU only if
present), whether Workbench/EEVEE can open a GL context, ffmpeg, and whether any
Unreal Engine or Twinmotion executable exists (no adapter is enabled for them).

## Running a production

```sh
bmprod stages oak-sanctuary                 # stage graph
bmprod run oak-sanctuary                    # every non-optional stage
bmprod run oak-sanctuary --until validate-exports
bmprod run oak-sanctuary --stage render-final         # plus any stale dependency
bmprod run oak-sanctuary --stage render-hero-4k       # optional stages run only when named
bmprod run oak-sanctuary --force render-preview       # rerun even if fresh
bmprod status oak-sanctuary
```

The pipeline order is: architectural master → geometry validation → material validation →
export validation → preview renders → Q3 renders → walkthrough → films → documentation →
image QA → registration.

* **Deterministic and incremental.** Each stage's input fingerprint covers its resolved
  configuration, the exact bytes of the generator or toolkit sources it runs, the Blender
  version and build, and the output hashes of the stages it depends on. Unchanged stages
  are skipped; a change reruns that stage and everything downstream of it.
* **Resumable.** State is written atomically after every stage. A run interrupted with
  the same inputs resumes and keeps finished frames and images; changed inputs start the
  stage clean. A lock prevents two runs of one production at once.
* **Masters are never overwritten.** Generators run on copies in `runs/<id>/ws/`, and
  render, walkthrough and documentation stages never save the `.blend`. Accepted inventory
  records are immutable: a change needs a new version.
* **Blender version shims.** The existing generators target Blender 4.3. Under 5.x three
  API renames are applied to the *workspace copies* (never the committed scripts), and
  the job state records each substitution and both SHA-256s (`bmprod/blender.py:COMPAT`):
  `BLENDER_EEVEE_NEXT`→`BLENDER_EEVEE`, sky `NISHITA`→`MULTIPLE_SCATTERING`,
  `dust_density`→`aerosol_density`.
* **Quality gates.** QA stages default to `gate: blocking`: an error stops the batch.
  A known defect can be waived in the production file with `{check, object, reason, owner}`.
  The finding stays in the result, marked `waived`, so it is tracked, not hidden.

## Render system (`bmtk/render.py`)

Quality levels: 1 fast geometry preview (Workbench, falling back to Cycles), 2 material
and lighting review (EEVEE), 3 high-quality architectural (Cycles + OpenImageDenoise),
4 final 4K hero (Cycles, 512 samples). Productions can override samples and resolution
per level.

View presets: `exterior`, `interior`, `aerial`, `golden-hour`, `night`, `water`,
`material-closeup`, `cutaway-plan` (orthographic plan cut via near-clip at cut height),
`cutaway-section`, `clay`, `wireframe`. Lighting presets (`bmtk/lighting.py`) change
the in-memory scene only.

Every image has a sidecar `<image>.json` recording the engine, Blender version and build,
device, samples, denoiser, resolution, lighting, camera (name, lens, transform, clip),
scene, master file name and SHA-256, source, render time and output SHA-256. Each sidecar
also carries a `category` (`geometry-render`, `clay-render`, `wireframe-evidence`,
`architectural-cutaway`) and `acceptance: pending-human-visual-review`.

No paid or remote rendering is started. GPU devices are used only when present and named
in `BMPROD_CYCLES_DEVICE` (`CUDA`, `OPTIX`, `HIP`, `METAL`, `ONEAPI`).

## Productions

| File | Identity | Generator |
|---|---|---|
| `productions/oak-sanctuary.json` | `bm-estate/oak-sanctuary` | `models/oak-sanctuary/` (V18, V21-B, V21-C) |
| `productions/majestic-studios.json` | `bm-estate/majestic-studios` | `models/majestic-studios/build_majestic.py` |
| `productions/living-water.json` | `bm-estate/living-water` | `models/living-water/build_living_water.py` |
| `productions/fixture-pavilion.json` | `bm-fixture/pavilion` | synthetic fixture (software test only) |

Collections differ per residence, so a production names its own (`architecture`,
`integrity_collections`, `route_obstacles`, `exclude_collections` for collision proxies
that carry no materials). Nothing is renamed in the masters.

## Walkthroughs (`bmprod/paths.py`, `bmtk/walk.py`)

Shots are made from recorded navigation routes or explicit floor-level waypoints.
`bmprod/navigation.py` reads the three shapes the generators already write: Oak's named
`routes`, Majestic's `anchors` plus `bidirectionalLinks`, and Living Water's `anchors`
plus one `route`. A production can name anchor paths (`route_paths`); on a linked graph
every step must follow a recorded link, so a path never crosses a wall the generator did
not open. The
camera stays at human eye height above the floor points, including on stairs and terraces.

The path is smoothed with centripetal Catmull-Rom and reparameterised by arc length.
Movement uses cosine acceleration and deceleration bounded by `max_accel`. The camera
looks ahead along the path with a yaw-rate limit, or holds a fixed `look_at` for framed
reveals.

Validation runs at two levels:

* **Kinematic:** speed, acceleration, yaw rate, pitch and per-frame rotation.
* **Geometric, per frame, against the model's BVH:** wall clearance, passing through
  geometry between frames, eye height above a real floor, and views blocked in front of
  the lens.

Frames are rendered one by one and existing frames are kept, so an interrupted render
resumes. The `films` stage assembles them with ffmpeg into H.264 MP4, picks
representative stills and builds a contact sheet. These films are prerecorded and
separate from any live, interactive navigation.

## Documentation (`bmtk/docs.py`)

Plans and sections are exact plane slices of the evaluated geometry, drawn as SVG at a
stated scale with overall dimensions, scale bar and disclaimer. Elevations are
orthographic renders.

Schedules (`schedules.json` / `schedules.md`) cover:

* enclosed floor area per level, measured from upward faces of the `Enclosed floors`
  collection;
* terraces, pools and courts, measured separately and never added to enclosed area;
* building envelope;
* materials with surface area;
* doors and windows, from explicit `bm_component` tags or flagged as name-inferred;
* stairs, from tags or measured tread levels;
* water bodies and landscape elements.

Missing data is listed explicitly, for example named rooms or opening types. Nothing is an
engineering calculation or a construction certification.

## Asset registry (`bmprod/registry.py`, `bmprod/storage.py`)

`BMPROD_HOME/inventory/inventory.json` (schema `bm-production-inventory/1`) is an additive,
private production inventory. It is not a runtime manifest and no application loads it.

Each record carries:

* identity, category, version, role and source repository/commit/branch/dirty;
* dependencies, the editable master and generator;
* geometry, materials, renders and walkthroughs;
* file name, bytes and SHA-256;
* locations with their last verification;
* rights and provenance, review status, responsible agent and outstanding issues.

Namespaces keep identities distinct:

* `bm-estate/` for detailed estates;
* `worlds-residence/` for compact Worlds residences;
* `bm-fixture/` for synthetic tests.

A crosswalk between an estate and a residence needs the URL of the owner's recorded
approval, and it never implies resizing.

```sh
bmprod registry report                     # Markdown + JSON summary
bmprod registry verify [--pattern 'bm-estate/oak-sanctuary#*']
bmprod registry locate --query <asset id | sha256 prefix | file name>
bmprod registry compare --identity bm-estate/oak-sanctuary --role master/v21c --v1 v21c-r1 --v2 v21c-r2
bmprod registry missing | stale | duplicates | deps
bmprod registry review --asset '<id>' --status accepted --by '<person>' --note '...'
bmprod registry push [--pattern ...]        # only to an owner-approved PRIVATE destination
```

Retrieval states: `durable` (verified in approved shared storage), `local-only` (only in
this machine's content store, so other agents cannot retrieve it), and `unretrievable`.
`push` refuses to run until the owner has recorded a destination in
`BMPROD_HOME/storage.json`:

```json
{"backend": "github-release", "repo": "<owner>/<private-repo>", "tag": "<existing release>",
 "approved_by": "<owner>", "approved_at": "<date>", "approval": "<GitHub URL of the approval>"}
```

It checks the repository is private, uploads, and verifies by download and SHA-256. CI
artifacts are never used as permanent storage.

## Coordination report (`bmprod/sync.py`)

```sh
bmprod sync --print                                 # read-only: Markdown + JSON under BMPROD_HOME/reports
bmprod sync --publish --write                       # posts to the issue in coordination.json
```

The report reads the repositories, PRs and issues in `coordination.json`, plus the
inventory and an optional private `BMPROD_HOME/coordination-claims.json`. It records
default-branch heads, recent commits, tracked PRs (head, draft, mergeability, checks),
latest comments, CI artifacts and expiry, and inventory retrieval states. Work is sorted
into these categories:

* verified completed;
* reported but unverified;
* local work awaiting transfer;
* partial;
* blocked;
* owner approval required;
* next executable tasks.

Every entry has a link and a timestamp. Comment keyword flags only prompt a reader; they
are not conclusions.

Safety rules:

* Publishing needs both `--publish` and `--write`.
* The text is scanned for token and key patterns before posting.
* Nothing is merged, deployed, approved or paid.
* Credentials come from the environment and are never printed.

## Quality gate

Each check below runs automatically and reports which stage found the problem:

| Check | Where |
|---|---|
| Metric scale and object scale | `validate-geometry` |
| Enclosed area outside the approved program | `validate-geometry` |
| Unexpected envelope dimensions | `validate-geometry` |
| Degenerate faces, zero-length edges, loose vertices, non-finite coordinates | `validate-geometry` |
| Inconsistent or inverted normals | `validate-geometry` |
| Floating objects (allow-list for suspended elements) | `validate-geometry` |
| Intersecting components | `validate-geometry` |
| Cameras inside geometry, near-clip and blocked views | `validate-geometry` |
| Blocked routes and openings | `validate-geometry` |
| Missing floor or collision collections, missing room definitions | `validate-geometry` |
| Missing materials and textures, broken external files, non-PBR materials | `validate-materials` |
| GLB container and accessor integrity, missing normals | `validate-exports` |
| Unexpected rescaling and triangle-count drift against recorded references | `validate-exports` |
| Byte identity with the generator's own record | `validate-exports` |
| Missing, corrupt, wrong-size, blank and clipped images | `image-qa` |
| Stale renders (master hash mismatch) | `image-qa` |
| Camera-path kinematics and geometry | `walkthrough` |

Automated checks never establish photorealism, composition or material quality. Every image
and film stays `pending-human-visual-review` until a person accepts it in the registry.

## Review report and consumers

```sh
bmprod report --identity bm-estate/ --production oak-sanctuary   # BMPROD_HOME/reports/architectural-review.html
bmprod delivery oak-sanctuary --out /private/delivery            # for scripts/build-study-packs.mjs
```

The review report is one self-contained, private HTML file built from the inventory. Every
image is labelled by category: geometry render, clay, wireframe, cutaway, walkthrough
still, concept illustration or gameplay capture. Each image also carries its engine,
samples, camera and master hash, plus its acceptance state. Missing media are shown as
missing.

`delivery` re-verifies SHA-256s and lays out runtime exports as `DIR/<site>/<file>`. That
is the input the existing `scripts/build-study-packs.mjs` reads, and it then validates
with `twin/asset-preflight.mjs`; no new loader, identity system or database is involved.
Renders and films are included only when accepted for publication, or with
`--review-copy` for a private review build.

## Parallel architectural generations (V35-B)

One estate identity can have more than one design generation. Each generation has its own
production file, run directory and registry `version`/`generation`, so neither overwrites
nor stales the other:

| Generation | Production | Source | Blender master |
|---|---|---|---|
| V21-C box estate | `productions/oak-sanctuary.json` (`v21c-r1`) | PR #12 Blender scripts in this branch | built by the V18/V21 generators |
| V34 organic crescent | `productions/oak-sanctuary-v34-organic.json` (`v34-organic-r1`) | V34-ARCH `build_oak_v34.py`, **pinned by commit** | built by `bmtk/stages/import_organic.py` |

**Pinned upstream sources.** `sources.stage_pinned` reads another lane's files from the Git
object store at an exact commit (`git cat-file`), records path, blob id and SHA-256, and
never merges, checks out or fetches. A missing commit fails with the exact bounded fetch to
run. If the lane's branch has moved inside the pinned paths, the stage warns, and
`bmprod sync` lists the pin as stale; outputs stay tied to the pinned commit until the
production file's pin is moved deliberately.

**Organic pipeline.** `recover-v34-source` → `generate` (runs the pinned generator; checks
the architecture handoff's SHA-256s and the enclosed-area program) → `blender-plan`
(components in generator order, collections, PBR conversion, cameras, sun, provenance) →
`blender-master` → the existing geometry/material QA, Q1/Q3 renders and documentation.
`pt-study-renders` runs the architecture lane's own `pt.c` on the same `scene.bin`; its
images are labelled *study render, not Cycles* in every sidecar. `lineage` writes
`lineage.json` and a Mermaid graph from commit → source files → generated files → plan →
master → each render.

**Procedural → PBR.** `bmprod/pbr.py` converts every `mats.txt` row into a Principled node
specification and lists each approximation in the plan and on the material
(`bm_conversion`). Exact where the maths allows: water absorption equals pt.c's
σa = (1.7, 0.55, 0.55)/m through Cycles Volume Absorption (density × (1 − colour)); the woven
rattan lattice alpha is pt.c's formula in Math nodes; emission, IOR and roughness are copied.
Approximate: stone, timber, travertine, plaster and landscape patterns are re-expressed with
Brick/Wave/Noise/Voronoi nodes on the generator's metric UVs; leaf alpha uses a Voronoi mask.

**Blocked, not failed.** When Blender cannot run in a session, Blender stages are recorded
`blocked` (and their dependants `blocked-upstream`) with `resumable: true`; independent
host stages still run. SIGTERM/SIGINT mark the running stage `interrupted`; the next
`bmprod run` resumes it and keeps finished per-image work.

**Reported outputs.** `bmprod registry import-handoff --url <comment permalink> --identity …
--version … --agent …` records the byte sizes and SHA-256s from another session's handoff
table without bytes. They stay `unretrievable-here` until bytes with the same hash are
registered (`reproduced-here`).

**Coordination analysis.** `bmprod sync` now adds tracked branches (`branches` in
`coordination.json`), overlapping agent assignments (same files on two branches, files
claimed by two lanes, out-of-lane edits, unconfirmed assignments), stale pins and renders,
inaccessible outputs (reported-only, local-only, expiring CI artifacts) and the exact stage
dependency graph of every production.

## Tests

```sh
cd production && BMPROD_SKIP_GL_PROBE=1 ~/.venv-bpy/bin/python -m pytest -q tests   # unit tests, no Blender needed
~/.venv-bpy/bin/python -m bmprod run fixture-pavilion                               # full pipeline on the synthetic fixture
```

## Optional Atlas review workflow

Use the [Atlas guide](ATLAS.md) for private image posing, depth rounds, one-shot
films, Gaussian splats and camera export. Regular runs never submit Atlas jobs.
