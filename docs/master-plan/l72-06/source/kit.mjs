// L72-06 building kit: curved, textured, merged-by-material geometry. Metres, Y up, +Z south. Deterministic, no dependencies.
export const {PI,sin,cos,sqrt,hypot,abs,min,max,round,ceil,floor,atan2}=Math, TAU=2*PI;
const r0f=p=>p[0][0]>.35;
const rnd=s=>{const x=sin(s*127.1+311.7)*43758.5453;return x-floor(x);};export {rnd};
export class Kit{
 constructor(far=false){this.far=far;this.m=new Map();this.solid=[];this.lights=0;}
 seg(n){return this.far?max(6,round(n/4)):n;}
 g(mat){if(!this.m.has(mat))this.m.set(mat,{p:[],n:[],u:[],i:[]});return this.m.get(mat);}
 /** grid surface: f(s,t)->[x,y,z], uv(s,t)->[u,v] in metres; ns x nt quads; flip reverses the outside. */
 surf(mat,f,ns,nt,uv,flip=false,smooth=true){const G=this.g(mat),P=[];for(let j=0;j<=nt;j++)for(let i=0;i<=ns;i++)P.push(f(i/ns,j/nt));
  const w=ns+1,N=P.map(()=>[0,0,0]);const tri=[];for(let j=0;j<nt;j++)for(let i=0;i<ns;i++){const a=j*w+i,b=a+1,c=a+w+1,d=a+w;tri.push(flip?[a,c,b]:[a,b,c],flip?[a,d,c]:[a,c,d]);}
  const fn=([a,b,c])=>{const A=P[a],B=P[b],C=P[c],x=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],y=[C[0]-A[0],C[1]-A[1],C[2]-A[2]];return[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];};
  const good=tri.filter(t=>hypot(...fn(t))>1e-9);for(const t of good){const q=fn(t);for(const k of t)for(let e=0;e<3;e++)N[k][e]+=q[e];}
  // join normals over a closed seam
  const sm=(a,b)=>{if(hypot(P[a][0]-P[b][0],P[a][1]-P[b][1],P[a][2]-P[b][2])<1e-6){const q=[0,1,2].map(e=>N[a][e]+N[b][e]);N[a]=q;N[b]=q.slice();}};for(let j=0;j<=nt;j++)sm(j*w,j*w+ns);for(let i=0;i<=ns;i++)sm(i,nt*w+i);
  const o=G.p.length/3;P.forEach((p,k)=>{G.p.push(...p);const l=hypot(...N[k])||1;G.n.push(N[k][0]/l,N[k][1]/l,N[k][2]/l);const [a,b]=uv?uv((k%w)/ns,floor(k/w)/nt):[p[0]+p[2],p[1]];G.u.push(a,b);});for(const t of good)G.i.push(t[0]+o,t[1]+o,t[2]+o);}
 quad(mat,a,b,c,d,W,H){this.surf(mat,(s,t)=>[0,1,2].map(e=>(a[e]*(1-s)+b[e]*s)*(1-t)+(d[e]*(1-s)+c[e]*s)*t),1,1,H>W&&/^timber/.test(mat)?(s,t)=>[t*H,s*W]:(s,t)=>[s*W,t*H]);}
 /** box centre, size, yaw; faces: skip bottom by default */
 box(mat,x,y,z,w,h,d,yaw=0,solid=false,pitch=0){if(this.far&&max(w,h,d)<.8)return;const C=cos(yaw),S=sin(yaw),cp=cos(pitch),sp=sin(pitch),P=(a,b,c)=>{const y1=b*h/2*cp-c*d/2*sp,z1=b*h/2*sp+c*d/2*cp,x1=a*w/2;return[x+x1*C+z1*S,y+y1,z-x1*S+z1*C];};
  const F=[[[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],w,h],[[1,-1,-1],[-1,-1,-1],[-1,1,-1],[1,1,-1],w,h],[[1,-1,1],[1,-1,-1],[1,1,-1],[1,1,1],d,h],[[-1,-1,-1],[-1,-1,1],[-1,1,1],[-1,1,-1],d,h],[[-1,1,1],[1,1,1],[1,1,-1],[-1,1,-1],w,d]];if(y-h/2>.12)F.push([[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],w,d]);
  for(const [a,b,c,e,U,V] of F)this.quad(mat,P(...a),P(...b),P(...c),P(...e),U,V);if(solid)this.solid.push({x,z,w,d,yaw,min:y-h/2,max:y+h/2});}
 /** turned profile [[r,y]..] listed bottom to top outside; flutes shape the radius */
 lathe(mat,x,y,z,prof,n=32,o={}){n=this.seg(n);const {flutes=0,depth=0,a0=0,a1=TAU,flat=false,flip=false}=o;if(flutes&&!this.far)n=flutes*(r0f(prof)?3:4);let L=[0];for(let i=1;i<prof.length;i++)L.push(L[i-1]+hypot(prof[i][0]-prof[i-1][0],prof[i][1]-prof[i-1][1]));const rm=max(...prof.map(p=>p[0]));
  const seg=(k0,k1)=>this.surf(mat,(s,t)=>{const k=min(k1-k0,round(t*(k1-k0)))+k0,[r,yy,f=1]=prof[k],a=a0+(a1-a0)*s,R=r-(flutes&&f&&!this.far?depth*(.5-.5*cos(a*flutes)):0);return[x+R*sin(a),y+yy,z+R*cos(a)];},n,k1-k0,(s,t)=>[s*(a1-a0)*rm,L[min(k1,round(t*(k1-k0))+k0)]],flip);
  if(flat)for(let i=1;i<prof.length;i++)seg(i-1,i);else seg(0,prof.length-1);}
 /** ring or curved wall between radii, angles measured from +Z toward +X */
 ring(mat,x,z,r0,r1,y0,y1,a0=0,a1=TAU,n=64,o={}){const closed=a1-a0>TAU-1e-6;n=max(this.far?3:2,ceil((a1-a0)/TAU*this.seg(n)));const pt=(r,a,y)=>[x+r*sin(a),y,z+r*cos(a)],A=s=>a0+(a1-a0)*s,arc=(a1-a0);
  this.surf(mat,(s,t)=>pt(r1,A(s),y0+(y1-y0)*t),n,1,(s,t)=>[s*arc*r1,t*(y1-y0)]);if(r0>.001)this.surf(o.inner||mat,(s,t)=>pt(r0,A(s),y0+(y1-y0)*t),n,1,(s,t)=>[s*arc*r0,t*(y1-y0)],true);
  this.surf(mat,(s,t)=>pt(r1+(r0-r1)*t,A(s),y1),n,1,(s,t)=>[s*arc*(r0+r1)/2,t*(r1-r0)]);if(y0>.12)this.surf(mat,(s,t)=>pt(r0+(r1-r0)*t,A(s),y0),n,1,(s,t)=>[s*arc*(r0+r1)/2,t*(r1-r0)]);
  if(!closed)for(const [a,f] of [[a0,true],[a1,false]])this.surf(mat,(s,t)=>pt(r0+(r1-r0)*s,a,y0+(y1-y0)*t),1,1,(s,t)=>[s*(r1-r0),t*(y1-y0)],!f);
  if(o.solid){const k=ceil(arc*r1/1.2);for(let i=0;i<k;i++){const a=a0+arc*(i+.5)/k;this.solid.push({x:x+(r0+r1)/2*sin(a),z:z+(r0+r1)/2*cos(a),w:arc*r1/k+.03,d:r1-r0,yaw:a,min:y0,max:y1});}}}
 disc(mat,x,y,z,r,n=48,uvS=1){n=this.seg(n);this.surf(mat,(s,t)=>[x+r*t*sin(TAU*s),y,z+r*t*cos(TAU*s)],n,1,(s,t)=>[r*t*sin(TAU*s)*uvS,r*t*cos(TAU*s)*uvS],true);}
 disk2(mat,x,y,z,r,n=48){n=this.seg(n);this.surf(mat,(s,t)=>[x+r*t*sin(TAU*s),y,z+r*t*cos(TAU*s)],n,1,(s,t)=>[r*t*sin(TAU*s),r*t*cos(TAU*s)],true);}
 /** round tube along points */
 tube(mat,pts,r,k=6,closed=false,force=false){if(this.far&&!force)return;const n=pts.length,m=closed?n:n-1;if(this.far)k=4;const T=i=>{const a=pts[closed?(i-1+n)%n:max(0,i-1)],b=pts[closed?(i+1)%n:min(n-1,i+1)],l=hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2])||1;return[(b[0]-a[0])/l,(b[1]-a[1])/l,(b[2]-a[2])/l];};let L=[0];for(let i=1;i<=m;i++){const a=pts[i-1],b=pts[i%n];L.push(L[i-1]+hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]));}
  let U=null;const fr=[];for(let i=0;i<n;i++){const t=T(i);let u=U||(abs(t[1])<.9?[0,1,0]:[1,0,0]);const d=u[0]*t[0]+u[1]*t[1]+u[2]*t[2];u=[u[0]-d*t[0],u[1]-d*t[1],u[2]-d*t[2]];const l=hypot(...u)||1;u=u.map(q=>q/l);U=u;fr.push([u,[t[1]*u[2]-t[2]*u[1],t[2]*u[0]-t[0]*u[2],t[0]*u[1]-t[1]*u[0]]]);}
  const R=typeof r==='function'?r:()=>r;this.surf(mat,(s,t)=>{const i=round(t*m),q=i%n,[u,v]=fr[q],a=TAU*s,p=pts[q],rr=R(i/m);return[0,1,2].map(e=>p[e]+rr*(cos(a)*u[e]+sin(a)*v[e]));},k,m,/^(timber|bark)/.test(mat)?(s,t)=>[L[round(t*m)],s*TAU*R(0)]:(s,t)=>[s*TAU*R(0),L[round(t*m)]]);}
 rod(mat,a,b,r,k=6,force=false){this.tube(mat,[a,b],r,k,false,force);}
 blob(mat,x,y,z,rx,ry,rz,seed=1,n=9){if(this.far)n=5;this.surf(mat,(s,t)=>{const a=TAU*s,b=PI*(1-t),k=1+.16*sin(3*a+seed*2.1)*sin(b)+.12*sin(5*a+seed)*sin(2*b)+.1*sin(4*b+seed*1.7);return[x+rx*k*sin(b)*sin(a),y+ry*k*cos(b),z+rz*k*sin(b)*cos(a)];},n+3,n-2,(s,t)=>[s*TAU*rx,t*PI*ry]);}
 glow(x,y,z,w,h,d,yaw=0){this.lights++;this.box('glow',x,y,z,w,h,d,yaw);}
 // ---- craft pieces (original L72-06 designs, plain geometry)
 column(x,z,r,h,o={}){const b=o.base??1.45,mat=o.mat||'sandstone';if(this.far){this.lathe(mat,x,0,z,[[r*1.3,0],[r,.4],[r*.9,h-.4],[r*1.5,h]],6);return;}
  this.lathe('limestone',x,0,z,[[r*b*1.12,0],[r*b*1.12,.14],[r*b*1.05,.17],[r*b*1.12,.24],[r*b*1.08,.3],[r*1.15,.36],[r*1.2,.42],[r*1.04,.47]],20,{});
  this.lathe(mat,x,0,z,[[r,.46,0],[r,.6,0],[r,.66],[r*.97,h*.5],[r*.88,h-.72],[r*.88,h-.66,0]],24,{flutes:12,depth:r*.13});
  this.lathe('bronze',x,0,z,[[r*.92,h-.66],[r*1.02,h-.63],[r*1.02,h-.58],[r*.92,h-.55]],20);
  this.lathe('limestone',x,0,z,[[r*.9,h-.55],[r*.98,h-.42],[r*1.25,h-.28],[r*1.55,h-.19],[r*1.6,h-.14],[r*1.5,h-.12]],20);this.box('limestone',x,h-.06,z,r*3.3,.12,r*3.3,o.yaw||0);this.solid.push({x,z,w:r*2.4,d:r*2.4,yaw:0,min:0,max:h});}
 bench(x,z,yaw,L=2,y=0){const u=[cos(yaw),-sin(yaw)],n=[sin(yaw),cos(yaw)];if(this.far){this.box('timber',x,y+.25,z,L,.5,.5,yaw);return;}for(let k=0;k<4;k++)this.box('timber',x+n[0]*(-.17+k*.115),y+.44,z+n[1]*(-.17+k*.115),L,.035,.1,yaw);for(let k=0;k<3;k++)this.box('timber',x-n[0]*(.235+k*.025),y+.6+k*.125,z-n[1]*(.235+k*.025),L,.1,.03,yaw);
  for(const s of [-1,1]){const cx=x+u[0]*s*(L/2-.12),cz=z+u[1]*s*(L/2-.12),P=(d,h)=>[cx+n[0]*d,y+h,cz+n[1]*d];this.tube('bronze',[P(.2,0),P(.21,.3),P(.2,.64),P(.1,.67),P(-.18,.66),P(-.24,.6)],.022,6);this.tube('bronze',[P(-.2,0),P(-.2,.42),P(-.31,.95)],.022,6);this.rod('bronze',P(-.2,.4),P(.21,.4),.02);}this.solid.push({x,z,w:L,d:.5,yaw,min:y,max:y+.9});}
 cushion(x,z,r=.36){if(this.far)return;this.lathe('wool',x,0,z,[[r*.8,.02],[r,.06],[r*1.03,.12],[r*.95,.18],[r*.6,.215],[.01,.2]],18);}
 bowl(x,z,r,y=0,stand=.0){if(this.far)return;if(stand)this.lathe('timber',x,y,z,[[r*.7,0],[r*.62,.05],[r*.35,.1],[r*.35,stand-.06],[r*.7,stand]],16);this.lathe('bronze',x,y+stand,z,[[r*.45,0],[r*.8,r*.25],[r,r*.6],[r*1.02,r*.85],[r*.96,r*.85],[r*.9,r*.6],[r*.7,r*.28],[.01,r*.12]],22);}
 gong(x,z,yaw,R,H){const u=[cos(yaw),-sin(yaw)],n=[sin(yaw),cos(yaw)],W=R*1.35,P=(a,h,d=0)=>[x+u[0]*a+n[0]*d,h,z+u[1]*a+n[1]*d];if(this.far){this.box('bronze',x,H-R-.3,z,R*2,R*2,.1,yaw);return;}for(const s of [-1,1]){this.rod('timber',P(s*W,0),P(s*W,H),.065,8);this.rod('timber',P(s*W,.06,-.45),P(s*W,.06,.45),.06,8);this.rod('timber',P(s*W,.08,.4),P(s*W,.6),.035);this.rod('timber',P(s*W,.08,-.4),P(s*W,.6),.035);}this.tube('timber',[P(-W-.25,H-.02),P(-W*.5,H+.07),P(0,H+.1),P(W*.5,H+.07),P(W+.25,H-.02)],.07,8);
  const cy=H-R-.22,f=(rr,d)=>(s)=>{const a=TAU*s;return P(rr*cos(a),cy+rr*sin(a),d);};const pr=[[.01,.075],[R*.2,.07],[R*.27,.035],[R*.8,.02],[R*.9,.035],[R,.015],[R,-.05],[R*.88,-.03],[.01,-.02]];this.surf('bronze',(s,t)=>{const [rr,d]=pr[round(t*8)];return f(rr,d)(s);},36,8,(s,t)=>[s*3,t],true);for(const s of [-.45,.45])this.rod('wool',P(s*R,cy+R*.88),P(s*R,H+.06),.012);this.solid.push({x,z,w:W*2,d:.3,yaw,min:0,max:H});}
 planter(x,z,w,d,h=.6,seed=1,yaw=0){this.box('sandstone',x,h/2,z,w,h,d,yaw,true);if(!this.far){this.box('limestone',x,h+.03,z,w+.08,.06,d+.08,yaw);}this.box('soil',x,h+.065,z,w-.2,.03,d-.2,yaw);const nx=max(1,round(w/.55)),nz=max(1,round(d/.55));if(this.far){this.box('leaf',x,h+.25,z,w-.3,.4,d-.3,yaw);return;}for(let i=0;i<nx;i++)for(let j=0;j<nz;j++){const s=seed*31+i*7+j*13,a=((i+.5)/nx-.5)*(w-.35),e=((j+.5)/nz-.5)*(d-.35),X=x+a*cos(yaw)+e*sin(yaw),Z=z-a*sin(yaw)+e*cos(yaw),k=floor(rnd(s)*4);if(k===3)this.tuft(X,h+.07,Z,.34+.12*rnd(s+1),s);else this.blob(['leaf','sage','leaf'][k],X,h+.24,Z,.23+.07*rnd(s+2),.2+.08*rnd(s+3),.23+.07*rnd(s+4),s,7);}}
 tuft(x,y,z,h,s){if(this.far)return;for(let k=0;k<9;k++){const a=k*2.4+s,l=.35+.4*rnd(s+k),X=h*l*sin(a)*.8,Z=h*l*cos(a)*.8;this.tube(k%3?'sage':'leaf',[[x,y,z],[x+X*.4,y+h*.6,z+Z*.4],[x+X,y+h*(.85+.3*rnd(k+s)),z+Z]],t=>.014*(1-t*.8),3);if(k%2)this.blob('lavender',x+X,y+h*(.88+.3*rnd(k+s)),z+Z,.03,.07,.03,k,5);}}
 tree(x,z,h=5,seed=1){const L=(a,b,e)=>[x+a*h,b*h,z+e*h];if(this.far){this.lathe('bark',x,0,z,[[.16,0],[.1,h*.5]],5);this.blob('leaf',x,h*.76,z,h*.36,h*.28,h*.36,seed);return;}const lean=.05*(rnd(seed)-.5);this.tube('bark',[[x,0,z],[x+lean*h,h*.18,z],[x+lean*h*1.4,h*.36,z+.02*h],[x+lean*h,h*.6,z]],t=>.17*(1-t*.7)*h/5,9);
  for(let k=0;k<6;k++){const a=k*TAU/6+seed,r=.2+.1*rnd(seed+k),y=.62+.16*rnd(seed*3+k);this.tube('bark',[L(lean,.3+.04*k,0),L(r*.5*sin(a),y-.12,r*.5*cos(a)),L(r*sin(a),y,r*cos(a))],t=>.06*(1-t*.75)*h/5,5);this.blob(k%2?'leaf':'leaf2',...L(r*sin(a),y+.06,r*cos(a)),h*(.17+.04*rnd(k+seed)),h*.13,h*(.17+.04*rnd(k*2+seed)),seed+k,9);}this.blob('leaf',...L(lean,.85,0),h*.21,h*.16,h*.21,seed+9,10);this.solid.push({x,z,w:.35,d:.35,yaw:0,min:0,max:h*.5});}
 lantern(x,y,z,top){if(this.far)return;this.rod('bronze',[x,y+.3,z],[x,top,z],.012,4);this.lathe('glow',x,y,z,[[.12,-.24],[.16,-.2],[.16,.2],[.12,.24]],14);this.lights++;for(const q of [-.24,.24])this.lathe('bronze',x,y+q,z,[[.02,-.03],[.19,-.02],[.19,.03],[.03,.07]],16);for(let k=0;k<6;k++){const a=k*PI/3;this.rod('bronze',[x+.18*sin(a),y-.24,z+.18*cos(a)],[x+.18*sin(a),y+.24,z+.18*cos(a)],.009,4);}}
}
