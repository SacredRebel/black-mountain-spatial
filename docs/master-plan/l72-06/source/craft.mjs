// L83-02: carved columns and countable leaves for the L72-06 kit. Craft is the same kit with four pieces made finer; each still leaves exactly
// the wall the old piece left, in the same order, so nobody walks differently. Metres, Y up. Near models only: the far copies use the plain Kit.
import {Kit,PI,TAU,sin,cos,sqrt,hypot,abs,min,max,round,floor,rnd} from './kit.mjs';
export const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];

// A frame F(x,y,d) stands on a wall: x to the right as you face it, y up, d out of the wall.
/** A four-sided face turned to look along `to`. */
export function face(k,mat,a,b,c,d,w,h,to){const n=cross(sub(b,a),sub(d,a));if(dot(n,to)<0)k.quad(mat,b,a,d,c,w,h);else k.quad(mat,a,b,c,d,w,h);}
/** A dressed block on a frame: front, four chamfers, four sides. */
export function block(k,mat,F,x0,x1,y0,y1,d0,d1,c=.012){const w=x1-x0,h=y1-y0,q=(x,y,d)=>F(x,y,d),e=d1-c;
 k.quad(mat,q(x0+c,y0+c,d1),q(x1-c,y0+c,d1),q(x1-c,y1-c,d1),q(x0+c,y1-c,d1),w,h);
 if(c){k.quad(mat,q(x0,y0,e),q(x1,y0,e),q(x1-c,y0+c,d1),q(x0+c,y0+c,d1),w,c);k.quad(mat,q(x1,y0,e),q(x1,y1,e),q(x1-c,y1-c,d1),q(x1-c,y0+c,d1),h,c);k.quad(mat,q(x1,y1,e),q(x0,y1,e),q(x0+c,y1-c,d1),q(x1-c,y1-c,d1),w,c);k.quad(mat,q(x0,y1,e),q(x0,y0,e),q(x0+c,y0+c,d1),q(x0+c,y1-c,d1),h,c);}
 const s=e-d0;k.quad(mat,q(x1,y0,e),q(x1,y0,d0),q(x1,y1,d0),q(x1,y1,e),s,h);k.quad(mat,q(x0,y0,d0),q(x0,y0,e),q(x0,y1,e),q(x0,y1,d0),s,h);k.quad(mat,q(x0,y1,e),q(x1,y1,e),q(x1,y1,d0),q(x0,y1,d0),w,s);if(y0>.12)k.quad(mat,q(x0,y0,d0),q(x1,y0,d0),q(x1,y0,e),q(x0,y0,e),w,s);}
// ---- carved column: plinth 1.2 m wide, shaft 0.84 m at the foot and 0.74 m at the neck; the capital stands just under the frieze, where it is seen
/** Turned stone whose radius also changes round it: rows are [radius, height, carve(angle) in metres]. */
function turned(k,mat,x,z,rows,n,rm){let L=[0];for(let i=1;i<rows.length;i++)L.push(L[i-1]+hypot(rows[i][0]-rows[i-1][0],rows[i][1]-rows[i-1][1]));const at=t=>round(t*(rows.length-1));
 k.surf(mat,(s,t)=>{const [r,y,f]=rows[at(t)],a=TAU*s,q=r+(f?f(a):0);return[x+q*sin(a),y,z+q*cos(a)];},n,rows.length-1,(s,t)=>[s*TAU*rm,L[at(t)]]);}
/** A ring of pointed leaves on a turned stone. rows: [height, radius at the rib, half width as a share of the leaf's place]; the edge lies `low` behind the rib. */
function leafRing(k,x,z,n,turn,rows,low){const m=rows.length-1;for(let i=0;i<n;i++){const a=turn+TAU*i/n,h=PI/n;k.surf('limestone',(s,t)=>{const c=round(s*4)-2,[y,r,w]=rows[round(t*m)],e=max(-1,min(1,c)),b=a+e*w*h,q=r-(abs(c)>1?low+.05:c?low:0);return[x+q*sin(b),y,z+q*cos(b)];},4,m,(s,t)=>[s*.3,t*.8]);}}
/** r: shaft radius at the foot; T: where the square top ends; H: the beam it carries. Details keep their size to the shaft. */
export function column(k,x,z,yaw,r,T,H=T){const q=r/.42,n=r>.3?16:12;
 k.box('limestone',x,.07,z,2.86*r,.14,2.86*r,yaw);const Y=y=>.14+(y-.14)*q;
 turned(k,'limestone',x,z,[[.6,.14],[.615,.21],[.57,.29],[.49,.33],[.535,.42],[.53,.47],[.45,.5]].map(([a,b])=>[a*q,Y(b)]),r>.3?18:14,.58*q);
 // sixteen flutes (twelve on small shafts), an eighth of the radius deep with flat fillets between; they rise out of the foot and die away below the neck
 const flute=d=>a=>{const u=((a*n/TAU)%1+1)%1,b=abs(u-.5)*2;return b>.8?0:-d*q*sqrt(1-(b/.8)**2);};
 turned(k,'limestone',x,z,[[r,Y(.5)],[r,Y(.62),flute(.05)],[r*.985,T*.42,flute(.05)],[r*.89,T-1.3*q,flute(.042)],[r*.885,T-1.16*q]],n*4,r);
 leafRing(k,x,z,8,yaw,[[.5,.46,.94],[.95,.475,.86],[1.35,.47,.55],[1.62,.455,.04]].map(([y,a,w])=>[Y(y),a*q,w]),.03*q);
 k.lathe('bronze',x,0,z,[[.38*q,T-1.17*q],[.412*q,T-1.12*q],[.38*q,T-1.07*q]],r>.3?16:12);
 // capital: a plain bell with two rows of eight leaves that turn out under the square top
 turned(k,'limestone',x,z,[[.375,1.07],[.385,.75],[.43,.42],[.55,.2]].map(([a,b])=>[a*q,T-b*q]),r>.3?16:12,.45*q);
 const up=l=>l.map(([y,a,w])=>[T-y*q,a*q,w]);leafRing(k,x,z,8,yaw,up([[1.06,.42,.94],[.76,.475,.82],[.58,.545,.05]]),.03*q);leafRing(k,x,z,8,yaw+PI/8,up([[.76,.44,.9],[.5,.51,.92],[.3,.62,.7],[.2,.7,.06]]),.035*q);
 k.box('limestone',x,T-.17*q,z,2.86*r,.06*q,2.86*r,yaw);k.box('limestone',x,T-.07*q,z,3.3*r,.14*q,3.3*r,yaw);if(H>T)k.box('limestone',x,(T+H)/2,z,1.9*r,H-T,1.9*r,yaw);}
// ---- planting: leaves you can count, in place of rounded lumps. Leaves are lit by the shape of the whole plant, so a crown shades softly
function leaves(k,mat,c,e,n,size,seed,up=0){const G=k.g(mat);for(let i=0;i<n;i++){const v=1-2*(i+.5)/n,a=i*2.39996+seed,s=sqrt(1-v*v),d=[s*sin(a),v,s*cos(a)];if(d[1]<-.45)continue;const q=.78+.3*rnd(seed*17+i),p=[c[0]+e[0]*q*d[0],c[1]+e[1]*q*d[1],c[2]+e[2]*q*d[2]];
  const t=[d[0]+.9*(rnd(i+seed)-.5),d[1]*.6-.25+up+.8*(rnd(i*3+seed)-.5),d[2]+.9*(rnd(i*5+seed)-.5)],l=hypot(...t),T=t.map(x=>x/l),b0=cross(T,[d[0]+.3,d[1]+.5,d[2]-.2]),bl=hypot(...b0)||1,B=b0.map(x=>x/bl),z=size*(.75+.5*rnd(i+seed*7)),o=G.p.length/3,m=hypot(d[0],d[1]+.35,d[2]);
  for(const [x,y] of [[-.5,0],[0,-.27],[.62,0],[0,.27]]){G.p.push(p[0]+z*(x*T[0]+y*B[0]),p[1]+z*(x*T[1]+y*B[1]),p[2]+z*(x*T[2]+y*B[2]));G.n.push(d[0]/m,(d[1]+.35)/m,d[2]/m);G.u.push(x,y);}
  G.i.push(o,o+1,o+2,o,o+2,o+3,o+2,o+1,o,o+3,o+2,o);}}
export function shrub(k,x,y,z,r,h,s){k.lathe('leaf',x,y,z,[[r*.5,0],[r*.75,h*.7],[r*.35,h*1.4],[.01,h*1.45]],5);leaves(k,['leaf','sage','leaf2'][floor(rnd(s)*3)],[x,y+h,z],[r,h,r],k.dense?30:18,r*(k.dense?.68:.78),s,.2);}
export function tuft(k,x,y,z,h,s){const G=k.g(s%3?'sage':'leaf');for(let j=0;j<7;j++){const a=j*2.4+s,l=.25+.5*rnd(s+j),X=h*l*sin(a),Z=h*l*cos(a),w=[.016*cos(a),0,-.016*sin(a)],o=G.p.length/3,t=h*(.8+.35*rnd(j+s)),P=[[x-w[0],y,z-w[2]],[x+w[0],y,z+w[2]],[x+X*.4+w[0]*.8,y+t*.65,z+Z*.4+w[2]*.8],[x+X*.4-w[0]*.8,y+t*.65,z+Z*.4-w[2]*.8],[x+X,y+t,z+Z]];for(const p of P){G.p.push(...p);G.n.push(sin(a)*.5,.8,cos(a)*.5);G.u.push(p[0],p[1]);}for(const q of [[0,1,2],[0,2,3],[3,2,4]])G.i.push(o+q[0],o+q[1],o+q[2],o+q[2],o+q[1],o+q[0]);
  if(j%3===1)k.tube('lavender',[[x+X,y+t*.95,z+Z],[x+X*1.1,y+t*1.26,z+Z*1.1]],q=>.024*(1-q*.8),3);}}
export function planter(k,x,z,w,d,h,seed,yaw=0){const C=cos(yaw),S=sin(yaw),at=(X,Z)=>[x+X*C+Z*S,z-X*S+Z*C];for(const [cx,cz,L,a,t] of [[0,d/2,w,0,1],[0,-d/2,w,PI,1],[w/2,0,d,PI/2,1],[-w/2,0,d,-PI/2,1]]){const F=(X,y,q)=>{const p=at(cx+X*cos(a)+q*sin(a),cz-X*sin(a)+q*cos(a));return[p[0],y,p[1]];};block(k,'sandstone',F,-L/2,L/2,0,h,-.1,0,.012);block(k,'limestone',F,-L/2-.05,L/2+.05,h,h+.07,-.22,.05,.015);}
 k.box('soil',x,h+.005,z,w-.2,.03,d-.2,yaw);const step=k.dense?.55:.82,nx=max(1,round(w/step)),nz=max(1,round(d/step));for(let i=0;i<nx;i++)for(let j=0;j<nz;j++){const s=seed*31+i*7+j*13,[X,Z]=at(((i+.5)/nx-.5)*(w-.4)+.16*(rnd(s+5)-.5),((j+.5)/nz-.5)*(d-.4)+.16*(rnd(s+6)-.5));if(rnd(s)>.55)tuft(k,X,h+.02,Z,.36+.14*rnd(s+1),s);else shrub(k,X,h+.02,Z,.3+.08*rnd(s+2),.2+.08*rnd(s+3),s);}}
export function tree(k,x,z,h,seed){const L=(a,b,e)=>[x+a*h,b*h,z+e*h],lean=.05*(rnd(seed)-.5);k.lathe('bark',x,0,z,[[.3,0],[.22,.1],[.17,.32]],10);k.tube('bark',[[x,.2,z],[x+lean*h,h*.18,z],[x+lean*h*1.4,h*.36,z+.02*h],[x+lean*h,h*.6,z],[x+lean*h*.8,h*.82,z]],t=>.17*(1-t*.85)*h/5,8);
 for(let i=0;i<7;i++){const a=i*TAU/7+seed,r=.2+.1*rnd(seed+i),y=.6+.2*rnd(seed*3+i);k.tube('bark',[L(lean,.3+.045*i,0),L(r*.5*sin(a),y-.1,r*.5*cos(a)),L(r*sin(a),y,r*cos(a))],t=>.06*(1-t*.8)*h/5,5);leaves(k,i%2?'leaf':'leaf2',L(r*sin(a),y+.05,r*cos(a)),[h*.17,h*.12,h*.17],k.dense?74:46,h*(k.dense?.064:.076),seed+i);}leaves(k,'leaf',L(lean,.84,0),[h*.2,h*.14,h*.2],k.dense?96:62,h*(k.dense?.064:.073),seed+9);}

// tidy: lobby roofs stop inside the wall. lean: no texture coordinates where there is no texture. dense: fuller planting, for the small buildings.
/** Weaker grain than the shared pictures give: honed stone, trowelled plaster, polished dark floor. */
export const GRAIN={limestone:.22,dark:.12,plaster:.35,paving:.45,relief:1};
export class Craft extends Kit{
 constructor(far=false,dense=true){super(false);this.tidy=true;this.lean=true;this.dense=dense;this.grain=GRAIN;}
 column(x,z,r,h,o={}){column(this,x,z,o.yaw||0,r,o.under??h,h);this.solid.push({x,z,w:r*2.4,d:r*2.4,yaw:0,min:0,max:h});}
 planter(x,z,w,d,h=.6,seed=1,yaw=0){planter(this,x,z,w,d,h,seed,yaw);this.solid.push({x,z,w,d,yaw,min:0,max:h});}
 tuft(x,y,z,h,s){tuft(this,x,y,z,h,s);}
 tree(x,z,h=5,seed=1){tree(this,x,z,h,seed);this.solid.push({x,z,w:.35,d:.35,yaw:0,min:0,max:h*.5});}
}
