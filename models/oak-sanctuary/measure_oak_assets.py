"""Read the actual exported geometry and report metre-space dimensions."""
import json
from pathlib import Path
import struct

import bpy

root = Path(__file__).resolve().parent
results = {}
for path in sorted(root.glob("*.glb")):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(path))
    positions = []
    triangles = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        triangles += len(obj.data.loop_triangles)
        for vertex in obj.data.vertices:
            x, y, z = obj.matrix_world @ vertex.co
            positions.append((x, z, -y))
    data = path.read_bytes()
    chunk_length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + chunk_length])
    assert gltf["asset"]["version"] == "2.0"
    assert not gltf.get("extensionsUsed") and not gltf.get("images")
    primitives = [p for mesh in gltf["meshes"] for p in mesh["primitives"]]
    indexed_triangles = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in primitives)
    assert indexed_triangles == triangles, path
    lo = [round(min(point[d] for point in positions), 4) for d in range(3)]
    hi = [round(max(point[d] for point in positions), 4) for d in range(3)]
    results[path.name] = {
        "bounds_min_m": lo,
        "bounds_max_m": hi,
        "size_m": [round(b - a, 4) for a, b in zip(lo, hi)],
        "disk_bytes": len(data),
        "mesh_primitives": len(primitives),
        "triangles": triangles,
    }
(root / "model-measurements.json").write_text(json.dumps(results, indent=2) + "\n")
