"""Storage backends for registered production files.

local-cas      content-addressed copy under BMPROD_HOME/store. Useful for working and
               resuming, but NOT a durable shared location: records held only here are
               reported as `local-only` (not retrievable by other agents).
github-release assets on a release of a *private* GitHub repository that the owner has
               approved in BMPROD_HOME/storage.json. Upload refuses public repositories,
               and verification downloads the asset and checks its SHA-256.

No backend is enabled by default for confidential binaries. Until the owner records an
approved destination, `bmprod registry push` reports the transfer as blocked.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from .util import production_home, read_json, sha256_file, utc_now


class StorageBlocked(RuntimeError):
    pass


def cas_path(sha: str) -> Path:
    return production_home() / "store" / "sha256" / sha[:2] / sha


def put_local(path: Path, sha: str | None = None) -> dict:
    sha = sha or sha256_file(path)
    dest = cas_path(sha)
    if not dest.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".part")
        shutil.copyfile(path, tmp)
        os.replace(tmp, dest)
    return {"backend": "local-cas", "uri": f"cas:sha256:{sha}", "durable": False, "shared": False}


def verify_local(sha: str) -> dict:
    p = cas_path(sha)
    ok = p.is_file() and sha256_file(p) == sha
    return {"retrievable": ok, "checked_at": utc_now(), "detail": str(p) if ok else "missing or corrupt in local store"}


def approved_destination() -> dict | None:
    cfg = read_json(production_home() / "storage.json")
    if not cfg:
        return None
    required = {"backend", "repo", "tag", "approved_by", "approved_at"}
    missing = required - set(cfg)
    if missing:
        raise StorageBlocked(f"storage.json lacks {sorted(missing)}; an owner approval record is required")
    return cfg


def _gh(*args, input_bytes=None):
    env = dict(os.environ)
    return subprocess.run(["gh", *args], capture_output=True, input=input_bytes, env=env)


def _repo_private(repo: str) -> bool:
    out = _gh("api", f"repos/{repo}", "--jq", ".private")
    if out.returncode:
        raise StorageBlocked(f"cannot read repository {repo}: {out.stderr.decode()[-200:]}")
    return out.stdout.decode().strip() == "true"


def put_release(path: Path, sha: str, cfg: dict) -> dict:
    if cfg["backend"] != "github-release":
        raise StorageBlocked(f"unsupported backend {cfg['backend']}")
    if not _repo_private(cfg["repo"]):
        raise StorageBlocked(f"{cfg['repo']} is public; confidential production files are never uploaded there")
    name = f"{sha[:16]}--{Path(path).name}"
    view = _gh("release", "view", cfg["tag"], "-R", cfg["repo"], "--json", "assets")
    if view.returncode:
        raise StorageBlocked(f"release {cfg['tag']} not found in {cfg['repo']} (create it with owner approval)")
    assets = {a["name"]: a for a in json.loads(view.stdout).get("assets", [])}
    if name not in assets:
        with tempfile.TemporaryDirectory() as tmp:
            staged = Path(tmp) / name
            shutil.copyfile(path, staged)
            up = _gh("release", "upload", cfg["tag"], str(staged), "-R", cfg["repo"])
            if up.returncode:
                raise StorageBlocked(f"upload failed: {up.stderr.decode()[-300:]}")
    return {"backend": "github-release", "uri": f"github-release:{cfg['repo']}@{cfg['tag']}/{name}",
            "durable": True, "shared": True}


def verify_release(uri: str, sha: str) -> dict:
    spec = uri.split(":", 1)[1]
    repo_tag, name = spec.rsplit("/", 1)
    repo, tag = repo_tag.split("@", 1)
    with tempfile.TemporaryDirectory() as tmp:
        out = _gh("release", "download", tag, "-R", repo, "-p", name, "-D", tmp)
        p = Path(tmp) / name
        if out.returncode or not p.is_file():
            return {"retrievable": False, "checked_at": utc_now(), "detail": out.stderr.decode()[-200:]}
        ok = sha256_file(p) == sha
        return {"retrievable": ok, "checked_at": utc_now(), "detail": "sha256 match" if ok else "sha256 mismatch"}


def verify(location: dict, sha: str) -> dict:
    if location["backend"] == "local-cas":
        return verify_local(sha)
    if location["backend"] == "github-release":
        return verify_release(location["uri"], sha)
    if location["backend"] == "git":
        return verify_git(location["uri"], sha)
    return {"retrievable": False, "checked_at": utc_now(), "detail": f"unknown backend {location['backend']}"}


def verify_git(uri: str, sha: str) -> dict:
    """Source files committed to a repository: git:<owner/repo>@<commit>:<path>."""
    spec = uri.split(":", 1)[1]
    repo_commit, path = spec.split(":", 1)
    repo, commit = repo_commit.split("@", 1)
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            data = resp.read()
    except Exception as exc:
        return {"retrievable": False, "checked_at": utc_now(), "detail": f"{type(exc).__name__}: {exc}"}
    import hashlib
    ok = hashlib.sha256(data).hexdigest() == sha
    return {"retrievable": ok, "checked_at": utc_now(), "detail": "sha256 match" if ok else "sha256 mismatch"}
