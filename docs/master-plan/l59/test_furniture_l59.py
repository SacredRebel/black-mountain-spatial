"""L59 furniture checks. Run: python3 -m pytest docs/master-plan/l59/test_furniture_l59.py -q"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import furniture_l59 as F  # noqa: E402

MODELS = list(F.models())


def test_baseline_is_l58_865_items():
    assert sum(F.E.furnish(m)[1]["items"] for m in MODELS) == 865


def test_improved_layout_clear_and_reachable():
    for m in MODELS:
        furn, rep = F.furnish_l59(m)
        assert rep["door_zone_conflicts"] == 0, m["id"]
        bad = [x for x in F.audit(m, furn)["rows"] if x["verdict"] == "fail"]
        assert not bad, (m["id"], bad[:3])


def test_deterministic():
    m = next(m for m in MODELS if m["id"].endswith("c-retreat/spa"))
    assert json.dumps(F.furnish_l59(m)[0], sort_keys=True) == json.dumps(F.furnish_l59(m)[0], sort_keys=True)


def test_negative_item_across_door_approach_is_flagged():
    m = next(m for m in MODELS if m["id"].endswith("c-retreat/lodge"))
    d = next(d for d in m["doors"] if d["between"][0] == "LG-GK01")          # guest key door, normal (0, -1) at y = -1
    r = next(r for r in m["rooms"] if r["id"] == "LG-GK01")
    x, y = d["at"]; block = {"kind": "wardrobe", "bb": [x - 0.9, y - 1.0, x + 0.9, y - 0.4]}
    a = F.audit_room(m, r, [block])
    assert not a["items"][0]["ok"] and any("door approach" in s for s in a["items"][0]["reasons"])


def test_negative_unreachable_bed_side():
    m = next(m for m in MODELS if m["id"].endswith("c-retreat/lodge"))
    r = next(r for r in m["rooms"] if r["id"] == "LG-GK07")                  # accessible key: both bed sides needed
    x0, y0, x1, y1 = F.E.bbox(r["poly"])
    bed = {"kind": "bed", "bb": [x0 + 0.12, y0 + 0.12, x0 + 1.72, y0 + 2.22]}  # one long side against the wall
    assert not F.audit_room(m, r, [bed])["items"][0]["ok"]
