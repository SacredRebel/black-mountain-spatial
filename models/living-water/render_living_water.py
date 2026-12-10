"""Render Living Water views with a one-thread Cycles CPU profile."""
import sys
from pathlib import Path

import bpy

scene = bpy.context.scene
root = Path(bpy.data.filepath).parent
args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["hero"]
views = {
    "hero": "Hero | pavilion across water",
    "interior": "Interior | covered oculus court",
}
view = args[0]
scene.camera = bpy.data.objects[views[view]]
full_resolution = "--4k" in args
scene.render.engine = "CYCLES"
scene.render.threads_mode = "FIXED"
scene.render.threads = 1
preview = "--preview" in args
scene.cycles.samples = 24 if full_resolution else (10 if preview else 14)
scene.cycles.adaptive_threshold = .05
scene.cycles.adaptive_min_samples = 6
scene.cycles.use_denoising = False
scene.render.resolution_x = 3840 if full_resolution else (1024 if preview else 1536)
scene.render.resolution_y = 2160 if full_resolution else (576 if preview else 864)
scene.render.resolution_percentage = 100
suffix = "-4k" if full_resolution else ("-preview" if preview else "")
scene.render.filepath = str(root / f"living-water-{view}{suffix}.png")
bpy.ops.render.render(write_still=True)
