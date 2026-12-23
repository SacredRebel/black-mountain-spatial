"""Copies the finished residence models here, checks each against its L63 site, and writes the hashes and the proposed map rows.
Usage: python3 deliver.py <lemuria-worlds checkout, models built>          writes models/, manifest.json, proposed-placements.json
       python3 deliver.py <lemuria-worlds checkout, models built> --apply  also writes the rows into twin/data (for whoever owns the map)
No site is chosen here: each home keeps the candidate site L63 already checked (twin/data/concept-sites.json)."""
import hashlib, json, struct, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; W = Path(sys.argv[1]).resolve(); BASE = "https://lemuria-worlds.vercel.app/worlds/sacred"
pf, cf = ROOT / "twin/data/placements.json", ROOT / "twin/data/concept-sites.json"
P, C = json.loads(pf.read_text("utf-8")), json.loads(cf.read_text("utf-8")); made = W / "assets/export/worlds/sacred"
apart = Path(tempfile.mkdtemp()); subprocess.run(["node", str(W / "app/scripts/assets/sacred-collection-generator.mjs"), "--waiting", str(apart)], check=True, capture_output=True)   # built, but not in the collection
man = {(a["id"].removesuffix("-lod1"), a["lod"]): (a, d) for d in (made, apart) for a in json.loads((d / "manifest.json").read_text("utf-8"))["assets"]}
NO_SITE = {"L63-SG-12": "With its ramp the floor is 16.8 m across. L63 checked this spot for a 12 m building; anything larger reaches ground mapped as landslide or liquefaction zone. It needs another site or a smaller ramp, so it has no map row and is not in the Worlds collection."}
sha = lambda b: hashlib.sha256(b).hexdigest(); git = lambda *a: subprocess.run(["git", "-C", str(W), *a], capture_output=True, text=True, check=True).stdout.strip()
(HERE / "models").mkdir(exist_ok=True); rows, homes = [], []


def read(b):
    j = json.loads(b[20:20 + struct.unpack_from("<I", b, 12)[0]]); a = [j["accessors"][p["attributes"]["POSITION"]] for q in j["meshes"] for p in q["primitives"]]
    ix = next(n["extras"] for n in j["nodes"] if "raised" in n.get("extras", {})); return [min(x["min"][i] for x in a) for i in range(3)], [max(x["max"][i] for x in a) for i in range(3)], ix


for f in sorted((HERE / "worlds-source").glob("*.json")):
    raw = f.read_bytes(); s = json.loads(raw); c = next(x for x in C["sites"] if x["asset_id"] == s["concept"]); sid = "s-" + s["concept"].lower()
    assert (W / "app/scripts/assets/sacred" / f.name).read_bytes() == raw, f.name + " differs in Lemuria Worlds"
    files = []
    for lod in (0, 1):
        m, d = man[(s["id"], lod)]; b = (d / m["file"]).read_bytes(); (HERE / "models" / m["file"]).write_bytes(b); files.append(dict(file="models/" + m["file"], lod=lod, triangles=m["triangles"], drawCalls=m["drawCalls"], bytes=len(b), sha256=sha(b)))
        if not lod: lo, hi, ix = read(b)
    assert abs(lo[1]) < 1e-3, s["id"] + ": must stand on height 0"
    top = max([y for r in s["roofs"] if r["kind"] == "facets" for q in r["facets"] for _, y, _ in q] + [r["c"][1] + r["rise"] for r in s["roofs"] if r["kind"] == "dome"])   # the building's own height: a court tree may be taller
    # The row's point is the middle of the whole floor, terraces included, as in L66-05's rows; `offset` moves the model back onto it.
    x, y = c["x"] + s["siteShift"][0] + s["mapShift"][0], c["y"] + s["siteShift"][1] + s["mapShift"][1]; fx, fz = s["floorMiddle"]; fp = [round(v, 2) for v in s["mapFootprint"]]; short = s["id"].split("-", 3)[3]
    row = dict(site=dict(id=sid, x=round(x, 2), y=round(y, 2), rot=c["rot"], territory=c["territory"], territory_name=c["territory_name"], scenario="phase1", why=c["why"]),
               type="concept", model=s["id"], name=f"{s['name']} ({s['concept']})", file=f"{BASE}/{s['id']}.glb", far=f"{BASE}/{s['id']}-lod1.glb", worlds=f"https://worlds.lemuria.life/worlds/sacred?building={short}",
               footprint=fp, near_on_approach=True, height=round(top, 1), turn=-s["planTurn"], label="Concept", source="Lemuria Worlds Sacred Collection, conceptual: the L63 plan, furnished in L70 (docs/master-plan/l70-residences)", walkable=True)
    if abs(fx) + abs(fz) > .1: row["offset"] = [round(-fx, 2), round(-fz, 2)]
    if round(top / .3048) > 35: row["fails"] = ["Height 25 ft"]   # the screen compares whole feet
    if s["concept"] not in NO_SITE: c["model_site"] = sid; rows.append(row)
    over = [round(fp[0] - c["w"], 2), round(fp[1] - c["d"], 2)]
    homes.append(dict(id=s["id"], concept=s["concept"], name=s["name"], label="Concept", source=dict(file="worlds-source/" + f.name, sha256=sha(raw)), files=files, footprint=fp, height=round(top, 2), heightFeet=round(top / .3048, 1),
                      l63Site=dict(w=c["w"], d=c["d"], h=c["h"], slopePercent=c["slope"], clearMetres=c["clear"]), beyondSite=[max(0, v) for v in over], fits=max(over) <= .1, **({"noSite": NO_SITE[s["concept"]]} if s["concept"] in NO_SITE else {}),
                      walkIn=dict(floors=1 + len(s["upperFloors"]), rooms=len(ix["rooms"]), doors=len(ix["doors"]), stairs=len(ix["stairs"]), colliders=len(ix["colliders"])), simplified=s["simplified"]))
write = lambda p, d: p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", "utf-8")
write(HERE / "manifest.json", dict(status="Concept. Not surveyed, engineered, approved or entitled.", plans=dict(file="docs/master-plan/l63/concepts_l63.py", commit="608efe4301b8dd93eb9059ee7dbe5939ed3f344c", sha256=sha((ROOT / "docs/master-plan/l63/concepts_l63.py").read_bytes())),
      generator=dict(repository="SacredRebel/lemuria-worlds", commit=git("rev-parse", "HEAD"), file="app/scripts/assets/sacred-collection-generator.mjs", sha256=sha((W / "app/scripts/assets/sacred-collection-generator.mjs").read_bytes())),
      held=[dict(concept="L63-SG-05", name="Vesica House", why="As drawn, both doors of the lens hall and the kitchen's outside door open into closed pockets where the wings touch, and no outer room has a window to open air. Needs a decision, because the plan would change.")], homes=homes))
write(HERE / "proposed-placements.json", dict(status="Proposal only. Nothing on the map reads this file.", placements=rows))
if "--apply" in sys.argv:
    P["placements"] = [r for r in P["placements"] if r["model"] not in {q["model"] for q in rows}] + rows
    def save(f, d): old = f.read_bytes(); f.write_bytes((json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if old.endswith(b"\n") else "")).replace("\n", "\r\n" if b"\r\n" in old else "\n").encode("utf-8"))
    save(pf, P); save(cf, C)
for h in homes: print(h["concept"], h["footprint"], "site", [h["l63Site"]["w"], h["l63Site"]["d"]], "fits" if h["fits"] else f"BEYOND {h['beyondSite']}", h["height"], h["heightFeet"], "ft; L63", h["l63Site"]["h"], h["walkIn"], [(q["triangles"], q["bytes"]) for q in h["files"]])
