import test from 'node:test';
import assert from 'node:assert/strict';
import {planLandscape,distanceToLine,MAX_STONES,MAX_FIXTURES,MAX_PLANTS} from '../twin/living-landscape.mjs';
const line=[[0,0],[0,30]], base={height:()=>250,allowStone:()=>true,allowFixture:()=>true,plantSite:()=>'chaparral',seed:7};
test('individual paving is deterministic, bounded and inside the existing path',()=>{
 const a=planLandscape(line,base); assert.deepEqual(a,planLandscape(line,base));assert.ok(a.stones.length>20&&a.stones.length<=MAX_STONES); assert.ok(a.fixtures.length<=MAX_FIXTURES&&a.plants.length<=MAX_PLANTS);
 for(const s of a.stones)for(const p of s.corners){assert.ok(distanceToLine(line,p)<1.25);assert.ok(Math.abs(p[2]-250.075)<.001);}
 for(const o of a.fixtures)assert.ok(distanceToLine(line,[o.x,o.y])>=o.r+2.1);
});
test('all detail respects exclusions, terrain grade and missing samples',()=>{
 for(const opts of [{...base,height:(x,y)=>250+y*.35},{...base,height:()=>NaN},{...base,allowStone:()=>false,allowFixture:()=>false,plantSite:()=>null}]){
 const a=planLandscape(line,opts);assert.deepEqual(a,{stones:[],fixtures:[],plants:[]});}
 const a=planLandscape(line,{...base,allowStone:(x,y)=>y<10,allowFixture:(x,y)=>y<10,plantSite:(x,y)=>y<10?'chaparral':null});
 assert.ok(a.stones.length>0);assert.ok(a.stones.every(s=>s.corners.every(p=>p[1]<10)));assert.ok(a.plants.every(p=>p.y<10));assert.ok(a.fixtures.every(p=>p.y+p.r<10));
});
test('mobile still provides distinct stones, and short or absent paths are safe',()=>{assert.ok(planLandscape(line,{...base,compact:true}).stones.length>0);assert.deepEqual(planLandscape([],base),{stones:[],fixtures:[],plants:[]});});
