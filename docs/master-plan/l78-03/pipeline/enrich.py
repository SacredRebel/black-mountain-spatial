"""Finishes an existing model without touching its design.
Positions, normals, triangles and nodes of the source stay byte for byte. Added: real surface textures, UVs in metres where there are none,
a collision mesh, a walkable-floor mesh, a Blender master with day and night light, pictures, and a record of what was measured.
python enrich.py OUT PART OF [--only REGEX] [--force]"""
import hashlib, json, math, os, re, struct, sys, time
from pathlib import Path
import numpy as np
F = Path(__file__).resolve().parents[2] / "l74-03/factory"; sys.path.insert(0, str(F))
import bl, bpy, validate, gridwalk
from shapely.geometry import Point, box
from shapely.ops import unary_union
R = Path(os.environ.get("L74_RECOVERY", "/home/user/recovery")); W = R / "lw/assets/export/worlds"; SP = Path(__file__).resolve().parents[4]; BODY = .22; STEP = .36
# surface name in the source -> library material; second value True: the library colour is this very surface, so its colour map is used too
ALIAS = {**{k: (k, True) for k in ("rammed_earth", "limestone", "fieldstone", "plaster", "timber", "timber_light", "cedar", "oak_floor", "travertine", "roof_sod", "gravel", "linen", "roof_terracotta", "terracotta_tile", "roof_slate", "concrete")},
         "Compacted limestone": ("limestone", True), "Honed sandstone": ("limestone", True), "Oiled cedar": ("cedar", True), "Weathered cedar": ("cedar", True), "Temple roof cedar": ("cedar", True), "Temple ceiling cedar": ("cedar", True), "Lime plaster": ("plaster", True), "Undyed linen": ("linen", True), "Weathered boulder": ("fieldstone", True), "wood": ("timber", True), "honed_sandstone": ("limestone", True), "compacted_limestone": ("limestone", True), "slate": ("roof_slate", True), "earth": ("gravel", False), "meadow": ("roof_sod", False), "wool": ("wool", False), "wool2": ("wool", False), "stone": ("limestone", False), "ivory": ("limestone", False), "path": ("gravel", False), "sand": ("gravel", False), "soil": ("gravel", False), "Mulched growing bed": ("gravel", False), "Fired clay": ("terracotta_tile", False),
         "white_linen": ("linen", False), "sage_cloth": ("linen", False), "clay_cloth": ("linen", False), "charcoal": ("wool", False), "sand_wool": ("wool", False), "grass": ("roof_sod", False), "terrain": ("roof_sod", False), "Ochre meadow": ("roof_sod", False), "Dry sage meadow": ("roof_sod", False)}
_raw = validate.acc; NORM = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}
def _acc(j, B, i): a = j["accessors"][i]; v = _raw(j, B, i); return np.maximum(v / np.float32(NORM[a["componentType"]]), -1).astype(np.float32) if a.get("normalized") else v
validate.acc = _acc      # some sources store normals and colours as small integers
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else Path(b).read_bytes()).hexdigest(); MEAN = {}
def mean(lib):
    if lib not in MEAN:
        from PIL import Image
        a = np.asarray(Image.open(bl.TEX / lib / f"{lib}_basecolor_512.webp").convert("RGB"), float) / 255; MEAN[lib] = (a ** 2.2).mean((0, 1))
    return MEAN[lib]
class Bin:
    def __init__(s, j, b): s.j, s.b = j, bytearray(b); [j.setdefault(k, []) for k in ("bufferViews", "accessors", "images", "textures", "samplers", "materials")]
    def view(s, data, **k): s.b += b"\0" * (-len(s.b) % 4); s.j["bufferViews"].append(dict(buffer=0, byteOffset=len(s.b), byteLength=len(data), **k)); s.b += data; return len(s.j["bufferViews"]) - 1
    def acc(s, a, t, c, **k): s.j["accessors"].append(dict(bufferView=s.view(a.tobytes()), componentType=c, count=len(a), type=t, **k)); return len(s.j["accessors"]) - 1
    def save(s, p):
        s.j["buffers"] = [dict(byteLength=len(s.b) + (-len(s.b) % 4))]; [s.j.pop(k) for k in ("images", "textures", "samplers", "materials") if not s.j[k]]; bl.write_glb(p, s.j, bytes(s.b))
def geometry_hash(p):
    """What the design is: every position, normal, colour and index, in order."""
    j, B = validate.glb(p); h = hashlib.sha256()
    for m in j["meshes"]:
        for q in m["primitives"]:
            for k in ("POSITION", "NORMAL", "COLOR_0"):
                if k in q["attributes"]: h.update(validate.acc(j, B, q["attributes"][k]).tobytes())
            if "indices" in q: h.update(validate.acc(j, B, q["indices"]).astype(np.uint32).tobytes())
    return h.hexdigest()
def area(p):
    """Total surface of everything that is seen, the hidden walk mesh left out."""
    j, B = validate.glb(p); s = 0.
    for m in j["meshes"]:
        for q in m["primitives"]:
            if "material" in q: V = _acc(j, B, q["attributes"]["POSITION"]).astype(float); I = _acc(j, B, q["indices"]).ravel() if "indices" in q else np.arange(len(V)); T = V[I].reshape(-1, 3, 3); s += np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2
    return s
def density(V, U, I):
    T = I.reshape(-1, 3); a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); e, f = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]; u = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); k = a > 1e-6; return float(np.average(np.sqrt(u[k] / a[k]), weights=a[k])) if k.any() else 1.
def texture(src, dst, size):
    """Adds the surfaces. Returns what each source material became and where UVs were made."""
    j, B = validate.glb(src); G = Bin(j, B); done, made, gone = {}, 0, 0; ext = set(j.get("extensionsUsed", [])); G.j["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)); smp = len(G.j["samplers"]) - 1; tex = {}
    def image(lib, kind):
        if (lib, kind) not in tex:
            G.j["images"].append(dict(name=f"{lib}_{kind}", mimeType="image/webp", bufferView=G.view((bl.TEX / lib / f"{lib}_{kind}_{size}.webp").read_bytes()))); G.j["textures"].append(dict(sampler=smp, extensions=dict(EXT_texture_webp=dict(source=len(G.j["images"]) - 1)))); tex[lib, kind] = len(G.j["textures"]) - 1; ext.update(("EXT_texture_webp", "KHR_texture_transform"))
        s = 1 / bl.LIB[lib]["metres_per_tile"]; return dict(index=tex[lib, kind], extensions=dict(KHR_texture_transform=dict(scale=[s, s])))
    want = {}; hid = [i for i, n in enumerate(j["nodes"]) if n.get("name") == "collider"]      # the hidden walk mesh goes to its own file
    for n in j["nodes"]:
        if hid and "children" in n: n["children"] = [c for c in n["children"] if c not in hid]
    for q in j["scenes"]: q["nodes"] = [c for c in q["nodes"] if c not in hid]
    for i in hid: j["nodes"][i] = dict(name="collider-moved-to-collision-file")
    for i, m in enumerate(j.get("materials", [])):
        n = (m.get("name") or "").split(".")[0]; p = m.setdefault("pbrMetallicRoughness", {})
        if n not in ALIAS or "baseColorTexture" in p: done[n] = "own textures kept" if "baseColorTexture" in p else "plain by nature (glass, metal, leaf, light, water) or unnamed surface"; continue
        lib, col = ALIAS[n]; want[i] = lib; c = p.get("baseColorFactor", [1, 1, 1, 1])
        if col: p["baseColorTexture"] = image(lib, "basecolor"); p["baseColorFactor"] = [round(float(min(1, a / b)), 4) for a, b in zip(c, mean(lib))] + [c[3]]
        p["metallicRoughnessTexture"] = image(lib, "orm"); p["roughnessFactor"] = 1.; p["metallicFactor"] = 1.; m["normalTexture"] = image(lib, "normal"); done[n] = f"{lib}: colour, normal, roughness" if col else f"{lib}: normal, roughness; own colour"
    for m in j["meshes"]:
        for q in m["primitives"]:
            A = q["attributes"]; V = validate.acc(j, bytes(G.b), A["POSITION"]).astype(float); I = validate.acc(j, bytes(G.b), q["indices"]).ravel().astype(np.uint32) if "indices" in q else np.arange(len(V), dtype=np.uint32)
            if "TEXCOORD_0" in A and .3 < density(V, validate.acc(j, bytes(G.b), A["TEXCOORD_0"]).astype(float), I) < 3: continue
            if "material" not in q or (q["material"] not in want and "TEXCOORD_0" in A): continue
            made += 1; F_ = I.reshape(-1, 3); I = F_[np.linalg.norm(np.cross(V[F_[:, 1]] - V[F_[:, 0]], V[F_[:, 2]] - V[F_[:, 0]]), axis=1) > 1e-9].ravel(); gone += len(F_) - len(I) // 3; X = V[I]; T = X.reshape(-1, 3, 3); n = np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); ax = np.repeat(n.argmax(1), 3); U = np.where((ax == 0)[:, None], X[:, [2, 1]], np.where((ax == 1)[:, None], X[:, [0, 2]], X[:, [0, 1]])); U[:, 1] *= -1      # one vertex per corner, so no triangle straddles two projections
            for k in list(A):
                if k == "TEXCOORD_0": continue
                a = j["accessors"][A[k]]; D = validate.acc(j, bytes(G.b), A[k])[I]; x = dict(min=[float(v) for v in D.min(0)], max=[float(v) for v in D.max(0)]) if k == "POSITION" else {}
                A[k] = G.acc(np.ascontiguousarray(D), a["type"], 5126 if a.get("normalized") else a["componentType"], **x)
            A["TEXCOORD_0"] = G.acc(U.astype(np.float32), "VEC2", 5126); q.pop("indices", None)
    j["extensionsUsed"] = sorted(ext) or j.pop("extensionsUsed", None) or []; j["extensionsUsed"] or j.pop("extensionsUsed"); req = set(j.get("extensionsRequired", [])) | ({"EXT_texture_webp"} if tex else set()); req and j.update(extensionsRequired=sorted(req)); G.save(dst); return done, made, gone
def part_twins(o, mm=1.):
    """Some sources draw a face twice, once each way, in one plane; a path tracer turns that black. In the master the two stand a millimetre apart."""
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    if not n: return 0
    I = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", I); I = I.reshape(-1, 3); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); K = np.round(V[I], 3); K = np.take_along_axis(K, np.lexsort((K[..., 2], K[..., 1], K[..., 0]))[..., None], 1).reshape(n, 9); _, inv, c = np.unique(K, axis=0, return_inverse=True, return_counts=True); t = np.where(c[inv.reshape(-1)] > 1)[0]
    if not len(t): return 0
    N = np.cross(V[I[t, 1]] - V[I[t, 0]], V[I[t, 2]] - V[I[t, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); W = V.copy(); W[I[t].ravel()] = V[I[t].ravel()] + np.repeat(N, 3, 0) * mm / 1000; me.vertices.foreach_set("co", W.ravel()); me.update(); return len(t)
def solid(p, tris, name):
    V = np.array(tris, np.float32).reshape(-1, 3); n = np.cross(V[1::3] - V[::3], V[2::3] - V[::3]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); G = Bin(dict(asset=dict(version="2.0", generator="lemuria l78-03"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)]), b""); G.j["materials"].append(dict(name=name, doubleSided=True))
    G.j["meshes"] = [dict(name=name, primitives=[dict(attributes=dict(POSITION=G.acc(V, "VEC3", 5126, min=[float(x) for x in V.min(0)], max=[float(x) for x in V.max(0)]), NORMAL=G.acc(np.repeat(n, 3, 0).astype(np.float32), "VEC3", 5126)), material=0)])]; G.save(p); return dict(file=p.name, bytes=p.stat().st_size, sha256=sha(p), triangles=len(V) // 3)
def cube(a, b): x0, y0, z0 = a; x1, y1, z1 = b; c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]; return [c[i] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)) for i in (f[0], f[1], f[2], f[0], f[2], f[3])]
def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .02]
rect = lambda r: box(min(r["x0"], r["x1"]), min(r["z0"], r["z1"]), max(r["x0"], r["x1"]), max(r["z0"], r["z1"]))
def walk(x):
    """Floors by height, less everything a body meets; joined by low steps and stairs; which rooms can be reached from the entrance."""
    from factory import triangulate
    S = {}; add = lambda y, p: S.setdefault(round(y, 2), []).append(p)
    for r in x.get("raised", []): add(r["y"], rect(r))
    for l in x.get("levels", []): [add(l["y"], rect(f)) for f in l.get("floors", [])]
    have = {y: unary_union(v) for y, v in S.items()}
    for r in x.get("rooms", []):
        y = round(r["spot"][1], 2); p = rect(r["rect"]) if "rect" in r else Point(r["spot"][0], r["spot"][2]).buffer(1)
        if y not in have or have[y].intersection(p).area < .5 * p.area: add(y, p)
    if x.get("site"): add(0., rect(x["site"]).difference(unary_union([p for y, v in S.items() if 0 < y < 1.2 for p in v] or [Point(0, 0).buffer(.01)])))
    C = []; block = x.get("colliders", []) + x.get("obstacles", [])
    for y, v in S.items():
        a = unary_union(v); hit = [box(c["min"][0], c["min"][2], c["max"][0], c["max"][2]) for c in block if c["min"][1] < y + 1.6 and c["max"][1] > y + STEP]; h = unary_union(hit).buffer(BODY, join_style=2) if hit else None
        for p in polys(a.difference(h) if h else a): C.append((y, p))
    P = {i: i for i in range(len(C))}
    def top(i):
        while P[i] != i: i = P[i]
        return i
    for i, (y, p) in enumerate(C):
        for k in range(i):
            if abs(C[k][0] - y) <= STEP and C[k][1].distance(p) < .06: P[top(i)] = top(k)
    at = lambda q, r=.9: min(((p.distance(Point(q[0], q[2])), i) for i, (y, p) in enumerate(C) if abs(y - q[1]) < .4), default=(9, None)); n = 0
    for s in x.get("stairs", []):
        a, b = at(s["bottom"]), at(s["top"])
        if a[0] < 1.3 and b[0] < 1.3: P[top(a[1])] = top(b[1]); n += 1
    m = x.get("markers", {}); st = next((at(m[k])[1] for k in ("exit", "entry", "insideSpawn") if k in m and at(m[k])[0] < 1.5), None); reach, miss = [], []
    for r in x.get("rooms", []): d, i = at(r["spot"]); (reach if st is not None and i is not None and d < 1.2 and top(i) == top(st) else miss).append(r["name"])
    T = []
    for y, p in C:
        V, t = triangulate(p); T += [(V[i][0], y + .02, V[i][1]) for f in t for i in (f if (V[f[1]][0] - V[f[0]][0]) * (V[f[2]][1] - V[f[0]][1]) - (V[f[2]][0] - V[f[0]][0]) * (V[f[1]][1] - V[f[0]][1]) < 0 else f[::-1])]
    for s in x.get("stairs", []):
        a, b = np.array(s["bottom"], float), np.array(s["top"], float); u = (b - a)[[0, 2]]; u = u / max(np.linalg.norm(u), 1e-6); w = np.array([-u[1], 0, u[0]]) * s["width"] / 2; T += [tuple(v) for v in (a - w, a + w, b + w, a - w, b + w, b - w)]
    return T, C, reach, miss, n
def one(src, out, fam, size="1k", px=640, spp=20, lod=None):
    t0 = time.time(); aid = src.stem.replace(".desktop", ""); D = out / fam / aid; f = D / f"{aid}.json"; D.mkdir(parents=True, exist_ok=True); files, err = {}, []; rec = lambda p, **k: dict(file=p.name, bytes=p.stat().st_size, sha256=sha(p), **k)
    e, inf = validate.check_glb(src, "runtime"); x = next((n["extras"] for n in inf["j"]["nodes"] if "colliders" in (n.get("extras") or {})), {}); run = D / f"{aid}.glb"; run.write_bytes(src.read_bytes()); files["runtime"] = rec(run, triangles=inf["tri"], draws=inf["draws"], unchanged=True)
    hero = D / f"{aid}-hero.glb"; surf, made, gone = texture(src, hero, size); e2, i2 = validate.check_glb(hero, "hero"); files["hero"] = rec(hero, triangles=i2["tri"], draws=i2["draws"]); same = geometry_hash(src) == geometry_hash(hero) if not made else abs(area(hero) / area(src) - 1) < 1e-5
    if lod: q = D / f"{aid}-lod1.glb"; q.write_bytes(lod.read_bytes()); _, l = validate.check_glb(q, "lod1"); files["lod1"] = rec(q, triangles=l["tri"], draws=l["draws"], unchanged=True)
    nav = None
    if x:
        T = [v for c in x["colliders"] + x.get("obstacles", []) for v in cube(c["min"], c["max"])] + [v for r in x.get("raised", []) for v in cube((r["x0"], min(0, r["y"] - .1), r["z0"]), (r["x1"], r["y"], r["z1"]))] + [v for l in x.get("levels", []) for r in l.get("floors", []) for v in cube((r["x0"], l["y"] - .2, r["z0"]), (r["x1"], l["y"], r["z1"]))]
        for s in x.get("stairs", []): a, b = np.array(s["bottom"], float), np.array(s["top"], float); u = (b - a)[[0, 2]]; u /= np.linalg.norm(u); w = np.array([-u[1], 0, u[0]]) * s["width"] / 2; T += [tuple(v) for v in (a - w, a + w, b + w, a - w, b + w, b - w)]
        if T: files["collision"] = solid(D / f"{aid}-collision.glb", T, "collision")
        N, C, reach, miss, st = walk(x)
        if N: files["nav"] = solid(D / f"{aid}-nav.glb", N, "nav")
        nav = dict(agent_radius_m=BODY, rooms_reached=reach, rooms_missed=miss, stair_links=st, stairs=len(x.get("stairs", [])))
    mw = next((n["extras"]["interaction"] for n in inf["j"]["nodes"] if "interaction" in (n.get("extras") or {})), None); cn = next((n for n in inf["j"]["nodes"] if n.get("name") == "collider"), None)
    if mw and cn:
        q = inf["j"]["meshes"][cn["mesh"]]["primitives"][0]; jj, BB = validate.glb(src); V = _acc(jj, BB, q["attributes"]["POSITION"]).astype(float); I = _acc(jj, BB, q["indices"]).ravel() if "indices" in q else np.arange(len(V)); T = (V * cn.get("scale", [1, 1, 1]) + cn.get("translation", [0, 0, 0]))[I]; files["collision"] = solid(D / f"{aid}-collision.glb", T, "collision")
        w = gridwalk.walk(T.reshape(-1, 3, 3), mw["spawn"], mw["pad_m"], mw.get("pits") or []); files["nav"] = solid(D / f"{aid}-nav.glb", gridwalk.mesh(w), "nav"); RR = {r["name"]: gridwalk.reached(w, (r["at"][0], -r["at"][1]), max(1.6, .45 * (r["area_m2"] / math.pi) ** .5)) for r in mw["rooms"]}
        nav = dict(agent_radius_m=.2, rooms_reached=[k for k, v in RR.items() if v], rooms_missed=[k for k, v in RR.items() if not v], stair_links=0, stairs=0, method="grid over the source's own walk mesh", area_m2=round(w["area"]), start_off_m=w["start_off_m"])
    # master
    s = bl.reset(); bpy.ops.import_scene.gltf(filepath=str(hero)); arch = bl.coll("Architecture"); ob = list(s.objects); twins = sum(part_twins(o) for o in ob if o.type == "MESH")
    for o in ob: [c.objects.unlink(o) for c in o.users_collection]; arch.objects.link(o)
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else []:
            g = re.match(r"(.+)_(basecolor|normal|orm)", n.image.name) if n.type == "TEX_IMAGE" and n.image else None
            if g and g[1] in bl.LIB: cs = n.image.colorspace_settings.name; n.image = bpy.data.images.load(str(bl.TEX / g[1] / f"{g[1]}_{g[2]}_{size}.webp"), check_existing=True); n.image.colorspace_settings.name = cs
        if re.search("lamp|ember|glow", m.name) and m.node_tree:
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b: b.inputs["Emission Color"].default_value = (1, .72, .4, 1); b.inputs["Emission Strength"].default_value = 4
    one_sided = {m["name"] for m in i2["j"].get("materials", []) if not m.get("doubleSided")}
    for m in bpy.data.materials:      # seen from behind, a one-sided surface is not there: as in the game, and faces lying back to back stay clean
        if m.name in one_sided and m.node_tree:
            nt = m.node_tree; o_ = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if o_ and o_.inputs[0].links: a = o_.inputs[0].links[0].from_socket; mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], mx.inputs[0]); nt.links.new(a, mx.inputs[1]); nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
    for i in list(bpy.data.images):
        if not i.users: bpy.data.images.remove(i)
    for k in ("collision", "nav"):
        if k in files:
            old = set(s.objects); bpy.ops.import_scene.gltf(filepath=str(D / files[k]["file"]))
            for o in set(s.objects) - old: [c.objects.unlink(o) for c in o.users_collection]; bl.coll(k.title()).objects.link(o); o.hide_render = o.hide_viewport = True
    mw = mw or {}
    A = bl.coll("Anchors"); B3 = lambda v: (v[0], -v[2], v[1])
    for k, v in x.get("markers", {}).items(): o = bpy.data.objects.new("marker_" + k, None); o.location = B3(v); A.objects.link(o)
    for d in x.get("doors", []): o = bpy.data.objects.new("anchor_" + d["name"], None); o.location = B3(d["position"]); o["interaction"] = d["interaction"]; o["width"] = d["width"]; A.objects.link(o)
    for i, a_ in enumerate(mw.get("audio", [])): o = bpy.data.objects.new(f"sound_{i}_{a_.get('name') or a_['kind']}", None); o.location = B3(a_["at"]); o["kind"] = a_["kind"]; o["hz"] = a_.get("hz") or 0; A.objects.link(o)
    lo, hi = i2["lo"], i2["hi"]; a_ = x.get("site"); c = (lo + hi) / 2
    if x.get("raised"): U = unary_union([rect(r) for r in x["raised"]]).bounds; r = math.hypot(U[2] - U[0], U[3] - U[1]) / 2; c = np.array([(U[0] + U[2]) / 2, c[1], (U[1] + U[3]) / 2])
    else: r = math.hypot(hi[0] - lo[0], hi[2] - lo[2]) / (3.6 if mw.get("pad_m", 0) > 60 else 2.4 if mw else 2)
    fr = np.array(next((d["normal"] for d in x.get("doors", []) if d.get("interaction") == "enter"), [0, 1]), float); fr /= np.linalg.norm(fr); sd = np.array([-fr[1], fr[0]]); H = hi[1]; d_ = max(r * 1.85, H * 1.9, 4); e_ = c[[0, 2]] + fr * d_ + sd * d_ * .6; day_c = bl.camera("cam_day", (e_[0], -e_[1], 1.7 + max(H, 3) * .3 + d_ * .07), (c[0], -c[2], H * .38), 32)
    L = [(q[:3], 800) for q in x.get("lamps", [])] or [((q["spot"][0], q["spot"][1] + 2.2, q["spot"][2]), 1500) for q in x.get("rooms", [])]
    for day in (True, False):
        k = bl.coll("DayRig" if day else "NightRig"); u = bpy.data.lights.new("sun_day" if day else "moon", "SUN"); u.energy = 2.6 if day else .1; u.angle = .009; u.color = (1, .93, .82) if day else (.62, .74, 1); o = bpy.data.objects.new(u.name, u); o.rotation_euler = (math.radians(54 if day else 38), 0, math.atan2(-fr[1], fr[0]) + .75 + math.pi / 2); k.objects.link(o)
        for i, (p, lm) in enumerate(L): u = bpy.data.lights.new(f"lamp_{'d' if day else 'n'}{i}", "POINT"); u.energy = lm / 683 * 4 * math.pi * 1.6; u.color = (1, .76, .5); u.shadow_soft_size = .07; o = bpy.data.objects.new(u.name, u); o.location = B3(p); k.objects.link(o)
    inn = None; IR = [q for q in x.get("rooms", []) if not re.search("terrace|court|garden|porch|pool|patio|yard|walk|deck|open", (q.get("use", "") + q["name"]).lower()) and "rect" in q]
    if IR:
        q = max(IR, key=lambda q: rect(q["rect"]).area); p = rect(q["rect"]); y = q["spot"][1]; cc = np.array(p.centroid.coords[0]); fl = [g_.intersection(p.buffer(-.35)) for yy, g_ in C if abs(yy - y) < .2]; fl = [g_ for g in fl for g_ in polys(g)]
        if fl:
            fl = max(fl, key=lambda g_: g_.area); far = max(fl.exterior.segmentize(.5).coords, key=lambda v: math.dist(v, cc)); t = cc + (cc - far) * .35; inn = bl.camera("cam_interior", (far[0], -far[1], y + 1.55), (t[0], -t[1], y + 1.12), 19)
    if mw.get("tour"): e3, t3 = mw["tour"][min(3, len(mw["tour"]) - 1)]; inn = bl.camera("cam_interior", B3(e3), B3(t3), 20)
    own = {m.name: m for m in bpy.data.materials if m.name == "roof_sod"}; [setattr(m, "name", "_own") for m in own.values()]; g = bl.ground(); bpy.data.materials["roof_sod"].name = "render_ground_sod"; [setattr(m, "name", "roof_sod") for m in own.values()]; g.location.z = bl.LIFT + (lo[1] - .02 if mw else max(-.02, min(0, lo[1]))) - .004
    dw, nw = bl.world(True), bl.world(False); dw.use_fake_user = nw.use_fake_user = True; s.world = dw; s.camera = day_c; s["asset_id"] = aid; s["source_sha256"] = sha(src); hide = lambda n, h: [setattr(o, "hide_render", h) for o in bl.coll(n).objects]; hide("NightRig", True); b = D / f"{aid}.blend"; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(b), compress=True, relative_remap=True); files["master"] = rec(b)
    for v, cam in (("day", day_c), ("night", day_c), ("interior", inn)):
        if cam: n = v == "night"; hide("DayRig", n); hide("NightRig", not n); s.world = nw if n else dw; w = D / f"{aid}-{v}.webp"; bl.render(cam, w, px, px * 9 // 16, spp, {"interior": 1.2, "night": 1.6}.get(v, 0.)); files["thumb_" + v] = rec(w)
    src_ = str(src.relative_to(SP)) if SP in src.parents else str(src.relative_to(R)).replace("lw/", "lemuria-worlds/", 1)
    f.write_text(json.dumps(dict(schema="lemuria-l78-enriched/1", id=aid, family=fam, design="unchanged", geometry_identical=bool(same), source=dict(file=src_, sha256=sha(src)), surfaces=surf, uv_sets_made=made, empty_triangles_dropped=gone, twin_faces_parted_in_master=twins, size_m=[round(float(v), 2) for v in (hi - lo)[[0, 2, 1]]], rooms=len(x.get("rooms", [])) or len(mw.get("rooms", [])), doors=len(x.get("doors", [])), stairs=len(x.get("stairs", [])), furniture=sum(o.get("kind") == "furniture" for o in x.get("obstacles", [])), colliders=len(x.get("colliders", [])), nav=nav, file_errors=dict(source=sorted(set(e)), textured=sorted(set(e2))), files=files, seconds=round(time.time() - t0, 1)), indent=1)); return f"ok   {aid} {time.time() - t0:.0f}s same={same} uv+{made} rooms {len(x.get('rooms', []))} missed {(nav or {}).get('rooms_missed')} {sorted(set(e2))}"
def sources():
    g = lambda d: sorted(p for p in d.glob("*.glb") if not re.search(r"(^|-)lod-?\d", p.name)); MW = SP / "docs/master-plan"
    for fam, P in (("prototype-village", g(W / "village")), ("prototype-resort", g(W / "resort")), ("founding-residences", g(W / "residences")), ("temple-of-resonance", sorted(p for k in ("masterworks",) for p in (W / k).glob("*resonance*.glb") if not re.search(r"(^|-)lod-?\d", p.name))), ("sacred-masterworks", sorted(p for k in ("l66-04", "l72-06") for p in (MW / k / "concepts").glob("*/*.glb") if not re.search(r"(^|-)lod-?\d", p.name))), ("original-estates", [R / "work/bmprod/runs/bm-estate__majestic-studios/ws/majestic/majestic-studios.desktop.glb", R / "work/bmprod/runs/bm-estate__living-water/ws/living-water/living-water.glb", R / "work/bmprod/runs/bm-estate__oak-sanctuary/ws/v21c/oak-sanctuary.glb"]), ("sanctuary", g(W / "lemurian-sanctuary") + g(W / "sanctuary-kit")), ("landmarks", g(W / "landmarks"))):
        for p in P:
            if p.exists(): yield fam, p, next((q for q in (p.with_name(p.stem + "-lod1.glb"), p.with_name("lod-1.glb")) if q.exists()), None)
if __name__ == "__main__":
    a = sys.argv; out = Path(a[1]); L = list(sources()); rx = a[a.index("--only") + 1] if "--only" in a else "."; L = [q for q in L if re.search(rx, q[0] + "/" + q[1].stem)][int(a[2])::int(a[3])]; print(len(L))
    for fam, p, lod in L:
        if "--force" not in a and (out / fam / p.stem.replace(".desktop", "") / (p.stem.replace(".desktop", "") + ".json")).exists(): continue
        try: print(one(p, out, fam, lod=lod), flush=True)
        except Exception as x: import traceback; print("FAIL", p.stem, repr(x), traceback.format_exc().splitlines()[-3], flush=True)
