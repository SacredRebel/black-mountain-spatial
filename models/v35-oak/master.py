"""V34-ARCH arrays -> editable Blender groups. Run only in a fresh bmprod job."""
import hashlib
import json
import os
from pathlib import Path

import bpy
import numpy as np

root = Path(os.environ['BMPROD_HOME']) / 'input'
target = Path(__file__).with_name('oak-organic.blend')
if target.exists():
    raise FileExistsError('Use a fresh private BMPROD_HOME to preserve previous masters')
pins = json.loads(Path(__file__).with_name('pins.json').read_text())
for name, digest in pins.items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Unexpected source digest: {name}')
groups, specs = json.loads((root / 'groups.json').read_text())
with (root / 'scene.bin').open('rb') as f:
    magic, nv, nt, nm = map(int, np.fromfile(f, '<i4', 4))
    xyz, normals, uv = [np.fromfile(f, '<f4', nv*d).reshape(nv, d) for d in (3, 3, 2)]
    faces = np.fromfile(f, '<i4').reshape(nt, 4)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
scene['identity'] = 'bm-estate/oak-sanctuary'
scene['source'] = '301b7e2134a6265dbfbe39b55b34765b1ce24ce8'
scene['scene_sha256'] = pins['scene.bin']
scene['status'] = 'Organic concept study only. Synthetic site. No runtime substitution.'
bpy.data.texts.new('program.json').write((root / 'program.json').read_text())
materials = []
for spec in specs:
    mat = bpy.data.materials.new(spec['name'])
    mat.use_fake_user = True
    mat.use_nodes = True
    mat['v34'] = json.dumps(spec)
    sockets = mat.node_tree.nodes.get('Principled BSDF').inputs
    mat.diffuse_color = (*spec['base'], 1)
    sockets['Base Color'].default_value = mat.diffuse_color
    sockets['Metallic'].default_value = spec['metal']
    sockets['Roughness'].default_value = spec['rough']
    if spec['type'] in (1, 2):
        sockets['Transmission Weight'].default_value = 1
        sockets['IOR'].default_value = 1.333 if spec['type'] == 2 else 1.5
    if spec['type'] == 3:
        strength = max(spec['emit'])
        sockets['Emission Strength'].default_value = strength
        sockets['Emission Color'].default_value = (*[x/strength for x in spec['emit']], 1)
    materials.append(mat)


def part(name, category, ids, loops, mids):
    collection = bpy.data.collections.get(category)
    if collection is None:
        collection = bpy.data.collections.new(category)
        scene.collection.children.link(collection)
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.vertices.add(len(ids))
    mesh.vertices.foreach_set('co', xyz[ids].ravel())
    if len(mids):
        mesh.loops.add(len(loops))
        mesh.loops.foreach_set('vertex_index', loops)
        mesh.polygons.add(len(mids))
        mesh.polygons.foreach_set('loop_start', np.arange(0, len(loops), 3, dtype='i'))
        mesh.update(calc_edges=True)
        slots, idx = np.unique(mids, return_inverse=True)
        for i in slots:
            mesh.materials.append(materials[i])
        mesh.polygons.foreach_set('material_index', idx.astype('i'))
        mesh.uv_layers.new().data.foreach_set('uv', uv[ids[loops]].ravel())
        mesh.polygons.foreach_set('use_smooth', np.ones(len(mids), dtype=bool))
        mesh.normals_split_custom_set_from_vertices(normals[ids].tolist())
    else:
        obj.hide_viewport = obj.hide_render = True
    for attr, kind, prop, values in [('v34_index','INT','value',ids),
                                     ('v34_normal','FLOAT_VECTOR','vector',normals[ids]),
                                     ('v34_uv','FLOAT2','vector',uv[ids])]:
        mesh.attributes.new(attr, kind, 'POINT').data.foreach_set(prop, values.ravel())
    mesh.update()


used = np.zeros(nv, dtype=bool)
for i, (name, start) in enumerate(groups):
    end = groups[i+1][1] if i+1 < len(groups) else nt
    block = faces[start:end]
    ids, loops = np.unique(block[:, :3].ravel(), return_inverse=True)
    used[ids] = True
    category = ('Enclosed floors' if i < 2 else 'Landscape' if name.startswith('Landscape')
                else 'Interiors' if i in (13, 14, 15, 23) else 'Architecture')
    part(name, category, ids, loops.astype('i'), block[:, 3])
part('Unreferenced source vertices', 'Source archive', np.flatnonzero(~used).astype('i'), [], [])
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
