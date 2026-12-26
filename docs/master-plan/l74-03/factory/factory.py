"""One asset, end to end.  python factory.py KIND REF OUT [--views day,night,interior] [--size 1k] [--px 640]
Writes <id>.blend, <id>-hero.glb, <id>.glb, <id>-lod1.glb, <id>-collision.glb, <id>-nav.glb, <id>.json and thumbnails."""
import argparse, hashlib, json, math, os, sys, time
from pathlib import Path
import numpy as np
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).parent))
import assemble, bl, ir
from geom import G, polys, triangulate
import bpy

LIFT = bl.LIFT; W3 = lambda p: [round(float(p[0]), 3), round(float(p[2]) + LIFT, 3), round(-float(p[1]), 3)]; r3 = lambda x: round(float(x), 3)
CANON = {"earth_plaster": "plaster", "ceramic": "plaster", "linen": "linen", "wool": "linen", "leather": "timber", "cedar": "timber", "oak_floor": "timber_light", "travertine": "limestone", "concrete": "limestone", "gravel": "limestone", "terracotta_tile": "fieldstone", "steel_dark": "bronze", "painted_steel": "bronze", "copper": "bronze", "mirror": "glass", "polycarbonate": "glass", "leaf": "oak_leaf", "bark": "timber", "roof_metal_dark": "roof_metal", "roof_slate": "roof_metal", "roof_terracotta": "roof_terracotta"}
BUDGET = dict(runtime=(14000, 14, 1.4e6), lod1=(1600, 2, 140e3))
RADIUS = .22

def nav(q, out):
    """Walkable polygons per level for a 0.22 m body, joined through stairs; what the front door reaches, by flood fill."""
    rooms = {r["id"]: r for r in q["rooms"]}; RP = out["RP"]; levels = sorted({0} | {r["level"] for r in q["rooms"]}); comp = []; zl = {l: [r["z"] for r in q["rooms"] if r["level"] == l] or [0.] for l in levels}
    for l in levels:
        z = min(zl[l], key=lambda v: abs(v - 3.6 * l)); fl = [r["_free"] if "_free" in r else RP[r["id"]] for r in q["rooms"] if r["level"] == l and r["solid"] and r["kind"] not in ("lift",)]
        area = unary_union([p.buffer(.01) for p in fl]) if fl else Polygon()
        if l == 0: area = unary_union([unary_union([out["foot"], *out.get("porch", [])]).buffer(1).convex_hull.buffer(3.5).difference(out["pools"]), area])
        ob = []
        for s in out["solids"]:
            w = q["walls"][s["w"]]
            if w["level"] == l and s["z0"] < w["z0"] + 1.9 and s["z1"] > w["z0"] + .25: ob.append(LineString([s["a"], s["b"]]).buffer(max(s["t"], .06) / 2, cap_style=2))
        ob += [f["poly"] for f in out["furniture"] if f["solid"] and rooms[f["room"]]["level"] == l]; ob += [Point(c[:2]).buffer(c[2]) for c in q["columns"] if c[3] <= z + .5 < c[4]]
        if l == 0: ob += [Point(p).buffer(.1) for p in out["posts"]]
        for st in q["stairs"]:
            if st["zs"][0] <= z + .5 < st["zs"][1]: ob.append(st["poly"].buffer(-.05))
        free = area.difference(unary_union(ob).buffer(RADIUS, quad_segs=2)) if ob else area.buffer(-RADIUS); free = free.simplify(.02)
        comp += [dict(level=l, z=z, poly=p) for p in polys(free) if p.area > .05]
    par = list(range(len(comp))); find = lambda i: i if par[i] == i else find(par[i])
    def near(pt, l): D = [(c["poly"].distance(Point(pt)), i) for i, c in enumerate(comp) if c["level"] == l]; D = min(D, default=(9, None)); return D[1] if D[0] < .75 else None
    links = []
    for st in q["stairs"]:
        runs = [s for s in out["stairs"] if s["poly"].intersects(st["poly"])]
        if not runs: continue
        lo, hi = min(runs, key=lambda s: s["bottom"][2]), max(runs, key=lambda s: s["top"][2]); la = min(levels, key=lambda l: abs(min(zl[l]) - st["zs"][0])); lb = min(levels, key=lambda l: abs(min(zl[l]) - st["zs"][1])); ua = np.subtract(lo["bottom"][:2], lo["top"][:2]); ub = np.subtract(hi["top"][:2], hi["bottom"][:2])
        a, b = np.array(lo["bottom"][:2]) + ua / np.linalg.norm(ua) * .4, np.array(hi["top"][:2]) + ub / np.linalg.norm(ub) * .4; i, j = near(a, la), near(b, lb); links.append(dict(bottom=W3(lo["bottom"]), top=W3(hi["top"]), joined=i is not None and j is not None))
        if i is not None and j is not None: par[find(i)] = find(j)
    e = out["entry"]; start = near(e.get("outside") or np.array(e["position"][:2]) + np.array(e["normal"]) * 1.5, 0); reach, miss = [], []
    for r in q["rooms"]:
        if not r["solid"] or r["kind"] in ("lift", "void", "walled", "pool") or r["area"] < .8: continue
        p = RP[r["id"]].buffer(-.1); t = 0; a = 0
        for i, c in enumerate(comp):
            if c["level"] == r["level"]: x = c["poly"].intersection(p).area; t += x; a += x if start is not None and find(i) == find(start) else 0
        (reach if a > .15 and a > .3 * t else miss).append(r["id"])
    keep = [c for i, c in enumerate(comp) if start is not None and find(i) == find(start)]
    return keep or comp, reach, miss, links

def lod1(q, g, out):
    """Massing: outer walls, openings as dark panes, roof tops and base; colour per vertex, two materials."""
    m = G(); T = bl.TINT; col = lambda n: bl.lin(T.get(n) or bl.PLAIN.get(n, ((200, 190, 170),))[0]); L = []; panes = []; F = out["F"]
    def add(p, c, glass=False): (panes if glass else L).append((np.asarray(p, float), c))
    for w in q["walls"]:
        if not w["ext"]: continue
        a, b = np.array(w["a"]), np.array(w["b"]); u = (b - a) / w["len"]; n = np.array([-u[1], u[0]]); o = -n * w["t"] / 2; pf = w.get("prof") or [(0, w["z1"]), (w["len"], w["z1"])]; a0, b0 = a + o - u * w["t"] / 2, b + o + u * w["t"] / 2; top = [(*(a0 if s <= 0 else b0 if s >= w["len"] else a + o + u * s), z) for s, z in pf]; add([(*a0, w["z0"]), (*b0, w["z0"]), *top[::-1]], col(w["m_out"]))
        for x in w["ops"]:
            if x["type"] == "window" and x["s1"] - x["s0"] > .5 or x["type"] == "door" and x.get("leaf") != "none": P0, P1 = a + o - n * .02 + u * x["s0"], a + o - n * .02 + u * x["s1"]; add([(*P0, x["z0"]), (*P1, x["z0"]), (*P1, x["z1"]), (*P0, x["z1"])], None, x["type"] == "window") if x["type"] == "window" else add([(*P0, x["z0"]), (*P1, x["z0"]), (*P1, x["z1"]), (*P0, x["z1"])], col("timber"))
    for r in q["roofs"]:
        bnd, _ = assemble.edges_of(r["faces"]); cc = col(r["m"])
        for f in r["faces"]:
            P = np.array(f, float); up = np.cross(P[1] - P[0], P[2] - P[0]); P = P if up[2] >= 0 else P[::-1]; add(P + [0, 0, r["t"]], cc); add(P[::-1], col("timber"))
        for i, a, b in bnd: P = np.array(r["faces"][i]); cw = Polygon(P[:, :2]).exterior.is_ccw; a, b = np.array(a), np.array(b); f = [a, b, b + [0, 0, r["t"]], a + [0, 0, r["t"]]]; add(f if cw else f[::-1], cc)
        for e in r.get("ends", []): add(e, col(r["end_m"])); add(e[::-1], col(r["end_m"]))
        for e in r.get("glazing", []): add(e, col("glass"), True)
    base = unary_union([out["foot"].buffer(.03, join_style=2), *out.get("porch", [])]).simplify(.05); b = G(); b.prism(base, -.3, -.006, "limestone", caps=("top",))
    for f in b.groups["shell"]["limestone"]: L.append((f[0], col("limestone")))
    for p in q["columns"]: h = G(); h.box(p[0] - p[2], p[1] - p[2], p[3], p[0] + p[2], p[1] + p[2], p[4], "x", skip=("top", "bottom")); L += [(f[0], col("timber")) for f in h.groups["shell"]["x"]]
    for x, y in out["posts"]: z = F.z(x, y, zmin=1.8) or 2.6; h = G(); h.box(x - .08, y - .08, 0, x + .08, y + .08, z, "x", skip=("top", "bottom")); L += [(f[0], col("timber")) for f in h.groups["shell"]["x"]]
    raw = [r for r in q["raw"] if r["cat"] not in ("planting",) and not r["name"].startswith("COL")]
    panes.sort(key=lambda p: -np.linalg.norm(np.cross(p[0][1] - p[0][0], p[0][3] - p[0][0])))
    return L, panes, raw, col

def vc_object(name, faces, mats_, target=None):
    V, I, C, MI, st = [], [], [], [], 0
    me = bpy.data.meshes.new(name); fs = []
    for P, c, mi in faces: fs.append(list(range(st, st + len(P)))); V += [(x, y, z + LIFT) for x, y, z in P]; C += [c] * len(P); MI.append(mi); st += len(P)
    me.from_pydata(V, [], fs); at = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER"); at.data.foreach_set("color", np.array([(*c, 1.) for c in C], np.float32).ravel()); me.polygons.foreach_set("material_index", np.array(MI, np.int32)); [me.materials.append(m) for m in mats_]; o = bpy.data.objects.new(name, me); bl.coll("LOD").objects.link(o); return o

def tri(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def finish(path, name, q, extras, meta):
    j, b = bl.read_glb(path); j["asset"]["generator"] = "lemuria l74-03 architectural factory (Blender " + bpy.app.version_string + ")"; j["asset"]["extras"] = dict(id=q["id"], status=q["status"], lineage=q["lineage"], licence="Original to Lemuria; textures CC0 (Poly Haven)"); j["scenes"][0]["name"] = name
    if extras: j["nodes"].append(dict(name="interaction", extras=extras)); j["scenes"][0]["nodes"].append(len(j["nodes"]) - 1)
    bl.write_glb(path, j, b); t = sum((j["accessors"][p["indices"]]["count"] if "indices" in p else j["accessors"][p["attributes"]["POSITION"]]["count"]) // 3 * sum(n.get("mesh") == mi for n in j["nodes"]) for mi, m in enumerate(j.get("meshes", [])) for p in m["primitives"]); d = sum(len(m["primitives"]) for m in j.get("meshes", []))
    return dict(file=Path(path).name, bytes=os.path.getsize(path), sha256=ir.sha(path), triangles=t, draws=d, materials=len(j.get("materials", [])), textures=len(j.get("textures", [])))

def interaction(q, out, comps):
    e = out["entry"]; p, n = np.array(e["position"][:2]), np.array(e["normal"]); z = e["position"][2]; ed = e.get("edge", 1.); RP = out["RP"]; N = lambda v: [r3(v[0]), r3(-v[1])]
    spot = lambda r: (lambda f: [r3(f.x), r3(r["z"] + LIFT), r3(-f.y)])(max((x for c in comps if c["level"] == r["level"] for x in polys(c["poly"].intersection(RP[r["id"]]))), key=lambda x: x.area, default=RP[r["id"]]).representative_point())
    en = next((r for r in q["rooms"] if r["id"] in e["between"] and r["enclosed"]), q["rooms"][0]); doors = []; D = [d for d in out["doors"]]
    for i, d in enumerate(sorted(D, key=lambda d: not d["main"])): doors.append(dict(name=f"{q['id']}-d{i + 1:02d}", drawing=d["id"], position=W3(d["position"]), normal=N(d["normal"]), width=d["width"], height=d["height"], opens="inward" if d["opens"] == "hinge" else d["opens"], leaf=d["leaf"], interaction="enter" if d is e else ("outside" if d["exterior"] else "pass"), level=d["level"], nodes=[f"door_{d['id']}_leaf{k + 1}" for k in range(len(d["leaves"]))]))
    col = []
    for s in out["solids"]:
        a, b = np.array(s["a"]), np.array(s["b"]); L = np.linalg.norm(b - a); u = (b - a) / L; ax = max(abs(u)) > .9999; k = 1 if ax else max(1, math.ceil(L / .4)); h = s["t"] / 2; pad = np.array([abs(u[1]), abs(u[0])]) * h
        for i in range(k): x, y = a + (b - a) * i / k, a + (b - a) * (i + 1) / k; lo, hi = np.minimum(x, y) - pad, np.maximum(x, y) + pad; col.append(dict(min=[r3(lo[0]), r3(s["z0"] + LIFT), r3(-hi[1])], max=[r3(hi[0]), r3(s["z1"] + LIFT), r3(-lo[1])], kind="glass" if s["kind"] == "glass" else "wall"))
    ob = []
    for f in out["furniture"]:
        if f["solid"]: x0, y0, x1, y1 = f["poly"].bounds; ob.append(dict(min=[r3(x0), r3(f["z"] + LIFT), r3(-y1)], max=[r3(x1), r3(f["z"] + LIFT + f.get("h", .5)), r3(-y0)], kind=f["kind"]))
    ob += [dict(min=[r3(x - .1), 0, r3(-y - .1)], max=[r3(x + .1), 2.6, r3(-y + .1)], kind="post") for x, y in [*out["posts"], *[c[:2] for c in q["columns"]]]]
    rc = lambda P: dict(zip(("x0", "z0", "x1", "z1"), (r3(P.bounds[0]), r3(-P.bounds[3]), r3(P.bounds[2]), r3(-P.bounds[1]))))
    lv = [dict(index=l, y=0 if l == 0 else r3(min(r["z"] for r in q["rooms"] if r["level"] == l) + LIFT), name=["ground", "upper", "second"][min(l, 2)]) for l in sorted({r["level"] for r in q["rooms"]})]; x0, y0, x1, y1 = out["foot"].bounds
    return dict(markers=dict(entry=W3((*(p + n * (ed + .8)), z)), exit=W3((*(p + n * (ed + 3)), -LIFT)), insideSpawn=spot(en)), doors=doors, colliders=col, obstacles=ob, levels=lv, stairs=[dict(name=f"{q['id']}-stair-{i + 1}", **{"from": 0 if s["bottom"][2] < 3 else 1, "to": 1 if s["bottom"][2] < 3 else 2}, bottom=W3(s["bottom"]), top=W3(s["top"]), width=s["width"], risers=s["risers"], riser=s["riser"], going=s["going"], rect=rc(s["poly"])) for i, s in enumerate(out["stairs"])],
                rooms=[dict(name=r["name"], use=r["use"], level=r["level"], rect=rc(RP[r["id"]]), spot=spot(r), code=r["id"], area=r3(r["area"])) for r in q["rooms"] if r["solid"]], raised=[dict(**rc(p), y=LIFT) for p in polys(out["foot"])], site=dict(x0=r3(x0 - 5), x1=r3(x1 + 5), z0=r3(-y1 - 5), z1=r3(-y0 + 5)))

def run(kind, ref, outdir, views, size, px, spp):
    t0 = time.time(); q = ir.load(kind, ref); aid = q["id"]; D = Path(outdir) / q["family"] / aid; D.mkdir(parents=True, exist_ok=True); g, out = assemble.build(q, 0); s = bl.reset(); files = {}
    # hero export: leaves stand open, as separate nodes
    objs = bl.scene_from(g, out, size, prefix=""); leaves = [o for o in objs if "door" in o]
    comps, reach, miss, links = nav(q, out); ext = interaction(q, out, comps)
    for o in leaves: bl.pose(o, 1.)
    bl.export(objs, D / f"{aid}-hero.glb"); files["hero"] = finish(D / f"{aid}-hero.glb", aid, q, ext, None)
    for o in leaves:
        if "slide" in o: o.location = [a - b for a, b in zip(o.location, o["slide"])]
        else: o.rotation_euler = (0, 0, o["closed_yaw"])
    # navigation and collision
    ng = G().at("nav"); cg = G().at("collision")
    for c in comps: V, T = triangulate(c["poly"]); ng.tris(np.c_[V[:, :2], np.full(len(V), c["z"] + .02)], T, "nav")
    for st in out["stairs"]: a, b = np.array(st["bottom"]), np.array(st["top"]); u = (b - a)[:2] / np.linalg.norm((b - a)[:2]); n = np.array([-u[1], u[0], 0]) * st["width"] / 2; f = [a - n, b - n, b + n, a + n]; ng.face(f, "nav"); cg.face(f, "collision"); cg.face(f[::-1], "collision")
    for x in out["solids"]: a, b = np.array(x["a"]), np.array(x["b"]); u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]) * x["t"] / 2; Q = [a - n, b - n, b + n, a + n]; cg.hexa([(*p, x["z0"]) for p in Q], [(*p, x["z1"]) for p in Q], "collision")
    for f in out["furniture"]:
        if f["solid"]: cg.prism(f["poly"], f["z"], f["z"] + f.get("h", .5), "collision")
    for r in q["rooms"]:
        if "_free" in r: cg.prism(r["_free"], r["z"], r["z"], "collision", sides=False, caps=("top",))
    for p, z in out.get("landings", []): cg.prism(p, z, z, "collision", sides=False, caps=("top",)); ng.prism(p, z, z, "nav", sides=False, caps=("top",))
    cg.prism(unary_union([out["foot"], *out.get("porch", [])]), -.3, -.006, "collision", caps=("top",))
    for nm, x in (("nav", ng), ("collision", cg)): o = bl.mesh(nm, x.groups[nm], textured=False, coll=bl.coll(nm.title())); bl.export([o], D / f"{aid}-{nm}.glb", uv=False); files[nm] = finish(D / f"{aid}-{nm}.glb", f"{aid}-{nm}", q, None, None); o.hide_render = True; o.hide_viewport = True
    # anchors in the master
    A = bl.coll("Anchors")
    for k_, v in ext["markers"].items(): o = bpy.data.objects.new("marker_" + k_, None); o.location = (v[0], -v[2], v[1]); A.objects.link(o)
    for d in ext["doors"]: o = bpy.data.objects.new("anchor_" + d["name"], None); o.empty_display_type = "SINGLE_ARROW"; o.location = (d["position"][0], -d["position"][2], d["position"][1]); o["interaction"] = d["interaction"]; o["width"] = d["width"]; A.objects.link(o)
    # runtime: lighter parts, one mesh, canon names, inside the building budget
    q2 = ir.load(kind, ref); g2, o2 = assemble.build(q2, 1); T_, DR, BY = BUDGET["runtime"]; dropped = []
    def merged(skip):
        m = {}
        for nd, M in g2.groups.items():
            if nd in skip: continue
            for k_, F in M.items(): m.setdefault(CANON.get(k_, k_), []).extend(F)
        if "door" not in skip:
            import furniture; from geom import rotz
            for d in o2["doors"]:
                for lf in d["leaves"]:
                    yaw = lf["yaw"] + (math.radians(lf["open_deg"]) if not lf["slide"] else 0); t = np.array(lf["pivot"]) + (lf["slide"] or [0, 0, 0]); R = rotz(yaw)
                    for k_, F in lf["geo"].groups["leaf"].items(): m.setdefault(CANON.get(k_, k_), []).extend([(P @ R.T + t, N @ R.T, U) for P, N, U in F])
        return m
    cnt = lambda m: sum(len(f[0]) - 2 for F in m.values() for f in F); skip = set(); m = merged(skip)
    for step in ("lighting", "planting", "furniture"):
        if cnt(m) <= T_: break
        skip.add(step); dropped.append(step)
        if step == "furniture":
            b = G().at("furniture_box")
            for f in o2["furniture"]:
                if f["solid"]: b.prism(f["poly"], f["z"], f["z"] + f.get("h", .5), {"bed": "linen", "sofa": "linen", "armchair": "linen", "treatment-table": "linen", "wc": "ceramic", "lavatory": "ceramic", "counter": "timber", "island": "timber"}.get(f["kind"], "timber"), caps=("top",))
            g2.groups.update(b.groups)
        m = merged(skip)
    if len(m) > DR:
        for a, b in (("lamp", "bronze"), ("linen", "plaster"), ("oak_leaf", "roof_sod"), ("fieldstone", "limestone"), ("timber_light", "timber")):
            if len(m) > DR and a in m: m.setdefault(b, []).extend(m.pop(a))
    for k_ in m:
        base = {"oak_leaf": "leaf"}.get(k_, k_); mt = bpy.data.materials.get(k_ + "_rt") or bl.material(base, "1k", False) if base not in bpy.data.materials else None
    names = {}
    for mt in list(bpy.data.materials): names[mt] = mt.name; mt.name = "hero_" + mt.name if not mt.name.startswith("hero_") else mt.name
    if "oak_leaf" in m: bl.PLAIN["oak_leaf"] = bl.PLAIN["leaf"]
    o = bl.mesh(aid, m, "1k", False, bl.coll("LOD")); bl.export([o], D / f"{aid}.glb"); files["runtime"] = finish(D / f"{aid}.glb", aid, q, ext, None); files["runtime"]["reduced"] = dropped; rt = o; rtm = list(o.data.materials)
    # massing
    L, pn, raw, col = lod1(q, g, out); mm = bpy.data.materials.new("massing"); mm.use_nodes = True; pb = next(n for n in mm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); pb.inputs["Roughness"].default_value = .85; va = mm.node_tree.nodes.new("ShaderNodeVertexColor"); va.layer_name = "Color"; mm.node_tree.links.new(va.outputs[0], pb.inputs["Base Color"]); gm = bpy.data.materials.new("glass"); gm.use_nodes = True; gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); gb.inputs["Base Color"].default_value = (.05, .07, .08, 1); gb.inputs["Roughness"].default_value = .1; BT = BUDGET["lod1"][0]
    F_ = [(P, c, 0) for P, c in L]; n0 = sum(len(p[0]) - 2 for p in F_)
    parts = []
    if raw:
        rf = [(r["P"][t], col(r["m"]) if r["m"] != "glass" else (.05, .07, .08), 1 if r["m"] == "glass" else 0) for r in raw for t in r["T"]]; ro = vc_object("raw", rf, [mm, gm]); left = max(200, BT - 150 - min(n0, BT - 350)); bm_n = tri(ro)
        bpy.context.view_layer.objects.active = ro; w = ro.modifiers.new("w", "WELD"); w.merge_threshold = .002
        if bm_n > left: d = ro.modifiers.new("d", "DECIMATE"); d.ratio = left / bm_n
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ro.evaluated_get(dg)); ro.modifiers.clear(); ro.data = me; parts.append(ro)
    room_ = BT - 20 - n0 - sum(tri(p) for p in parts); F_ += [(P, (.05, .07, .08), 1) for P, _ in pn[:max(0, room_ // 2)]]; lo = vc_object(aid + "-lod1", F_, [mm, gm]); parts.append(lo)
    for x in bpy.context.scene.objects: x.select_set(False)
    for x in parts: x.select_set(True)
    bpy.context.view_layer.objects.active = lo
    if len(parts) > 1: bpy.ops.object.join()
    if tri(lo) > BT: d = lo.modifiers.new("d", "DECIMATE"); d.ratio = (BT - 30) / tri(lo); dg = bpy.context.evaluated_depsgraph_get(); lo.data = bpy.data.meshes.new_from_object(lo.evaluated_get(dg)); lo.modifiers.clear()
    bl.export([lo], D / f"{aid}-lod1.glb", uv=False); files["lod1"] = finish(D / f"{aid}-lod1.glb", aid + "-lod1", q, None, None)
    for x in (rt, lo): bpy.data.objects.remove(x)
    for x in rtm + [mm, gm]: bpy.data.materials.remove(x)
    for mt in bpy.data.materials: mt.name = mt.name.replace("hero_", "", 1)
    # master: closed doors, both light rigs, cameras
    C = bl.cams(q, g, out); day, night = bl.world(True), bl.world(False); rd, rn = bl.rig(out, out["entry"]["normal"], True), bl.rig(out, out["entry"]["normal"], False); s.world = day; s.camera = C["day"]
    s["asset_id"] = aid; s["status"] = q["status"]; s["lineage"] = q["lineage"]; day.use_fake_user = night.use_fake_user = True; gr = bl.ground(); hide = lambda c, h: [setattr(o_, "hide_render", h) for o_ in c.objects]; hide(rn, True)
    blend = D / f"{aid}.blend"; bpy.context.preferences.filepaths.save_version = 0
    for im in bpy.data.images: pass
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True, relative_remap=True); files["master"] = dict(file=blend.name, bytes=blend.stat().st_size, sha256=ir.sha(blend))
    built = time.time() - t0
    for v in views:
        n = v == "night"; hide(rd, n); hide(rn, not n); s.world = night if n else day; f = D / f"{aid}-{v}.webp"; bl.render(C["day" if n else v], f, px, px * 9 // 16, spp, {"interior": 1.3 if next(r_["enclosed"] and r_["kind"] == "room" for r_ in q["rooms"] if r_["id"] == out["interior_room"]) else -.2, "night": 1.6}.get(v, 0.)); files["thumb_" + v] = dict(file=f.name, bytes=f.stat().st_size, sha256=ir.sha(f))
    lo_, hi_ = g.bounds(); en = [r for r in q["rooms"] if r["enclosed"] and r["solid"]]; F2 = out["furniture"]
    rec = dict(schema="lemuria-l74-asset/1", id=aid, name=q["name"], family=q["family"], lineage=q["lineage"], status=q["status"], drawing_id=q["drawing_id"], type_id=q["type_id"], source=q["source"], hold=q.get("hold"), corrections=q["corrections"] + q["overlaps"], dimensions=dict(width_m=r3(q["drawn"]["W"]), depth_m=r3(q["drawn"]["D"]), levels=q["drawn"]["levels"], bounds_min=W3((lo_[0], hi_[1], lo_[2])), bounds_max=W3((hi_[0], lo_[1], hi_[2])), interior_m2=r3(sum(r["area"] for r in en))),
               placement=dict(units="metres", up="+Y", origin="grade under the plan origin of the drawing", finished_floor_y=LIFT, front_normal_xz=[r3(out["entry"]["normal"][0]), r3(-out["entry"]["normal"][1])], placed=False), rooms=len(en), doors=dict(drawn=q["drawn"]["doors"], built=len(out["doors"]), leaves=sum(len(d["leaves"]) for d in out["doors"])), windows=dict(drawn=q["drawn"]["windows"], built=out["windows"], skylights=len(q["skylights"])), stairs=len(out["stairs"]), furniture=dict(drawn=sum(f["drawn"] for f in F2), new_in_l74=sum(not f["drawn"] for f in F2)),
               lighting=dict(fixtures=[dict(position=W3(l["position"]), kind=l["kind"], lumens=l["lm"], room=l["room"], colour_k=2700) for l in out["lights"]], variants=dict(day=dict(lamp_emissive=0., fixtures=0., sun_lux=60000, sky="clear, sun 34 deg"), night=dict(lamp_emissive=4., fixtures=1., moon_lux=.25))), nav=dict(agent_radius_m=RADIUS, rooms_reached=reach, rooms_missed=miss, stair_links=links, area_m2=r3(sum(c["poly"].area for c in comps))), files=files, seconds=dict(build=round(built, 1), total=round(time.time() - t0, 1)), blender=bpy.app.version_string)
    (D / f"{aid}.json").write_text(json.dumps(rec, indent=1)); return rec

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("kind"); a.add_argument("ref"); a.add_argument("out"); a.add_argument("--views", default="day,night,interior"); a.add_argument("--size", default="1k"); a.add_argument("--px", type=int, default=640); a.add_argument("--spp", type=int, default=24); x = a.parse_args()
    r = run(x.kind, x.ref, x.out, [v for v in x.views.split(",") if v], x.size, x.px, x.spp); print("DONE", r["id"], r["seconds"], {k: (v.get("triangles"), v.get("draws"), v["bytes"]) for k, v in r["files"].items() if not k.startswith("thumb")}, "missed", r["nav"]["rooms_missed"])
