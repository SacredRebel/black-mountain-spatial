"""Cinematic walkthrough cameras validated against the model (runs inside Blender).

Prerecorded films only: this produces keyed cameras and rendered frames. It does not
change or replace any live, interactive runtime navigation.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from bmprod import paths

from . import integrity
from . import scene as sc


def validate_poses(poses, obstacles, floors, clearance=0.25, eye_height=1.6, floor_tolerance=0.35,
                   blocked_distance=0.6, check_floor=True):
    """Per-frame geometric checks: wall clearance, passing through geometry between frames,
    eye height above an actual floor, and views blocked right in front of the lens."""
    tree, owner = integrity._scene_bvh(obstacles)
    floor_tree, _ = integrity._scene_bvh(floors) if check_floor else (None, None)
    findings = []
    counts = {"clearance": 0, "pass-through": 0, "no-floor": 0, "blocked-view": 0}
    first = {}
    for i, pose in enumerate(poses):
        p = Vector(pose["location"])
        if tree is not None:
            hit = tree.find_nearest(p)
            if hit[0] is not None and hit[3] < clearance:
                counts["clearance"] += 1
                first.setdefault("clearance", (i, owner[hit[2]], hit[3]))
            if i:
                q = Vector(poses[i - 1]["location"])
                seg = p - q
                if seg.length > 1e-6:
                    h = tree.ray_cast(q, seg.normalized(), seg.length)
                    if h[0] is not None:
                        counts["pass-through"] += 1
                        first.setdefault("pass-through", (i, owner[h[2]], h[3]))
            yaw, pitch = pose["yaw"], pose["pitch"]
            forward = Vector((math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)))
            h = tree.ray_cast(p, forward, blocked_distance)
            if h[0] is not None:
                counts["blocked-view"] += 1
                first.setdefault("blocked-view", (i, owner[h[2]], h[3]))
        if floor_tree is not None:
            h = floor_tree.ray_cast(p, Vector((0, 0, -1)), eye_height + floor_tolerance)
            if h[0] is None or abs(h[3] - eye_height) > floor_tolerance:
                counts["no-floor"] += 1
                first.setdefault("no-floor", (i, None, None if h[0] is None else h[3]))
    labels = {"clearance": ("camera-clipping", f"closer than {clearance} m to geometry"),
              "pass-through": ("camera-intersects-geometry", "path passes through geometry between frames"),
              "no-floor": ("camera-off-route", f"no floor {eye_height}±{floor_tolerance} m below the eye"),
              "blocked-view": ("camera-view-blocked", f"geometry within {blocked_distance} m in front")}
    for key, n in counts.items():
        if n:
            frame, obj, dist = first[key]
            check, text = labels[key]
            findings.append({"check": check, "severity": "error", "object": obj or "camera path",
                             "detail": f"{n} frames {text}; first at frame {frame}"
                                       + (f" ({dist:.2f} m)" if isinstance(dist, float) else "")})
    return findings, counts


def keyed_camera(name, poses, lens=20.0, fps=24, start_frame=1):
    data = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    data.lens, data.clip_start, data.clip_end = lens, 0.05, 2000
    cam = bpy.data.objects.get(name) or bpy.data.objects.new(name, data)
    if cam.name not in bpy.context.scene.objects:
        bpy.context.scene.collection.objects.link(cam)
    cam.animation_data_clear()
    for pose in poses:
        frame = start_frame + pose["frame"]
        cam.location = pose["location"]
        cam.rotation_euler = paths.blender_rotation(pose["yaw"], pose["pitch"])
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_euler", frame=frame)
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.frame_start = start_frame
    scene.frame_end = start_frame + len(poses) - 1
    return cam


def render_frames(cam, out_dir: Path, every=1, frames=None, settings=None):
    """Render frames individually as PNG and resume or reuse them.

    Each frame's fingerprint covers what changes its pixels: the camera pose and lens at
    that frame plus `settings` (master bytes, quality, lighting, Blender version). A frame
    is reused only when its file exists and its recorded fingerprint matches, so a code
    change that leaves the poses alone does not re-render a film, while a changed pose,
    master or quality re-renders exactly the affected frames. Frames without a record
    (an interrupted render) are kept only if the same settings are being resumed.
    """
    import hashlib
    scene = bpy.context.scene
    scene.camera = cam
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "frames.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    base = json.dumps(settings or {}, sort_keys=True, default=str)
    done, rendered, reused = [], 0, 0
    selected = list(frames or range(scene.frame_start, scene.frame_end + 1, every))
    for frame in selected:
        path = out_dir / f"frame-{frame:05d}.png"
        scene.frame_set(frame)
        pose = [[round(v, 6) for v in row] for row in cam.matrix_world]
        fp = hashlib.sha256((base + json.dumps([pose, round(cam.data.lens, 4)])).encode()).hexdigest()
        if path.is_file() and path.stat().st_size > 0 and manifest.get(path.name) == fp:
            done.append(path.name)
            reused += 1
            continue
        scene.render.filepath = str(path.with_suffix(".tmp.png"))
        bpy.ops.render.render(write_still=True)
        Path(scene.render.filepath).replace(path)
        manifest[path.name] = fp
        done.append(path.name)
        rendered += 1
        if rendered % 10 == 0:  # keep the record current so an interruption loses little
            manifest_path.write_text(json.dumps(manifest, indent=0, sort_keys=True))
    keep = set(done)
    for stale in out_dir.glob("frame-*.png"):  # frames of a shorter or changed path
        if stale.name not in keep:
            stale.unlink()
    manifest = {k: v for k, v in manifest.items() if k in keep}
    manifest_path.write_text(json.dumps(manifest, indent=0, sort_keys=True))
    return done, rendered
