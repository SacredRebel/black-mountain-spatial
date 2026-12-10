"""Audit shipped Living Water variants and the authored route with Blender's BVH."""
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(sys.argv[sys.argv.index("--")+1])
plan = json.loads((root / "navigation.json").read_text())

def glb_audit(filename, runtime=False):
    source = root / filename
    data = source.read_bytes()
    magic, version, length, json_len, chunk_type = struct.unpack_from("<4sIIII", data)
    assert (magic, version, length, chunk_type) == (b"glTF", 2, len(data), 0x4E4F534A)
    doc = json.loads(data[20:20+json_len])
    assert len(data) < 32 * 1024 * 1024
    assert not doc.get("extensionsRequired")
    assert not doc.get("extensionsUsed")
    assert not doc.get("images")
    instances = Counter(node["mesh"] for node in doc["nodes"] if "mesh" in node)
    primitives, triangles = 0, 0
    for index, count in instances.items():
        for primitive in doc["meshes"][index]["primitives"]:
            assert primitive.get("mode", 4) == 4
            indices = primitive.get("indices", primitive["attributes"]["POSITION"])
            assert doc["accessors"][indices]["count"] % 3 == 0
            triangles += count * doc["accessors"][indices]["count"] // 3
            primitives += count
    if runtime:
        assert primitives <= 24
    else:
        for node in doc["nodes"]:
            if "mesh" in node:
                assert node["name"].startswith(("COL_WALK_", "COL_BLOCK_"))
    return {"bytes": len(data), "triangles": triangles, "meshPrimitives": primitives,
            "extensionsUsed": doc.get("extensionsUsed", []), "images": len(doc.get("images", []))}

assets = {f: glb_audit(f, f!="living-water-collision.glb") for f in (
    "living-water.glb", "living-water-mobile.glb", "living-water-collision.glb")}
assert assets["living-water-mobile.glb"]["triangles"] < assets["living-water.glb"]["triangles"]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def bounds(filename):
    reset()
    bpy.ops.import_scene.gltf(filepath=str(root / filename))
    points = []
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
    points = [(p.x,p.z,-p.y) for p in points]
    return [[round(fn(p[axis] for p in points),4) for axis in range(3)] for fn in (min,max)]

for name in assets:
    assets[name]["boundsMinMaxM"] = bounds(name)

reset()
bpy.ops.import_scene.gltf(filepath=str(root / plan["collision"]["path"]))
def tree(prefix):
    verts, faces = [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(prefix):
            continue
        offset = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    assert verts and faces, prefix
    return BVHTree.FromPolygons(verts, faces)

support = tree("COL_WALK_")
obstacles = tree("COL_BLOCK_")
sample_count = 0
edge_count = 0
radius = .30
route = [Vector(plan["anchors"][anchor]) for anchor in plan["route"]]
for start, end in zip(route, route[1:]):
    steps = math.ceil((end-start).length / .20)
    for step in range(steps+1):
        anchor = start.lerp(end, step/steps)
        # Nine floor/body checks over a player footprint at each center.
        offsets = [(0,0)] + [(radius*math.cos(i*math.tau/8),radius*math.sin(i*math.tau/8)) for i in range(8)]
        for dx,dz in offsets:
            x, y = anchor.x + dx, -anchor.z - dz
            location, *_ = support.ray_cast(Vector((x,y,anchor.y+.34)), Vector((0,0,-1)), .68)
            assert location is not None and abs(location.z-anchor.y) < .003, (start[:],end[:],anchor[:],dx,dz)
            obstacle, *_ = obstacles.ray_cast(Vector((x,y,anchor.y+.025)), Vector((0,0,1)), 1.78)
            assert obstacle is None, (start[:],end[:],anchor[:],dx,dz)
            sample_count += 1
    edge_count += 1

plan["boundsMinMaxM"] = assets["living-water.glb"]["boundsMinMaxM"]
(root / "navigation.json").write_text(json.dumps(plan, indent=2)+"\n")
report = {"assets": assets, "route": {"consecutiveEdges": edge_count, "floorAndObstacleChecks": sample_count,
    "maximumStepSpacingM": .20, "playerRadiusM": radius, "playerHeightM": 1.805,
    "supportHeightToleranceM": .003, "passed": True,
    "method": "Sampled downward floor rays and upward body rays on reimported collision GLB; no runtime play test."}}
(root / "verification.json").write_text(json.dumps(report, indent=2)+"\n")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def catalog_file(name):
    report = assets[name]
    lower, upper = report["boundsMinMaxM"]
    return {
        "path": f"models/living-water/{name}",
        "sha256": digest(root / name),
        "bytes": report["bytes"],
        "bounds": {"min": lower, "max": upper},
    }

catalog = {
    "id": plan["id"],
    "version": "1.0.0",
    "source_sha256": digest(root / "living-water.blend"),
    "authority": "proposal",
    "placement": None,
    "units": "m",
    "axes": "gltf-y-up",
    "lods": [
        {"level": 0, **catalog_file("living-water.glb")},
        {"level": 1, **catalog_file("living-water-mobile.glb")},
    ],
    "collision": catalog_file("living-water-collision.glb"),
    "material_refs": ["limestone", "oak", "bronze", "basalt", "meadow", "lagoon"],
    "navigation_anchors": [
        {"id": name, "position_m": point}
        for name, point in plan["anchors"].items()
    ],
}
(root / "asset-catalog-entry.json").write_text(json.dumps(catalog, indent=2) + "\n")
print(json.dumps(report, indent=2))
