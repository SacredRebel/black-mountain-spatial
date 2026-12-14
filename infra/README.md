# Lemuria ecosystem infrastructure (`infra/`)

One command, `infra/lemuria`, for every Lemuria workstream (Claude, Codex, ChatGPT). It makes a machine reproducible, replays each repository's own CI locally, starts the four apps together, benchmarks rendering, verifies films, keeps agents in their own worktrees, and builds a private review page from real receipts.

Nothing here deploys, releases, publishes, uploads, pays, or touches hosted databases. Agent rules are in [`AGENTS.md`](AGENTS.md). Step-by-step workflows are in [`../.claude/skills/lemuria-*`](../.claude/skills).

## Layout expected

The four checkouts sit side by side (override the location with `LEMURIA_WORKSPACE`):

```
<workspace>/lemuria-life  <workspace>/playground-app  <workspace>/lemuria-worlds  <workspace>/black-mountain-spatial
```

Private state lives outside every checkout:

| Location | Contents |
|---|---|
| `~/.lemuria-tools` (`LEMURIA_TOOLS`) | pinned tools |
| `~/.lemuria-infra` (`LEMURIA_INFRA_HOME`) | receipts, worktrees, logs |
| `~/bm-production` (`BMPROD_HOME`) | the production engine's runs and inventory |

## Commands

| Command | What it does |
|---|---|
| `infra/lemuria bootstrap [--system] [--no-apps]` | Installs the tools in [`tools.lock.json`](tools.lock.json) in isolation, each download checked against its SHA-256: Node 24, Supabase CLI 2.81.3, bpy 5.3.1 venv, KTX 4.4.2, glTF Transform 4.5.1, uv, and a spatial venv with PROJ via pyproj. Then runs `npm ci` from each lockfile. `--system` (root) also installs Mesa EGL and starts `dockerd`. Idempotent. |
| `infra/lemuria doctor [--json]` | Reports hardware (CPU, RAM, disk, GPU), tool versions against the lock, repo heads, `node_modules` state, and Blender/Cycles devices and GL engines. Everything is measured, nothing assumed. |
| `infra/lemuria start\|stop\|status [apps] [--backend]` | Starts lemuria-life on :8181, playground-app on :8182, lemuria-worlds on :8183 (runtime GLBs generated first) and black-mountain-spatial on :8184, all on 127.0.0.1 only. Health checks include GLB delivery and the twin page. Only processes this tool started are stopped. |
| `infra/lemuria ci <repo> [workflow] [job] [--matrix k=v]` | Replays the repository's own GitHub Actions job in a throwaway worktree and writes a receipt (see below). |
| `infra/lemuria task start\|check\|list\|finish` | One worktree per task, pinned to an exact base, with declared file ownership checked against `production/coordination.json`. |
| `infra/lemuria render <production> ...` | `bmprod run`: the existing production engine. |
| `infra/lemuria render-bench [...]` | Cycles benchmark through the engine's own `bmtk.render.configure`. One process per config; reports time, peak memory, PSNR and SSIM against a reference. |
| `infra/lemuria film-verify FILM [--frames-json F] [--derive DIR]` | Full-decode film acceptance (frame count, errors, frozen and black runs, colour metadata), bound to the engine's `frames.json`. Writes and verifies WebM, mobile-720p and poster derivatives. |
| `infra/lemuria verify-assets`, `infra/lemuria bmprod ...` | The existing bmprod registry and CLI. |
| `node infra/tests/ecosystem-smoke.mjs` | Founder-journey browser smoke across the running apps, at desktop and 390 px. |
| `infra/lemuria review` | Private `~/.lemuria-infra/founder-review.html` built from receipts. |
| `infra/lemuria test` | Infra unit tests plus the production engine's pytest suite. |
| `infra/lemuria capabilities derive\|check\|show` | The shared capability contract ([`contracts/capabilities.json`](contracts/capabilities.json)), derived from the four checkouts; `check` fails on drift. |
| `infra/lemuria pipeline handoffs DIR` | Producer to consumer: every `DIR/*/handoff.json` validated against bytes and capabilities, loaded by each consuming app's loader path, receipts written and re-validated. |
| `infra/lemuria pipeline compat [--generate]` | Real Worlds runtime GLBs through every app's loader path, compared with what the capability contract predicts. |
| `infra/lemuria gate <repo> [sha]` | Mandatory release gates at an exact commit ([`contracts/release-gates.json`](contracts/release-gates.json)). No override flag. |
| `infra/lemuria founder-review [--deliveries DIR] [--backend]` | Doctor, capabilities, start, status, smoke, compat, handoffs, gates and review page under one trace id. |
| `infra/lemuria events [N]` | Last N structured events from `~/.lemuria-infra/events.jsonl`. |

## CI replay (`lib/ci_local.py`)

The workflow file stays the single source of truth; no gate is re-implemented here.

**How a replay runs**
- `run:` steps execute as on GitHub: `bash --noprofile --norc -eo pipefail`, the job's default working directory, `GITHUB_ENV`, `GITHUB_PATH`, `GITHUB_OUTPUT`, step `if:` with `always()`/`success()`/`failure()`, and `matrix`/`github`/`runner`/`env` expressions. `vars.*` evaluate to empty.
- Common actions are mapped:
  - `checkout`: the worktree at the exact commit;
  - `setup-node`: the matching Node major;
  - `setup-python`: a venv of the pinned minor, via uv when it is not installed;
  - `supabase/setup-cli`: the exact CLI version must match;
  - `upload-artifact`: copied locally;
  - `cache`: a no-op.
  - Any other action fails closed.

**What is refused**
- Jobs named deploy, release, publish or production.
- Jobs that read `secrets.*`.
- Steps that deploy (Vercel), push or tag, change GitHub releases or comments, `npm publish`, or `supabase link`/`db push`/`functions deploy`/`secrets set`.

**Deviations** from GitHub's runner are listed in every receipt. The main one: Playwright pins (1.51.1, Chromium revision 1161) cannot download browsers from this network, so the pinned revision is served by the preinstalled Chromium build, and every receipt says so.

## Asset handoff contract (`lib/handoff.py`, `contracts/`)

The producer (Codex, Blender lane) hands runtime assets to the application lanes (Claude) through two JSON documents. The asset inventory stays bmprod; a handoff only points at `production/manifests/production-assets.json` records by `manifest_asset_id`.

| Document | Schema | Says |
|---|---|---|
| Producer handoff | [`contracts/handoff.schema.json`](contracts/handoff.schema.json) (`lemuria-handoff/1`) | identity, version, exact source commit, every file with role (lod-0/1/2, collision, ground, navigation, texture, material, master), SHA-256 and bytes, navigation/door/interaction anchors in metres, glTF units and orientation, material and texture dependencies, artifact location with its #33 authorization, review status, required app compatibility |
| Consumer receipt | [`contracts/receipt.schema.json`](contracts/receipt.schema.json) (`lemuria-receipt/1`) | exact consumed version and hashes, app commit, acceptance level (mocked, origin-mapped, local-authenticated, real-device, production), import result, load/render/collision/navigation tests with evidence files, performance measurements, PNG screenshots, open defects |

```bash
infra/lemuria handoff draft bm-estate/living-water@v20-r1 > handoff.json   # files filled from the manifest only
infra/lemuria handoff validate handoff.json --artifacts /private/delivery   # against the actual bytes
infra/lemuria handoff consume  handoff.json --artifacts /private/delivery --app lemuria-worlds --out receipt.json
infra/lemuria handoff receipt  receipt.json --handoff handoff.json --evidence /private/evidence --app-repo ../lemuria-worlds
```

**Fails closed** on: no artifact directory or an unavailable file; size or SHA-256 mismatch; a version, hash or source commit that disagrees with the manifest; a superseded (stale) record; a GLB that is not a valid glTF 2.0 container; an undeclared or missing texture/material dependency; a required glTF extension the handoff does not allow; missing lod-0 or collision; no spawn or door anchor; an anchor outside the lod-0 bounds; a `pending` asset used for `--purpose production`; and any `app_identity` different from the production identity without an approved mapping (`--mappings`, owner approval URL). A receipt is refused when it claims `passed` without evidence files whose hashes match, `accepted` without every required test passed and a screenshot, or a consumed version other than the handoff's.

`consume` records only what it measured (container import, triangles, meshes, materials). Load, render, collision and navigation stay `not-run` until the application run supplies evidence. Nothing here fetches, uploads or simulates a file: `test_real_manifest_asset_travels_or_fails_closed` validates the real `bm-estate/living-water@v20-r1` when `LEMURIA_HANDOFF_FILE` and `LEMURIA_HANDOFF_ARTIFACTS` point at the producer's handoff and bytes, and otherwise proves the same asset is refused.

### V43-C: canonical roles, anchors and compatibility

**LOD naming.** One vocabulary, decided from the file name's tokens (any of `-`, `.`, `_` as separators) and the manifest category, never by default:

| Handoff role | Name tokens | Twin `lods[].level` |
|---|---|---|
| `lod-0` (full / desktop) | none, `lod0`, `desktop`, `full`, `hero` | 0 |
| `lod-1` (mobile / VR) | `lod1`, `mobile`, `mobile-vr`, `vr`, `quest` | 1 |
| `lod-2` (far) | `lod2`, `far`, `thumb` | 2 |
| `collision`, `ground`, `ground-collision` | `collision` (category `collision-export`), `ground` | – |

A name with two LOD tokens, a collision name in `geometry-export` (or the reverse), or two files claiming one role is refused. A role different from the classification needs `role_override {reason, approved_by}`.

**Anchors.** Positions are glTF scene space (`anchor_frame: gltf-scene`): Y-up metres after node transforms. They are checked against the bounds of the vertices lod-0 and ground actually index, after the default scene's transforms (unused vertices, such as Oak's at −60 m, no longer count). A door anchor carries `door: {leaf, opening_id}`; `leaf: none` is an **open threshold** (passable, nothing moves) and needs no dynamic-door test; `hinged`, `sliding` or `pocket` adds a required `doors` test to the receipt. `door` is required for `--purpose production`.

**Compatibility.** `compatibility.apps` is checked against `contracts/capabilities.json`: every extension a GLB *uses* must be decodable by every listed app with code the app ships (drei's Draco decoder comes from `www.gstatic.com`, so Draco does not count), file size, embedded images and texture size must fit each app, and Lemuria.life, which loads no GLB, cannot be a target. Today: the twin accepts no extension and no embedded image; Playground has no Draco, meshopt or KTX2 decoder; Worlds has meshopt but no KTX2.

**Identity and sessions** (recorded in the contract, not changed here): Playground's Supabase project is the identity provider; Worlds signs in with it (PKCE, `detectSessionInUrl` off, tokens never in URLs); sessions are per origin. Lemuria.life keeps a separate member session against a different project; there is no identity continuity between the website and Playground until the owners decide one.

## Release safeguards

`infra/lemuria gate` passes a repository only when every mandatory check concluded `success` at that exact commit and the local receipts (capabilities, compatibility matrix) are ok. Missing, pending, skipped or cancelled is not a pass. It reports `deployed-past-failed-gate` when the deploy check already ran over a failure. Waivers live only in `release-gates.json` with the exact sha, an owner URL and an expiry, and are printed every time.

## Observability

Every command inherits one `LEMURIA_TRACE_ID`. Structured events (`ts, trace_id, component, event, status, …`, token patterns redacted) go to `~/.lemuria-infra/events.jsonl`; receipts carry the trace id. Cross-command errors use one shape: `{code, message, component, hint, trace_id}`. Health: `infra/lemuria status --json` (apps and local backend) and the gate and review receipts.

## Rollback

Everything here is additive and local. To roll back V43-C, check out `9cfca851752280e326ecf7c53c7b13f25c0f5e31` (`infra/**` only changed); `rm -rf infra/runtime/node_modules`; receipts under `~/.lemuria-infra/{pipeline,gates,founder-review}` and `events.jsonl` can be deleted. Handoffs written for V42 still validate except where they relied on the old misclassification (e.g. a mobile export drafted as a second lod-0) — that refusal is intended. The application patches are separate commits on exact bases; reverting one is `git revert <commit>` in that repository.

## Cross-app links

The apps do not accept local URLs for each other:
- `lemuria-life/src/lib/playground.ts` accepts only `https:` overrides.
- playground-app and lemuria-worlds hard-code their production origins.

So the local stack cannot link app to app with real local URLs. The browser smoke maps each production origin (`ecosystem.json` `production_origins`) onto the local server, and every receipt calls this "origin-mapped".

V43-C prepared exact-base patches for the owning lanes (posted in #33, not merged here): lemuria-life accepts `http://127.0.0.1:PORT` / `http://localhost:PORT` overrides only when `import.meta.env.DEV` (its check proves the production bundle contains no loopback rule), and lemuria-worlds accepts a loopback `VITE_PLAYGROUND_ORIGIN` only when `VITE_APP_ENV=development`, like its local Supabase rule. Playground's hard-coded origins (`src/data/communities.ts`, `src/pages/Worlds.tsx`) need the same treatment from the platform lane. Separately, lemuria-worlds `app/src/plugs/missions.ts` falls back to `playground-app-kappa-orpin.vercel.app` while every other app uses `playground-app-main.vercel.app`; `capabilities check` reports it until the owners pick one.

## Blocked here (recorded, not worked around)

| Capability | Blocker | Resolution owner |
|---|---|---|
| Local Supabase stack: image source | `public.ecr.aws` (the CLI default) answers "Data limit exceeded" and redirects to `d2glxqk2uabbnd.cloudfront.net`, which this network does not allow. **Worked around:** pull the same images from Docker Hub and run with `--env SUPABASE_INTERNAL_IMAGE_REGISTRY=docker.io`. Docker Hub may answer 429 to anonymous pulls; retry later. | Environment owner (allow the CDN host), or keep using Docker Hub |
| Local Supabase stack: Realtime | Cloud session kernels have no IPv6, and the Realtime image hard-codes an IPv6 HTTP listener (`socket_opts: [:inet6]`), so it exits with `eafnosupport`. **Worked around:** `--env SUPABASE_REALTIME_ENABLED=false`. No playground-app gate test uses Realtime (checked). | None needed for the gate; a machine with IPv6 runs it unchanged |
| Local Supabase stack: edge functions | The functions themselves now import only `npm:` specifiers, but the CLI's own edge-runtime main worker imports `https://deno.land/std/...`, and containers have no DNS or proxy route out of a cloud session (V43-C: `worker boot error ... dns error`). Step 6 (stack start, every migration, installed-version checks, fresh and upgrade) **passes** here with `--env SUPABASE_EDGE_RUNTIME_ENABLED=false`; steps 7–9 need functions. | GitHub Actions is the authoritative runner (stack start, functions and migration inventory pass there; only the browser journey fails). Locally: a machine with open egress. |
| GPU rendering | No GPU in cloud sessions. Cycles runs on CPU; the benchmark records the device list. | Run `render-bench` on a GPU machine with `BMPROD_CYCLES_DEVICE`. |
| Pinned Playwright browsers | `cdn.playwright.dev` and `playwright.download.prss.microsoft.com` are not allowed. | Mapped to the preinstalled Chromium, recorded as a deviation. |
| Hosted Supabase status | V43-C read the one project this account sees (`prxxjicrzhfosqggqtup`) with read-only `list_projects`/`list_migrations`; nothing was changed. Its history does not match the repository (see #33). | the owner (#33, Playground #15). |
| npm registry (V41/V42) | **Resolved**: `registry.npmjs.org` is reachable; `bootstrap` installs every pinned tool and `npm ci` passes in all three app checkouts. | – |

## Asset consumption gate (V44-C)
`infra/lemuria asset gate HANDOFF.json --app <repo> [--artifacts DIR] --browser` is the regression suite every Codex handoff passes before an app may load it: authorized retrieval (immutable release-asset ids, #33 approval quoting the handoff content digest, named receivers), SHA-256/size verification into a content-addressed cache with retry and Range resume, deep GLB/texture integrity (full image decode), world-space anchor bounds, desktop/mobile/XR variant selection (`contracts/device-profiles.json`), collision/navigation/dynamic-door walk tests (`lib/walk_accept.py`) and a three@0.170.0 load/render probe in Chromium per device. Only a fully passed gate can `promote`; `rollback` restores the previous release. Apps load promoted releases through `consumer/lemuria-assets.mjs` (verifies bytes with WebCrypto before parsing). Genuine packages: `LEMURIA_GENUINE_HANDOFFS=<dir> infra/lemuria test`.
