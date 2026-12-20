"""Export an evaluated Blender path in local Atlas coordinates, without saving the scene."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bmprod.atlas import camera_size
from bmprod.util import production_home, write_json


def sample(scene):
    r = scene.render
    w, h = r.resolution_x, r.resolution_y
    if r.resolution_percentage != 100 or r.pixel_aspect_x != r.pixel_aspect_y or r.use_border:
        raise ValueError("Use full-resolution uncropped square pixels")
    # Camera axes already agree (right, up, back). Rotate world Z-up to Y-up only.
    basis = Matrix.Rotation(-math.pi / 2, 4, 'X')
    cameras = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        cam = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data = cam.data
        if data.type != 'PERSP' or data.shift_x or data.shift_y:
            raise ValueError("Expected a centered perspective camera")
        m = basis @ cam.matrix_world
        q = m.to_quaternion()
        horizontal = data.sensor_fit == 'HORIZONTAL' or (data.sensor_fit == 'AUTO' and w >= h)
        sensor = data.sensor_height if data.sensor_fit == 'VERTICAL' else data.sensor_width
        focal = data.lens * (w if horizontal else h) / sensor
        camera = dict(extrinsics=dict(position=list(m.translation), quaternion=[q.x, q.y, q.z, q.w],
                                      coordinateSystem="rub"),
                      intrinsics=dict(width=w, height=h, cx=w/2, cy=h/2, fx=focal, fy=focal))
        camera_size(camera)
        cameras.append(camera)
    return cameras


if __name__ == "__main__":
    from bmprod.util import fingerprint
    cameras = sample(bpy.context.scene)
    path = production_home() / "atlas" / "paths" / (fingerprint(cameras) + ".json")
    write_json(path, cameras)
    print(len(cameras), "local cameras:", path)
