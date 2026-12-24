// Q1: the drawn buildings on the map come from Mark's drawings, all of them, whole; and detail follows the size on screen.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pixels,pickNear} from '../twin/screen-size.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url)), json=p=>JSON.parse(read(p));
const D=json('twin/data/drawings.json'), sites=json('twin/data/concept-sites.json').sites, waiting=sites.filter(s=>!s.model_site);
const bins={far:read('twin/data/drawings-far.bin'), near:read('twin/data/drawings-near.bin')}, pad=n=>(n+3)&~3;
function part(size,[at,nv,ni]){ const b=bins[size].buffer.slice(bins[size].byteOffset,bins[size].byteOffset+bins[size].length); return {pos:new Int16Array(b,at,nv*3), nrm:new Int8Array(b,at+pad(nv*6),nv*4), idx:new Uint16Array(b,at+pad(nv*6)+nv*8,ni)}; }

test('every site without a finished model has its drawing, and no other',()=>{ assert.deepEqual(Object.keys(D.buildings).sort(),waiting.map(s=>s.asset_id).sort()); });
test('each drawn building has the footprint and height of its spec sheet',()=>{
  for (const s of waiting) for (const size of ['far','near']){ const {pos,nrm,idx}=part(size,D.buildings[s.asset_id][size]), lo=[1e9,1e9,1e9], hi=[-1e9,-1e9,-1e9];
    for (const i of idx) for (let k=0;k<3;k++){ const v=pos[i*3+k]*D.step; lo[k]=Math.min(lo[k],v); hi[k]=Math.max(hi[k],v); }
    assert.ok(hi[1]<=s.h+.6 && lo[1]>=-3.1,`${s.asset_id} ${size} height ${hi[1]} of ${s.h}, down to ${lo[1]}`);
    // eaves, gardens and entry decks reach past the walls
    assert.ok(hi[0]-lo[0]<=s.w+6 && hi[2]-lo[2]<=s.d+12,`${s.asset_id} ${size} is larger than its drawing: ${hi[0]-lo[0]} x ${hi[2]-lo[2]} of ${s.w} x ${s.d}`);
    for (let i=3;i<nrm.length;i+=4) assert.ok(nrm[i]>=0&&nrm[i]<D.materials.length); } });
test('the far copies stay light',()=>{ let far=0; for (const b of Object.values(D.buildings)){ far+=b.far[2]/3; assert.ok(b.far[2]<=b.near[2]); } assert.ok(far<25000,`${far} triangles`); });
test('a large building from the air gets its detail before a shed does',()=>{
  const o={height:800,fov:55}; assert.ok(Math.abs(pixels(25,160,800,55)-130)<8);
  assert.deepEqual([...pickNear([{size:60,dist:250,tris:1e4},{size:5,dist:120,tris:1e3}],o)],[0]);
  assert.deepEqual([...pickNear([{size:5,dist:20,tris:9e9}],o)],[0],'what stands before the eye is always detailed');
  assert.deepEqual([...pickNear([{size:60,dist:200,tris:7e5},{size:70,dist:200,tris:7e5}],o)],[1],'the biggest first, until the triangles run out');
  const edge=d=>({size:30,dist:d,tris:1}), d=[...Array(400)].map((_,i)=>100+i).find(x=>!pickNear([edge(x)],o).size); assert.equal(pickNear([{...edge(d),near:true}],o).size,1,'no flicker at the edge'); });
