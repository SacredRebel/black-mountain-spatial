"""SYNTHETIC TEST FIXTURE — a small curved pavilion that exercises every production stage.

It is not a Black Mountain estate, residence or design proposal. It exists only to test
the software pipeline (identity namespace bm-fixture/). Built with bmtk builders.
Run through the pipeline: bmprod run fixture-pavilion
"""
import json
import math
import os
from pathlib import Path

import bpy

from bmtk import cameras, geometry, materials, scene as sc, vegetation

out = Path(os.environ.get("FIXTURE_OUTPUT", Path(__file__).resolve().parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "SYNTHETIC FIXTURE | curved pavilion"
s["status"] = "Synthetic software test fixture. Not an estate, residence or proposal."
s.unit_settings.system = "METRIC"
s.unit_settings.scale_length = 1.0

arch = sc.collection(sc.ARCHITECTURE)
interiors = sc.collection(sc.INTERIORS)
land = sc.collection(sc.LANDSCAPE)
lights = sc.collection("Lighting and cameras")
stone = materials.from_library("limestone", "Fixture limestone")
oak = materials.from_library("white-oak", "Fixture oak")
plaster = materials.from_library("lime-plaster", "Fixture plaster")
glass = materials.from_library("low-iron-glass", "Fixture glass")
bronze = materials.from_library("dark-bronze", "Fixture bronze")
water = materials.from_library("pond-water", "Fixture pond water")
grass = materials.pbr("Fixture meadow", base=(0.2, 0.3, 0.1), roughness=0.9)
for m in (stone, oak, plaster):
    materials.world_scale_mapping(m)

# Ground and enclosed floor: a 16-gon of radius 7.5 m.
ring = [(7.5 * math.cos(2 * math.pi * i / 16), 7.5 * math.sin(2 * math.pi * i / 16)) for i in range(16)]
geometry.floor_slab("Pavilion floor", ring, 0.0, 0.3, stone, arch, enclosed=True)
ground_bm = [(-40, -40), (40, -40), (40, 40), (-40, 40)]
ground = geometry.floor_slab("Fixture ground", ground_bm, -0.3, 0.2, grass, land, enclosed=False)
terrace = geometry.floor_slab("Fixture terrace", [(7.4, -3), (13, -3), (13, 3), (7.4, 3)], 0.0, 0.3, stone, arch, enclosed=False)

# Curved wall with a door gap facing +X (from 20 to 340 degrees), 3.2 m high.
wall_path = geometry.arc_points((0, 0), 7.2, 20, 340, 40)
geometry.curved_wall("Curved limestone wall", wall_path, 3.2, 0.35, 0.0, stone, arch)
geometry.spline_roof("Vaulted oak roof", ring, 3.2, 1.4, 0.25, 0.6, oak, arch)
geometry.opening_assembly("Fixture entrance door", "door", 1.6, 2.4, 0.0, frame_material=bronze, glass_material=oak,
                          collection=arch, location=(7.2, 0, 0), rotation_z=math.pi / 2, leaf_open_deg=95)
for k, ang in enumerate((120, 240)):
    a = math.radians(ang)
    geometry.opening_assembly(f"Fixture window {k + 1}", "window", 2.0, 1.6, 0.8, mullions=1, frame_material=bronze,
                              glass_material=glass, collection=arch, location=(7.2 * math.cos(a), 7.2 * math.sin(a), 0),
                              rotation_z=a + math.pi / 2)
geometry.stair("Fixture reading stair", 1.05, 1.8, 1.0, material=oak, collection=interiors, location=(-3, -4.5, 0))
bench = bpy.data.meshes.new("Fixture bench")
import bmesh
bm = bmesh.new()
geometry._box(bm, (-1, -0.25, 0), (1, 0.25, 0.45))
bm.to_mesh(bench)
bench_obj = bpy.data.objects.new("Fixture bench", bench)
bench.materials.append(oak)
bench_obj.location = (-2.5, 2.5, 0)
interiors.objects.link(bench_obj)

# Natural pond and trees (instanced).
pond_ring = [(4 * math.cos(t) + 18, 2.6 * math.sin(t) - 10) for t in (2 * math.pi * i / 24 for i in range(24))]
geometry.floor_slab("Fixture natural pond water surface", pond_ring, -0.15, 0.05, water, land, enclosed=False)
tree_src = sc.collection("Fixture tree source")
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.6)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 4))
crown = bpy.data.meshes.new("Fixture crown")
bm.to_mesh(crown)
crown.materials.append(grass)
tree_src.objects.link(bpy.data.objects.new("Fixture crown", crown))
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.25, radius2=0.18, depth=3)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.5))
trunk = bpy.data.meshes.new("Fixture trunk")
bm.to_mesh(trunk)
trunk.materials.append(oak)
tree_src.objects.link(bpy.data.objects.new("Fixture trunk", trunk))
bpy.context.view_layer.layer_collection.children[tree_src.name].exclude = True
vegetation.scatter("Fixture grove", tree_src, [ground], [(-38, -38), (38, -38), (38, 38), (-38, 38)], 9.0, seed=7,
                   exclusions=[[(-11, -11), (15, -11), (15, 11), (-11, 11)], [(12, -15), (25, -15), (25, -5), (12, -5)]],
                   target_collection=land)

sun_data = bpy.data.lights.new("Fixture sun", "SUN")
sun = bpy.data.objects.new("Fixture sun", sun_data)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
sun_data.energy = 3
lights.objects.link(sun)
world = bpy.data.worlds.new("Fixture sky")
world.color = (0.55, 0.65, 0.8)
s.world = world
ext = cameras.eye_level("Fixture exterior", (24, -14, 0), (0, 0, 2.2), lens=28, collection=lights)
cameras.eye_level("Fixture interior", (4.5, -3.5, 0), (-6, 3, 1.2), lens=18, collection=lights)
s.camera = ext

blocking = sc.collection(sc.BLOCKING)
s.render.engine = "CYCLES"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "fixture-pavilion.blend"))

def gltf(p):
    return [p[0], p[2], -p[1]]

nav = {"id": "fixture-pavilion", "synthetic": True, "units": "m", "axes": "glTF Y-up",
       "routes": {"arrival": [gltf(p) for p in [(16, 0, 0), (9, 0, 0), (4, 0, 0), (0, 0, 0), (-3, 2, 0)]],
                  "blocked-test": [gltf(p) for p in [(0, 0, 0), (0, -10, 0)]]}}
(out / "navigation.json").write_text(json.dumps(nav, indent=2) + "\n")
print("FIXTURE_READY", out)
