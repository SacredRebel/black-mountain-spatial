"""V43-C: canonical LOD roles, world-space anchor bounds, door semantics and the shared capability contract.

Role tests use the real bmprod manifest records (production/manifests/production-assets.json). Geometry
fixtures are tiny synthetic GLBs built here to exercise the inspector; they are not production assets.
"""
import json
import os
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import capabilities as CAP  # noqa: E402
import handoff as H  # noqa: E402
from gltf_inspect import inspect_glb  # noqa: E402
from test_handoff import setup, sha  # noqa: E402

MANIFEST = H.load_manifest(H.MANIFEST)


def rec(file, category="geometry-export"):
    return {"file": file, "category": category}


# ---------------------------------------------------------------- canonical roles
@pytest.mark.parametrize("file,category,role", [
    ("majestic-studios.desktop.glb", "geometry-export", "lod-0"),
    ("majestic-studios.mobile-vr.glb", "geometry-export", "lod-1"),       # V42-B: drafted as a second lod-0
    ("majestic-studios.collision.glb", "collision-export", "collision"),  # V42-B: dot separator missed
    ("oak-lod0.glb", "geometry-export", "lod-0"),
    ("oak-lod1.glb", "geometry-export", "lod-1"),                         # V42-B: drafted as lod-0
    ("oak-collision.glb", "collision-export", "collision"),
    ("living-water-mobile.glb", "geometry-export", "lod-1"),
    ("living-water.glb", "geometry-export", "lod-0"),
    ("oak-estate-study-ground.glb", "geometry-export", "ground"),
    ("oak-estate-study-ground-collision.glb", "collision-export", "ground-collision"),
    ("x.LOD_2.glb", "geometry-export", "lod-2"),
])
def test_classify_role(file, category, role):
    assert H.classify_role(rec(file, category))[0] == role


@pytest.mark.parametrize("file,category", [
    ("oak-lod0-mobile.glb", "geometry-export"),        # two LOD claims
    ("oak-collision.glb", "geometry-export"),          # name and category disagree
    ("oak.glb", "collision-export"),                   # collision category, no collision token
    ("oak-hero.png", "geometry-render"),               # not a runtime export
])
def test_unclassifiable_is_refused(file, category):
    assert H.classify_role(rec(file, category))[0] is None


def test_every_real_manifest_runtime_record_classifies():
    runtime = [r for r in MANIFEST.values() if r["category"] in ("geometry-export", "collision-export", "navigation-metadata", "blender-master")]
    assert runtime, "manifest has runtime records"
    bad = [(r["asset_id"], H.classify_role(r)[1]) for r in runtime if H.classify_role(r)[0] is None]
    assert bad == []


@pytest.mark.parametrize("asset", ["bm-estate/majestic-studios@v20-r2", "bm-estate/living-water@v20-r1", "bm-estate/oak-sanctuary@v21c-r1"])
def test_real_draft_has_one_file_per_lod(asset):
    ident, _, ver = asset.rpartition("@")
    d = H.draft(ident, ver, MANIFEST)
    roles = [f["role"] for f in d["files"] if f["role"] != "master"]
    for r in ("lod-0", "collision"):
        assert roles.count(r) == 1, (asset, roles)
    assert roles.count("lod-1") <= 1
    if "majestic" in asset or "living-water" in asset:
        assert roles.count("lod-1") == 1


def test_role_disagreeing_with_manifest_needs_approved_override(tmp_path):
    art, h, man = setup(tmp_path)
    h["files"][1]["role"] = "lod-2"  # lw-mobile.glb is lod-1 by classification
    rep = H.validate_handoff(h, art, man, {}, caps={})
    assert any("disagrees with the manifest classification lod-1" in e for e in rep.errors)
    h["files"][1]["role_override"] = {"reason": "far LOD for the village overview", "approved_by": "https://github.com/SacredRebel/lemuria-life/issues/33#issuecomment-1"}
    assert H.validate_handoff(h, art, man, {}, caps={}).ok()


def test_duplicate_lod_is_refused(tmp_path):
    art, h, man = setup(tmp_path)
    h["files"][1]["role"] = "lod-0"
    h["files"][1]["role_override"] = {"reason": "x", "approved_by": "https://github.com/SacredRebel/x"}
    assert any("2 files claim lod-0" in e for e in H.validate_handoff(h, art, man, {}, caps={}).errors)


# ---------------------------------------------------------------- world-space, index-referenced bounds
def indexed_glb(path: Path, translation=(100.0, 0.0, 0.0), stray=(-60.0, -60.0, -60.0)):
    """Triangle 0..10 m plus one unused vertex (indices never reference it), under a translated node."""
    pos = struct.pack("<12f", 0, 0, 0, 10, 0, 0, 0, 10, 10, *stray)
    idx = struct.pack("<3H", 0, 1, 2) + b"\0\0"
    binc = pos + idx
    g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": [{"children": [1], "translation": list(translation)}, {"mesh": 0}],
         "buffers": [{"byteLength": len(binc)}],
         "bufferViews": [{"buffer": 0, "byteLength": len(pos)}, {"buffer": 0, "byteOffset": len(pos), "byteLength": 6}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": list(stray), "max": [10, 10, 10]},
                       {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}]}
    js = json.dumps(g).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(binc), b"BIN\0") + binc
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return path


def test_bounds_exclude_unused_vertices_and_apply_node_transforms(tmp_path):
    g = inspect_glb(indexed_glb(tmp_path / "a.glb"))
    assert g["accessor_bounds"]["min"] == [-60, -60, -60]
    assert g["indexed_bounds"] == {"min": [0, 0, 0], "max": [10, 10, 10]}
    assert g["world_bounds"] == {"min": [100, 0, 0], "max": [110, 10, 10]}
    assert g["triangles"] == 1


def test_anchor_checked_in_world_space(tmp_path):
    art, h, man = setup(tmp_path)
    p = indexed_glb(art / "lw.glb")
    h["files"][0].update(sha256=sha(p), bytes=p.stat().st_size)
    man[h["files"][0]["manifest_asset_id"]].update(sha256=sha(p), bytes=p.stat().st_size)
    h["anchors"] = [{"id": "arrive", "kind": "spawn", "position": [101, 0, 1]},
                    {"id": "front", "kind": "door", "position": [105, 0, 5], "door": {"leaf": "none", "opening_id": "O-1"}}]
    h["anchor_tolerance_m"] = 0.01
    rep = H.validate_handoff(h, art, man, {}, caps={})
    assert rep.ok(), rep.errors
    h["anchors"][0]["position"] = [1, 0, 1]  # inside the untransformed triangle, but not where the app places it
    assert any("outside lod-0/ground world bounds" in e for e in H.validate_handoff(h, art, man, {}, caps={}).errors)


# ---------------------------------------------------------------- door semantics
def test_open_threshold_needs_no_doors_test_but_moving_leaf_does():
    h = {"anchors": [{"kind": "door", "door": {"leaf": "none"}}]}
    assert H.DOOR_TEST not in H.required_tests(h)
    h["anchors"].append({"kind": "door", "door": {"leaf": "hinged"}})
    assert H.DOOR_TEST in H.required_tests(h)
    assert H.DOOR_TEST in H.required_tests({"anchors": [{"kind": "door"}]})  # unspecified leaf: assume it moves


def test_glb_without_default_scene_is_refused(tmp_path):
    art, h, man = setup(tmp_path)
    p = art / "lw.glb"
    data = p.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    js = json.loads(data[20:20 + n])
    js.pop("scenes"), js.pop("scene")
    j = json.dumps(js).encode()
    j += b" " * (-len(j) % 4)
    body = struct.pack("<I4s", len(j), b"JSON") + j + data[20 + n:]
    p.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    h["files"][0].update(sha256=sha(p), bytes=p.stat().st_size)
    man[h["files"][0]["manifest_asset_id"]].update(sha256=sha(p), bytes=p.stat().st_size)
    assert any("no default scene" in e for e in H.validate_handoff(h, art, man, {}, caps={}).errors)


def test_door_semantics_required_for_production(tmp_path):
    art, h, man = setup(tmp_path)
    h["review"]["status"] = "accepted"
    del h["anchors"][1]["door"]
    rep = H.validate_handoff(h, art, man, {}, purpose="production", caps={})
    assert any("door anchor without door" in e for e in rep.errors)
    h["anchors"][1]["door"] = {"leaf": "swinging"}
    assert any("door.leaf must be one of" in e for e in H.validate_handoff(h, art, man, {}, caps={}).errors)


# ---------------------------------------------------------------- capability contract
CAPS = {"schema": CAP.SCHEMA, "apps": {
    "lemuria-worlds": {"runtime_3d": {"consumes_glb": True, "extensions_decodable": ["KHR_materials_transmission", "KHR_materials_ior"]}},
    "black-mountain-spatial": {"runtime_3d": {"consumes_glb": True, "extensions_decodable": [], "max_texture_px": 0,
                                              "max_file_bytes": 32 << 20, "embedded_images": "rejected"}},
    "lemuria-life": {"runtime_3d": {"consumes_glb": False, "note": "links only"}}}}


def ext_glb(tmp_path, art, h, man, used):
    from test_handoff import glb
    p = glb(art / "lw.glb")
    data = p.read_bytes()
    js = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    js["extensionsUsed"] = used
    from test_handoff import glb as _g  # noqa: F401
    j = json.dumps(js).encode()
    j += b" " * (-len(j) % 4)
    binc = data[20 + struct.unpack_from("<I", data, 12)[0]:]
    body = struct.pack("<I4s", len(j), b"JSON") + j + binc
    p.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    h["files"][0].update(sha256=sha(p), bytes=p.stat().st_size)
    man[h["files"][0]["manifest_asset_id"]].update(sha256=sha(p), bytes=p.stat().st_size)


def test_used_extension_must_decode_in_every_target_app(tmp_path):
    art, h, man = setup(tmp_path)
    ext_glb(tmp_path, art, h, man, ["KHR_materials_transmission"])
    h["compatibility"]["apps"] = ["lemuria-worlds"]
    assert H.validate_handoff(h, art, man, {}, caps=CAPS).ok()
    h["compatibility"]["apps"] = ["lemuria-worlds", "black-mountain-spatial"]  # twin decodes no extension
    errs = H.validate_handoff(h, art, man, {}, caps=CAPS).errors
    assert any("not every target app decodes" in e for e in errs), errs


def test_non_consuming_and_unknown_apps_are_refused(tmp_path):
    art, h, man = setup(tmp_path)
    h["compatibility"]["apps"] = ["lemuria-life", "playground-app"]
    errs = H.validate_handoff(h, art, man, {}, caps=CAPS).errors
    assert any("lemuria-life does not load runtime GLBs" in e for e in errs)
    assert any("playground-app has no capability record" in e for e in errs)


def test_allowed_extensions_bounded_by_capabilities(tmp_path):
    art, h, man = setup(tmp_path)
    h["compatibility"].update(apps=["black-mountain-spatial"], gltf={"extensions_allowed": ["KHR_draco_mesh_compression"]})
    assert any("not decodable by every target app" in e for e in H.validate_handoff(h, art, man, {}, caps=CAPS).errors)


def test_committed_contract_matches_the_checkouts():
    """Drift check against the real four checkouts (skipped when they are not side by side)."""
    repos = CAP.ecosystem_repo_paths()
    if not all((p / ".git").exists() for p in repos.values()) or not (repos["playground-app"] / "node_modules").exists():
        pytest.skip("four checkouts with node_modules not present")
    want = CAP.load_contract()
    got = CAP.derive()
    for app in want["apps"]:
        assert CAP._strip(want["apps"][app]) == CAP._strip(got["apps"][app]), app
