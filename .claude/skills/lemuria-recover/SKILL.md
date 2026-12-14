---
name: lemuria-recover
description: Recover the shared Lemuria state before any work - read issue #33 from the last readback, fetch exact branch heads in the four repos, and check what this machine can run. Use at the start of every Lemuria session or after a long pause.
---
# Recover the shared state (read-only)

1. Read the coordination issue newest-first, from your last readback onward. #33 is the only task authority:
   `curl -s "https://api.github.com/repos/SacredRebel/lemuria-life/issues/33/comments?per_page=100&page=N"`. Page by `page`; the issue has more than 100 comments.
   Note any comment that assigns, blocks or hands off work to your lane, by comment ID.
2. Fetch exact heads, bounded and without unshallowing:
   `git -C <repo> ls-remote --heads origin` and then `git -C <repo> fetch --depth=30 origin <branch>`.
   Record full SHAs. The production engine lives on `black-mountain-spatial` `v34/production-engine`; check for anything newer than the SHA in the last handoff.
3. Run `infra/lemuria doctor` (on a new machine, run `infra/lemuria bootstrap --system` first). Report missing capabilities as missing. If no GPU is present, say so.
4. Before starting work, check for an existing branch, PR or receipt in #33 that already covers it. Reuse it instead of redoing it.

Output: a short readback comment draft listing the comments read (first and last ID), the exact heads, the doctor summary, and your lane's open items. Post it only if your task asks you to.
