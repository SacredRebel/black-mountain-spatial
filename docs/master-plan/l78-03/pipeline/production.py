"""The production registry: opens every file again, decides each stage C1-C7 from what it finds, and counts.
python production.py WORK WORLDS DEST      (WORK holds factory-out, enriched, objects)
A stage is passed, failed or does not apply. 'reached' is the last stage before the first failure. Nothing is typed in by hand except the concept-only rows."""
import collections, csv, hashlib, json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / "l74-03/factory")); import validate
S = ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]
NAMES = dict(C0="Concept only", C1="Editable geometry", C2="Complete exterior", C3="Complete interior", C4="Furnished and materially detailed", C5="Optimized runtime asset", C6="Integrated and explorable", C7="Tested and accepted")
RULES = dict(C1="a Blender master is on disk, matches its recorded hash, and every model file opens without a structural error", C2="buildings: walls with real doorways (or an open-air design) and a daylight picture; other things: the whole form, with a picture", C3="buildings with rooms: every named room is reached on foot in the walking test, or, where the source names no rooms, covered space over 10 m2 is; does not apply to anything without rooms", C4="buildings: furniture, or fixed instruments, in the rooms and photographic surface maps; other things: photographic surface maps or, for the painted worlds, baked colour is reported as a failure of this stage", C5="a runtime file, a lighter version (or already under 600 triangles), collision (a capsule for creatures), walking surface for buildings, and the lightest version inside the triangle budget", C6="the design can be walked or met in lemuria-worlds main at the audited commit; a branch does not count", C7="Mark has accepted the design and the release gates have passed; no record of either exists")
BUDGET = dict(building=14000, hall=62000, thing=6000, creature=60000, place=62000, landscape=200000)
PROTO = "estate-lemuria-signature-estate village-01-farm-stand village-02-visitor-centre village-03-shop-row temple-of-resonance drawn-f-majestic-stage-b resort-arrival-house resort-retreat-lodge resort-garden-suites resort-retreat-villa l63-wr-05-guest-lodge-of-three-courts resort-international-healing-center resort-water-court l63-wr-01-thermal-bath-house l63-wr-06-sauna-and-plunge-pavilion l63-wr-02-movement-hall resort-meadow-yoga-pavilion resort-still-water-pavilion resort-orchard-table".split()
C0 = [("realm-atlantis", "Atlantis", "worlds", "No file, drawing or text found in the four repositories, issue 33 or Drive titles", "Mark: the original design source"),
 ("realm-golden-kingdom-of-the-sun", "Golden Kingdom of the Sun", "worlds", "Drive holds a manuscript titled 'Lemuria - The Golden Kingdom'. It is a story and book outline with golden and sound temples mentioned, no drawing, size or plan", "Mark: confirm this is the source, and allow a design to be made from it"),
 ("realm-kingdom-of-eternal-nature", "Kingdom of Eternal Nature", "worlds", "No file, drawing or text found in the four repositories, issue 33 or Drive titles", "Mark: the original design source"),
 ("temple-of-the-white-buffalo", "Temple of the White Buffalo (b092)", "white-buffalo", "Held. No written cultural permission in the repositories, so it is not modelled", "written cultural permission and Mark's design approval"),
 ("indigenous-wisdom-center", "Indigenous Wisdom Center (b093)", "white-buffalo", "Held. No written cultural permission in the repositories, so it is not modelled", "written cultural permission and Mark's design approval"),
 ("archive-l71-02", "L71-02 masterwork models", "missing-archives", "L71-02_Masterwork_v0.2.0.zip, sha256 e30457ae57ac21a569074b97578a273aff130a0b25d5cb474353321be7718e3d, is not in the repositories or on Drive", "the chat that produced L71-02"),
 ("archive-l71-03", "L71-03 sacred craft", "missing-archives", "L71-03-Lemuria-Sacred-Craft-Candidate.zip, sha256 4c85cb8b545095e8680f34e1068bdf66649cda557dc95eba7b071ecd2c048f9d, is not in the repositories or on Drive", "the chat that produced L71-03"),
 ("archive-l71-05", "L71-05 resonance engine", "missing-archives", "L71-05-Resonance-Engine.zip, sha256 1d231e1cb2715e3ec278790ea7072196e37098a3d17c3de5a3582780b4ab5262, is not in the repositories or on Drive", "the chat that produced L71-05"),
 ("archive-l71-06", "L71-06 immersive game pack", "missing-archives", "L71-06-Immersive-Game-Pack.zip, no hash recorded, is not in the repositories or on Drive", "the chat that produced L71-06")]
FAM = {"prototype-village": "village", "prototype-resort": "wellness-resort", "founding-residences": "residential", "temple-of-resonance": "temple-of-resonance", "sacred-masterworks": "sanctuary", "original-estates": "signature-estate", "landmarks": "landmarks", "luxury-estate": "luxury-estate", "sacred-residence": "sacred-residence", "life": "characters"}
EQUINE = {"drawn-n-equestrian-arena", "drawn-n-private-stable-hay-barn", "drawn-n-private-stable-stable"}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def look(a):
    d, kind = a; d = Path(d); r = json.loads((d / f"{d.name}.json").read_text()); F = r["files"]; bad = []; tri = {}; img = {}; col = False
    for k, v in F.items():
        p = d / v["file"]
        if not p.exists(): bad.append(f"{k}: file missing"); continue
        if "sha256" in v and sha(p) != v["sha256"]: bad.append(f"{k}: does not match its recorded hash")
        if p.suffix == ".glb":
            try: e, i = validate.check_glb(p, k)
            except Exception as x: bad.append(f"{k}: does not open ({x!r})"[:120]); continue
            tri[k] = i["tri"]; img[k] = len(i["j"].get("images", [])); hard = [q for q in e if not re.search("zero-area|area|degenerate|normal|no UVs", q, re.I)]; bad += [f"{k}: {q}" for q in hard]; col |= k == "runtime" and any("COLOR_0" in q["attributes"] for m in i["j"]["meshes"] for q in m["primitives"])
    return d.name, r, bad, tri, img, col
def fixtures(p):
    """Named instruments and seats a temple file lists on its root node."""
    j, _ = validate.glb(p); return sum(1 for n in j["nodes"] for a in (n.get("extras", {}).get("interaction", {}) or {}).get("audio", []) if a.get("name"))
def rows(work, worlds):
    W = Path(work); J = []; L = Path(worlds)
    for n, k in (("factory-out", "factory"), ("enriched", "enriched"), ("objects", "object")): J += [(str(p.parent), k) for p in sorted((W / n).glob("*/*/*.json")) if p.stem == p.parent.name]
    with ProcessPoolExecutor(3) as e: X = list(e.map(look, J, chunksize=2))
    M = {m["id"]: m for m in json.loads((L / "assets/structures.v1.json").read_text())["models"]}; mw = {p.stem for p in (L / "assets/export/worlds/masterworks").glob("*.glb")} | {p.stem for p in (L / "assets/export/worlds/landmarks").glob("*.glb")} | {p.stem for p in (L / "assets/export/worlds/estates").glob("*.glb")}
    old = {r["id"]: r for r in json.loads((HERE.parents[1] / "l74-03/registry/asset-registry.json").read_text())["assets"]}; wid = {i: r["worlds_id"] or i for i, r in old.items()}; V = {a["id"]: a for a in json.loads((HERE.parents[1] / "l74-03/registry/validation.json").read_text())["assets"]}; out = []; seen = {}
    for (d, k), (i, r, bad, tri, img, col) in zip(J, X):
        F = r["files"]; miss = {}; P = {}; design = wid.get(i, i); thing = k == "object"
        if k == "factory": n = r["nav"]; rooms, left, doors = r["rooms"], n["rooms_missed"], r["doors"]["built"]; furn = r["furniture"]["drawn"] + r["furniture"].get("new_in_l74", 0); fam = r["family"]
        elif k == "enriched":
            n = r["nav"] or dict(rooms_missed=["no walking test: the source has no floor or wall data"] if r["rooms"] else []); rooms, left, doors, furn, fam = r["rooms"], n["rooms_missed"], r["doors"], r["furniture"], FAM.get(r["family"], r["family"])
            if not rooms and n.get("covered_m2", 0) > 10: rooms = 1
            if not furn: furn = fixtures(Path(d) / F["runtime"]["file"])
        else: rooms = left = doors = furn = 0; fam = r["family"]
        if i in EQUINE: fam = "equestrian"
        def st(s, ok, why, applies=True): P[s] = "n/a" if not applies else "pass" if ok else "fail"; (applies and not ok) and miss.update({s: why})
        st("C1", "master" in F and not bad, "; ".join(bad) or "no Blender master"); pic = any(v["file"].endswith("-day.webp") for v in F.values()) or any(Path(d).glob("*day*.webp"))
        same = r.get("geometry_identical", True); st("C2", pic and same and (thing or doors > 0 or not rooms or k == "enriched"), "no daylight picture, or geometry changed"); st("C3", not left, "rooms not reached on foot: " + ", ".join(map(str, left or []))[:200], bool(rooms) and not thing)
        maps = max(img.values(), default=0) > 0; st("C4", maps and (not rooms or furn > 0), ("no furniture" if maps else "no photographic surface maps: " + ("the world paints this with baked colour" if col else "plain materials")))
        rt = min((tri[q] for q in ("runtime", "lod1", "lod2") if q in tri), default=0); rig = thing and r["rig"]["needed"]; kd = ("creature" if rig else {"object": "thing", "": "thing"}.get(r["kind"], r["kind"])) if thing else "hall" if fam in ("wellness-resort", "signature-estate", "luxury-estate", "sanctuary", "temple-of-resonance", "healing", "sacred-residence", "education-community", "village", "majestic-studios") and rooms > 6 else "building"; W5 = []
        if "lod1" not in F and tri.get("runtime", 0) > 600: W5.append("no lighter version")
        if "collision" not in F and not (rig and r["rig"]["capsule"]): W5.append("no collision")
        if not thing and "nav" not in F: W5.append("no walking surface")
        if rt > BUDGET[kd]: W5.append(f"lightest version has {rt} triangles, budget {BUDGET[kd]}")
        if k == "factory" and V.get(i, {}).get("budget"): W5.append("over budget: " + "; ".join(V[i]["budget"]))
        if rig and not r["rig"]["clips"] and not r["rig"]["joints"]: W5.append("no rig in the file")
        st("C5", not W5, "; ".join(W5)); m = M.get(design); where = "structures.v1.json, walkable" if m and m["walkable"] else "masterworks, estates or landmarks on main" if design in mw or re.sub(r"-(concept|v\d+)$", "", design) in mw else None
        if thing: where = "app/src/worlds on main" if r["world"] in ("Sky Sea", "Living Earth", "Infinite Dream", "Lyra", "Seven Worlds", "Black Mountain", "Temple of Resonance") else None
        branch = {"Celestial Kingdom": "worlds/L75-05-celestial-kingdom", "The Lost Star Calendar": "worlds/L75-02-lost-star-calendar"}.get(r.get("world"))
        st("C6", bool(where), f"playable on the branch {branch} only" if branch else "not in lemuria-worlds main"); st("C7", False, "no acceptance record; release is on hold")
        reached = "C0"
        for s in S:
            if P[s] == "fail": break
            if P[s] == "pass": reached = s
        out.append(dict(id=i, design_id=design, name=r.get("name") or i.replace("-", " ").title(), family=fam, kind=kd, made_by={"factory": "L74-03: new model from a recovered drawing" if not i.startswith("l74") else "L74-03: new design", "enriched": "existing model finished, design unchanged", "object": "new arrangement of L74 furniture parts" if r.get("design", "").startswith("new") else "existing model finished, design unchanged"}[k], reached=reached, stages=P, missing=miss, hold=r.get("hold"), in_game=where or branch, prototype=design in PROTO or i in PROTO, triangles=tri, licence=r.get("licence", "original to Lemuria; surfaces CC0 (Poly Haven)"), source=r["source"] if isinstance(r["source"], str) else r["source"]["file"], files={a: b["file"] for a, b in F.items()}, folder=f"{Path(d).parent.name}/{i}", preference=0 if k == "enriched" else 1))
    best = {}
    for r in sorted(out, key=lambda r: (S.index(r["reached"]) if r["reached"] in S else -1, -r["preference"])): best[r["design_id"]] = r
    for r in out: r["counted"] = best[r["design_id"]] is r; r.pop("preference")
    return out
def pct(L): a = sum(v != "n/a" for r in L for v in r["stages"].values()); p = sum(v == "pass" for r in L for v in r["stages"].values()); return round(100 * p / a, 1) if a else 0.
def main(work, worlds, dest):
    D = Path(dest); D.mkdir(parents=True, exist_ok=True); A = rows(work, worlds)
    for i, n, f, why, need in C0: A.append(dict(id=i, design_id=i, name=n, family=f, kind="concept", made_by="nothing made", reached="C0", stages={s: "fail" for s in S}, missing=dict(C1=why), needed=need, hold=why if why.startswith("Held") else None, in_game=None, prototype=False, triangles={}, licence="", source="", files={}, folder="", counted=True))
    C = [r for r in A if r["counted"]]; fam = collections.defaultdict(list); [fam[r["family"]].append(r) for r in C]; pr = [r for r in C if r["prototype"]]
    summ = lambda L: dict(designs=len(L), percent=pct(L), reached=dict(sorted(collections.Counter(r["reached"] for r in L).items())), passed={s: f"{sum(r['stages'][s] == 'pass' for r in L)} of {sum(r['stages'][s] != 'n/a' for r in L)}" for s in S})
    T = dict(all=summ(C), first_playable=summ(pr), first_playable_missing=[i for i in PROTO if i not in {x for r in pr for x in (r["id"], r["design_id"])}], families={k: summ(v) for k, v in sorted(fam.items())}, files_checked=sum(len(r["files"]) for r in A), second_versions_not_counted=len(A) - len(C))
    (D / "production-registry.json").write_text(json.dumps(dict(schema="lemuria-l78-production/1", stages=NAMES, rules=RULES, triangle_budgets=BUDGET, how_percent="stages passed divided by stages that apply, for designs, not files", totals=T, assets=A), indent=1))
    with open(D / "production-registry.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow(["id", "design_id", "name", "family", "kind", "prototype", "counted", "reached", *S, "first thing missing", "in_game", "made_by", "licence", "source", "hold"])
        for r in A: w.writerow([r["id"], r["design_id"], r["name"], r["family"], r["kind"], r["prototype"], r["counted"], r["reached"], *[r["stages"][s] for s in S], next((f"{k}: {v}" for k, v in r["missing"].items()), ""), r["in_game"] or "", r["made_by"], r["licence"], r["source"], r["hold"] or ""])
    print(json.dumps({k: v for k, v in T.items()}, indent=1)); return A
if __name__ == "__main__": main(*sys.argv[1:4])
