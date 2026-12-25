"""Opens every master and re-imports every GLB in Blender, then compares with the record.  python reimport.py ASSETS PART OF"""
import json, sys
from pathlib import Path
import bpy
def tris(objs): n = 0; [o.data.calc_loop_triangles() for o in objs]; return sum(len(o.data.loop_triangles) for o in objs)
if __name__ == "__main__":
    D = sorted(p.parent for p in Path(sys.argv[1]).glob("*/*/*.json") if p.stem == p.parent.name)[int(sys.argv[2])::int(sys.argv[3])]; bad = 0
    for d in D:
        r = json.loads((d / (d.name + ".json")).read_text()); e = []
        for k in ("hero", "runtime", "lod1", "collision", "nav"):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(d / r["files"][k]["file"])); m = [o for o in bpy.data.objects if o.type == "MESH"]; t = tris(m); w = r["files"][k]["triangles"]
            if abs(t - w) > max(2, .001 * w): e.append(f"{k} {t} of {w} triangles")
            if k == "hero":
                lv = sum(o.name.startswith("door_") for o in m)
                if lv != r["doors"]["leaves"]: e.append(f"{lv} door leaves, {r['doors']['leaves']} recorded")
                if any(i.size[0] == 0 for i in bpy.data.images if i.type == "IMAGE"): e.append("texture did not load")
        bpy.ops.wm.open_mainfile(filepath=str(d / r["files"]["master"]["file"])); c = {x.name for x in bpy.data.collections}
        for n in ("Architecture", "DayRig", "NightRig", "Anchors", "Collision", "Nav", "Cameras"): n in c or e.append(f"master lacks {n}")
        gone = [i.filepath for i in bpy.data.images if i.source == "FILE" and not Path(bpy.path.abspath(i.filepath)).exists()]
        if gone: e.append(f"master misses {len(gone)} textures")
        bad += bool(e); print("FAIL" if e else "ok  ", d.name, e, flush=True)
    print("part", sys.argv[2], len(D), "assets", bad, "bad"); sys.exit(bool(bad))
