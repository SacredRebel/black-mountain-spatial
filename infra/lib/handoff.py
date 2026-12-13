"""Producer -> consumer handoff contract (Codex production -> Claude application lanes).

    infra/lemuria handoff validate HANDOFF.json [--artifacts DIR] [--manifest M] [--mappings F]
    infra/lemuria handoff consume  HANDOFF.json --artifacts DIR --app <repo> [--out RECEIPT.json]
    infra/lemuria handoff receipt  RECEIPT.json --handoff HANDOFF.json [--artifacts DIR] [--evidence DIR]

Contract shapes: infra/contracts/handoff.schema.json (lemuria-handoff/1) and
infra/contracts/receipt.schema.json (lemuria-receipt/1). Every check fails closed:
an unavailable file, a hash or size mismatch, a version or source revision that
disagrees with the bmprod manifest, a superseded (stale) record, a missing
dependency, or an identity mapping without an owner approval URL is an error,
never a warning. Nothing here fetches, uploads or simulates a file.

The asset inventory stays bmprod (production/manifests/production-assets.json).
A handoff only *points at* manifest records by asset_id; it never replaces them.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SPATIAL_ROOT, ecosystem_repo_paths, load_json, sha256_file, write_json_atomic  # noqa: E402

HANDOFF_SCHEMA = "lemuria-handoff/1"
RECEIPT_SCHEMA = "lemuria-receipt/1"
MANIFEST = SPATIAL_ROOT / "production" / "manifests" / "production-assets.json"
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
ROLES = {"lod-0", "lod-1", "lod-2", "collision", "ground", "ground-collision", "navigation", "texture", "material", "master"}
GLB_ROLES = {"lod-0", "lod-1", "lod-2", "collision", "ground", "ground-collision"}
ANCHOR_KINDS = {"spawn", "door", "interaction", "navigation", "stair", "camera"}
REVIEW = {"pending", "accepted", "rejected", "superseded"}
PURPOSES = {"internal-review": {"pending", "accepted"}, "production": {"accepted"}}
ACCEPTANCE = ["mocked", "origin-mapped", "local-authenticated", "real-device", "production"]
TEST_STATUS = {"passed", "failed", "not-run", "blocked"}
REQUIRED_TESTS = ["load", "render", "collision", "navigation", "dynamic-doors"]
# Levels that can carry an integrated acceptance. mocked and origin-mapped runs are evidence of
# tooling only and can never make a receipt "accepted" (V43-G #7661916861).
INTEGRATED = {"local-authenticated", "real-device", "production"}


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.notes: list[str] = []

    def err(self, msg):
        self.errors.append(msg)

    def ok(self):
        return not self.errors

    def as_dict(self):
        return {"ok": self.ok(), "errors": self.errors, "notes": self.notes}


def _need(obj, keys, where, rep):
    """Keys must be present; [] and {} are allowed (their contents are checked separately)."""
    for k in keys:
        if k not in obj or obj[k] is None or obj[k] == "":
            rep.err(f"{where}: missing {k}")


def _safe_rel(p: str) -> bool:
    return bool(p) and not p.startswith(("/", "\\")) and ".." not in Path(p).parts and "://" not in p


# ---------------------------------------------------------------- GLB parsing (no dependencies)
def read_glb(path: Path) -> dict:
    """Parse a binary glTF 2.0 container. Raises ValueError on any structural problem."""
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError("shorter than a GLB header")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError("not a GLB (magic)")
    if version != 2:
        raise ValueError(f"GLB container version {version}, need 2")
    if length != len(data):
        raise ValueError(f"header length {length} != file size {len(data)} (truncated or padded)")
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    if ctype != b"JSON":
        raise ValueError("first chunk is not JSON")
    gltf = json.loads(data[20:20 + clen].decode("utf-8"))
    if str(gltf.get("asset", {}).get("version")) != "2.0":
        raise ValueError("asset.version is not 2.0")
    lo, hi, tris = [math.inf] * 3, [-math.inf] * 3, 0
    acc = gltf.get("accessors", [])
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos = prim.get("attributes", {}).get("POSITION")
            if pos is None:
                continue
            a = acc[pos]
            if "min" in a and "max" in a:
                lo = [min(x, y) for x, y in zip(lo, a["min"])]
                hi = [max(x, y) for x, y in zip(hi, a["max"])]
            if prim.get("mode", 4) == 4:
                n = acc[prim["indices"]]["count"] if "indices" in prim else a["count"]
                tris += n // 3
    # Node transforms are not applied; a residence export with transformed nodes reports bounds=None
    transformed = any(any(k in n for k in ("matrix", "rotation", "scale", "translation")) for n in gltf.get("nodes", []))
    bounds = None if transformed or lo[0] == math.inf else {"min": lo, "max": hi}
    uris = [b["uri"] for b in gltf.get("buffers", []) if "uri" in b] + [i["uri"] for i in gltf.get("images", []) if "uri" in i]
    return {"meshes": len(gltf.get("meshes", [])), "materials": len(gltf.get("materials", [])),
            "textures": len(gltf.get("textures", [])), "triangles": tris, "bounds": bounds,
            "external_uris": uris, "extensions_required": gltf.get("extensionsRequired", []),
            "extensions_used": gltf.get("extensionsUsed", [])}


# ---------------------------------------------------------------- handoff
def load_manifest(path: Path) -> dict:
    m = load_json(path)
    if m.get("schema") != "bm-production-manifest/1":
        raise SystemExit(f"{path}: unexpected manifest schema {m.get('schema')!r}")
    return {a["asset_id"]: a for a in m["assets"]}


def validate_handoff(h: dict, artifacts: Path | None, manifest: dict, mappings: dict, purpose="internal-review") -> Report:
    rep = Report()
    if h.get("schema") != HANDOFF_SCHEMA:
        rep.err(f"schema must be {HANDOFF_SCHEMA}")
        return rep
    _need(h, ["identity", "version", "source", "units", "files", "anchors", "review", "compatibility", "artifact_location", "producer"], "handoff", rep)
    if not rep.ok():
        return rep
    ident, ver = h["identity"], h["version"]
    src = h["source"]
    if not (isinstance(src, dict) and src.get("repo") and SHA40.match(str(src.get("commit", "")))):
        rep.err("source: need repo and a full 40-hex commit")
    if h["units"] != {"length": "m", "up": "+Y", "forward": "+Z", "handedness": "right"}:
        rep.err("units: glTF runtime assets must declare length m, up +Y, forward +Z, right-handed")
    loc = h["artifact_location"]
    if not (isinstance(loc, dict) and loc.get("kind") in {"local-only", "private-release", "private-drive"} and loc.get("authorized_by")):
        rep.err("artifact_location: need kind (local-only|private-release|private-drive) and authorized_by (#33 comment URL)")
    elif not str(loc["authorized_by"]).startswith("https://github.com/SacredRebel/"):
        rep.err("artifact_location.authorized_by must be a SacredRebel GitHub URL")
    review = h["review"]
    if review.get("status") not in REVIEW:
        rep.err(f"review.status must be one of {sorted(REVIEW)}")
    elif review["status"] not in PURPOSES[purpose]:
        rep.err(f"review.status {review['status']!r} is not consumable for purpose {purpose!r}")
    comp = h["compatibility"]
    _need(comp, ["apps", "gltf", "max_texture_px"], "compatibility", rep)
    if not comp.get("apps") or not isinstance(comp.get("gltf"), dict):
        rep.err("compatibility: name at least one consuming app and a gltf section")

    # identity mapping: the app identity defaults to the production identity; anything else needs approval
    app_ident = h.get("app_identity", ident)
    if app_ident != ident:
        key = f"{ident} -> {app_ident}"
        appr = mappings.get(key)
        if not appr or not str(appr.get("approved_by", "")).startswith("https://github.com/SacredRebel/"):
            rep.err(f"identity mapping {key} has no owner approval URL (fail closed)")

    roles = {}
    for i, f in enumerate(h["files"]):
        where = f"files[{i}]"
        _need(f, ["role", "path", "sha256", "bytes"], where, rep)
        if f.get("role") not in ROLES:
            rep.err(f"{where}: unknown role {f.get('role')!r}")
        if not _safe_rel(str(f.get("path", ""))):
            rep.err(f"{where}: path must be relative inside the artifact directory")
        if not SHA256.match(str(f.get("sha256", ""))):
            rep.err(f"{where}: sha256 must be 64 lowercase hex")
        roles.setdefault(f.get("role"), []).append(f)
        mid = f.get("manifest_asset_id")
        if mid:
            rec = manifest.get(mid)
            if rec is None:
                rep.err(f"{where}: {mid} is not in the bmprod manifest")
            else:
                status = rec["review"]["status"] if isinstance(rec.get("review"), dict) else rec.get("review")
                if status == "superseded":
                    rep.err(f"{where}: {mid} is superseded (stale version)")
                for k_h, k_m in (("sha256", "sha256"), ("bytes", "bytes")):
                    if f.get(k_h) != rec.get(k_m):
                        rep.err(f"{where}: {k_h} disagrees with manifest {mid}")
                if rec.get("identity") != ident or rec.get("version") != ver:
                    rep.err(f"{where}: manifest {mid} is {rec.get('identity')}@{rec.get('version')}, handoff says {ident}@{ver}")
                if rec.get("source_commit") and rec["source_commit"] != src.get("commit"):
                    rep.err(f"{where}: manifest source_commit {rec['source_commit'][:12]} != handoff source {str(src.get('commit'))[:12]}")
        elif f.get("role") in GLB_ROLES:
            rep.err(f"{where}: runtime geometry must reference its bmprod manifest_asset_id")
    for need in ("lod-0", "collision"):
        if need not in roles:
            rep.err(f"files: missing required role {need}")
    if "master" in roles:
        rep.notes.append("master listed for provenance; masters are never loaded by applications")

    anchors = h["anchors"]
    ids = set()
    for i, a in enumerate(anchors):
        where = f"anchors[{i}]"
        _need(a, ["id", "kind", "position"], where, rep)
        if a.get("id") in ids:
            rep.err(f"{where}: duplicate id {a.get('id')}")
        ids.add(a.get("id"))
        if a.get("kind") not in ANCHOR_KINDS:
            rep.err(f"{where}: kind must be one of {sorted(ANCHOR_KINDS)}")
        p = a.get("position")
        if not (isinstance(p, list) and len(p) == 3 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in p)):
            rep.err(f"{where}: position must be three finite numbers (metres)")
    kinds = {a.get("kind") for a in anchors}
    for need in ("spawn", "door"):
        if need not in kinds:
            rep.err(f"anchors: need at least one {need} anchor")

    if artifacts is None:
        rep.err("artifacts: no directory given; a handoff is only valid against the actual bytes")
        return rep
    if not artifacts.is_dir():
        rep.err(f"artifacts: {artifacts} is unavailable")
        return rep
    measured = {}
    for f in h["files"]:
        p = artifacts / str(f.get("path", ""))
        if not _safe_rel(str(f.get("path", ""))):
            continue
        if not p.is_file():
            rep.err(f"{f.get('path')}: file unavailable")
            continue
        if p.stat().st_size != f.get("bytes"):
            rep.err(f"{f['path']}: size {p.stat().st_size} != declared {f.get('bytes')}")
        if sha256_file(p) != f.get("sha256"):
            rep.err(f"{f['path']}: sha256 mismatch")
            continue
        if f.get("role") in GLB_ROLES:
            try:
                g = read_glb(p)
            except (ValueError, KeyError, IndexError, json.JSONDecodeError) as e:
                rep.err(f"{f['path']}: invalid GLB: {e}")
                continue
            measured[f["path"]] = g
            for uri in g["external_uris"]:
                if uri.startswith("data:"):
                    continue
                dep = (p.parent / uri)
                declared = [d for d in h["files"] if d.get("role") in {"texture", "material"} and (artifacts / d["path"]).resolve() == dep.resolve()]
                if not declared:
                    rep.err(f"{f['path']}: dependency {uri} is not declared in files")
                elif not dep.is_file():
                    rep.err(f"{f['path']}: dependency {uri} unavailable")
            unsupported = set(g["extensions_required"]) - set(comp.get("gltf", {}).get("extensions_allowed", []))
            if unsupported:
                rep.err(f"{f['path']}: requires extensions not allowed by compatibility: {sorted(unsupported)}")
            if f.get("triangles") is not None and f["triangles"] != g["triangles"]:
                rep.err(f"{f['path']}: triangles {g['triangles']} != declared {f['triangles']}")
    # anchors must sit inside the lod-0 bounds (+ tolerance) when untransformed bounds are known
    lod0 = roles.get("lod-0", [{}])[0].get("path")
    b = measured.get(lod0, {}).get("bounds") if lod0 else None
    tol = float(h.get("anchor_tolerance_m", 2.0))
    if b:
        for a in anchors:
            p = a.get("position") or []
            if len(p) == 3 and not all(b["min"][k] - tol <= p[k] <= b["max"][k] + tol for k in range(3)):
                rep.err(f"anchor {a.get('id')}: outside lod-0 bounds by more than {tol} m")
    elif lod0 in measured:
        rep.notes.append("lod-0 has node transforms; anchor bounds check deferred to the application collision test")
    rep.notes.append(f"measured {len(measured)} GLB(s): " + ", ".join(f"{k} {v['triangles']} tris" for k, v in measured.items()))
    return rep


# ---------------------------------------------------------------- receipt
def validate_receipt(r: dict, h: dict, artifacts: Path | None, evidence: Path | None, app_repo: Path | None) -> Report:
    """Consumer receipt against its handoff. Fixes from V43-G #7661916861: the consumed set must be
    exactly the handoff's runtime files (no missing, extra or duplicate paths), consumed bytes are
    re-hashed when artifacts are given, duplicate test names are refused, an integrated level and a
    real app checkout of the named repository are required for acceptance, and the receipt must quote
    the handoff content digest so it cannot be replayed against other bytes."""
    rep = Report()
    if r.get("schema") != RECEIPT_SCHEMA:
        rep.err(f"schema must be {RECEIPT_SCHEMA}")
        return rep
    _need(r, ["consumed", "app", "acceptance_level", "import", "tests", "performance", "screenshots", "defects", "consumer"], "receipt", rep)
    if not rep.ok():
        return rep
    c = r["consumed"]
    if (c.get("identity"), c.get("version")) != (h["identity"], h["version"]):
        rep.err(f"consumed {c.get('identity')}@{c.get('version')} is not the handoff {h['identity']}@{h['version']} (stale or wrong asset)")
    import assets as _assets  # local import: assets imports this module
    digest = _assets.content_digest(h)
    if c.get("content_digest") != digest:
        rep.err("consumed.content_digest does not match the handoff (receipt not bound to these bytes)")
    want = {f["path"]: f["sha256"] for f in h["files"] if f.get("role") != "master"}
    listed = [f.get("path") for f in c.get("files", [])]
    dups = sorted({p for p in listed if listed.count(p) > 1})
    if dups:
        rep.err(f"consumed.files: duplicate paths {dups}")
    got = {f.get("path"): f.get("sha256") for f in c.get("files", [])}
    for p, s_ in got.items():
        if p not in want:
            rep.err(f"consumed file {p}: not a runtime file of the handoff")
        elif want[p] != s_:
            rep.err(f"consumed file {p}: hash does not match the handoff")
    missing = sorted(set(want) - set(got))
    if missing:
        rep.err(f"consumed.files: runtime files not consumed {missing}")
    if not got:
        rep.err("consumed.files: empty")
    if artifacts is not None:
        for p in got:
            if p in want and _safe_rel(str(p)):
                fp = artifacts / p
                if not fp.is_file():
                    rep.err(f"consumed file {p}: bytes unavailable in {artifacts}")
                elif sha256_file(fp) != want[p]:
                    rep.err(f"consumed file {p}: actual bytes do not match the handoff")
    app = r["app"]
    level = r.get("acceptance_level")
    if not (app.get("repo") and SHA40.match(str(app.get("commit", "")))):
        rep.err("app: need repo and full 40-hex commit")
    else:
        apps = (h.get("compatibility") or {}).get("apps") or []
        if str(app["repo"]).split("/")[-1] not in apps:
            rep.err(f"app {app['repo']} is not a consuming app declared by the handoff")
        if app_repo is None:
            if level in INTEGRATED or r.get("overall") == "accepted":
                rep.err("app checkout not given: an integrated or accepted receipt needs --app-repo to prove the commit")
        else:
            if subprocess.run(["git", "-C", str(app_repo), "cat-file", "-e", app["commit"] + "^{commit}"], capture_output=True).returncode:
                rep.err(f"app.commit {app['commit'][:12]} does not exist in {app_repo}")
            origin = subprocess.run(["git", "-C", str(app_repo), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
            if origin and not re.search(r"[/:]" + re.escape(str(app["repo"])) + r"(\.git)?/?$", origin):
                rep.err(f"app checkout origin {redact_url(origin)} is not {app['repo']}")
    if level not in ACCEPTANCE:
        rep.err(f"acceptance_level must be one of {ACCEPTANCE}")
    loc = h.get("artifact_location") or {}
    who = (r.get("consumer") or {}).get("login")
    if loc.get("kind") == "private-release" and level in INTEGRATED and who not in (loc.get("receivers") or []):
        rep.err(f"consumer.login {who!r} is not a named receiver of the handoff")
    imp = r["import"]
    if imp.get("status") not in {"succeeded", "failed"}:
        rep.err("import.status must be succeeded|failed")
    names = [t.get("name") for t in r["tests"]]
    tdups = sorted({n for n in names if names.count(n) > 1})
    if tdups:
        rep.err(f"tests: duplicate names {tdups} (one result per test)")
    tests = {t.get("name"): t for t in r["tests"]}
    for name in REQUIRED_TESTS:
        if name not in tests:
            rep.err(f"tests: missing {name} (record not-run or blocked explicitly)")
    for t in r["tests"]:
        if t.get("status") not in TEST_STATUS:
            rep.err(f"test {t.get('name')}: status must be one of {sorted(TEST_STATUS)}")
        if t.get("status") == "passed":
            ev = t.get("evidence") or []
            if not ev:
                rep.err(f"test {t.get('name')}: passed without evidence")
            for e in ev:
                _check_evidence(e, evidence, f"test {t.get('name')}", rep)
        if t.get("status") in {"not-run", "blocked"} and not t.get("reason"):
            rep.err(f"test {t.get('name')}: {t.get('status')} needs a reason")
    if imp.get("status") == "failed" and any(t.get("status") == "passed" for t in r["tests"] if t.get("name") in {"render", "collision", "navigation", "dynamic-doors"}):
        rep.err("import failed but downstream tests claim passed")
    for i, m in enumerate(r["performance"]):
        if not (isinstance(m.get("value"), (int, float)) and m.get("unit") and m.get("metric") and m.get("device")):
            rep.err(f"performance[{i}]: need metric, value (number), unit and device")
    shots = [s_.get("path") for s_ in r["screenshots"]]
    if len(shots) != len(set(shots)):
        rep.err("screenshots: duplicate paths")
    for i, s_ in enumerate(r["screenshots"]):
        _check_evidence(s_, evidence, f"screenshots[{i}]", rep, png=True)
    if not isinstance(r["defects"], list):
        rep.err("defects must be a list (empty when none)")
    if r.get("overall") == "accepted":
        if imp.get("status") != "succeeded" or any(tests.get(n, {}).get("status") != "passed" for n in REQUIRED_TESTS):
            rep.err("overall accepted requires a successful import and every required test passed")
        if any(d.get("severity") == "blocking" for d in r["defects"]):
            rep.err("overall accepted with a blocking defect open")
        if not r["screenshots"]:
            rep.err("overall accepted without screenshots")
        if level not in INTEGRATED:
            rep.err(f"overall accepted at acceptance_level {level!r}: mocked/origin-mapped runs cannot be integrated acceptance")
        if (h.get("review") or {}).get("status") == "pending" and level == "production":
            rep.err("production acceptance of an asset whose review is still pending")
    return rep


def redact_url(u: str) -> str:
    return re.sub(r"//[^@/]+@", "//[redacted]@", u)


def _check_evidence(e, evidence: Path | None, where, rep, png=False):
    if not (isinstance(e, dict) and _safe_rel(str(e.get("path", ""))) and SHA256.match(str(e.get("sha256", "")))):
        rep.err(f"{where}: evidence needs a relative path and sha256")
        return
    if evidence is None:
        rep.err(f"{where}: {e['path']} cannot be checked (no --evidence directory)")
        return
    p = evidence / e["path"]
    if not p.is_file():
        rep.err(f"{where}: {e['path']} unavailable")
    elif sha256_file(p) != e["sha256"]:
        rep.err(f"{where}: {e['path']} sha256 mismatch")
    elif png and p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        rep.err(f"{where}: {e['path']} is not a PNG")


# ---------------------------------------------------------------- consume (measured receipt draft)
def _content_digest(h):
    import assets
    return assets.content_digest(h)


def consume(h: dict, artifacts: Path, app: str, manifest: dict, mappings: dict) -> tuple[Report, dict | None]:
    """Run the handoff checks on real bytes and draft a receipt holding only what was measured here.

    Load/render/collision/navigation are recorded as not-run: they need the application itself
    (browser run in the app repo). The consumer fills them with evidence; the receipt validator
    refuses 'passed' without it.
    """
    rep = validate_handoff(h, artifacts, manifest, mappings)
    if not rep.ok():
        return rep, None
    repo = ecosystem_repo_paths().get(app)
    if repo is None or not (repo / ".git").exists():
        rep.err(f"app checkout {app} unavailable under the workspace")
        return rep, None
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    measured = {f["path"]: read_glb(artifacts / f["path"]) for f in h["files"] if f["role"] in GLB_ROLES}
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "consumed": {"identity": h["identity"], "version": h["version"], "content_digest": _content_digest(h),
                     "files": [{"path": f["path"], "sha256": f["sha256"]} for f in h["files"] if f["role"] != "master"]},
        "app": {"repo": f"SacredRebel/{app}", "commit": commit},
        "acceptance_level": "mocked",
        "import": {"status": "succeeded", "stage": "container", "detail": {k: {x: v[x] for x in ("triangles", "meshes", "materials")} for k, v in measured.items()}},
        "tests": [{"name": n, "status": "not-run", "reason": "requires the application run (infra/lemuria asset gate --browser); fill with evidence"} for n in REQUIRED_TESTS],
        "performance": [], "screenshots": [], "defects": [],
        "consumer": {"lane": "claude-application", "tool": "infra/lemuria handoff consume"},
        "overall": "incomplete",
    }
    return rep, receipt


ROLE_FROM_MANIFEST = [("-ground-collision", "ground-collision"), ("-collision", "collision"), ("-mobile", "lod-1"), ("-ground", "ground")]


def draft(identity: str, version: str, manifest: dict) -> dict:
    """Producer-side skeleton filled only from the bmprod manifest. Anchors, compatibility and the
    artifact location are left for the producer to state; validate refuses the draft until they are."""
    recs = [r for r in manifest.values() if r["identity"] == identity and r["version"] == version]
    if not recs:
        raise SystemExit(f"{identity}@{version} is not in the manifest")
    files = []
    for r in recs:
        if r["category"] == "geometry-export" or r["category"] == "collision-export":
            stem = Path(r["file"]).stem
            role = next((ro for suf, ro in ROLE_FROM_MANIFEST if stem.endswith(suf)), "lod-0")
        elif r["category"] == "navigation-metadata":
            role = "navigation"
        elif r["category"] == "blender-master":
            role = "master"
        else:
            continue
        files.append({"role": role, "path": r["file"], "sha256": r["sha256"], "bytes": r["bytes"], "manifest_asset_id": r["asset_id"]})
    runtime = {f["manifest_asset_id"] for f in files}
    commits = {r.get("source_commit") for r in recs if r["asset_id"] in runtime}
    reviews = {r["review"]["status"] if isinstance(r["review"], dict) else r["review"] for r in recs if r["asset_id"] in runtime}
    return {"schema": HANDOFF_SCHEMA, "identity": identity, "version": version,
            "source": {"repo": "SacredRebel/black-mountain-spatial", "commit": commits.pop() if len(commits) == 1 else None},
            "units": {"length": "m", "up": "+Y", "forward": "+Z", "handedness": "right"},
            "files": sorted(files, key=lambda f: f["role"]), "anchors": [],
            "review": {"status": reviews.pop() if len(reviews) == 1 else None},
            "compatibility": {}, "artifact_location": {}, "producer": {"lane": "codex-production"}}


def _load_mappings(path: Path | None) -> dict:
    if path is None:
        return {}
    data = load_json(path)
    return {f"{m['from']} -> {m['to']}": m for m in data.get("mappings", [])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria handoff")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("handoff", type=Path)
    v.add_argument("--artifacts", type=Path)
    v.add_argument("--manifest", type=Path, default=MANIFEST)
    v.add_argument("--mappings", type=Path)
    v.add_argument("--purpose", choices=sorted(PURPOSES), default="internal-review")
    c = sub.add_parser("consume")
    c.add_argument("handoff", type=Path)
    c.add_argument("--artifacts", type=Path, required=True)
    c.add_argument("--app", required=True, choices=["lemuria-worlds", "lemuria-life", "playground-app", "black-mountain-spatial"])
    c.add_argument("--manifest", type=Path, default=MANIFEST)
    c.add_argument("--mappings", type=Path)
    c.add_argument("--out", type=Path)
    r = sub.add_parser("receipt")
    r.add_argument("receipt", type=Path)
    r.add_argument("--handoff", type=Path, required=True)
    r.add_argument("--artifacts", type=Path)
    r.add_argument("--evidence", type=Path)
    r.add_argument("--app-repo", type=Path)
    d = sub.add_parser("draft")
    d.add_argument("asset", help="identity@version, e.g. bm-estate/living-water@v20-r1")
    d.add_argument("--manifest", type=Path, default=MANIFEST)
    a = ap.parse_args(argv)

    if a.cmd == "draft":
        ident, _, ver = a.asset.rpartition("@")
        print(json.dumps(draft(ident, ver, load_manifest(a.manifest)), indent=2))
        return 0
    if a.cmd == "receipt":
        rep = validate_receipt(load_json(a.receipt), load_json(a.handoff), a.artifacts, a.evidence, a.app_repo)
    else:
        man = load_manifest(a.manifest)
        maps = _load_mappings(a.mappings)
        h = load_json(a.handoff)
        if a.cmd == "validate":
            rep = validate_handoff(h, a.artifacts, man, maps, a.purpose)
        else:
            rep, receipt = consume(h, a.artifacts, a.app, man, maps)
            if receipt is not None and a.out:
                write_json_atomic(a.out, receipt)
                rep.notes.append(f"receipt draft written to {a.out} (load/render/collision/navigation not-run)")
    print(json.dumps(rep.as_dict(), indent=2))
    return 0 if rep.ok() else 1


if __name__ == "__main__":
    sys.exit(main())
