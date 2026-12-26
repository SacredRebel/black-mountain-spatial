"""Opens every Blender master and every model file in Blender and compares triangles with the record.  python masters.py WORK PART OF"""
import json, sys
from pathlib import Path
import bpy
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
if __name__ == "__main__":
    D = sorted(p.parent for r in ("enriched", "objects") for p in Path(sys.argv[1], r).glob("*/*/*.json") if p.stem == p.parent.name)[int(sys.argv[2])::int(sys.argv[3])]; bad = n = 0
    for d in D:
        r = json.loads((d / (d.name + ".json")).read_text()); e = []
        for k, f in r["files"].items():
            p = d / f["file"]
            if p.suffix == ".blend":
                bpy.ops.wm.open_mainfile(filepath=str(p)); m = [o for o in bpy.data.objects if o.type == "MESH"]; miss = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()]
                if not m: e.append("master holds no mesh")
                if miss: e.append(f"master misses pictures {miss[:3]}")
            elif p.suffix == ".glb":
                bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(p)); n += 1; t = sum(tris(o) for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Icosphere")); w = f.get("triangles")
                if w and (t > w or t < w * .9): e.append(f"{k}: {t} of {w} triangles")
                elif w and t != w: print("note", d.name, k, f"Blender keeps {t} of {w}: exact copies and zero-area faces fall away", flush=True)
        if e: bad += 1; print("BAD ", d.name, e, flush=True)
    print("assets", len(D), "model files", n, "bad", bad, flush=True)
