"""Definitive registry: unique models apart from repeated instances.  python registry.py FACTORY_OUT INGEST_OUT WORLDS DEST"""
import collections, csv, json, sys
from pathlib import Path
import validate
from concurrent.futures import ProcessPoolExecutor
SP = Path(__file__).resolve().parents[4]
HELD = {"temple": "Temple of the White Buffalo: held, no written cultural permission in the repositories; not modelled", "wisdom": "Indigenous Wisdom Center: held, no written cultural permission in the repositories; not modelled"}
NEW = {"cluster_home": ["l74-ch-a-cluster-home-hearth", "l74-ch-b-cluster-home-porch", "l74-ch-c-cluster-home-court"], "adu": ["l74-adu-a-garden-accessory-dwelling"], "hotel_wing": ["l74-hw-a-resort-hotel-wing"]}
ALIAS = {"h-greenhouses": "h-market-farm", "h-market-barn": "h-market-farm"}
WORLDS_ID = {"drawn-h-market-farm-gh1": "drawn-h-greenhouses-gh1", "drawn-h-market-farm-gh2": "drawn-h-greenhouses-gh2", "drawn-h-market-farm-gh3": "drawn-h-greenhouses-gh3", "drawn-h-market-farm-barn": "drawn-h-market-barn-barn", "drawn-h-market-farm-shed": "drawn-h-packing-shed", "drawn-k-energy-hub-hub": "drawn-k-energy-hub"}
MISSING = [("L71-02_Masterwork_v0.2.0.zip", "e30457ae57ac21a569074b97578a273aff130a0b25d5cb474353321be7718e3d", "chat that produced L71-02"), ("L71-03-Lemuria-Sacred-Craft-Candidate.zip", "4c85cb8b545095e8680f34e1068bdf66649cda557dc95eba7b071ecd2c048f9d", "chat that produced L71-03"), ("L71-05-Resonance-Engine.zip", "1d231e1cb2715e3ec278790ea7072196e37098a3d17c3de5a3582780b4ab5262", "chat that produced L71-05"), ("L71-06-Immersive-Game-Pack.zip", None, "chat that produced L71-06")]
def main(fo, io, lw, dest):
    fo, io, lw, dest = map(Path, (fo, io, lw, dest)); dest.mkdir(parents=True, exist_ok=True); rows = []; FD = sorted(p.parent for p in fo.glob("*/*/*.json") if p.stem == p.parent.name)
    with ProcessPoolExecutor(4) as e: V = {r["id"]: r for r in e.map(validate.check, FD)}
    for d in FD:
        r = json.loads((d / (d.name + ".json")).read_text()); v = V[r["id"]]; f = r["files"]; miss = []
        if v["flag"]: miss.append("plan decision: " + "; ".join(v["flag"]))
        rows.append(dict(id=r["id"], name=r["name"], family=r["family"], group="L74-03 factory", provenance="new design in L74-03" if r["id"].startswith("l74") else "new geometry from a recovered drawing", source=r["source"]["file"], source_sha256=r["source"]["sha256"], geometry="built and checked" if not v["fail"] else "FAILED CHECK: " + "; ".join(v["fail"]), width_m=r["dimensions"]["width_m"], depth_m=r["dimensions"]["depth_m"], levels=r["dimensions"]["levels"], interior=f"{r['rooms']} rooms, {r['furniture']['drawn']} drawn and {r['furniture']['new_in_l74']} new pieces", materials=f"{f['hero']['materials']} PBR", collision="mesh and boxes", navigation="every room reached" if not r["nav"]["rooms_missed"] else f"{len(r['nav']['rooms_missed'])} rooms not reached", doors=r["doors"]["built"], tris_hero=f["hero"]["triangles"], tris_runtime=f["runtime"]["triangles"], tris_lod1=f["lod1"]["triangles"], runtime="within the Worlds building budget" if not v["budget"] else "over budget: " + "; ".join(v["budget"]), master=f["master"]["file"], missing="; ".join(miss) or "nothing found", corrections=len(r["corrections"]), status=r["status"]))
    for p in sorted(io.glob("*/*/*.json")):
        r = json.loads(p.read_text()); miss = [n for n, ok in (("UVs and image textures", r["uvs"] and r["textures"]), ("LOD1", r["lod1"]), ("collision", r["colliders"]), ("interior rooms", r["rooms"]), ("door anchors", r["doors"])) if not ok]
        rows.append(dict(id=r["id"], name=r["id"].replace("-", " ").title(), family=r["group"], group="existing", provenance="existing model, unchanged", source=r["source"]["file"], source_sha256=r["source"]["sha256"], geometry="imports cleanly" if r["triangles"]["source"] == r["triangles"]["after_import"] else f"imports with {r['triangles']['after_import']} of {r['triangles']['source']} triangles", width_m=r["size_m"][0], depth_m=r["size_m"][2], levels="", interior=f"{r['rooms']} rooms recorded", materials=f"{len(r['materials'])} ({r['textures']} images)", collision=f"{r['colliders']} boxes" if r["colliders"] else "none in file", navigation="", doors=r["doors"], tris_hero="", tris_runtime=r["triangles"]["source"], tris_lod1="", runtime="in use or candidate; see its own package", master=r["files"]["master"]["file"], missing="; ".join(miss) or "nothing found", corrections=0, status="as recorded by its own package"))
    wid = {m["id"] for m in json.loads(next(lw.rglob("structures.v1.json")).read_text())["models"]} if lw.exists() else set()
    for r in rows: c = WORLDS_ID.get(r["id"], r["id"]); r["worlds_id"] = c if c in wid else ""
    ids = {r["id"] for r in rows}; S = json.loads((SP / "structure-registry.json").read_text()); S = next(v for v in S.values() if isinstance(v, list)); P = json.loads((SP / "twin/data/placements.json").read_text())["placements"]; on = {i: p["model"] for p in P for i in p.get("ids", [])}; REC = []; k = collections.Counter()
    for s in S:
        if s["kind"] != "building": continue
        t, m = s["type"], s["asset"].get("model_id"); cand = []
        if t in NEW: c = NEW[t]; cand = [c[k[t] % len(c)]]; k[t] += 1
        elif m: a, b = m.replace("bm-program/", "").split("/"); cand = [f"drawn-{ALIAS.get(a, a)}-{b}"]
        cand = [c for c in cand if c in ids]; have = on.get(s["id"]); held = HELD.get(t); st = "held" if held else ("shown on the map today" if have and "massing" not in str(have) else ("had no model; L74-03 candidate ready" if cand else "no model"))
        REC.append(dict(record=s["id"], label=s["label"], type=t, territory=s["territory"], width_m=s["size_m"][0], depth_m=s["size_m"][1], on_map_today=have or "", l74_candidate=", ".join(cand), state=st, approval=s["approval"] or "", site_conflict="; ".join(s.get("on_existing_building", [])), note=held or s["asset"].get("note", "")))
    by = {r["id"]: r for r in rows}; G_ = {}
    for r in REC:
        if r["l74_candidate"] and not r["on_map_today"]: G_.setdefault((r["type"], r["l74_candidate"]), []).append(r["record"])
    H = {d.name: json.loads((d / (d.name + ".json")).read_text())["dimensions"] for d in FD}; J = {d.name: d for d in FD}
    (dest / "placements-candidate.json").write_text(json.dumps(dict(about="Proposed rows in the format of twin/data/placements.json, for records that show no model today. Not applied. File addresses are relative to the runtime package; the map needs the served address.", placements=[dict(ids=i, type=t, model=m, file=f"assets/{by[m]['family']}/{m}/{m}.glb", far=f"assets/{by[m]['family']}/{m}/{m}-lod1.glb", footprint=[H[m]["width_m"], H[m]["depth_m"]], height=round(H[m]["bounds_max"][1], 1), turn=0, label="Concept", source="L74-03 factory candidate") for (t, m), i in sorted(G_.items())]), indent=1))
    C = collections.Counter(r["state"] for r in REC); inst = collections.Counter(r["l74_candidate"] for r in REC if r["l74_candidate"])
    for r in rows: r["instances_as_candidate"] = inst.get(r["id"], 0); r["instances_on_map"] = sum(v == r["id"] for v in on.values())
    des = {WORLDS_ID.get(r["id"], r["id"]) if not r["id"].startswith("signature-estate") else "estate-lemuria-signature-estate" for r in rows}
    tot = dict(model_files=len(rows), unique_designs=len(des), from_factory=len(FD), existing=len(rows) - len(FD), new_designs=sum(r["provenance"].startswith("new design") for r in rows), building_records=len(REC), records=dict(C), l74_unique_models_used_by_records=len(inst), l74_instances_proposed=sum(inst.values()))
    (dest / "asset-registry.json").write_text(json.dumps(dict(schema="lemuria-l74-registry/1", rule="A row is one unique model with files on disk. Buildings on the site are records; see reconciliation-163.csv.", totals=tot, missing_archives=[dict(file=a, sha256=b, expected_source=c) for a, b, c in MISSING], assets=rows), indent=1))
    for n, L in (("asset-registry.csv", rows), ("reconciliation-163.csv", REC)):
        with open(dest / n, "w", newline="") as h: w = csv.DictWriter(h, L[0].keys()); w.writeheader(); w.writerows(L)
    print(json.dumps(tot, indent=1)); print(collections.Counter((r["type"], r["state"]) for r in REC))
if __name__ == "__main__": main(*sys.argv[1:5])
