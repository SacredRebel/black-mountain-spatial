"""Copies of the first-playable models for engines that cannot read WebP textures: the same textured model with JPEG/PNG maps and no required extensions.
python unreal.py WORK OUT PART OF      Not opened in Unreal here: there is no Unreal in this environment."""
import json, sys
from pathlib import Path
import enrich as E
from enrich import bl, bpy, validate, sha
import production as Pn
def main(work, out, k, n):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); C = {}
    for root in ("factory-out", "enriched"):
        for p in Path(work, root).glob("*/*/*.json"):
            if p.stem == p.parent.name and (p.stem in Pn.PROTO or p.stem.startswith("signature-estate") and "estate-lemuria-signature-estate" in Pn.PROTO): C[p.stem] = p
    for i, p in sorted(C.items())[k::n]:
        r = json.loads(p.read_text()); src = p.parent / r["files"]["hero"]["file"]; bl.reset(); bpy.ops.import_scene.gltf(filepath=str(src)); ob = [o for o in bpy.context.scene.objects if not o.name.startswith("Icosphere")]
        for o in bpy.context.scene.objects: o.select_set(o in ob)
        q = out / f"{i}-unreal.glb"; bpy.ops.export_scene.gltf(filepath=str(q), export_format="GLB", use_selection=True, export_yup=True, export_image_format="JPEG", export_image_quality=88, export_extras=True, export_animations=False); e, g = validate.check_glb(q, "unreal"); a = validate.check_glb(src, "x")[1]["tri"]; web = [x for x in g["j"].get("extensionsRequired", [])]; w = "ok  " if abs(g["tri"] - a) <= a * .001 and not web else "FAIL"
        (out / f"{i}-unreal.json").write_text(json.dumps(dict(id=i, file=q.name, bytes=q.stat().st_size, sha256=sha(q), triangles=g["tri"], from_file=src.name, extensions_required=web, opened_in_unreal=False), indent=1)); print(w, i, g["tri"], a, web, q.stat().st_size // 1024, "KB", flush=True)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
