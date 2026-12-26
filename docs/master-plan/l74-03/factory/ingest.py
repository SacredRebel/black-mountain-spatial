"""Existing models, unchanged: import -> compare -> editable .blend, collision mesh, day thumbnail, audit.
python ingest.py OUT PART OF   (sources listed in SOURCES)"""
import json, math, os, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import bl, bpy, ir, validate
from geom import G
R = Path(os.environ.get("L74_RECOVERY", "/home/user/recovery")); SP = Path(__file__).resolve().parents[4]; W = R / "lw/assets/export/worlds"
SOURCES = [("worlds-" + d, sorted(p for p in (W / d).glob("*.glb") if "lod1" not in p.name)) for d in ("drawn", "estates", "residences", "resort", "sacred", "village", "landmarks", "lemurian-sanctuary", "sanctuary-kit")] + [("spatial-l66-04-masterworks", sorted(p for p in (SP / "docs/master-plan/l66-04/concepts").glob("*/*.glb") if "lod1" not in p.name)), ("spatial-l72-06-temple", sorted(p for p in (SP / "docs/master-plan/l72-06/concepts").glob("*/*.glb") if "lod1" not in p.name)), ("spatial-l70-residences", sorted(p for p in (SP / "docs/master-plan/l70-residences/models").glob("*.glb") if "lod1" not in p.name)),
           ("signature-1.1.0", sorted((SP / "docs/master-plan/l66/library/lemuria-signature-estate").glob("*lod*0*.glb"))), ("signature-1.2.0", sorted((R / "sig120/x").rglob("*lod-0.glb"))), ("l60-generators", [R / "work/bmprod/runs/bm-estate__majestic-studios/ws/majestic/majestic-studios.desktop.glb", R / "work/bmprod/runs/bm-estate__living-water/ws/living-water/living-water.glb", R / "work/bmprod/runs/bm-estate__oak-sanctuary/ws/v21c/oak-sanctuary.glb"])]
def one(group, p, out):
    aid = p.stem.replace(".desktop", "") if p.stem != "lod-0" else "signature-estate-1-2-0"; aid = "signature-estate-1-1-0" if group == "signature-1.1.0" else aid; D = out / group / aid; f = D / f"{aid}.json"
    if f.exists(): return "kept " + aid
    D.mkdir(parents=True, exist_ok=True); s = bl.reset(); t = time.time(); j, B = validate.glb(p); err, inf = validate.check_glb(p, "lod1"); ext = {}
    for n in [*j["nodes"], *j.get("scenes", [])]:
        if isinstance(n.get("extras"), dict) and ("colliders" in n["extras"] or "doors" in n["extras"]): ext = n["extras"]
    bpy.ops.import_scene.gltf(filepath=str(p)); ob = [o for o in s.objects if o.type == "MESH"]; dg = bpy.context.evaluated_depsgraph_get(); tri = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for o in ob:
        o.data.calc_loop_triangles(); tri += len(o.data.loop_triangles); n = len(o.data.vertices)
        if n: V = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; lo, hi = np.minimum(lo, V.min(0)), np.maximum(hi, V.max(0))
    files = {}
    if ext.get("colliders"):
        g = G().at("c"); [g.box(c["min"][0], -c["max"][2], c["min"][1], c["max"][0], -c["min"][2], c["max"][1], "collision") for c in ext["colliders"]]
        if g.groups: o = bl.mesh("collision", g.groups["c"], textured=False, coll=bl.coll("Collision"), lift=0.); bl.export([o], D / f"{aid}-collision.glb", uv=False); o.hide_render = o.hide_viewport = True; q = D / f"{aid}-collision.glb"; files["collision"] = dict(file=q.name, bytes=q.stat().st_size, sha256=ir.sha(q))
    s["source"] = str(p.name); s["source_sha256"] = ir.sha(p); s.world = bl.world(True); l = bpy.data.lights.new("sun_day", "SUN"); l.energy = 2.6; l.angle = .009; o = bpy.data.objects.new("sun_day", l); o.rotation_euler = (math.radians(54), 0, math.radians(-40)); s.collection.objects.link(o); own = bpy.data.materials.get("roof_sod")
    if own: own.name = "_own"
    gr = bl.ground(); made = bpy.data.materials.get("roof_sod"); made.name = "render_ground_sod"
    if own: own.name = "roof_sod"
    gr.location.z = bl.LIFT + max(-.02, min(0, lo[2])) - .004; c = (lo + hi) / 2; r = np.linalg.norm((hi - lo)[:2]) / 2
    r = min(r, 90); cam = bl.camera("cam_day", (c[0] + r * 1.25, c[1] - r * 1.75, max(hi[2] * .9, r * .75)), (c[0], c[1], lo[2] + (hi[2] - lo[2]) * .35), 30); s.camera = cam; bpy.ops.file.pack_all(); b = D / f"{aid}.blend"; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(b), compress=True); files["master"] = dict(file=b.name, bytes=b.stat().st_size, sha256=ir.sha(b)); w = D / f"{aid}-day.webp"; bl.render(cam, w, 640, 360, 16); files["thumb_day"] = dict(file=w.name, bytes=w.stat().st_size, sha256=ir.sha(w))
    src = str(p.relative_to(SP)) if SP in p.parents else str(p.relative_to(R)); lod = next((x for x in (p.with_name(p.stem + "-lod1.glb"), p.with_name("lod-1.glb")) if x.exists()), None)
    f.write_text(json.dumps(dict(schema="lemuria-l74-ingest/1", id=aid, group=group, source=dict(file=src, sha256=ir.sha(p), bytes=p.stat().st_size), geometry="unchanged copy of the source", triangles=dict(source=inf["tri"], after_import=tri), draws=inf["draws"], size_m=[round(float(x), 2) for x in (hi - lo)[[0, 2, 1]]], materials=[m.get("name") for m in j.get("materials", [])], textures=len(j.get("images", [])), uvs=any("TEXCOORD_0" in q_["attributes"] for m in j["meshes"] for q_ in m["primitives"]), lod1=bool(lod), colliders=len(ext.get("colliders", [])), doors=len(ext.get("doors", [])), stairs=len(ext.get("stairs", [])), rooms=len(ext.get("rooms", [])), obstacles=len(ext.get("obstacles", [])), file_errors=err, files=files), indent=1)); return f"done {aid} {time.time() - t:.0f}s {inf['tri']} {tri}"
if __name__ == "__main__":
    out, i, n = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); L = [(g, p) for g, P in SOURCES for p in P]; print(len(L))
    for g, p in L[i::n]:
        try: print(one(g, p, out), flush=True)
        except Exception as e: print("FAIL", p, repr(e), flush=True)
