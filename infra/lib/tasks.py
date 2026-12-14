"""Isolated, ownership-checked task worktrees for every agent.

    infra/lemuria task start <repo> <branch> --base <ref> --own 'glob' [--own 'glob'] [--lane ID] [--source URL]
    infra/lemuria task check [<branch>]       # run inside the worktree or name the branch
    infra/lemuria task list
    infra/lemuria task finish <branch>        # removes the worktree (the branch stays)

* One worktree per task, pinned to an exact base commit, outside every checkout
  (LEMURIA_INFRA_HOME/worktrees). The caller's checkout is never switched.
* `--own` declares the files the task may change. `check` fails when a change falls
  outside them, when the base commit is no longer an ancestor of HEAD (exact-base rule),
  or when a claimed path is also claimed by another lane in production/coordination.json
  or by another open task here.
* `--source` should be the #33 comment that assigns the work: the coordination issue stays
  the authority; this tool keeps no task registry of its own beyond open worktrees.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SPATIAL_ROOT, ecosystem, ecosystem_repo_paths, git, infra_home, load_json, now_iso, write_json_atomic  # noqa: E402


def tasks_dir() -> Path:
    d = infra_home() / "tasks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def task_file(branch: str) -> Path:
    return tasks_dir() / (branch.replace("/", "__") + ".json")


def coordination_claims() -> list[dict]:
    p = SPATIAL_ROOT / "production" / "coordination.json"
    if not p.exists():
        return []
    out = []
    for a in load_json(p).get("assignments", []):
        for path in a.get("paths", []):
            repo, _, glob = path.partition(":")
            out.append({"agent": a.get("agent"), "lane_id": a.get("lane_id"), "repo": repo, "glob": glob,
                        "status": a.get("status", "assigned"), "source": a.get("source")})
    return out


def overlaps(g1: str, g2: str) -> bool:
    """Conservative: two globs overlap if either matches the other's literal prefix."""
    p1, p2 = g1.split("*")[0], g2.split("*")[0]
    return p1.startswith(p2) or p2.startswith(p1) or fnmatch.fnmatch(p1, g2) or fnmatch.fnmatch(p2, g1)


def start(a) -> int:
    repos = ecosystem_repo_paths()
    repo = repos.get(a.repo)
    if not repo:
        sys.exit(f"unknown repo {a.repo}; one of {', '.join(repos)}")
    base = git(repo, "rev-parse", a.base)
    if not base:
        sys.exit(f"base {a.base} not found in {repo}; fetch it first (bounded: git fetch --depth=50 origin <branch>)")
    if task_file(a.branch).exists():
        sys.exit(f"task {a.branch} already open: {task_file(a.branch)}")
    gh = next(r["github"] for r in ecosystem()["repos"] if r["name"] == a.repo)
    conflicts = []
    for c in coordination_claims():
        if c["repo"] != gh or (a.lane and c["lane_id"] == a.lane):
            continue
        conflicts += [f"{g} overlaps {c['glob']} claimed by {c['agent']} ({c['status']}; {c['source']})" for g in a.own if overlaps(g, c["glob"])]
    for f in tasks_dir().glob("*.json"):
        t = load_json(f)
        if t["repo"] == a.repo:
            conflicts += [f"{g} overlaps {o} held by open task {t['branch']}" for g in a.own for o in t["own"] if overlaps(g, o)]
    if conflicts and not a.accept_overlap:
        print("[task] ownership conflicts:\n  " + "\n  ".join(conflicts))
        print("[task] resolve in #33 first, or rerun with --accept-overlap and record the agreement URL with --source")
        return 3
    wt = infra_home() / "worktrees" / a.repo / a.branch.replace("/", "__")
    cp = subprocess.run(["git", "-C", str(repo), "worktree", "add", "-b", a.branch, str(wt), base], capture_output=True, text=True)
    if cp.returncode != 0:
        sys.exit(cp.stderr.strip())
    rec = {"schema": "lemuria-task/1", "repo": a.repo, "branch": a.branch, "base": base, "base_ref": a.base,
           "own": a.own, "lane": a.lane, "source": a.source, "worktree": str(wt), "started": now_iso(),
           "accepted_overlaps": conflicts}
    write_json_atomic(task_file(a.branch), rec)
    print(f"[task] {a.branch} on {a.repo}@{base[:12]} -> {wt}\n[task] may change: {', '.join(a.own)}")
    return 0


def find_task(branch: str | None) -> dict:
    if branch:
        f = task_file(branch)
        if not f.exists():
            sys.exit(f"no open task {branch}")
        return load_json(f)
    here = Path.cwd().resolve()
    for f in tasks_dir().glob("*.json"):
        t = load_json(f)
        if here == Path(t["worktree"]) or Path(t["worktree"]) in here.parents:
            return t
    sys.exit("not inside a task worktree; name the branch")


def changed_files(wt: Path, base: str) -> list[str]:
    committed = (git(wt, "diff", "--name-only", f"{base}...HEAD") or "").splitlines()
    # porcelain lines start with a two-column status; keep the raw text (no strip)
    raw = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=all"],
                         capture_output=True, text=True).stdout
    working = [l[3:].split(" -> ")[-1] for l in raw.splitlines() if len(l) > 3]
    return sorted(set(committed) | set(working))


def check(a) -> int:
    t = find_task(a.branch)
    wt = Path(t["worktree"])
    problems = []
    if subprocess.run(["git", "-C", str(wt), "merge-base", "--is-ancestor", t["base"], "HEAD"]).returncode != 0:
        problems.append(f"exact base {t['base'][:12]} is no longer an ancestor of HEAD (rebased or reset)")
    files = changed_files(wt, t["base"])
    outside = [f for f in files if not any(fnmatch.fnmatch(f, g) for g in t["own"])]
    problems += [f"outside ownership: {f}" for f in outside]
    for f in files:
        if any(f.endswith(x) for x in (".env", ".pem", ".key")) or "service_role" in f:
            problems.append(f"possible secret file: {f}")
    remote = git(wt, "ls-remote", "--heads", "origin", t["branch"])
    print(f"[task] {t['branch']} base {t['base'][:12]} head {git(wt, 'rev-parse', 'HEAD')[:12]} | {len(files)} changed file(s)"
          + (f" | remote {remote.split()[0][:12]}" if remote else " | not pushed"))
    for p in problems:
        print(f"[task] FAIL {p}")
    if not problems:
        print("[task] ownership and exact-base checks pass")
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria task")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("repo"); s.add_argument("branch"); s.add_argument("--base", required=True)
    s.add_argument("--own", action="append", required=True); s.add_argument("--lane"); s.add_argument("--source")
    s.add_argument("--accept-overlap", action="store_true")
    c = sub.add_parser("check"); c.add_argument("branch", nargs="?")
    sub.add_parser("list")
    f = sub.add_parser("finish"); f.add_argument("branch")
    a = ap.parse_args(argv)
    if a.cmd == "start":
        return start(a)
    if a.cmd == "check":
        return check(a)
    if a.cmd == "list":
        for f in sorted(tasks_dir().glob("*.json")):
            t = load_json(f)
            print(f"{t['repo']:<24} {t['branch']:<36} base {t['base'][:12]}  own {','.join(t['own'])}  {t.get('source') or ''}")
        return 0
    t = find_task(a.branch)
    repo = ecosystem_repo_paths()[t["repo"]]
    cp = subprocess.run(["git", "-C", str(repo), "worktree", "remove", str(t["worktree"])], capture_output=True, text=True)
    if cp.returncode != 0:
        print(f"[task] not closed: {cp.stderr.strip()} (commit or discard the work first; nothing was deleted)")
        return 1
    task_file(a.branch).unlink()
    print(f"[task] closed {a.branch}; branch kept in {repo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
