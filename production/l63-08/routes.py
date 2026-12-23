import numpy as np,json
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,label
def verify(M,D,path):
 P,N,U,T,O=M.arrays();tri=P[T[:,:3]];S=25
 lo=np.floor(tri.min((0,1))[:2])-1;hi=np.ceil(tri.max((0,1))[:2])+1
 def blank():return Image.new('L',tuple(((hi-lo)*S).astype(int)))
 def points(poly):return [tuple(p) for p in ((np.array(poly)[:,:2]-lo)*S).round().astype(int)]
 support=blank();block=blank();floor=ImageDraw.Draw(support);wall=ImageDraw.Draw(block)
 for t,i in zip(tri,O):
  z=t[:,2];role=M.objects[i].get('bm_component')
  if role in ['floor','terrace','pool'] and max(abs(z))<.04:floor.polygon(points(t),1)
  if max(z)>.07 and min(z)<1.85 and role!='planting':wall.polygon(points(t),1)
 free=(np.array(support)>0)&(np.array(block)==0)
 labels,count=label(distance_transform_edt(free)>.27*S)
 start=(0,-12.5) if 'SG' in D.aid else (0,-28)
 x,y=points([start])[0];key=labels[y,x];assert key
 output=np.zeros((*free.shape,3),np.uint8);output[free]=[191,176,145];output[labels==key]=[65,166,143];output[np.array(block)>0]=[85,60,45]
 Image.fromarray(output[::-1]).save(path/'walk.png')
 results={}
 for r in D.rooms:
  mask=blank();ImageDraw.Draw(mask).polygon(points(r['poly']),1)
  results[r['id']]=round(float(((labels==key)&(np.array(mask)>0)).sum()/S**2),3)
 print('WALK',results,flush=True)
 json.dump(dict(start=start,grid_m=1/S,radius_m=.27,height_m=1.85,reachable_m2=results),open(path/'walk.json','w'),indent=2)
 assert min(results.values())>1
