"""L66: runtime GLBs from an estate master, for the shared study-pack contract that Black Mountain Spatial already reads
(twin/asset-preflight.mjs: one buffer, no extensions, no embedded images, at most 32 MiB) plus one textured tier for viewers that take images.

Usage: python export_l66.py MASTER.blend OUT_DIR TEXTURES
Writes <id>.glb (desktop), <id>-mobile.glb, <id>-textured.glb, <id>-collision.glb, navigation.json. The master is never changed.
Frame: building-local metres, glTF Y up: glTF (x, y, z) = local (x, z, -y). Front faces local -Y = glTF +Z. Finished floor is y = 0."""
from __future__ import annotations

import json
import math
import struct
import sys
from collections import defaultdict, deque
from pathlib import Path

import bpy
import numpy as np

HERE, KEY = Path(__file__).resolve().parent, "lemuria-signature-estate"
sys.path.insert(0, str(HERE))
import revisions_l66 as RV  # noqa: E402
import textures_l66 as TX  # noqa: E402

D = RV.apply(json.loads((HERE.parent / f"l61/production/{KEY}/production-l61.json").read_text()))
METAL = {"bronze", "seam", "brushed-bronze", "steel-dark", "mirror"}
SPECIAL = {"glass": ((.80, .90, .88, .22), 0, .04), "leaf sedum roof": ((.13, .16, .05, 1), 0, .95), "water": ((.16, .40, .40, .78), 0, .05), "mirror": ((.86, .88, .88, 1), 1, .05),
           "glow": ((1, .82, .58, 1), 0, .6), "glow-soft": ((1, .86, .66, 1), 0, .6), "glow-fire": ((1, .50, .16, 1), 0, .6)}


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Tex:
    def __init__(self, folder):
        self.f, self.mean = Path(folder), {}

    def colour(self, name):
        if name not in self.mean:
            im = bpy.data.images.load(str(self.f / f"{name}_c.jpg"), check_existing=True)
            im.scale(32, 32) if im.size[0] > 32 else None
            px = np.array(im.pixels[:]).reshape(-1, im.channels)[:, :3]
            self.mean[name] = lin(px).mean(0)
            bpy.data.images.remove(im)
            im = bpy.data.images.load(str(self.f / f"{name}_r.jpg"), check_existing=True)
            im.scale(32, 32)
            self.mean[name + "/r"] = float(np.array(im.pixels[:]).reshape(-1, im.channels)[:, 0].mean())
            bpy.data.images.remove(im)
        return self.mean[name], self.mean[name + "/r"]


def pbr(name, tex):
    if name in SPECIAL:
        c, m, r = SPECIAL[name]
        out = {"pbrMetallicRoughness": {"baseColorFactor": [round(float(v), 4) for v in c], "metallicFactor": m, "roughnessFactor": r}}
        if c[3] < 1:
            out["alphaMode"] = "BLEND"
        if name.startswith("glow"):
            out["emissiveFactor"] = [round(float(v), 4) for v in c[:3]]
        return out
    if name in TX.TILE:
        c, r = tex.colour(name)
    else:
        mat = bpy.data.materials.get(name)
        b = mat.node_tree.nodes.get("Principled BSDF") if mat else None
        c = np.array(mat.diffuse_color[:3]) if mat else np.array((.5, .5, .5))
        r = b.inputs["Roughness"].default_value if b else .8
    out = {"pbrMetallicRoughness": {"baseColorFactor": [round(float(v), 4) for v in c] + [1], "metallicFactor": 1 if name in METAL else 0, "roughnessFactor": round(float(r), 3)}}
    if name.startswith(("leaf", "blade", "flower")):
        out["doubleSided"] = True
    return out


class Group(dict):
    """material name -> list of (triangles x 3 x 8) arrays: position, normal, uv in the local Z-up frame"""

    def add(self, mat, tri):
        if len(tri):
            self.setdefault(mat, []).append(tri.astype(np.float32))


def mesh_tris(ob, dg, matrix=None):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        ev.to_mesh_clear()
        return []
    loops = np.zeros(n * 3, np.int32)
    me.loop_triangles.foreach_get("loops", loops)
    mi = np.zeros(n, np.int32)
    me.loop_triangles.foreach_get("material_index", mi)
    lv = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    no = np.zeros(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", no)
    uv = np.zeros(len(me.loops) * 2, np.float32)
    if me.uv_layers:
        me.uv_layers.active.data.foreach_get("uv", uv)
    M = np.array(matrix if matrix is not None else ob.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    no /= np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-9)
    tri = np.concatenate([co[lv[loops]], no[loops], uv.reshape(-1, 2)[loops]], 1).reshape(n, 3, 8)
    names = [s.name if s else "plaster" for s in me.materials] or ["plaster"]
    ev.to_mesh_clear()
    return [(names[min(i, len(names) - 1)], tri[mi == i]) for i in np.unique(mi)]


def thin_leaves(tri, keep, rng, centre=None):
    """Keep `keep` leaves (two triangles each), grow them so the crown stays full, and round the shading."""
    q = tri[: len(tri) // 2 * 2].reshape(-1, 6, 8)
    f = len(q) / keep
    if f > 1:
        q = q[rng.choice(len(q), keep, replace=False)].copy()
        m = q[:, :, :3].mean(1, keepdims=True)
        q[:, :, :3] = m + (q[:, :, :3] - m) * min(f ** .5 * .8, 3.4)
    if centre is None:
        centre = q[:, :, :3].reshape(-1, 3).mean(0)
    n = q[:, :, :3] - centre
    q[:, :, 3:6] = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    return q.reshape(-1, 3, 8)


def collect(lod):
    """lod 0 desktop, 1 mobile. Returns {node name: Group}, {node name: extras}"""
    rng = np.random.default_rng(66)
    keep_leaf, keep_inst, keep_blade = ((800, 200, 14), (150, 40, 8))[lod]
    colls = {c.name: c for c in bpy.data.collections}
    heavy = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        for m in o.modifiers:
            if m.type == "BEVEL":
                m.segments = 1
                m.show_viewport = m.show_render = lod == 0 and o.name.startswith(("FURN", "L66", "SEAT", "WALL"))
        if o.name.startswith(("FURN", "L66", "DOOR", "GATE", "RINGS", "JOINERY")) and len(o.data.polygons) > (900, 250)[lod]:
            d = o.modifiers.new("lod", "DECIMATE")
            d.ratio = max((.5, .16)[lod], (900, 250)[lod] / len(o.data.polygons))
            heavy.append((o, d))
    dg = bpy.context.evaluated_depsgraph_get()
    G, X = defaultdict(Group), {}
    where = {"Enclosed floors": "FLOORS", "Walls": "WALLS", "Roofs": "ROOF", "Ceilings": "CEILINGS", "Openings": "WINDOWS", "Joinery": "JOINERY",
             "L Paving": "SITE paving", "L Walls and seats": "SITE walls and seats", "L Water": "SITE water", "L Trees": "SITE trees", "L Planting": "SITE planting"}
    jobs = [(o, node) for c, node in where.items() for o in colls[c].objects]
    jobs += [(o, "ROOM " + c.name.split()[0]) for c in colls["Interior"].children for o in c.objects]
    for o, node in jobs:
        if o.type != "MESH" or any(m.type == "NODES" for m in o.modifiers):
            continue
        if o.name.startswith("DOOR") and " leaf " in o.name:
            node = o.name
            did = o.name.split()[1]
            src = next(d for d in D["openings"] if d["id"] == did)
            X[node] = {"l61_opening": did, "between": src["between"], "leaf": src["leaf"], "interactive": "door"}
        for mat, tri in mesh_tris(o, dg):
            if mat.startswith("leaf"):
                pot = node.startswith("ROOM")
                tri = thin_leaves(tri, keep_leaf // (3 if pot else 1) if "canopy" not in o.name else keep_leaf * 3, rng)
            elif node == "SITE trees" and len(tri) > (420, 110)[lod]:
                order = np.argsort(-np.linalg.norm(np.cross(tri[:, 1, :3] - tri[:, 0, :3], tri[:, 2, :3] - tri[:, 0, :3]), axis=1))
                tri = tri[np.sort(order[: (900, 360)[lod]])]                # the trunk and main limbs carry the large faces
            if node == "ROOF" and mat == "soil":
                mat = "leaf sedum roof"
            G[node].add(mat, tri)
    per = defaultdict(list)
    for i in dg.object_instances:
        if i.is_instance and i.parent and i.parent.name.startswith("PLANT") and "meadow" not in i.parent.name and "sedum" not in i.parent.name:
            per[i.parent.original.name].append((i.object.original.name, np.array(i.matrix_world)))
    for name, inst in per.items():
        pick = rng.choice(len(inst), min(keep_inst, len(inst)), replace=False)
        for k in pick:
            src, M = inst[k]
            for mat, tri in mesh_tris(bpy.data.objects[src], dg, M) if bpy.data.objects[src].data else []:
                G["SITE planting"].add(mat, thin_leaves(tri, keep_blade if not mat.startswith("flower") else 3, rng, M[:3, 3]))
    for o, d in heavy:
        o.modifiers.remove(d)
    return G, X


def write_glb(path, groups, extras, tex, textured=False):
    js = {"asset": {"version": "2.0", "generator": "lemuria L66 export_l66.py"}, "scene": 0, "scenes": [{"name": KEY, "nodes": []}], "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": [{}]}
    blob, mats, ntri = bytearray(), {}, 0

    def view(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
        if target:
            v["target"] = target
        blob.extend(data)
        js["bufferViews"].append(v)
        return len(js["bufferViews"]) - 1

    def image(file, size, q):
        im = bpy.data.images.load(str(file))
        im.scale(size, size)
        tmp = Path(path).with_suffix(".tmp.jpg")
        im.file_format = "JPEG"
        im.save(filepath=str(tmp), quality=q)
        bpy.data.images.remove(im)
        v = view(tmp.read_bytes())
        tmp.unlink()
        js.setdefault("images", []).append({"bufferView": v, "mimeType": "image/jpeg"})
        js.setdefault("samplers", [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}])
        js.setdefault("textures", []).append({"sampler": 0, "source": len(js["images"]) - 1})
        return {"index": len(js["textures"]) - 1}

    def material(name):
        if name not in mats:
            m = {"name": name.replace(" ", "-"), **pbr(name, tex)}
            if textured and name in TX.TILE:
                p = m["pbrMetallicRoughness"]
                p["baseColorFactor"] = [1, 1, 1, 1]
                p["baseColorTexture"] = image(tex.f / f"{name}_c.jpg", 1024, 84)
                m["normalTexture"] = image(tex.f / f"{name}_n.png", 512, 86)
            mats[name] = len(js["materials"])
            js["materials"].append(m)
        return mats[name]

    for node in sorted(groups):
        prims, org = [], np.zeros(3)
        if "interactive" in extras.get(node, {}):                           # doors turn about their hinge
            o = bpy.data.objects[node]
            org = np.array(o.matrix_world.translation)
        for mat in sorted(groups[node]):
            t = np.concatenate(groups[node][mat])
            a, b, c = t[:, 0, :3], t[:, 1, :3], t[:, 2, :3]
            t = t[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9]
            v = t.reshape(-1, 8).copy()
            v[:, :3] -= org
            v = np.c_[v[:, 0], v[:, 2], -v[:, 1], v[:, 3], v[:, 5], -v[:, 4], v[:, 6], 1 - v[:, 7]].astype(np.float32)
            uvs = textured and mat in TX.TILE
            cols = 8 if uvs else 6
            key = np.round(v[:, :cols] * np.array([5000] * 3 + [500] * 3 + [5000] * 2)[:cols]).astype(np.int32)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            v, inv = v[first], inv.reshape(-1).astype(np.uint32)
            attr = {}
            for nm, sl, ty in (("POSITION", slice(0, 3), "VEC3"), ("NORMAL", slice(3, 6), "VEC3")) + ((("TEXCOORD_0", slice(6, 8), "VEC2"),) if uvs else ()):
                d = np.ascontiguousarray(v[:, sl])
                acc = {"bufferView": view(d.tobytes(), 34962), "componentType": 5126, "count": len(d), "type": ty}
                if nm == "POSITION":
                    acc["min"], acc["max"] = [float(x) for x in d.min(0)], [float(x) for x in d.max(0)]
                js["accessors"].append(acc)
                attr[nm] = len(js["accessors"]) - 1
            idx = inv.astype(np.uint16) if len(v) < 65535 else inv
            js["accessors"].append({"bufferView": view(idx.tobytes(), 34963), "componentType": 5123 if idx.dtype == np.uint16 else 5125, "count": len(idx), "type": "SCALAR"})
            prims.append({"attributes": attr, "indices": len(js["accessors"]) - 1, "material": material(mat)})
            ntri += len(idx) // 3
        js["meshes"].append({"name": node, "primitives": prims})
        n = {"name": node.replace(" ", "_"), "mesh": len(js["meshes"]) - 1}
        if org.any():
            n["translation"] = [round(float(x), 5) for x in (org[0], org[2], -org[1])]
        if extras.get(node):
            n["extras"] = extras[node]
        js["scenes"][0]["nodes"].append(len(js["nodes"]))
        js["nodes"].append(n)
    while len(blob) % 4:
        blob.append(0)
    js["buffers"][0]["byteLength"] = len(blob)
    head = json.dumps(js, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(head) + 8 + len(blob)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    print(Path(path).name, ntri, "triangles", round(Path(path).stat().st_size / 1048576, 2), "MiB", flush=True)


# ---------------------------------------------------------------- collision and navigation
def boxes_tris(boxes):
    out = []
    for lo, hi in boxes:
        v = np.array([[(lo, hi)[(k >> a) & 1][a] for a in range(3)] for k in range(8)], np.float32)
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            p = v[list(q)]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n = n / np.linalg.norm(n)
            for t in ((0, 1, 2), (0, 2, 3)):
                out.append(np.c_[p[list(t)], np.repeat(n[None], 3, 0), np.zeros((3, 2))])
    return np.array(out, np.float32)


def segment_box_tris(c):
    a, b, t = np.array(c["a"]), np.array(c["b"]), c["t"]
    u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
    if abs(u[0]) < 1e-3 or abs(u[1]) < 1e-3:
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        off = np.array([0, t / 2]) if abs(u[1]) < 1e-3 else np.array([t / 2, 0])
        return (*(lo - off), c["z0"]), (*(hi + off), c["z1"])
    raise SystemExit("collider off the axes")


def navigation(colliders, out):
    furn = [o for c in bpy.data.collections["Interior"].children for o in c.objects if o.type == "MESH" and o.name.startswith(("FURN", "L66"))]
    solid = [segment_box_tris(c) for c in colliders if c["z1"] > .3 and c["z0"] < 1.8]
    for o in furn:
        P = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
        lo, hi = P.min(0), P.max(0)
        if hi[2] > .2 and lo[2] < 1.8:
            solid.append((tuple(lo), tuple(hi)))
    for f in D["furniture_items"]:
        if f["kind"] in ("pool", "plunge"):
            x0, y0, x1, y1 = f["bbox_m"]
            solid.append(((x0, y0, -.1), (x1, y1, 1.0)))
    for o in [*bpy.data.collections["L Walls and seats"].objects, *bpy.data.collections["L Water"].objects]:
        if o.type == "MESH" and not o.name.startswith("PATH"):
            P = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
            lo, hi = P.min(0), P.max(0)
            if lo[2] < 1.8 and (hi[2] > .25 or o.name.startswith("WATER")) and (hi - lo)[:2].max() < 12:
                solid.append((tuple(lo), (hi[0], hi[1], max(hi[2], 1.0) if o.name.startswith("WATER") else hi[2])))
    X0, Y0, X1, Y1 = -40, -56, 36, 40
    walk = [((X0, Y0, -.12), (X1, Y1, -.06))]
    floors = [[tuple(p) for p in r["poly_m"]] for r in D["floors"][0]["rooms"]]
    walk += [((min(p[0] for p in q), min(p[1] for p in q), -.05), (max(p[0] for p in q), max(p[1] for p in q), 0.0)) for q in floors]
    step, rad = .1, .30
    nx, ny = int((X1 - X0) / step), int((Y1 - Y0) / step)
    cx, cy = X0 + (np.arange(nx) + .5) * step, Y0 + (np.arange(ny) + .5) * step
    near = np.full((nx, ny), 99.0, np.float32)                              # distance to the closest solid
    for lo, hi in solid:
        i = slice(max(0, int((lo[0] - 3 - X0) / step)), int((hi[0] + 3 - X0) / step) + 1)
        j = slice(max(0, int((lo[1] - 3 - Y0) / step)), int((hi[1] + 3 - Y0) / step) + 1)
        dx = np.maximum(np.maximum(lo[0] - cx[i], cx[i] - hi[0]), 0)[:, None]
        dy = np.maximum(np.maximum(lo[1] - cy[j], cy[j] - hi[1]), 0)[None]
        near[i, j] = np.minimum(near[i, j], np.hypot(dx, dy))
    free = near >= rad
    cell = lambda x, y: (int((x - X0) / step), int((y - Y0) / step))
    start = cell(0, -48)
    prev = np.full((nx, ny, 2), -1, np.int32)
    seen = np.zeros((nx, ny), bool)
    seen[start] = True
    q = deque([start])
    while q:
        a = q.popleft()
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            b = (a[0] + d[0], a[1] + d[1])
            if 0 <= b[0] < nx and 0 <= b[1] < ny and free[b] and not seen[b]:
                seen[b], prev[b] = True, a
                q.append(b)
    anchors, routes, blocked = [{"id": "arrival", "name": "Forecourt", "position": [0, -.06, 48]}], {}, []
    for r, poly in zip(D["floors"][0]["rooms"], floors):
        meta = next(m for m in D["rooms"] if m["id"] == r["id"])
        x0, y0, x1, y1 = min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)
        i, j = np.where(seen & (cx[:, None] > x0) & (cx[:, None] < x1) & (cy[None] > y0) & (cy[None] < y1))
        if not len(i):
            blocked.append(r["id"])
            continue
        k = int(np.argmax(np.minimum(near[i, j], 1.2) - .02 * np.hypot(cx[i] - (x0 + x1) / 2, cy[j] - (y0 + y1) / 2)))
        p, path = (i[k], j[k]), []
        anchors.append({"id": r["id"].lower(), "name": meta["name"], "position": [round(float(cx[p[0]]), 2), 0, round(float(-cy[p[1]]), 2)], "clear_m": round(float(near[p]), 2)})
        while p != start:
            path.append(p)
            p = tuple(prev[p])
        path = path[::-1]
        routes[r["id"].lower()] = round(sum(math.dist(a, b) for a, b in zip([start] + path, path)) * step, 1)
    G = defaultdict(Group)
    G["walkable_ground_and_floors"].add("travertine", boxes_tris(walk))
    G["blocking_walls_and_furniture"].add("plaster", boxes_tris([(lo, hi) for lo, hi in solid if all(b > a for a, b in zip(lo, hi))]))
    nav = {"schema": "bm-l66-navigation/1", "frame": "glTF Y up, metres, building-local", "status": "Concept design; not a placement", "build_source": "build_signature_l66.py", "arrival": "arrival", "anchors": anchors,
           "walk_distance_from_arrival_m": routes, "unreachable_rooms": blocked, "body_radius_m": rad, "doors_treated_as": "open"}
    (out / "navigation.json").write_text(json.dumps(nav, indent=1) + "\n")
    print("rooms reached", len(routes), "of", len(floors), "blocked", blocked, flush=True)
    return G


def main(master, out, tex):
    out, t = Path(out), Tex(tex)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=master)
    col = json.loads((Path(master).parent / "colliders.json").read_text())
    write_glb(out / f"{KEY}-collision.glb", navigation(col, out), {}, t)
    G, X = collect(1)
    write_glb(out / f"{KEY}-mobile.glb", G, X, t)
    G, X = collect(0)
    write_glb(out / f"{KEY}.glb", G, X, t)
    write_glb(out / f"{KEY}-textured.glb", G, X, t, True)
    (out / "build_signature_l66.py").write_bytes((HERE / "build_signature_l66.py").read_bytes())


if __name__ == "__main__":
    main(*sys.argv[1:])
