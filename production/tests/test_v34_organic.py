"""V35-B: organic Oak generation support (pinned sources, build plan, PBR conversion,
blocked-stage resumability, generation-aware registry, coordination analysis). No Blender."""
import json
import struct
import subprocess
from pathlib import Path

import numpy as np
import pytest

from bmprod import blender, jobs, organic, pbr, registry, sources, sync

MATS = """0 1 0.66 0.55 0.42 0.82 0 0 0 0 1 1 0  # Coursed warm limestone masonry
1 0 0.93 0.97 0.96 0 0 0 0 0 1 0 0  # Low-iron architectural glass
2 0 1 1 1 0 0 0 0 0 1 1 0  # Natural swimming pond water
3 0 0 0 0 0.6 0 30 19 9 1 0 0  # Warm pendant source
4 13 0.62 0.45 0.26 0.8 0 0 0 0 1 0 2  # Handwoven rattan shade
4 0 0.1 0.15 0.055 0.7 0 0 0 0 1 0 1  # Coast live oak foliage
0 0 0.2 0.13 0.07 0.35 0.85 0 0 0 1 0 0  # Dark bronze
"""


def test_material_conversion_is_explicit():
    specs = pbr.convert_all(MATS)
    by = {s["name"]: s for s in specs}
    stone = by["V34 | Coursed warm limestone masonry"]
    assert stone["model"] == "principled" and stone["pattern"] == "brick" and stone["approximations"]
    glass = by["V34 | Low-iron architectural glass"]
    assert glass["model"] == "thin-glass" and glass["ior"] == 1.52
    water = by["V34 | Natural swimming pond water"]
    # Cycles absorption sigma = density * (1 - colour) must equal pt.c's (1.7, .55, .55)/m
    sig = [water["volume_absorption"]["density"] * (1 - c) for c in water["volume_absorption"]["color"]]
    assert np.allclose(sig, pbr.WATER_SIGMA_A, atol=1e-3)
    lamp = by["V34 | Warm pendant source"]
    assert lamp["model"] == "emissive" and lamp["emission_strength"] == 30 and max(lamp["emission_color"]) == 1
    assert by["V34 | Handwoven rattan shade"]["alpha"]["mode"] == "lattice"
    assert by["V34 | Coast live oak foliage"]["alpha"]["mode"] == "leaf-voronoi"
    assert by["V34 | Dark bronze"]["metallic"] == 1.0
    assert all(s["source"]["row"] and s["source"]["obj_material"].startswith("m0") for s in specs)
    with pytest.raises(ValueError):
        pbr.parse_mats("0 1 2  # short row")


def test_collections_keep_components():
    assert pbr.collections_for("Ground enclosed floor (measured)") == ["Enclosed floors", "Architecture"]
    assert pbr.collections_for("Landscape | pond water") == ["Landscape", "Water"]
    assert pbr.collections_for("Great room | furniture") == ["Interiors"]
    assert pbr.collections_for("Wing roofs | flowing shell") == ["Architecture"]
    assert pbr.component("Great room | vaulted cedar ceiling") == "Great room"
    assert pbr.display_name("Great_room_|_curved_glazing") == "Great room | curved glazing"


def _scene(tmp: Path):
    """Two components: a 2x2 m upward floor (2 tris) and a vertical wall (2 tris)."""
    P = np.array([[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0], [0, 0, 0], [2, 0, 0], [2, 0, 3], [0, 0, 3]], np.float32)
    N = np.zeros_like(P)
    UV = np.zeros((8, 2), np.float32)
    T = np.array([[0, 1, 2, 0], [0, 2, 3, 0], [4, 5, 6, 6], [4, 6, 7, 6]], np.int32)
    tmp.mkdir(parents=True, exist_ok=True)
    with open(tmp / "scene.bin", "wb") as f:
        f.write(struct.pack("4i", organic.SCENE_MAGIC, len(P), len(T), 7))
        for a in (P, N, UV, T):
            f.write(a.tobytes())
    (tmp / "mats.txt").write_text(MATS)
    names = [r["name"] for r in pbr.parse_mats(MATS)]
    mtl = lambda i: "m%02d_%s" % (i, names[i].replace(" ", "_").replace("|", ""))
    (tmp / "oak_v34.obj").write_text(
        "mtllib oak_v34.mtl\n" + "".join("v %g %g %g\n" % tuple(p) for p in P) +
        f"o Ground_enclosed_floor_(measured)\nusemtl {mtl(0)}\nf 1/1 2/2 3/3\nf 1/1 3/3 4/4\n"
        f"o Great_room_|_gallery_walls\nusemtl {mtl(6)}\nf 5/5 6/6 7/7\nf 5/5 7/7 8/8\n")
    (tmp / "program.json").write_text(json.dumps({"enclosed_area_m2": {"total": 4.0}, "axes": "Z up"}))


def test_build_plan_from_generated_scene(tmp_path):
    model, src, out = tmp_path / "model", tmp_path / "src", tmp_path / "out"
    _scene(model)
    (src / "views").mkdir(parents=True)
    (src / "views" / "hero.txt").write_text("pos 0 -10 1.5\ntarget 0 0 4\nfov 58\nsize 1920 1080\nsun 312 12\nsunI 4.2\n")
    out.mkdir()
    res = organic.stage_plan({"model": str(model), "src": str(src), "out": str(out), "views": {"V34 | Hero": "views/hero.txt"},
                              "identity": "bm-estate/x", "generation": "v34-organic", "provenance": {"commit": "abc"}})
    assert res["passed"], res["findings"]
    plan = json.loads((out / "blender-plan.json").read_text())
    floor = plan["components"][0]
    assert floor["name"] == "Ground enclosed floor (measured)" and floor["upward_area_m2"] == 4.0
    assert plan["program"]["upward_slab_area_m2_numpy"] == 4.0
    assert plan["components"][1]["materials"] == ["V34 | Dark bronze"]
    cam = plan["cameras"][0]
    assert cam["two_point"] and cam["rotation_euler"][0] == pytest.approx(np.pi / 2) and cam["rotation_euler"][2] == pytest.approx(0)
    assert cam["shift_y"] > 0 and cam["sensor_fit"] == "VERTICAL"
    sd = cam["sun"]["direction_to_sun"]
    assert sd[2] > 0 and sd[0] < 0  # azimuth 312: north-west, above horizon
    # wrong area in program -> blocking finding
    (model / "program.json").write_text(json.dumps({"enclosed_area_m2": {"total": 9.0}}))
    assert not organic.stage_plan({"model": str(model), "src": str(src), "out": str(out), "views": {}})["passed"]


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def test_pinned_sources_are_exact(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "commit.gpgsign", "false")
    (repo / "m" / "v34").mkdir(parents=True)
    (repo / "m" / "v34" / "gen.py").write_text("print(1)\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "one")
    first = _git(repo, "rev-parse", "HEAD")
    (repo / "m" / "v34" / "gen.py").write_text("print(2)\n")
    _git(repo, "commit", "-qam", "two")
    _git(repo, "branch", "-M", "arch")
    monkeypatch.setattr(sources, "REPO_ROOT", repo)
    out = tmp_path / "out"
    recs = sources.materialize(first, ["m/v34"], out, repo=repo, strip="m/v34/")
    assert (out / "gen.py").read_text() == "print(1)\n" and recs[0]["git_blob"]
    assert sources.changed_since(first, _git(repo, "rev-parse", "HEAD"), ["m/v34"], repo=repo) == ["m/v34/gen.py"]
    with pytest.raises(sources.SourceUnavailable, match="fetch"):
        sources.resolve_commit("0" * 40, "arch", repo=repo)


def test_missing_blender_blocks_without_failing(home, tmp_path, monkeypatch):
    from test_glb import make_glb
    glbfile = make_glb(tmp_path / "x.glb")
    cfg = {"id": "bm-fixture/blocked", "model_dir": "production", "stages": [
        {"id": "host-a", "kind": "host", "tool": "glb.stage_validate", "params": {"files": [str(glbfile)]}},
        {"id": "blend", "kind": "toolkit", "tool": "inspect_master", "after": ["host-a"]},
        {"id": "after-blend", "kind": "host", "tool": "glb.stage_validate", "after": ["blend"], "params": {"files": [str(glbfile)]}},
        {"id": "host-b", "kind": "host", "tool": "glb.stage_validate", "after": ["host-a"], "params": {"files": [str(glbfile)]}}]}

    def nope():
        raise blender.BlenderUnavailable("no bpy")
    monkeypatch.setattr(blender, "detect", nope)
    job = jobs.Job(cfg)
    got = dict(job.run(log=lambda *_: None))
    assert got == {"host-a": "done", "blend": "blocked", "after-blend": "blocked-upstream", "host-b": "done"}
    assert job.state["stages"]["blend"]["resumable"] is True
    # rerun: finished host stages are reused, blocked ones are still reported, nothing fails
    got = dict(jobs.Job(cfg).run(log=lambda *_: None))
    assert got["host-a"] == "skipped" and got["host-b"] == "skipped" and got["blend"] == "blocked"
    assert {r["stage"]: r["status"] for r in jobs.Job(cfg).status()}["after-blend"] == "blocked-upstream"


def test_interrupt_is_recorded_and_resumed(home, tmp_path, monkeypatch):
    from test_glb import make_glb
    glbfile = make_glb(tmp_path / "x.glb")
    cfg = {"id": "bm-fixture/interrupt", "model_dir": "production", "stages": [
        {"id": "a", "kind": "host", "tool": "glb.stage_validate", "keep_outputs": True, "params": {"files": [str(glbfile)]}}]}
    from bmprod import glb
    real = glb.stage_validate
    calls = {"n": 0}

    def flaky(params):
        calls["n"] += 1
        if calls["n"] == 1:
            (Path(params["out"]) / "partial.txt").write_text("kept")
            raise KeyboardInterrupt
        return real(params)
    monkeypatch.setattr(glb, "stage_validate", flaky)
    job = jobs.Job(cfg, blender_info={"version": "t", "build_hash": "t", "adapter": "none"})
    with pytest.raises(KeyboardInterrupt):
        job.run(log=lambda *_: None)
    assert job.state["stages"]["a"]["status"] == "interrupted"
    lines = []
    assert jobs.Job(cfg).run(log=lines.append) == [("a", "done")]
    assert any("resuming interrupted work" in l for l in lines)
    assert (jobs.Job(cfg).stage_dir("a") / "partial.txt").is_file()  # partial work was not discarded


def test_generations_do_not_stale_each_other(home, tmp_path):
    inv = registry.load()
    registry.define_identity(inv, "bm-estate/oak", "Oak")
    files = {}
    for name in ("v21c.blend", "v34.blend", "v21c.png", "v34.png"):
        files[name] = tmp_path / name
        files[name].write_bytes(name.encode())
    m21 = registry.register(inv, identity="bm-estate/oak", role="master/v21c", version="v21c-r1", category="blender-master",
                            path=files["v21c.blend"], responsible_agent="t")
    registry.register(inv, identity="bm-estate/oak", role="render/a", version="v21c-r1", category="geometry-render",
                      path=files["v21c.png"], responsible_agent="t", provenance={"master_sha256": m21["file"]["sha256"]})
    m34 = registry.register(inv, identity="bm-estate/oak", role="master/v34", version="v34-organic-r1", category="blender-master",
                            path=files["v34.blend"], responsible_agent="t")
    registry.register(inv, identity="bm-estate/oak", role="render/b", version="v34-organic-r1", category="geometry-render",
                      path=files["v34.png"], responsible_agent="t", provenance={"master_sha256": "f" * 64})
    assert m34["generation"] == "v34-organic" and m21["generation"] == "v21c"
    stale = registry.stale(inv)
    assert [s["asset_id"] for s in stale] == ["bm-estate/oak#render/b@v34-organic-r1"]  # only the mismatched v34 render


def test_handoff_tables_and_reported_records(home, tmp_path):
    body = """| Category | Role | Bytes | SHA-256 |
|---|---|---:|---|
| blender-master | `master/v18` | 288,298 | `bd0e06224c8ce3d8` |
| 01_exterior_hero.png | 2077211 | `9b9673f6a1f8d3c3d498f02021a7ce3311cd9d44478d7d436ee92289138c320d` |
| scene.bin (generated, 1,156,141 tris) | 52211104 | `1880f021a250e2a680fcb7a273f48420ec6ce03fb2187b0a967c29bfde3f81b9` |
| not | a | row |"""
    rows = registry.parse_handoff_tables(body)
    assert [r["name"] for r in rows] == ["master/v18", "01_exterior_hero.png", "scene.bin (generated, 1,156,141 tris)"]
    assert rows[0]["bytes"] == 288298 and rows[0]["category"] == "blender-master"
    inv = registry.load()
    registry.define_identity(inv, "bm-estate/oak", "Oak")
    f = tmp_path / "scene.bin"
    f.write_bytes(b"x")
    rec = registry.register(inv, identity="bm-estate/oak", role="v34/scene", version="v34-organic-r1", category="generated-geometry",
                            path=f, responsible_agent="t")
    rows[2]["sha256"] = rec["file"]["sha256"]
    registry.import_reported(inv, rows=rows, identity="bm-estate/oak", version="v34-organic-r1", agent="t",
                             evidence_url="https://x", reported_by="arch")
    states = {r["name"]: r["retrieval"]["state"] for r in inv["reported"].values()}
    assert states["master/v18"] == "unretrievable-here" and states["scene.bin (generated, 1,156,141 tris)"] == "reproduced-here"
    summary, md = registry.report(inv)
    assert summary["reported_elsewhere"] == {"reproduced-here": 1, "unretrievable-here": 2} and "Reported by other sessions" in md


class FakeGH:
    def __init__(self, heads, compares):
        self.heads, self.compares, self.calls = heads, compares, 0

    def get(self, path):
        self.calls += 1
        if "/branches/" in path:
            return {"commit": {"sha": self.heads[path.rsplit("/branches/", 1)[1]]}}
        if "/compare/" in path:
            key = path.rsplit("/compare/", 1)[1]
            return self.compares[key]
        raise AssertionError(path)


def test_analysis_overlaps_stale_pins_and_inaccessible(monkeypatch):
    f = lambda *names: {"ahead_by": len(names), "behind_by": 0, "status": "ahead", "files": [{"filename": n} for n in names]}
    gh = FakeGH({"arch": "a" * 40, "engine": "e" * 40},
                {"base...%s" % ("a" * 40): f("models/v34/gen.py", "shared.txt"),
                 "base...%s" % ("e" * 40): f("production/x.py", "shared.txt"),
                 "pinned...%s" % ("a" * 40): f("models/v34/gen.py")})
    config = {"branches": [{"repo": "o/r", "branch": "arch", "base": "base", "lane": "ARCH", "lane_id": "arch"},
                           {"repo": "o/r", "branch": "engine", "base": "base", "lane": "B", "lane_id": "b"}],
              "assignments": [{"agent": "ARCH", "lane_id": "arch", "paths": ["o/r:models/*"]},
                              {"agent": "B", "lane_id": "b", "paths": ["o/r:production/*", "o/r:models/*"]},
                              {"agent": "Codex", "paths": [], "status": "unconfirmed: no readback"}]}
    monkeypatch.setattr(sync, "_pins", lambda: [{"production": "p", "file": "f", "stage": "s", "repository": "o/r", "branch": "arch",
                                                 "commit": "pinned", "paths": ["models/v34"], "owner": "ARCH"}])
    inv = {"assets": {}, "reported": {"k": {"identity": "bm-estate/oak", "version": "v21c-r1", "name": "master/v18", "bytes": 1,
                                            "sha256": "bd0e06224c8ce3d8", "evidence_url": "u", "retrieval": {"state": "unretrievable-here"}}}}
    an = sync.analyze(config, gh, inv, {"repos": [{"repo": "o/r", "artifacts": [{"name": "ev", "expired": False, "expires_at": "2026-12-25",
                                                                                 "head_sha": "x"}]}]})
    claimed = next(o for o in an["overlaps"] if o["kind"] == "file-claimed-by-two-assignments")
    assert claimed["files"] == ["o/r:models/v34/gen.py"] and claimed["agents"] == ["ARCH", "B"]
    kinds = [o["kind"] for o in an["overlaps"]]
    assert "same-files-on-two-branches" in kinds and "file-claimed-by-two-assignments" in kinds and "unverifiable-assignment" in kinds
    assert any(x["file"] == "o/r:shared.txt" for x in an["out_of_lane"])
    assert an["stale"][0]["kind"] == "pinned-source-behind-branch" and an["stale"][0]["changed_in_pinned_paths"] == ["models/v34/gen.py"]
    assert {x["kind"] for x in an["inaccessible"]} == {"reported-not-retrievable", "expiring-ci-artifact"}
    md = sync.render_analysis(an)
    assert "Overlapping agent assignments" in md and "STALE" in md and "Exact dependencies" in md


def test_v34_organic_production_parses_and_keeps_v21c():
    cfg = jobs.load_production("oak-sanctuary-v34-organic")
    old = jobs.load_production("oak-sanctuary")
    assert cfg["id"] != old["id"] and jobs.slug(cfg["id"]) != jobs.slug(old["id"])  # separate run directories
    reg = [s for s in cfg["stages"] if s["tool"] == "registry.register_run"]
    assert all(s["params"]["version"] == "v34-organic-r1" and s["params"]["name"] == "Oak Sanctuary Estate" for s in reg)
    pins = [s["params"]["commit"] for s in cfg["stages"] if s["tool"] == "sources.stage_pinned"]
    assert all(len(c) == 40 for c in pins)
