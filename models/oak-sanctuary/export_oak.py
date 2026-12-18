"""Export V21-C runtime visuals through the recovered V21-B GLB batch exporter."""
import ast
import hashlib
import json
import math
import os
import shutil
import struct
from collections import defaultdict
from pathlib import Path

import bpy

root = Path(__file__).resolve().parent
base = Path(os.environ.get("OAK_BASE", root.parents[1] / "v21b-delivery/oak-sanctuary"))
s = bpy.context.scene
source = base / "build_oak_estate.py"
tree = ast.parse(source.read_text())
names = {"export_meshes", "walkable_prefixes"}
definitions = [
    node for node in tree.body
    if (isinstance(node, ast.FunctionDef) and node.name in names)
    or (isinstance(node, ast.Assign)
        and any(getattr(target, "id", None) in names for target in node.targets))
]
if len(definitions) != len(names):
    raise RuntimeError("The pinned V21-B asset export functions changed")
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(source), "exec"), globals())

# Translate authored Blender-only procedural channels into reviewable PBR
# factors. The stored Blender source retains the full material graph.
for material in bpy.data.materials:
    if not material.use_nodes:
        continue
    shader = material.node_tree.nodes.get("Principled BSDF")
    if not shader:
        continue
    for name in ("Base Color", "Normal", "Roughness"):
        socket = shader.inputs[name]
        for link in list(socket.links):
            material.node_tree.links.remove(link)
    shader.inputs["Base Color"].default_value = (*material.diffuse_color[:3], 1)
    shader.inputs["Coat Weight"].default_value = 0
    shader.inputs["Emission Strength"].default_value = min(1, shader.inputs["Emission Strength"].default_value)

ground = bpy.data.objects["Synthetic estate grade"]
blocking = bpy.data.collections["Blocking geometry"]
detail = bpy.data.collections["V21-C | Architectural and garden detailing"]
base_mesh = [
    item for item in s.objects
    if item.type == "MESH" and item != ground and item.name not in blocking.objects and item.name not in detail.objects
]
# Keep deck furniture and garden walls in the source. Their volumes would
# otherwise require a new collider review in the built study.
exterior_details = [
    item for item in detail.objects if item.type == "MESH"
    and item.name.startswith(("Bronze pergola shoe", "Oak pergola bracket",
                              "Recessed terrace light housing", "Rear terrace integrated tread trim"))
]
desktop = [item for item in base_mesh if not item.hide_render] + exterior_details
for item in detail.objects:
    if item.type == "MESH" and item.name.startswith("Live oak | hand-shaped"):
        desktop.append(item)
mobile = [
    item for item in base_mesh if not item.name.startswith(
        ("Estate grove crown", "Orchard crown", "Upper terrace vertical guard"))
] + exterior_details
bpy.context.view_layer.update()
export_meshes("oak-sanctuary.glb", desktop)
export_meshes("oak-sanctuary-mobile.glb", mobile, mobile=True)

for name in ("oak-estate-study-ground.glb", "oak-estate-study-ground-collision.glb",
             "oak-sanctuary-collision.glb"):
    shutil.copyfile(base / name, root / name)
metadata = json.loads((base / "navigation.json").read_text())
metadata["version"] = "0.22.0"
metadata["build_source"] = "refine_oak.py"
metadata["v21c_scope"] = "Revised PBR factors, exterior trim and detailed desktop foreground oak meshes. Verified V21-B collision retained."
for name in ("oak-sanctuary.glb", "oak-sanctuary-mobile.glb"):
    data = (root / name).read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    document = json.loads(data[20:20 + length])
    assert not document.get("extensionsUsed"), document.get("extensionsUsed")
    assert not document.get("images") and not document.get("textures")
    primitives = [p for mesh in document["meshes"] for p in mesh["primitives"]]
    metadata["files"][name] = {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "mesh_primitives": len(primitives),
        "triangles": sum(document["accessors"][p["indices"]]["count"] // 3 for p in primitives),
        "materials": len(document.get("materials", [])),
    }
(root / "navigation.json").write_text(json.dumps(metadata, indent=2) + "\n")
