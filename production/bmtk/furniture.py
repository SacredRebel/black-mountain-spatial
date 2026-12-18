"""Furniture placement validation (runs inside Blender)."""
from __future__ import annotations

from mathutils import Vector

from . import integrity
from . import scene as sc


def validate(furniture, floors, walls, tolerance=0.06, allow=()):
    """Each piece must stand on an enclosed floor (or a declared support) and not cross walls."""
    findings = []
    floor_tree, _ = integrity._scene_bvh(floors)
    import re
    allowed = [re.compile(p) for p in allow]
    for obj in furniture:
        if any(p.search(obj.name) for p in allowed):
            continue
        lo, hi = sc.world_bounds([obj])
        centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 1e-3))
        hit = floor_tree.ray_cast(centre, Vector((0, 0, -1)), 4.0) if floor_tree else (None,)
        if hit[0] is None:
            findings.append({"check": "furniture-off-floor", "severity": "warning", "object": obj.name,
                             "detail": "no enclosed floor below its footprint centre"})
    crossing, total = integrity.intersections(list(furniture) + list(walls), max_report=200)
    names = {o.name for o in walls}
    for f in crossing:
        a, b = f["object"].split(" × ")
        if (a in names) != (b in names):
            findings.append({**f, "check": "furniture-intersects-wall"})
    return findings
