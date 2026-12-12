"""Stage: material and texture dependency validation."""
import bpy

from bmtk import integrity, scene as sc, stagekit

p = stagekit.params()
# Collision and other non-rendered collections carry no materials by design; they are
# named explicitly (never guessed) and listed in the result so the exclusion is visible.
excluded = {o.name for o in sc.objects_in(p.get("exclude_collections", [sc.BLOCKING]))}
targets = [o for o in sc.mesh_objects(visible_only=p.get("visible_only", True)) if o.name not in excluded]
findings, detail = integrity.materials_audit(targets)
for m in detail["materials"]:
    if not m["principled"]:
        findings.append({"check": "non-pbr-material", "severity": "warning", "object": m["material"],
                         "detail": "no Principled BSDF node; glTF export will lose its appearance"})
stagekit.finish(p, {"master": bpy.data.filepath, "objects_checked": len(targets), "excluded_collections": p.get("exclude_collections", [sc.BLOCKING]),
                     "objects_excluded": len(excluded), **detail}, findings)
