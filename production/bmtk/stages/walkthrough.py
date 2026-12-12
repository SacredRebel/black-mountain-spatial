"""Stage: walkthrough camera paths -> kinematic and geometric validation -> keyed
camera -> resumable frame rendering. Never saves the master."""
import json
from pathlib import Path

import bpy

from bmprod import navigation, paths
from bmtk import render, scene as sc, stagekit, walk

p = stagekit.params()
out = Path(p["out"])
fps = p.get("fps", 24)
nav = json.loads(Path(p["routes_file"]).read_text()) if p.get("routes_file") else {}
named_routes = navigation.routes(nav, p.get("route_paths"))
obstacles = sc.objects_in(p.get("obstacles", [sc.ARCHITECTURE]))
floors = sc.objects_in(p.get("floors", [sc.ENCLOSED_FLOORS])) + sc.objects_in(p.get("extra_floors", []))
shots, findings = [], []
for shot in p["shots"]:
    if "route" in shot:
        pts = [stagekit.gltf_to_blender(pt) for pt in named_routes[shot["route"]]]
    else:
        pts = [tuple(pt) for pt in shot["waypoints"]]
    poses = paths.shot_poses(pts, fps=fps, eye_height=shot.get("eye_height", 1.6),
                             max_speed=shot.get("max_speed", 1.1), max_accel=shot.get("max_accel", 0.6),
                             lookahead=shot.get("lookahead", 2.5), look_at=shot.get("look_at"))
    motion = paths.motion_report(poses, fps, p.get("motion_limits"))
    geo, counts = walk.validate_poses(poses, obstacles, floors if shot.get("check_floor", True) else [],
                                      clearance=shot.get("clearance", 0.25), eye_height=shot.get("eye_height", 1.6),
                                      check_floor=shot.get("check_floor", True))
    for f in motion["findings"] + geo:
        f["shot"] = shot["name"]
        if shot.get("advisory"):
            f["severity"] = "warning" if f["severity"] == "error" else f["severity"]
    findings += motion["findings"] + geo
    (out / f"{shot['name']}.poses.json").write_text(json.dumps(poses) + "\n")
    shots.append({"name": shot["name"], "source": shot.get("route", "waypoints"), "frames": len(poses),
                  "duration_s": motion["duration_s"], "kinematics": motion["kinematics"], "geometry": counts})

frames_out = {}
blocked = any(f["severity"] == "error" for f in findings) and not p.get("render_despite_findings")
if blocked and p.get("render_level"):
    print("BMPROD walkthrough frames not rendered: camera paths have blocking findings")
if p.get("render_level") and not blocked:
    render.configure(int(p["render_level"]), overrides=p.get("quality_overrides"))
    for shot in shots:
        poses = json.loads((out / f"{shot['name']}.poses.json").read_text())
        cam = walk.keyed_camera(f"BM walkthrough | {shot['name']}", poses, lens=p.get("lens", 20), fps=fps)
        frame_dir = out / "frames" / shot["name"]
        master = bpy.data.filepath
        settings = {"master": render.sha256(master) if master else None, "blender": bpy.app.version_string,
                    "level": int(p["render_level"]), "overrides": p.get("quality_overrides"), "fps": fps,
                    "engine": bpy.context.scene.render.engine}
        done, rendered = walk.render_frames(cam, frame_dir, every=p.get("every", 1), settings=settings)
        frames_out[shot["name"]] = {"dir": str(frame_dir), "frames": len(done), "rendered_now": rendered,
                                    "every": p.get("every", 1), "engine": bpy.context.scene.render.engine,
                                    "resolution": [bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y],
                                    "samples": bpy.context.scene.cycles.samples if bpy.context.scene.render.engine == "CYCLES"
                                    else None}
stagekit.finish(p, {"master": bpy.data.filepath, "fps": fps, "shots": shots, "frames": frames_out}, findings)
