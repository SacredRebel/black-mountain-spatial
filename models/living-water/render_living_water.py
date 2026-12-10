"""Render alternate architectural compositions from the editable Living Water file."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

scene = bpy.context.scene
root = Path(bpy.data.filepath).parent
args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["hero"]
view = args[0]
preview = "--preview" in args
if view == "hero":
    camera = bpy.data.objects["Hero | pavilion across water"]
    camera.location = (22.7, -22.9, 7.25)
    camera.rotation_euler = (Vector((0,0,1.55))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens = 33
elif view == "interior":
    camera = bpy.data.objects["Interior | covered oculus court"]
else:
    raise ValueError("Choose the hero or interior composition.")

scene.camera = camera
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 16 if preview else 12
scene.render.resolution_percentage = 37 if preview else 100
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160

# The Eevee study uses a broad fill for diffuse bounce beneath the canopy.
fill_data = bpy.data.lights.new("Architecture render | diffuse sky fill","AREA")
fill_data.energy = 2200
fill_data.shape = "DISK"
fill_data.size = 19
fill_data.color = (.79,.88,1)
fill = bpy.data.objects.new(fill_data.name,fill_data)
scene.collection.objects.link(fill)
fill.location = (-1,-4,15)
sun = bpy.data.lights["Late-afternoon sunlight"]
sun.energy = 2.30
sun.color = (1,.82,.60)
suffix = "preview" if preview else "4k"
scene.render.filepath = str(root/f"living-water-{view}-{suffix}.png")
bpy.ops.render.render(write_still=True)
