// L88-05: landscape details follow existing door paths. No new siting, grading, hydrology or approvals.
// Map coordinates are east/north in metres. The caller provides current terrain and mapped exclusions.
export const MAX_STONES=360, MAX_FIXTURES=3, MAX_PLANTS=12;
const hash=(i,j)=>{let n=Math.imul(i+17,374761393)^Math.imul(j+31,668265263);n=Math.imul(n^(n>>>13),1274126177);return ((n^(n>>>16))>>>0)/4294967296;};
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
export function distanceToLine(line,p){let d=Infinity;for(let i=1;i<line.length;i++){const a=line[i-1],b=line[i],dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1)));d=Math.min(d,dist(p,[a[0]+dx*t,a[1]+dy*t]));}return d;}
function frames(line,step){const out=[];let next=step/2,run=0;for(let i=1;i<line.length;i++){const a=line[i-1],b=line[i],d=dist(a,b);if(!d)continue;const ux=(b[0]-a[0])/d,uy=(b[1]-a[1])/d;while(next<run+d){const t=(next-run)/d;out.push({x:a[0]+(b[0]-a[0])*t,y:a[1]+(b[1]-a[1])*t,ux,uy,at:next});next+=step;}run+=d;}return out;}
const offset=(f,u,v)=>[f.x+f.ux*u-f.uy*v,f.y+f.uy*u+f.ux*v];
export function groundGrade(height,x,y,step=.8){const h=[height(x-step,y),height(x+step,y),height(x,y-step),height(x,y+step)];return h.every(Number.isFinite)?Math.hypot(h[1]-h[0],h[3]-h[2])/(2*step):Infinity;}
export function planLandscape(line,{height,allowStone,allowFixture,plantSite,seed=0,compact=false,fixture=true}){
  const stones=[],fixtures=[],plants=[];if(line.length<2)return {stones,fixtures,plants};
  const length=line.slice(1).reduce((s,p,i)=>s+dist(p,line[i]),0);
  const pitch=compact?.9:.62, rows=frames(line,pitch);
  for(const [i,f] of rows.entries()){
    if(stones.length>=MAX_STONES-3||f.at>length-1.2)break;
    if(f.at<1.2)continue;
    for(let j=-1;j<=1;j++){
      const w=.68, l=pitch-.055, u=(hash(i+seed,j)-.5)*.035,v=j*.74, corners=[offset(f,u-l/2,v-w/2),offset(f,u+l/2,v-w/2),offset(f,u+l/2,v+w/2),offset(f,u-l/2,v+w/2)];
      const mid=offset(f,u,v);
      if(![mid,...corners].every(p=>allowStone(...p)&&groundGrade(height,...p)<=.12&&distanceToLine(line,p)<1.25))continue;
      const z=corners.map(p=>height(...p));if(!z.every(Number.isFinite)||Math.max(...z)-Math.min(...z)>.13)continue;
      stones.push({corners:corners.map((p,k)=>[...p,z[k]+.075]),shade:hash(i+seed,j+9)});
    }
  }
  for(const [i,f] of frames(line,3.6).entries()){
    if(f.at<4||f.at>length-3)continue;
    for(const side of [-1,1]){
      const p=offset(f,0,side*(2.8+hash(i+seed,side)*.6)),v=plantSite(...p),z=height(...p);
      if(plants.length<MAX_PLANTS&&v&&Number.isFinite(z)&&groundGrade(height,...p)<=.2&&distanceToLine(line,p)>2.5&&hash(i+seed,side+5)>.4)
        plants.push({x:p[0],y:p[1],z,s:.18+hash(i+seed,side+3)*.12,v,door:true});
    }
  }
  if(fixture)for(const [i,f] of frames(line,8).entries()){
    if(fixtures.length>=MAX_FIXTURES||f.at<6||f.at>length-5)continue;
    const kind=['bench','lantern','wall'][i%3],r=kind==='lantern'?.35:kind==='wall'?1.1:1.05;
    for(const side of [1,-1]){
      const p=offset(f,0,side*3.7),z=height(...p);
      if(!Number.isFinite(z)||distanceToLine(line,p)<r+2.1||!allowFixture(...p,r)||groundGrade(height,...p)>.05)continue;
      const rim=Array.from({length:8},(_,i)=>[p[0]+r*Math.cos(i*Math.PI/4),p[1]+r*Math.sin(i*Math.PI/4)]);
      if(!rim.every(q=>allowFixture(...q,0)&&groundGrade(height,...q)<=.05&&Math.abs(height(...q)-z)<.08))continue;
      fixtures.push({kind,x:p[0],y:p[1],z,r,yaw:-Math.atan2(-f.uy,f.ux),side});break;
    }
  }
  return {stones,fixtures,plants:plants.filter(p=>fixtures.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>q.r+.8))};
}
// Small bounded batch of independently shaded slabs; fixtures use noncombustible concept materials.
export function landscapeMesh(THREE,S,plan){
  const root=new THREE.Group();root.name='l88-door-landscape';
  const pos=[],colors=[],color=new THREE.Color(),push=(p,c)=>{const [x,z]=S(p[0],p[1]);pos.push(x,p[2],z);colors.push(c.r,c.g,c.b);};
  for(const s of plan.stones){color.set('#b2a28b').multiplyScalar(.83+s.shade*.26);const a=s.corners;
    // map north is negative scene Z: positive winding for top; thin sides show individual stone joints.
    for(const k of [0,1,2,0,2,3])push(a[k],color);
    const c=color.clone().multiplyScalar(.7);for(let i=0;i<4;i++){const j=(i+1)%4,b=[a[i][0],a[i][1],a[i][2]-.045],d=[a[j][0],a[j][1],a[j][2]-.045];for(const q of [a[j],a[i],b,a[j],b,d])push(q,c);}
  }
  if(pos.length){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.computeVertexNormals();const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.96,side:THREE.DoubleSide}));m.receiveShadow=true;root.add(m);}
  const stone=new THREE.MeshStandardMaterial({color:'#948776',roughness:.95}),metal=new THREE.MeshStandardMaterial({color:'#615b4e',roughness:.7,metalness:.45}),glass=new THREE.MeshStandardMaterial({color:'#efc98f',emissive:'#ba7d37',emissiveIntensity:.28,roughness:.55});
  const box=(g,w,h,d,x,y,z,mat)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;g.add(m);};
  for(const o of plan.fixtures){const g=new THREE.Group(),[x,z]=S(o.x,o.y);g.position.set(x,o.z-.035,z);g.rotation.y=o.yaw;root.add(g);
    if(o.kind==='bench'){box(g,1.75,.12,.48,0,.48,0,stone);for(const x of [-.62,.62])box(g,.24,.48,.42,x,.24,0,stone);}
    else if(o.kind==='lantern'){box(g,.45,.16,.45,0,.08,0,stone);box(g,.09,.86,.09,0,.51,0,metal);box(g,.27,.23,.27,0,1.02,0,glass);box(g,.34,.08,.34,0,1.17,0,metal);}
    else for(let i=0;i<3;i++)for(let j=0;j<2;j++)box(g,.61,.19,.42,(i-1)*.64,.1+j*.2,0,stone);
  }
  // Keep ownership local to the path cache, even if no fixture used a material.
  root.userData.ownedMaterials=[stone,metal,glass];return root;
}
export function disposeLandscape(root){const materials=new Set(root.userData.ownedMaterials||[]);root.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)materials.add(o.material);});for(const m of materials)m.dispose();}
