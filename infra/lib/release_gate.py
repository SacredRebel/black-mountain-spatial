"""Release safeguard: a failed or missing mandatory acceptance gate can never be silently bypassed.

    infra/lemuria gate <repo> [<sha>] [--json]

Reads infra/contracts/release-gates.json and, for the exact commit (default: the checkout's HEAD):
- every listed GitHub check run must exist and conclude `success` (read-only `gh api`);
- every listed local receipt must exist, be fresh for this machine's checkouts, and be ok
  (capabilities-check: `capabilities check` now; compat-matrix: the newest ~/.lemuria-infra/pipeline/*/compat.json);
- if the repo's deploy check already ran at this commit while a gate failed, that is reported as
  `deployed-past-failed-gate` (the situation V42-A found on playground-app).
There is no --force. A waiver must be in the policy file with the exact sha, an owner approval URL
(SacredRebel GitHub) and an unexpired date; it is printed and recorded in the receipt every time.
Exit 0 only when every gate passed or is validly waived. Receipts: ~/.lemuria-infra/gates/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import INFRA, ecosystem_repo_paths, event, infra_home, load_json, trace_id, write_json_atomic  # noqa: E402

POLICY = INFRA / "contracts" / "release-gates.json"


def github_checks(repo: str, sha: str) -> dict[str, str]:
    r = subprocess.run(["gh", "api", f"repos/SacredRebel/{repo}/commits/{sha}/check-runs?per_page=100",
                        "--jq", "[.check_runs[]|{name, status, conclusion}]"], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(f"gh api failed: {r.stderr.strip()[:300]}")
    out: dict[str, str] = {}
    for c in json.loads(r.stdout or "[]"):
        out[c["name"]] = c["conclusion"] or c["status"]  # pending runs report status (queued/in_progress)
    return out


def local_receipt(kind: str, repo: str) -> tuple[str, str]:
    if kind == "capabilities-check":
        r = subprocess.run([sys.executable, str(INFRA / "lib" / "capabilities.py"), "check"], capture_output=True, text=True)
        try:
            doc = json.loads(r.stdout)
        except json.JSONDecodeError:
            return "failure", r.stderr[-300:]
        mine = [x for x in doc["drift"] + doc["errors"] if x.startswith(repo + ":") or x.startswith("backend project references")]
        others = len(doc["drift"]) + len(doc["errors"]) - len(mine)
        note = f" ({others} finding(s) in other repositories, not blocking this one)" if others else ""
        return ("success" if not mine else "failure"), ("; ".join(mine) or "contract matches this repository") + note
    if kind == "compat-matrix":
        docs = sorted((infra_home() / "pipeline").glob("*/compat.json"), key=lambda p: p.stat().st_mtime)
        if not docs:
            return "missing", "run infra/lemuria pipeline compat"
        d = load_json(docs[-1])
        return ("success" if d["ok"] else "failure"), f"{docs[-1]}: {d['loads']} loads, {d['mismatches']} mismatches"
    return "missing", f"unknown receipt kind {kind}"


def waiver_for(policy: dict, repo: str, sha: str, gate: str) -> dict | None:
    today = dt.date.today().isoformat()
    for w in policy.get("waivers", []):
        if (w.get("repo"), w.get("sha"), w.get("gate")) == (repo, sha, gate) \
                and str(w.get("approved_by", "")).startswith("https://github.com/SacredRebel/") and str(w.get("expires", "")) >= today:
            return w
    return None


def evaluate(repo: str, sha: str, policy: dict) -> dict:
    spec = policy["repos"].get(repo)
    if spec is None:
        raise SystemExit(f"{repo}: no gate policy (add it to {POLICY})")
    gates, waived = [], []
    try:
        checks = github_checks(repo, sha)
        gh_error = None
    except RuntimeError as e:
        checks, gh_error = {}, str(e)
    for name in spec["github_checks"]:
        state = checks.get(name, "missing" if gh_error is None else "unknown")
        gates.append({"gate": name, "source": "github-actions", "state": state, "detail": gh_error})
    for kind in spec.get("local_receipts", []):
        state, detail = local_receipt(kind, repo)
        gates.append({"gate": kind, "source": "local-receipt", "state": state, "detail": detail})
    for g in gates:
        g["passed"] = g["state"] == "success"
        if not g["passed"]:
            w = waiver_for(policy, repo, sha, g["gate"])
            if w:
                g["waived_by"] = w
                waived.append(g["gate"])
    blocking = [g["gate"] for g in gates if not g["passed"] and "waived_by" not in g]
    deploy = spec.get("deploy_check")
    deployed = checks.get(deploy) if deploy else None
    findings = []
    if deployed == "success" and blocking:
        findings.append({"code": "deployed-past-failed-gate", "detail": f"{deploy} succeeded at {sha[:12]} while {blocking} did not pass"})
    return {"schema": "lemuria-gate-receipt/1", "trace_id": trace_id(), "repo": repo, "sha": sha,
            "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "releasable": not blocking, "blocking": blocking, "waived": waived, "gates": gates,
            "deploy_check": {"name": deploy, "state": deployed}, "findings": findings, "policy_owner": spec["owner_approval"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria gate")
    ap.add_argument("repo")
    ap.add_argument("sha", nargs="?")
    ap.add_argument("--policy", type=Path, default=POLICY)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    sha = a.sha
    if not sha:
        sha = subprocess.run(["git", "-C", str(ecosystem_repo_paths()[a.repo]), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if len(sha) != 40:
        raise SystemExit("gate needs the full 40-hex commit")
    doc = evaluate(a.repo, sha, load_json(a.policy))
    path = infra_home() / "gates" / f"{a.repo}-{sha[:12]}-{doc['trace_id']}.json"
    write_json_atomic(path, doc)
    event("gate", a.repo, "ok" if doc["releasable"] else "fail", sha=sha, blocking=doc["blocking"], waived=doc["waived"])
    if a.json:
        print(json.dumps(doc, indent=2))
    else:
        for g in doc["gates"]:
            mark = "PASS " if g["passed"] else ("WAIVED" if "waived_by" in g else "FAIL ")
            print(f"{mark} {g['gate']:38s} {g['state']:10s} {g['source']}" + (f"  ({g['detail']})" if g.get("detail") and not g["passed"] else ""))
            if "waived_by" in g:
                print(f"       waiver: {g['waived_by']['approved_by']} expires {g['waived_by']['expires']}")
        for f in doc["findings"]:
            print(f"FINDING {f['code']}: {f['detail']}")
        print(f"{'RELEASABLE' if doc['releasable'] else 'NOT RELEASABLE'} {a.repo}@{sha[:12]}  receipt: {path}")
    return 0 if doc["releasable"] else 1


if __name__ == "__main__":
    sys.exit(main())
