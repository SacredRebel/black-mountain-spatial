"""L60 checks (run after build_all_l60.py, reconcile_l60.py and decisions_l60.py):  pytest docs/master-plan/l60"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE.parent / "l59"))
import estates_l60 as ES  # noqa: E402
import engine_l60 as L  # noqa: E402
import planbuilder_l60 as PB  # noqa: E402
import drawing_engine as E  # noqa: E402
import engine_l59 as X  # noqa: E402

IDX = json.loads((HERE / "index-l60.json").read_text())
MODELS = ES.models()


def productions():
    for r in IDX["estates"]: yield r["estate"], json.loads((HERE / r["dir"] / "house" / "production-l60.json").read_text())
    for r in IDX["existing_types"]: yield r["type"], json.loads((HERE / r["production"]).read_text())


def test_counts():
    assert len(IDX["estates"]) == 9 and len(IDX["existing_types"]) == 38
    assert sum(len(r["instances"]) for r in IDX["existing_types"]) == 58


@pytest.mark.parametrize("em", MODELS, ids=[m["id"].split("/")[-1] for _, m in MODELS])
def test_estate_schedule_and_validation(em):
    e, m = em
    errs, _ = E.validate(m)
    assert not errs and not m.get("l60_door_errors")
    ids = {r["id"] for r in m["rooms"]}
    for s in e["room_schedule"]:
        parts = [r for r in m["rooms"] if r["id"] == s["id"] or (r["id"][:-1] == s["id"] and r["id"][-1] in "abc")]
        assert parts, f"V41 room {s['id']} missing"
        assert abs(sum(E.area(r["poly"]) for r in parts) / s["area_m2"] - 1) <= 0.03, s["id"]
        assert all(r["level"] == (0 if s["level"] == "ground" else 1) for r in parts), s["id"]
    assert all(r.get("schedule_m2") is None for r in m["rooms"] if r.get("l60_addition"))
    assert len(ids) == len(m["rooms"])


def test_every_room_reachable_and_stairs_ok():
    for name, p in productions():
        assert p["navigation"]["unreached_from_main_entrance"] == [], name
        for s in p["stairs"]: assert all(s["checks"].values()), (name, s["room"], s["checks"])


def test_production_is_additive_to_l59():
    keys59 = {"schema", "revision", "id", "frame", "floors", "walls", "openings", "roof_faces", "materials", "entrances", "stacked_doors"}
    for name, p in productions():
        assert keys59 <= set(p), name
        assert p["schema"] == "bm-arch-production/1" and p["extension"] == "l60"
        assert p["local_frame"]["georeferenced"] is False
        txt = json.dumps(p).lower()
        assert "lnglat" not in txt and "latitude" not in txt and "centroid_lng" not in txt, name
        assert p["identity"]["type_id"].startswith("bmt:") and p["identity"]["instances"]


def test_furniture_inside_rooms():
    for name, p in productions():
        rooms = {r["id"]: r for f in p["floors"] for r in f["rooms"]}
        for it in p["furniture_items"]:
            r = rooms[it["room"]]; x0, y0, x1, y1 = E.bbox(r["poly_m"])
            pts = [(it["bbox_m"][0], it["bbox_m"][1]), (it["bbox_m"][2], it["bbox_m"][3])] if "bbox_m" in it else it.get("poly_m") or [it["c_m"]]
            for q in pts: assert x0 - 0.05 <= q[0] <= x1 + 0.05 and y0 - 0.05 <= q[1] <= y1 + 0.05, (name, it["id"])


def test_review_keeps_placement_separate():
    rv = json.loads((HERE / "review-l60.json").read_text())
    assert len(rv["instances"]) == 67
    for i in rv["instances"]:
        assert set(i) == {"instance_id", "building", "local", "proposed_geographic_placement"}
        assert "lnglat" not in json.dumps(i["local"])
        if i["building"].startswith("bm-l60/estate/"):
            assert i["proposed_geographic_placement"]["status"] == "unassigned" and i["proposed_geographic_placement"]["slot"] is None


def test_reconciliation_and_decisions():
    rec = json.loads((HERE / "reconciliation-l60.json").read_text())
    assert rec["summary"]["concepts"] == 34 and rec["summary"]["types"] == 47 and rec["summary"]["instances"] == 67
    assert set(rec["summary"]["concepts_without_types"]) == {"oak-sanctuary", "temple-wisdom-center", "living-water"}
    assert [f["founder_name"] for f in rec["founding_estates"]][0] == "Oak Sanctuary" and len(rec["founding_estates"]) == 10
    dec = json.loads((HERE / "decisions-l60.json").read_text())
    ids = [d["id"] for d in dec["decisions"]]
    assert ids[:9] == [f"D{k}" for k in range(1, 10)] and "L59-D12" in ids and ids[-1] == "L60-D20"
    assert any(o["id"] == "D1-c1" for o in dec["decisions"][0]["options"]) and any(o["id"] == "D1-c2" for o in dec["decisions"][0]["options"])


def test_determinism():
    e, m = ES.aqua(); L.apply_solar_overhang(m)
    F = E.faces(m); a = L.production_l60(m, F, X.skylights(m, F), X.entrances(m), L.furnish_l60(m)[0], [m["id"]])
    e2, m2 = ES.aqua(); L.apply_solar_overhang(m2)
    F2 = E.faces(m2); b = L.production_l60(m2, F2, X.skylights(m2, F2), X.entrances(m2), L.furnish_l60(m2)[0], [m2["id"]])
    assert L.digest(a) == L.digest(b)


def test_negative_cases():
    P = PB.Plan("t", "t")
    with pytest.raises(ValueError): P.wing(0, (0, 0), (1, 0), (0, 1), [("A", "a", "room", 50.0)], depth=5.0, L=5.0)      # over the bay
    with pytest.raises(ValueError): P.wing(0, (0, 0), (1, 0), (0, 1), [("B", "b", "room", 10.0)], depth=5.0, L=5.0)      # short, no filler
    e, m = ES.golden(); r = next(x for x in m["rooms"] if x["id"] == "GS-KIT"); r["poly"][1][0] += 1.0
    assert any("GS-KIT" in x for x in E.validate(m)[0])
    m["doors"][0]["at"] = [999.0, 999.0]
    assert any("door not inside" in x for x in E.validate(m)[0])


def test_upstream_sources_untouched():
    out = subprocess.run(["git", "status", "--porcelain", "--", "docs/master-plan/l58", "docs/master-plan/l59", "models", "production",
                          "docs/master-plan/phase1-massing-v46.json", "docs/master-plan/phase2-designs-v46.json"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.strip() == ""
