"""Start, stop and health-check the four Lemuria apps (and optionally the local backend).

Every service binds to 127.0.0.1 only. Ports come from infra/ecosystem.json and are
checked before start, so an unrelated process on a port is reported, never killed.
Only processes this tool started (recorded pid + start time) are ever stopped.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ecosystem, ecosystem_repo_paths, infra_home, now_iso, redact, tools_home, write_json_atomic  # noqa: E402


def state_file() -> Path:
    return infra_home() / "stack" / "state.json"


def load_state() -> dict:
    try:
        return json.loads(state_file().read_text())
    except (OSError, ValueError):
        return {"services": {}}


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def proc_start_time(pid: int) -> str | None:
    try:
        return open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[19]
    except OSError:
        return None


def alive(rec: dict) -> bool:
    return bool(rec.get("pid")) and proc_start_time(rec["pid"]) == rec.get("pid_start")


def http_check(url: str, expect_status: int = 200, expect_text: str | None = None, timeout=10) -> dict:
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lemuria-infra-health"}), timeout=timeout) as r:
            body = r.read(400_000).decode("utf-8", "replace")
            code = r.status
    except urllib.error.HTTPError as e:
        code, body = e.code, ""
    except (urllib.error.URLError, OSError) as e:
        return {"url": url, "ok": False, "error": str(e), "ms": round((time.time() - t0) * 1000)}
    ok = code == expect_status and (expect_text is None or expect_text in body)
    res = {"url": url, "ok": ok, "status": code, "ms": round((time.time() - t0) * 1000)}
    if expect_text and expect_text not in body:
        res["error"] = f"response lacks {expect_text!r}"
    return res


def backend_env() -> dict:
    """API_URL/ANON_KEY from the running local Supabase stack; never printed."""
    eco = ecosystem()["backend"]
    repo = ecosystem_repo_paths()[eco["repo"]]
    env = dict(os.environ, PATH=os.pathsep.join([str(tools_home() / "bin"), os.environ["PATH"]]))
    cp = subprocess.run(["supabase", "status", "-o", "env"], cwd=repo, capture_output=True, text=True, env=env)
    if cp.returncode != 0:
        return {}
    out = {}
    for line in cp.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    if out.get("API_URL", "").startswith(("http://127.0.0.1", "http://localhost")):
        return out
    return {}


def start(names: list[str], backend: bool) -> int:
    eco, repos = ecosystem(), ecosystem_repo_paths()
    st = load_state()
    logs = infra_home() / "stack" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    rc = 0
    benv = {}
    if backend:
        rc |= backend_up()
        benv = backend_env()
        if not benv:
            print("[stack] backend not available; apps start without it")
    for app in eco["apps"]:
        if names and app["name"] not in names:
            continue
        rec = st["services"].get(app["name"], {})
        if alive(rec):
            print(f"[stack] {app['name']:<24} already running (pid {rec['pid']}) on :{app['port']}")
            continue
        if port_open(app["port"]):
            print(f"[stack] {app['name']:<24} port {app['port']} is held by another process; not started")
            rc = 1
            continue
        cwd = repos[app["repo"]] / app["cwd"]
        if not cwd.exists():
            print(f"[stack] {app['name']:<24} checkout missing at {cwd}")
            rc = 1
            continue
        if "install" in app and not (cwd / "node_modules").exists():
            print(f"[stack] {app['name']:<24} node_modules missing: run `infra/lemuria bootstrap --apps {app['name']}`")
            rc = 1
            continue
        prep = app.get("prepare")
        if prep and not list(cwd.glob(prep["creates_glob"])):
            print(f"[stack] {app['name']:<24} preparing: {' '.join(prep['cmd'])} ({prep['note']})")
            cp = subprocess.run(prep["cmd"], cwd=cwd, capture_output=True, text=True)
            (logs / f"{app['name']}.prepare.log").write_text(cp.stdout + cp.stderr)
            if cp.returncode != 0:
                print(f"[stack] {app['name']:<24} prepare FAILED (see {logs / (app['name'] + '.prepare.log')})")
                rc = 1
                continue
        env = dict(os.environ, BROWSER="none")
        for k, v in (app.get("env_backend") or {}).items():
            if benv:
                env[k] = v.format(**benv)
        cmd = [c.format(port=app["port"]) for c in app["start"]]
        log = open(logs / f"{app['name']}.log", "a")
        log.write(f"\n=== {now_iso()} {' '.join(cmd)}\n")
        log.flush()
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        st["services"][app["name"]] = {"pid": p.pid, "pid_start": proc_start_time(p.pid), "port": app["port"],
                                       "cmd": cmd, "cwd": str(cwd), "started": now_iso(),
                                       "backend": bool(benv) and bool(app.get("env_backend"))}
        write_json_atomic(state_file(), st)
        print(f"[stack] {app['name']:<24} started pid {p.pid} -> http://127.0.0.1:{app['port']}/")
    deadline = time.time() + 90
    for app in eco["apps"]:
        if names and app["name"] not in names:
            continue
        while time.time() < deadline and not port_open(app["port"]):
            time.sleep(0.5)
    return rc | status(names, quiet=False)


def stop(names: list[str], backend: bool) -> int:
    st = load_state()
    for name, rec in list(st["services"].items()):
        if names and name not in names:
            continue
        if alive(rec):
            os.killpg(rec["pid"], signal.SIGTERM)
            for _ in range(20):
                if not alive(rec):
                    break
                time.sleep(0.25)
            if alive(rec):
                os.killpg(rec["pid"], signal.SIGKILL)
            print(f"[stack] {name:<24} stopped (pid {rec['pid']})")
        else:
            print(f"[stack] {name:<24} was not running")
        st["services"].pop(name)
    write_json_atomic(state_file(), st)
    if backend:
        eco = ecosystem()["backend"]
        env = dict(os.environ, PATH=os.pathsep.join([str(tools_home() / "bin"), os.environ["PATH"]]))
        subprocess.run(["supabase", "stop", "--no-backup"], cwd=ecosystem_repo_paths()[eco["repo"]], env=env)
    return 0


def backend_up() -> int:
    eco = ecosystem()["backend"]
    repo = ecosystem_repo_paths()[eco["repo"]]
    env = dict(os.environ, PATH=os.pathsep.join([str(tools_home() / "bin"), os.environ["PATH"]]))
    if http_check(eco["api_url"] + eco["health"])["ok"]:
        print("[stack] backend                  already healthy")
        return 0
    log = infra_home() / "stack" / "logs" / "supabase-start.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    print("[stack] backend                  starting disposable local Supabase (first run pulls images)")
    cp = subprocess.run(["supabase", "start"], cwd=repo, env=env, capture_output=True, text=True)
    log.write_text(redact(cp.stdout + cp.stderr))
    if cp.returncode != 0:
        print(f"[stack] backend                  FAILED (see {log})")
        return 1
    return 0


def status(names: list[str], quiet: bool = False, as_json: bool = False) -> int:
    eco, st = ecosystem(), load_state()
    report = {"at": now_iso(), "services": {}}
    rc = 0
    for app in eco["apps"]:
        if names and app["name"] not in names:
            continue
        rec = st["services"].get(app["name"], {})
        base = f"http://127.0.0.1:{app['port']}"
        checks = [http_check(base + h["path"], h.get("expect_status", 200), h.get("expect_text")) for h in app["health"]] \
            if port_open(app["port"]) else []
        ok = bool(checks) and all(c["ok"] for c in checks)
        report["services"][app["name"]] = {"managed": alive(rec), "pid": rec.get("pid"), "url": base + "/",
                                           "healthy": ok, "checks": checks, "backend_wired": rec.get("backend", False)}
        rc |= 0 if ok else 1
    b = ecosystem()["backend"]
    report["backend"] = http_check(b["api_url"] + b["health"], 200, None, timeout=3)
    write_json_atomic(infra_home() / "stack" / "status.json", report)
    if as_json:
        print(json.dumps(report, indent=2))
    elif not quiet:
        for name, s in report["services"].items():
            detail = "; ".join(f"{c['url'].split('127.0.0.1')[1]} {c.get('status', c.get('error'))} {c['ms']}ms" for c in s["checks"]) or "not listening"
            print(f"[status] {name:<24} {'HEALTHY' if s['healthy'] else 'DOWN   '} {s['url']:<28} {detail}")
        bk = report["backend"]
        print(f"[status] {'backend (local supabase)':<24} {'HEALTHY' if bk['ok'] else 'DOWN   '} {b['api_url']}")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria stack")
    ap.add_argument("action", choices=["start", "stop", "status"])
    ap.add_argument("apps", nargs="*")
    ap.add_argument("--backend", action="store_true", help="also start/stop the disposable local Supabase")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.action == "start":
        return start(a.apps, a.backend)
    if a.action == "stop":
        return stop(a.apps, a.backend)
    return status(a.apps, as_json=a.json)


if __name__ == "__main__":
    sys.exit(main())
