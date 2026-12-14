"""Architectural lighting presets (runs inside Blender).

Presets change the in-memory scene for a render only; render stages never save the
.blend, so accepted masters are not modified. "as-authored" keeps the master's lighting.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

PRESETS = {
    "as-authored": None,
    "midday": {"elevation": 58, "azimuth": 200, "sun_strength": 4.0, "sun_color": (1, .97, .92), "sky": 1.0,
               "exposure": 0.0, "angle": 0.53},
    "golden-hour": {"elevation": 9, "azimuth": 250, "sun_strength": 3.2, "sun_color": (1, .72, .45), "sky": 0.8,
                    "exposure": 0.35, "angle": 1.2},
    "overcast": {"elevation": 45, "azimuth": 180, "sun_strength": 0.6, "sun_color": (1, 1, 1), "sky": 0.5,
                 "exposure": -0.3, "angle": 25},
    # night: a cool, weak moon keeps unlit masses legible; authored interior lights are boosted
    "night": {"elevation": 32, "azimuth": 300, "sun_strength": 0.08, "sun_color": (.62, .72, 1), "sky": 0.02,
              "exposure": 1.6, "angle": 0.5, "practicals": 2.5, "sky_elevation": -8},
}


def _sky_world(scene, elevation, azimuth, strength):
    world = scene.world or bpy.data.worlds.new("BM world")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes.get("Background") or nodes.new("ShaderNodeBackground")
    sky = nodes.get("BM sky") or nodes.new("ShaderNodeTexSky")
    sky.name = "BM sky"
    for model in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = model
            break
        except TypeError:
            continue
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(max(elevation, -5))
        sky.sun_rotation = math.radians(azimuth)
        sky.sun_disc = False
    links.new(sky.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = strength
    output = next((n for n in nodes if n.bl_idname == "ShaderNodeOutputWorld"), None) or nodes.new("ShaderNodeOutputWorld")
    if not output.inputs["Surface"].is_linked:
        links.new(background.outputs["Background"], output.inputs["Surface"])


def apply(preset: str, scene=None) -> dict:
    scene = scene or bpy.context.scene
    spec = PRESETS[preset]
    if spec is None:
        return {"preset": preset, "changed": False}
    suns = [o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    for sun in suns:
        sun.hide_render = True
    data = bpy.data.lights.get("BM sun") or bpy.data.lights.new("BM sun", "SUN")
    sun = bpy.data.objects.get("BM sun") or bpy.data.objects.new("BM sun", data)
    if sun.name not in scene.collection.objects:
        scene.collection.objects.link(sun)
    sun.hide_render = spec["sun_strength"] <= 0
    el, az = math.radians(spec["elevation"]), math.radians(spec["azimuth"])
    direction = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
    sun.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    data.energy = spec["sun_strength"]
    data.color = spec["sun_color"]
    data.angle = math.radians(spec["angle"])
    _sky_world(scene, spec.get("sky_elevation", spec["elevation"]), spec["azimuth"], spec["sky"])
    scene.view_settings.exposure = spec["exposure"]
    boosted = 0
    if spec.get("practicals"):
        for obj in scene.objects:
            if obj.type == "LIGHT" and obj.data.type in {"AREA", "POINT", "SPOT"}:
                obj.data.energy *= spec["practicals"]
                boosted += 1
    return {"preset": preset, "changed": True, "hidden_suns": [s.name for s in suns], "practicals_boosted": boosted}
