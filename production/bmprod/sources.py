"""Recover generator sources at an exact Git commit, without touching any branch or checkout.

Another lane's work (for example V34-ARCH on `v34/arch-oak-organic-pilot`) is consumed by
commit, not by merging its branch: files are read from the repository object store with
`git cat-file`, written into the job, and recorded with their commit, path, Git blob id and
SHA-256. If the commit is not in the local clone the stage fails and prints the exact
bounded fetch to run; it never fetches, checks out or rewrites anything itself.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .util import REPO_ROOT, sha256_bytes, sha256_file, utc_now


class SourceUnavailable(RuntimeError):
    pass


def _git(*args, repo=REPO_ROOT, binary=False):
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if proc.returncode:
        raise SourceUnavailable(proc.stderr.decode(errors="replace").strip())
    return proc.stdout if binary else proc.stdout.decode().strip()


def resolve_commit(commit: str, branch: str | None = None, repo=REPO_ROOT) -> str:
    try:
        return _git("rev-parse", "--verify", f"{commit}^{{commit}}", repo=repo)
    except SourceUnavailable:
        hint = f"git -C {repo} fetch --depth=20 origin {branch}" if branch else f"git -C {repo} fetch --depth=1 origin {commit}"
        raise SourceUnavailable(f"commit {commit} is not in the local clone; run: {hint}")


def list_paths(commit: str, path: str, repo=REPO_ROOT) -> list[str]:
    out = _git("ls-tree", "-r", "--name-only", commit, "--", path, repo=repo)
    return [p for p in out.splitlines() if p]


def materialize(commit: str, paths: list[str], dest: Path, repo=REPO_ROOT, strip: str = "") -> list[dict]:
    """Write `paths` (files or directories) as of `commit` into `dest`. Returns file records."""
    dest = Path(dest)
    records = []
    files = []
    for p in paths:
        found = list_paths(commit, p, repo)
        if not found:
            raise SourceUnavailable(f"{p} does not exist at {commit[:12]}")
        files += found
    for path in sorted(set(files)):
        blob = _git("rev-parse", f"{commit}:{path}", repo=repo)
        data = _git("cat-file", "blob", blob, repo=repo, binary=True)
        rel = path[len(strip):].lstrip("/") if strip and path.startswith(strip) else path
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != data:
            target.write_bytes(data)
        records.append({"path": path, "staged_as": rel, "git_blob": blob, "bytes": len(data), "sha256": sha256_bytes(data)})
    return records


def branch_head(branch: str, repo=REPO_ROOT) -> str | None:
    for ref in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}"):
        try:
            return _git("rev-parse", "--verify", ref, repo=repo)
        except SourceUnavailable:
            continue
    return None


def changed_since(commit: str, head: str, paths: list[str], repo=REPO_ROOT) -> list[str]:
    if commit == head:
        return []
    out = _git("diff", "--name-only", commit, head, "--", *paths, repo=repo)
    return [p for p in out.splitlines() if p]


def stage_pinned(params: dict) -> dict:
    """Host stage. params: repo_commit, branch (informational), paths, strip, label, expected_files
    ({relative path: sha256}, optional), upstream (who owns the source)."""
    out = Path(params["out"])
    commit = resolve_commit(params["commit"], params.get("branch"))
    records = materialize(commit, params["paths"], out / "src", strip=params.get("strip", ""))
    findings = []
    for rel, sha in (params.get("expected_files") or {}).items():
        rec = next((r for r in records if r["staged_as"] == rel), None)
        if rec is None or rec["sha256"] != sha:
            findings.append({"check": "pinned-source-hash", "severity": "error", "object": rel,
                             "detail": f"expected {sha[:12]}, found {rec['sha256'][:12] if rec else 'missing'}"})
    head = branch_head(params["branch"]) if params.get("branch") else None
    drift = changed_since(commit, head, params["paths"]) if head else []
    if head and drift:
        findings.append({"check": "pinned-source-behind-branch", "severity": "warning", "object": params["branch"],
                         "detail": f"branch head {head[:12]} changed {len(drift)} pinned file(s) since {commit[:12]}: {drift[:6]}; "
                                   "outputs stay tied to the pinned commit until the production pin is moved"})
    manifest = {"label": params.get("label"), "repository": params.get("repository"), "branch": params.get("branch"),
                "commit": commit, "branch_head_seen": head, "owner_lane": params.get("upstream"),
                "recovered_at": utc_now(), "files": records}
    (out / "source-manifest.json").write_text(__import__("json").dumps(manifest, indent=2) + "\n")
    return {"commit": commit, "branch_head_seen": head, "files": len(records), "findings": findings,
            "passed": not any(f["severity"] == "error" for f in findings),
            "summary": f"{len(records)} files at {commit[:12]}" + (f"; branch moved {len(drift)} pinned files" if drift else "")}
