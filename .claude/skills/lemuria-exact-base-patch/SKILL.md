---
name: lemuria-exact-base-patch
description: Make a change in an isolated worktree pinned to an exact base commit with declared file ownership, then hand it off as a branch or patch. Use for any code, model or doc change in the Lemuria repos.
---
# Exact-base patch in an isolated worktree

1. Pick the exact base: a full SHA from #33 or from `ls-remote`, never "main".
2. Start the task:
   `infra/lemuria task start <repo> <lane-prefix>/<slug> --base <sha> --own '<glob>' [--own ...] --lane <lane_id> --source <#33 comment URL>`
   - Paths that another lane claims in `production/coordination.json`, or that another open task holds, are refused. Resolve the overlap in #33. Do not force it.
   - Prefixes: `worlds/` (lemuria-worlds); `v<NN>/...` (black-mountain-spatial); `feat/` or `fix/` (playground-app). In lemuria-life, open a PR and never merge it.
3. Work only inside the printed worktree. Commit small. Keep secrets, binaries and member data out (`lemuria-worlds` is public).
4. Run `infra/lemuria task check` and fix every FAIL line:
   - outside-ownership edits
   - a lost base
   - secret-looking files
5. Validate with the repository's own gate (see `lemuria-ci-replay`) on the committed HEAD.
6. Hand off:
   - Push the branch: `git -c push.negotiate=true push -u origin <branch>`. Push only when your task allows it, and never to `main` of `lemuria-life`.
   - If you cannot push, use `git format-patch --stdout <base>..HEAD > change.patch` and give its SHA-256.
   - Post in #33: base SHA, head SHA, files changed, the gate receipt, and what is not done.
7. Run `infra/lemuria task finish <branch>`. It refuses while uncommitted work exists.
