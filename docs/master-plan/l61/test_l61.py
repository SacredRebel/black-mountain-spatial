"""L61 acceptance: python3 -m pytest -q test_l61.py"""
import hashlib, json, math, subprocess, sys
from pathlib import Path
import pytest
HERE = Path(__file__).resolve().parent; MP = HERE.parent; ROOT = MP.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "gardens"))
J = lambda p: json.loads(Path(p).read_text()); IDX = J(HERE / "production-index-l61.json")
import geometry_audit_l61 as A, production_l61 as P, interaction_l61 as I, landscape_l61 as L, build_gardens_l61 as BG  # noqa: E402


def test_scope_preserved():
    assert len(IDX["rows"]) == 47 and IDX["instances"] == 67
    old = J(MP / "l60" / "reconciliation-l60.json")["summary"]; assert old["concepts"] == 34 and old["instances_l59"] == 58
    assert {r["alternative"] for r in IDX["rows"]} == {None, "LG-R1"} and not any("temple" in r["type"] or "wisdom" in r["type"] or "oak" in r["type"] for r in IDX["rows"])


def test_upstream_untouched():
    # L63-06 adds one candidate-site row to the twin (placements.json, its renderer in index.html, terrain-heights.mjs).
    o = subprocess.run(["git", "diff", "--name-only", "origin/main", "--", "docs/master-plan/l58", "docs/master-plan/l59", "docs/master-plan/l60", "models", "production", "twin"], cwd=ROOT, capture_output=True, text=True)
    assert set(o.stdout.split()) <= {"twin/data/placements.json", "twin/index.html", "twin/terrain-heights.mjs"}


@pytest.mark.parametrize("r", IDX["rows"], ids=lambda r: r["type"])
def test_production(r):
    q, p = J(HERE / r["production"]), J(MP / r["source"])
    assert [(x["id"], x["area_m2"]) for x in q["rooms"]] == [(x["id"], x["area_m2"]) for x in p["rooms"]] and q["floors"] == p["floors"] and q["identity"] == p["identity"]          # rooms, plans and ids are the L60 ones
    assert {o["id"] for o in q["openings"] if o["type"] == "door"} | {o["id"] for o in q["superseded_openings"]} >= {o["id"] for o in p["openings"] if o["type"] == "door"}
    changed = {o["id"] for o in p["openings"]} - {o["id"] for o in q["openings"]}; named = " ".join(c["element"] for c in q["corrections"]); assert all(c in named for c in changed)       # nothing disappears silently
    F, _ = A.audit(P.merged(q)); e = [f for f in F if f["severity"] == "error"]; assert (not e) if "forest" not in r["type"] else {f["element"] for f in e} == {"FS-STAIR2", "FS-STAIR3"}
    for c in q["envelope_faces"] + q["wall_closures"]: assert A.newell(c["pts3"])[1] > 0 and all(math.isfinite(v) for t in c["pts3"] for v in t)
    for s in q["stairs"]: assert s["riser_m"] <= .1785 and .59 <= 2 * s["riser_m"] + s["going_m"] <= .66


def test_interaction():
    for r in IDX["rows"]:
        d = J((HERE / r["production"]).with_name("interaction-l61.json")); ac = d["accessible_circulation"]; assert not ac["not_reached"] and not ac["doors_under_0_815"], r["type"]
        w = d["worlds_interaction"]; assert w["doors"][0]["interaction"] == "enter" and all(x["spot"] for x in w["rooms"]) and all(b["min"][k] < b["max"][k] for b in w["colliders"] for k in range(3))
    w = J(HERE / "worlds-walk-l61.json"); bad = {(x["type"].split("/")[-1], n) for x in w["rows"] for n in x["unreached"] + x["stopped_short"]}
    assert w["types"] == 47 and w["front_doors_open"] == 47 and w["rooms"] - w["walked"] == len(bad) == 7 and {a for a, _ in bad} == {"forest-sanctuary", "earth-sanctuary"}


def test_gardens(tmp_path):
    recs = BG.run(out=tmp_path, quiet=True); assert len(recs) == 27
    err = [e for r in recs for e in r["checks"]["errors"]]; assert sorted(e.split(":")[1] for e in err) == ["D26", "D31"]
    for r in recs:
        s = r["id"].split("/")[-1]; assert (tmp_path / s / "production-landscape-l61.json").read_bytes() == (HERE / "drawings" / s / "production-landscape-l61.json").read_bytes()                     # deterministic
        assert r["destinations"] and r["geometry_language"] and r["planting_schedule"]; t = json.dumps(r).lower(); assert not any(x in t for x in ("heals", "cures", "vibration", "chakra", "medicine wheel"))


def test_garden_checks_catch_faults():
    b = L.estate("golden-solar-estate"); g = L.Garden("t", "t", [b], (-60, -60, 60, 60), (0, -55), "", ""); d = next(d for d in b.doors if d["level"] == 0); c = (d["at"][0] + d["n"][0] * .8, d["at"][1] + d["n"][1] * .8)
    g.seat("X", L.rect(c[0] - .5, c[1] - .5, c[0] + .5, c[1] + .5)); g.tree("T", c, "olive"); e = g.check()
    assert any("blocks a door landing" in x for x in e) and any("trunk within" in x for x in e) and any("no 0.915 m firm route" in x for x in e)


def test_identity_and_handoff():
    d = J(HERE / "identity-crosswalk-l61.json"); s = d["summary"]; assert s["worlds_residences_equal_to_an_estate"] == 0 and s["twin_structures"] == 199 and not any(x["assigned"] for x in d["twin_structures"])
    h = J(HERE / "codex-handoff-l61.json"); assert h["schema"] == "bm-arch-handoff/2" and len(h["types"]) == 47 and len(h["landscapes"]) == 27
    for t in h["types"]: assert hashlib.sha256((HERE / t["production_l61"]).read_bytes()).hexdigest() == t["sha256"] and hashlib.sha256((HERE / t["interaction"]).read_bytes()).hexdigest() == t["interaction_sha256"] and list((HERE / t["drawings"]).glob("A-11*.svg"))
    x = J(HERE / "decisions-l61.json"); assert len(x["carried_unchanged"]) >= 20 and not x["chosen"] and all(n["chosen"] is None for n in x["new"]); assert len(J(HERE / "visual-ledger-l61.json")["originals"]) == 17
