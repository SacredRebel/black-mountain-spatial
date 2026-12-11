"""Camera generation for architectural views (runs inside Blender)."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

EYE_HEIGHT_M = 1.6


def make_camera(name, location, target, lens=24.0, collection=None, two_point=False, clip_end=2000.0,
                sensor=36.0):
    """Camera aimed at `target`. With two_point=True the camera stays level (vertical
    lines remain vertical) and the target height is reached with lens shift instead of tilt."""
    data = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    data.lens, data.sensor_width, data.clip_start, data.clip_end = lens, sensor, 0.05, clip_end
    obj = bpy.data.objects.get(name) or bpy.data.objects.new(name, data)
    if obj.name not in bpy.context.scene.objects:
        (collection or bpy.context.scene.collection).objects.link(obj)
    loc, tgt = Vector(location), Vector(target)
    obj.location = loc
    if two_point:
        flat = Vector((tgt.x - loc.x, tgt.y - loc.y, 0))
        obj.rotation_euler = flat.to_track_quat("-Z", "Y").to_euler()
        horizontal = max(flat.length, 1e-3)
        data.shift_y = max(-0.5, min(0.5, (tgt.z - loc.z) / horizontal * lens / sensor))
    else:
        obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    obj["bm_camera"] = {"target": list(tgt), "lens_mm": lens, "two_point": two_point}
    return obj


def eye_level(name, floor_point, look_at, lens=20.0, height=EYE_HEIGHT_M, **kw):
    p = Vector(floor_point) + Vector((0, 0, height))
    t = Vector(look_at)
    if len(look_at) == 3 and look_at[2] == floor_point[2]:
        t.z += height
    return make_camera(name, p, t, lens, two_point=True, **kw)


def aerial_orbit(prefix, bounds, count=4, elevation_deg=32.0, distance_factor=1.35, lens=35.0, start_deg=225.0):
    """Evenly spaced aerial views that keep the whole bounding box in frame."""
    lo, hi = Vector(bounds[0]), Vector(bounds[1])
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    fov = 2 * math.atan(18 / lens)
    dist = radius / math.sin(fov / 2) * distance_factor
    cams = []
    for i in range(count):
        a = math.radians(start_deg + 360 * i / count)
        e = math.radians(elevation_deg)
        loc = centre + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * dist
        cams.append(make_camera(f"{prefix} {i + 1}", loc, centre, lens))
    return cams


def orthographic(name, bounds, view: str, margin=1.1):
    """Orthographic documentation camera: view in {'top','north','south','east','west'}."""
    lo, hi = Vector(bounds[0]), Vector(bounds[1])
    centre = (lo + hi) / 2
    size = hi - lo
    far = size.length + 10
    setups = {
        "top": (Vector((0, 0, 1)), max(size.x, size.y)),
        "south": (Vector((0, -1, 0)), max(size.x, size.z)),
        "north": (Vector((0, 1, 0)), max(size.x, size.z)),
        "east": (Vector((1, 0, 0)), max(size.y, size.z)),
        "west": (Vector((-1, 0, 0)), max(size.y, size.z)),
    }
    direction, extent = setups[view]
    cam = make_camera(name, centre + direction * far, centre, clip_end=far * 3)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = extent * margin
    if view == "top":
        cam.rotation_euler = (0, 0, 0)
    return cam
