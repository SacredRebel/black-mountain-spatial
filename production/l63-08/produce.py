import sys,os,bpy,bmesh,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root);sys.path.insert(0,str(root))
from detailing import *
from mathutils import Vector
def material(i,img):
 key=MAT_KEYS[i];s=MATERIALS[key];m=bpy.data.materials.new(key);m.use_nodes=True;m.diffuse_color=(*s['base'],1);m['source_key']=key
 tree=m.node_tree;b=tree.nodes.get('Principled BSDF')
 b.inputs['Roughness'].default_value=s['rough']
 if key in ('bronze','steel','copper','zinc'):b.inputs['Metallic'].default_value=.68
 if key in ('glass','polycarb','water'):
  b.inputs['Alpha'].default_value=.19 if key!='water' else .78;b.inputs['Base Color'].default_value=(.07,.33,.37,1);b.inputs['Roughness'].default_value=.14
 elif key=='warm_light':
  b.inputs['Emission Color'].default_value=(1,.55,.21,1);b.inputs['Emission Strength'].default_value=6
 else:
  tex=tree.nodes.new('ShaderNodeTexImage');tex.image=img;tex.location=(-620,230)
  tree.links.new(tex.outputs[0],b.inputs['Base Color'])
  bump=tree.nodes.new('ShaderNodeBump');bump.location=(-330,-280);bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.025
  tree.links.new(tex.outputs[0],bump.inputs['Height']);tree.links.new(bump.outputs[0],b.inputs['Normal'])
 return m
def write(path):
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_apply=True,export_extras=True,export_animations=False,export_image_format='AUTO',export_yup=True,export_cameras=False,export_lights=False)
def build(aid):
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc['asset_id']=aid;sc['source']='SacredRebel/black-mountain-spatial@394863811281fd02532b707c95eea2696fbc58ad'
 bpy.context.preferences.filepaths.save_version=0
 path=root/'models'/aid;path.mkdir(exist_ok=True)
 land=aid.startswith('LS')
 if land:
  from landscape import generate
  M=generate(int(aid[2:]));D=None
 else:
  spec=root/'spec'/(aid+'.json');sc['spec_sha256']=hashlib.sha256(spec.read_bytes()).hexdigest()
  assert sc['spec_sha256']==next(x for x in json.load(open('l08.json'))['assets'] if x['asset_id']==aid)['spec_sha256']
  M,D=model(aid)
 img=bpy.data.images.load(str(root/'palette.jpg'));img.pack()
 mats={i:material(i,img) for i in set(t[3] for t in M.T)}
 P,N,U,T,O=M.arrays();assert np.isfinite(P).all()
 tri=P[T[:,:3]];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);valid=np.linalg.norm(cross,axis=1)>1e-7
 groups={}
 for j,g in enumerate(M.objects):
  role=g.get('bm_component','detail')
  name=g['name'] if role in ['door','floor','roof','wall','furniture'] else role
  groups.setdefault((role,name),[]).append(j)
 for (role,name),ids in groups.items():
  sel=np.where(valid & np.isin(O,ids))[0]
  if not len(sel):continue
  g=M.objects[ids[0]];origin=np.array(g.get('pivot',[0.,0.,0.]))
  pts=tri[sel];idx=T[sel,3]
  verts,faces=np.unique(np.round(pts.reshape(-1,3),6),axis=0,return_inverse=True)
  me=bpy.data.meshes.new(name);me.from_pydata((verts-origin).tolist(),[],faces.reshape(-1,3).tolist());me.update()
  ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);ob.location=origin;ob['bm_component']=role;ob['asset_id']=aid
  if 'close_deg' in g:ob['close_deg']=g['close_deg']
  keys,mi=np.unique(idx,return_inverse=True)
  for k in keys:me.materials.append(mats[k])
  ob['material_keys']=','.join(MAT_KEYS[k] for k in keys)
  me.polygons.foreach_set('material_index',mi.astype('i'))
  axis=np.abs(cross[sel]).argmax(1)
  uv=np.empty((len(sel),3,2))
  for i,axes in enumerate([[1,2],[0,2],[0,1]]):uv[axis==i]=pts[axis==i][:,:,axes]
  uv-=np.floor(uv.mean(1,keepdims=True)/5)*5
  uv=np.clip((uv+4)/13,.025,.975)
  uv=(uv+np.stack([idx%8,idx//8],1)[:,None,:])/[8,4]
  me.uv_layers.new().data.foreach_set('uv',uv.astype('f').ravel())
  me.validate();me.update()
  if role=='furniture' and not land:
   mod=ob.modifiers.new('Eased edges','BEVEL');mod.width=.008;mod.segments=2;mod.angle_limit=.65
 if aid in ['L63-SG-01','L63-SA-01']:
  from routes import verify
  verify(M,D,path)
  from shots import stage
  stage(sc,aid)
 bpy.context.view_layer.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(path/'master.blend'),compress=True)
 write(path/'model.glb')
 for ob in list(sc.objects):
  if ob.type!='MESH':bpy.data.objects.remove(ob,do_unlink=True);continue
  ob.modifiers.clear();role=ob['bm_component']
  if role in ('trim','finish','furniture','planting','door','roof','detail') or land:
   mod=ob.modifiers.new('Distance','DECIMATE');mod.ratio=.235 if land else (.12 if role in ('trim','furniture','planting') else .23)
 write(path/'lod1.glb')
 for ob in list(sc.objects):
  if not land and ob['bm_component'] not in ['floor','wall','column','stair','terrace']:bpy.data.objects.remove(ob,do_unlink=True);continue
  ob.data.materials.clear()
  if land:ob.modifiers[-1].ratio=.09
  else:ob.modifiers.clear()
  if ob.data.uv_layers:ob.data.uv_layers.remove(ob.data.uv_layers[0])
  ob.name='COL_'+ob.name
 write(path/'collision.glb')
for aid in sys.argv[sys.argv.index('--')+1:]:build(aid)
