"""L63 acceptance: python3 -m pytest -q test_l63.py"""
import hashlib, json, struct, subprocess, sys, xml.dom.minidom
from pathlib import Path
import numpy as np
import pytest
HERE = Path(__file__).resolve().parent; MP = HERE.parent; ROOT = MP.parents[1]; sys.path.insert(0, str(HERE))
import concepts_l63 as CO, plan_l63 as PL, build_l63 as B
J = lambda p: json.loads(Path(p).read_text()); H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
COL = J(HERE / "collection-l63.json")
REQUIRED = ["asset_id", "name", "intended_function", "metric_dimensions", "sacred_geometry_construction", "floor_plan", "exterior_design", "interior_design", "materials",
            "landscape_relationship", "proposed_placement_status", "accessibility", "modeling_instructions_L08", "regulatory_and_engineering_review"]


def test_counts():
    assert COL["count"] == 60 == len(CO.REG)
    assert COL["by_category"] == {"sacred_residence": 12, "luxury_estate": 8, "eco_village": 8, "sanctuary": 6, "wellness": 6, "community": 6, "agriculture": 6, "landscape_pavilion": 8}
    assert len({c["aid"] for c in CO.REG}) == 60 and len({c["name"] for c in CO.REG}) == 60


@pytest.mark.parametrize("c", CO.REG, ids=lambda c: c["aid"])
def test_concept(c):
    D = PL.Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D); PD = PL.plan_data(D)
    assert not PD.get("unplaced_links"), "every link becomes a door"
    from matplotlib.path import Path as MPth
    for lvl in {r["level"] for r in D.rooms}:     # no two spaces overlap
        rs = [r for r in D.rooms if r["level"] == lvl and r["kind"] in ("room", "walled", "court", "open", "void")]
        A = np.array([p for r in rs for p in r["poly"]]); mn, mx = A.min(0), A.max(0)
        X, Y = np.meshgrid(np.arange(mn[0] + .1371, mx[0], .25), np.arange(mn[1] + .1113, mx[1], .25)); P = np.stack([X.ravel(), Y.ravel()], 1)
        cnt = sum(MPth(r["poly"]).contains_points(P).astype(int) for r in rs); assert (cnt > 1).sum() * .0625 < .5
    for d in PD["doors"]: assert d["s1"] - d["s0"] >= .915 - 1e-6
    assert D.params, "every design states its setting-out parameters"
    f = B.folder(c); spec = J(f / "spec-l63.json")
    for k in REQUIRED: assert spec.get(k), k
    assert spec["status"].startswith("CONCEPT DESIGN") and "UNPLACED" in spec["proposed_placement_status"]
    t = json.dumps(spec).lower()
    for bad in ("permit-ready", "structurally certified", " heals", " cures", "healing energy", "medicine wheel", "therapeutic benefit"):
        assert bad not in t.replace("not permit-ready", "").replace("not structurally certified", ""), bad
    g = (f / "model-l63.glb").read_bytes(); magic, ver, ln = struct.unpack("<III", g[:12]); assert magic == 0x46546C67 and ver == 2 and ln == len(g)
    jl = struct.unpack("<I", g[12:16])[0]; gl = json.loads(g[20:20 + jl]); assert gl["asset"]["extras"]["asset_id"] == c["aid"] and gl["meshes"]
    assert (f / "plan-l63.dxf").read_text().rstrip().endswith("EOF")
    for s in ("A-100.svg", "A-500.svg"): xml.dom.minidom.parse(str(f / s))
    row = next(r for r in COL["concepts"] if r["asset_id"] == c["aid"])
    assert row["spec_sha256"] == H(f / "spec-l63.json") and row["glb_sha256"] == H(f / "model-l63.glb")


def test_setting_out_examples():
    D = PL.Design("t", "t", "t"); CO.REG[0]["build"](D)
    assert abs(D.params["ring_to_core_ratio"]["value"] - 2.618) < 1e-3                       # SG-01 φ²
    sq = PL.golden_spiral(PL.Design("t", "t", "t"), 1.5, [(str(i), str(i)) for i in range(6)])
    w = max(b[2] for b in sq) - min(b[0] for b in sq); h = max(b[3] for b in sq) - min(b[1] for b in sq)
    assert abs(max(w, h) / min(w, h) - 1.625) < 1e-9                                          # 19.5 / 12
    left, lens, right = PL.vesica(PL.Design("t", "t", "t"), 8.0)
    ys = [p[1] for p in lens]; assert abs((max(ys) - min(ys)) - 8 * 3 ** .5) < 1e-6           # lens length r√3


def test_register_preserves():
    r = J(HERE / "collection-register-l63.json")
    assert r["counts"]["registered_concepts"] == 34 and r["counts"]["drawn_types"] == 47 and r["counts"]["instances"] == 67 and r["counts"]["originals"] == 17
    ids = [d["id"] for d in r["open_decisions"]]; assert ids[:9] == [f"D{k}" for k in range(1, 10)] and "L59-D12" in ids and "L61-D26" in ids
    assert all(d["chosen"] is None for d in r["new_decisions_l63"])
    for p, h in r["sources"].items(): assert H(MP / p) == h


def test_landscape():
    s = J(HERE / "landscape-l63-summary.json")
    assert abs(s["acres"]["ranch_acres"] - s["area_basis"]["county_gis_acres"]) / s["area_basis"]["county_gis_acres"] < .005
    assert sum(s["acres"]["zones"].values()) == pytest.approx(s["acres"]["ranch_acres"], abs=1.0)
    g = J(HERE / "landscape-l63.geojson"); layers = {f["properties"]["layer"] for f in g["features"]}
    assert {"landscape_zone", "habitat_corridor", "food_forest", "trail", "water_system", "community_space", "conservation_core", "cultural_care"} <= layers
    assert all(f["properties"]["authority"] == "proposal" for f in g["features"])
    xml.dom.minidom.parse(str(HERE / "MP-L63-LANDSCAPE.svg"))


def test_handoffs():
    for n in ("l08", "l02", "l10"):
        h = J(HERE / f"handoff-{n}-l63.json"); assert len(h["assets"]) == 60 and h["do_not"]
    for a in J(HERE / "handoff-l08-l63.json")["assets"]: assert H(HERE / a["glb"]) == a["glb_sha256"] and H(HERE / a["spec"]) == a["spec_sha256"]
    assert all(a["placement_status"] == "UNPLACED" for a in J(HERE / "handoff-l02-l63.json")["assets"])


# The only twin files L63 changes: the Octave Hearth House candidate-site row, its renderer and the terrain reader
# the site search and its test use (site_l63.mjs). Everything else upstream stays as it was.
L63_TWIN = {"twin/data/placements.json", "twin/index.html", "twin/terrain-heights.mjs"}


def test_earlier_work_untouched():
    o = subprocess.run(["git", "diff", "--name-only", "origin/main", "--", "docs/master-plan/l58", "docs/master-plan/l59", "docs/master-plan/l60", "models", "production", "twin"], cwd=ROOT, capture_output=True, text=True)
    u = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", "docs/master-plan/l58", "docs/master-plan/l59", "docs/master-plan/l60", "models", "production", "twin"], cwd=ROOT, capture_output=True, text=True)
    changed = set((o.stdout + u.stdout).split())
    assert changed <= L63_TWIN, changed - L63_TWIN
