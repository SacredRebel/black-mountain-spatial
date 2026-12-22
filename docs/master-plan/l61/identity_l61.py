"""L61 identity crosswalk: what is, and is not, the same building. -> identity-crosswalk-l61.json

Four kinds of record exist: L06 drawing types (47) and instances (67), Codex / L08 master productions, Worlds game
residences (10 + 3 village), and the 199 twin structures owned by L02. They are linked only by evidence:
  same-id           both sides carry the same stable id
  documented-link   an owner's file states the link (Worlds twin-transition.ts)
  placeholder-kind  the twin record is a massing placeholder of the same kind; which building it becomes is NOT decided
  distinct          measured facts show two different buildings
Nothing here assigns a building to a structure, a lot or a coordinate.
"""
from __future__ import annotations
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent; MP = HERE.parent; ROOT = MP.parents[1]
J = lambda p: json.loads(Path(p).read_text())
# twin type -> drawing types of the same kind. Kind only: never an assignment.
KIND = {"estate_home": ["bm-l60/estate/*", "Oak Sanctuary (D1 open)"], "cluster_home": [], "pod_home": ["b-pods/pod"], "cabin": ["c-retreat/cabin*", "e-retreat/cabin*"], "farmworker": ["i-farmworker-homes/home*"], "stage": ["f-majestic/stage-b (+ preserved Stage A study)"], "studio_support": ["f-majestic/support"], "greenhouse": ["h-market-farm/gh*", "p-gardens/gh*"],
        "partner_hall": ["j-partner/hall"], "chalet": ["m-chalets/chalet"], "barn": ["h-market-farm/barn", "n-private-stable/hay-barn"], "research": ["q-research/shed"], "farm_stand": ["l-farm-stand/stand"], "stable": ["n-private-stable/stable"], "lodge": ["c-retreat/lodge (V46 or LG-R1)"], "spa": ["c-retreat/spa"], "kitchen_hall": ["d-healing/kitchen-hall"],
        "retreat_hall": ["e-retreat/hall"], "visitor": ["l-arrival/visitor"], "arena": ["n-equestrian/arena"], "boathouse": ["o-water/boathouse"], "pavilion": ["d-healing/pav*", "p-gardens/pavilion", "Living Water (L08 master; D5 open)"], "temple": ["none: consultation only, nothing is designed"], "wisdom": ["none: consultation only, nothing is designed"]}
DOC = {"b029": "village-01-farm-stand", "b105": "village-02-visitor-centre", **{f"b{n}": "village-03-shop-row" for n in range(115, 123)}}      # source: lemuria-worlds docs/design/twin-transition.md


def main():
    W = J(HERE / "worlds-residences-l61.json"); idx = J(HERE / "production-index-l61.json"); est = []
    for r in idx["rows"]:
        if not r["type"].startswith("bm-l60/estate/"): continue
        p = J(HERE / r["production"]); e = p["envelope"]; est.append({"type": r["type"], "type_id": r["type_id"], "founder_name": p["identity"].get("founder_name"), "width_m": e["W_m"], "depth_m": e["D_m"], "room_area_m2": round(sum(x["area_m2"] for x in p["rooms"] if x["kind"] != "void"), 1), "storeys": e["levels"]})
    est.append({"type": "Oak Sanctuary (Codex masters, D1 open)", "type_id": None, "founder_name": "Oak Sanctuary", "width_m": None, "depth_m": None, "room_area_m2": 1115.03, "storeys": 2}); res = [b for b in W["buildings"] if b["family"] == "residence"]; pairs = []
    for b in res:
        near = min((e for e in est if e["width_m"]), key=lambda e: abs(e["room_area_m2"] - b["volume_plan_m2"] * b["storeys"])); biggest = b["volume_plan_m2"] * b["storeys"]
        pairs.append({"worlds": b["id"], "name": b["name"], "width_m": b["width_m"], "depth_m": b["depth_m"], "plan_m2": b["volume_plan_m2"], "relation_to_every_founding_estate": "distinct", "closest_estate_by_area": near["type"], "closest_estate_area_m2": near["room_area_m2"], "area_ratio": round(near["room_area_m2"] / biggest, 2), "evidence": f"plan {b['width_m']} x {b['depth_m']} m against {near['width_m']} x {near['depth_m']} m; different generator, room list and ids"})
    S = [f for f in J(ROOT / "structures.geojson")["features"] if f["properties"]["layer"] == "structure"]; tw = []
    for f in S:
        q = f["properties"]; t = q.get("type"); cand = KIND.get(t); tw.append({"structure": q["id"], "twin_type": t, "relation": "documented-link (Worlds)" if q["id"] in DOC else "placeholder-kind" if cand else "no drawing type", "worlds_building": DOC.get(q["id"]), "same_kind_types": cand or [], "assigned": False})
    d = {"schema": "bm-identity-crosswalk/1", "revision": "L61", "rule": "A game residence is never a founding estate. A twin structure is never an assigned building. Links need an owner's evidence.",
         "summary": {"drawing_types": len(idx["rows"]), "drawing_instances": idx["instances"], "founding_estates": len(est), "worlds_residences": len(res), "worlds_residences_equal_to_an_estate": 0, "worlds_village": len(W["buildings"]) - len(res), "twin_structures": len(S), "twin_assigned_to_a_drawing": 0, "twin_with_same_kind_type": sum(bool(x["same_kind_types"]) for x in tw), "twin_documented_worlds_links": len(DOC)},
         "founding_estates": est, "worlds_residences": pairs, "worlds_village": [{**b, "note": {"village-01-farm-stand": "same programme as bm-program/l-farm-stand/stand, a separate game model", "village-02-visitor-centre": "same programme as bm-program/l-arrival/visitor, a separate game model"}.get(b["id"], "game model; no L06 drawing type claims it")} for b in W["buildings"] if b["family"] == "village"],
         "l08_masters": [{"production": "oak-sanctuary (V42, V35-C, R4, R10)", "relation": "same founding residence, lineage undecided (D1); L06 draws nothing until it is chosen"}, {"production": "living-water-sanctuary (V42-B)", "relation": "L08 master; identity open (D5)"}, {"production": "majestic-studios (V42-B)", "relation": "Stage A study; bm-program/f-majestic/stage-b is a different building (D5-b, D8)"}],
         "twin_structures": tw, "requests": {"L02": "199 structures stay unassigned; assign only from a founder decision, then add bm-l59 type_id to the structure record", "L08": "export each master with its source commit, sha256, units and bounds so same-id links can be proven", "L09": "keep Worlds residence ids separate from estate ids in every shared link"}}
    (HERE / "identity-crosswalk-l61.json").write_text(json.dumps(d, indent=1)); return d


if __name__ == "__main__": print(json.dumps(main()["summary"], indent=1))
