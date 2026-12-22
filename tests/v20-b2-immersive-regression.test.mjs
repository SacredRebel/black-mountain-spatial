import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

// Source-level regression tests for the actual inline twin handlers.
// No GPU, DOM, physical controller or headset is exercised by these tests.
const source=readFileSync(new URL('../twin/index.html',import.meta.url),'utf8');
function extract(name){
  const start=source.indexOf('function '+name+'(');
  assert.ok(start>=0,name);
  if(name==='clearDoor'||name==='restJoy') return source.slice(start,source.indexOf('\n',start));
  const end=source.indexOf('\n}',start);
  assert.ok(end>start,name);
  return source.slice(start,end+2);
}
const functions=['applyScenario','enterBuilding','resetInput','interruptWalk','clearDoor','startWalk','restJoy','setStroll'].map(extract).join('\n');
const stubs=`
let scenIdx=1, inside=null, floorN=0, nearDoor=null, drag={},down={},keys={KeyW:true},joy={id:9,x:1,y:1},mode='walk',guide=null,walkPos={},yaw=0,pitch=0;
let studySession=null; const leaveStudy=()=>{studySession=null;};
const SCN=['existing','phase1','phase2'];
const b={scenario:'phase1',enterable:true,g:{visible:true,add(){}},det:{},rot:0,d:10,pad_z:0,x:0,y:0};
const T={buildings:[b],drives:[],scenarios:SCN.map(name=>({name}))};
const elements={};const $=id=>elements[id]??=({style:{},classList:{add(){},remove(){}},firstChild:{style:{}},setAttribute(){}});
const vel={x:0,y:0},nature={refresh(){}},showBench=()=>{},meshAt=()=>0,groundAt=()=>({z:0});let face=0,phase=0,speed=0,arm=0,walked=0,lookedAt=0,flown=false;
const document={querySelectorAll(){return []}},batchMeshes=[];
const fmt=x=>x,say=()=>{};
const L={},ARRIVAL=[50,60,0],ranchHas=(L,x,y)=>x<100;   // the stub ranch is everything west of x=100
const esc=x=>x,scenarioTitle=x=>x.name,inScen=b=>SCN.indexOf(b.scenario)<=scenIdx;
let exited=0,entered=0;
const endPreview=()=>{},regions=null,TODAY_NOTE='';
const exitBuilding=()=>{exited++;inside=null;floorN=0};
const hide=()=>{entered++},renderFloor=()=>{},inspectBuilding=()=>{},setMode=m=>mode=m,placeTrees=()=>{},redrawOverlay=()=>{},renderMetrics=()=>{},hAt=()=>0;
`;
function verify(name,body){test(name,()=>assert.equal(new Function(stubs+functions+'\n'+body)(),true));}
verify('hidden building entry blocked','scenIdx=0;enterBuilding(b);return entered===0&&inside===null;');
verify('visible building entry allowed','enterBuilding(b);return entered===1&&inside===b;');
verify('scenario rollback clears active interior','inside=b;floorN=1;nearDoor=b;applyScenario(0);return exited===1&&inside===null&&floorN===0&&nearDoor===null&&b.g.visible===false;');
verify('invalid scenario ignored','applyScenario(99);return scenIdx===1&&b.g.visible===true;');
verify('interruption clears held movement','resetInput();return keys.KeyW===false&&joy.id===null&&joy.x===0&&joy.y===0&&drag===null&&down===null;');
verify('guided movement stops on interruption','mode="guide";guide={i:1};interruptWalk();return mode==="walk"&&guide===null&&keys.KeyW===false;');
verify('stroll starts on the nearest point of the path and not far from it',`T.walk_route={p:[[0,0],[10,0],[20,0]]};walkPos={x:11,y:3};setStroll(true);const near=mode==="guide"&&guide.i===1;setStroll(false);walkPos={x:11,y:90};setStroll(true);return near&&mode==="walk"&&guide===null;`);
verify('startWalk clears previous interior','inside=b;floorN=1;startWalk(2,3);return inside===null&&floorN===0&&walkPos.x===2&&walkPos.y===3;');
verify('a walk asked for off the ranch starts at the arrival','startWalk(500,3);return walkPos.x===50&&walkPos.y===60;');
