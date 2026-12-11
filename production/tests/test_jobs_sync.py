import json
import os

import pytest

from bmprod import jobs, sync
from bmprod.util import REPO_ROOT, production_home
from test_glb import make_glb


def host_production(tmp_path):
    glbfile = make_glb(tmp_path / "x.glb")
    return {"id": "bm-fixture/host-only", "model_dir": "production", "stages": [
        {"id": "check", "kind": "host", "tool": "glb.stage_validate", "params": {"files": [str(glbfile)]}},
        {"id": "again", "kind": "host", "tool": "glb.stage_validate", "after": ["check"], "params": {"files": [str(glbfile)]}}]}


NO_BLENDER = {"version": "test", "build_hash": "test", "adapter": "none", "version_tuple": [0, 0]}


def test_incremental_and_resume(home, tmp_path):
    cfg = host_production(tmp_path)
    job = jobs.Job(cfg, blender_info=NO_BLENDER)
    assert [s for _, s in job.run(log=lambda *_: None)] == ["done", "done"]
    job = jobs.Job(cfg, blender_info=NO_BLENDER)
    assert [s for _, s in job.run(log=lambda *_: None)] == ["skipped", "skipped"]
    assert [s for _, s in job.run(force=("again",), log=lambda *_: None)] == ["skipped", "done"]
    cfg["stages"][0]["params"]["tolerance_m"] = 0.5  # changed input -> downstream reruns
    job = jobs.Job(cfg, blender_info=NO_BLENDER)
    assert [s for _, s in job.run(log=lambda *_: None)] == ["done", "done"]


def test_failed_gate_stops_batch(home, tmp_path):
    cfg = host_production(tmp_path)
    cfg["stages"][0]["params"]["files"].append(str(tmp_path / "missing.glb"))
    job = jobs.Job(cfg, blender_info=NO_BLENDER)
    assert job.run(log=lambda *_: None) == [("check", "failed")]


def test_waiver_downgrades_and_records(home, tmp_path):
    cfg = host_production(tmp_path)
    cfg["stages"][0]["params"]["files"].append(str(tmp_path / "missing.glb"))
    cfg["waivers"] = [{"check": "missing-export", "object": "missing", "reason": "test", "owner": "tests"}]
    job = jobs.Job(cfg, blender_info=NO_BLENDER)
    assert [s for _, s in job.run(log=lambda *_: None)] == ["done", "done"]
    waived = [f for f in job.state["stages"]["check"]["findings"] if f["severity"] == "waived"]
    assert waived and waived[0]["waived"]["reason"] == "test"


def test_home_inside_repo_refused(monkeypatch):
    monkeypatch.setenv("BMPROD_HOME", str(REPO_ROOT / "tmp-home"))
    with pytest.raises(SystemExit):
        production_home()


def test_dependency_order_validated(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"id": "bm-fixture/x", "stages": [{"id": "a", "after": ["b"]}, {"id": "b"}]}))
    with pytest.raises(ValueError):
        jobs.load_production(str(bad))


def test_productions_parse():
    for name in ("oak-sanctuary", "fixture-pavilion"):
        cfg = jobs.load_production(name)
        assert cfg["id"].split("/")[0] in ("bm-estate", "bm-fixture")


def test_secret_scan_and_classification():
    assert sync.scan_secrets("token ghp_" + "a" * 30)
    assert not sync.scan_secrets("plain report with sha256 " + "f" * 64)
    data = {"repos": [{"repo": "o/r", "pulls": [
        {"number": 1, "url": "u", "head_ref": "b", "head_sha": "a" * 40, "base_ref": "main", "merged": False, "draft": False,
         "mergeable_state": "clean", "checks": [{"name": "ci", "status": "completed", "conclusion": "success"}], "latest_comments": []},
        {"number": 2, "url": "u", "head_ref": "c", "head_sha": "b" * 40, "base_ref": "main", "merged": False, "draft": True,
         "mergeable_state": "dirty", "checks": [{"name": "deploy", "status": "completed", "conclusion": "failure"}],
         "latest_comments": [{"created_at": "t", "url": "u", "headline": "local package", "flags": ["local-only"]}]}],
        "issues": [], "artifacts": [{"name": "e-" + "a" * 40, "bytes": 1, "expired": False, "expires_at": "2026-12-25"},
                                     {"name": "unrelated", "bytes": 1, "expired": False, "expires_at": "2026-12-25"}]}], "errors": []}
    inv = {"assets": {"x": {"asset_id": "x", "category": "render", "file": {"bytes": 1, "sha256": "c" * 64},
                            "retrieval": {"state": "local-only"}}}}
    b = sync.classify(data, inv, [])
    assert any("o/r#1" in x for x in b["owner-approval-required"])
    assert any("failing checks" in x for x in b["blocked"]) and any("merge conflicts" in x for x in b["blocked"])
    assert b["reported-unverified"] and b["local-awaiting-transfer"]
    assert len(b["ci-evidence"]) == 1 and "o/r#1" in b["ci-evidence"][0]
    assert not any("artifact" in x for x in b["verified-completed"])


def test_publish_requires_write(home, tmp_path, monkeypatch):
    monkeypatch.setattr(sync, "collect", lambda config, gh, comments_per_thread=3: {"generated_at": "t", "repos": [], "errors": []})
    with pytest.raises(SystemExit, match="read-only"):
        sync.run(publish=True, write=False)


def test_module_closure_is_precise():
    from bmprod.jobs import module_closure, TOOLKIT
    render = module_closure(TOOLKIT / "stages" / "render.py")
    walk = module_closure(TOOLKIT / "stages" / "walkthrough.py")
    assert "bmtk/render.py" in render and "bmtk/lighting.py" in render and "bmtk/cameras.py" in render
    assert "bmtk/walk.py" not in render
    assert "bmtk/walk.py" in walk and "bmprod/paths.py" in walk
