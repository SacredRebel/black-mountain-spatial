"""glTF export of selected objects with measured bounds (runs inside Blender)."""
from __future__ import annotations

import bpy

from . import scene as sc


def export_glb(path, objects, apply_modifiers=True, y_up=True):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_apply=apply_modifiers, export_yup=y_up, export_extras=True,
                              export_cameras=False, export_lights=False)
    lo, hi = sc.world_bounds(objects)
    size = hi - lo
    # Blender Z-up -> glTF Y-up: (x, y, z) -> (x, z, y) in extents.
    return {"file": str(path), "source_size_m_xyz_gltf": [round(size.x, 4), round(size.z, 4), round(size.y, 4)]}
