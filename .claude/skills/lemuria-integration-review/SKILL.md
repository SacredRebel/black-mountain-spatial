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
