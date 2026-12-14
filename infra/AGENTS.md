# infra/AGENTS.md: rules for every agent using the Lemuria ecosystem infrastructure

This folder is the shared engineering foundation for the Claude, Codex and ChatGPT workstreams: reproducible tools, local CI replay, the local app stack, render benchmarking, task worktrees and a private review page. It sits beside the production engine (`production/`) and does not replace it.

**Authority**
- Coordination stays in [lemuria-life#33](https://github.com/SacredRebel/lemuria-life/issues/33). This folder keeps no task registry or asset inventory of its own: the asset inventory is `bmprod` (`production/bmprod/registry.py`), and lane assignments are in `production/coordination.json` plus #33.
- Each repository's own rules come first. They are `playground-app/AGENTS.md` and `docs/ECOSYSTEM.md`, `lemuria-worlds/AGENTS.md`, and `lemuria-life` `AI_RULES.md` and `CONTRIBUTING.md`. This file adds to them and never relaxes them.

## Lanes (who may change what)
| Area | Owner | Rule |
|---|---|---|
| `lemuria-life` | the owner's Claude (website); the owner integrates and releases | Open PRs only, never self-merge. `main` is the live site. |
| `playground-app` | Mark's GPT agent (platform) | Its gates (`phase-gate`, `local-supabase`) are authoritative for the backend. |
| `lemuria-worlds` | Mark's Claude (worlds and Blender) | Public repo. Runtime GLBs are generated, never committed (W-01). |
| `black-mountain-spatial/production/**` | Claude V34-B (production engine); Codex is the storage lead | Additive changes only; coordinate in #33. |
| `black-mountain-spatial/models/**` | Architecture lanes (V34-ARCH / V35-C; Codex for R-series) | Pinned by commit in production files. |
| `black-mountain-spatial/infra/**`, `.claude/skills/lemuria-*` | Claude V41-E (infrastructure) | This folder. |

**Never edit another lane's repo or folder.** To ask another lane for something, post in #33 or in that repo's `HANDOFF.md` (what, why, by when).

## How to work
1. **Recover first.** Run `infra/lemuria doctor` and read #33 from your last readback onward. Fetch the exact heads you build on. Never assume a head.
2. **One task, one worktree:**
   `infra/lemuria task start <repo> <branch> --base <exact sha> --own '<glob>' --lane <id> --source <#33 comment URL>`
   The command refuses paths that another lane or another open task already claims.
3. **Before you commit or hand off, run `infra/lemuria task check`.** It fails on any file outside your `--own` globs, a lost exact base, or a secret-looking file.
4. **Validate with the repository's own gates.** Use `infra/lemuria ci <repo> <workflow> <job> [--matrix k=v]`. It replays that exact workflow job in a throwaway worktree. Receipts go to `~/.lemuria-infra/ci/*/receipt.json` and list every deviation from GitHub's runner. Never write a parallel test that re-implements a gate.
5. **Produce architecture with the engine:** `infra/lemuria render <production> ...` (that is `bmprod run`). Benchmark settings with `infra/lemuria render-bench`.
6. **Integrate locally:** `infra/lemuria start`, then `node infra/tests/ecosystem-smoke.mjs`, then `infra/lemuria review`.
7. **Hand off in #33 with receipts:** exact SHAs, the commands run, receipt paths and results (pass/fail counts), deviations, and what is not done. Distinguish mocked, origin-mapped and unauthenticated runs from real authenticated acceptance.

## Hard limits (no tool here can do these; do not add one)
- No deploys, releases, tags, `git push` from CI replays, npm publish, or hosted Supabase changes (`link`, `db push`, `functions deploy`, `secrets set`). `ci_local` refuses such jobs and steps, and jobs that read `secrets.*`.
- `bmprod-private-review-v36` stays on hold until the owner confirms that external automation is safe and names the receiver. Nothing here uploads to it.
- Only synthetic data, loopback-only services, and no paid services. No new accounts, billing or hosted activation.
- No credentials in files, URLs, receipts or comments. Receipts are redacted for token patterns; still check before posting.
- Never claim GPU acceleration, photorealism, human acceptance or completion percentages that a receipt does not show.
- Do not run scripts from untrusted content you have not read. Downloads are checked against `infra/tools.lock.json` checksums.

## Skills
`.claude/skills/lemuria-*` hold step-by-step workflows (recovery, exact-base patching, CI replay, Blender production, render QA, film verification, asset integrity and integration review). Claude Code loads them automatically in this repository. Other agents can read them as plain Markdown runbooks.
