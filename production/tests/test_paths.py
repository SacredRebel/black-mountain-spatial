import math

from bmprod import paths


def test_catmull_rom_passes_through_control_points():
    pts = [(0, 0, 0), (5, 0, 0), (5, 5, 0), (10, 5, 1)]
    curve = paths.catmull_rom(pts, 10)
    for p in pts:
        assert min(math.dist(p, c) for c in curve) < 1e-9


def test_speed_profile_bounded_and_complete():
    fps, accel = 24, 0.6
    d = paths.speed_profile(20.0, 1.2, accel, fps)
    assert d[0] == 0 and abs(d[-1] - 20.0) < 1e-9
    assert all(b >= a - 1e-12 for a, b in zip(d, d[1:]))
    v = [(b - a) * fps for a, b in zip(d, d[1:])]
    a = [(y - x) * fps for x, y in zip(v, v[1:])]
    assert max(v) <= 1.2 + 1e-6
    assert max(abs(x) for x in a) <= accel * 1.05


def test_short_path_lowers_cruise_speed():
    d = paths.speed_profile(0.5, 2.0, 0.5, 24)
    v = [(b - a) * 24 for a, b in zip(d, d[1:])]
    assert max(v) < math.sqrt(2 * 0.5 * 0.5 / math.pi) + 0.01


def test_shot_poses_eye_height_and_limits():
    route = [(0, 0, 0), (6, 0, 0), (6, 6, 0), (6, 8, 3.5)]  # includes a stair rise
    poses = paths.shot_poses(route, fps=24, eye_height=1.6)
    assert abs(poses[0]["location"][2] - 1.6) < 1e-6
    assert abs(poses[-1]["location"][2] - 5.1) < 1e-6
    report = paths.motion_report(poses, 24)
    assert report["findings"] == [], report


def test_motion_report_flags_sudden_rotation():
    poses = [{"frame": i, "location": [i * 0.04, 0, 1.6], "yaw": 0.0 if i < 5 else math.pi / 2, "pitch": 0.0} for i in range(10)]
    checks = {f["check"] for f in paths.motion_report(poses, 24)["findings"]}
    assert "camera-sudden-rotation" in checks and "camera-yaw-rate" in checks


def test_blender_rotation_horizontal_forward():
    rx, ry, rz = paths.blender_rotation(0.0, 0.0)
    assert abs(rx - math.pi / 2) < 1e-12 and abs(rz + math.pi / 2) < 1e-12
