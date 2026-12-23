"""Adds the L66-05 walkable models to the map at the candidate sites L63 already checked (twin/data/concept-sites.json).
No new site is chosen: each row reuses its concept's site, moved by the few decimetres between the footprint centre and the
middle of the walls. Heights and widths come from the generated models. Usage: python3 place_civic.py <lemuria-worlds checkout>"""
import json, math, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; base = "https://lemuria-worlds.vercel.app/worlds/sacred"
pf, cf = ROOT / "twin/data/placements.json", ROOT / "twin/data/concept-sites.json"; P, C = json.loads(pf.read_text()), json.loads(cf.read_text())
man = {a["id"]: a for a in json.loads((Path(sys.argv[1]) / "assets/export/worlds/sacred/manifest.json").read_text())["assets"]}
rows = []
for f in sorted((HERE / "worlds-source").glob("*.json")):
    s = json.loads(f.read_text()); m, c = man[s["id"]], next(x for x in C["sites"] if x["asset_id"] == s["concept"]); sid = "s-" + s["concept"].lower(); g = m["footprint"]
    b = (Path(sys.argv[1]) / "assets/export/worlds/sacred" / m["file"]).read_bytes(); r = json.loads(b[20:20 + struct.unpack_from("<I", b, 12)[0]])["nodes"][1]["extras"]["raised"][0]
    fx, fz, a = (r["x0"] + r["x1"]) / 2, (r["z0"] + r["z1"]) / 2, math.radians(-s["planTurn"])   # middle of the whole floor, terraces included, in the model's frame
    dx, dy = fx * math.cos(a) + fz * math.sin(a), -(-fx * math.sin(a) + fz * math.cos(a))        # the same step on the map (y north)
    w, d = r["x1"] - r["x0"], r["z1"] - r["z0"]; fp = [d, w] if s["planTurn"] % 180 else [w, d]; short = s["id"].split("-", 3)[3]
    row = dict(site=dict(id=sid, x=round(c["x"] + s["siteShift"][0] + dx, 2), y=round(c["y"] + s["siteShift"][1] + dy, 2), rot=c["rot"], territory=c["territory"], territory_name=c["territory_name"], scenario="phase1", why=c["why"]),
               type="concept", model=s["id"], name=f"{s['name']} ({s['concept']})", file=f"{base}/{s['id']}.glb", far=f"{base}/{s['id']}-lod1.glb", worlds=f"https://worlds.lemuria.life/worlds/sacred?building={short}",
               footprint=[round(v, 1) for v in fp], near_on_approach=True, height=round(g["height"], 1), turn=-s["planTurn"], label="Concept", source="Lemuria Worlds civic collection, conceptual: the L63 plan, furnished in L66-05 (docs/master-plan/l66-05)")
    if abs(fx) + abs(fz) > .1: row["offset"] = [round(-fx, 2), round(-fz, 2)]
    if row["height"] / .3048 > 35: row["fails"] = ["Height 25 ft"]
    if any(r["model"] == row["model"] and r.get("walkable") for r in P["placements"]): row["walkable"] = True
    c["model_site"] = sid; rows.append(row)
P["placements"] = [r for r in P["placements"] if r["model"] not in {q["model"] for q in rows}] + rows
if "near" not in P["about"]: P["about"] += " `fails` names a mapped rule that a design is known to break as drawn; the card shows it."
pf.write_text(json.dumps(P, indent=1, ensure_ascii=False) + ("\n" if pf.read_text().endswith("\n") else ""))
cf.write_text(json.dumps(C, separators=(",", ":"), ensure_ascii=False) + ("\n" if cf.read_text().endswith("\n") else "")) if "\n " not in cf.read_text()[:400] else cf.write_text(json.dumps(C, indent=1, ensure_ascii=False) + ("\n" if cf.read_text().endswith("\n") else ""))
for r in rows: print(r["model"], r["footprint"], r["height"], r["turn"], r.get("fails", ""))
