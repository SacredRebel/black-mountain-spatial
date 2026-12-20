"""L60 P1 + P4: reconciliation of concepts, drawn types and building instances, and architectural review data
for the Digital Twin and Lemuria Worlds.

  python3 docs/master-plan/l60/reconcile_l60.py      (after build_all_l60.py)

Writes:
  reconciliation-l60.json  34 registered concepts -> 47 drawn types (38 L59 + 9 L60 estates) -> 67 building
                           instances (58 L59 + 9 estates), stable ids, alternatives preserved, founder vision kept.
  review-l60.json          per instance: the LOCAL building record (type, frame, envelope, production file) and, kept
                           separately, the PROPOSED twin slot (structures.geojson, authority 'proposal') where the repo
                           already has one. No new placement is made: pairing is by territory and twin type only, and
                           every estate is unassigned. Siting evidence belongs to L02; model compatibility to L08.
"""
from __future__ import annotations
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]; MP = HERE.parent

TWIN_TYPE = {  # L59 type -> (territory, twin structure type) ; None = no twin slot in the repo
    "bm-program/b-pods/pod": ("B", "pod_home"), "bm-program/c-retreat/lodge": ("C", "lodge"), "bm-program/c-retreat/lodge-r1": ("C", "lodge"),
    "bm-program/c-retreat/spa": ("C", "spa"), "bm-program/c-retreat/cabin01": ("C", "cabin"), "bm-program/d-healing/kitchen-hall": ("D", "kitchen_hall"),
    "bm-program/d-healing/pav1": ("D", "pavilion"), "bm-program/e-retreat/hall": ("E", "retreat_hall"), "bm-program/e-retreat/cabin01": ("E", "cabin"),
    "bm-program/f-majestic/stage-b": ("F", "stage"), "bm-program/f-majestic/support": ("F", "studio_support"), "bm-program/h-market-barn/barn": ("H", "barn"),
    "bm-program/h-greenhouses/gh1": ("H", "greenhouse"), "bm-program/h-greenhouses/gh2": ("H", "greenhouse"), "bm-program/h-greenhouses/gh3": ("H", "greenhouse"),
    "bm-program/i-farmworker-homes/home1": ("I", "farmworker"), "bm-program/i-farmworker-homes/home3": ("I", "farmworker"), "bm-program/j-partner/hall": ("J", "partner_hall"),
    "bm-program/l-arrival/visitor": ("L", "visitor"), "bm-program/l-farm-stand/stand": ("L", "farm_stand"), "bm-program/m-chalets/chalet": ("M", "chalet"),
    "bm-program/n-private-stable/stable": ("N", "stable"), "bm-program/n-equestrian/arena": ("N", "arena"), "bm-program/o-water/boathouse": ("O", "boathouse"),
    "bm-program/p-gardens/pavilion": ("P", "pavilion"), "bm-program/p-gardens/gh1": ("P", "greenhouse"), "bm-program/p-gardens/gh2": ("P", "greenhouse"),
    "bm-program/q-research/shed": ("Q", "research")}


def centroid(geom):
    ring = geom["coordinates"][0] if geom["type"] == "Polygon" else geom["coordinates"][0][0]
    pts = ring[:-1] if ring[0] == ring[-1] else ring
    return [round(sum(p[0] for p in pts) / len(pts), 7), round(sum(p[1] for p in pts) / len(pts), 7)]


def main():
    idx = json.loads((HERE / "index-l60.json").read_text())
    reg = json.loads((MP / "l58" / "concept-register-l58.json").read_text())
    rec59 = json.loads((MP / "l59" / "concept-reconciliation-l59.json").read_text())
    st = [f for f in json.loads((ROOT / "structures.geojson").read_text())["features"] if f["properties"]["layer"] == "structure"]
    slots = {}
    for f in sorted(st, key=lambda f: f["properties"]["id"]):
        p = f["properties"]; slots.setdefault((p["territory"], p["type"]), []).append(f)
    used = {}

    # ---------------------------------------------------------------- types and instances
    types, instances = [], []
    for r in idx["existing_types"]:
        types.append({"type_id": r["type_id"], "model": r["type"], "package": r["package"], "source": r["source"], "alternative": r["alternative"],
                      "instances": r["instances"], "production": f"l60/{r['production']}", "drawings": "l59/drawings/packages (unchanged)"})
        for i in r["instances"]:
            instances.append({"instance_id": f"bmi:{i}", "building": i, "type_id": r["type_id"], "package": r["package"], "alternative_of": "bm-program/c-retreat/lodge" if r["alternative"] else None})
    for r in idx["estates"]:
        types.append({"type_id": r["type_id"], "model": r["model"], "package": "bm-l60/estates/" + r["estate"].split("/")[-1], "source": "estates_l60.py (V41 schedule)",
                      "alternative": None, "instances": [r["model"]], "production": f"l60/{r['dir']}/house/production-l60.json", "drawings": f"l60/{r['dir']}"})
        instances.append({"instance_id": f"bmi:{r['model']}", "building": r["model"], "type_id": r["type_id"], "package": "bm-l60/estates/" + r["estate"].split("/")[-1], "alternative_of": None})

    # ---------------------------------------------------------------- concepts
    est_by_concept = {"estate-aqua-sanctuary": "aqua-sanctuary", "estate-golden-solar": "golden-solar-estate", "estate-earth-sanctuary": "earth-sanctuary",
                      "estate-mountain-panorama": "mountain-panorama", "estate-sacred-geometry": "sacred-geometry-estate", "estate-forest-sanctuary": "forest-sanctuary",
                      "estate-crystal-light": "crystal-light-residence", "estate-regenerative-garden": "regenerative-garden-estate", "estate-ceremonial-axis": "lemuria-signature-estate"}
    concepts = []
    for c in reg["concepts"]:
        m = []
        if c["id"] in est_by_concept:
            m = [t["type_id"] for t in types if t["model"].endswith(est_by_concept[c["id"]])]
        else:
            keys = {"earth-village-pods": ["b-pods"], "retreat-resort": ["c-retreat"], "healing-campus": ["d-healing"], "retreat-center": ["e-retreat"], "majestic-studios": ["f-majestic"],
                    "market-farm": ["h-market", "h-packing", "h-greenhouses"], "farmworker-homes": ["i-farmworker"], "partner-campuses": ["j-partner"], "energy": ["k-accessory", "k-energy"],
                    "arrival-visitor": ["l-arrival"], "farm-stand": ["l-farm-stand"], "trailhead": ["l-trailhead"], "chalets": ["m-chalets"], "private-stable": ["n-private-stable"],
                    "equestrian-arena": ["n-equestrian"], "boathouse": ["o-water"], "healing-gardens": ["p-gardens"], "research": ["q-research"], "trails-stations": ["r-trails"],
                    "meditation-pavilion": ["bm-l58/meditation"], "healing-cluster": ["bm-l58/healing"], "council-house": ["bm-l58/council"]}.get(c["id"], [])
            m = [t["type_id"] for t in types if any(k in t["model"] or k in t["package"] for k in keys)]
        state = ("L60 plan study + drawing set (D2 / D4 open)" if c["id"] in est_by_concept else
                 "lineages preserved, not redrawn (D1 open; Codex masters)" if c["id"] == "oak-sanctuary" else
                 "consultation first; no architecture by design" if c["id"] == "temple-wisdom-center" else
                 "Codex generator + L58 floor definitions; no L60 drawing set" if c["id"] == "living-water" else
                 c.get("state"))
        concepts.append({"no": c["no"], "id": c["id"], "name": c["name"], "element": c.get("element"), "founder_vision": c.get("founder_vision"), "modelled": c.get("modelled"),
                         "types": m, "instances": sorted({i["instance_id"] for i in instances if i["type_id"] in m}), "state_l60": state, "gate_or_open_item": c.get("gate_or_open_item")})
    founding = [{"order_v41": k + 1, "founder_name": n, "v41_id": v, "status": s} for k, (n, v, s) in enumerate([
        ("Oak Sanctuary", "oak-sanctuary (flagship)", "D1 open: V42 line / V35-C organic / Codex R4 / R10 preserved untouched; Codex owns masters"),
        ("Aqua Sanctuary", "bm-estate/aqua-sanctuary", "L60 drawing set"), ("Golden Solar", "bm-estate/golden-solar-estate", "L60 drawing set"),
        ("Earth Sanctuary", "bm-estate/earth-sanctuary", "L60 drawing set"), ("Mountain Panorama", "bm-estate/mountain-panorama", "L60 drawing set"),
        ("Sacred Geometry Estate", "bm-estate/sacred-geometry-estate", "L60 drawing set"), ("Forest Sanctuary", "bm-estate/forest-sanctuary", "L60 drawing set"),
        ("Crystal Light", "bm-estate/crystal-light-residence", "L60 drawing set"), ("Regenerative Garden", "bm-estate/regenerative-garden-estate", "L60 drawing set"),
        ("Ceremonial Axis", "bm-estate/lemuria-signature-estate (V41 name: Lemuria Signature Estate)", "L60 drawing set; naming decision L60-D13")])]
    alternatives = [
        {"id": "D1", "what": "Oak Sanctuary lineage", "kept": ["V41/V42 generator line (v42/arch-oak 110622d)", "V35-C organic (86b8951)", "Codex R4", "Codex R10"], "chosen": None},
        {"id": "LG-R1", "what": "retreat lodge en-suites", "kept": ["V46 lodge (bm-program/c-retreat/lodge)", "LG-R1 (lodge_l59.py)"], "chosen": None},
        {"id": "D5", "what": "Majestic stage A (generator) / stage B (V46) and Living Water identity", "kept": ["stage A study", "stage B V46", "Living Water floor zones 13.3 / 230.5 / 106.2 m²"], "chosen": None},
        {"id": "D7", "what": "30 vs 34 concepts", "kept": ["34 registered", "two 30-concept grouping proposals (concept-reconciliation-l59.json)"], "chosen": None},
        {"id": "D3", "what": "9 or 10 founding estates", "kept": ["Oak + 9 (founder vision, 10)", "9 on mapped acreage"], "chosen": None},
        {"id": "OH-R1", "what": "eave overhang alternatives for types failing the L59 solar check", "kept": ["V46 0.60 m roofs", "OH-R1 roof faces in production-l60"], "chosen": None},
        {"id": "estate deviations", "what": "where an L60 estate plan departs from the V41 text", "kept": [f"{r['estate']}: {d}" for r in idx["estates"] for d in r["deviations"]], "chosen": None}]
    rec = {"schema": "bm-concept-reconciliation/2", "revision": "L60", "basis": ["concept-register-l58.json (34 concepts)", "l59 drawings index (38 types, 58 buildings)", "index-l60.json"],
           "summary": {"concepts": len(concepts), "types": len(types), "types_l59": len(idx["existing_types"]), "types_l60_estates": len(idx["estates"]),
                       "instances": len(instances), "instances_l59": sum(len(r["instances"]) for r in idx["existing_types"]), "instances_l60_estates": len(idx["estates"]),
                       "concepts_with_types": sum(1 for c in concepts if c["types"]), "concepts_without_types": [c["id"] for c in concepts if not c["types"]]},
           "founder_framework": {"elements": len(rec59.get("elements", [])), "note": rec59.get("element_count_note")},
           "founding_estates": founding, "alternatives_preserved": alternatives, "concepts": concepts, "types": types, "instances": instances,
           "ids": {"type": "bmt:<model id>@<type_key> (type_key = sha256 of rooms, doors, roof and envelope, first 12 hex)", "instance": "bmi:<building id> (V46 / L58 / L60 building id, unchanged)"}}
    (HERE / "reconciliation-l60.json").write_text(json.dumps(rec, indent=1))

    # ---------------------------------------------------------------- review data (P4)
    review = []
    for inst in instances:
        t = next(x for x in types if x["type_id"] == inst["type_id"])
        prod = json.loads((MP / t["production"]).read_text())
        local = {"type_id": inst["type_id"], "production": t["production"], "frame": prod["local_frame"], "envelope": prod["envelope"],
                 "rooms": len(prod["rooms"]), "doors": sum(1 for o in prod["openings"] if o["type"] == "door"), "entrances": [x["door"] for x in prod["transitions"]],
                 "anchors": len(prod["education_anchors"]), "review_views": [v["id"] for v in prod["review_views"]]}
        slot = None
        key = TWIN_TYPE.get(t["model"])
        if key and key in slots:
            pool = slots[key]; k = used.get(key, 0)
            if inst["alternative_of"]:                 # LG-R1 shares the lodge slot; it is an alternative, not a second building
                f = pool[0] if pool else None
            else:
                f = pool[k] if k < len(pool) else None; used[key] = k + 1
            if f:
                p = f["properties"]
                slot = {"twin_structure": p["id"], "territory": p["territory"], "twin_type": p["type"], "authority": p.get("authority", "proposal"), "evidence": p.get("evidence"),
                        "centroid_lnglat": centroid(f["geometry"]), "rotation_deg": p.get("rotation_deg"), "pad_z_m": p.get("pad_z"), "twin_envelope_m": [p.get("width_m"), p.get("depth_m"), p.get("height_m")],
                        "flags": {"vhfhsz": p.get("vhfhsz"), "oak": p.get("oak"), "landslide": p.get("landslide")},
                        "pairing": "by territory and twin type, in id order; an illustrative proposal slot, not a siting decision"}
        if t["model"].startswith("bm-l60/estate/"):
            cand = [f["properties"]["id"] for f in slots.get(("A", "estate_home"), [])]
            placement = {"status": "unassigned", "candidate_twin_slots": cand, "assignment_by": "founder (D3 / D4) with L02 siting evidence", "slot": None}
        else:
            placement = {"status": "proposal slot in the twin" if slot else "no twin slot in the repository", "slot": slot}
        review.append({"instance_id": inst["instance_id"], "building": inst["building"], "local": local, "proposed_geographic_placement": placement})
    counts = {}
    for key, pool in slots.items():
        drawn = sum(1 for i in instances if TWIN_TYPE.get(next(x for x in types if x["type_id"] == i["type_id"])["model"]) == key and not i["alternative_of"])
        if drawn and drawn != len(pool): counts[f"{key[0]}:{key[1]}"] = {"twin_slots": len(pool), "drawn_instances": drawn}
    out = {"schema": "bm-arch-review/1", "revision": "L60", "consumers": {"digital_twin": "black-mountain-spatial twin (integration owner integrates)", "worlds": "lemuria-worlds (integration owner integrates)",
                                                                           "geographic_evidence": "L02", "model_compatibility": "L08 Codex"},
           "rules": ["local building coordinates and proposed geographic placement are separate keys and are never merged here",
                     "a twin slot is a proposal from structures.geojson; nothing here places, approves or permits a building",
                     "estates are unassigned; candidate slots are listed only so the founder and L02 can compare",
                     "glTF = (x, z, -y) in the building frame; geographic transforms are applied by the twin from the slot's centroid, rotation and pad_z"],
           "multiplicity_differences": counts, "instances": review}
    (HERE / "review-l60.json").write_text(json.dumps(out, indent=1))
    print(f"concepts {len(concepts)}, types {len(types)}, instances {len(instances)}, with twin slot {sum(1 for r in review if r['proposed_geographic_placement'].get('slot'))}, "
          f"multiplicity differences {len(counts)}")


if __name__ == "__main__":
    main()
