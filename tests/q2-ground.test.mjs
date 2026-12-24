// Q2: ground and hills with fewer triangles: whole, without gaps, never further off than allowed.
import test from 'node:test';
import assert from 'node:assert/strict';
import {thinGrid,inSquares} from '../twin/thin-grid.mjs';
import {coarser,levelAt,MISS} from '../twin/terrain-lod.mjs';
const hills=(i,j)=>60*Math.sin(i/9)*Math.cos(j/13)+25*Math.sin(i/3+j/4)+((i*37+j*91)%11)*.1;
/** Height of the drawn surface over a grid point. */
function surface(t,n,z){ const at=new Map(); for (let q=0;q<t.length;q+=3){ const p=[0,1,2].map(k=>[t[q+k]/n|0,t[q+k]%n]), [A,B,C]=p, d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1]);
    for (let i=Math.min(A[0],B[0],C[0]);i<=Math.max(A[0],B[0],C[0]);i++) for (let j=Math.min(A[1],B[1],C[1]);j<=Math.max(A[1],B[1],C[1]);j++){ const u=((i-A[0])*(C[1]-A[1])-(C[0]-A[0])*(j-A[1]))/d, v=((B[0]-A[0])*(j-A[1])-(i-A[0])*(B[1]-A[1]))/d; if (u<-1e-9||v<-1e-9||u+v>1+1e-9) continue; at.set(i*n+j,z(...A)*(1-u-v)+z(...B)*u+z(...C)*v); } } return at; }
const area=(t,n)=>{ let a=0; for (let q=0;q<t.length;q+=3){ const [A,B,C]=[0,1,2].map(k=>[t[q+k]/n|0,t[q+k]%n]); const s=((B[1]-A[1])*(C[0]-A[0])-(C[1]-A[1])*(B[0]-A[0]))/2; assert.ok(s<0,'every triangle faces up'); a-=s; } return a; };
test('a thinned grid covers everything once and stays close to the ground',()=>{ const n=60, t=thinGrid(n,hills,()=>4), S=surface(t,n,hills); assert.equal(area(t,n),59*59); assert.equal(S.size,n*n); let worst=0; for (const [k,h] of S) worst=Math.max(worst,Math.abs(h-hills(k/n|0,k%n))); assert.ok(worst<9,`${worst} m off`); assert.ok(t.length/3<59*59*2*.8); });
test('with nothing allowed to be missed, the grid is whole',()=>{ const t=thinGrid(33,hills,()=>0); assert.equal(t.length/3,32*32*2); });
test('squares hold every triangle once',()=>{ const t=thinGrid(60,hills,()=>4); assert.equal([...inSquares(t,60,20).values()].reduce((a,l)=>a+l.length,0),t.length); });
test('neighbouring tiles meet at any two levels',()=>{ const nx=131, y=k=>hills(k/nx|0,k%nx), rim=(l,c)=>new Set([...l].filter(k=>k%nx===c)); for (const a of MISS) for (const b of MISS){ const l=coarser(y,nx,[0,96,0,96],a), r=coarser(y,nx,[0,96,96,130],b); assert.equal(rim(l,96).size,97); assert.deepEqual([...rim(l,96)].sort(),[...rim(r,96)].sort()); assert.equal(area(r,nx),96*34); } });
test('far is coarse, near is full, and nothing flickers between',()=>{ const p=1080/(2*Math.tan(55*Math.PI/360)); assert.equal(levelAt(200,p),0); assert.equal(levelAt(900,p),0); assert.equal(levelAt(1000,p),1); assert.equal(levelAt(2600,p),2); assert.equal(levelAt(8000,p),3); const d=940; assert.equal(levelAt(d,p,1.3,0),0); assert.equal(levelAt(d,p,1.3,1),1); });
