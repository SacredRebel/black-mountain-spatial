"""Stage: material and texture dependency validation."""
import bpy

from bmtk import integrity, scene as sc, stagekit

p = stagekit.params()
targets = sc.mesh_objects(visible_only=p.get("visible_only", True))
findings, detail = integrity.materials_audit(targets)
for m in detail["materials"]:
    if not m["principled"]:
        findings.append({"check": "non-pbr-material", "severity": "warning", "object": m["material"],
                         "detail": "no Principled BSDF node; glTF export will lose its appearance"})
stagekit.finish(p, {"master": bpy.data.filepath, "objects_checked": len(targets), **detail}, findings)
