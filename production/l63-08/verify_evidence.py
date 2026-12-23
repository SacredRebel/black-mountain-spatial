"""Check public build evidence without access to private media."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).resolve().parent

def report(filename):
    return json.loads((root / "evidence" / filename).read_text())

assets = report("registry.json")["assets"]
geometry = report("validation.json")
masters = report("blend-qa.json")
assert len({a["asset_id"] for a in assets}) == len(assets) == 74
assert Counter(a["category"] for a in assets) == {
    "sacred_residence": 12, "sanctuary": 6, "community": 6, "landscape": 50,
}
assert len(masters) == 75 and "Components.blend" in masters
assert len(geometry) == 222
checked = set()
zones = {"L63-SG-01": 9, "L63-SA-01": 14}
for asset in assets:
    master = asset["master"]
    assert masters[master["path"]]["meshes"] == master["meshes"] > 0
    if "spec" in asset:
        spec = asset["spec"]
        assert sha256((root / spec["path"]).read_bytes()).hexdigest() == spec["sha256"]
        assert asset["lod1"]["triangles"] * 4 <= asset["model"]["triangles"]
    for role in ("model", "lod1", "collision"):
        output = asset[role]
        record = geometry[output["path"]]
        assert output["triangles"] == record["tris"] > 0
        assert record["numErrors"] == record["numWarnings"] == 0
        assert output["bytes"] > 0 and len(output["sha256"]) == 64
        checked.add(output["path"])
    if asset["asset_id"] in zones:
        coverage = asset["routes"]["reachable_m2"]
        assert len(coverage) == zones[asset["asset_id"]] and min(coverage.values()) > 1
assert checked == set(geometry)
print(f"{len(assets)} asset records, {len(checked)} GLB reports and 23 route zones checked.")
