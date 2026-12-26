"""Copies of the first-playable models for engines that cannot read WebP textures: the same textured model with JPEG/PNG maps and no required extensions.
python unreal.py WORK OUT PART OF      Not opened in Unreal here: there is no Unreal in this environment."""
import json, sys
from pathlib import Path
import enrich as E
from enrich import bl, bpy, validate, sha
import production as Pn
def copies(path):
    "Triangles that repeat another one exactly, facing the same way: Blender drops them and nothing changes to the eye."
    import struct, numpy as np
    b = Path(path).read_bytes(); l = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + l]); B = b[28 + l:]; n = 0
    for m in j["meshes"]:
        for p in m["primitives"]:
            P = validate.acc(j, B, p["attributes"]["POSITION"]); I = validate.acc(j, B, p["indices"]).reshape(-1, 3) if "indices" in p else np.arange(len(P)).reshape(-1, 3); seen = set()
            for t in np.round(P[I], 4).tolist():
                t = [tuple(v) for v in t]; i = t.index(min(t)); t = tuple(t[i:] + t[:i]); n += t in seen; seen.add(t)
    return n
def flat_uvs(ob):
    "Multiplies each material's texture scale into the UVs, so the file needs no KHR_texture_transform."
    S = {}
    for o in ob:
        if o.type != "MESH": continue
        me = o.data
        if me.users > 1: me = o.data = me.copy()
        for k, slot in enumerate(o.material_slots):
            m = slot.material
            if not m or not m.node_tree: continue
            if m.name not in S:
                N = [x for x in m.node_tree.nodes if x.type == "MAPPING"]; T = {tuple(round(v, 6) for v in (*x.inputs["Scale"].default_value[:2], *x.inputs["Location"].default_value[:2])) for x in N}
                if len(T) > 1 or any(abs(x.inputs["Rotation"].default_value[2]) > 1e-6 for x in N): raise ValueError(f"{m.name}: transforms differ between maps")
                S[m.name] = T.pop() if T else (1, 1, 0, 0)
                for x in N: [m.node_tree.links.new(x.inputs["Vector"].links[0].from_socket, l.to_socket) for l in list(x.outputs[0].links)]
                for x in N: m.node_tree.nodes.remove(x)
            sx, sy, tx, ty = S[m.name]
            if (sx, sy, tx, ty) == (1, 1, 0, 0) or not me.uv_layers: continue
            uv = me.uv_layers[0].data
            for q in me.polygons:
                if q.material_index == k:
                    for l in q.loop_indices: u = uv[l].uv; uv[l].uv = (u[0] * sx + tx, u[1] * sy + ty)
def main(work, out, k, n):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); C = {}
    for root in ("factory-out", "enriched"):
        for p in Path(work, root).glob("*/*/*.json"):
            if p.stem == p.parent.name and (p.stem in Pn.PROTO or p.stem.startswith("signature-estate") and "estate-lemuria-signature-estate" in Pn.PROTO): C[p.stem] = p
    only = sys.argv[5].split(',') if len(sys.argv) > 5 else None
    for i, p in [q for q in sorted(C.items()) if not only or q[0] in only][k::n]:
        r = json.loads(p.read_text()); src = p.parent / r["files"]["hero"]["file"]; bl.reset(); bpy.ops.import_scene.gltf(filepath=str(src)); ob = [o for o in bpy.context.view_layer.objects if not o.name.startswith("Icosphere")]; [E.part_twins(o) for o in ob if o.type == "MESH"]
        flat_uvs(ob)
        for o in bpy.context.view_layer.objects: o.select_set(o in ob)
        q = out / f"{i}-unreal.glb"; bpy.ops.export_scene.gltf(filepath=str(q), export_format="GLB", use_selection=True, export_yup=True, export_image_format="JPEG", export_image_quality=88, export_extras=True, export_animations=False); e, g = validate.check_glb(q, "unreal"); a = validate.check_glb(src, "x")[1]["tri"]; web = [x for x in g["j"].get("extensionsRequired", [])]; c = copies(src) if g["tri"] != a else 0; w = "ok  " if a - c <= g["tri"] <= a and not web else "FAIL"
        (out / f"{i}-unreal.json").write_text(json.dumps(dict(id=i, file=q.name, bytes=q.stat().st_size, sha256=sha(q), triangles=g["tri"], exact_copies_dropped=a - g["tri"], from_file=src.name, extensions_required=web, opened_in_unreal=False), indent=1)); print(w, i, g["tri"], a, web, q.stat().st_size // 1024, "KB", flush=True)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
