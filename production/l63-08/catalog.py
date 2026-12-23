from pathlib import Path
from glb import *
from landscape import names
import numpy as np,io,hashlib,csv,copy
sha='394863811281fd02532b707c95eea2696fbc58ad'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def filedata(p):return dict(path=p.as_posix(),bytes=p.stat().st_size,sha256=digest(p))
def stats(path):
 j,b=read(path)
 lo=[];hi=[];count=0
 for n in j['nodes']:
  if 'mesh' not in n:continue
  assert not any(k in n for k in ['scale','rotation','matrix','children'])
  offset=np.array(n.get('translation',[0,0,0]))
  for pr in j['meshes'][n['mesh']]['primitives']:
   a=j['accessors'][pr['attributes']['POSITION']]
   lo.append(offset+a['min']);hi.append(offset+a['max'])
   count+=j['accessors'][pr['indices']]['count']//3
 check=qa[str(path)]
 assert count>0 and count==check['tris'] and check['numErrors']==0,(path,check)
 images=[]
 for image in j.get('images',[]):
  v=j['bufferViews'][image['bufferView']];start=v['byteOffset'];im=Image.open(io.BytesIO(b[start:start+v['byteLength']]));im.verify()
  images.append(dict(size=im.size,bytes=v['byteLength'],format=image['mimeType']))
 return dict(**filedata(path),triangles=count,bounds_y_up_m=[np.min(lo,0).round(5).tolist(),np.max(hi,0).round(5).tolist()],textures=images,materials=len(j.get('materials',[])),warnings=check['numWarnings'])
qa=json.load(open('validation.json'));masters=json.load(open('blend-qa.json'))
register=json.load(open('collection-register-l63.json'))
mapping={x['asset_id']:x for x in register['l63_concepts']}
rows=[];budget=[]
for path in sorted(Path('models').iterdir()):
 aid=path.name
 if aid.startswith('LS'):
  src=dict(asset_id=aid,name=names[int(aid[2:])-1],category='landscape',local_id=True,source='L63-08 landscape.py + L06 mesh library',generator_sha256=digest(Path('landscape.py')))
 else:
  src=dict(mapping[aid],source='SacredRebel/black-mountain-spatial@'+sha,spec=filedata(Path('spec')/(aid+'.json')))
  assert src['spec']['sha256']==next(x['spec_sha256'] for x in json.load(open('l08.json'))['assets'] if x['asset_id']==aid)
 master=path/'master.blend';src['master']={**filedata(master),**masters[str(master)]}
 for k in ['model','lod1','collision']:src[k]=stats(path/(k+'.glb'))
 if (path/'walk.json').exists():src['routes']=json.load(open(path/'walk.json'))
 src['media']=[filedata(x) for x in sorted(Path('L10').glob(aid+'*')) if x.suffix=='.mp4' or x.name.endswith('final.png')]
 rows.append(src)
 budget.append([aid,src['name'],src['category'],src['master']['bytes'],*[src[k][f] for k in ['model','lod1','collision'] for f in ['triangles','bytes']],sum(i['bytes'] for i in src['model']['textures']),round(100*src['lod1']['triangles']/src['model']['triangles'],2)])
assert len(rows)==74
meta=dict(schema='L63-08-local-review-1',register_source=filedata(Path('collection-register-l63.json')),status='Unplaced concept assets for review. No deployment or siting.',scale_m=1,blender='Z up, front -Y',glb='glTF 2.0, Y up, front +Z (x,z,-y), local FFL 0',runtime='External LOD and collision files. Swap by distance, load collision as static triangle geometry. Open doors pivot on local Y. No engine integration test.',assets=rows)
Path('registry.json').write_text(json.dumps(meta,indent=2))
with open('budgets.csv','w') as f:
 w=csv.writer(f);w.writerow('id name category blend_bytes triangles glb_bytes lod1_triangles lod1_bytes collision_triangles collision_bytes jpg_bytes lod1_percent'.split());w.writerows(budget)
for kind in [False,True]:
 subset=[r for r in budget if r[0].startswith('LS')==kind];print('Landscape' if kind else 'Architecture',len(subset))
 for i in range(3,12):
  vals=[r[i] for r in subset];print(i,sum(vals),min(vals),max(vals))
 print('LOD exceptions',[(x[0],x[-1]) for x in subset if x[-1]>25.1])
print('Warnings',sum(x['numWarnings'] for x in qa.values()),'Issues',set(y for x in qa.values() for y in x['issues']))
