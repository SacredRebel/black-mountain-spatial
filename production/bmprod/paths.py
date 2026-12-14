"""Camera-path mathematics for architectural walkthroughs (pure Python, no Blender needed).

Paths are polylines of (x, y, z) floor points in Blender Z-up metres. A shot turns them into
per-frame camera poses at eye height with:
  * centripetal Catmull-Rom smoothing (no overshoot loops at tight corners),
  * arc-length parameterisation (constant speed means constant metres per second),
  * cosine acceleration and deceleration ramps bounded by a maximum acceleration,
  * a look-ahead target with yaw-rate limiting so turns never snap.
Validation reports speed, acceleration, yaw rate and pitch limits per frame.
"""
from __future__ import annotations

import math

Vec = tuple


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _mul(a, k):
    return tuple(x * k for x in a)


def _len(a):
    return math.sqrt(sum(x * x for x in a))


def catmull_rom(points, samples_per_segment=12, closed=False, alpha=0.5):
    """Centripetal Catmull-Rom (alpha=0.5) through all points."""
    pts = [tuple(map(float, p)) for p in points]
    if len(pts) < 2:
        return pts
    if closed:
        ext = [pts[-1]] + pts + [pts[0], pts[1]]
        segments = len(pts)
    else:
        ext = [_sub(_mul(pts[0], 2), pts[1])] + pts + [_sub(_mul(pts[-1], 2), pts[-2])]
        segments = len(pts) - 1
    out = []
    for i in range(segments):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t0 = 0.0
        t1 = t0 + max(_len(_sub(p1, p0)) ** alpha, 1e-6)
        t2 = t1 + max(_len(_sub(p2, p1)) ** alpha, 1e-6)
        t3 = t2 + max(_len(_sub(p3, p2)) ** alpha, 1e-6)
        for s in range(samples_per_segment):
            t = t1 + (t2 - t1) * s / samples_per_segment
            a1 = _add(_mul(p0, (t1 - t) / (t1 - t0)), _mul(p1, (t - t0) / (t1 - t0)))
            a2 = _add(_mul(p1, (t2 - t) / (t2 - t1)), _mul(p2, (t - t1) / (t2 - t1)))
            a3 = _add(_mul(p2, (t3 - t) / (t3 - t2)), _mul(p3, (t - t2) / (t3 - t2)))
            b1 = _add(_mul(a1, (t2 - t) / (t2 - t0)), _mul(a2, (t - t0) / (t2 - t0)))
            b2 = _add(_mul(a2, (t3 - t) / (t3 - t1)), _mul(a3, (t - t1) / (t3 - t1)))
            out.append(_add(_mul(b1, (t2 - t) / (t2 - t1)), _mul(b2, (t - t1) / (t2 - t1))))
    out.append(pts[0] if closed else pts[-1])
    return out


def cumulative(poly):
    acc = [0.0]
    for i in range(1, len(poly)):
        acc.append(acc[-1] + _len(_sub(poly[i], poly[i - 1])))
    return acc


def point_at(poly, acc, s):
    s = max(0.0, min(s, acc[-1]))
    lo, hi = 0, len(acc) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if acc[mid] <= s:
            lo = mid
        else:
            hi = mid
    span = acc[hi] - acc[lo]
    t = 0.0 if span <= 0 else (s - acc[lo]) / span
    return _add(poly[lo], _mul(_sub(poly[hi], poly[lo]), t))


def speed_profile(length, max_speed, max_accel, fps, hold_start=0.0, hold_end=0.0):
    """Distances along the path for each frame, with cosine ramps.

    A cosine ramp v(t) = V/2 (1 - cos(pi t / T)) has peak acceleration V pi / (2 T); T is
    chosen so it equals max_accel. Short paths lower the cruise speed so the two ramps fit.
    """
    if length <= 0:
        return [0.0] * max(1, int(round((hold_start + hold_end) * fps)) + 1)
    v = min(max_speed, math.sqrt(2 * max_accel * length / math.pi))
    ramp_t = v * math.pi / (2 * max_accel)
    ramp_d = v * ramp_t / 2
    cruise_t = (length - 2 * ramp_d) / v
    total = hold_start + 2 * ramp_t + cruise_t + hold_end
    frames = max(2, int(math.ceil(total * fps)) + 1)
    out = []
    for f in range(frames):
        t = min(f / fps, total) - hold_start
        if t <= 0:
            s = 0.0
        elif t < ramp_t:
            s = v / 2 * (t - ramp_t / math.pi * math.sin(math.pi * t / ramp_t))
        elif t < ramp_t + cruise_t:
            s = ramp_d + v * (t - ramp_t)
        elif t < 2 * ramp_t + cruise_t:
            u = t - ramp_t - cruise_t
            s = ramp_d + v * cruise_t + v / 2 * (u + ramp_t / math.pi * math.sin(math.pi * u / ramp_t))
        else:
            s = length
        out.append(min(s, length))
    out[-1] = length
    return out


def _wrap(angle):
    return (angle + math.pi) % (2 * math.pi) - math.pi


def shot_poses(waypoints, fps=24, eye_height=1.6, max_speed=1.1, max_accel=0.6, lookahead=2.5,
               max_yaw_rate_deg=35.0, max_pitch_deg=20.0, look_at=None, hold_start=0.5, hold_end=0.8,
               samples_per_segment=16):
    """Per-frame poses for one shot: [{'frame','location','yaw','pitch','s'}].

    waypoints are floor-level points; the camera rides `eye_height` above them, so stairs
    and terraces keep human eye height. `look_at` (optional point) fixes the gaze for
    framed reveals; otherwise the camera looks `lookahead` metres down the path.
    """
    path = catmull_rom(waypoints, samples_per_segment)
    acc = cumulative(path)
    dists = speed_profile(acc[-1], max_speed, max_accel, fps, hold_start, hold_end)
    max_step = math.radians(max_yaw_rate_deg) / fps
    poses = []
    yaw = None
    for f, s in enumerate(dists):
        floor = point_at(path, acc, s)
        eye = (floor[0], floor[1], floor[2] + eye_height)
        if look_at is not None:
            target = tuple(look_at)
        else:
            ahead = point_at(path, acc, min(s + lookahead, acc[-1]))
            if _len(_sub(ahead, floor)) < 0.3:  # at the end: keep last heading
                back = point_at(path, acc, max(s - lookahead, 0))
                ahead = _add(floor, _sub(floor, back))
            target = (ahead[0], ahead[1], ahead[2] + eye_height)
        d = _sub(target, eye)
        want_yaw = math.atan2(d[1], d[0])
        horiz = max(math.hypot(d[0], d[1]), 1e-6)
        pitch = max(-math.radians(max_pitch_deg), min(math.radians(max_pitch_deg), math.atan2(d[2], horiz)))
        if yaw is None:
            yaw = want_yaw
        else:
            delta = _wrap(want_yaw - yaw)
            yaw = _wrap(yaw + max(-max_step, min(max_step, delta)))
        poses.append({"frame": f, "s": round(s, 4), "location": [round(c, 5) for c in eye],
                      "yaw": yaw, "pitch": pitch})
    return poses


def blender_rotation(yaw, pitch):
    """Euler XYZ for a Blender camera (looks down -Z, up +Y) with the given yaw/pitch."""
    return (math.pi / 2 + pitch, 0.0, yaw - math.pi / 2)


def motion_report(poses, fps, limits=None):
    """Kinematic checks: speed, acceleration, yaw rate, pitch and sudden rotations."""
    limits = {"max_speed": 1.6, "max_accel": 1.0, "max_yaw_rate_deg": 45.0, "max_pitch_deg": 25.0,
              "max_frame_rotation_deg": 3.0, **(limits or {})}
    speeds, findings = [], []
    for i in range(1, len(poses)):
        speeds.append(_len(_sub(poses[i]["location"], poses[i - 1]["location"])) * fps)
    accels = [(speeds[i] - speeds[i - 1]) * fps for i in range(1, len(speeds))]
    yaw_rates = [abs(math.degrees(_wrap(poses[i]["yaw"] - poses[i - 1]["yaw"]))) * fps for i in range(1, len(poses))]
    rot_steps = [max(abs(math.degrees(_wrap(poses[i]["yaw"] - poses[i - 1]["yaw"]))),
                     abs(math.degrees(poses[i]["pitch"] - poses[i - 1]["pitch"]))) for i in range(1, len(poses))]
    checks = [("speed", speeds, limits["max_speed"], "m/s"), ("acceleration", [abs(a) for a in accels], limits["max_accel"], "m/s²"),
              ("yaw-rate", yaw_rates, limits["max_yaw_rate_deg"], "deg/s"),
              ("sudden-rotation", rot_steps, limits["max_frame_rotation_deg"], "deg/frame"),
              ("pitch", [abs(math.degrees(p["pitch"])) for p in poses], limits["max_pitch_deg"], "deg")]
    summary = {}
    for name, values, limit, unit in checks:
        peak = max(values) if values else 0.0
        summary[name] = {"max": round(peak, 3), "limit": limit, "unit": unit}
        bad = [i for i, v in enumerate(values) if v > limit + 1e-9]
        if bad:
            findings.append({"check": f"camera-{name}", "severity": "error", "object": "camera path",
                             "detail": f"{len(bad)} frames exceed {limit} {unit} (peak {peak:.2f}) from frame {bad[0]}"})
    duration = (len(poses) - 1) / fps if poses else 0
    return {"frames": len(poses), "duration_s": round(duration, 2), "kinematics": summary, "findings": findings}
