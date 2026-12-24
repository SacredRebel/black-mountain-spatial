import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {createInput} from '../twin/play/index.mjs';

// Source-level regression tests for the actual inline twin handlers.
// No GPU, DOM, physical controller or headset is exercised by these tests.
const source=readFileSync(new URL('../twin/index.html',import.meta.url),'utf8');
function extract(name){
  const start=source.indexOf('function '+name+'(');
  assert.ok(start>=0,name);
  if(name==='clearDoor'||name==='pads') return source.slice(start,source.indexOf('\n',start));
  const end=source.indexOf('\n}',start);
  assert.ok(end>start,name);
  return source.slice(start,end+2);
}
const functions=['local','doorAt','beside','applyScenario','enterBuilding','resetInput','interruptWalk','clearDoor','startWalk','pads','setStroll'].map(extract).join('\n');
const stubs=`
const play=createInput({target:{addEventListener(){}}}),keys=play.keys,joy=play.stick; keys.KeyW=true; Object.assign(joy,{id:9,x:1,y:1});
let touchy=true, gate={show(){}}, scenIdx=1, inside=null, floorN=0, nearDoor=null, down={},mode='walk',guide=null,walkPos={},yaw=0,pitch=0;
let studySession=null; const leaveStudy=()=>{studySession=null;};
const SCN=['existing','phase1','phase2'];
const b={scenario:'phase1',enterable:true,g:{visible:true,add(){}},det:{},rot:0,d:10,pad_z:0,x:0,y:0};
const T={buildings:[b],drives:[],scenarios:SCN.map(name=>({name}))};
const elements={};const $=id=>elements[id]??=({style:{display:''},classList:{add(){},remove(){}},firstChild:{style:{}},setAttribute(){}});
const vel={x:0,y:0},nature={refresh(){}},showBench=()=>{},meshAt=()=>0,groundAt=()=>({z:0});let face=0,phase=0,speed=0,arm=0,walked=0,lookedAt=0,flown=false;
const document={querySelectorAll(){return []}},batchMeshes=[];
const fmt=x=>x,say=()=>{};
const L={},ARRIVAL=[50,60,0],ranchHas=(L,x,y)=>x<100;   // the stub ranch is everything west of x=100
const esc=x=>x,scenarioTitle=x=>x.name,inScen=b=>SCN.indexOf(b.scenario)<=scenIdx;
let exited=0,entered=0,opened=null;
const isWorldsLink=()=>true,open=url=>{opened=url;};
const endPreview=()=>{},regions=null,TODAY_NOTE='';
const exitBuilding=()=>{exited++;inside=null;floorN=0};
const NEW=false,hide=()=>{entered++},renderFloor=()=>{},inspectBuilding=()=>{},setMode=m=>mode=m,placeTrees=()=>{},redrawOverlay=()=>{},renderMetrics=()=>{},hAt=()=>0;
`;
function verify(name,body){test(name,()=>assert.equal(new Function('createInput',stubs+functions+'\n'+body)(createInput),true));}
verify('hidden building entry blocked','scenIdx=0;enterBuilding(b);return entered===0&&inside===null;');
verify('a place with real rooms of its own opens those, not the box interior','b.model={row:{walkable:true,worlds:"its page"}};enterBuilding(b);return opened==="its page"&&entered===0&&inside===null;');
verify('visible building entry allowed','enterBuilding(b);return entered===1&&inside===b;');
verify('scenario rollback clears active interior','inside=b;floorN=1;nearDoor=b;applyScenario(0);return exited===1&&inside===null&&floorN===0&&nearDoor===null&&b.g.visible===false;');
verify('invalid scenario ignored','applyScenario(99);return scenIdx===1&&b.g.visible===true;');
verify('interruption clears held movement','play.press("jump");resetInput();const a=play.frame(0,1/60);return keys.KeyW===false&&joy.id===null&&joy.x===0&&joy.y===0&&down===null&&a.move.y===0&&!a.jump;');
verify('a guided walk that ends shows the Jump button again on a phone',`T.walk_route={p:[[0,0],[10,0]]};walkPos={x:1,y:0};setStroll(true);const hid=$('jumpb').style.display==='none';setStroll(false);return hid&&$('jumpb').style.display==='block'&&$('camb').style.display==='block';`);
verify('guided movement stops on interruption','mode="guide";guide={i:1};interruptWalk();return mode==="walk"&&guide===null&&keys.KeyW===false;');
verify('stroll starts on the nearest point of the path and not far from it',`T.walk_route={p:[[0,0],[10,0],[20,0]]};walkPos={x:11,y:3};setStroll(true);const near=mode==="guide"&&guide.i===1;setStroll(false);walkPos={x:11,y:90};setStroll(true);return near&&mode==="walk"&&guide===null;`);
verify('startWalk clears previous interior','inside=b;floorN=1;startWalk(2,3);return inside===null&&floorN===0&&walkPos.x===2&&walkPos.y===3;');
verify('a walk asked for off the ranch starts at the arrival','startWalk(500,3);return walkPos.x===50&&walkPos.y===60;');
