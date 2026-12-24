// Q2: getting the walk ready is spread over many short pictures and leaves everything as it was.
import test from 'node:test';
import assert from 'node:assert/strict';
import {warmUp,queueOf,nextCount,roomFor} from '../twin/warm.mjs';
globalThis.innerWidth??=800; globalThis.innerHeight??=600;
const layers=()=>({mask:1,set(n){this.mask=1<<n;},enable(n){this.mask|=1<<n;}});
const thing=(m,extra={})=>({isMesh:true,type:'Mesh',material:{uuid:m},geometry:{attributes:{position:1},index:{}},layers:layers(),visible:true,frustumCulled:true,...extra});
function stage(list,cost=()=>10){ let t=0; const drawn=[], shots=[], scene={traverse(f){ f(light); list.forEach(f); }}, light={isLight:true,layers:layers()}, camera={layers:layers()};
  const renderer={shadowMap:{},domElement:{clientWidth:800,clientHeight:600},compileAsync:async()=>{},setScissorTest(){},setScissor(...a){ shots.push(a); },render(){ const on=list.filter(o=>o.visible&&(o.layers.mask&camera.layers.mask)&&(function up(p){ return !p||p.visible&&up(p.parent); })(o.parent)); assert.ok(light.layers.mask&camera.layers.mask,'the lights stay on'); drawn.push(on); t+=cost(on); }};
  return {scene,camera,renderer,drawn,shots,now:()=>t,rest:async()=>{ t+=16; },light}; }
test('one of each kind comes first, the rest only where the walk shows them',()=>{ const a=thing('x'), b=thing('x'), c=thing('y'), d=thing('x',{isInstancedMesh:true}); const q=queueOf([a,b,c,d],o=>o===b); assert.deepEqual(q.first,[a,c,d]); assert.deepEqual(q.rest,[b]); assert.deepEqual(queueOf([a,b]).rest,[]); });
test('no hidden picture takes much longer than allowed',()=>{ assert.equal(nextCount(8,300,60),1); assert.equal(nextCount(8,10,60),16); assert.equal(nextCount(8,60,60),8); assert.equal(nextCount(24,1,60),24); });
test('where every small picture is slow, more goes into each, so that it does come to an end',async()=>{ assert.equal(roomFor(60,4),60); assert.equal(roomFor(60,50),150); assert.equal(roomFor(60,900),250); assert.equal(roomFor(400,300),400);
  const list=Array.from({length:200},(_,i)=>thing('m'+i)), s=stage(list,()=>110); assert.equal(await warmUp({...s,things:list,go:()=>true}),true); assert.ok(s.drawn.length<40,s.drawn.length+' pictures for 200 things'); });
test('everything is drawn once and put back as it was',async()=>{ const off={visible:false,parent:null}, list=[thing('a',{parent:off}),thing('b',{visible:false}),thing('c',{isInstancedMesh:true,count:0}),...Array.from({length:30},(_,i)=>thing('m'+i))], s=stage(list), before=JSON.stringify(list.map(o=>[o.layers.mask,o.visible,o.count,o.frustumCulled]));
  assert.equal(await warmUp({...s,things:list,go:()=>true}),true); assert.deepEqual(new Set(s.drawn.flat()),new Set(list)); assert.ok(s.drawn.length>3); assert.equal(JSON.stringify(list.map(o=>[o.layers.mask,o.visible,o.count,o.frustumCulled])),before); assert.equal(off.visible,false); assert.equal(s.camera.layers.mask,1); assert.deepEqual(s.shots.at(-1),[0,0,800,600]); });
test('it stops when someone starts to walk',async()=>{ const list=Array.from({length:20},(_,i)=>thing('m'+i)), s=stage(list,()=>100); let n=0; assert.equal(await warmUp({...s,things:list,go:()=>++n<8}),false); assert.ok(s.drawn.length<8); });
test('the real shadow pictures are not touched, and an update that was due stays due',async()=>{ const real={name:'real',clone:()=>({setSize(){},dispose(){ this.gone=true; }})}, list=[thing('a'),thing('b')], s=stage(list); Object.assign(s.light,{castShadow:true,shadow:{map:real}}); const during=[], draw=s.renderer.render; s.renderer.render=()=>{ during.push(s.light.shadow.map); draw(); };
  for (const due of [false,true]){ s.renderer.shadowMap.needsUpdate=due; await warmUp({...s,things:list,go:()=>true}); assert.equal(s.renderer.shadowMap.needsUpdate,due); assert.equal(s.light.shadow.map,real); } assert.ok(during.length&&during.every(m=>m!==real&&m.gone)); });
test('with a hidden picture the screen is left alone',async()=>{ const list=[thing('a'),thing('b')], s=stage(list), to=[]; let gone=0; s.renderer.setRenderTarget=t=>to.push(t); s.renderer.setScissorTest=s.renderer.setScissor=()=>assert.fail('the screen was touched');
  const target={dispose(){ gone++; }}; assert.equal(await warmUp({...s,things:list,go:()=>true,target}),true); assert.ok(to.length>=2); assert.ok(to.every((t,i)=>t===(i%2?null:target))); assert.equal(gone,1); });

test('the page waits for the graphics card beside the queue, not in it, and never for ever', async () => {
  const {drained} = await import('../twin/warm.mjs'); let asked = 0, freed = 0, flushed = 0;
  const gl = ready => ({SIGNALED:1, SYNC_STATUS:2, SYNC_GPU_COMMANDS_COMPLETE:3, fenceSync:() => ({}), flush:() => { flushed++; }, getSyncParameter:() => { asked++; return ready() ? 1 : 0; }, deleteSync:() => { freed++; }});
  await drained(gl(() => asked > 3)); assert.equal(asked, 4); assert.equal(freed, 1); assert.equal(flushed, 1);
  await drained(gl(() => false), {patience:20}); assert.equal(freed, 2);
  await drained(null); await drained({});
});

test('what is to be compiled is handed to the driver at once, also when no picture is drawn meanwhile', async () => {
  const list = [thing('a'), thing('b')], s = stage(list); let made = 0, given = 0;
  s.renderer.compileAsync = () => { made++; return new Promise(r => { const t = setInterval(() => { if (given >= made){ clearInterval(t); r(); } }, 1); }); };
  s.renderer.getContext = () => ({flush:() => { given = made; }}); const t0 = Date.now();
  assert.equal(await warmUp({...s, things:list, go:() => true, patience:3000}), true); assert.equal(made, 2); assert.ok(Date.now()-t0 < 2000);
});
