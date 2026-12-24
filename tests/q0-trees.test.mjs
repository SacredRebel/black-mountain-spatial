// Q0: a tree only looks at the driveways near it. Exactly the same trees must give way as when each one walked along every driveway.
import {test} from 'node:test'; import assert from 'node:assert/strict'; import {readFileSync} from 'node:fs';
const at=f=>new URL('../twin/'+f,import.meta.url), page=readFileSync(at('index.html'),'utf8'), T=JSON.parse(readFileSync(at('data/twin.json'))), raw=readFileSync(at('data/trees.bin')), n=raw.length/8;   // trees.bin: eight bytes a tree, x and y first, in tenths of a metre (nature.mjs, readTrees)
const near=(pts,x,y)=>pts.some((p,i)=>{ if(!i) return false; const q=pts[i-1], vx=p[0]-q[0], vy=p[1]-q[1], k=Math.max(0,Math.min(1,((x-q[0])*vx+(y-q[1])*vy)/(vx*vx+vy*vy||1))); return Math.hypot(x-q[0]-k*vx,y-q[1]-k*vy)<3.4; });
test('the check in the page looks at the box round a driveway first', () => assert.match(page, /x>bb\[0\]-4 && y>bb\[1\]-4 && x<bb\[2\]\+4 && y<bb\[3\]\+4 && pts\.some/));
test('the same trees give way to the driveways in every scenario', () => { const count={};
  const drives=T.drives.map(d=>({s:d.scenario,pts:d.p,bb:d.p.reduce((b,[x,y])=>[Math.min(b[0],x),Math.min(b[1],y),Math.max(b[2],x),Math.max(b[3],y)],[1e9,1e9,-1e9,-1e9])}));
  for (let i=0;i<n;i++){ const x=raw.readUInt16LE(i*8)/10, y=raw.readUInt16LE(i*8+2)/10; for (const d of drives){ const box=x>d.bb[0]-4&&y>d.bb[1]-4&&x<d.bb[2]+4&&y<d.bb[3]+4, on=near(d.pts,x,y); if (on) assert.ok(box, `tree ${i} stands on a drive outside its box`); if (on) count[d.s]=(count[d.s]||0)+1; } }
  console.log('trees on driveways', JSON.stringify(count), 'of', n); assert.ok(Object.values(count).some(n=>n>100), JSON.stringify(count)); });
