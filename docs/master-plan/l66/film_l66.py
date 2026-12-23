"""L66: cinematic walkthrough of the master, using the repository's own camera path and pose checks (bmprod.paths, bmtk.walk).
Usage: python film_l66.py MASTER.blend OUT_DIR WIDTHxHEIGHT SAMPLES [check]
Frames resume after an interruption. `check` validates the camera poses and stops."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "production")]
import render_l66 as R  # noqa: E402
from bmprod import paths, video  # noqa: E402
from bmtk import walk  # noqa: E402

FPS = 24
# name, light, lens, floor points the visitor walks, what the visitor looks at, exposure trim, speed
SHOTS = [("1 approach", "golden", 30, [(-.6, -45.0, -.06), (-.4, -43.5, -.06), (-.2, -42, -.06)], (0, -22, 2.5), 0, 1.5),
         ("2 through the garden doors", "golden", 21, [(0, -22.3, 0), (0, -20.7, 0), (0, -19.1, -.06)], (0, 4, 2.5), 0, 1.4),
         ("3 great room", "day", 17, [(-4.9, 11.2, 0), (-4.2, 11.0, 0), (-3.4, 10.65, 0)], (3.9, 5.4, 1.9), 0, 1.0),
         ("4 wellness pool", "day", 18, [(-15.75, 6.0, 0), (-15.8, 5.2, 0), (-15.85, 4.4, 0)], (-20.8, -2.0, .7), 0, 1.0)]
CRANE = ("5 the whole estate", "golden", 34, (-54, -60, 30), (-42, -66, 36), (0, -4, 0), 3.0)


def poses_of():
    out = []
    for n, light, lens, pts, look, ev, v in SHOTS:
        out.append((n, light, lens, ev, True, paths.shot_poses(pts, FPS, look_at=look, max_speed=v, max_accel=.95, hold_start=0, hold_end=0)))
    n, light, lens, a, b, look, sec = CRANE
    P = []
    for f in range(int(sec * FPS)):
        t = f / (sec * FPS - 1)
        t = t * t * (3 - 2 * t)
        p = [a[i] + (b[i] - a[i]) * t for i in range(3)]
        d = [look[i] - p[i] for i in range(3)]
        P.append({"frame": f, "s": 0, "location": p, "yaw": math.atan2(d[1], d[0]), "pitch": math.atan2(d[2], math.hypot(d[0], d[1]))})
    out.append((n, light, lens, 0, False, P))
    return out


def main(master, out, size, spp, mode=""):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=master)
    s = bpy.context.scene
    for o in s.objects:
        if o.type == "LIGHT" and o.data.type != "SUN":
            o.data["l66_w"] = o.data.energy
    R.setup(s, *map(int, size.split("x")), int(spp))
    s.cycles.use_light_tree = False
    solid = [o for n in ("Walls", "Openings", "Joinery", "L Walls and seats") for o in bpy.data.collections[n].objects if o.type == "MESH"]
    solid += [o for c in bpy.data.collections["Interior"].children for o in c.objects if o.type == "MESH"]
    solid += [o for o in bpy.data.collections["L Trees"].objects if o.type == "MESH"]
    floors = [o for n in ("Enclosed floors", "L Paving") for o in bpy.data.collections[n].objects if o.type == "MESH"]
    report, n0, shots = [], 0, poses_of()
    for n, light, lens, ev, walked, P in shots:
        m = paths.motion_report(P, FPS)
        f, counts = walk.validate_poses(P, solid, floors) if walked else ([], "crane shot above the estate: walking checks do not apply")
        report.append({"shot": n, "light": light, "frames": len(P), "seconds": round(len(P) / FPS, 2), "kinematics": m["kinematics"] if walked else "crane", "pose_checks": counts, "findings": f + (m["findings"] if walked else [])})
        print("SHOT", n, len(P), counts, [x["detail"] for x in report[-1]["findings"]], flush=True)
    (out / "film-l66.json").write_text(json.dumps({"fps": FPS, "size": size, "samples": int(spp), "engine": "Cycles", "master_sha256": R.sha(master), "status": "concept film of the L66 model; not a placement", "shots": report}, indent=1) + "\n")
    if mode == "check":
        return
    frames = out / "frames"
    frames.mkdir(exist_ok=True)
    for n, light, lens, ev, walked, P in shots:
        R.set_light(s, light)
        s.view_settings.exposure += ev
        s.view_settings.use_white_balance = light == "day"
        s.view_settings.white_balance_temperature = R.WHITE
        cam = walk.keyed_camera("FILM " + n, P, lens, FPS)
        s.camera = cam
        for i in range(len(P)):
            target = frames / f"frame-{n0 + i:05d}.png"
            if target.is_file() and target.stat().st_size:
                continue
            s.frame_set(1 + i)
            s.cycles.seed = i
            s.render.filepath = str(target.with_suffix(".tmp.png"))
            bpy.ops.render.render(write_still=True)
            Path(s.render.filepath).replace(target)
        n0 += len(P)
        print("shot done", n, flush=True)
    print(video.assemble(frames, out / "lemuria-signature-estate-walkthrough-l66.mp4", FPS, crf=17))


if __name__ == "__main__":
    main(*sys.argv[1:])
