"""Renderer-neutral render presets, quality levels and provenance (runs inside Blender).

A render request = view preset (what and how) x quality level (how much compute).
Every image gets a sidecar <image>.json recording the engine, Blender version and build,
device, samples, denoiser, resolution, camera, scene, master file hash and source revision.
Nothing here saves the .blend: presets change the in-memory scene only.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import re
import time
from pathlib import Path

import bpy
from mathutils import Vector

from . import cameras as cams
from . import lighting
from . import scene as sc

QUALITY = {
    1: {"name": "geometry-preview", "engine": "BLENDER_WORKBENCH", "fallback": "CYCLES", "resolution": (960, 540),
        "samples": 16, "denoise": True},
    2: {"name": "material-lighting-review", "engine": "BLENDER_EEVEE", "fallback": "CYCLES", "resolution": (1280, 720),
        "samples": 32, "denoise": True},
    3: {"name": "high-quality-architectural", "engine": "CYCLES", "resolution": (1920, 1080), "samples": 128,
        "denoise": True},
    4: {"name": "final-4k-hero", "engine": "CYCLES", "resolution": (3840, 2160), "samples": 512, "denoise": True},
}

# category labels are what the review report shows; they keep clay/wireframe evidence and
# gameplay captures from ever being mistaken for finished photographic renders.
PRESETS = {
    "exterior": {"lighting": "as-authored", "camera": "scene", "category": "geometry-render"},
    "interior": {"lighting": "as-authored", "camera": "scene", "category": "geometry-render"},
    "aerial": {"lighting": "midday", "camera": "auto:aerial", "category": "geometry-render"},
    "golden-hour": {"lighting": "golden-hour", "camera": "scene", "category": "geometry-render"},
    "night": {"lighting": "night", "camera": "scene", "category": "geometry-render"},
    "water": {"lighting": "golden-hour", "camera": "scene", "category": "geometry-render",
              "cycles": {"caustics_reflective": False, "caustics_refractive": False, "max_bounces": 16,
                         "transmission_bounces": 16}},
    "material-closeup": {"lighting": "midday", "camera": "auto:closeup", "category": "geometry-render", "lens": 85},
    "cutaway-plan": {"lighting": "overcast", "camera": "auto:plan-cut", "category": "architectural-cutaway"},
    "cutaway-section": {"lighting": "overcast", "camera": "auto:section-cut", "category": "architectural-cutaway"},
    "clay": {"lighting": "overcast", "camera": "scene", "category": "clay-render", "override": "clay"},
    "wireframe": {"lighting": "as-authored", "camera": "scene", "category": "wireframe-evidence", "override": "wireframe"},
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _engine_available(engine):
    """True if the engine can be selected here. GL engines also need the subprocess probe's
    confirmation (BMPROD_GL_ENGINES): without a GL context Blender aborts instead of raising."""
    scene = bpy.context.scene
    previous = scene.render.engine
    try:
        scene.render.engine = engine
    except TypeError:
        return False
    finally:
        scene.render.engine = previous
    if engine in ("BLENDER_WORKBENCH", "BLENDER_EEVEE"):
        return engine in os.environ.get("BMPROD_GL_ENGINES", "").split(",")
    return True


def configure(level: int, scene=None, overrides=None) -> dict:
    scene = scene or bpy.context.scene
    q = dict(QUALITY[level])
    q.update(overrides or {})
    engine = q["engine"] if _engine_available(q["engine"]) else q.get("fallback", "CYCLES")
    scene.render.engine = engine
    scene.render.resolution_x, scene.render.resolution_y = q["resolution"]
    scene.render.resolution_percentage = q.get("percent", 100)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    device = "CPU"
    if engine == "CYCLES":
        c = scene.cycles
        c.samples = q["samples"]
        c.use_adaptive_sampling = True
        c.adaptive_threshold = q.get("adaptive_threshold", 0.02)
        c.use_denoising = q["denoise"]
        if q["denoise"]:
            c.denoiser = "OPENIMAGEDENOISE"
        c.seed = q.get("seed", 0)
        prefs = bpy.context.preferences.addons["cycles"].preferences
        gpu = os.environ.get("BMPROD_CYCLES_DEVICE", "")
        if gpu:
            try:
                prefs.compute_device_type = gpu
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                c.device = "GPU"
                device = gpu
            except Exception:
                c.device = "CPU"
        else:
            c.device = "CPU"
    elif engine == "BLENDER_EEVEE":
        scene.eevee.taa_render_samples = q["samples"]
    elif engine == "BLENDER_WORKBENCH":
        shading = scene.display.shading
        shading.light = "STUDIO"
        shading.color_type = "MATERIAL"
        shading.show_shadows = True
        shading.show_cavity = True
        shading.cavity_type = "WORLD"
        scene.display.render_aa = "8"
    q["engine_used"] = engine
    q["device"] = device
    return q


def _closeup_camera(pattern):
    regex = re.compile(pattern or ".")
    candidates = [o for o in sc.mesh_objects() if regex.search(o.name)]
    if not candidates:
        raise ValueError(f"no object matches close-up pattern {pattern!r}")
    obj = max(candidates, key=lambda o: o.dimensions.length)
    lo, hi = sc.world_bounds([obj])
    centre = (lo + hi) / 2
    size = max((hi - lo).length, 0.5)
    # Look at the object from outside the building: start from the direction pointing away
    # from the architecture's centre, then rotate in 30° steps until a ray from the camera
    # reaches the object itself (not a wall, floor or neighbour in front of it).
    arch = sc.objects_in([sc.ARCHITECTURE]) or sc.mesh_objects()
    alo, ahi = sc.world_bounds(arch)
    outward = (centre - (alo + ahi) / 2).to_2d()
    base = math.atan2(outward.y, outward.x) if outward.length > 1e-6 else -math.pi / 2
    depsgraph = bpy.context.evaluated_depsgraph_get()
    distance = size * 1.4
    first = None
    for step in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6):
        angle = base + math.radians(30 * step)
        loc = centre + Vector((math.cos(angle) * distance, math.sin(angle) * distance, size * 0.35))
        first = first or loc
        direction = (centre - loc).normalized()
        hit, _, _, _, hit_obj, _ = bpy.context.scene.ray_cast(depsgraph, loc, direction,
                                                              distance=(centre - loc).length + size)
        if hit and hit_obj is not None and hit_obj.original == obj:
            return cams.make_camera("BM close-up", loc, centre, lens=85)
    # No clear line of sight found: keep the outward view; image QA and review decide.
    return cams.make_camera("BM close-up", first, centre, lens=85)


def select_cameras(spec: str, params: dict):
    scene = bpy.context.scene
    if spec == "scene":
        names = params.get("cameras") or ([scene.camera.name] if scene.camera else [])
        missing = [n for n in names if n not in bpy.data.objects]
        if missing:
            raise ValueError(f"cameras not in master: {missing}")
        return [bpy.data.objects[n] for n in names]
    geometry = sc.mesh_objects()
    focus = sc.objects_in(params.get("focus_collections", [sc.ARCHITECTURE])) or geometry
    bounds = sc.world_bounds(focus)
    if spec == "auto:aerial":
        return cams.aerial_orbit("BM aerial", bounds, count=params.get("aerial_count", 2))
    if spec == "auto:closeup":
        return [_closeup_camera(params.get("closeup_object"))]
    if spec == "auto:plan-cut":
        cam = cams.orthographic("BM plan cut", bounds, "top")
        cut = params.get("cut_height_m", 1.2) + params.get("level_z_m", 0.0)
        cam.data.clip_start = cam.location.z - cut
        return [cam]
    if spec == "auto:section-cut":
        cam = cams.orthographic("BM section cut", bounds, "south")
        y = params.get("section_y_m", (bounds[0].y + bounds[1].y) / 2)
        cam.data.clip_start = y - cam.location.y
        return [cam]
    raise ValueError(f"unknown camera selector {spec}")


def _light_world(scene, value=0.92):
    world = scene.world or bpy.data.worlds.new("BM world")
    scene.world = world
    world.color = (value, value, value)


def _apply_override(kind, scene):
    """Clay and wireframe evidence. Both work in Workbench and Cycles: Workbench ignores the
    view-layer material override and cannot final-render its WIREFRAME shading mode, so clay
    uses single-colour shading there and wireframe uses a wireframe modifier on every mesh."""
    from .materials import clay_override, pbr
    workbench = scene.render.engine == "BLENDER_WORKBENCH"
    if kind == "clay":
        if workbench:
            scene.display.shading.color_type = "SINGLE"
            scene.display.shading.single_color = (0.8, 0.79, 0.76)
        else:
            scene.view_layers[0].material_override = clay_override()
    elif kind == "wireframe":
        for obj in sc.mesh_objects():
            mod = obj.modifiers.new("BM wireframe", "WIREFRAME")
            mod.thickness = 0.015
            mod.use_replace = True
            mod.use_even_offset = False
        _light_world(scene)
        if workbench:
            scene.display.shading.color_type = "SINGLE"
            scene.display.shading.single_color = (0.08, 0.08, 0.08)
            scene.display.shading.show_shadows = False
            scene.display.shading.show_cavity = False
        else:
            scene.view_layers[0].material_override = pbr("BM wireframe line", base=(0.05, 0.05, 0.05), roughness=1, replace=True)


def render(preset: str, level: int, out_dir: Path, params: dict) -> list[dict]:
    """Render one preset at one quality level for each selected camera; return provenance."""
    scene = bpy.context.scene
    spec = PRESETS[preset]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    q = configure(level, scene, params.get("quality_overrides", {}).get(str(level)))
    light = lighting.apply(params.get("lighting") or spec["lighting"], scene)
    for key, value in spec.get("cycles", {}).items():
        if scene.render.engine == "CYCLES":
            setattr(scene.cycles, key, value)
    if spec.get("override"):
        _apply_override(spec["override"], scene)
    blend_path = bpy.data.filepath
    blend_sha = sha256(blend_path) if blend_path else None
    records = []
    camera_spec = params.get("camera_selector") or spec["camera"]
    for cam in select_cameras(camera_spec, params):
        scene.camera = cam
        # A camera placed by code has a stale matrix_world until the view layer is
        # evaluated; without this, every generated camera fingerprints as the identity
        # matrix and a moved camera would wrongly reuse an old image.
        bpy.context.view_layer.update()
        stem = f"{params.get('prefix', 'render')}--{preset}--q{level}--{re.sub(r'[^a-z0-9]+', '-', cam.name.lower()).strip('-')}"
        path = out_dir / f"{stem}.png"
        sidecar = out_dir / f"{stem}.json"
        # Everything that changes the pixels: master bytes, quality, preset, lighting, camera.
        settings = {"master": blend_sha, "quality": {k: list(v) if isinstance(v, tuple) else v for k, v in q.items()},
                    "preset": spec, "lighting": lighting.PRESETS.get(params.get("lighting") or spec["lighting"]),
                    "camera": [list(r) for r in cam.matrix_world], "lens": cam.data.lens, "clip": [cam.data.clip_start, cam.data.clip_end],
                    "blender": bpy.app.version_string}
        settings_fp = hashlib.sha256(json.dumps(settings, sort_keys=True, default=str).encode()).hexdigest()
        if params.get("resume", True) and path.is_file() and sidecar.is_file():
            old = json.loads(sidecar.read_text())
            if old.get("settings_fingerprint") == settings_fp and old.get("sha256") == sha256(path):
                old["reused"] = True
                records.append(old)
                continue
        scene.render.filepath = str(path)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        record = {
            "file": path.name,
            "request": {"preset": preset, "level": level},
            "category": spec["category"],
            "quality": q["name"],
            "engine": scene.render.engine,
            "blender_version": bpy.app.version_string,
            "blender_build": bpy.app.build_hash.decode() if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),
            "device": q["device"],
            "host": {"machine": platform.machine(), "cpus": os.cpu_count()},
            "samples": scene.cycles.samples if scene.render.engine == "CYCLES" else
                       (scene.eevee.taa_render_samples if scene.render.engine == "BLENDER_EEVEE" else None),
            "denoiser": (scene.cycles.denoiser if scene.cycles.use_denoising else None) if scene.render.engine == "CYCLES" else None,
            "resolution": [scene.render.resolution_x, scene.render.resolution_y],
            "lighting": light,
            "camera": {"name": cam.name, "lens_mm": cam.data.lens, "type": cam.data.type,
                       "location": [round(c, 4) for c in cam.matrix_world.translation],
                       "rotation_euler": [round(c, 5) for c in cam.matrix_world.to_euler()],
                       "clip": [cam.data.clip_start, cam.data.clip_end]},
            "scene": scene.name,
            "master": os.path.basename(blend_path) if blend_path else None,
            "master_sha256": blend_sha,
            "source": params.get("source"),
            "render_seconds": round(time.time() - t0, 2),
            "rendered_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
            "acceptance": "pending-human-visual-review",
            "settings_fingerprint": settings_fp,
        }
        sidecar.write_text(json.dumps(record, indent=2) + "\n")
        records.append(record)
    return records
