"""Run infra/consumer/probe.mjs (Three.js load/render in headless Chromium) for one device.

three@0.170.0 is the Spatial twin's pinned version; its build/three.module.js must match the
SHA-256 below (from the npm tarball), or the probe is blocked rather than run on another build.
Install once:  npm i --prefix "$LEMURIA_TOOLS/npm" three@0.170.0
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from common import INFRA, sha256_file, tools_home

THREE_VERSION = "0.170.0"
THREE_MODULE_SHA256 = "ce1fa418de16a19495a9f72495580e3015d7745c296d3ce0485897f902ddedfb"


def three_dir() -> Path | None:
    for cand in (os.environ.get("LEMURIA_THREE"), tools_home() / "npm" / "node_modules" / "three"):
        if cand and (Path(cand) / "build" / "three.module.js").is_file():
            return Path(cand)
    return None


def write_release(stage: Path, selections: list[dict], digest: str, identity: str, version: str, files_base="./") -> Path:
    rel = {"schema": "lemuria-asset-release/1", "identity": identity, "version": version, "content_digest": digest,
           "gate": "passed", "files_base": files_base,
           "selections": {s["device"]: {k: s[k] for k in ("path", "sha256", "bytes", "role")} for s in selections if s["status"] == "passed"}}
    (stage / "release.json").write_text(json.dumps(rel, indent=2))
    return stage / "release.json"


def probe(release_dir: Path, device: str, evdir: Path) -> dict:
    t = three_dir()
    if t is None:
        return {"status": "blocked", "reason": f"three@{THREE_VERSION} not installed (npm i --prefix $LEMURIA_TOOLS/npm three@{THREE_VERSION})"}
    if sha256_file(t / "build" / "three.module.js") != THREE_MODULE_SHA256:
        return {"status": "blocked", "reason": f"{t} is not the pinned three@{THREE_VERSION} build"}
    evdir.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "LEMURIA_THREE": str(t)}
    cp = subprocess.run(["node", str(INFRA / "consumer" / "probe.mjs"), str(release_dir), device, str(evdir)],
                        capture_output=True, text=True, env=env, timeout=600)
    j = evdir / f"{device}.json"
    if cp.returncode or not j.exists():
        return {"status": "failed", "reason": (cp.stderr or cp.stdout)[-800:]}
    out = json.loads(j.read_text())
    png = evdir / f"{device}.png"
    out["evidence"] = [{"path": f"evidence/{device}.json", "sha256": sha256_file(j)},
                       {"path": f"evidence/{device}.png", "sha256": sha256_file(png)}]
    return out
