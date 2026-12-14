"""Verify imported V21 GLB collision geometry with Blender BVH queries.

Run: blender -b -t 1 --python-exit-code 1 -P verify_oak_estate.py
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parent
metadata = json.loads((root / "navigation.json").read_text())
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for key in ("study_ground_collision", "building_collision"):
    bpy.ops.import_scene.gltf(filepath=str(root / metadata[key]))

def geometry_tree(objects):
    vertices = []
    faces = []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vert.co for vert in obj.data.vertices)
        faces.extend(tuple(i + offset for i in face.vertices) for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, faces)

colliders = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
assert all(obj.name.startswith(("Walkable", "Blocking")) for obj in colliders)
walkable = geometry_tree(obj for obj in colliders if obj.name.startswith("Walkable"))
blocking = geometry_tree(obj for obj in colliders if obj.name.startswith("Blocking"))
down = Vector((0, 0, -1))

def to_blender(position):
    x, y, z = position
    return Vector((x, -z, y))

def floor_at(point, tolerance=.16):
    hit = walkable.ray_cast(point + Vector((0, 0, .4)), down, .8)[0]
    assert hit is not None and abs(hit.z - point.z) <= tolerance, (tuple(point), tuple(hit) if hit else None)
    return hit

results = {}

def check_route(name, vectors):
    samples = 0
    for a, b in zip(vectors, vectors[1:]):
        delta = b - a
        length = delta.length
        forward = delta.normalized()
        left = Vector((-delta.y, delta.x, 0)).normalized()
        for side in (-.24, 0, .24):
            for height in (.35, .8, 1.55):
                start = a + left * side + Vector((0, 0, height))
                hit = blocking.ray_cast(start, forward, length)[0]
                assert hit is None, (name, tuple(a), tuple(b), tuple(hit))
        count = math.ceil(length / .2)
        for index in range(count + 1):
            floor_at(a.lerp(b, index / count))
            samples += 1
    results[name] = {"clearance_width_m": .48, "walkable_floor_samples": samples}

for name, positions in metadata["routes"].items():
    check_route(name, [to_blender(pos) for pos in positions])
check_route("guest pavilion doorway", [
    Vector((38, 15.5, 0)), Vector((38, 17.6, 0)), Vector((38, 20, 0)),
])

rises = []
for i in range(20):
    y = -2.73 + .31 * i if i < 19 else 3.24
    expected = .175 * (i + 1)
    at = Vector((-2.8, y, expected))
    hit = walkable.ray_cast(at + Vector((0, 0, .01)), down, .03)[0]
    assert hit is not None, (i, tuple(at))
    rises.append(round(hit.z, 4))
results["stairs"] = {"tread_count": len(rises), "elevations_m": rises}

# Windows, room walls and exterior terrace rails must block a head-height ray.
for name, a, b in [
    ("flanking colonnade post", (2, -14.1, 1.55), (2, -13.1, 1.55)),
    ("front glazing", (-13, -9.4, 1.55), (-13, -8.2, 1.55)),
    ("interior partition", (1, -3.6, 1.55), (1, -2.2, 1.55)),
    ("terrace perimeter", (17, 0, 4.3), (18.2, 0, 4.3)),
]:
    a, b = Vector(a), Vector(b)
    ray = b - a
    assert blocking.ray_cast(a, ray.normalized(), ray.length)[0] is not None, name
    results[name] = {"blocks_ray": True}

evidence = {
    "scope": "Blender 4.3.2 imported collision GLBs, geometric sample only",
    "collision_files": [metadata["study_ground_collision"], metadata["building_collision"]],
    "routes": results,
}
(root / "navigation-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
print(json.dumps(evidence, indent=2))
