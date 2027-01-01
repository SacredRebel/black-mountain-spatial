// M3: walk in without leaving. The moment (fade with the name), the hand-over to Lemuria Worlds when the map is in its frame,
// the same-tab link when the map is alone, the portals, and coming back out of the same arch facing out.
import * as ui from './ui.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFileSync,statSync,mkdirSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE;
if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const root=process.cwd(); mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.css':'text/css','.woff2':'font/woff2','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary','.bin':'application/octet-stream'};
const MAP='https://black-mountain-spatial.vercel.app', WORLDS='https://worlds.lemuria.life';
const shot=async(page,file)=>{ await page.screenshot({path:join(out,file),timeout:90000}).catch(()=>{}); if (process.env.LOG_PICTURES){ const buf=await page.screenshot({type:'jpeg',quality:55,timeout:90000}).catch(()=>null); if (buf) console.log(`PICTURE ${file} ${buf.toString('base64')}`); } };
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const problems=[];
try{
 const context=await browser.newContext({viewport:{width:1366,height:768}}), errors=[];
 // the map is served under its own address from this checkout; a stand-in Lemuria Worlds page frames it and answers the hand-over
 await context.route(MAP+'/**', route=>{ try{ let p=decodeURIComponent(new URL(route.request().url()).pathname); if(p.endsWith('/'))p+='index.html'; const f=resolve(root,'.'+p); if(!f.startsWith(root+'/')||!statSync(f).isFile())throw 0; return route.fulfill({body:readFileSync(f),contentType:types[extname(f)]||'application/octet-stream'}); }catch{ return route.fulfill({status:404,body:''}); } });
 await context.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
 await context.route(WORLDS+'/harness', route=>route.fulfill({contentType:'text/html', body:`<!doctype html><body style="margin:0"><iframe id="m" src="${MAP}/twin/" style="border:0;width:100vw;height:100vh"></iframe><script>
   window.got=[]; addEventListener('message',e=>{ if(e.origin!=='${MAP}'||e.data?.type!=='lemuria:open')return; window.got.push(e.data); e.source.postMessage({type:'lemuria:open-ack',path:e.data.path},e.origin); });</script>`}));
 await context.addInitScript(()=>{ window.__opened=[]; window.open=(u,t)=>{ window.__opened.push([String(u),t]); return null; }; });
 const page=await context.newPage(); page.on('pageerror',e=>errors.push(e.message)); /* looked at by the clock, not by drawn pictures: a slow machine may draw none for half a minute after the land has come */ { const wait=page.waitForFunction.bind(page); page.waitForFunction=(f,v,o)=>wait(f,v,{polling:100,...o}); }
 const ready=async(f)=>{ await f.waitForFunction(()=>!!window.__twin,null,{timeout:120000}); await f.evaluate(()=>window.__twin.conceptsReady); await f.waitForFunction(()=>window.__twin.portals.length===5&&window.__twin.collection.length>0,null,{timeout:120000}); };
 try{
  // 1. alone: the portals, the card, the fade and the same-tab link
  await page.goto(MAP+'/twin/'); await ready(page); await ui.ready(page);
  await ui.show(page,'worlds'); const doors=await ui.rows(page); for (const id of await page.evaluate(()=>window.__twin.portals.map(p=>p.id))) assert.ok(doors.some(r=>r.id===id),id); await ui.show(page,'worlds',null,'skysea'); await page.waitForFunction(()=>{ const m=window.__twin.menu.menu; return m.chosen==='skysea'&&/Skysea/.test(m.root.querySelector('main [aria-selected="true"]')?.textContent||''); },null,{timeout:30000}); await page.waitForTimeout(2200); await shot(page,'m3-portal-card.png');
  await page.evaluate(()=>{ const m=window.__twin.menu.menu; [...m.root.querySelectorAll('#detail .btn, #foot [data-enter]')][0].click(); }); await page.waitForFunction(()=>window.__twin.menu.menu.root.querySelector('.gate p'),null,{timeout:60000,polling:50}); assert.match(await ui.text(page,'.gate p'),/Skysea/); await page.waitForFunction(()=>window.__opened.length>0,null,{timeout:60000});
  let [url,target]=await page.evaluate(()=>window.__opened.at(-1)); assert.equal(url.replace(/&set=[\w-]+$/,''),WORLDS_SKYSEA()); /* set: what the player chose, once there is something to carry along */ assert.equal(target,'_top');
  function WORLDS_SKYSEA(){ return 'https://worlds.lemuria.life/worlds/skysea?from=black-mountain&portal=skysea'; }
  // 2. walking through an arch takes you in
  await page.reload(); await ready(page);
  await page.evaluate(()=>{ const t=window.__twin, p=t.portals.find(q=>q.id==='sanctuary'), a=p.heading*Math.PI/180; t.startWalk(p.x-Math.sin(a)*3,p.y-Math.cos(a)*3,p.heading); });
  await page.waitForTimeout(800); await shot(page,'m3-portal-near.png');
  // The map counts a step from one picture to the next. Where none was drawn before the arch yet, the step is no walk through: back in front, and once more.
  for (let n=0;;n++){ await page.evaluate(()=>{ const t=window.__twin, p=t.portals.find(q=>q.id==='sanctuary'), a=p.heading*Math.PI/180, w=t.walkPos; w.x=p.x+Math.sin(a)*.6; w.y=p.y+Math.cos(a)*.6; });
   try{ await page.waitForFunction(()=>window.__opened.length||window.__twin.menu.menu.root.querySelector('.gate'),null,{timeout:15000}); break; }catch(e){ if (n===4) throw e; await page.evaluate(()=>{ const t=window.__twin, p=t.portals.find(q=>q.id==='sanctuary'), a=p.heading*Math.PI/180; t.startWalk(p.x-Math.sin(a)*3,p.y-Math.cos(a)*3,p.heading); }); await page.waitForTimeout(3000); } }
  await page.waitForFunction(()=>window.__opened.some(([u])=>/\/sanctuary\?from=black-mountain&portal=sanctuary(&set=[\w-]+)?$/.test(u)),null,{timeout:60000});
  // 3. coming back: out of the same arch, facing out
  await page.goto(MAP+'/twin/?portal=sanctuary'); await ready(page); await page.waitForFunction(()=>window.__twinArrival?.portal==='sanctuary',null,{timeout:60000});
  const back=await page.evaluate(()=>{ const t=window.__twin, p=t.portals.find(q=>q.id==='sanctuary'); return {mode:t.mode, d:Math.hypot(t.walkPos.x-p.x,t.walkPos.y-p.y), along:(t.walkPos.x-p.x)*Math.sin(p.heading*Math.PI/180)+(t.walkPos.y-p.y)*Math.cos(p.heading*Math.PI/180)}; });
  assert.equal(back.mode,'walk'); assert.ok(back.d>2.5&&back.d<5&&back.along<0,JSON.stringify(back));
  await page.waitForTimeout(1500); await shot(page,'m3-portal-back.png');
  // 4. a building drawn with its own rooms: you stand on its floor, between its walls; a plain box: the fade, then its rooms in the map
  await page.evaluate(()=>{ const t=window.__twin; t.setMode('fly'); t.walkIn(t.T.buildings.find(b=>b.id==='b029')); });
  await page.waitForFunction(()=>{ const t=window.__twin, b=t.T.buildings.find(q=>q.id==='b029'), dx=t.walkPos.x-b.x, dy=t.walkPos.y-b.y, r=b.rot||0, u=dx*Math.cos(r)+dy*Math.sin(r), v=dy*Math.cos(r)-dx*Math.sin(r); return t.mode==='walk'&&Math.abs(u)<b.model.w/2&&Math.abs(v)<b.model.d/2&&t.walkPos.z>b.pad_z; },null,{timeout:60000});
  const box=await page.evaluate(()=>{ const t=window.__twin, b=t.T.buildings.find(q=>!q.model&&!q.floors&&!t.ownInside(q)); if(b){ t.setMode('fly'); t.walkIn(b); } return b?.id; });
  if (box) await page.waitForFunction(id=>window.__twin.mode==='walk'&&window.__twin.within?.id===id,box,{timeout:60000}); else console.log('no box building left to enter');
  // 5. a building with real rooms in Lemuria Worlds, the map alone: the same tab
  await page.evaluate(()=>{ const t=window.__twin; t.setMode('fly'); t.walkIn(t.placed.find(b=>b.id==='s-l66-mw-02')); });
  await page.waitForFunction(()=>window.__opened.some(([u,t])=>/^https:\/\/worlds\.lemuria\.life\//.test(u)&&t==='_top'),null,{timeout:60000});
  assert.deepEqual(errors,[]); console.log('alone passed');
  // 6. inside Lemuria Worlds: the map asks the game, which answers; nothing is opened by the map itself
  await page.goto(WORLDS+'/harness'); const frame=page.frames().find(f=>f.url().startsWith(MAP)); await ready(frame);
  await frame.evaluate(()=>{ window.__opened.length=0; window.__twin.goPortal(window.__twin.portals.find(q=>q.id==='future-earth')); });
  await page.waitForFunction(()=>window.got.length>0,null,{timeout:60000});
  const got=await page.evaluate(()=>window.got[0]);
  assert.deepEqual(got,{type:'lemuria:open',v:1,path:'/worlds/future-earth?from=black-mountain&portal=future-earth',from:{map:'black-mountain',portal:'future-earth',x:got.from.x,y:got.from.y,heading:got.from.heading}});
  await page.waitForTimeout(1200); assert.deepEqual(await frame.evaluate(()=>window.__opened),[],'the game opened it; the map did not follow a link');
  await frame.waitForFunction(()=>!window.__twin.menu.menu.root.querySelector('.gate'),null,{timeout:10000});   // the portal closes once the game has it
  console.log('framed passed', JSON.stringify(got));
  assert.deepEqual(errors,[]);
 }catch(e){ problems.push(e.message.slice(0,700)); await shot(page,'m3-failed.png'); }
 await context.close();
} finally { await browser.close(); }
assert.deepEqual(problems,[],problems.join('\n'));
