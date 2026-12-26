"""Fills what enrich.py could not take from the source: a lighter version, and collision and walking surface measured on the model itself.
python complete.py ENRICHED PART OF [--only REGEX]      Adds to the asset's folder, its .blend and its record. The game file is never changed."""
import json, re, sys, time
from pathlib import Path
import numpy as np
import enrich as E, gridwalk
from enrich import bl, bpy, validate, sha, solid
def world_tris(p):
    s = bl.reset(); bpy.ops.import_scene.gltf(filepath=str(p)); bpy.context.view_layer.update(); T = []; ob = [o for o in s.objects if o.type == "MESH" and o.name.split(".")[0].lower() != "collider"]
    for o in ob:
        o.data.calc_loop_triangles(); V = np.array([v.co for v in o.data.vertices]).reshape(-1, 3); M = np.array(o.matrix_world); I = np.array([t.vertices[:] for t in o.data.loop_triangles], int).reshape(-1, 3); m = [(q.name if q else "") for q in o.data.materials] or [""]; k = np.array([not re.search("water|leaf|foliage|glow|flame|lamp|light|grass|air", m[min(t.material_index, len(m) - 1)], re.I) for t in o.data.loop_triangles], bool); T.append((V @ M[:3, :3].T + M[:3, 3])[I[k]])
    T = np.vstack(T); return s, ob, np.stack([T[..., 0], T[..., 2], -T[..., 1]], -1)
def reduce(ob, s, want, tri, name):
    c = []
    for o in ob: q = o.copy(); q.data = o.data.copy(); s.collection.objects.link(q); c.append(q)
    for o in s.objects: o.select_set(False)
    for q in c: q.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; len(c) > 1 and bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; q.name = name; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); w = q.modifiers.new("w", "WELD"); w.merge_threshold = .004; d = q.modifiers.new("d", "DECIMATE"); d.ratio = min(1, want / tri); q.data = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); q.modifiers.clear(); return q
def one(d):
    t0 = time.time(); a = d.name; J = d / f"{a}.json"; r = json.loads(J.read_text()); F = r["files"]; did = []; rec = lambda p, **k: dict(file=p.name, bytes=p.stat().st_size, sha256=sha(p), **k); src = d / F["runtime"]["file"]; s, ob, T = world_tris(src); tri = F["runtime"]["triangles"]
    if "lod1" not in F:
        big = r["family"] == "temple-of-resonance"; q = reduce(ob, s, 58000 if big else 13000, tri, a + "-lod1"); p = d / f"{a}-lod1.glb"; bl.export([q], p); e, i = validate.check_glb(p, "lod1"); F["lod1"] = rec(p, triangles=i["tri"], draws=i["draws"], reduced_from="runtime"); did.append(f"lod1 {i['tri']}"); bpy.data.objects.remove(q)
    if "collision" not in F or "nav" not in F:
        F["collision"] = solid(d / f"{a}-collision.glb", T.reshape(-1, 3), "collision"); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); half = float(max(np.abs(lo).max(), np.abs(hi).max()) + 4); best = None
        for sp in ((0, 0, hi[2] + 2), (0, 0, lo[2] - 2), (hi[0] + 2, 0, 0)):
            w = gridwalk.walk(T, sp, half)
            if best is None or w["area"] > best["area"] * 1.05: best = w; at = sp
        w = best; P, _ = gridwalk.points(T, .15); n = int(2 * half / .2) + 3; top = np.full(n * n, -99.); c = lambda x: np.clip(np.floor((x + half) / .2).astype(int) + 1, 0, n - 1); np.maximum.at(top, c(P[:, 0]) * n + c(P[:, 2]), P[:, 1]); cov = float((top[w["ix"] * n + w["iz"]] > w["y"] + 1.7).sum() * .04); F["nav"] = solid(d / f"{a}-nav.glb", gridwalk.mesh(w), "nav"); r["nav"] = dict(method="measured on the model: 0.2 m grid, 0.36 m steps, 1.7 m head room", agent_radius_m=0., start=[round(float(v), 2) for v in at], area_m2=round(w["area"], 1), covered_m2=round(cov, 1), rooms_reached=[], rooms_missed=[]); r["colliders"] = "whole model"; did.append(f"walk {w['area']:.0f} m2, under cover {cov:.0f}")
    bpy.ops.wm.open_mainfile(filepath=str(d / F["master"]["file"])); s = bpy.context.scene
    for k, n in (("collision", "Collision"), ("nav", "Nav")):
        if did and not any(o.name.startswith(k) for o in s.objects):
            old = set(s.objects); bpy.ops.import_scene.gltf(filepath=str(d / F[k]["file"]))
            for o in set(s.objects) - old: [c.objects.unlink(o) for c in o.users_collection]; bl.coll(n).objects.link(o); o.hide_render = True; o.hide_viewport = True
    if did: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile(compress=True); F["master"] = rec(d / F["master"]["file"]); J.write_text(json.dumps(r, indent=1))
    return f"ok   {a} {time.time() - t0:.0f}s {'; '.join(did) or 'nothing missing'}"
if __name__ == "__main__":
    a = sys.argv; rx = a[a.index("--only") + 1] if "--only" in a else "."; L = [p.parent for p in sorted(Path(a[1]).glob("*/*/*.json")) if p.stem == p.parent.name and re.search(rx, f"{p.parent.parent.name}/{p.stem}")]; L = [d for d in L if not {"lod1", "collision", "nav"} <= set(json.loads((d / f"{d.name}.json").read_text())["files"])][int(a[2])::int(a[3])]
    for d in L:
        try: print(one(d), flush=True)
        except Exception as x: import traceback; print("FAIL", d.name, repr(x), traceback.format_exc().splitlines()[-4:-1], flush=True)
