"""Render a selected architectural view from the editable Majestic file."""
import argparse
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("view", choices=["arrival", "volume", "production"])
parser.add_argument("--percent", type=int, default=100, choices=range(1, 101), metavar="1-100")
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--engine", choices=["cycles", "eevee", "workbench"], default="cycles")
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
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 2
scene.cycles.transparent_max_bounces = 3
cameras = {
    "arrival": "Arrival | Limestone and bronze",
    "volume": "Volume | On the studio floor",
    "production": "Production | Arrival lobby",
}
scene.camera = bpy.data.objects[cameras[args.view]]
if args.view == "arrival":
    scene.camera.data.lens = 37
scene.render.resolution_percentage = args.percent
suffix = "-study" if args.engine == "workbench" else ""
if args.percent != 100:
    suffix += "-preview"
scene.render.filepath = str(Path(__file__).resolve().with_name(f"majestic-{args.view}{suffix}.png"))
bpy.ops.render.render(write_still=True)
