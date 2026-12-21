import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {packToGeographic,geographicToPack,captureView,restoreView,destinationFields,resolveDestination} from '../twin/geographic-context.mjs';
function verify(d,c,check){
 const near=(a,b)=>Math.abs(a-b)<1e-7;
 const e=c.frame.worked_example,p=packToGeographic(d,e.east_m,e.north_m);
 check(near(p.lng,e.lng)&&near(p.lat,e.lat),'contract example');
 check(d.buildings.length===199,'inventory');
 for(const b of d.buildings){
  const p=packToGeographic(d,b.x,b.y),m=p&&geographicToPack(d,p.lng,p.lat);
  check(m&&near(m.x,b.x)&&near(m.y,b.y),'frame '+b.id);
  const q=destinationFields(d,b.scenario,b.id);
  check(q&&resolveDestination(d,q)?.id===b.id,'destination '+b.id);
  check(!resolveDestination(d,{...q,'map-phase':'existing'}),'hidden '+b.id);
 }
 const q=destinationFields(d,'phase1','b001');
 check(!resolveDestination(d,{...q,'map-generated':'1900-01-01'}),'stale');
 check(!destinationFields(d,'existing','b001'),'existing');
 check(!destinationFields(d,'invalid','b001'),'invalid phase');
 check(!packToGeographic(d,-1,0)&&!geographicToPack(d,0,0),'outside');
 const fly=captureView(d,'phase1',{mode:'fly',camera:[100,900,100],target:[0,400,0]});
 check(fly&&restoreView(d,'phase1',fly)?.camera[1]===900,'fly return');
 check(!restoreView(d,'phase2',fly),'phase change');
 check(!restoreView(d,'phase1',{...fly,target:[1e8,0,0]}),'outside camera target');
 const walk=captureView(d,'phase1',{mode:'walk',x:100,y:100,yaw:1,pitch:.2});
 check(walk&&restoreView(d,'phase1',walk)?.yaw===1,'walk return');
 check(!captureView(d,'phase1',{mode:'walk',inside:true,x:100,y:100,yaw:1,pitch:.2}),'no interior restoration');
 check(!restoreView(d,'phase1',{...walk,x:NaN}),'nonfinite');
 check(!restoreView(d,'phase1',{...walk,pitch:2}),'pitch');
}
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
let n=0;verify(read('../twin/data/twin.json'),read('../contract.json'),(ok,msg)=>{assert.ok(ok,msg);n++});console.log(n+' geographic assertions passed');
