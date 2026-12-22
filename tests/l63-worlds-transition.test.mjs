import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {worldsEntry,worldsReturn,WORLDS_ORIGIN} from '../twin/worlds-transition.mjs';
function verify(d,check){
 const phases=['phase1','phase2','phase3'];
 for(const b of d.buildings){
  for(const phase of phases){
   const visible=phases.indexOf(phase)>=phases.indexOf(b.scenario);
   const entry=worldsEntry(d,phase,b.id,'inside');
   const ret=worldsReturn(d,[['building',b.id],['scenario',phase],['enter','1']]);
   check(!!entry===visible,'entry visibility '+b.id+' '+phase);
   check(!!ret===visible,'return visibility '+b.id+' '+phase);
   if(visible){
    check(entry.twin===b.id&&entry.phase===phase&&entry.type===b.type&&entry.from===(b.enterable?'inside':'inspect'),'entry identity '+b.id);
    check(ret.building===b.id&&ret.scenario===phase&&ret.enter===!!b.enterable,'return identity '+b.id);
   }
  }
 }
 const good=[['building','b029'],['scenario','phase1']];
 check(worldsReturn(d,good)?.enter===false,'inspect only');
 check(worldsReturn(d,[...good,['enter','1']])?.enter===true,'inside');
 check(worldsEntry(d,'phase1','b029','walk')?.from==='walk','walk');
 check(worldsEntry(d,'phase1','b029','anything')?.from==='inspect','context fallback');
 check(!worldsReturn(d,[...good,['building','b001']]),'duplicate building');
 check(!worldsReturn(d,[...good,['scenario','phase2']]),'duplicate scenario');
 check(!worldsReturn(d,[...good,['enter','1'],['enter','1']]),'duplicate enter');
 check(!worldsReturn(d,[...good,['enter','true']]),'invalid enter');
 check(!worldsReturn(d,[...good,['map-object','b001']]),'mixed routes');
 check(!worldsReturn(d,[['building','b9999'],['scenario','phase1']]),'unknown');
 check(!worldsReturn(d,[['building','b105'],['scenario','phase1']]),'future phase');
 check(!worldsReturn(d,[['building','b029'],['scenario','existing']]),'recorded landscape');
 check(!worldsReturn({...d,id:'other'},good),'foreign pack');
 check(!worldsEntry({...d,id:'other'},'phase1','b029','inside'),'foreign entry');
 check(!worldsEntry(d,'phase1','https://bad.example','inside'),'invalid id');
 check(WORLDS_ORIGIN==='https://lemuria-worlds.vercel.app','fixed origin');
}
const d=JSON.parse(readFileSync(new URL('../twin/data/twin.json',import.meta.url),'utf8'));
let n=0;verify(d,(ok,msg)=>{assert.ok(ok,msg);n++});console.log(n+' Worlds transition assertions passed');
