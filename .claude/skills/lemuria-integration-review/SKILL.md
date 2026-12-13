---
name: lemuria-integration-review
description: Start the four Lemuria apps (and the local backend when available), run the founder-journey browser smoke, build the private review page and post receipts. Use for cross-app integration checks and founder review preparation.
---
# Integration review

1. `infra/lemuria start [--backend]`: lemuria-life :8181, playground-app :8182, lemuria-worlds :8183 (generates runtime GLBs first), black-mountain-spatial :8184. Every server binds to 127.0.0.1 only. A port held by another process is reported, never killed.
2. `infra/lemuria status` health-checks each app, including GLB delivery and the twin page. `infra/lemuria stop` stops only what the tool started.
3. `node infra/tests/ecosystem-smoke.mjs` walks the founder journey (Lemuria.life → Playground → Guide → Identity → Avatar → Home → Community → Black Mountain → Twin → Worlds → Sanctuary → World Builder → Projects → Home) at 1440 px and 390 px, plus a slow-connection load.
   - **Origin-mapped and unauthenticated:** production origins are served by the local apps and every other external host is blocked. It is a smoke, not authenticated acceptance. Say so in every report.
   - Each step records HTTP status, page errors, console error count, canvases, cross-app links, a screenshot with its SHA-256, and blocked external hosts.
   - Look at the screenshots. A 200 with a loading spinner is not "rendered".
4. `infra/lemuria review` writes `~/.lemuria-infra/founder-review.html`, a private local page built only from receipts. There are no percentages; missing evidence shows as missing.
5. Post in #33:
   - the exact SHAs of all four repos;
   - totals per verdict;
   - each failure with its owner lane;
   - deviations (origin mapping, browser substitution);
   - what was not tested (authenticated persistence, XR on devices, hosted services).

## One command (V43-C)

`infra/lemuria founder-review [--deliveries DIR] [--backend]` runs doctor, `capabilities check`, start, status, the smoke, `pipeline compat`, `pipeline handoffs` (when Codex bytes are on the machine), `gate` for each repo at its exact HEAD, and the review page under one trace id. Its receipt is `~/.lemuria-infra/founder-review/<trace>.json`; `infra/lemuria events` shows the structured log. Report every step's status, including `blocked` ones and why.

- **Asset handoffs:** `infra/lemuria pipeline handoffs <delivery root>` turns each `*/handoff.json` into per-app receipts. Load and render are `harness` level (the app's pinned three.js loader in Chromium, software WebGL). Collision, navigation and doors stay `not-run` until the app itself is exercised. Never report harness results as app acceptance.
- **Compatibility:** `infra/lemuria pipeline compat` must show 0 disagreements with `contracts/capabilities.json`. A disagreement means an app or the contract changed: re-derive and review the diff.
- **Release:** `infra/lemuria gate <repo>` is the only release verdict. There is no override flag; a waiver needs an owner URL, the exact sha and an expiry in `contracts/release-gates.json`.
