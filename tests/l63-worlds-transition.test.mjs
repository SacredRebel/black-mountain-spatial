import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {worldsEntry,worldsReturn,WORLDS_ORIGIN,WORLDS_ORIGINS,isWorldsLink} from '../twin/worlds-transition.mjs';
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
 check(WORLDS_ORIGIN==='https://worlds.lemuria.life','fixed origin');
 check(WORLDS_ORIGINS.join()==='https://worlds.lemuria.life,https://lemuria-worlds.vercel.app','both addresses, no other');
 for(const o of WORLDS_ORIGINS)check(isWorldsLink(o+'/worlds/sacred?building=x'),'link '+o);
 for(const u of ['https://worlds.lemuria.life.bad.example/worlds/','http://worlds.lemuria.life/worlds/','javascript:1','/worlds/',undefined])check(!isWorldsLink(u),'not a Worlds link '+u);
}
const d=JSON.parse(readFileSync(new URL('../twin/data/twin.json',import.meta.url),'utf8'));
let n=0;verify(d,(ok,msg)=>{assert.ok(ok,msg);n++});console.log(n+' Worlds transition assertions passed');
import {visibleTwinBuilding,worldsDestination,resolveWorldsReturn} from '../twin/worlds-transition.mjs';
function verifyReciprocal(d,visibleTwinBuilding,worldsDestination,resolveWorldsReturn,check){
 for(const b of d.buildings){
  check(visibleTwinBuilding(d,b.scenario,b.id)===b,'visible '+b.id);
  for(const mode of ['inspect','walk','inside']){
   check(worldsDestination(d,b.scenario,b.id,mode)==='https://worlds.lemuria.life/worlds/black-mountain?twin='+b.id+'&phase='+b.scenario+'&type='+b.type+'&from='+(mode==='inside'&&!b.enterable?'inspect':mode),'out '+b.id+' '+mode);
  }
  check(resolveWorldsReturn(d,'?building='+b.id+'&scenario='+b.scenario+'&enter=1')?.enter===Boolean(b.enterable),'return '+b.id);
  check(resolveWorldsReturn(d,'?building='+b.id+'&scenario=existing')===null,'hidden '+b.id);
 }
 for(const q of ['?building=b001&building=b002&scenario=phase1','?building=b001&scenario=phase1&scenario=phase2','?building=b001&scenario=phase1&enter=1&enter=1','?building=b001&scenario=phase1&enter=0','?building=b9999&scenario=phase3','?building=b001&scenario=phase1&return=https://example.org','?building=b001&scenario=phase1&map-object=b002','?building=b001&scenario=bogus','?building=b001&scenario=phase1&token=secret'])check(resolveWorldsReturn(d,q)===null,'reject '+q);
 check(worldsDestination(d,'phase1','b001','inspect','#token=secret').endsWith('from=inspect'),'no token');
 check(worldsDestination(d,'phase1','b001','inspect','#character=abc').endsWith('#character=abc'),'appearance transport');
 check(worldsDestination(d,'phase1','b001','evil')===null,'context');
 check(worldsDestination(d,'existing','b001','inspect')===null,'hidden outgoing');
 check(resolveWorldsReturn(d,'?building=b001&scenario=phase3')?.scenario==='phase3','cumulative scenario');
}
const data=JSON.parse(readFileSync(new URL('../twin/data/twin.json',import.meta.url),'utf8'));
verifyReciprocal(data,visibleTwinBuilding,worldsDestination,resolveWorldsReturn,(ok,msg)=>assert.ok(ok,msg));
