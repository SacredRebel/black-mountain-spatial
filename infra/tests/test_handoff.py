"""Handoff/receipt contract tests.

Fixture GLBs here are tiny synthetic triangles built in-test to exercise the validator.
They are not production assets and no receipt below claims an application run.
The real-asset check is test_real_manifest_asset_*: it uses actual bmprod manifest records
and actual bytes from LEMURIA_HANDOFF_ARTIFACTS when present, and otherwise proves fail-closed.
"""
import copy
import hashlib
import json
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import handoff as H  # noqa: E402

COMMIT = "a" * 40


def glb(path: Path, size=10.0, uri=None, ext_required=()):
    pos = struct.pack("<9f", 0, 0, 0, size, size, 0, 0, size, size)  # front face toward +X+Y+Z
    g = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": len(pos)}],
         "bufferViews": [{"buffer": 0, "byteLength": len(pos)}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0], "max": [size, size, size]}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}], "nodes": [{"mesh": 0}],
         "scene": 0, "scenes": [{"nodes": [0]}]}
    if uri:
        g["images"] = [{"uri": uri}]
    if ext_required:
        g["extensionsRequired"] = list(ext_required)
    js = json.dumps(g).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(pos), b"BIN\0") + pos
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return path


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def setup(tmp_path):
    art = tmp_path / "art"
    art.mkdir()
    files = []
    manifest = {}
    for role, name in (("lod-0", "lw.glb"), ("lod-1", "lw-mobile.glb"), ("collision", "lw-collision.glb")):
        p = glb(art / name)
        mid = f"bm-estate/fixture#export/{name}@v1"
        manifest[mid] = {"asset_id": mid, "identity": "bm-estate/fixture", "version": "v1", "sha256": sha(p),
                         "bytes": p.stat().st_size, "source_commit": COMMIT, "review": "pending", "category": "collision-export" if role == "collision" else "geometry-export", "file": name}
        files.append({"role": role, "path": name, "sha256": sha(p), "bytes": p.stat().st_size, "manifest_asset_id": mid, "triangles": 1})
    h = {"schema": H.HANDOFF_SCHEMA, "identity": "bm-estate/fixture", "version": "v1",
         "source": {"repo": "SacredRebel/black-mountain-spatial", "commit": COMMIT},
         "units": {"length": "m", "up": "+Y", "forward": "+Z", "handedness": "right"},
         "files": files,
         "anchors": [{"id": "arrive", "kind": "spawn", "position": [1, 0, 1]}, {"id": "front-door", "kind": "door", "position": [5, 0, 5], "door": {"leaf": "none", "opening_id": "O-1"}}],
         "review": {"status": "pending"},
         "compatibility": {"apps": ["lemuria-worlds"], "gltf": {"extensions_allowed": []}, "max_texture_px": 2048},
         "artifact_location": {"kind": "local-only", "authorized_by": "https://github.com/SacredRebel/lemuria-life/issues/33"},
         "producer": {"lane": "codex-production"}}
    return art, h, manifest


def test_valid_handoff(tmp_path):
    art, h, man = setup(tmp_path)
    rep = H.validate_handoff(h, art, man, {})
    assert rep.ok(), rep.errors


@pytest.mark.parametrize("mutate,needle", [
    (lambda h, a: (a / "lw.glb").unlink(), "file unavailable"),
    (lambda h, a: (a / "lw.glb").write_bytes((a / "lw.glb").read_bytes()[:-4]), "size"),
    (lambda h, a: h["files"][0].update(sha256="0" * 64), "disagrees with manifest"),
    (lambda h, a: h.update(version="v0"), "handoff says"),
    (lambda h, a: h["source"].update(commit="b" * 40), "source_commit"),
    (lambda h, a: h.update(app_identity="worlds-residence/residence-01-oak-court"), "no owner approval"),
    (lambda h, a: h["anchors"].pop(1), "door"),
    (lambda h, a: h["anchors"][0].update(position=[500, 0, 0]), "outside lod-0/ground world bounds"),
    (lambda h, a: h["units"].update(up="+Z"), "units"),
    (lambda h, a: h["files"].pop(2), "collision"),
    (lambda h, a: h["review"].update(status="superseded"), "not consumable"),
    (lambda h, a: h["files"][0].update(path="../escape.glb"), "relative"),
    (lambda h, a: h["artifact_location"].update(authorized_by="https://example.com"), "authorized_by"),
])
def test_fails_closed(tmp_path, mutate, needle):
    art, h, man = setup(tmp_path)
    mutate(h, art)
    rep = H.validate_handoff(h, art, man, {})
    assert not rep.ok() and any(needle in e for e in rep.errors), rep.errors


def test_stale_manifest_record(tmp_path):
    art, h, man = setup(tmp_path)
    man[h["files"][0]["manifest_asset_id"]]["review"] = "superseded"
    assert any("superseded" in e for e in H.validate_handoff(h, art, man, {}).errors)


def test_missing_and_undeclared_dependency(tmp_path):
    art, h, man = setup(tmp_path)
    p = glb(art / "lw.glb", uri="tex/albedo.ktx2")
    h["files"][0].update(sha256=sha(p), bytes=p.stat().st_size)
    man[h["files"][0]["manifest_asset_id"]].update(sha256=sha(p), bytes=p.stat().st_size)
    assert any("not declared" in e for e in H.validate_handoff(h, art, man, {}).errors)
    (art / "tex").mkdir()
    t = art / "tex" / "albedo.ktx2"
    t.write_bytes(b"\xabKTX 20\xbb\r\n\x1a\n" + struct.pack("<IIII", 37, 1, 512, 512) + bytes(56))  # KTX2 header, 512x512
    h["files"].append({"role": "texture", "path": "tex/albedo.ktx2", "sha256": sha(t), "bytes": t.stat().st_size})
    assert H.validate_handoff(h, art, man, {}).ok()
    t.unlink()
    assert not H.validate_handoff(h, art, man, {}).ok()


def test_required_extension_must_be_allowed(tmp_path):
    art, h, man = setup(tmp_path)
    p = glb(art / "lw.glb", ext_required=["KHR_texture_basisu"])
    h["files"][0].update(sha256=sha(p), bytes=p.stat().st_size)
    man[h["files"][0]["manifest_asset_id"]].update(sha256=sha(p), bytes=p.stat().st_size)
    assert any("extensions" in e for e in H.validate_handoff(h, art, man, {}).errors)
    h["compatibility"]["gltf"]["extensions_allowed"] = ["KHR_texture_basisu"]
    assert H.validate_handoff(h, art, man, {}, caps={}).ok()
    # With the committed capability contract: lemuria-worlds registers no KTX2Loader, so KTX2 is refused there.
    assert any("not decodable by every target app" in e for e in H.validate_handoff(h, art, man, {}).errors)


def test_approved_identity_mapping(tmp_path):
    art, h, man = setup(tmp_path)
    h["app_identity"] = "worlds-residence/x"
    maps = {"bm-estate/fixture -> worlds-residence/x": {"approved_by": "https://github.com/SacredRebel/lemuria-life/issues/33#issuecomment-1"}}
    assert H.validate_handoff(h, art, man, maps).ok()


def test_no_artifacts_is_not_valid(tmp_path):
    _, h, man = setup(tmp_path)
    assert any("actual bytes" in e for e in H.validate_handoff(h, None, man, {}).errors)


def receipt(h, **over):
    import assets
    r = {"schema": H.RECEIPT_SCHEMA, "consumed": {"identity": h["identity"], "version": h["version"], "content_digest": assets.content_digest(h),
                                                 "files": [{"path": f["path"], "sha256": f["sha256"]} for f in h["files"]]},
         # mocked: an integrated level needs --app-repo (V44-C); test_receipt_commit_must_exist covers that path
         "app": {"repo": "SacredRebel/lemuria-worlds", "commit": COMMIT}, "acceptance_level": "mocked",
         "import": {"status": "succeeded"},
         "tests": [{"name": n, "status": "not-run", "reason": "fixture"} for n in H.REQUIRED_TESTS],
         "performance": [{"metric": "first-frame", "value": 812, "unit": "ms", "device": "desktop-chromium"}],
         "screenshots": [], "defects": [], "consumer": {"lane": "claude-application"}, "overall": "incomplete"}
    r.update(over)
    return r


def test_receipt_rules(tmp_path):
    _, h, _ = setup(tmp_path)
    ev = tmp_path / "ev"
    ev.mkdir()
    assert H.validate_receipt(receipt(h), h, None, ev, None).ok()
    stale = receipt(h, consumed={**receipt(h)["consumed"], "version": "v0"})
    assert any("stale" in e for e in H.validate_receipt(stale, h, None, ev, None).errors)
    r = receipt(h)
    r["tests"][0] = {"name": "load", "status": "passed"}
    assert any("without evidence" in e for e in H.validate_receipt(r, h, None, ev, None).errors)
    r["tests"][0]["evidence"] = [{"path": "load.log", "sha256": "1" * 64}]
    assert any("unavailable" in e for e in H.validate_receipt(r, h, None, ev, None).errors)
    (ev / "load.log").write_text("ok")
    r["tests"][0]["evidence"][0]["sha256"] = sha(ev / "load.log")
    assert H.validate_receipt(r, h, None, ev, None).ok()
    acc = copy.deepcopy(r)
    acc["overall"] = "accepted"
    errs = H.validate_receipt(acc, h, None, ev, None).errors
    assert any("every required test" in e for e in errs) and any("screenshots" in e for e in errs)
    bad = copy.deepcopy(r)
    bad["screenshots"] = [{"path": "load.log", "sha256": sha(ev / "load.log")}]
    assert any("not a PNG" in e for e in H.validate_receipt(bad, h, None, ev, None).errors)
    fail = copy.deepcopy(r)
    fail["import"]["status"] = "failed"
    fail["tests"][1] = {"name": "render", "status": "passed", "evidence": r["tests"][0]["evidence"]}
    assert any("import failed" in e for e in H.validate_receipt(fail, h, None, ev, None).errors)


def test_receipt_commit_must_exist(tmp_path):
    _, h, _ = setup(tmp_path)
    repo = tmp_path / "app"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x"], check=True)
    assert any("does not exist" in e for e in H.validate_receipt(receipt(h), h, None, None, repo).errors)


# ------------------------------------------------------------ real manifest asset (no simulated bytes)
REAL = "bm-estate/living-water@v20-r1"


def test_real_manifest_asset_draft_matches_manifest():
    man = H.load_manifest(H.MANIFEST)
    d = H.draft(*REAL.rsplit("@", 1), man)
    roles = {f["role"]: f for f in d["files"]}
    assert {"lod-0", "lod-1", "collision", "navigation", "master"} <= set(roles)
    assert roles["lod-0"]["sha256"] == man[roles["lod-0"]["manifest_asset_id"]]["sha256"]
    assert d["source"]["commit"] and len(d["source"]["commit"]) == 40


def test_real_manifest_asset_travels_or_fails_closed():
    """With LEMURIA_HANDOFF_ARTIFACTS (directory of the real delivery bytes) and
    LEMURIA_HANDOFF_FILE (the producer's completed handoff), the real asset must validate.
    Without them, the same handoff must be refused: nothing is simulated."""
    man = H.load_manifest(H.MANIFEST)
    hf, art = os.environ.get("LEMURIA_HANDOFF_FILE"), os.environ.get("LEMURIA_HANDOFF_ARTIFACTS")
    if hf and art:
        rep = H.validate_handoff(json.loads(Path(hf).read_text()), Path(art), man, {})
        assert rep.ok(), rep.errors
        return
    d = H.draft(*REAL.rsplit("@", 1), man)
    rep = H.validate_handoff(d, Path("/nonexistent-delivery"), man, {})
    assert not rep.ok()
    assert any("anchors" in e or "spawn" in e for e in rep.errors)
    assert any("unavailable" in e or "compatibility" in e or "artifact_location" in e for e in rep.errors)


def test_fixtures_conform_to_published_schemas(tmp_path):
    js = pytest.importorskip("jsonschema")
    root = Path(__file__).resolve().parents[1] / "contracts"
    _, h, _ = setup(tmp_path)
    js.validate(h, json.loads((root / "handoff.schema.json").read_text()))
    js.validate(receipt(h), json.loads((root / "receipt.schema.json").read_text()))
