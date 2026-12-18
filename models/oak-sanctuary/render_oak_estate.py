"""Render the saved Oak source. Set OAK_CAMERA and OAK_RESOLUTION_PERCENT."""
import os
from pathlib import Path

import bpy

root = Path(__file__).resolve().parent
scene = bpy.context.scene
cameras = {
    "arrival": "Hero | arrival colonnade",
    "swimming-garden": "Hero | swimming garden",
    "great-room": "Interior | great room",
}
views = os.environ.get("OAK_CAMERA", "arrival").split(",")
percent = int(os.environ.get("OAK_RESOLUTION_PERCENT", 100))
scene.render.resolution_percentage = percent
scene.cycles.samples = int(os.environ.get("OAK_RENDER_SAMPLES", 12))
scene.cycles.use_denoising = False
scene.cycles.adaptive_threshold = .11
scene.cycles.adaptive_min_samples = 4
if os.environ.get("OAK_RENDER_ENGINE") == "eevee":
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = scene.cycles.samples
for view in views:
    scene.camera = bpy.data.objects[cameras[view]]
    suffix = "" if percent == 100 else f"-{percent}pct"
    if scene.render.engine == "BLENDER_EEVEE_NEXT":
        suffix += "-eevee"
    scene.render.filepath = str(root / f"oak-{view}{suffix}.jpg")
    bpy.ops.render.render(write_still=True)
