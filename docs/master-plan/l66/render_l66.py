"""L66: Cycles renders of an estate master. Never saves the .blend. Every image gets a sidecar .json in the style of production/bmtk.

Usage: python render_l66.py MASTER.blend OUT_DIR WIDTHxHEIGHT SAMPLES CAMERA_PREFIX[@light] ...
Light: golden (default for exteriors), morning, dusk, day (default for interiors)."""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

# sun elevation and azimuth (deg from north, clockwise), sun strength and colour, sky strength, exposure, strength of the built-in lights
LIGHT = {"golden": (27, 236, 6.0, (1, .82, .62), .42, .1, 1.0), "morning": (24, 118, 4.2, (1, .87, .70), .42, .0, .6),
         "day": (38, 232, 5.0, (1, .94, .87), .75, .75, .22), "dusk": (-3, 250, 0, (1, .7, .5), 1.0, 1.1, 1.0), "noon": (58, 190, 4.6, (1, .96, .9), .45, -.1, .3)}

# interiors are exposed room by room, as a photographer would, with the white balance set for lamplight on oak (kelvin)
EV = {"INT 02": .45, "INT 03": .75, "INT 05": .3, "INT 06": .5, "INT 08": 1.0}
WHITE = 5300


def set_light(s, key):
    el, az, sun, col, sky, ex, lamps = LIGHT[key]
    L = bpy.data.objects["BM sun"]
    a, e = math.radians(az), math.radians(max(el, 1))
    d = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    L.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    L.data.energy, L.data.color, L.data.angle, L.hide_render = sun, col, math.radians(.9), sun <= 0
    nt = s.world.node_tree
    k = nt.nodes["BM sky"]
    k.sun_elevation, k.sun_rotation, k.sun_disc = math.radians(el), a, False
    nt.nodes["Background"].inputs["Strength"].default_value = sky
    s.view_settings.exposure = ex
    for o in s.objects:
        if o.type == "LIGHT" and o.data.type != "SUN":
            o.data.energy = o.data.get("l66_w", o.data.energy) * lamps
    for m in bpy.data.materials:
        if m.name.startswith("glow"):
            b = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            b.default_value = {"glow": 9, "glow-soft": 3.2, "glow-fire": 14}[m.name] * (1 if lamps >= 1 else .7)


def setup(s, w, h, spp, view="AgX", look="AgX - Medium High Contrast"):
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", spp, True, .02
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 4, 4, 8, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 6, 1
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.use_persistent_data = True
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGB"
    for a, v in (("view_transform", view), ("look", look)):
        try:
            setattr(s.view_settings, a, v)
        except TypeError as e:
            print("view", a, e)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(master, out, size, spp, *shots):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=master)
    s = bpy.context.scene
    w, h = map(int, size.split("x"))
    for o in s.objects:
        if o.type == "LIGHT" and o.data.type != "SUN":
            o.data["l66_w"] = o.data.energy
    setup(s, w, h, int(spp))
    ms = sha(master)
    for shot in shots:
        pre, _, key = shot.partition("@")
        cam = next(o for o in s.objects if o.type == "CAMERA" and o.name.startswith("CAM " + pre))
        key = key or ("golden" if pre.startswith("EXT") else "day")
        set_light(s, key)
        s.camera = cam
        s.cycles.use_light_tree = key == "dusk"                             # by day the lamps are fill only: twice as fast without it
        s.view_settings.exposure += EV.get(cam.name[4:10], 0)
        s.view_settings.use_white_balance = pre.startswith("INT")
        s.view_settings.white_balance_temperature = WHITE
        name = cam.name[4:].lower().replace(" ", "-") + f"-{key}"
        side = out / (name + ".json")
        if side.is_file():                                                  # finished earlier from this very master at this size: keep it
            m = json.loads(side.read_text())
            if m["master_sha256"] == ms and m["resolution"] == [w, h] and m["samples_max"] == int(spp):
                continue
        s.render.filepath = str(out / (name + ".png"))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        (out / (name + ".json")).write_text(json.dumps({"image": name + ".png", "sha256": sha(out / (name + ".png")), "resolution": [w, h], "engine": "Cycles", "blender": bpy.app.version_string, "device": "CPU",
            "samples_max": int(spp), "denoiser": "OpenImageDenoise", "light": key, "exposure_ev": round(s.view_settings.exposure, 2), "white_balance_k": WHITE if pre.startswith("INT") else 6500, "camera": cam.name, "lens_mm": round(cam.data.lens, 1), "location": [round(v, 3) for v in cam.location], "master_sha256": ms, "render_s": round(time.time() - t, 1),
            "category": "geometry-render", "status": s["l66_status"], "acceptance": "pending-human-visual-review"}, indent=1) + "\n")
        print("rendered", name, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
