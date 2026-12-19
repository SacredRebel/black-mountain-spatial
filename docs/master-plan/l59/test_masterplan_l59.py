"""L59 master-plan checks. Run: python3 -m pytest docs/master-plan/l59/test_masterplan_l59.py -q"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import masterplan_l59 as M  # noqa: E402

OUT, REC = M.build()
ROOT = M.ROOT


def test_all_elements_present():
    letters = [e["letter"] for e in REC["elements"]]
    assert set("ABCDEFGHIJKLMNOPQ") <= set(letters)          # the framework's A-Q
    assert letters == sorted(set(letters))
    assert "R" in letters and len(letters) == 18             # R (Conservation Sanctuary) is the 18th row of the allocation table


def test_every_concept_mapped_exactly_once():
    reg = json.loads((M.L58 / "concept-register-l58.json").read_text())["concepts"]
    ids = [c["id"] for c in reg]
    in_elements = [c["id"] for e in REC["elements"] for c in e["registered_concepts"]] + [u["id"] for u in REC["unallocated"]]
    assert sorted(in_elements) == sorted(ids) and len(ids) == 34 and len(set(in_elements)) == 34
    assert sorted(a["concept"] for a in REC["concept_assignment"]) == sorted(ids)


def test_drawn_totals_match_l58_index():
    idx = json.loads((M.L58 / "drawings" / "index.json").read_text())
    types = sum(len(p.get("types", [])) for p in idx["packages"]); bldgs = sum(t["count"] for p in idx["packages"] for t in p.get("types", []))
    s = REC["summary"]; un_t = sum(len(u["drawn_types"]) for u in REC["unallocated"]); un_b = sum(t["instances"] for u in REC["unallocated"] for t in u["drawn_types"])
    assert s["drawn_types_in_elements"] + un_t == types == 37 and s["drawn_instances_in_elements"] + un_b == bldgs == 57


def test_d7_proposals_are_proposals_and_count_30():
    for p in REC["d7_candidate_groupings"]:
        assert p["count"] == 30 and "not a decision" in p["status"]
    assert "open" in REC["decision"]


def test_distances_recompute():
    sites = {f["properties"]["letter"]: f["properties"]["anchor"] for f in json.load(open(ROOT / "sites.geojson"))["features"]}
    for c in OUT["connections"]:
        assert abs(M.hav(sites[c["from"]], sites[c["to"]]) - c["distance_m"]) < 0.11
        if "network" in c:
            assert c["network"]["length_m"] >= c["distance_m"] - 1.0          # a path is never shorter than the geodesic
            acc = c.get("network_accessible_le_8.33pct_m")
            if acc: assert acc >= c["network"]["length_m"] - 0.1


def test_no_location_without_evidence():
    for k, a in OUT["anchors"].items():
        assert "proposal" in a["evidence"]["anchor"] and a["anchor_lonlat"]
    for c in OUT["connections"]:
        assert c["evidence"] and c["from"] in OUT["anchors"] and c["to"] in OUT["anchors"]
    for u in OUT["unplaced"]:
        assert u["placement"].startswith("unplaced") and "distance_m" not in u
    for e in REC["elements"]:
        assert e["evidence"]["program.geojson"].startswith("authority=")


def test_sheet_written():
    svg = (HERE / "MP-001.svg").read_text()
    assert svg.startswith("<svg") and "MP-001" in svg and "NOT A SURVEY" in svg
