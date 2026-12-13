"""Reproducible founder-review startup and validation, built from the existing infra/lemuria commands.

    infra/lemuria founder-review [--deliveries DIR] [--backend] [--no-start] [--keep-running]

One trace id (LEMURIA_TRACE_ID) runs through every step, so events.jsonl, receipts and the review page
can be joined. Steps run in order; a failed step is recorded and the run continues so the page shows the
whole picture, but the command exits non-zero when any *mandatory* step failed. Nothing is skipped
silently: a step that cannot run here is recorded as `blocked` with its reason.

  1 doctor                    tools, versions, repo heads
  2 capabilities check        committed contract vs the four checkouts
  3 start [--backend]         four apps on 127.0.0.1:8181-8184 (+ local Supabase when Docker can pull)
  4 status                    health of every service (stack status --json)
  5 ecosystem smoke           founder-journey browser smoke (origin-mapped)
  6 pipeline compat           real Worlds GLBs through every app's loader path vs the contract
  7 pipeline handoffs         Codex deliveries -> receipts (only with --deliveries)
  8 gate <repo>               release gates at each checkout's exact HEAD
  9 review                    private page ~/.lemuria-infra/founder-review.html
 10 stop                      stops only what step 3 started (unless --keep-running)

Receipt: ~/.lemuria-infra/founder-review/<trace id>.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import INFRA, event, infra_home, trace_id, write_json_atomic  # noqa: E402

LEMURIA = str(INFRA / "lemuria")
REPOS = ["lemuria-life", "playground-app", "lemuria-worlds", "black-mountain-spatial"]


def step(name: str, cmd: list[str], mandatory: bool, timeout: int = 3600, cwd: str | None = None) -> dict:
    t = time.time()
    event("founder-review", name, "start")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=os.environ.copy())
        status = "ok" if r.returncode == 0 else "fail"
        tail = (r.stdout + r.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        status, tail, r = "fail", f"timed out after {timeout}s", None
    rec = {"step": name, "cmd": " ".join(cmd), "mandatory": mandatory, "status": status,
           "exit": None if r is None else r.returncode, "seconds": round(time.time() - t, 1), "output_tail": tail}
    event("founder-review", name, status, exit=rec["exit"], seconds=rec["seconds"])
    print(f"[founder-review] {status.upper():5s} {name:28s} {rec['seconds']:7.1f}s{'' if mandatory else '  (advisory)'}")
    return rec


def blocked(name: str, reason: str, mandatory: bool) -> dict:
    event("founder-review", name, "blocked", reason=reason)
    print(f"[founder-review] BLOCK {name:28s} {reason}")
    return {"step": name, "mandatory": mandatory, "status": "blocked", "reason": reason}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria founder-review")
    ap.add_argument("--deliveries", type=Path, help="Codex delivery root holding */handoff.json and the bytes")
    ap.add_argument("--backend", action="store_true", help="also start the local Supabase stack (needs Docker image pulls)")
    ap.add_argument("--no-start", action="store_true", help="use apps that are already running")
    ap.add_argument("--keep-running", action="store_true")
    a = ap.parse_args(argv)
    tid = trace_id()
    print(f"[founder-review] trace {tid}")
    steps = [step("doctor", [LEMURIA, "doctor"], True, 600),
             step("capabilities check", [LEMURIA, "capabilities", "check"], True, 600)]
    started = False
    if not a.no_start:
        steps.append(step("start", [LEMURIA, "start"] + (["--backend"] if a.backend else []), True, 2400))
        started = steps[-1]["status"] == "ok"
    steps.append(step("status", [LEMURIA, "status", "--json"], True, 120))
    smoke = INFRA / "tests" / "ecosystem-smoke.mjs"
    steps.append(step("ecosystem smoke", ["node", str(smoke)], True, 1800))
    steps.append(step("pipeline compat", [LEMURIA, "pipeline", "compat"], True, 2400))
    if a.deliveries:
        steps.append(step("pipeline handoffs", [LEMURIA, "pipeline", "handoffs", str(a.deliveries)], True, 3600))
    else:
        steps.append(blocked("pipeline handoffs", "no --deliveries: Codex delivery bytes are not on this machine", True))
    for repo in REPOS:
        # Advisory here: the gate decides releases; founder review shows the verdict without being a release.
        steps.append(step(f"gate {repo}", [LEMURIA, "gate", repo], False, 300))
    steps.append(step("review", [LEMURIA, "review"], True, 300))
    if started and not a.keep_running:
        steps.append(step("stop", [LEMURIA, "stop"] + (["--backend"] if a.backend else []), False, 300))
    failed = [s["step"] for s in steps if s["mandatory"] and s["status"] != "ok"]
    doc = {"schema": "lemuria-founder-review/1", "trace_id": tid, "ok": not failed, "mandatory_not_ok": failed, "steps": steps,
           "review_page": str(infra_home() / "founder-review.html"), "events": str(infra_home() / "events.jsonl")}
    path = infra_home() / "founder-review" / f"{tid}.json"
    write_json_atomic(path, doc)
    print(f"[founder-review] {'OK' if doc['ok'] else 'NOT OK: ' + ', '.join(failed)}  receipt: {path}")
    return 0 if doc["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
