"""Shared helpers for the Lemuria ecosystem infrastructure (infra/).

Everything here is local: no network calls except those made by the repositories'
own commands, no credentials read or printed, nothing written into a repository
checkout except throwaway worktrees under LEMURIA_INFRA_HOME.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

INFRA = Path(__file__).resolve().parent.parent
SPATIAL_ROOT = INFRA.parent


def infra_home() -> Path:
    """Private state directory, always outside every checkout."""
    home = Path(os.environ.get("LEMURIA_INFRA_HOME", Path.home() / ".lemuria-infra")).expanduser().resolve()
    for repo in ecosystem_repo_paths().values():
        try:
            home.relative_to(repo.resolve())
        except ValueError:
            continue
        sys.exit(f"LEMURIA_INFRA_HOME={home} is inside the checkout {repo}; choose a private location outside it")
    home.mkdir(parents=True, exist_ok=True)
    return home


def tools_home() -> Path:
    return Path(os.environ.get("LEMURIA_TOOLS", Path.home() / ".lemuria-tools")).expanduser()


def load_json(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json_atomic(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def ecosystem() -> dict:
    return load_json(INFRA / "ecosystem.json")


def workspace_root() -> Path:
    """Directory holding the sibling checkouts (default: parent of this repo)."""
    return Path(os.environ.get("LEMURIA_WORKSPACE", SPATIAL_ROOT.parent)).expanduser().resolve()


def ecosystem_repo_paths() -> dict[str, Path]:
    eco = load_json(INFRA / "ecosystem.json")
    root = Path(os.environ.get("LEMURIA_WORKSPACE", SPATIAL_ROOT.parent)).expanduser().resolve()
    return {r["name"]: root / r["dir"] for r in eco["repos"]}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None, env=None, timeout=None, check=False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, timeout=timeout, check=check,
                          capture_output=True, text=True)


def first_line(cmd, cwd=None, env=None) -> str | None:
    """First line of a version command, or None when the tool is absent or fails."""
    exe = cmd[0]
    if not (os.path.isabs(exe) and os.path.exists(exe)) and not shutil.which(exe, path=(env or os.environ).get("PATH")):
        return None
    try:
        cp = run(cmd, cwd=cwd, env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (cp.stdout or cp.stderr or "").strip().splitlines()
    return out[0].strip() if out and cp.returncode == 0 else None


def git(repo: Path, *args) -> str | None:
    cp = run(["git", "-C", str(repo), *args])
    return cp.stdout.strip() if cp.returncode == 0 else None


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# Values that must never appear in receipts, logs we publish, or issue comments.
SECRET_PATTERNS = [
    re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),  # JWT
    re.compile(r"sb_(secret|publishable)_[A-Za-z0-9_-]{8,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]


def redact(text: str) -> str:
    for pat in SECRET_PATTERNS:
        text = pat.sub("[redacted]", text)
    return text


def contains_secret(text: str) -> bool:
    return any(p.search(text) for p in SECRET_PATTERNS)


# ---------------------------------------------------------------- observability (V43-C)
# One trace id per workflow, inherited by every child command through LEMURIA_TRACE_ID, written into
# receipts and into the private event log ~/.lemuria-infra/events.jsonl (one JSON object per line).
# Errors that cross a command boundary use one shape: {"code", "message", "component", "hint", "trace_id"}.
def trace_id() -> str:
    tid = os.environ.get("LEMURIA_TRACE_ID")
    if not tid or not re.fullmatch(r"[0-9a-f]{16,32}", tid):
        tid = hashlib.sha256(f"{os.getpid()}-{time.time_ns()}".encode()).hexdigest()[:16]
        os.environ["LEMURIA_TRACE_ID"] = tid
    return tid


def event(component: str, name: str, status: str, **detail) -> dict:
    """Append one structured event. status: start|ok|fail|blocked|skip. Never raises."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "trace_id": trace_id(),
           "component": component, "event": name, "status": status, **detail}
    try:
        line = json.dumps(rec, default=str)
        for pat in (r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+", r"sb_(secret|publishable)_[A-Za-z0-9_-]+",
                    r"gh[pousr]_[A-Za-z0-9]{20,}"):
            line = re.sub(pat, "[redacted]", line)
        with open(infra_home() / "events.jsonl", "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass
    return rec


class InfraError(Exception):
    """Structured, user-facing failure. code is stable (kebab-case) so other tools can match on it."""

    def __init__(self, code: str, message: str, component: str, hint: str | None = None):
        super().__init__(message)
        self.code, self.component, self.hint = code, component, hint

    def as_dict(self) -> dict:
        return {"code": self.code, "message": str(self), "component": self.component, "hint": self.hint, "trace_id": trace_id()}
