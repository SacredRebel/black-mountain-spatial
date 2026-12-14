---
name: lemuria-ci-replay
description: Run a repository's own GitHub Actions gate locally (dependency validation, database migration fresh/upgrade tests, browser acceptance) with a receipt. Use instead of writing a parallel test or waiting for CI.
---
# Replay a repository gate locally

- List jobs and their safety verdicts: `infra/lemuria ci <repo>`. Deploy, release and production jobs, and jobs that read `secrets.*`, are refused.
- Show the step plan: `infra/lemuria ci <repo> <workflow.yml> <job> --plan`.
- Run: `infra/lemuria ci <repo> <workflow.yml> <job> [--matrix practice=fresh] [--ref <sha>]`.
  - The replay runs in a throwaway `git worktree` at that commit. Your checkout is untouched.
  - The receipt is at `~/.lemuria-infra/ci/<run>/receipt.json`. Logs are per step, and uploaded artifacts stay local.
  - `deviations` lists every difference from GitHub's runner. Example: the pinned Playwright Chromium cannot be downloaded here, so it is served by the preinstalled build. Quote the deviations in any handoff.
- Use `--keep` to inspect the worktree afterwards. `--only`/`--skip` narrow the steps; skips are recorded as deviations.

Common gates:
| Purpose | Command |
|---|---|
| Spatial pack + browser | `ci black-mountain-spatial spatial-acceptance.yml source-and-pack` and `... browser-smoke` |
| Playground app gate | `ci playground-app phase-gate.yml verify` |
| Database migrations, fresh and upgrade | `ci playground-app local-supabase.yml local --matrix practice=fresh` (then `upgrade`). Needs Docker with access to the Supabase images; see the infra README "Blocked" section. |
| Worlds full CI | `ci lemuria-worlds ci.yml ci` |
| Website builds | `ci lemuria-life validate-cinematic-public.yml build` (Node 24 is selected automatically) |

Do not weaken a failing assertion to make a replay pass. Report the failing step and its log tail.
