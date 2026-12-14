"""Extend the recovered Oak Sanctuary model using Blender 4.3.

Run: blender -b -t 1 --python-exit-code 1 -P build_oak_estate.py
Set OAK_RENDER=1 to produce architectural stills after exports.
"""
import hashlib
import json
import math
import os
import random
import struct
from collections import defaultdict
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

root = Path(__file__).resolve().parent
source = root / "recovered-v18/build_oak.py"
if not source.is_file():
    source = root / "build_oak.py"
# Reuse the V18 design through its generation boundary; V21 owns only exports
# and the estate additions. The recovered source remains an exact-head copy.
def direct_box(n, x, y, z, w, d, h, m, g="Architecture", bevel=0):
    mesh = bpy.data.meshes.new(n)
    vertices = [(-w/2, -d/2, -h/2), (w/2, -d/2, -h/2), (w/2, d/2, -h/2),
                (-w/2, d/2, -h/2), (-w/2, -d/2, h/2), (w/2, -d/2, h/2),
                (w/2, d/2, h/2), (-w/2, d/2, h/2)]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(m)
    obj = bpy.data.objects.new(n, mesh)
    obj.location = (x, y, z)
    groups[g].objects.link(obj)
    if bevel:
        modifier = obj.modifiers.new("Softened edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj

original = source.read_text().split("bpy.ops.wm.save_as_mainfile(", 1)[0]
# Keep V18 dimensions, materials and segmentation. Construct its repeated
# cuboids directly, eliminating context updates on each Blender operator.
begin = original.index("def box(")
end = original.index("floor_pieces=", begin)
original = original[:begin] + "box = direct_box\n" + original[end:]
os.environ["V18_OUTPUT"] = str(root)
exec(compile(original, str(source), "exec"), globals())

s.name = "Oak Sanctuary Estate | Synthetic study"
s["status"] = "Synthetic 40-acre architectural study. No approved parcel placement."
rng = random.Random(421)
s.camera.data.clip_end = 1400
for name in ("Study ground", "Pool coping", "Pool water surface"):
    obj = bpy.data.objects.get(name)
    if obj:
        bpy.data.objects.remove(obj, do_unlink=True)

# The inherited pergola has a continuous fascia. Leave a 3.73 m
# nominal arrival bay between the flanking posts at x = -2 and +2.
for obj in tuple(groups["Architecture"].objects):
    if obj.name.startswith("Curved arrival colonnade") and abs(obj.location.x) < .001:
        bpy.data.objects.remove(obj, do_unlink=True)

# One inherited oak sat where the V21 pond goes. Relocate all four pieces
# of that tree together into the buffer beyond the regeneration shelf.
for obj in groups["Landscape"].objects:
    if obj.name.startswith(("Oak trunk", "Oak crown")):
        if math.hypot(obj.location.x - 13, obj.location.y - 22) < 1.5:
            obj.location.x += 3
            obj.location.y += 12

site_group = "Synthetic 40-acre study ground"
collection = bpy.data.collections.new(site_group)
s.collection.children.link(collection)
groups[site_group] = collection

sand = mat("River gravel", (.49, .36, .23), .88)
grass = mat("Emerald native meadow", (.20, .29, .092), .91)
grasses = [
    grass,
    mat("Meadow shade", (.145, .22, .071), .91),
    mat("Meadow dapple", (.225, .31, .104), .91),
]
pool_blue = mat("Natural swimming pond | deep basin", (.025, .36, .31), .23, .18)
pool_shelf = mat("Natural swimming pond | shallows", (.088, .52, .42), .24, .12)
wood_warm = mat("Exterior white oak", (.35, .18, .078), .57)
moss = mat("Water garden reeds", (.077, .235, .12), .78)
flower = mat("Soft golden wildflowers", (.65, .39, .095), .73)
darksoil = mat("Planting soil", (.22, .132, .068), .86)
travertine = floor

# Local procedural detail stays editable in the Blender source. Standard PBR
# base values remain available in glTF without transmitting Blender-only nodes.
def mineral_grain(material, scale, strength, distance):
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4
    coords = nodes.new("ShaderNodeTexCoord")
    links.new(coords.outputs["Object"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])

for material in (stone, plaster, floor, sand, grass):
    mineral_grain(material, 8, .28, .025)
mineral_grain(oak, 24, .2, .009)
mineral_grain(pool_blue, 2, .17, .035)
shader = lamp.node_tree.nodes.get("Principled BSDF")
shader.inputs["Emission Color"].default_value = (1, .68, .31, 1)
shader.inputs["Emission Strength"].default_value = 1

width = 420
depth = 40 * 4046.8564224 / width

def ground_height(x, y):
    # Central circulation is measured at a stable finished grade.
    radius = math.hypot(x / 1.0, y / 1.35)
    influence = min(1, max(0, (radius - 64) / 112))
    return -.09 + influence * (3 * math.sin(x / 42) * math.cos(y / 61)
                               + 2.5 * math.sin((x + y) / 61))

def mesh_object(name, vertices, faces, materials, group="Landscape"):
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(vertices, [], faces)
    geometry.update()
    obj = bpy.data.objects.new(name, geometry)
    groups[group].objects.link(obj)
    for material in materials:
        geometry.materials.append(material)
    return obj

grid = 70
positions = []
for iy in range(grid + 1):
    y = depth * (iy / grid - .5)
    for ix in range(grid + 1):
        x = width * (ix / grid - .5)
        positions.append((x, y, ground_height(x, y)))
cells = []
for iy in range(grid):
    for ix in range(grid):
        first = iy * (grid + 1) + ix
        cells.append((first, first + 1, first + grid + 2, first + grid + 1))
ground = mesh_object("Synthetic estate grade", positions, cells, grasses, site_group)
for face in ground.data.polygons:
    face.use_smooth = True
    if math.hypot(face.center.x, face.center.y) > 75:
        face.material_index = rng.choices((0, 1, 2), (.82, .09, .09))[0]

def polygon_ring(name, center, radii, scales, heights, material, count=56):
    cx, cy = center
    rows = []
    for scale, height in zip(scales, heights):
        rows.extend(
            (cx + scale * radii[0] * (1 + .06 * math.sin(3 * angle)) * math.cos(angle),
             cy + scale * radii[1] * (1 + .06 * math.sin(3 * angle)) * math.sin(angle),
             height)
            for angle in (math.tau * i / count for i in range(count))
        )
    faces = [
        (row * count + i, row * count + (i + 1) % count,
         (row + 1) * count + (i + 1) % count, (row + 1) * count + i)
        for row in range(len(scales) - 1)
        for i in range(count)
    ]
    if scales[-1] < .1:
        faces.append(tuple(range(count * (len(scales) - 1), len(rows))))
    return mesh_object(name, rows, faces, [material])

pond_center = (5.2, 25)
pond_radii = (13.5, 6.1)
polygon_ring("Limestone pool edge", pond_center, pond_radii,
             (1.12, 1.04, .98), (-.085, .29, .19), stone)
polygon_ring("Mineral water | regeneration shelf", pond_center, pond_radii,
             (.985, .68), (.185, .185), pool_shelf)
polygon_ring("Mineral water | bathing basin", pond_center, pond_radii,
             (.685, .02), (.187, .187), pool_blue)

def path_strip(name, points, half_width, material):
    vertices = []
    for i, point in enumerate(points):
        before = Vector(points[max(0, i - 1)])
        after = Vector(points[min(len(points) - 1, i + 1)])
        tangent = (after - before).normalized()
        normal = Vector((-tangent.y, tangent.x))
        for side in (1, -1):
            x, y = Vector(point) + normal * side * half_width
            vertices.append((x, y, ground_height(x, y) + .036))
    faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(vertices) - 2, 2)]
    return mesh_object(name, vertices, faces, [material])

def route(a, b, bend, steps=30):
    return [
        (a[0] * (1 - t) + b[0] * t + bend[0] * math.sin(math.pi * t),
         a[1] * (1 - t) + b[1] * t + bend[1] * math.sin(math.pi * t))
        for t in (i / steps for i in range(steps + 1))
    ]

path_strip("Arrival drive", route((12, -172), (0, -17), (-17, 0)), 2.4, sand)
path_strip("Guesthouse footpath", route((4.6, 12.5), (38, 16), (3, -1.6)), .95, sand)
path_strip("Regeneration garden walk", route((18, 15), (23, 33), (2.8, 0)), .8, sand)
path_strip("Oak loop north", route((22, 32), (-34, 46), (0, 22)), 1.0, sand)
path_strip("Oak loop west", route((-34, 46), (-6, -18), (-12, 0)), 1.0, sand)
path_strip("Pool terrace walk", route((5, 15.5), (5, 18.85), (0, 0)), 2.7, travertine)

# Pavilion guesthouse concept. Separate from the measured main residence.
guest_x, guest_y = 38, 21
guest_floor = box("Guest pavilion floor", guest_x, guest_y, -.11, 10, 7, .22, floor, "Landscape")
for x, y, w, d in [
    (33.1, 21, .2, 7), (42.9, 21, .2, 7), (38, 24.4, 9.8, .2),
    (34.7, 17.6, 3.15, .2), (41.3, 17.6, 3.15, .2),
]:
    box("Guest pavilion limestone wall", x, y, 1.45, w, d, 2.9, stone, "Landscape")
for x in (36.4, 39.6):
    box("Guest pavilion oak door jamb", x, 17.6, 1.43, .14, .32, 2.86, wood_warm, "Landscape")
box("Guest pavilion oak lintel", 38, 17.6, 2.68, 3.2, .3, .44, oak, "Landscape")
box("Guest pavilion floating roof", 38, 20.8, 3, 11.1, 8, .28, oak, "Landscape", .08)
box("Guest pavilion step-free approach", 38, 15.9, -.08, 4.3, 3.2, .16, floor, "Landscape")
furnishing("Guest pavilion linen bed", 37.1, 22.2, .38, 2.1, 2.2, .7, linen)
furnishing("Guest pavilion bench", 40.4, 19.3, .29, 1.8, .64, .55, oak)
furnishing("Guest pavilion washstand", 41.7, 23.1, .47, .63, 1.4, .92, stone)

# Continuous collision guard meshes keep the two upper facade thresholds
# and the full terrace perimeter safe between the individually modeled bars.
collider_group = "Blocking geometry"
groups[collider_group] = bpy.data.collections.new(collider_group)
s.collection.children.link(groups[collider_group])
for x, y, w, d in [
    (0, -8.88, 2.24, .10), (4.6, 8.88, 2.24, .10),
    (13.3, -8.65, 8.9, .10), (13.3, 8.65, 8.9, .10),
    (17.65, 0, .10, 17.3),
]:
    guard = box("Collision | continuous terrace guard", x, y, 4.02, w, d,
                1.04, bronze, collider_group)
    guard.hide_render = True
for x, y in [(0, -8.88), (4.6, 8.88)]:
    box("Upper window Juliet railing", x, y, 4.54, 2.24, .1, .08, bronze)
    for i in range(14):
        box("Upper window Juliet baluster", x - 1.05 + i * .16, y, 4.0,
            .04, .04, 1, bronze)

# Fine architectural details within the inherited shell.
for index in range(1, 20):
    x = -3.96 if index % 2 else -1.64
    y = -2.73 + (index - 1) * .31
    box("Bronze stair baluster", x, y, index * .175 + .44, .035, .035, .88, bronze)
for i in range(26):
    y = -8.6 + i * .665
    box("Upper terrace vertical guard", 17.65, y, 3.98, .045, .045, .92, bronze)
for y in (-8.65, 8.65):
    for i in range(13):
        box("Upper terrace vertical guard", 9 + i * .72, y, 3.98, .045, .045, .92, bronze)
for fixed, y, z in [(0, -8.88, 0), (4.6, 8.88, 0)]:
    for side in (-1, 1):
        box("Recessed oak entrance surround", fixed + side * 1.085, y, z + 1.24,
            .115, .29, 2.48, wood_warm, "Architecture", .015)
    box("Recessed oak entrance lintel", fixed, y, z + 2.5, 2.22, .29, .11,
        wood_warm, "Architecture", .015)
for x, y, z in [(-13, -6, 3.5), (13, -6, 0), (-13, 6.5, 0)]:
    furnishing("Woven suite rug", x, y - .2, z + .013, 3.52, 3.0, .023, sage)
    furnishing("Upholstered bed-end bench", x, y - 1.66, z + .24, 1.83, .56, .46, linen)
for x in (1.9, 3.1, 4.3):
    furnishing("Island stool", x, -5.34, .36, .41, .43, .72, oak)
for x, y, z in [(-7, -6, 0), (-7, 6.5, 0), (10, 6.7, 0), (6.8, 6.7, 3.5)]:
    furnishing("Bronze vanity mirror frame", x, y - .31, z + 1.56, .85, .055, .85, bronze)
    furnishing("Vanity mirror", x, y - .272, z + 1.56, .75, .035, .75, glass)

foliage_meshes = {}

def shrub(name, x, y, z, scales, material, subdivision=1):
    key = (subdivision, material.name)
    geometry = foliage_meshes.get(key)
    if geometry is None:
        temp = bmesh.new()
        bmesh.ops.create_icosphere(temp, subdivisions=subdivision, radius=1)
        for face in temp.faces:
            face.smooth = True
        geometry = bpy.data.meshes.new("Icosphere foliage | " + material.name)
        temp.to_mesh(geometry)
        temp.free()
        geometry.materials.append(material)
        foliage_meshes[key] = geometry
    obj = bpy.data.objects.new(name, geometry)
    obj.location = (x, y, z)
    obj.scale = scales
    groups["Landscape"].objects.link(obj)
    return obj

for row in range(3):
    y = 15.6 + row * 1.12
    box("Limestone herb bed", -12.6, y, .05, 7.3, .83, .22, stone, "Landscape", .045)
    box("Kitchen garden soil", -12.6, y, .169, 7.06, .65, .065, darksoil, "Landscape")
    for i in range(12):
        x = -15.7 + i * .54
        shrub("Kitchen garden planting", x, y, .32, (.2, .24, .27), moss if i % 5 else flower)
for i in range(34):
    angle = .06 + (math.pi * 1.25) * i / 33
    x = pond_center[0] + 14.6 * math.cos(angle)
    y = pond_center[1] + 6.95 * math.sin(angle)
    if x < 9 and y < 19:
        continue
    shrub("Pond regeneration planting", x, y, .34, (.21, .37, .54), moss if i % 6 else flower)

trunk_template = bpy.data.meshes.new("Shared taper for garden trees")
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                      radius1=.24, radius2=.105, depth=3.5)
bm.to_mesh(trunk_template)
bm.free()
trunk_template.materials.append(oak)

def estate_tree(x, y, factor, name):
    z = ground_height(x, y)
    trunk = bpy.data.objects.new(name + " trunk", trunk_template)
    trunk.location = (x, y, z + 1.75 * factor)
    trunk.scale = (factor,) * 3
    groups["Landscape"].objects.link(trunk)
    for j in range(3):
        angle = j * math.tau / 3
        shrub(name + " crown", x + math.cos(angle) * .85 * factor,
              y + math.sin(angle) * .69 * factor, z + (3.75 + .1 * j) * factor,
              (1.55 * factor, 1.38 * factor, 1.22 * factor),
              leaf if j % 2 else leaf2, 2 if name == "Garden oak" else 1)

for x, y in [(-27, -18), (-25, 14), (-16, 37), (19, 34), (31, 25), (42, 30), (26, -20)]:
    estate_tree(x, y, rng.uniform(.85, 1.4), "Garden oak")
for _ in range(95):
    x = rng.uniform(-width * .44, width * .44)
    y = rng.uniform(-depth * .44, depth * .44)
    if math.hypot(x, y) > 73 and abs(x) > 24:
        estate_tree(x, y, rng.uniform(.65, 1.65), "Estate grove")
for ix in range(7):
    for iy in range(5):
        estate_tree(-61 + ix * 5.8, 18 + iy * 6.2, .75, "Orchard")

# An open rear approach and guest pavilion doorway sit at walkable grade.
anchor_points = {
    "arrival": (0, -16, 0),
    "front-door": (0, -8.88, 0),
    "gallery": (0, 0, 0),
    "great-room": (9.4, 5.4, 0),
    "stair-foot": (-2.8, -2.9, 0),
    "upper-landing": (-2.8, 3.63, 3.5),
    "upper-terrace": (13, 1.2, 3.5),
    "rear-terrace": (4.6, 11.4, 0),
    "pool-court": (5, 17.8, -.054),
    "guest-pavilion-door": (38, 17.6, 0),
    "guest-pavilion": (38, 20.0, 0),
}

s.camera = camera("Hero | arrival colonnade", (34, -40, 15), (0, 1, 2.55), 44)
s.camera.data.clip_end = 1200
rear_camera = camera("Hero | swimming garden", (35, 40, 13), (4.3, 9, 2.4), 44)
rear_camera.data.clip_end = 1200
interior = camera("Interior | great room", (16.65, 5.03, 1.62), (9.15, 7.31, 1.39), 22)
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (.51, .66, .79, 1)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = .43
s.render.engine = "CYCLES"
s.cycles.samples = 12
s.cycles.use_denoising = False
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 92

def configure_source_view():
    for collider in bpy.data.collections["Blocking geometry"].objects:
        collider.hide_set(True)
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
            view.shading.show_cavity = True
            view.shading.cavity_type = "BOTH"
            view.clip_end = 1300
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 3

configure_source_view()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root / "oak-sanctuary.blend"), compress=True)

walkable_prefixes = (
    "Synthetic estate grade", "Ground enclosed floor", "Upper floor around",
    "Upper terrace deck", "Oak stair tread", "Front paved approach",
    "Rear outdoor terrace", "Guest pavilion floor", "Guest pavilion step-free approach",
)

def export_meshes(filename, objects, collision=False, mobile=False):
    """Join by material and spatial cell to reduce draws and retain culling."""
    view_layer = bpy.context.view_layer
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bpy.ops.object.select_all(action="DESELECT")
    view_layer.update()
    temp = []
    for original in objects:
        src = original if mobile else original.evaluated_get(depsgraph)
        geometry = (original.data.copy() if mobile else bpy.data.meshes.new_from_object(src))
        clone = bpy.data.objects.new(original.name, geometry)
        clone.matrix_world = original.matrix_world
        s.collection.objects.link(clone)
        if collision:
            geometry.materials.clear()
        kind = "Walkable" if original.name.startswith(walkable_prefixes) else "Blocking"
        temp.append((clone, kind))
    batches = defaultdict(list)
    for obj, kind in temp:
        materials = tuple(m.name for m in obj.data.materials if m)
        if not collision and materials != ("Low-iron glazing",):
            near = abs(obj.location.x) < 51 and abs(obj.location.y) < 52
            slot = (0, 0) if near else (
                -1 if obj.location.x < 0 else 1,
                -1 if obj.location.y < 0 else 1,
            )
        else:
            slot = (math.floor((obj.location.x + 26) / 52),
                    math.floor((obj.location.y + 25) / 56))
        batches[(materials, slot, kind if collision else "")].append(obj)
    merged = []
    for (materials, slot, kind), items in batches.items():
        bpy.ops.object.select_all(action="DESELECT")
        for obj in items:
            obj.select_set(True)
        view_layer.objects.active = items[0]
        if len(items) > 1:
            bpy.ops.object.join()
        items[0].name = " / ".join(materials or (kind,)) + f" {slot}"
        merged.append(items[0])
    bpy.ops.object.select_all(action="DESELECT")
    for obj in merged:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(root / filename), export_format="GLB",
                              use_selection=True, export_apply=True, export_lights=False,
                              export_cameras=False, export_texcoords=False,
                              export_materials="NONE" if collision else "EXPORT")
    for obj in merged:
        bpy.data.objects.remove(obj, do_unlink=True)

visual = [obj for obj in s.objects if obj.type == "MESH" and obj != ground and collider_group not in {c.name for c in obj.users_collection}]
mobile = [obj for obj in visual if not obj.name.startswith(("Estate grove crown", "Orchard crown",
                                                          "Upper terrace vertical guard"))]
physical = (
    "Ground enclosed floor", "Upper floor around", "Upper terrace deck", "Oak stair tread",
    "Limestone facade pier", "Open threshold header", "Timber framed bay glazing",
    "Timber framed bay sill", "Stone end wall", "Terrace door jamb", "End bay glazing",
    "End bay sill", "Habitable room partition", "Suite division", "Front paved approach",
    "Rear outdoor terrace", "Guest pavilion limestone wall", "Guest pavilion floor",
    "Guest pavilion step-free approach", "Terrace rail", "Upper terrace vertical guard",
    "Mineral water", "Limestone pool edge", "Linen lounge sofa", "Oak stair baluster",
    "Oak bed base", "Night table", "Stone vanity", "Soaking bath",
    "Oak kitchen cabinet", "Travertine kitchen island", "Dining table",
    "Dining chair", "Library shelving", "Guest pavilion linen bed",
    "Curved arrival colonnade",
)
collision = [obj for obj in visual if obj.name.startswith(physical)]
collision.extend(groups[collider_group].objects)
for filename, objects, collider, low in [
    ("oak-sanctuary.glb", visual, False, False),
    ("oak-sanctuary-mobile.glb", mobile, False, True),
    ("oak-sanctuary-collision.glb", collision, True, True),
    ("oak-estate-study-ground.glb", [ground], False, True),
    ("oak-estate-study-ground-collision.glb", [ground], True, True),
]:
    export_meshes(filename, objects, collider, low)

def gltf_measure(path):
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    assert not doc.get("extensionsUsed"), (path.name, doc["extensionsUsed"])
    assert not doc.get("images") and not doc.get("textures"), path.name
    primitives = [primitive for mesh in doc["meshes"] for primitive in mesh["primitives"]]
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "mesh_primitives": len(primitives),
        "triangles": sum(doc["accessors"][p["indices"]]["count"] // 3 for p in primitives),
        "materials": len(doc.get("materials", [])),
    }

def gltf_axis(position):
    x, y, z = position
    return [x, z, -y]

metadata = {
    "id": "oak-sanctuary-estate-study",
    "version": "0.21.0",
    "authority": "proposal",
    "placement": None,
    "site": {"synthetic": True, "acreage": 40, "plan_dimensions_m": [width, depth]},
    "units": "m",
    "axes": "glTF Y-up",
    "source": "PR #5 ed8f122920ef341eaeef8cae23a77628593a9946",
    "arrival_colonnade_clear_width_m": 3.73,
    "enclosed_floor_area_m2": area,
    "enclosed_floor_area_sqft": area / .09290304,
    "anchors": {name: gltf_axis(pos) for name, pos in anchor_points.items()},
    "routes": {
        "entry": [gltf_axis(pos) for pos in [(0, -16, 0), (0, -7.7, 0), (.4, -4, 0),
                  (3.3, -3.5, 0), (3.3, -2.65, 0), (0, 0, 0)]],
        "great-room": [gltf_axis(pos) for pos in [(0, 0, 0), (11.5, 0, 0), (11.5, 4.5, 0), (9.4, 4.6, 0), (9.4, 5.4, 0)]],
        "upper-terrace": [gltf_axis(pos) for pos in [(7.2, 0, 3.5), (10.5, 0, 3.5), (13, 1.2, 3.5)]],
        "rear-court": [gltf_axis(pos) for pos in [(0, 0, 0), (3.3, 0, 0), (3.3, 4.6, 0),
                       (5.45, 4.6, 0), (5.45, 7.7, 0), (4.6, 7.9, 0), (4.6, 11.4, 0), (5, 17.8, -.054)]],
    },
    "collision_nodes": {"walkable_prefix": "Walkable", "blocking_prefix": "Blocking"},
    "files": {path.name: gltf_measure(path) for path in sorted(root.glob("*.glb"))},
    "study_ground_collision": "oak-estate-study-ground-collision.glb",
    "building_collision": "oak-sanctuary-collision.glb",
}
(root / "navigation.json").write_text(json.dumps(metadata, indent=2) + "\n")

if os.getenv("OAK_RENDER") == "1":
    for view, render_name in [(s.camera, "oak-arrival"), (rear_camera, "oak-swimming-garden"),
                              (interior, "oak-great-room")]:
        s.camera = view
        s.render.filepath = str(root / (render_name + ".jpg"))
        bpy.ops.render.render(write_still=True)
