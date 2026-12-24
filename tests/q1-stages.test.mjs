// Q1: the sound stages behind the ranch gate have a facade of the map's own, in front of the model and never in the way of a door.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {stageDress,dressFor,OPEN} from '../twin/dress.mjs';
const rows=JSON.parse(readFileSync(new URL('../twin/data/placements.json',import.meta.url),'utf8')).placements, d=stageDress();
test('it is light, whole and stays close to the walls',()=>{ const n=d.position.length/3; assert.equal(d.normal.length,n*3); assert.equal(d.color.length,n*3); assert.ok(n/3<3500); for (let i=0;i<d.position.length;i+=3){ const [x,y,z]=d.position.slice(i,i+3); assert.ok(Math.abs(x)<25&&Math.abs(z)<19&&y>=-.01&&y<16.1&&[x,y,z].every(Number.isFinite)); } assert.ok(d.color.every(c=>c>=0&&c<=1)); assert.deepEqual(stageDress().position,d.position); });
test('every door stays open',()=>{ for (const [side,a,b,h] of OPEN) for (let t=0;t<d.position.length;t+=9){ const u=[2,5,8].map(k=>d.position[t+k]), x=[0,3,6].map(k=>d.position[t+k]), y=[1,4,7].map(k=>d.position[t+k]); if (side==='w'?Math.max(...x)>-22:Math.min(...x)<22) continue; const U=u.reduce((p,q)=>p+q)/3, Y=y.reduce((p,q)=>p+q)/3; assert.ok(!(U>a+.05&&U<b-.05&&Y<h-.05),`${side} ${U.toFixed(2)} ${Y.toFixed(2)}`); } });
test('only the row that asks gets it, and a model with pictures of its own never does',()=>{ assert.deepEqual(rows.filter(r=>r.dress).map(r=>r.model),['drawn-f-majestic-stage-b']); class G{ setAttribute(){} computeBoundingSphere(){} } const T={BufferGeometry:G,Float32BufferAttribute:class{},MeshStandardMaterial:class{},Mesh:class{ constructor(g){ this.geometry=g; } }}, model=map=>({traverse:f=>f({isMesh:true,material:{map}})});
  assert.equal(dressFor(T,{},model(null)),null); assert.equal(dressFor(T,{dress:'stage'},model(null),model({})),null); const a=dressFor(T,{dress:'stage'},model(null)), b=dressFor(T,{dress:'stage'},model(null)); assert.ok(a&&a.geometry===b.geometry); });

test('every finished model still goes into the scene: the line that hangs it up is code, not the end of a comment', () => {
  const page = readFileSync(new URL('../twin/index.html', import.meta.url), 'utf8').split('\n'), lines = page.filter(l => l.replace(/\/\/ .*$/, '').includes('b.g.add(g); day.adoptAll(g);'));
  assert.equal(lines.length, 1);
});
