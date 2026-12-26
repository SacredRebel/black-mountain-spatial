"""Finishes single things (furniture, instruments, plants, creatures, portals, pieces of the other worlds): the source model is kept as it is, then
a textured version, a lighter one, a collision mesh, a Blender master, a picture and a record are made.
python finish.py OUT PART OF [--only REGEX] [--force]"""
import json, math, os, re, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import enrich as E; from enrich import bl, bpy, validate, Bin, sha, solid
R = E.R; W = R / "work"; CAL = R / "wt-star/assets/export/worlds/star-calendar"; CEL = R / "wt-celestial/app/.cache/celestial/raw"; TMP = W / "split"; LYRA = W / "lyra"
lin = lambda h: [round((int(h[i:i + 2], 16) / 255) ** 2.2, 4) for i in (1, 3, 5)]
# colours the Star Calendar world gives its surfaces (app/src/worlds/star-calendar/world.ts)
STAR = {k: dict(color=CAL / f"tex/1024/{k}_color.webp", normal=CAL / f"tex/1024/{k}_nor.webp", arm=CAL / f"tex/1024/{k}_arm.webp", factor=[min(1, v) for v in t]) for k, t in dict(ashlar=(1.12, 1.08, .98), rubble=(1.12, 1.07, .98), stucco=(1.22, 1.17, 1.06), plaster=(1.3, 1.24, 1.1), red=(1, .86, .8), pave=(1.1, 1.06, .97), sacbe=(1.15, 1.12, 1.05), cave=(.62, .68, .68), bark=(.95, .95, .9), palmbark=(1.3, 1.25, 1.15), carved=(1, .97, .9), soil=(.72, .72, .55), grass=(1, 1, 1), mud=(1, 1, 1), moss=(1, 1, 1)).items()}
STAR |= {k: dict(flat=v) for k, v in dict(wood=("#5a3a22", .78, 0), clay=("#a05a34", .72, 0), jade=("#2f8f72", .25, 0), gold=("#d9a94a", .32, 1), leaf=("#5b8a2c", .6, 0), maize=("#e2bc55", .55, 0), paper=("#d8c79a", .85, 0), dark=("#050505", 1, 0), mirror=("#d6d2c4", .08, 1), glow=("#7df5d8", .4, 0, "#35f0c4"), thatch=("#8f7a4c", .95, 0)).items()}
def celestial_book():
    d = TMP / "celestial-tex"; j, B = validate.glb(CEL / "materials.glb"); out = {}; d.mkdir(parents=True, exist_ok=True)
    for m in j["materials"]:
        n = m["name"].replace("tex_", ""); q = {}
        for k, t in (("color", m["pbrMetallicRoughness"].get("baseColorTexture")), ("normal", m.get("normalTexture")), ("arm", m["pbrMetallicRoughness"].get("metallicRoughnessTexture"))):
            if t: x = j["textures"][t["index"]]; i = x.get("extensions", {}).get("EXT_texture_webp", x).get("source"); v = j["bufferViews"][j["images"][i]["bufferView"]]; p = d / f"{n}_{k}.webp"; o = v.get("byteOffset", 0); p.exists() or p.write_bytes(B[o:o + v["byteLength"]]); q[k] = p
        out[n] = dict(q, factor=[1, 1, 1])
    out["plaster"] = dict(out["marble"], factor=[.95, .9, .82]); out.pop("moon", None); return out
def dress(src, dst, book):
    j, B = validate.glb(src); G = Bin(j, B); G.j["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)); smp = len(G.j["samplers"]) - 1; got = {}; n_ = 0
    def tex(p):
        if p not in got: G.j["images"].append(dict(name=p.stem, mimeType="image/webp", bufferView=G.view(p.read_bytes()))); G.j["textures"].append(dict(sampler=smp, extensions=dict(EXT_texture_webp=dict(source=len(G.j["images"]) - 1)))); got[p] = len(G.j["textures"]) - 1
        return dict(index=got[p])
    for m in j["materials"]:
        b = book.get(re.sub(r"\.\d+$", "", m.get("name", "")))
        if not b: continue
        p = m.setdefault("pbrMetallicRoughness", {}); n_ += 1
        if "flat" in b: h, r, mt, *g = b["flat"]; p.update(baseColorFactor=[*lin(h), 1], roughnessFactor=r, metallicFactor=mt); g and m.update(emissiveFactor=lin(g[0]))
        else:
            p.update(baseColorTexture=tex(b["color"]), baseColorFactor=[*b["factor"], 1], metallicFactor=0. if "arm" in b else 0., roughnessFactor=1.)
            if "arm" in b: p["metallicRoughnessTexture"] = tex(b["arm"])
            if "normal" in b: m["normalTexture"] = tex(b["normal"])
    if got: j["extensionsUsed"] = sorted({*j.get("extensionsUsed", []), "EXT_texture_webp"}); j["extensionsRequired"] = sorted({*j.get("extensionsRequired", []), "EXT_texture_webp"})
    G.save(dst); return n_
def split(src, name, dst):
    """One named object of a file as its own file, standing at the origin."""
    if dst.exists(): return dst
    dst.parent.mkdir(parents=True, exist_ok=True); bl.reset(); bpy.ops.import_scene.gltf(filepath=str(src)); o = bpy.data.objects[name]; o.parent = None; o.location = (0, 0, 0); bl.export([o, *o.children_recursive], dst); return dst
def cut(src, lo, hi, dst):
    """The loose pieces of a file that lie wholly inside a box, moved to stand at the middle of it."""
    if dst.exists(): return dst
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    dst.parent.mkdir(parents=True, exist_ok=True); j, B = validate.glb(src); lo, hi = np.array(lo, float), np.array(hi, float); off = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2]); G = Bin(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=dst.stem)], meshes=[dict(primitives=[])]), b"")
    for m in j["meshes"]:
        for q in m["primitives"]:
            if "material" not in q: continue
            V = validate.acc(j, B, q["attributes"]["POSITION"]).astype(float); N = validate.acc(j, B, q["attributes"]["NORMAL"]); I = validate.acc(j, B, q["indices"]).ravel().astype(int); _, w = np.unique(np.round(V, 3), axis=0, return_inverse=True); w = w.reshape(-1); T = w[I].reshape(-1, 3); n = w.max() + 1; _, L = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 0]], np.r_[T[:, 1], T[:, 2]])), shape=(n, n)), directed=False); L = L[w]; out = np.zeros(L.max() + 1, bool); np.logical_or.at(out, L, ((V < lo) | (V > hi)).any(1)); k = np.repeat(~out[L[I]].reshape(-1, 3).any(1), 3)
            if not k.any(): continue
            P = (V[I[k]] - off).astype(np.float32); M = {a: b for a, b in j["materials"][q["material"]].items() if "Texture" not in a}; M["pbrMetallicRoughness"] = {a: b for a, b in M.get("pbrMetallicRoughness", {}).items() if "Texture" not in a}; G.j["materials"].append(M); G.j["meshes"][0]["primitives"].append(dict(attributes=dict(POSITION=G.acc(P, "VEC3", 5126, min=[float(v) for v in P.min(0)], max=[float(v) for v in P.max(0)]), NORMAL=G.acc(N[I[k]].astype(np.float32), "VEC3", 5126)), material=len(G.j["materials"]) - 1))
    G.save(dst); return dst
FURN = {"bed": (1.8, 2.1), "nightstand": (.5, .42), "armchair": (.85, .85), "sofa": (2.2, .9), "table6": (2., 1.), "desk": (1.5, .7), "wardrobe": (1.8, .6), "wc": (.4, .68), "lavatory": (.9, .5), "shower": (1., 1.), "counter": (3., .62), "island": (2.2, .95), "shelving": (1.8, .36), "bench": (1.5, .42), "seat": (.48, .5), "coffee": (.9, .9), "hearth": (1.6, .6), "tub": (.8, 1.7), "workbench": (2.2, .8), "growbench": (2., .8), "washer": (.62, .62), "rug": (2.4, 1.7), "planter": (.5, .5), "cushion": (.5, .5), "treatment-table": (.75, 1.95), "sauna-bench": (2.2, 1.), "rest-lounger": (.7, 1.9)}
def furniture(kind, level, dst, textured):
    import furniture as FU; from geom import G
    if dst.exists(): return dst
    dst.parent.mkdir(parents=True, exist_ok=True); bl.reset(); g = G().at("f"); w, d = FURN[kind]; FU.KIND[kind](g, w, d, FU.HEIGHT[kind], level); o = bl.mesh("furniture-" + kind, g.groups["f"], "1k", textured, lift=0.); bl.export([o], dst); return dst
SPOTS = {"ribs", "spire", "pool", "shell", "gate", "anchor", "stag", "tide-door"}
def items():
    X = json.loads; seen = {}
    for w in ("skysea", "earth", "plants"):
        for f in X((W / f"worlds/{w}.json").read_text())["files"]:
            p = W / "worlds" / f["family"] / f["id"] / f["file"]; k = (f["family"], f["id"]); it = seen.setdefault(k, dict(id=f["id"] if k != ("sky-sea", "skysea-stag") else "skysea-waiting-stag", family=f["family"], world={"skysea": "Sky Sea"}.get(w, "Living Earth"), name=f.get("name"), note=f.get("note"), rig=bool(f.get("clips")), lods={}, source=f"lemuria-worlds/app/src/worlds/{ {'skysea': 'skysea'}.get(w, 'living-earth')} (called by worlds-export.ts)", licence="original to Lemuria", kind="landscape" if f["id"].endswith("-land") else "place" if f["family"] == "sky-sea" and f["id"].split("-", 1)[1] in SPOTS else "")); it["lods"][f["lod"]] = p
    yield from seen.values()
    beasts = {"unicorn", "dawn", "night", "deer", "fox", "jaguar", "otter"}
    for p in sorted((W / "dream/models/game").glob("*.glb")): yield dict(id="dream-" + p.stem, family="characters" if p.stem in beasts else "infinite-dream", world="Infinite Dream", rig=p.stem in beasts, lods={0: W / "dream/models/cinematic" / p.name, 1: p}, source="lemuria-worlds/app/src/worlds/infinite-dream (scripts/dream-export.mjs)", licence="original to Lemuria")
    man = X((R / "wt-celestial/assets/source/celestial/scene-manifest.json").read_text()); cb = celestial_book()
    for I in man["islands"]: yield dict(id="celestial-" + I["id"], family="celestial-kingdom", world="Celestial Kingdom", name=f"{I['name']}: {I['what']}", lods={0: CEL / I["near"], 1: CEL / I["far"]}, book=cb, kind="place", marks=I["marks"], source="lemuria-worlds@worlds/L75-05-celestial-kingdom assets/source/celestial", licence="original to Lemuria; surfaces from CC0 photographs, see sources.json")
    for n in ("bridges", "continents", "traveller"): yield dict(id="celestial-" + n, family="characters" if n == "traveller" else "celestial-kingdom", world="Celestial Kingdom", lods={0: CEL / f"{n}.glb"}, book=cb, kind="place" if n != "traveller" else "", note="jointed parts moved by the world's code; no clips in the file" if n == "traveller" else None, source="lemuria-worlds@worlds/L75-05-celestial-kingdom assets/source/celestial", licence="original to Lemuria")
    for f, L in (("props", "globe kite merkaba mirror needle seed spanpiece tablet orbit0 orbit1 orbit2 orbit3 ring0 ring1 ring2 solid0 solid1 solid2 solid3 solid4".split()), ("flora", "bed blossom crown cypress tree tuft".split())):
        for n in L: yield dict(id=f"celestial-{f[:-1] if f == 'props' else 'plant'}-{n}", family="celestial-kingdom", world="Celestial Kingdom", lods={0: ("split", CEL / f"{f}.glb", n), **({1: ("split", CEL / f"{f}.glb", n + "-far")} if f == "flora" else {})}, book=cb, source="lemuria-worlds@worlds/L75-05-celestial-kingdom assets/source/celestial", licence="original to Lemuria")
    S = "lemuria-worlds@worlds/L75-02-lost-star-calendar assets/source/star-calendar"; HOLD = "No Maya reader has seen the text in this world yet; its own notes ask for that before release"
    for p in sorted((CAL / "glb").glob("*_1.glb")): z = p.stem[:-2]; yield dict(id="starcalendar-" + z, family="portals" if z == "portal" else "lost-star-calendar", world="The Lost Star Calendar", lods={0: p, 1: p.with_name(z + "_0.glb")}, book=STAR, kind="place", source=S, licence="original to Lemuria; surfaces from CC0 photographs, see sources.lock.json", hold=HOLD)
    j, _ = validate.glb(CAL / "glb/props.glb"); yield from (dict(id="starcalendar-prop-" + n["name"].replace("_", "-").lower(), family="instruments" if n["name"] == "chime" else "portals" if n["name"] in ("portal_ring", "star_door") else "lost-star-calendar", world="The Lost Star Calendar", lods={0: ("split", CAL / "glb/props.glb", n["name"])}, book=STAR, source=S, licence="original to Lemuria", hold=HOLD) for n in j["nodes"])
    for p in sorted((LYRA / "characters").glob("*.glb")): yield dict(id="lyra-being-" + p.stem, family="characters", world="Lyra", rig=True, lods={0: p}, source="black-mountain-spatial@l75-10/lyra-assets masters/characters; lemuria-worlds assets/source/lyra/people.py", licence="original to Lemuria")
    M = R / "lw/assets/export/worlds/masterworks"; T = "lemuria-worlds temple generator; cut out of the finished temple, not remade"
    yield dict(id="instrument-resonance-gong", family="instruments", world="Temple of Resonance", lods={0: ("cut", M / "temple-of-resonance.glb", (-1.4, -.05, -4.6), (1.4, 3.4, -3.1))}, source=T, licence="original to Lemuria", note="the seven L71-02 gongs and bowls are still missing; this is the one inside the L71-01 temple")
    yield dict(id="instrument-resonance-bowls", family="instruments", world="Temple of Resonance", lods={0: ("cut", M / "temple-of-resonance.glb", (-2.4, .025, -2.6), (1.5, 1.2, -1.6))}, source=T, licence="original to Lemuria")
    LW = R / "lw/assets/export"; AV = {"aarav": "Microsoft Rocketbox, MIT", "ananya": "Microsoft Rocketbox, MIT", "lemurian-linen-feminine": "see ROCKETBOX-LICENSE.txt and assets/LICENSES.md in lemuria-worlds", "lemurian-linen-masculine": "see ROCKETBOX-LICENSE.txt and assets/LICENSES.md in lemuria-worlds"}
    for n, l in AV.items(): yield dict(id="avatar-" + n, family="characters", world="Black Mountain", rig=True, lods={0: LW / f"assets/avatars/{n}.glb"}, source="lemuria-worlds npm run assets", licence=l)
    for n in ("cow", "dog", "donkey", "goat", "horse", "horse-ridden"): yield dict(id="animal-" + n, family="characters", world="Living Earth", rig=True, lods={0: LW / f"assets/life/{n}.glb"}, source="lemuria-worlds npm run assets", licence="third party; see LICENSE.txt and HORSE-LICENSE.txt in lemuria-worlds assets/life")
    for p in sorted((LW / "worlds/seven-worlds").glob("*.glb")): yield dict(id="seven-" + p.stem, family="seven-worlds", world="Seven Worlds", lods={0: LW / "worlds/detail" / p.name, 1: p}, kind="place", source="lemuria-worlds npm run assets", licence="original to Lemuria")
    yield dict(id="lyra-aurelia-city", family="lyra", world="Lyra", lods={0: LYRA / "plain/city.glb"}, kind="place", source="black-mountain-spatial@l75-10/lyra-assets runtime, unpacked by unpack.mjs", licence="original to Lemuria", note="Blender master: masters/lyra-aurelia.blend on the same branch")
    yield dict(id="lyra-ground", family="lyra", world="Lyra", lods={0: LYRA / "plain/ground.glb"}, kind="landscape", source="black-mountain-spatial@l75-10/lyra-assets runtime", licence="original to Lemuria")
    for k in FURN: yield dict(id="furniture-" + k, family="furniture", world="Lemuria", lods={0: ("furniture", k, 0), 1: ("furniture", k, 1)}, source="l74-03/factory/furniture.py", licence="original to Lemuria; surfaces CC0 (Poly Haven)", new=True)
def one(it, out, px=480, spp=14):
    t0 = time.time(); aid = it["id"]; D = out / it["family"] / aid; D.mkdir(parents=True, exist_ok=True); files, err = {}, {}; rec = lambda p, **k: dict(file=p.name, bytes=p.stat().st_size, sha256=sha(p), **k); L = {}
    for k, v in it["lods"].items():
        if isinstance(v, tuple): v = {"split": lambda a, n: split(a, n, TMP / it["family"] / f"{aid}-{k}.glb"), "cut": lambda a, b, c: cut(a, b, c, TMP / it["family"] / f"{aid}-{k}.glb"), "furniture": lambda a, n: furniture(a, n, TMP / "furniture" / f"{aid}-{k}.glb", n == 0)}[v[0]](*v[1:])
        L[k] = Path(v)
    for k, v in L.items(): e, i = validate.check_glb(v, "x"); e and err.update({f"lod{k}": sorted(set(e))}); p = D / (aid + (f"-lod{k}" if k else "") + ".glb"); p.write_bytes(v.read_bytes()); files["runtime" if not k else f"lod{k}"] = rec(p, triangles=i["tri"], draws=i["draws"], images=len(i["j"].get("images", [])), unchanged=True)
    main = D / (aid + ".glb"); j0, _ = validate.glb(main); show = main
    if it.get("book"): h = D / f"{aid}-hero.glb"; n = dress(L[0], h, it["book"]); _, i = validate.check_glb(h, "x"); files["hero"] = rec(h, triangles=i["tri"], draws=i["draws"], surfaces=n, images=len(i["j"].get("images", []))); show = h
    clips = [a.get("name") for a in j0.get("animations", [])]; joints = max([len(s["joints"]) for s in j0.get("skins", [])], default=0); s = bl.reset(); bpy.ops.import_scene.gltf(filepath=str(show)); A = bl.coll("Asset"); ob = [o for o in s.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
    for o in list(s.objects): [c.objects.unlink(o) for c in o.users_collection]; (A if o.type != "MESH" or o in ob else bl.coll("Helpers")).objects.link(o)
    for o in s.objects:
        if o.type == "MESH" and o not in ob: o.hide_render = o.hide_viewport = True
    bpy.context.view_layer.update(); P = []
    for o in ob:
        if len(o.data.vertices): V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); P.append(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    P = np.vstack(P); lo, hi = P.min(0), P.max(0); tri = files["runtime"]["triangles"]; mv = np.linalg.norm(hi - lo)
    def light(ratio, name, collision=False):
        c = []
        for o in ob: q = o.copy(); q.data = o.data.copy(); q.modifiers.clear(); q.parent = None; q.matrix_world = o.matrix_world.copy(); s.collection.objects.link(q); c.append(q)
        for o in s.objects: o.select_set(False)
        for q in c: q.select_set(True)
        bpy.context.view_layer.objects.active = c[0]; len(c) > 1 and bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; q.name = name; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if collision: w = q.modifiers.new("w", "WELD"); w.merge_threshold = max(.002, mv * .002)
        if ratio < 1: d = q.modifiers.new("d", "DECIMATE"); d.ratio = ratio
        dg = bpy.context.evaluated_depsgraph_get(); q.data = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); q.modifiers.clear(); return q
    if 1 not in L and tri > 600 and not it.get("rig"): q = light(.3, aid + "-lod1"); w = D / f"{aid}-lod1.glb"; bl.export([q], w); _, i = validate.check_glb(w, "x"); files["lod1"] = rec(w, triangles=i["tri"], draws=i["draws"], reduced_from="runtime"); bpy.data.objects.remove(q)
    if it.get("rig"): files["collision"] = None; capsule = dict(radius_m=round(float(min((hi - lo)[:2]) / 2), 2), height_m=round(float(hi[2] - max(lo[2], 0)), 2))
    else:
        want = 6000 if it.get("kind") == "place" else 60000 if it.get("kind") == "landscape" else 400; q = light(min(1, want / max(tri, 1)), "collision", True); q.data.calc_loop_triangles(); V = np.array([v.co for v in q.data.vertices]); I = np.array([t.vertices[:] for t in q.data.loop_triangles]); Q = V[I].reshape(-1, 3); files["collision"] = solid(D / f"{aid}-collision.glb", np.c_[Q[:, 0], Q[:, 2], -Q[:, 1]], "collision"); capsule = None; [c.objects.unlink(q) for c in q.users_collection]; bl.coll("Collision").objects.link(q); q.hide_render = q.hide_viewport = True
    for o in ob: E.part_twins(o) if not it.get("rig") else 0
    a, b = np.percentile(P, .5, 0), np.percentile(P, 99.5, 0); c = (a + b) / 2; r = max(np.linalg.norm(b - a) / 2, .05); az = math.radians(-58); d = r * 3.1; eye = c + d * np.array([math.cos(az) * .94, math.sin(az) * .94, .34 if it.get("kind") != "landscape" else .7]); s.world = bl.world(True); l = bpy.data.lights.new("sun_day", "SUN"); l.energy = 2.6; l.angle = .02; l.color = (1, .94, .84); o = bpy.data.objects.new("sun_day", l); o.rotation_euler = (math.radians(50), 0, az + math.pi / 2 - .7); bl.coll("DayRig").objects.link(o)
    cam = bl.camera("cam_day", eye, c, 50); cam.data.clip_end = d * 20; cam.data.clip_start = d / 200; s.camera = cam; s["asset_id"] = aid; s["source_sha256"] = sha(L[0]); bpy.ops.file.pack_all(); f = D / f"{aid}.blend"; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True); files["master"] = rec(f)
    if it.get("kind") not in ("place", "landscape"):
        bpy.ops.mesh.primitive_plane_add(size=r * 60, location=(c[0], c[1], a[2] - .002)); g = bpy.context.object; m = bpy.data.materials.new("render_floor"); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.42, .39, .33, 1); g.data.materials.append(m)
    w = D / f"{aid}-day.webp"; bl.render(cam, w, px, px * 3 // 4, spp); files["thumb_day"] = rec(w); p0 = [q for m in j0["meshes"] for q in m["primitives"]]
    (D / f"{aid}.json").write_text(json.dumps(dict(schema="lemuria-l78-object/1", id=aid, family=it["family"], world=it["world"], name=it.get("name"), kind=it.get("kind") or "object", source=it["source"], source_sha256=sha(L[0]), design="new arrangement of L74 parts" if it.get("new") else "unchanged", licence=it["licence"], note=it.get("note"), hold=it.get("hold"), marks=it.get("marks"), size_m=[round(float(v), 2) for v in (hi - lo)[[0, 2, 1]]], uvs=all("TEXCOORD_0" in q["attributes"] for q in p0), colour="image textures" if files.get("hero", files["runtime"]).get("images") else "vertex colours" if any("COLOR_0" in q["attributes"] for q in p0) else "plain materials", rig=dict(needed=bool(it.get("rig")), joints=joints, clips=clips, capsule=capsule), file_errors=err, files={k: v for k, v in files.items() if v}, seconds=round(time.time() - t0, 1)), indent=1)); return f"ok   {aid} {time.time() - t0:.0f}s {tri} {err or ''}"
if __name__ == "__main__":
    a = sys.argv; out = Path(a[1]); rx = a[a.index("--only") + 1] if "--only" in a else "."; L = [i for i in items() if re.search(rx, i["family"] + "/" + i["id"])]; assert len({i["id"] for i in L}) == len(L); L = L[int(a[2])::int(a[3])]; print(len(L), flush=True)
    for it in L:
        if "--force" not in a and (out / it["family"] / it["id"] / (it["id"] + ".json")).exists(): continue
        try: print(one(it, out), flush=True)
        except Exception as x: import traceback; print("FAIL", it["id"], repr(x), traceback.format_exc().splitlines()[-4:-1], flush=True)
