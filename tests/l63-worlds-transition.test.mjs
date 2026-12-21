import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {visibleTwinBuilding,worldsDestination,resolveWorldsReturn} from '../twin/worlds-transition.mjs';
function verify(d,visibleTwinBuilding,worldsDestination,resolveWorldsReturn,check){
 for(const b of d.buildings){
  check(visibleTwinBuilding(d,b.scenario,b.id)===b,'visible '+b.id);
  for(const mode of ['inspect','walk','inside']){
   check(worldsDestination(d,b.scenario,b.id,mode)==='https://lemuria-worlds.vercel.app/worlds/black-mountain?twin='+b.id+'&phase='+b.scenario+'&type='+b.type+'&from='+(mode==='inside'&&!b.enterable?'inspect':mode),'out '+b.id+' '+mode);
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
verify(data,visibleTwinBuilding,worldsDestination,resolveWorldsReturn,(ok,msg)=>assert.ok(ok,msg));
