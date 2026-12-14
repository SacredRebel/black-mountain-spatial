"""Reopen the master in Blender and compare every source vertex and ordered triangle."""
import json
import os
from pathlib import Path
import bpy
import numpy as np

root = Path(os.environ['BMPROD_HOME']) / 'input'
groups, specs = json.loads((root / 'groups.json').read_text())
with (root / 'scene.bin').open('rb') as f:
    magic, nv, nt, nm = map(int, np.fromfile(f, '<i4', 4))
    xyz, normals, uv = [np.fromfile(f, '<f4', nv*d).reshape(nv, d) for d in (3, 3, 2)]
    faces = np.fromfile(f, '<i4').reshape(nt, 4)


def read(seq, prop, width=1, dtype='i'):
    values = np.empty(len(seq)*width, dtype=dtype)
    seq.foreach_get(prop, values)
    return values.reshape(-1, width) if width > 1 else values


scene = bpy.context.scene
assert scene.unit_settings.system == 'METRIC' and scene.unit_settings.scale_length == 1
assert len(scene.objects) == len(groups)+1
for spec in specs:
    assert json.loads(bpy.data.materials[spec['name']]['v34']) == spec
seen = np.zeros(nv, dtype=bool)
groups.append(['Unreferenced source vertices', nt])
for i, (name, start) in enumerate(groups):
    obj = scene.objects[name]
    assert obj.matrix_world.is_identity
    mesh = obj.data
    ids = read(mesh.attributes['v34_index'].data, 'value')
    seen[ids] = True
    np.testing.assert_array_equal(read(mesh.vertices, 'co', 3, 'f'), xyz[ids])
    np.testing.assert_array_equal(read(mesh.attributes['v34_normal'].data, 'vector', 3, 'f'), normals[ids])
    np.testing.assert_array_equal(read(mesh.attributes['v34_uv'].data, 'vector', 2, 'f'), uv[ids])
    if start == nt:
        assert not mesh.polygons
        continue
    block = faces[start:groups[i+1][1]]
    corners = ids[read(mesh.loops, 'vertex_index')]
    np.testing.assert_array_equal(corners.reshape(-1, 3), block[:, :3])
    np.testing.assert_array_equal(read(mesh.polygons, 'loop_start'), np.arange(0, len(corners), 3))
    np.testing.assert_array_equal(read(mesh.uv_layers.active.data, 'uv', 2, 'f'), uv[corners])
    slots = np.array([specs.index(json.loads(m['v34'])) for m in mesh.materials])
    np.testing.assert_array_equal(slots[read(mesh.polygons, 'material_index')], block[:, 3])
assert seen.all()
print('PASS: source vertices, normals, UVs, topology and materials', nv, nt, nm)
