"""Scene organisation, world-space geometry access and metric checks (runs inside Blender)."""
from __future__ import annotations

import math
import re

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Collection naming used by the existing generators; tools read these, never rename them.
ARCHITECTURE = "Architecture"
INTERIORS = "Interiors"
LANDSCAPE = "Landscape"
ENCLOSED_FLOORS = "Enclosed floors"
BLOCKING = "Blocking geometry"


def collection(name: str, parent=None, create=True):
    coll = bpy.data.collections.get(name)
    if coll is None and create:
        coll = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(coll)
    return coll


def organize(rules: dict[str, str], scene=None) -> dict:
    """Link objects into collections by name pattern: {regex: collection}. Additive only.

    Objects keep their existing collections, so generators that look objects up by
    collection continue to work. Returns {collection: [object names newly linked]}.
    """
    scene = scene or bpy.context.scene
    moved = {}
    compiled = [(re.compile(p), name) for p, name in rules.items()]
    for obj in scene.objects:
        for pattern, name in compiled:
            if pattern.search(obj.name):
                coll = collection(name)
                if obj.name not in coll.objects:
                    coll.objects.link(obj)
                    moved.setdefault(name, []).append(obj.name)
                break
    return moved


def objects_in(names, types=("MESH",), visible_only=False):
    """Objects in any of the named collections (recursively)."""
    seen = {}
    for name in ([names] if isinstance(names, str) else names):
        coll = bpy.data.collections.get(name)
        if not coll:
            continue
        for obj in coll.all_objects:
            if obj.type in types and (not visible_only or not obj.hide_render):
                seen[obj.name] = obj
    return list(seen.values())


def mesh_objects(scene=None, visible_only=True):
    scene = scene or bpy.context.scene
    return [o for o in scene.objects if o.type == "MESH" and (not visible_only or not o.hide_render)]


def evaluated_bmesh(obj, depsgraph=None, world=True):
    depsgraph = depsgraph or bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    bm = bmesh.new()
    try:
        bm.from_object(evaluated, depsgraph)
    except ValueError:
        # Objects excluded from the evaluated view layer (e.g. a hidden collision collection)
        # have no evaluated mesh; their authored mesh is the geometry the generator wrote.
        bm.from_mesh(obj.data)
    if world:
        bm.transform(obj.matrix_world)
    return bm


def world_bounds(objects, depsgraph=None):
    lo = Vector((math.inf,) * 3)
    hi = Vector((-math.inf,) * 3)
    for obj in objects:
        for corner in obj.bound_box:
            p = obj.matrix_world @ Vector(corner)
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def bvh_for(objects, depsgraph=None, epsilon=0.0):
    """One BVH over the evaluated world-space triangles of `objects`."""
    depsgraph = depsgraph or bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for obj in objects:
        bm = evaluated_bmesh(obj, depsgraph)
        offset = len(verts)
        verts.extend(v.co.copy() for v in bm.verts)
        polys.extend(tuple(v.index + offset for v in f.verts) for f in bm.faces)
        bm.free()
    return BVHTree.FromPolygons(verts, polys, epsilon=epsilon) if polys else None


def unit_report(scene=None) -> dict:
    """Metric scale verification: scene units and unapplied object scales."""
    scene = scene or bpy.context.scene
    us = scene.unit_settings
    scaled = []
    for obj in scene.objects:
        if obj.type == "MESH":
            s = obj.matrix_world.to_scale()
            if any(abs(c) < 1e-9 for c in s):
                scaled.append({"object": obj.name, "scale": list(s), "issue": "zero scale"})
            elif min(s) < 0:
                scaled.append({"object": obj.name, "scale": list(s), "issue": "negative scale (mirrored normals)"})
    return {
        "system": us.system,
        "scale_length": us.scale_length,
        "length_unit": us.length_unit,
        "metric": us.system == "METRIC" and abs(us.scale_length - 1.0) < 1e-9,
        "problem_scales": scaled,
    }


def upward_area(objects, min_normal_z=0.99, depsgraph=None) -> float:
    """Sum of upward-facing face area in world space (m²): enclosed slab measurement basis."""
    total = 0.0
    for obj in objects:
        bm = evaluated_bmesh(obj, depsgraph)
        for face in bm.faces:
            if face.normal.z >= min_normal_z:
                total += face.calc_area()
        bm.free()
    return total


def floor_areas(enclosed=ENCLOSED_FLOORS, by_level_tolerance=0.25) -> dict:
    """Enclosed floor area by level from the enclosed-floor collection, top faces only.

    Terraces, pools, courtyards and landscape are excluded by construction: they are not in
    the enclosed-floor collection. Returns per-object and per-level figures in m² and ft².
    """
    objs = objects_in(enclosed)
    rows, levels = [], {}
    for obj in objs:
        bm = evaluated_bmesh(obj)
        area, zs = 0.0, []
        for face in bm.faces:
            if face.normal.z >= 0.99:
                area += face.calc_area()
                zs.append(face.calc_center_median().z)
        bm.free()
        z = round(max(zs), 3) if zs else None
        rows.append({"object": obj.name, "top_z_m": z, "area_m2": round(area, 3)})
        if z is not None:
            key = next((k for k in levels if abs(k - z) <= by_level_tolerance), z)
            levels[key] = levels.get(key, 0.0) + area
    total = sum(r["area_m2"] for r in rows)
    return {
        "basis": f"Upward faces of objects in collection '{enclosed}'",
        "objects": rows,
        "levels": [{"top_z_m": k, "area_m2": round(v, 3), "area_ft2": round(v / 0.09290304, 1)}
                   for k, v in sorted(levels.items())],
        "enclosed_total_m2": round(total, 3),
        "enclosed_total_ft2": round(total / 0.09290304, 1),
        "found": bool(objs),
    }


def classify_exterior_areas(patterns=None) -> dict:
    """Separately measured non-enclosed areas (terraces, pools, courtyards) by name pattern."""
    patterns = patterns or {
        "terraces": r"(?i)terrace|deck|balcon|loggia",
        "pools": r"(?i)pool|pond|basin|water surface",
        "courtyards": r"(?i)court|patio|plaza",
    }
    out = {}
    for key, pattern in patterns.items():
        regex = re.compile(pattern)
        objs = [o for o in mesh_objects() if regex.search(o.name)
                and o.name not in {x.name for x in objects_in(ENCLOSED_FLOORS)}]
        out[key] = {"objects": len(objs), "upward_area_m2": round(upward_area(objs), 2),
                    "basis": f"upward faces of objects matching {pattern}; name-inferred, review required"}
    return out
