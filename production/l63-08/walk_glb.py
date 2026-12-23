from glb import *
from routes import verify
from detailing import *
class Geometry:
 def arrays(self):return self.data
for aid in ['L63-SG-01','L63-SA-01']:
 path=Path('models')/aid
 c=next(x for x in co.REG if x['aid']==aid);D=Design(aid,c['name'],c['category']);c['build'](D)
 for key in ['model','collision']:
  a,b=read(path/(key+'.glb'))
  def get(i):
   x=a['accessors'][i];v=a['bufferViews'][x['bufferView']];o=v.get('byteOffset',0)+x.get('byteOffset',0)
   return np.frombuffer(b,dtype={5121:'B',5123:'H',5125:'I',5126:'f'}[x['componentType']],offset=o,count=x['count']*(3 if x['type']=='VEC3' else 1))
  M=Geometry();M.objects=[];points=[];faces=[];ids=[];cnt=0
  for node in a['nodes']:
   if 'mesh' not in node:continue
   role=node['extras'];M.objects.append(role)
   for p in a['meshes'][node['mesh']]['primitives']:
    v=get(p['attributes']['POSITION']).reshape(-1,3)+node.get('translation',[0,0,0]);points.append(v[:,[0,2,1]]*[1,-1,1])
    f=get(p['indices']).reshape(-1,3).astype(int)+cnt;cnt+=len(v);faces.append(f);ids.extend([len(M.objects)-1]*len(f))
  M.data=(np.vstack(points),None,None,np.vstack(faces),ids)
  dst=path/('walk-'+key);dst.mkdir(exist_ok=True);verify(M,D,dst)
