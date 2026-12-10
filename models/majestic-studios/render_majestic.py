"""Render architectural cameras from the editable Majestic Studios scene."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("view", choices=["arrival", "volume", "production", "all"])
parser.add_argument("--percent", type=int, default=100, choices=range(1, 101), metavar="1-100")
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--engine", choices=["cycles", "eevee", "workbench"], default="eevee")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

scene = bpy.context.scene
engines = {"cycles": "CYCLES", "eevee": "BLENDER_EEVEE_NEXT", "workbench": "BLENDER_WORKBENCH"}
scene.render.engine = engines[args.engine]
if args.engine == "workbench":
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.background_type = "WORLD"
    scene.world.color = (.045, .055, .065)
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.show_specular_highlight = True
    scene.display.render_aa = "5"
scene.eevee.taa_render_samples = args.samples
scene.cycles.samples = args.samples
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 2
scene.cycles.transparent_max_bounces = 3
scene.render.resolution_percentage = args.percent
scene.render.image_settings.color_mode = "RGB"

def outdoor_context():
    # A temporary synthetic backdrop supplies the photographic horizon and surrounds the framed study ground.
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=81, y_subdivisions=81, size=240, location=(0, 0, -.55))
    backdrop = bpy.context.object
    backdrop.name = "Render only | synthetic context meadow"
    for vertex in backdrop.data.vertices:
        x, y, _ = vertex.co
        outside = min(1.0,max(0.0,(max(abs(x)-29,abs(y)-23))/38))
        far = min(1.0,max(0.0,(y-31)/48))
        vertex.co.z = outside * (.4*math.sin(x*.098)*math.cos(y*.116) - .38)
        vertex.co.z += 13 * far * (0.47 + .30*math.sin(x*.057+y*.051) + .21*math.cos(x*.14-y*.044))
    for poly in backdrop.data.polygons:
        poly.use_smooth = True
    material = bpy.data.materials.new("Render context | fall meadow")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    noise = nodes.new("ShaderNodeTexNoise")
    coord = nodes.new("ShaderNodeTexCoord")
    noise.inputs["Scale"].default_value = .59
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = .73
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .21
    ramp.color_ramp.elements[0].color = (.043,.061,.026,1)
    ramp.color_ramp.elements[1].position = .79
    ramp.color_ramp.elements[1].color = (.20,.185,.092,1)
    links.new(coord.outputs["Object"],noise.inputs["Vector"])
    links.new(noise.outputs["Fac"],ramp.inputs[0])
    links.new(ramp.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
    nodes.get("Principled BSDF").inputs["Roughness"].default_value = .83
    backdrop.data.materials.append(material)

    world = scene.world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    coords = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.78,.67,.54,1)
    ramp.color_ramp.elements[1].position = .41
    ramp.color_ramp.elements[1].color = (.22,.42,.70,1)
    links.new(coords.outputs["Normal"],separate.inputs[0])
    links.new(separate.outputs["Z"],ramp.inputs[0])
    links.new(ramp.outputs["Color"],nodes.get("Background").inputs["Color"])
    nodes.get("Background").inputs["Strength"].default_value = .85

    sun = bpy.data.objects["Late-afternoon sun"]
    sun.rotation_euler = Vector((-.57,.65,-.44)).to_track_quat("-Z","Y").to_euler()
    sun.data.angle = math.radians(4.0)
    sun.data.energy = 3.4
    sun.data.color = (1,.82,.60)
    return backdrop

cameras = {
    "arrival": "Arrival | Limestone and bronze",
    "volume": "Volume | On the studio floor",
    "production": "Production | Arrival lobby",
}
views = ("arrival","volume") if args.view == "all" else (args.view,)
for key in views:
    scene.camera = bpy.data.objects[cameras[key]]
    terrain = None
    if key == "arrival":
        terrain = outdoor_context()
        scene.camera.data.lens = 38
        scene.view_settings.exposure = .08
    else:
        scene.view_settings.exposure = .42
        if key == "volume":
            scene.camera.location = (-14.58,-11.4,2.77)
            scene.camera.rotation_euler = (Vector((-6.3,4.8,2.80))-scene.camera.location).to_track_quat("-Z","Y").to_euler()
            scene.camera.data.lens = 23.8
    filenames = {
        "arrival": "majestic-arrival-study.png",
        "volume": "majestic-volume-preview.png",
        "production": "majestic-production.png",
    }
    scene.render.filepath = str(Path(__file__).resolve().with_name(filenames[key]))
    bpy.ops.render.render(write_still=True)
    if terrain:
        terrain.hide_render = True
