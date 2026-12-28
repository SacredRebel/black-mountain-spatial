import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {planRegions, sampleTile, BUDGET, createRegions} from '../twin/terrain-regions.mjs';
const M=JSON.parse(readFileSync('twin/data/regions.json')), T=JSON.parse(readFileSync('twin/data/twin.json'));

test('the squares cover the whole map once and every file exists', () => {
  assert.equal(M.regions.length, M.cols*M.rows); assert.equal(new Set(M.regions.map(r=>r.id)).size, 130);
  assert.equal(M.regions.reduce((a,r)=>a+r.w*r.h,0), M.extent[0]*M.extent[1]);
  M.regions.forEach((r,i)=>{ assert.equal(i, r.r*M.cols+r.c); assert.deepEqual([r.x,r.y],[r.c*500,r.r*500]);
    for (const l of [1,2]) assert.ok(existsSync('twin/data/'+M.path.replace('{level}',l).replace('{id}',r.id))); });
  for (const b of T.buildings) assert.ok(b.x>0&&b.y>0&&b.x<M.extent[0]&&b.y<M.extent[1], b.id);
});
test('the plan stays inside its budget from everywhere on the ranch', () => {
  for (const budget of Object.values(BUDGET)) for (let x=0;x<=6250;x+=625) for (let y=0;y<=4670;y+=467) for (const up of [2,300,1500]){
    const p=planRegions(M.regions,{x,y,z:400+up},budget), n=[...p.values()].filter(l=>l===2).length;
    assert.ok(n<=budget.near[1]); assert.ok(p.size<=budget.near[1]+budget.mid[1]); }
  assert.equal(planRegions(M.regions,{x:3000,y:2000,z:9000},BUDGET.desktop).size, 0);
  assert.equal(planRegions(M.regions,{x:3100,y:2100,z:500},BUDGET.phone).get('r0604'), 2);
});
test('a held square does not flicker at its limit', () => {
  const r=M.regions.find(q=>q.id==='r0604'), eye={x:r.x+r.w+500,y:r.y+250,z:0}, held=new Map([[r.id,2]]);
  assert.equal(planRegions(M.regions,eye,BUDGET.desktop).get(r.id), 1); assert.equal(planRegions(M.regions,eye,BUDGET.desktop,held).get(r.id), 2);
});
test('sampling a tile returns a plane exactly, borders included', () => {
  const r={x:0,y:0,w:100,h:100}, cell=5, nx=23, ny=23, H=new Uint16Array(nx*ny);
  for (let i=0;i<ny;i++) for (let j=0;j<nx;j++) H[i*nx+j]=Math.round((((j-1)*cell)*2+(100-(i-1)*cell)*3+100)/.5);
  const t={r,cell,nx,ny,z0:0,q:.5,H}; for (const [x,y] of [[0,0],[100,100],[33,71],[99.9,.1]]) assert.ok(Math.abs(sampleTile(t,x,y)-(2*x+3*y+100))<1.1, x+','+y);
});

// A light stand-in for three.js: enough to check loading, sharing edges, falling back and letting go.
const attr=(array,size)=>({array,itemSize:size,count:array.length/size,getY(k){return array[k*size+1]},setY(k,v){array[k*size+1]=v}});
class Geo{constructor(){this.attributes={}} setAttribute(n,a){this.attributes[n]=a} setIndex(a){this.index=a} computeBoundingSphere(){} dispose(){this.gone=true}}
class Group{constructor(){this.children=[]} add(m){this.children.push(m)} remove(m){this.children=this.children.filter(c=>c!==m)}}
const THREE={Group,BufferGeometry:Geo,BufferAttribute:function(a,s){return attr(a,s)},Mesh:class{constructor(g,m){this.geometry=g;this.material=m;this.userData={}}},DataTexture:class{},RGBAFormat:1};
const tiny={size:100,extent:[200,100],cols:2,rows:1,quantum:1,path:'{level}/{id}',levels:{1:50,2:25},regions:[0,1].map(c=>({id:'q'+c,c,r:0,x:c*100,y:0,w:100,h:100,z:{1:10,2:10}}))};
const material=()=>({onBeforeCompile(){},customProgramCacheKey:()=>'k',clone(){return {}}});
const tick=()=>new Promise(r=>setTimeout(r,5));
test('squares load, meet the page mesh at open edges, meet each other, and let go', async () => {
  const seen=[]; const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:(x,y,z)=>z,onChange:l=>seen.push(...l.map(r=>r.id)),phone:false,
    fetchFn:async u=>({ok:true,arrayBuffer:async()=>u}), decode:async u=>new Uint16Array(u[0]==='2'?49:25).fill(u.endsWith('q0')?3:5)});
  assert.equal(R.at(50,50), null); R.update({x:50,y:50,z:0},1000); await tick(); R.update({x:50,y:50,z:0},2000); await tick(); R.update({x:50,y:50,z:0},3000);
  assert.equal(R.stats.held,2); assert.ok(R.stats.settled); assert.equal(R.at(50,50),13); assert.equal(R.at(150,50),15); assert.deepEqual([...new Set(seen)].sort(),['q0','q1']);
  const [a,b]=R.root.children.map(m=>m.geometry.attributes.position), edge=(p,x)=>[...Array(25).keys()].filter(k=>p.array[k*3]===x&&p.array[k*3+2]!==0&&p.array[k*3+2]!==-100).map(k=>p.getY(k));
  assert.deepEqual(edge(a,100),edge(b,100)); assert.deepEqual([...new Set(edge(a,0))],[7]);
  const geos=R.root.children.map(m=>m.geometry); R.update({x:50,y:50,z:9000},4000); assert.equal(R.stats.held,0); assert.equal(R.at(50,50),null); assert.ok(geos.every(g=>g.gone));
});
test('a missing square leaves the page mesh in place and is not asked for again at once', async () => {
  let calls=0; const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:(x,y,z)=>z,onChange(){},phone:false,fetchFn:async()=>{calls++;return {ok:false,status:404}},decode:async()=>null});
  R.update({x:50,y:50,z:0},performance.now()); await tick(); R.update({x:50,y:50,z:0},performance.now()+300); await tick(); assert.equal(R.stats.held,0); assert.equal(R.stats.failed,2); assert.equal(calls,2);
});
test('feet stand on the square as it is drawn, cut down to a pad, not on the survey under it', async () => {
  const pad=(x,y,z)=>x>=20&&x<=60&&y>=20&&y<=60?z-4:z;
  const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:pad,onChange(){},phone:false,
    fetchFn:async u=>({ok:true,arrayBuffer:async()=>u}), decode:async u=>new Uint16Array(u[0]==='2'?49:25).fill(3)});
  assert.equal(R.drawn(50,50),null); for (const at of [1000,2000,3000]){ R.update({x:50,y:50,z:0},at); await tick(); }
  assert.equal(R.at(50,50),13); assert.equal(R.drawn(50,50),9); assert.equal(R.drawn(60,50),9+4*.4); assert.equal(R.drawn(75,75),13);
});

test('malformed detail cannot replace the continuous base or a valid lower LOD', async () => {
  const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:(x,y,z)=>z,onChange(){},phone:false,
    fetchFn:async u=>({ok:true,arrayBuffer:async()=>u}),decode:async u=>u[0]==='1'?new Uint16Array(25).fill(3):new Uint16Array(2)});
  R.update({x:50,y:50,z:900},performance.now()); await tick();
  assert.equal(R.stats.held,2); assert.equal(R.at(50,50),13);
  R.update({x:50,y:50,z:0},performance.now()+1000); await tick();
  assert.equal(R.stats.held,2); assert.equal(R.stats.fine,0); assert.equal(R.stats.failed,2);
  assert.equal(R.at(50,50),13); assert.ok(Number.isFinite(R.drawn(50,50)));
});
test('invalid initial detail leaves the base unmasked', async () => {
  const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:(x,y,z)=>z,onChange(){},phone:false,
    fetchFn:async()=>({ok:true,arrayBuffer:async()=>new ArrayBuffer(0)}),decode:async()=>new Uint16Array(0)});
  R.update({x:50,y:50,z:0},performance.now()); await tick();
  assert.equal(R.stats.held,0); assert.equal(R.stats.failed,2); assert.equal(R.drawn(50,50),null);
});
test('a decoder completing after cancellation cannot install stale terrain', async () => {
  const pending=[];
  const R=createRegions({THREE,manifest:tiny,baseURL:'',scene:new Group(),material:material(),toScene:(x,y)=>[x,-y],width:200,height:100,baseEdge:()=>7,grade:(x,y,z)=>z,onChange(){},phone:false,
    fetchFn:async u=>({ok:true,arrayBuffer:async()=>u}),decode:async()=>new Promise(resolve=>pending.push(resolve))});
  const now=performance.now(); R.update({x:50,y:50,z:0},now); await tick();
  assert.equal(pending.length,2);
  R.update({x:50,y:50,z:9000},now+1000);
  R.update({x:50,y:50,z:0},now+2000);
  pending.splice(0).forEach(resolve=>resolve(new Uint16Array(49).fill(3))); await tick();
  assert.equal(R.stats.held,0); assert.equal(pending.length,2);
  pending.splice(0).forEach(resolve=>resolve(new Uint16Array(49).fill(5))); await tick();
  assert.equal(R.stats.held,2); assert.equal(R.at(50,50),15);
});

test('L86 coverage index refers to original destination records without re-siting', () => {
  const index=JSON.parse(readFileSync('twin/data/l86-03-coverage.json'));
  const world=JSON.parse(readFileSync('twin/data/open-world.json'));
  const lookup=new Map(world.places.map(p=>[p.id,p]));
  assert.equal(index.groups.length,17);
  for(const group of index.groups) for(const ref of group.references){
    const p=lookup.get(ref.id); assert.ok(p,ref.id);
    assert.deepEqual(ref,{id:p.id,name:p.name,status:p.status,scenario:p.s});
  }
  assert.equal(index.groups.find(g=>g.id==='grand-portal-sanctuary').references.length,0);
});
