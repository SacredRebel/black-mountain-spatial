"""Puts every finished Lemuria Worlds building that has a spot on this map onto it (twin/data/placements.json).
No new spot is chosen. Homes, drawn buildings and the lodge stand on the same map records where they already stand on the
walkable land in Lemuria Worlds; the four wellness designs stand on their own L63 candidate sites.
Usage: python3 place_worlds.py <lemuria-worlds checkout with its models built>"""
import json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; W = Path(sys.argv[1]) / "assets/export/worlds"; LIVE = "https://lemuria-worlds.vercel.app/worlds"; PAGE = "https://worlds.lemuria.life/worlds"
pf, cf, T = ROOT / "twin/data/placements.json", ROOT / "twin/data/concept-sites.json", json.loads((ROOT / "twin/data/twin.json").read_text("utf-8"))
P, C = json.loads(pf.read_text("utf-8")), json.loads(cf.read_text("utf-8")); boxes = {b["id"]: b for b in T["buildings"]}
SOURCE = {"residences": "the Lemuria Worlds founding homes, conceptual", "drawn": "the L59 drawings, compiled in Lemuria Worlds", "resort": "the Lemuria Worlds resort collection (L66), conceptual"}
def page(folder, m):
    if folder == "residences": return f"{PAGE}/residences?residence=" + re.sub(r"^residence-(\d+-)?", "", m)
    return f"{PAGE}/{folder}?building=" + re.sub(r"^(drawn-|resort-)|^l63-[a-z]{2}-\d{2}-", "", m)
def bounds(folder, m):
    b = (W / folder / f"{m}-lod1.glb").read_bytes(); j = json.loads(b[20:20 + struct.unpack_from("<I", b, 12)[0]])
    a = [j["accessors"][p["attributes"]["POSITION"]] for q in j["meshes"] for p in q["primitives"]]
    return [min(x["min"][i] for x in a) for i in range(3)], [max(x["max"][i] for x in a) for i in range(3)]
def row(folder, m, name, fp, height): return dict(model=m, name=name, file=f"{LIVE}/{folder}/{m}.glb", far=f"{LIVE}/{folder}/{m}-lod1.glb", worlds=page(folder, m), walkable=True, footprint=fp, near_on_approach=True, height=round(height, 1), turn=0, label="Concept", source=SOURCE[folder])
made = {f: {a["id"]: a for a in json.loads((W / f / "manifest.json").read_text("utf-8"))["assets"]} for f in SOURCE}; rows = []
for b in json.loads((W / "living-earth/world.json").read_text("utf-8"))["buildings"]:
    if b["folder"] not in SOURCE: continue
    g = made[b["folder"]][b["model"]]["footprint"]; rows.append(dict(ids=[b["id"]], type=boxes[b["id"]]["type"], **row(b["folder"], b["model"], b["name"], [g["width"], g["depth"]], g["height"])))
# A drawn type also stands on the other boxes of its own drawn size, as the shop row does (assets/architecture.v1.json names them);
# where two drawings share a size, each keeps to its own part of the land.
taken = {i for r in [q for q in P["placements"] if q["model"] not in {x["model"] for x in rows}] + rows for i in r.get("ids", [])}; designs = json.loads((Path(sys.argv[1]) / "assets/architecture.v1.json").read_text("utf-8"))["designs"]
for same_area in (True, False):
    for d in designs:
        r = next((q for q in rows if (d.get("worlds") or {}).get("model", "").endswith("/" + q["model"] + ".glb")), None)
        for i in d["spatial"]["candidates"] if r and "ids" in r else []:
            if i not in taken and (not same_area or boxes[i]["territory"] == d["area"]): r["ids"].append(i); taken.add(i)
for r in rows: r.get("ids", []).sort()
for m in sorted(k for k in made["resort"] if k.startswith("l63-") and not k.endswith("-lod1")):
    code = "-".join(m.split("-")[:3]); c = next(x for x in C["sites"] if x["asset_id"] == code.upper()); sid = "s-" + code; lo, hi = bounds("resort", m)
    site = dict(id=sid, x=c["x"], y=c["y"], rot=c["rot"], territory=c["territory"], territory_name=c["territory_name"], scenario="phase1", why=c["why"])
    r = dict(site=site, type="concept", **row("resort", m, f"{c['name']} ({c['asset_id']})", [round(hi[0] - lo[0], 1), round(hi[2] - lo[2], 1)], hi[1]))
    off = [round(-(lo[0] + hi[0]) / 2, 2), round(-(lo[2] + hi[2]) / 2, 2)]
    if max(map(abs, off)) > .1: r["offset"] = off
    c["model_site"] = sid; rows.append(r)
mine = {r["model"] for r in rows}; P["placements"] = [r for r in P["placements"] if r["model"] not in mine] + rows
for r in P["placements"]:
    if r["type"] in ("concept", "masterwork"): r["walkable"] = True   # their pages open in Lemuria Worlds
def save(f, d): old = f.read_bytes(); f.write_bytes((json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if old.endswith(b"\n") else "")).replace("\n", "\r\n" if b"\r\n" in old else "\n").encode("utf-8"))
save(pf, P); save(cf, C); print(len(rows), "rows;", len(P["placements"]), "in all;", sum(1 for s in C["sites"] if not s.get("model_site")), "sites still a plain block")
