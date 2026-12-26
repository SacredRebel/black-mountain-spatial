from plan_fixed import *
from kit_l63 import *
import concepts_l63 as co, sg01_full_l63 as home
from math import sin,cos,pi
def ring(M,x,y,z,r,b,m,n=64):
 M.tube([(x+r*cos(t),y+r*sin(t),z) for t in np.linspace(0,2*pi,n+1)],[b]*(n+1),m,8)
def beam(M,a,b,r=.045,m='glulam'):
 M.tube([a,b],[r,r],m,8)
def seat(M,x,y,ang,w,z=0,back=True):
 d=np.array([cos(ang),sin(ang)]); u=np.array([-d[1],d[0]]);p=np.array([x,y])
 for side in [-1,1]:
  for end in [-1,1]:
   q=p+side*d*(w/2-.07)+end*u*.16
   beam(M,(*q,z),(*q,z+(.84 if back and end==1 else .42)),.032,'bronze')
 for j in range(5):
  q=p+u*(j-2)*.093;M.wallseg(q-w/2*d,q+w/2*d,.085,z+.41,z+.45,'cedar')
 if back:
  for j in range(3):
   q=p+u*.18;M.wallseg(q-w/2*d,q+w/2*d,.042,z+.57+j*.095,z+.65+j*.095,'glulam')
def table(M,x,y,z,a,w,d):
 u=np.array([cos(a),sin(a)]);v=np.array([-u[1],u[0]]);p=np.array([x,y])
 for i in (-1,1):
  for j in (-1,1):
   q=p+i*(w/2-.09)*u+j*(d/2-.09)*v
   M.cyl(*q,z,z+.71,.035,.052,'bronze',8)
 for i in range(6):
  q=p+v*(i-2.5)*d/6;M.wallseg(q-u*w/2,q+u*w/2,d/6-.003,z+.71,z+.755,'glulam')
def suite(M):
 for f in home.furnish():
  name=f['name']; x,y,z,w,d,h,a=[f[k] for k in ['x','y','z0','w','d','h','rot']]
  if name=='Console':continue
  M.object(f['room']+' '+name,bm_component='furniture')
  if 'chair' in name:
   seat(M,x,y,a,w);continue
  if name in ['Dining table','Outdoor table','Desk']:
   table(M,x,y,z,a,w,d);continue
  if name=='Kitchen counter':z=.86;h=.04
  if name=='Freestanding tub':
   for rad,b,zz in [(.34,.055,.52),(.32,.043,.46),(.28,.05,.16)]:
    path=[(x+(.47+rad)*cos(t),y+rad*sin(t),zz) for t in np.linspace(0,2*pi,41)]
    M.tube(path,[b]*41,'lime',10)
   M.ellipsoid(x,y,.27,.79,.34,.26,'lime',36,14);M.ellipsoid(x,y,.51,.69,.27,.015,'water',32,6);continue
  if f['kind']=='cyl':
   M.cyl(x,y,z,z+h,w/2,w/2 if 'hood' not in name else .14,f['mat'],48)
   if 'Pendant' in name:
    beam(M,(x,y,z+h),(x,y,5.6 if z==3 else 3.3),.012,'bronze');ring(M,x,y,z,w/2,.018,'bronze',24)
   if 'rug' in name:
    for r in [2.25,2.32,2.44]:ring(M,x,y,z+h,r,.013,'cedar')
   if 'hearth' in name:
    ring(M,x,y,z+h,w/2,.026,'bronze')
   continue
  p=np.array([x,y]);u=np.array([cos(a),sin(a)]);v=np.array([-u[1],u[0]])
  def part(i,j,width,depth,lo,hi,m):
   q=p+i*u+j*v;M.wallseg(q-u*width/2,q+u*width/2,depth,lo,hi,m)
  if name=='Bookshelves':
   for k in range(7):part(0,0,w,d,k*.34,k*.34+.036,'glulam')
   for i in [-1,0,1]:part(i*(w/2-.02),0,.04,d,0,h,'cedar')
   for i in range(24):
    for k in range(4):part((i-11.5)*.106,0,.094,.21,.04+k*.34,.26+k*.34+.04*sin(i+k),['bronze','linen','cedar'][i%3])
   continue
  if name.startswith('Bed (') or name.startswith('Sofa') and 'back' not in name:
   part(0,0,w,d,0,.2,'cedar')
   n=3 if 'Sofa' in name else 1
   for i in range(n):part((i-(n-1)/2)*w/n,0,w/n-.015,d,.2,h,'linen')
   if n==1:
    for side in [-1,1]:part(side*w*.23,-.65,w*.42,.45,h,h+.105,'linen')
    part(0,.64,w+.02,.62,h,h+.028,'leaf_olive')
  else:part(0,0,w,d,z,z+h,f['mat'])
  if name in ['Coat cupboard','Wardrobe','Counter base','Island','Vanity']:
   n=round(w/.56)
   for i in range(n):
    t=(i+.5)*w/n-w/2
    for side in [-1,1]:
     part(t,side*d/2,w/n-.012,.023,.08,h-.02,'cedar')
     part(t,side*(d/2+.023),.14,.025,h*.72,h*.72+.025,'bronze')
def model(aid):
 c=next(x for x in co.REG if x['aid']==aid);D=Design(aid,c['name'],c['category']);D.main=None;c['build'](D)
 house=aid=='L63-SG-01'; temple=aid=='L63-SA-01'
 if temple:
  D.extra=[];D.rooms=[r for r in D.rooms if r['id']!='WC']
 old=Mesh.dome
 def dome(s,*a,**kw):old(s,*a,n=128,rings=20,**kw)
 Mesh.dome=dome
 try:M,P=build3d(D,False)
 finally:Mesh.dome=old
 if temple:
  M.object('Split water court',bm_component='floor')
  for l,r in [(-6,-5.65),(-.55,.55),(5.65,6)]:M.slab(rect(l,-29,r,-17),-.38,0,'travertine')
  for l,r in [(-29,-28.65),(-17.35,-14.48)]:M.slab(rect(-6,l,6,r),-.38,0,'travertine')
  D.room('WC','Water court',rect(-6,-29,6,-17),kind='court')
  for radius in [5,6.6,8.2]:
   M.object('Aisled cedar stalls',bm_component='furniture')
   for a in np.arange(12)*pi/6+pi/12:
    seat(M,radius*cos(a),radius*sin(a),a-pi/2,2*radius*sin(pi/12)-1.16)
  for k in range(12):
   a=k*pi/6+pi/12;x,y=11.61*cos(a),11.61*sin(a)
   M.object('Dome springing',bm_component='column')
   M.cyl(x,y,0,6,.185,.145,'glulam',20)
   for z in [.08,.26,5.6,5.8]:M.cyl(x,y,z,z+.12,.22,.22,'bronze',24)
   beam(M,(x,y,5.94),(x*.85,y*.85,3.03),.014,'bronze')
   M.cyl(x*.85,y*.85,2.6,3.03,.14,.14,'warm_light')
   ring(M,x*.85,y*.85,2.6,.14,.019,'bronze',24)
  M.object('Compass inlay',bm_component='finish')
  for r in [1.45,1.55,4.3,4.36,9.6,9.72]:ring(M,0,0,0,r,.009,'bronze',96)
 if aid=='L63-SA-04':
  for row in range(5):
   r=6.66+1.2*row;z=.4*(row+1)
   M.object('Tier '+str(row+1),bm_component='furniture')
   for angle in np.linspace(pi/2+.15,3*pi/2-.15,15):
    if abs(angle-pi)<.11:continue
    seat(M,r*cos(angle),r*sin(angle),angle-pi/2,.17*r,z,False)
  M.object('Stage reveal',bm_component='trim')
  for r in [2.8,2.89,2.98]:ring(M,0,0,.005,r,.012,'bronze',72)
  for y in [-6.5,-2.2,2.2,6.5]:
   beam(M,(-14.2,y,3.55),(-6.2,y,3.55),.115)
   for x in [-14.2,-6.2]:
    beam(M,(x,y,2.73),(x+(.85 if x<-10 else -.85),y,3.55),.074)
    M.cyl(x,y,3.25,3.46,.15,.15,'bronze',16)
 if house:
  suite(M)
  M.object('Entry landing',bm_component='floor');M.slab(rect(-3,-13.45,3,-10.88),-.4,0,'travertine')
  for k in [2,6]:
   M.object('Terrace approach',bm_component='floor')
   s=1 if k==2 else -1
   M.slab([(s*x,y) for x,y in [(3,-13.45),(13,-13.45),(13,-5),(10.88,-5),(4.51,-10.89),(3,-10.89)]],-.32,0,"gravel")
   M.slab(rect(min(10.88*s,13*s),-5,max(10.88*s,13*s),5),-.35,0,'travertine')
   for y in [-4,4]:
    M.object('Veranda post',bm_component='column');M.cyl(s*10.6,y,0,3.02,.115,.115,'glulam',12)
    for z in [.1,2.68]:M.cyl(s*10.6,y,z,z+.11,.14,.14,'bronze')
 if not house and not temple:
  for r in D.rooms:
   if r['kind'] not in ['room','walled'] or area(r['poly'])<8:continue
   x,y=centroid(r['poly']);z=LEVEL_Z[r['level']]
   if not point_in((x,y),r['poly']):continue
   M.object('Joinery '+r['id'],bm_component='furniture')
   name=r['name'].lower()
   if any(t in name for t in ['bed','suite','sleep','cell']):
    M.slab(rect(x-.8,y-1,x+.8,y+1),z,z+.27,'cedar');M.slab(rect(x-.78,y-.98,x+.78,y+.98),z+.27,z+.49,'linen')
    for i in [-.36,.36]:M.ellipsoid(x+i,y+.68,z+.52,.34,.21,.095,'linen')
   elif r['kind']=='walled' or aid.startswith('L63-SA'):seat(M,x,y,0,1.5,z)
   elif area(r['poly'])>15 and not any(s in name for s in ['bath','wc','entry','stair','hallway']):
    table(M,x,y,z,0,1.65,.86)
    for sign in [1,-1]:
     for i in [-.45,.45]:seat(M,x+i,y+.79*sign,0 if sign==1 else pi,.45,z)
    if r['h']>2.8:
     beam(M,(x,y,z+2.3),(x,y,z+r['h']),.012,'bronze');M.cyl(x,y,z+2.12,z+2.3,.26,.14,'warm_light')
 for i,w in enumerate(P['walls']):
  p=np.array(w['p']);d=np.array(w['q'])-p;d/=np.linalg.norm(d);v=np.array([-d[1],d[0]])
  z=w['z0'];th=w['t']
  for j,o in enumerate(w['openings']):
   l=o['s1']-o['s0'];a=p+d*o['s0'];b=a+d*l;lo=z+o['sill'];hi=z+o['head']
   M.object('Casing %d.%d'%(i,j),bm_component='trim')
   for q in [a,b]:M.wallseg(q-d*.036,q+d*.036,th+.036,lo,hi+.06,'glulam')
   M.wallseg(a,b,th+.05,hi,hi+.074,'glulam')
   if o['kind'] not in ['door','opening']:
    M.wallseg(a,b,th+.14,lo-.046,lo+.004,'travertine')
    if w['ext'] and l>1.2:
     for n in range(4):
      off=-v*(th/2+.09+n*.13)
      M.wallseg(a+off,b+off,.09,hi+.11,hi+.165,'cedar')
     for q in [a,b]:beam(M,(*(q-v*th/2),hi+.075),(*(q-v*(th/2+.55)),hi+.075),.038)
   if o['kind']=='door':
    for k in range(2 if l>1.6 else 1):
     width=l/(2 if l>1.6 else 1)-.07
     hinge=(a+.046*d if k==0 else b-.046*d)+v*(th*.5+.055)
     M.object('Open leaf %d.%d.%d'%(i,j,k),bm_component='door',pivot=[*hinge,z],close_deg=-90 if not k else 90)
     M.wallseg(hinge,hinge+v*width,.045,lo+.018,hi-.025,'cedar')
     for n in range(8):
      q=hinge+v*(n+.5)*width/8;M.wallseg(q-v*.012,q+v*.012,.053,lo+.04,hi-.044,'glulam')
     for zz in [.22,1.12,2.14]:M.cyl(*hinge,z+zz,z+zz+.11,.025,.025,'bronze',10)
     q=hinge+v*(width-.1)
     for side in [-1,1]:
      t=q+d*side*.078;beam(M,(*q,z+1),(*t,z+1),.021,'bronze');beam(M,(*t,z+1),(*(t-v*.13),z+1),.016,'bronze')
 for rf in D.roofs:
  M.object('Roof joinery',bm_component='trim')
  if rf['kind']=='facets':
   for face in rf['facets']:
    pts=np.array(face);t=rf.get('t',.3)
    for a,b in zip(pts,np.roll(pts,-1,axis=0)):
     if np.linalg.norm(a-b)<.05:continue
     beam(M,a+[0,0,.012],b+[0,0,.012],.026,'bronze')
     beam(M,a-[0,0,t],b-[0,0,t],.076)
     if abs(a[2]-b[2])<.01 and a[2]<min(pts[:,2])+.01:
      beam(M,a-[0,0,.09],b-[0,0,.09],.082,'bronze')
      n=max(2,int(np.linalg.norm(a-b)/.48))
      top=pts[pts[:,2]>a[2]+.01]
      if len(top):
       if np.linalg.norm(a-top[0])>np.linalg.norm(a-top[-1]):top=top[::-1]
       for k in range(1,n):
        s=a+(b-a)*k/n;e=top[0]+(top[-1]-top[0])*k/n
        beam(M,s+[0,0,.012],e+[0,0,.012],.015,rf['m'])
        if k%2==0:beam(M,s-[0,0,t],e-[0,0,t],.058)
  if rf['kind']=='dome':
   R,H=rf['r'],rf['rise'];S=(R*R+H*H)/(2*H);z=rf['z0']+H-S;x,y=rf['cx'],rf['cy'];r=rf.get('oculus',0)
   angles=np.linspace(math.asin(r/S),math.asin(R/S),25)
   for a in np.arange(24)*pi/12:
    s=S-rf.get('t',.2)
    M.tube([(x+s*sin(t)*cos(a),y+s*sin(t)*sin(a),z+s*cos(t)) for t in angles],[min(.095,R*.019)]*25,'glulam',8)
   for t in angles[::6]:
    if t>.01:ring(M,x,y,z+s*cos(t),s*sin(t),min(.08,R*.018),'bronze',128)
   if rf.get('drum'):
    for a in np.arange(16)*pi/8:
     q=(x+R*cos(a),y+R*sin(a));M.cyl(*q,rf['z0']-rf['drum'],rf['z0'],.04,.04,'bronze',8)
 for i,(x,y,h,kind) in enumerate(D.trees[:12]):
  M.object('Canopy %d'%i,bm_component='planting');M.tree(x,y,-.18,h,301+i,kind if kind in ['oak','olive','sycamore'] else 'oak',.6)
 return M,D
