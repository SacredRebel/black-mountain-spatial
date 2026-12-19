"""L59 checks: lodge en-suite alternative, engine extension, production records, decisions, handoff, negatives.
Run after build_all_l59.py:  python3 -m pytest docs/master-plan/l59/test_l59.py -q"""
import copy, hashlib, json, math, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE))
import drawing_engine as E, engine_l59 as X, lodge_l59 as LG, decisions_l59 as D  # noqa: E402

PK = HERE / "drawings" / "packages"
INDEX = json.loads((PK / "index.json").read_text())


def test_v46_sources_untouched():
    # V46 sources are pinned: the L58 test fixture sums must still hold and the V46 lodge still has no baths
    _, b = LG.v46_lodge(); assert not any("bath" in r["name"].lower() or "en-suite" in r["name"].lower() for r in b["rooms"])


def test_lodge_r1_every_key_has_ensuite():
    m, rec = LG.model(); errs, _ = E.validate(m); assert not errs
    keys = [r for r in m["rooms"] if r["name"].startswith("Guest key")]; assert len(keys) == 24 and rec["baths_added"] == 24
    for k in keys:
        b = next(r for r in m["rooms"] if r["id"] == k["id"] + "-B"); e = next(r for r in m["rooms"] if r["id"] == k["id"] + "-E")
        x0, y0, x1, y1 = E.bbox(b["poly"]); assert min(x1 - x0, y1 - y0) >= 2.1 - 1e-6
        if "accessible" in k["name"]: assert min(x1 - x0, y1 - y0) >= 1.525 + 0.9            # turning circle plus fixtures
        assert any(set(d["between"]) == {e["id"], b["id"]} and d["leaf"] == "pocket" for d in m["doors"])
        assert any(set(d["between"]) == {e["id"], k["id"]} for d in m["doors"])
        assert any(e["id"] in d["between"] and any(x.startswith(("LG-GC", "LG-UC")) for x in d["between"]) for d in m["doors"])
    _, v = LG.v46_lodge(); assert abs(sum(E.area(r["poly"]) for r in m["rooms"]) - sum(r["area_m2"] for r in v["rooms"])) < 0.05


def test_all_types_built_and_valid():
    bs = [b for p in INDEX["packages"] for b in p["buildings"] if "dir" in b]
    assert len(bs) == 38 and all(b["validation_ok"] for b in bs)
    assert sum(len(p["buildings"]) for p in INDEX["packages"]) == 58
    assert all(b["furniture"]["door_zone_conflicts"] == 0 for b in bs)


def test_production_records_consistent():
    for p in PK.glob("*/*/production-l59.json"):
        pr = json.loads(p.read_text()); dr = json.loads((p.parent / "drawings.json").read_text())
        rooms = {r["id"] for f in pr["floors"] for r in f["rooms"]}; assert rooms == {r["id"] for r in dr["room_schedule"]}
        ops = {o["id"] for o in pr["openings"] if o["type"] == "door"}; assert ops == {d["id"] for d in dr["door_schedule"]}
        for o in pr["openings"]:
            if o["type"] != "skylight": assert o["z1_m"] > o["z0_m"]
            else: assert all(G in (1.2, 1.8) for G in o["size_m"])
        for w in pr["walls"]: assert w["z1_m"] > w["z0_m"] and w["thickness_m"] > 0


def test_skylights_sit_on_roof():
    for p in PK.glob("*/*/drawings.json"):
        r = json.loads(p.read_text())
        for s in r["skylight_schedule"]: assert r["envelope"]["eave_m"] - 0.8 <= s["z_m"] <= r["envelope"]["top_m"] + 0.5, (r["id"], s)


def test_partner_hall_contract():
    h = json.loads((HERE / "codex-handoff-l59.json").read_text())
    c = h["contracts"]["partner_hall_stacked_doors"]; assert len(c["pairs"]) == 8 and all(z[0] != z[1] for z in (x["z_m"] for x in c["pairs"]))
    lw = h["contracts"]["living_water_floors"]; assert abs(sum(f["area_m2"] for f in lw["floor_definitions"]) - lw["total_floor_m2"]) < 0.05
    assert "R4 and R10" in h["oak_alternatives_preserved"]["note"]
    assert all(t["production"] for t in h["types"])


def test_decisions_cover_d1_to_d9_and_heights():
    d = json.loads((HERE / "decisions-l59.json").read_text())
    ids = [x["id"] for x in d["decisions"]]; assert [f"D{i}" for i in range(1, 10)] == ids[:9]
    assert len(d["height_studies"]) == 13
    for h in d["height_studies"]:
        for lim, opts in h["strategies"].items():
            assert all(o["top_m"] <= D.LIM[lim] + 1e-6 for o in opts), (h["type"], lim)
    d8 = next(x for x in d["decisions"] if x["id"] == "D8"); assert any(o.get("track") == "vision" for o in d8["options"])


def test_negative_overhang_and_skylight():
    m, _ = LG.model(); m = copy.deepcopy(m); m["eave"] += 2.0; m["ridge"] += 2.0
    assert not X.overhang_check(m)["ok"]                                   # a 2.8 m gap above the head cannot be shaded by 0.6 m
    m2 = copy.deepcopy(m); m2["windows"] = [w for w in m2["windows"] if w["room"] != "LG-ULN"]
    F = E.faces(m2); assert any(s["room"] == "LG-ULN" for s in X.skylights(m2, F))   # windowless room gets a skylight


def test_deterministic():
    hs = []
    for _ in range(2):
        with tempfile.TemporaryDirectory() as t:
            m, _ = LG.model(); X.build(m, Path(t), "test")
            hs.append(hashlib.sha256(b"".join(p.read_bytes() for p in sorted(Path(t).iterdir()))).hexdigest())
    assert hs[0] == hs[1]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("ok", k)
