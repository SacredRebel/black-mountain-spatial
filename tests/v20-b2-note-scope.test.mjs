import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../twin/index.html',import.meta.url),'utf8');
const guard=source.match(/^function noteWriteAllowed.*$/m)?.[0];
assert.ok(guard);
const allowed=(active,request,epoch)=>new Function('let noteScope='+JSON.stringify(active)+',noteEpoch=3;'+guard+';return noteWriteAllowed('+JSON.stringify(request)+','+epoch+');')();
for(const [name,active,requested,epoch,expected] of [
 ['local explicit write','local','local',3,true],
 ['shared explicit write','shared','shared',3,true],
 ['connecting denied','connecting','connecting',3,false],
 ['unavailable denied','unavailable','unavailable',3,false],
 ['cross scope denied','shared','local',3,false],
 ['stale epoch denied','shared','shared',2,false]
])test(name,()=>assert.equal(allowed(active,requested,epoch),expected));
test('no automatic local upload',()=>{assert.ok(!source.includes('myItems=local; saveMine()'));assert.ok(!source.includes('const local = myItems'));});
test('shared context never loads local notes',()=>assert.ok(source.includes("if(noteScope==='local')try{ myItems = JSON.parse(localStorage.getItem('bmr-notes')")));
