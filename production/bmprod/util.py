"""Small, dependency-free helpers shared by every production command."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PRODUCTION_ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(value) -> str:
    return sha256_bytes(canonical_json(value).encode())


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic_write_text(path: Path, text: str) -> None:
    """Write through a temporary file so an interrupted job never leaves half a state file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_json(path: Path, value) -> None:
    atomic_write_text(path, json.dumps(value, indent=2, sort_keys=False) + "\n")


def read_json(path: Path, default=None):
    path = Path(path)
    if not path.is_file():
        return default
    return json.loads(path.read_text())


def git_info(path: Path = REPO_ROOT) -> dict:
    """Exact source revision of the repository that holds `path`."""
    def run(*args):
        try:
            return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
    remote = run("config", "--get", "remote.origin.url") or ""
    # Never record credentials that may be embedded in a remote URL.
    if "@" in remote and "://" in remote:
        scheme, rest = remote.split("://", 1)
        remote = scheme + "://" + rest.split("@", 1)[1]
    status = run("status", "--porcelain")
    return {
        "repository": remote or None,
        "commit": run("rev-parse", "HEAD"),
        "branch": run("rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": bool(status),
    }


def inside(child: Path, parent: Path) -> bool:
    try:
        Path(child).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def production_home() -> Path:
    """Where runs, inventories and the local content store live: never inside the public repo."""
    home = Path(os.environ.get("BMPROD_HOME", Path.home() / ".cache" / "bm-production")).expanduser()
    if inside(home, REPO_ROOT):
        raise SystemExit(f"BMPROD_HOME {home} is inside the public repository {REPO_ROOT}; choose a private location")
    return home
