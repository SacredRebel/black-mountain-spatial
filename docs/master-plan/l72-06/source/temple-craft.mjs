// L83-02: the Temple of Resonance, carved. Same plan, heights, doors, seats and instruments as grand() in buildings.mjs, and the same walls to
// walk into: `solid` is taken from it unchanged. What is new is the stone, bronze, glass, floor and planting. The far copy is still grand(true).
// Sizes in metres. Dressed stone has a 12 mm chamfer; carving stands 30 to 90 mm proud. An art concept, not a structural design.
import {PI,TAU,sin,cos,sqrt,hypot,abs,min,max,round,atan2,rnd} from './kit.mjs';
import {Craft,column,shrub,tuft,planter,tree,block,face,sub} from './craft.mjs';
import {grand,ground,floorInlay,roof,pattern,arcs,pol} from './buildings.mjs';
const R=16,H=12,WR=14.7,OUT=WR+.3,IN=WR-.35,HALF=1.35,SILL=3,HEAD=9.4,DIRS=[0,PI/2,PI,1.5*PI];
// Frames on the walls: x to the right as you face it, y up, d out of the wall.
const outside=(a,r=OUT)=>(x,y,d)=>pol(r+d,a+x/r,y),inside=(a,r=IN)=>(x,y,d)=>pol(r-d,a-x/r,y);
const flat=(a,z)=>(x,y,d)=>[(z+d)*sin(a)+x*cos(a),y,(z+d)*cos(a)-x*sin(a)];
/** One cell of the carved picture (0 round plate, 1 to 3 square plates) laid in a rectangle. */
function carved(k,F,cell,x0,x1,y0,y1,d,nx=1){const u=(cell%2)/2,v=cell<2?.5:0,m=.004;k.surf('relief',(s,t)=>F(x0+(x1-x0)*s,y0+(y1-y0)*t,d),nx,1,(s,t)=>[u+m+(.5-2*m)*s,v+m+(.5-2*m)*t]);}
/** A frame of four blocks round a rectangle. */
function frame(k,mat,F,x0,x1,y0,y1,w,d0,d1,c){block(k,mat,F,x0-w,x1+w,y1,y1+w,d0,d1,c);block(k,mat,F,x0-w,x1+w,y0-w,y0,d0,d1,c);block(k,mat,F,x0-w,x0,y0,y1,d0,d1,c);block(k,mat,F,x1,x1+w,y0,y1,d0,d1,c);}

/** A small bronze boss, an eight-sided cone. */
function carvedBoss(k,F,x,y,d,r){const p=[[r,0],[.001,r*.6]];k.surf('bronze',(s,t)=>{const [q,e]=p[round(t)],a=TAU*s;return F(x+q*cos(a),y+q*sin(a),d+e);},8,1,(s,t)=>[s*r*6,t*r]);}

// ---- wall with real openings: light comes in where the glass is
function walls(k,gA){const ho=.55/WR,hi=.76/WR,wins=[];
 for(const [a0,a1] of arcs(DIRS.map(a=>[a,gA]))){const ws=[];for(let i=0;i<32;i++)for(const t of [-TAU,0,TAU]){const a=TAU*i/32+t;if(a>a0+.05&&a<a1-.05&&!DIRS.some(d=>abs(atan2(sin(a-d),cos(a-d)))<.12))ws.push(a);}ws.sort((p,q)=>p-q);wins.push(...ws);
  const line=o=>{const c=[a0];for(const w of ws){const l=c[c.length-1];c.push(l+(w-o-l)/2,w-o,w,w+o);}c.push((c[c.length-1]+a1)/2,a1);return c;};
  const skin=(mat,A,r,y0,y1,flip,keep)=>{for(let i=0;i<A.length-1;i++)if(!keep||keep((A[i]+A[i+1])/2))k.surf(mat,(s,t)=>pol(r,A[i]+(A[i+1]-A[i])*s,y0+(y1-y0)*t),1,1,(s,t)=>[(A[i]+(A[i+1]-A[i])*s)*r,y0+(y1-y0)*t],flip);};
  const oA=line(ho),iA=line(hi),clear=o=>m=>!ws.some(w=>abs(m-w)<o);
  for(const [y0,y1,cut] of [[0,SILL,false],[SILL,HEAD,true],[HEAD,H-.05,false]]){skin('sandstone',oA,OUT,y0,y1,false,cut&&clear(ho));skin('plaster',iA,IN,y0,y1,true,cut&&clear(hi));}
  for(const w of ws){const y=sillOf(w);if(y>SILL){k.surf('sandstone',(s,t)=>pol(OUT,w-ho+2*ho*s,SILL+(y-SILL)*t),2,1,(s,t)=>[(w-ho+2*ho*s)*OUT,SILL+(y-SILL)*t]);k.surf('plaster',(s,t)=>pol(IN,w-hi+2*hi*s,SILL+(y-SILL)*t),2,1,(s,t)=>[(w-ho+2*ho*s)*IN,SILL+(y-SILL)*t],true);}}
  // plinth: 0.7 m, with a weathered top
  k.ring('limestone',0,0,OUT,OUT+.15,0,.62,a0+.05,a1-.05,120);k.surf('limestone',(s,t)=>pol(OUT+.15-.13*t,a0+.05+(a1-a0-.1)*s,.62+.09*t),30,1,(s,t)=>[s*(a1-a0)*OUT,t*.16]);
  for(const [a,side] of [[a0,1],[a1,-1]])face(k,'sandstone',pol(OUT,a,0),pol(IN,a,0),pol(IN,a,2.75),pol(OUT,a,2.75),.65,2.75,[-side*cos(a),0,side*sin(a)]);}
 // over each doorway the stone goes on, plastered inside
 for(const a of DIRS){k.surf('sandstone',(s,t)=>pol(OUT,a-gA+2*gA*s,2.75+(H-2.8)*t),4,1,(s,t)=>[(a-gA+2*gA*s)*OUT,2.75+(H-2.8)*t]);k.surf('plaster',(s,t)=>pol(IN,a-gA+2*gA*s,2.75+(H-2.8)*t),4,1,(s,t)=>[(a-gA+2*gA*s)*IN,2.75+(H-2.8)*t],true);}
 return wins;}
/** The two windows beside each lobby start higher, clear of its roof. */
const sillOf=a=>DIRS.some(d=>abs(atan2(sin(a-d),cos(a-d)))<.25)?3.62:3;
function windowBay(k,a,i){const F=outside(a),G=inside(a),SILL=sillOf(a),beside=SILL>3,z=.24,gx=.55,ix=.76; // glass stands 0.24 m back from the outer face; the reveal opens inward
 const f=(x,y,d)=>F(x,y,-d),deep=OUT-IN,up=[0,1,0],dn=[0,-1,0];
 for(const s of [-1,1]){const u=F(-s,6,0),v=F(0,6,0),to=sub(u,v);face(k,'limestone',f(s*gx,SILL,0),f(s*gx,SILL,z),f(s*gx,HEAD,z),f(s*gx,HEAD,0),z,6.4,to);face(k,'limestone',f(s*gx,SILL,z),f(s*ix*OUT/IN,SILL,deep),f(s*ix*OUT/IN,HEAD,deep),f(s*gx,HEAD,z),.45,6.4,to);}
 for(const [y,to] of [[SILL,up],[HEAD,dn]]){face(k,'limestone',f(-gx,y,0),f(gx,y,0),f(gx,y,z),f(-gx,y,z),1.1,z,to);face(k,'limestone',f(-gx,y,z),f(gx,y,z),f(ix*OUT/IN,y,deep),f(-ix*OUT/IN,y,deep),1.3,.4,to);}
 const p=f(0,(SILL+HEAD)/2,z),g=[f(-gx,SILL,z),f(gx,SILL,z),f(gx,HEAD,z),f(-gx,HEAD,z)],back=F(0,6.2,-1);face(k,'glass',...g,1.1,6.4,sub(p,back));face(k,'glass',...g,1.1,6.4,sub(back,p));
 // one bronze lattice, eight diamonds high as before, seen from both sides
 const L=(x,y)=>f(x,y,z);const st=(HEAD-SILL)/8;for(let j=0;j<8;j++){const y=SILL+st*j;k.rod('bronze',L(-gx,y),L(gx,y+st),.017,3);k.rod('bronze',L(gx,y),L(-gx,y+st),.017,3);}
 for(const s of [-1,1])k.rod('bronze',L(s*(gx-.02),SILL),L(s*(gx-.02),HEAD),.03,4);for(const y of [SILL+.02,HEAD-.02])k.rod('bronze',L(-gx,y),L(gx,y),.03,4);
 // outside: stepped architrave, sill on two brackets, hood; a carved panel stands under every window
 frame(k,'limestone',F,-gx,gx,SILL,HEAD,.09,-.01,.05,0);for(const s of [-1,1])block(k,'limestone',F,s>0?gx+.09:-gx-.19,s>0?gx+.19:-gx-.09,SILL-.06,HEAD+.16,-.01,.09,0);
 block(k,'limestone',F,-.86,.86,HEAD+.16,HEAD+.24,-.01,.15,0);block(k,'limestone',F,-.93,.93,HEAD+.24,HEAD+.34,-.01,.23,.03);
 block(k,'limestone',F,-.88,.88,SILL-.2,SILL-.06,-.01,.2,.03);if(!beside)for(const s of [-.62,.62])block(k,'limestone',F,s-.08,s+.08,SILL-.44,SILL-.2,-.01,.14,.04);
 if(!beside)carved(k,F,1+i%3,-.52,.52,1.02,2.42,.012,2),frame(k,'limestone',F,-.52,.52,1.02,2.42,.1,-.01,.075,.016);
 // inside: a plain moulded sill
 block(k,'limestone',G,-.86,.86,SILL-.12,SILL,-.01,.09,.015);}

// ---- over each door: the round plate, 2.9 m wide, cut 90 mm deep in the wall face, bound in bronze
function medallion(k,F,y0,r,deep,n=60,m=8){const f=(u,a)=>{if(u>.93)return .55;const g=sin(u*13)*cos(a*6)+.35*cos(u*9);return max(0,1-abs(g)/.55);};
 k.surf('relief',(s,t)=>{const a=TAU*s,u=1-t;return F(r*u*sin(a),y0+r*u*cos(a),.02+deep*f(u,a)*min(1,u*6));},n,m,(s,t)=>{const a=TAU*s,u=(1-t)*.2455;return[.25+u*sin(a),.75+u*cos(a)];},true);
 for(const [q,w,d,m] of [[r,.08,deep+.05,'bronze'],[r+.08,.25,deep+.03,'limestone']]){const P=[[q-.01,-.02],[q+.02,d],[q+w-.02,d],[q+w+.01,-.02]];k.surf(m,(s,t)=>{const [e,g]=P[round(t*3)],a=TAU*s;return F(e*sin(a),y0+e*cos(a),g);},40,3,(s,t)=>[s*TAU*q,t*(w+.2)],false);}}

// ---- lobby: the same two sets of doors in series; stone portal, fielded and studded leaves. Its roof now stops inside the wall
function leafDoors(k,a,z){const T=(x,q,y=0)=>[q*sin(a)+x*cos(a),y,q*cos(a)-x*sin(a)],DH=2.5,wall=2.6,yaw=a;for(const s of [-1,1]){const jw=wall-HALF,p=T(s*(HALF+jw/2),z);k.box('rammed',p[0],1.55,p[2],jw,3.1,.22,yaw);const j=T(s*(HALF+.03),z);k.box('timber',j[0],DH/2,j[2],.1,DH,.28,yaw);
  // the leaf stands open at a right angle: L along the outward axis, e across it
  const L=HALF-.04,Lf=e=>(x,y,d)=>T(s*(HALF-.03)-s*e*(.025+d),z+.12+(s*e>0?x:L-x),y);const yy=yaw+PI/2,c=(q,o=0)=>T(s*(HALF-.03-o),z+.12+q);
  for(const q of [.06,L-.06]){const p=c(q);k.box('timber',p[0],DH/2-.03,p[2],.12,DH-.08,.055,yy);}for(const [y,h] of [[.15,.26],[1.04,.14],[DH-.12,.14]]){const p=c(L/2);k.box('timber',p[0],y,p[2],L-.24,h,.055,yy);}
  {const p=c(L/2);k.box('timber2',p[0],.62,p[2],L-.22,.72,.022,yy);k.box('glass',p[0],(1.11+DH-.19)/2,p[2],L-.22,DH-1.3,.012,yy);}
  for(const e of [-1,1]){const F=Lf(e);block(k,'timber2',F,.2,L-.2,.36,.89,-.014,.012,.03);block(k,'bronze',F,.03,L-.03,.05,.24,0,.006,0);for(const x of [.06,L-.06])for(const y of [1.04,DH-.12])carvedBoss(k,F,x,y,.002,.026);}
  for(let q=1;q<4;q++){const p=c(.12+(L-.24)*q/4);k.box('timber',p[0],1.71,p[2],.024,DH-1.3,.035,yy);}for(const y of [1.52,1.92]){const p=c(L/2);k.box('timber',p[0],y,p[2],L-.24,.024,.035,yy);}
  for(const o of [.055,-.055]){const A=c(L-.1,o);k.rod('bronze',[A[0],.82,A[2]],[A[0],1.4,A[2]],.015,6);for(const y of [.88,1.34]){const B=c(L-.1,0);k.rod('bronze',[A[0],y,A[2]],[B[0],y,B[2]],.011,5);}}
  for(const y of [.3,1.25,2.2]){const p=c(-.01,.0);k.box('bronze',p[0],y,p[2],.04,.13,.04,yy);}}
 const p=T(0,z);k.box('timber',p[0],DH+.05,p[2],HALF*2+.2,.12,.28,yaw);k.box('rammed',p[0],(DH+.1+3.1)/2,p[2],wall*2,3.1-DH-.1,.22,yaw);k.box('bronze',p[0],.036,p[2],HALF*2,.012,.2,yaw);}
function lobby(k,a){const wr=WR-.2,L=3.55,w=5.2,pt=(x,z,y=0)=>[z*sin(a)+x*cos(a),y,z*cos(a)-x*sin(a)],z0=sqrt(wr*wr-(w/2+.4)**2)-.12,z1=R+L,zr=14.52;
 {const p=pt(0,(z0+z1)/2);k.box('paving',p[0],.012,p[2],w,.03,z1-z0,a);}
 for(const s of [-1,1]){const zw=14.3,p=pt(s*(w/2+.2),(zw+z1)/2);k.box('rammed',p[0],1.55,p[2],.4,3.1,z1-zw,a);const n=round((L-1.5)/.42);for(let i=0;i<n;i++){const q=pt(s*(w/2-.035),R+.55+(i+.5)*(L-1.3)/n);k.box('felt',q[0],1.5,q[2],.07,2.2,(L-1.3)/n-.05,a);}for(const y of [.36,2.66]){const q=pt(s*(w/2-.05),R+L/2-.1);k.box('timber',q[0],y,q[2],.1,.08,L-1.2,a);}for(let i=0;i<3;i++){const q=pt(s*(w/2-.04),R+.9+i*(L-2)/2);k.glow(q[0],.2,q[2],.05,.05,.3,a);}}
 {const mid=(zr+z1+.42)/2,len=z1+.42-zr,p=pt(0,mid);k.box('limestone',p[0],3.2,p[2],w+1.1,.2,len,a);const g=pt(0,mid-.05);k.box('soil',g[0],3.34,g[2],w+.7,.1,len-.3,a);for(let i=0;i<9;i++){const q=pt((rnd(i)-.5)*(w-.1),zr+.75+(i+.5)*(len-1.2)/9);tuft(k,q[0],3.38,q[2],.34,i+5);}for(let i=0;i<6;i++){const q=pt((rnd(i+40)-.5)*(w+.2),zr+.7+rnd(i+60)*(len-1.2));shrub(k,q[0],3.36,q[2],.2,.15,i+9);}}
 {const c=pt(0,R+L/2);k.box('timber',c[0],3.06,c[2],w-.3,.06,L-1,a);k.glow(c[0],3.02,c[2],.5,.03,L-1.6,a);for(let i=0;i<5;i++){const q=pt(0,R+.75+i*.5);k.box('timber2',q[0],2.99,q[2],w-.3,.09,.07,a);}}
 leafDoors(k,a,R+.25);leafDoors(k,a,z1-.35);
 // portal, within 0.35 m of the wall that stops you: two stepped piers with a carved panel each, a lintel, a deep cornice and a bronze plate of rings
 const F=flat(a,z1);for(const s of [-1,1]){const x=(p,q)=>s>0?[p,q]:[-q,-p];block(k,'limestone',F,...x(1.5,3.02),0,.34,-.1,.09,.02);block(k,'limestone',F,...x(1.58,2.94),.34,2.74,-.1,.03,.02);block(k,'limestone',F,...x(1.5,1.62),.34,2.74,-.3,.08,.03);
  carved(k,F,2,...x(1.8,2.78),.62,2.42,.036);frame(k,'limestone',F,...x(1.8,2.78),.62,2.42,.07,.02,.08,.014);const e=pt(s*3.0,z1-1.2);k.box('limestone',e[0],.17,e[2],.12,.34,2.2,a);}
 block(k,'limestone',F,-3.02,3.02,2.74,3.1,-.02,.16,.02);block(k,'limestone',F,-3.1,3.1,3.1,3.22,-.02,.4,.03);block(k,'limestone',F,-3.18,3.18,3.22,3.36,-.02,.5,.05);
 for(let i=0;i<15;i++)block(k,'limestone',F,-2.9+i*.4,-2.9+i*.4+.2,2.98,3.1,.15,.27,0);
 {const p=pt(0,z1+1);k.box('tactile',p[0],.03,p[2],w-.3,.02,.6,a);for(let i=0;i<9;i++)for(let j=0;j<3;j++){const q=pt(-(w-.6)/2+(i+.5)*(w-.6)/9,z1+.8+j*.2);k.lathe('limestone',q[0],.035,q[2],[[.04,0],[.004,.013]],5);}}}

// ---- entablature: four strands that pass over and under, cut 60 mm deep, between two rows of beads; blocks under the eave
// where a strand meets each of the other three it goes under, over, under, over ...; all four follow the same rule a quarter turn apart
const WEAVE=[[0,-1],[.25,1],[.75,-1],[1,1],[1.25,-1],[1.75,1],[2,-1]];
function lift(q){q=((q/PI)%2+2)%2;let i=0;while(q>WEAVE[i+1][0])i++;const [a,u]=WEAVE[i],[b,v]=WEAVE[i+1];return u+(v-u)*(.5-.5*cos(PI*(q-a)/(b-a)));}
function strand(k,i,y,h){const n=224,w=.07,r=R+.02,P=[[-1,-.05],[-.7,.03],[.7,.03],[1,-.05]];
 k.surf(i%2?'bronze':'limestone',(s,t)=>{const a=TAU*s,q=16*a+i*PI/2,yy=y+h*.36*sin(q),d=.04+.033*lift(q),g=16*h*.36*cos(q)/r,l=hypot(1,g),[e,o]=P[round(t*3)];return pol(r+d+o,a-e*w*g/l/r,yy+e*w/l);},n,3,(s,t)=>[s*TAU*r,t*.2]);}
function entablature(k){k.ring('limestone',0,0,R-1,R,H,H+.4,0,TAU,120);k.ring('sandstone',0,0,R-.15,R+.02,H-1.1,H,0,TAU,120);k.ring('limestone',0,0,WR-.5,WR+.5,H-.4,H,0,TAU,120);
 for(let i=0;i<4;i++)strand(k,i,H-.56,.95);for(const y of [H-1.08,H-.12])k.ring('limestone',0,0,R-.02,R+.09,y-.05,y+.05,0,TAU,96);
 for(let i=0;i<96;i++)block(k,'limestone',outside(TAU*(i+.5)/96,R),-.15,.15,H-.02,H+.12,-.02,.27,0);}

// ---- inside
function hall(k,wins){const n=36;
 for(let i=0;i<32;i++){const a=TAU*(i+.5)/32,F=inside(a);if(DIRS.some(d=>abs(atan2(sin(a-d),cos(a-d)))<.12))block(k,'limestone',F,-.26,.26,0,.5,-.01,.2,.02);else block(k,'limestone',F,-.3,.3,0,.5,-.01,.2,.02);
  block(k,'limestone',F,-.24,.24,.5,H-1.62,-.01,.09,.02);for(const x of [-.12,.12])block(k,'limestone',F,x-.07,x+.07,2.9,H-1.95,.08,.12,0);block(k,'limestone',F,-.29,.29,H-1.62,H-1.5,-.01,.16,.03);block(k,'limestone',F,-.33,.33,H-1.5,H-1.1,-.01,.12,.03);carvedBoss(k,F,0,H-1.3,.12,.11);}
 for(const [a0,a1] of arcs(DIRS.map(a=>[a,.115])))for(const [y0,y1,d] of [[2.5,2.62,.07],[2.62,2.7,.11]])k.ring('limestone',0,0,IN-d,IN+.02,y0,y1,a0,a1,96);
 // between the pilasters, timber to 2.5 m: boards behind upright battens of three depths, so the hall does not echo flatly
 for(let i=0;i<32;i++){const a=TAU*i/32;if(DIRS.some(d=>abs(atan2(sin(a-d),cos(a-d)))<.12))continue;const F=inside(a),near=DIRS.map(d=>atan2(sin(a-d),cos(a-d))).find(q=>abs(q)<.25),x0=near>0?-.98:-1.1,x1=near<0?.98:1.1;block(k,'limestone',F,x0,x1,0,.3,-.01,.1,.02);block(k,'timber2',F,x0,x1,.3,2.5,-.01,.03,0);for(let j=0;j<7;j++){const x=x0+.1+(x1-x0-.2)*j/6,d=.05+.025*[0,1,4,2,2,4,1][(j+i)%7]*.6;block(k,'timber',F,x-.045,x+.045,.34,2.46,.02,d,0);}}
 // over each doorway inside, the same plate, 2.4 m wide
 for(const a of DIRS)medallion(k,inside(a),6.2,1.2,.05,36,4);
 // light timber net across the vault, between the ribs: two families of curves on the roof's own profile
 const oc=4.2,R0=R+.55,pf=t=>[R0-(R0-oc-.12)*t,H+.32+5.6*sin(t*PI/2*.92)/sin(PI/2*.92)];for(let i=0;i<n;i++)for(const s of [-1,1])k.tube('timber2',Array.from({length:7},(_,j)=>{const t=.09+.89*j/6,[q,y]=pf(t);return pol(q-.13,TAU*(i+.5)/n+s*t*TAU*3/n,y-.27);}),.036,3);
 for(let i=0;i<n;i++){const a=TAU*(i+.5)/n,F=inside(a,IN);k.tube('timber',[F(0,H-1.05,.1),F(0,H-.55,.2),F(0,H-.3,.6)],t=>.085-.02*t,5);}
 for(let i=0;i<16;i++){const a=TAU*(i+.5)/16,p=pol(8,a);k.lantern(p[0],5.4+.35*(i%2),p[2],H+2.6);}for(let i=0;i<40;i++){const a=TAU*(i+.5)/40,p=pol(WR-.6,a);k.glow(p[0],H-.95,p[2],1.7,.05,.08,a);}k.ring('timber',0,0,WR-.8,WR-.36,H-1.1,H-1,0,TAU,120);
 star(k);}
/** The floor of the first design (L71-01): an eight-pointed star bound in bronze, inside the inner bronze ring. Each point is cut in two stones, so it reads as folded. */
function star(k){const y=.036,r1=R*.34-.09,r0=1.15,tri=(m,a,b,c)=>face(k,m,a,b,c,c,hypot(...sub(b,a)),hypot(...sub(c,a)),[0,1,0]),at=(r,a,h=y)=>pol(r,a,h);
 const N=48;for(let i=0;i<N;i++)face(k,'dark',at(.62,TAU*i/N,.033),at(r1,TAU*i/N,.033),at(r1,TAU*(i+1)/N,.033),at(.62,TAU*(i+1)/N,.033),4,.6,[0,1,0]);
 for(const [turn,ri,ro] of [[PI/8,r0,r1*.74],[0,r0,r1-.06]])for(let i=0;i<8;i++){const a=turn+TAU*i/8,h=y+(turn?0:.0015),q=[at(ri*.5,a,h),at(ri*1.35,a-PI/8*(turn?.9:.86),h),at(ro,a,h),at(ri*1.35,a+PI/8*(turn?.9:.86),h)];tri(turn?'tactile':'limestone',q[0],q[1],q[2]);tri(turn?'rammed2':'paving',q[0],q[2],q[3]);
  for(const e of [1,3])k.rod('bronze',[q[e][0],.034,q[e][2]],[q[2][0],.034,q[2][2]],.012,4);}
 k.disk2('limestone',0,y+.003,0,.72,40);for(const q of [.72,.5,.3])k.ring('bronze',0,0,q-.03,q,.02,y+.006,0,TAU,40);k.disk2('bronze',0,y+.007,0,.12,20);
 // border: sixty-four triangles, dark on pale, between two bronze lines
 const a0=R*.34+.02,a1=R*.34+.5;for(let i=0;i<64;i++)tri('dark',at(a0,TAU*i/64,.034),at(a1,TAU*(i+.5)/64,.034),at(a0,TAU*(i+1)/64,.034));k.ring('bronze',0,0,a1,a1+.05,.02,.038,0,TAU,72);}

/** The temple. far: the published far copy, untouched. */
export function temple(far){const base=grand(true);if(far)return base;const was=grand(false),k=new Craft(false,false),w=was.w,c=w/2;ground(k,w,w);floorInlay(k,R,'grand');const gA=Math.asin((HALF+.12)/WR);
 const wins=walls(k,gA);wins.forEach((a,i)=>windowBay(k,a,i));
 for(let i=0;i<32;i++){const a=TAU*(i+.5)/32;if(DIRS.some(d=>abs(atan2(sin(a-d),cos(a-d)))*R<3))continue;const [x,,z]=pol(R-.5,a);column(k,x,z,a,.42,H-1.1,H);}
 entablature(k);const top=roof(k,R,H,5.6,{oculus:4.2,ribs:36,cap:false});lanternTower(k);
 for(const a of DIRS){lobby(k,a);medallion(k,outside(a),6.3,1.45,.09);}
 for(const sx of [-1,1])for(const sz of [-1,1]){planter(k,sx*(c-1.4),sz*(c-6.5),2,6,.6,sx+3*sz+5);planter(k,sx*(c-6.5),sz*(c-1.4),6,2,.6,sx+3*sz+9);tree(k,sx*(c-2.6),sz*(c-2.6),6.2,sx*2+sz+8);tree(k,sx*(c-7.6),sz*(c-3.6),4.8,sx+sz*3+17);k.bench(sx*4.4,sz*(c-.7),sz>0?PI:0,2.2);}
 hall(k,wins);
 // seats, gong, bowls and cushions: Mark's places and sizes, unchanged
 for(let t=0;t<2;t++)for(const d of DIRS)k.ring('timber',0,0,10.4+t,11.4+t,.03,.43+t*.4,d+.36,d+PI/2-.36,120);for(const d of DIRS){const m=d+PI/4,p=pol(9.2,m);k.bench(p[0],p[2],m+PI,2.6);for(const s of [-1,1]){const q=pol(9.2,m+s*.24);for(const g of [-.45,.45])k.box('bronze',q[0]+g*cos(m),.037,q[2]-g*sin(m),.035,.01,1.3,m);}}
 k.gong(4.6,-4.6,-PI/4,1.05,2.9);for(let i=0;i<5;i++){const b=(i-2)*.8;k.bowl(3.6+b*cos(PI/4)*.9,-3.6+b*sin(PI/4)*.9,.24+.05*abs(i-2),.03,.3);}for(let i=0;i<20;i++){const a=TAU*(i+.5)/20;if(abs(sin(2*a))<.5)continue;const p=pol(7,a);k.cushion(p[0],p[2]);}
 k.solid=was.k.solid;k.lights=was.k.lights;return{k,w,d:was.d,top:was.top,name:was.name};}
/** The lantern above the roof, as in grand(). */
function lanternTower(k){const y0=H+.32+5.6;k.lathe('limestone',0,y0,0,[[4.7,0],[4.7,.3],[4.45,.35],[4.4,.5]],64);for(let i=0;i<16;i++){const a=TAU*(i+.5)/16,[x,,z]=pol(4.05,a);k.lathe('sandstone',x,y0+.3,z,[[.2,0],[.2,.12],[.14,.2],[.13,1.75],[.2,1.9],[.24,2]],8);const q=pol(3.95,a+TAU/32);k.box('glass',q[0],y0+1.3,q[2],1.3,1.7,.015,a+TAU/32);}
 k.ring('limestone',0,0,3.6,4.5,y0+2.3,y0+2.55,0,TAU,64);const pf=[[4.95,2.55],[4.9,2.65],[3.7,3.2],[3.6,3.32],[2.5,3.9],[2.4,4.02],[1.35,4.7],[1.25,4.82],[.5,5.5],[.3,5.75]];k.lathe('limestone',0,y0,0,pf,56);k.lathe('plaster',0,y0,0,pf.map(([a,b])=>[a-.12,b-.1]),40,{flip:true});k.lathe('bronze',0,y0+5.7,0,[[.32,0],[.36,.08],[.12,.2],[.1,.32],[.17,.42],[.02,.75]],20);}
