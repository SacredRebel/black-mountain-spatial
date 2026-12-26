from detailing import *
names=['Coast live oak','Valley oak','California sycamore','Blue oak','California buckeye','Western redbud','Black oak','California bay','Toyon','Lemonade berry','Coffeeberry','Manzanita','Coyote brush','California sagebrush','White sage','Black sage','Deer grass','Purple needlegrass','Giant wild rye','Blue eyed grass','California fescue','Juncus rush','Yucca','Dudleya','Granite erratic','Stream cobble cluster','Sandstone shelf','Split granite pair','Dry creek gravel','Upright outcrop','Garden flags','Stepping stones','Cedar boardwalk','Curved sett path','Limestone stair','Raised herb bed','Hex kitchen plot','Circular planter','Keyhole garden','Rain garden','Spring basin','Two tier fountain','Linear rill','Reflection pond','Bird bath','Slat bench','Backless bench','Picnic set','Vine pergola','Shade arbor']
def rock(M,g,x,y,r,z,h,n=9):
 a=np.arange(n)*2*pi/n
 pts=np.array([np.cos(a),np.sin(a)]).T*g.uniform(.73,1.14,(n,1))*[r,.73*r]
 rings=[]
 for k,s in enumerate([.72,1,.63,.32]):
  ring3=[(*q,z+h*(k/3+g.uniform(-.08,.08))) for q in pts*s+[x+.08*r*k,y]]
  if rings:
   for i in range(n):M.face([rings[-1][i-1],rings[-1][i],ring3[i],ring3[i-1]],'boulder')
  rings.append(ring3)
 M.face(rings[-1],'boulder');M.face(rings[0][::-1],'boulder')
def generate(i):
 M=Mesh();g=np.random.default_rng(i+6308);M.object(names[i-1],bm_component='landscape')
 if i<=8:
  h=[8,11,12,6,5,4,10,7][i-1];M.tree(0,0,.1,h,64*i,['oak','oak','sycamore','oak','sycamore','olive','oak','olive'][i-1],1.5)
 elif i<=16:
  h=[2.4,1.9,1.45,1.7,1.1,1,.82,.65][i-9]
  for k in range(9+i%5):
   a=2*pi*k/(9+i%5);p=np.array([cos(a),sin(a),0])*h*g.uniform(.24,.58);p[2]=h*g.uniform(.43,.89)
   M.tube([(0,0,-.03),p*.45+[0,0,h*.17],p],[.03,.02,.009],'bark',6)
   for _ in range(32):
    q=p+g.normal(0,h*.106,3);d=np.array([cos(a+_),sin(a+_),g.uniform(-.5,1)])*.067;u=np.cross(d,[0,0,.35])
    M.face([q,q+d*.45+u,q+d,q+d*.45-u],'leaf_olive' if i%2 else 'leaf_oak')
 elif i<=24:
  h=[.85,.6,1.4,.32,.42,.95,1.15,.23][i-17]
  for k in range(54 if i>22 else 185):
   t=k*2.39996;r=g.uniform(.03,.43);u=np.array([cos(t),sin(t),0]);v=np.array([-sin(t),cos(t),0])*([.011,.004,.014,.01,.008,.006,.057,.039][i-17]);p=r*u*h*.35
   last=None
   for f in np.linspace(0,1,6):
    q=p+u*(r*h*f**2*(2 if i>22 else 1))+[0,0,h*(f-r*1.38*f**2)]
    pair=[q-v*(1-.94*f),q+v*(1-.94*f)]
    if last:M.face(last+pair[::-1],'leaf_olive' if k%3 else 'leaf_oak')
    last=pair
 elif i<=30:
  n,r,h=[(1,1.35,1.7),(9,.32,.24),(1,1.8,.48),(2,1,1.55),(37,.15,.105),(1,.68,2.1)][i-25]
  for j in range(n):
   a=j*2.4;s=r*1.25*np.sqrt(j);rock(M,g,s*cos(a),s*sin(a),r*g.uniform(.84,1.21),-.05,h*g.uniform(.78,1.18),7+j%4)
 elif i<=35:
  if i==33:
   for x in [-.58,.58]:M.wallseg((x,-2),(x,2),.11,-.17,-.05,'glulam')
  for j in range([5,6,24,12,6][i-31]):
   if i==31:
    for x in [-.4,.4]:M.slab(rect(x-.39,j*.8-2,x+.39,j*.8-1.22),-.13,0,'travertine')
   if i==32:M.slab(reg_poly(8,.39,.17*(-1)**j,(j-2.5)*.83,rot=j*17),-.14,0,'limestone')
   if i==33:M.slab(rect(-.87,j/6-2,.87,j/6-1.845),-.06,0,'cedar')
   if i==34:
    for k in range(4):M.slab([(r*cos(t)-4,r*sin(t)) for r,t in [(3.2+k*.4,j*.1-.6),(3.59+k*.4,j*.1-.6),(3.59+k*.4,j*.1-.505),(3.2+k*.4,j*.1-.505)]],-.12,0,'limestone')
   if i==35:M.slab(rect(-1.2,j*.36,1.2,j*.36+.36),-.1,.15*(j+1),'limestone')
 elif i<=40:
  poly=[rect(-1.4,-.6,1.4,.6),reg_poly(6,1.32),circle(.86,n=24),sector(0,0,.52,1.72,28,332,20),reg_poly(9,2.2)][i-36]
  h=[.58,.32,.71,.43,.14][i-36];M.slab(poly,-.15,h-.055,'meadow')
  for a,b in zip(poly,poly[1:]+poly[:1]):M.wallseg(a,b,.105,0,h,'cedar' if i<38 else 'limestone')
  for j in range(45):
   x,y=g.uniform(-1.8,1.8,2)
   if point_in((x,y),poly):
    for t in range(20):M.leaf(np.array([x,y,h+.08])+g.normal(0,.08,3),.125,(0,0,1),'leaf_olive',g)
 elif i<=45:
  if i==45:M.cyl(0,0,0,.78,.23,.09,'limestone')
  for layer in range(2 if i==42 else 1):
   r=[1.32,1.7,.42,2.4,.51][i-41]/(layer+1);z=[.28,.47,.13,.12,.86][i-41]+layer*.62
   if layer:M.cyl(0,0,0,z,.19,.135,'limestone')
   poly=rect(-r,-3,r,3) if i==43 else reg_poly(8 if i==44 else 32,r)
   M.slab(poly,z-.175 if i==45 or layer else -.09,z-.1,'poolbed');M.face([(*p,z-.046) for p in poly],'water')
   for a,b in zip(poly,poly[1:]+poly[:1]):M.wallseg(a,b,.105,z-.17,z,'travertine')
   if layer:
    for t in np.arange(12)*pi/6:
     M.tube([((r+s)*cos(t),(r+s)*sin(t),z-3*s*s) for s in np.linspace(0,.47,10)],[.021]*10,'water',6)
 elif i<=48:
  if i==48:table(M,0,0,0,0,2.5,1);seat(M,0,-.86,pi,2.35,back=False)
  seat(M,0,.86 if i==48 else 0,0,2.35 if i==48 else 1.75,back=i==46)
 else:
  w=2.3 if i==49 else 1.25
  for s in [-1,1]:
   for y in [-1.4,1.4]:
    M.cyl(s*w,y,0,2.54,.11,.11,'glulam',12);M.cyl(s*w,y,0,.23,.17,.17,'bronze')
    beam(M,(s*w,y,1.85),(s*(w-.58),y,2.49),.068)
   M.wallseg((-w-.28,s*1.4),(w+.28,s*1.4),.16,2.45,2.63,'cedar')
  for x in np.linspace(-w-.2,w+.2,19 if i==49 else 11):M.wallseg((x,-1.71),(x,1.71),.09,2.63,2.81,'glulam')
  if i==50:seat(M,0,1,0,1.85)
 return M
