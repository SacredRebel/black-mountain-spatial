import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {L59,architectureContext,captureReturn,resolveReturn} from '../twin/l59-map-context.mjs';
function verify(t,registry,architectureContext,captureReturn,resolveReturn,check){
 check(registry.concepts.length===34,"concepts");check(registry.types.length===38,"types");check(registry.types.flatMap(x=>x.instances).length===58,"instances");check(new Set(registry.types.flatMap(x=>x.instances)).size===58,"unique");check(t.buildings.length===199,"spatial");check(registry.types.filter(x=>x.unplaced).length===3,"unplaced");check(registry.types.filter(x=>x.alternative).length===1,"alternative");
 for(const b of t.buildings){const a=architectureContext(b,registry);check(a.identityStatus==="unassigned"&&a.objectId===b.id,"unassigned "+b.id);const snap=captureReturn(t,b.scenario,b.id);check(snap&&resolveReturn(t,b.scenario,snap)?.id===b.id,"return "+b.id);check(resolveReturn(t,"existing",snap)===null,"phase "+b.id);}
 const snap=captureReturn(t,"phase1","b001");check(resolveReturn(t,"phase1",{...snap,x:snap.x+1})===null,"tampered");check(captureReturn(t,"phase1","fake")===null,"unknown");
}
const bundle=JSON.parse(readFileSync(new URL('../twin/data/twin.json',import.meta.url),'utf8'));
verify(bundle,L59,architectureContext,captureReturn,resolveReturn,(ok,msg)=>assert.ok(ok,msg));
