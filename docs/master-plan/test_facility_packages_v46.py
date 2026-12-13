"""V46-A regression tests for the facility kit and the Phase 1 / Phase 2 packages.

    python3 -m pytest -q docs/master-plan/test_facility_packages_v46.py
"""
import json, subprocess, sys
from pathlib import Path
import pytest
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(HERE))
from facility_kit import Room, Building, layout, check, experience, TOPIC_IDS


def bar(doors, depth=6.0, rooms=None):
    rooms = rooms or [[(None, [Room("A", "A", 30.0)]), (None, [Room("B", "B", 30.0)])]]
    return layout(Building("t/b", "t", depth, rooms, doors))


def test_clean_building_passes():
    rep, e = check(bar([("A", "ext:front", "accessible", "hinged", ""), ("A", "B", "standard", "hinged", "")]))
    assert e == [] and rep["ok"] and rep["W_m"] == 10.0


def test_unreachable_room_fails():
    _, e = check(bar([("A", "ext:front", "accessible", "hinged", "")]))
    assert any("unreachable ['B']" in x for x in e)


def test_door_on_wrong_facade_fails():
    _, e = check(bar([("A", "ext:right", "accessible", "hinged", ""), ("A", "B", "standard", "hinged", "")]))
    assert any("does not touch ext:right" in x for x in e)


def test_door_too_wide_for_wall_fails():
    _, e = check(bar([("A", "ext:front", "barn", "sliding", ""), ("A", "B", "standard", "hinged", "")], depth=6.0))
    assert any("door" in x and "returns" in x for x in e)


def test_no_accessible_entrance_fails():
    _, e = check(bar([("A", "ext:front", "standard", "hinged", ""), ("A", "B", "standard", "hinged", "")]))
    assert any("no accessible entrance" in x for x in e)


def test_narrow_room_fails():
    b = bar([("A", "ext:front", "accessible", "hinged", ""), ("A", "B", "standard", "hinged", "")],
            rooms=[[(None, [Room("A", "A", 30.0)]), (None, [Room("B", "B", 7.0)])]])
    _, e = check(b)
    assert any("min dimension" in x for x in e)


def test_stair_only_upper_is_not_step_free_but_lift_is():
    def two(kind):
        L0 = [(None, [Room("A", "A", 30.0)]), (4.0, [Room("S0", "Core", 24.0, kind)])]
        L1 = [(None, [Room("U", "U", 30.0)]), (4.0, [Room("S1", "Core", 24.0, kind)])]
        b = layout(Building("t/2", "t", 6.0, [L0, L1], [("A", "ext:front", "accessible", "hinged", ""), ("A", "S0", "accessible", "hinged", ""), ("U", "S1", "accessible", "hinged", "")]))
        return check(b)[0]
    assert two("stair")["upper_step_free_rooms"] == [] and "U" in two("lift")["upper_step_free_rooms"]


def test_unknown_education_topic_fails():
    b = bar([("A", "ext:front", "accessible", "hinged", ""), ("A", "B", "standard", "hinged", "")]); check(b)
    _, e = experience([b], (0, -20), [], [], [], [("astrology", "A", "x", "y")], "", ())
    assert TOPIC_IDS and any("unknown topic" in x for x in e)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("v46")
    for s in ("phase1_massing_v46.py", "phase2_designs_v46.py"):
        r = subprocess.run([sys.executable, str(HERE / s), str(out)], capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, r.stdout + r.stderr
    return json.loads((HERE / "phase1-massing-v46.json").read_text()), json.loads((HERE / "phase2-designs-v46.json").read_text()), out


def test_phase1_matches_v42_packages(built):
    p1 = built[0]; v42 = {i["id"]: i for i in json.loads((HERE / "phase1-designs-v42.json").read_text())["items"]}
    seen = set()
    for p in p1["packages"]:
        for t in p["totals"]:
            seen.add(t["package"]); assert t["ok"]
            assert abs(t["plan_enclosed_m2"] - v42[t["package"]]["enclosed_or_covered_m2"]) <= 0.03 * max(1, v42[t["package"]]["enclosed_or_covered_m2"])
            if t["threshold_recheck"]: assert t["threshold_recheck"]["ok"]
    assert seen == set(v42), "every V42 phase-1 package is taken through massing"
    assert p1["checks"]["hay_barn_separation_m"] >= 15.0 and p1["checks"]["farmworker_units"] <= 4


def test_every_building_has_normals_entrance_and_placement(built):
    for doc in built[:2]:
        for p in doc["packages"]:
            for b in p["buildings"]:
                assert b["checks"]["ok"] and b["checks"]["ground_step_free"]
                for d in b["doors"]: assert sorted(map(abs, d["normal"])) == [0, 1]
            if p.get("experience"):
                assert len(p["experience"]["entrances"]) == len(p["buildings"])
                assert all(e["topic"] in TOPIC_IDS for e in p["experience"]["education"])
                assert "NOT georeferenced" in p["placement"]["frame"]


def test_phase2_rules(built):
    p2 = built[1]; P = {p["id"].split("/")[1]: p for p in p2["packages"]}
    assert P["g-temple-process"]["buildings"] == [] and "process only" in P["g-temple-process"]["process"]["status"]
    for k in ("c-retreat", "d-healing", "e-retreat", "f-majestic", "j-partner", "l-arrival", "n-equestrian", "p-gardens", "k-energy-hub"):
        assert P[k]["cup_uses_named"], k
    assert P["c-retreat"]["capacity"]["keys_planned"] == 36
    for p in P.values():
        rc = p.get("reconciliation_with_twin")
        if rc and p["id"] != "bm-program/f-majestic": assert abs(rc["residual_m2"]) < 1.0, p["id"]
        for b in p["buildings"]: assert abs(b["twin_envelope"]["deviation"]["W"]) <= .03 and b["twin_envelope"]["deviation"]["storeys"] == 0
    assert p2["ranch_level"]["lemuria-headquarters"]["chosen"] is None


def test_no_identity_crosswalk_or_parcel_placement(built):
    txt = (HERE / "phase1-massing-v46.json").read_text() + (HERE / "phase2-designs-v46.json").read_text()
    assert "worlds-residence/" not in txt.replace("no worlds-residence/* or game identity crosswalk", "")
    assert '"geographicPlacement"' not in txt


def test_oak_items_are_gated_and_lineage_not_chosen():
    c = json.loads((HERE / "oak-conditional-improvements-v46.json").read_text())
    assert c["items"] and all(i["enabled"] is False for i in c["items"])
    L = json.loads((HERE / "oak-lineages-v46.json").read_text())
    assert "does NOT choose" in L["decision"] and not any(l.get("chosen") for l in L["lineages"])


def test_component_specs_use_existing_vocabulary():
    known = {"room", "door", "window", "furniture", "planting", "wall", "partition", "guard", "fireplace", "pool", "paving", "floor", "column", "ceiling",
             "roof", "tree", "slab", "beam", "flashing", "stair", "joinery", "terrain", "rockwork", "deck", "outdoor-kitchen"}
    for s in json.loads((HERE / "component-specs-v46.json").read_text())["specs"]:
        assert set(x.strip() for x in s["bm_component"].split("|")) <= known, s["name"]
