import bpy,numpy as np,json
from pathlib import Path
base=Path(__file__).resolve().parent
allchecks={}
for p in [base/'Components.blend',*sorted((base/'models').glob('*/master.blend'))]:
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
 sc=bpy.context.scene
 assert sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1
 meshes=[o for o in sc.objects if o.type=='MESH']
 assert meshes
 tris=0
 for o in meshes:
  me=o.data;assert me.polygons and len(me.materials)>0,(p,o.name)
  co=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',co)
  assert np.isfinite(co).all() and not me.validate(),(p,o.name)
  tris+=len(me.loop_triangles)
 if p.name=='master.blend':
  assert sc['asset_id']==p.parent.name
  assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.name.startswith('palette'))
  if sc.cycles.use_denoising:
   sc.cycles.use_denoising=False
   bpy.context.preferences.filepaths.save_version=0
   bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
 else:
  assert sum(1 for c in bpy.data.collections if c.asset_data)==8
  assert sum(1 for o in meshes for m in o.modifiers if m.type=='NODES')>=8
 allchecks[str(p.relative_to(base))]=dict(meshes=len(meshes),baseTriangles=tris)
(base/'blend-qa.json').write_text(json.dumps(allchecks,indent=2))
