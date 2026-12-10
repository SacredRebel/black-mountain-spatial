"""Render the V21-C Oak source with Blender 4.3."""
import os
from pathlib import Path
import bpy

root = Path(__file__).resolve().parent
scene = bpy.context.scene
scene.render.resolution_percentage = int(os.environ.get("OAK_PERCENT", 100))
if scene.render.resolution_percentage == 100:
    scene.eevee.shadow_pool_size = "1024"
scene.eevee.taa_render_samples = int(os.environ.get("OAK_SAMPLES", 12))
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 93
cameras = {
    "arrival": "V21-C | Arrival at golden hour",
    "pool": "V21-C | Pool garden",
    "great-room": "V21-C | Great room",
}
for view in os.environ.get("OAK_CAMERAS", "arrival").split(","):
    scene.camera = bpy.data.objects[cameras[view]]
    suffix = "" if scene.render.resolution_percentage == 100 else f"-{scene.render.resolution_percentage}pct"
    scene.render.filepath = str(root / f"oak-{view}{suffix}.jpg")
    bpy.ops.render.render(write_still=True)
