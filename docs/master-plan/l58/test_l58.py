"""L58 checks: geometry constructions, drawing-model fidelity to V46, determinism, negative cases.
Run: python3 -m pytest docs/master-plan/l58/test_l58.py -q   (or python3 docs/master-plan/l58/test_l58.py)"""
import copy, hashlib, json, math, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[2] / "models" / "lemuria-language"))
import lemuria_geometry as G, drawing_engine as E, prototypes_l58 as PR  # noqa: E402

V46 = [json.loads((HERE.parent / f).read_text())["packages"] for f in ("phase1-massing-v46.json", "phase2-designs-v46.json")]
BUILDINGS = [(p["id"], b) for ps in V46 for p in ps for b in p.get("buildings", [])]


def test_constructions():
    v = G.vesica((0, 0), 2.0); assert abs(v["lens_height_m"] / v["lens_width_m"] - 3 ** 0.5) < 1e-3
    assert len(G.seed_of_life((0, 0), 1)["centres"]) == 7 and len(G.flower_of_life((0, 0), 1, 2)["centres"]) == 19
    assert len(G.hex_cells((0, 0), 3.0, 1)) == 7
    o = G.octagon_from_square((0, 0), 10); assert abs(o["side_m"] - 10 / (1 + 2 ** 0.5)) < 1e-3
    gr = G.golden_rectangle((0, 0), 1.0); assert abs(gr["W"] / gr["D"] - G.PHI) < 1e-4
    assert G.fib_dims()[:5] == [0.6, 1.2, 1.8, 3.0, 4.8]
    a = G.noon_altitudes(34.45); assert abs(a["summer_solstice"] - 78.99) < 0.01 and abs(a["winter_solstice"] - 32.11) < 0.01
    so = G.south_overhang(1.5); assert 0 < so["overhang_depth_m"] < 1.0 and so["winter_noon_sunlit_fraction"] > 0.9


def test_model_preserves_v46():
    for pid, b in BUILDINGS:
        m = E.from_facility(b, pid)
        assert [r["id"] for r in m["rooms"]] == [r["id"] for r in b["rooms"]]
        assert [d["source_id"] for d in m["doors"]] == [d["id"] for d in b["doors"]]
        for r, s in zip(m["rooms"], b["rooms"]): assert abs(E.area(r["poly"]) - s["plan_area_m2"]) < 0.01
        errs, _ = E.validate(m); assert not errs, (b["id"], errs)


def test_prototypes_valid():
    for p in PR.packages():
        m = p["buildings"][0]["l58_model"]; errs, _ = E.validate(m); assert not errs, (m["id"], errs)
        for r in m["rooms"]: assert min(E.bbox(r["poly"])[2] - E.bbox(r["poly"])[0], E.bbox(r["poly"])[3] - E.bbox(r["poly"])[1]) >= 1.525
    ch = PR.council_house()[0]; assert ch["geometry"]["exit_separation_m"] >= ch["geometry"]["max_diagonal_m"] / 2


def test_negative_door_off_wall():
    m = copy.deepcopy(PR.council_house()[0]); m["doors"][0]["at"] = [0.0, 0.0]
    assert E.validate(m)[0]
    pid, b = BUILDINGS[0]; m = E.from_facility(b, pid); m["rooms"][0]["schedule_m2"] *= 1.2
    assert E.validate(m)[0]


def test_furniture_keeps_door_zones_clear():
    for pid, b in BUILDINGS:
        _, rep = E.furnish(E.from_facility(b, pid)); assert rep["door_zone_conflicts"] == 0, b["id"]


def test_partner_hall_stacked_doors_have_z():
    pid, b = next((p, b) for p, b in BUILDINGS if b["id"].endswith("j-partner/hall"))
    st = E.stacked_doors(E.from_facility(b, pid)); assert len(st) == 8 and all(z[0] != z[1] for z in (s["z_m"] for s in st))


def test_deterministic():
    hs = []
    for _ in range(2):
        with tempfile.TemporaryDirectory() as t:
            pid, b = BUILDINGS[5]; E.build(E.from_facility(b, pid), Path(t), "test")
            hs.append(hashlib.sha256(b"".join(p.read_bytes() for p in sorted(Path(t).iterdir()))).hexdigest())
    assert hs[0] == hs[1]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("ok", k)
