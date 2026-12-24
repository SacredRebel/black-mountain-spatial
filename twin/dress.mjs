// The sound stages stand right behind the ranch gate, and their drawing leaves the outside open: four plain walls, 44 x 32 x 15 metres.
// This lays a facade over them: a stone base, panels with shadow joints, timber screens, the tall stage door and planting at the foot.
// It is a layer of the map, in front of the model and not in it. It goes when a finished model arrives (scripts/l71/new_version.mjs
// takes `dress` off the row), and it stays away from a model that wears pictures of its own.
// One mesh, one draw, shared by all stages. Model frame: metres, y up; the walls stand at x = +-22.17 and z = +-16.17.
const X=22.17, Z=16.17, TOP=14.55;
/** What must stay free: [side, from, to, height]. The doors and the roofs over them. */
export const OPEN=[['w',-1.9,1.9,3.6],['e',7.3,12.7,5.8],['e',.9,3.1,3.6]];
const hex=h=>[16,8,0].map(s=>{ const c=(h>>s&255)/255; return c<=.04045?c/12.92:((c+.055)/1.055)**2.4; });
const TONE={dark:hex(0x37342f), stone:[0x8a7a63,0x7d6c56,0x927f66,0x74644f,0x86745c].map(hex), panel:[0xa3957c,0x998b73,0xab9d85].map(hex), wood:[0x82593a,0x755034,0x8c6242].map(hex), bronze:hex(0x5a4a39), rail:hex(0x2c2a27), roof:hex(0x6d6a62), leaf:[0x5d7441,0x6c8249,0x516838].map(hex)};

/** Plain numbers: {position, normal, color} as flat arrays, three to a corner. */
export function stageDress(){
  const position=[], normal=[], color=[]; let seed=11; const rnd=()=>(seed=seed*16807%2147483647)/2147483647, pick=l=>l[Math.floor(rnd()*l.length)];
  const quad=(a,b,c,d,n,t)=>{ for (const p of [a,b,c,a,c,d]){ position.push(...p); normal.push(...n); color.push(...t); } };
  /** A box on a wall. `u0..u1` along it, `y0..y1` up, `from..to` out of it. */
  const on=(side,u0,u1,y0,y1,from,to,t)=>{ if (u1-u0<.02||y1-y0<.02) return; const at=(u,y,o)=>side==='n'?[u,y,-Z-o]:side==='s'?[u,y,Z+o]:side==='w'?[-X-o,y,u]:[X+o,y,u], out=side==='n'?[0,0,-1]:side==='s'?[0,0,1]:side==='w'?[-1,0,0]:[1,0,0], along=side==='n'||side==='s'?[1,0,0]:[0,0,1], flip=side==='n'||side==='e';
    const q=(a,b,c,d,n)=>flip?quad(d,c,b,a,n,t):quad(a,b,c,d,n,t), back=along.map(v=>-v);
    q(at(u0,y0,to),at(u1,y0,to),at(u1,y1,to),at(u0,y1,to),out); q(at(u0,y1,to),at(u1,y1,to),at(u1,y1,from),at(u0,y1,from),[0,1,0]); q(at(u0,y0,from),at(u1,y0,from),at(u1,y0,to),at(u0,y0,to),[0,-1,0]);
    q(at(u1,y0,to),at(u1,y0,from),at(u1,y1,from),at(u1,y1,to),along); q(at(u0,y0,from),at(u0,y0,to),at(u0,y1,to),at(u0,y1,from),back); };
  /** The same, cut where a door is. */
  const lay=(side,u0,u1,y0,y1,from,to,t)=>{ let parts=[[u0,u1,y0,y1]]; for (const [s,a,b,h] of OPEN) if (s===side) parts=parts.flatMap(([p,q,r,w])=>q<=a||p>=b||r>=h?[[p,q,r,w]]:[[p,Math.min(q,a),r,w],[Math.max(p,b),q,r,w],[Math.max(p,a),Math.min(q,b),Math.max(r,h),w]].filter(([p,q,r,w])=>q-p>.05&&w-r>.05)); for (const [p,q,r,w] of parts) on(side,p,q,r,w,from,to,t); };
  const BASE=3.9, sides=[['n',X,10],['s',X,10],['w',Z,7],['e',Z,7]];
  for (const [side,half,bays] of sides){ const w=2*half/bays;
    lay(side,-half-.1,half+.1,.02,TOP,.01,.06,TONE.dark);                                                      // the shade behind every joint
    let y=.02; for (const h of [.95,.7,.85,.6,.78]){ lay(side,-half-.32,half+.32,y,Math.min(BASE,y+h-.05),.06,.3+(rnd()-.5)*.08,pick(TONE.stone)); y+=h; }   // stone courses
    lay(side,-half-.36,half+.36,BASE,BASE+.16,.06,.42,TONE.rail);                                               // a ledge that keeps the rain off them
    for (let i=0;i<bays;i++){ const a=-half+i*w+.07, b=a+w-.14, screen=side==='e'?i<1||i>bays-2:side==='w'?i===2||i===4:i%5===2, gate=side==='e'&&i>=1&&i<=2;
      if (gate) continue;
      if (screen){ for (let u=a+.12;u<b;u+=.46) lay(side,u,u+.2,BASE+.3,TOP-.35,.06,.34,pick(TONE.wood)); lay(side,a,b,BASE+4.6,BASE+4.75,.06,.2,TONE.rail); on(side,a,b,TOP-1.1,TOP-.95,.06,.2,TONE.rail); }
      else for (const [p,q] of [[BASE+.24,BASE+5.1],[BASE+5.2,TOP-.12]]) lay(side,a,b,p,q,.06,.17,pick(TONE.panel)); }
    on(side,-half-.42,half+.42,TOP,TOP+.55,-.3,.42,TONE.bronze); }                                               // the edge of the roof
  // the tall door a set is rolled through, two leaves on a rail
  { const a=-Z+2*Z/7+.1, b=-Z+6*Z/7-.1, m=(a+b)/2; on('e',a,b,.02,TOP-.2,.06,.13,TONE.panel[1]); for (const [p,q] of [[a+.3,m-.04],[m+.04,b-.3]]){ on('e',p,q,.1,8.6,.13,.42,TONE.bronze); for (let y=1.5;y<8.4;y+=1.42) on('e',p+.12,q-.12,y,y+.09,.42,.48,TONE.rail); } on('e',a-.1,b+1.2,8.7,9,.13,.6,TONE.rail); on('e',a+.2,b-.2,9.5,12.9,.13,.2,TONE.dark); for (let u=a+.35;u<b-.3;u+=.4) on('e',u,u+.16,9.5,12.9,.2,.36,pick(TONE.wood)); }
  // machines on the roof, low and behind the edge
  const block=(x0,x1,y0,y1,z0,z1,t)=>{ quad([x0,y1,z1],[x1,y1,z1],[x1,y1,z0],[x0,y1,z0],[0,1,0],t); quad([x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],[0,0,1],t); quad([x1,y0,z0],[x0,y0,z0],[x0,y1,z0],[x1,y1,z0],[0,0,-1],t); quad([x1,y0,z1],[x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[1,0,0],t); quad([x0,y0,z0],[x0,y0,z1],[x0,y1,z1],[x0,y1,z0],[-1,0,0],t); };
  for (const [x,z,w,d] of [[-12,-7,5,3],[-3,-7,5,3],[6,-7,5,3],[-8,7,3,6]]) block(x-w/2,x+w/2,14.5,16,z-d/2,z+d/2,TONE.roof);
  // shrubs at the foot, soft and uneven
  const bush=(x,z,r)=>{ const t=pick(TONE.leaf), n=6, top=[x+(rnd()-.5)*.3,r*1.5,z+(rnd()-.5)*.3], ring=Array.from({length:n},(_,i)=>{ const a=i/n*6.283+rnd()*.5, k=r*(.85+rnd()*.35); return [x+Math.cos(a)*k,r*(.55+rnd()*.3),z+Math.sin(a)*k]; });
    const tri=(a,b,c,k)=>{ const u=b.map((v,i)=>v-a[i]), v=c.map((q,i)=>q-a[i]), m=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]], l=Math.hypot(...m)||1; for (const p of [a,b,c]){ position.push(...p); normal.push(...m.map(q=>q/l)); color.push(...t.map(q=>q*k)); } };
    ring.forEach((p,i)=>{ const q=ring[(i+1)%n], pf=[p[0]*.9+x*.1,0,p[2]*.9+z*.1], qf=[q[0]*.9+x*.1,0,q[2]*.9+z*.1]; tri(p,top,q,1); tri(pf,p,q,.72); tri(pf,q,qf,.62); }); };
  for (const [side,half] of [['n',X],['s',X],['w',Z]]) for (let u=-half+1;u<half-1;u+=1.7+rnd()*2.2){ if (OPEN.some(([s,a,b])=>s===side&&u>a-1.4&&u<b+1.4)) continue; const o=.9+rnd()*.7, r=.45+rnd()*.55; bush(...(side==='n'?[u,-Z-o]:side==='s'?[u,Z+o]:[-X-o,u]),r); }
  return {position,normal,color};
}
const plain=root=>{ let ok=true; root.traverse(o=>{ if (o.isMesh) for (const m of [].concat(o.material)) if (m.map) ok=false; }); return ok; };
let made=null;
/** The facade for a placement row that asks for one (`"dress": "stage"`), or null. */
export function dressFor(THREE, row, ...models){ if (row.dress!=='stage' || !models.every(plain)) return null;
  if (!made){ const d=stageDress(), g=new THREE.BufferGeometry(); for (const k of ['position','normal','color']) g.setAttribute(k,new THREE.Float32BufferAttribute(d[k],3)); g.computeBoundingSphere(); made={g,m:new THREE.MeshStandardMaterial({vertexColors:true, roughness:.86, metalness:.02})}; }
  const o=new THREE.Mesh(made.g,made.m); o.name='dress'; o.castShadow=o.receiveShadow=true; return o; }
