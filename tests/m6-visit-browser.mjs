// M6: the whole visit. Load, first picture, frame time from the air and on foot, memory and data, before (BEFORE_ROOT, main)
// and here, at 1366 and 375 px, on software graphics. Then a full visit here: open, Today, Vision, find a place, walk in,
// walk out, take a world door, come back. Numbers on software graphics are slower than any real machine: compare the two sides.
import * as ui from './ui.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync,writeFileSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE, beforeRoot=process.env.BEFORE_ROOT;
if(!deps||!out||!beforeRoot)throw Error('PW_ROOT, SPATIAL_EVIDENCE and BEFORE_ROOT required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.css':'text/css','.woff2':'font/woff2','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary','.bin':'application/octet-stream'};
const serve=async root=>{ root=resolve(root); const s=createServer((req,res)=>{ try{ let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname); if(path.endsWith('/'))path+='index.html';
  const file=resolve(root,'.'+path); if(!file.startsWith(root+'/')||!statSync(file).isFile())throw 0; res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream'}); res.end(readFileSync(file)); }catch{ res.writeHead(404); res.end(); } });
  await new Promise(r=>s.listen(0,'127.0.0.1',r)); return {server:s, base:'http://127.0.0.1:'+s.address().port}; };
const sides={before:await serve(beforeRoot), here:await serve(process.cwd())};
const shot=async(page,file)=>{ await page.screenshot({path:join(out,file),timeout:90000}).catch(()=>{}); if (process.env.LOG_PICTURES){ const buf=await page.screenshot({type:'jpeg',quality:55,timeout:90000}).catch(()=>null); if (buf) console.log(`PICTURE ${file} ${buf.toString('base64')}`); } };
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-precise-memory-info']});
const newPage=async(W,H)=>{ const context=await browser.newContext({viewport:{width:W,height:H},isMobile:W<500,hasTouch:W<500}), page=await context.newPage(), errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await context.addInitScript(()=>{ try{ localStorage.setItem('bmr-notice','1'); }catch(e){}
    new PerformanceObserver(l=>{ for (const e of l.getEntries()) if (e.name==='first-picture') window.__firstPicture=e.startTime; }).observe({type:'mark',buffered:true});
    document.addEventListener('DOMContentLoaded',()=>{ const l=document.getElementById('loading'); if (!l) return; new MutationObserver(()=>{ if (l.style.display==='none' && !window.__firstPicture) window.__firstPicture=performance.now(); }).observe(l,{attributes:true,attributeFilter:['style']}); }); });
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
  return {context,page,errors}; };
const frames=(page,ms)=>page.evaluate(ms=>new Promise(r=>{ const s=[]; let p=null, tot=0; const t=now=>{ if(p!==null){ s.push(now-p); tot+=now-p; } p=now; if(tot<ms) requestAnimationFrame(t); else { s.sort((a,b)=>a-b); r({fps:+(1000*s.length/tot).toFixed(2), p95_ms:+s[Math.ceil(.95*s.length)-1].toFixed(1), frames:s.length}); } }; requestAnimationFrame(t); }),ms);
// on foot: just south of the world doors (twin/data/portals.v1.json), looking north at them, where the doors cost the most
const ARRIVAL=[5279.6,3290];
async function measure(side,W,H){
  const {context,page,errors}=await newPage(W,H), cdp=await context.newCDPSession(page); let bytes=0;
  await cdp.send('Network.enable'); await cdp.send('Performance.enable'); cdp.on('Network.loadingFinished',e=>{ bytes+=e.encodedDataLength||0; });
  await page.goto(sides[side].base+'/twin/'); await page.waitForFunction(()=>!!window.__twin && !!window.__firstPicture,null,{timeout:180000});
  const first=await page.evaluate(()=>Math.round(window.__firstPicture));
  await page.evaluate(()=>window.__twin.conceptsReady); await page.waitForTimeout(4000);
  const loaded=await page.evaluate(()=>Math.round(performance.now()));
  await page.evaluate(()=>{ try{ window.__twin.setMode('fly'); }catch(e){} }); await page.waitForTimeout(1500);
  const js=async(fn)=>{ const g=m=>Object.fromEntries(m.metrics.map(x=>[x.name,x.value])); const a=g(await cdp.send('Performance.getMetrics')), r=await fn(), b=g(await cdp.send('Performance.getMetrics')); r.script_ms_per_frame=+((b.ScriptDuration-a.ScriptDuration)*1000/Math.max(1,r.frames)).toFixed(2); r.task_ms_per_frame=+((b.TaskDuration-a.TaskDuration)*1000/Math.max(1,r.frames)).toFixed(2); return r; };
  const air=await js(()=>frames(page,12000)); const r1=await page.evaluate(()=>{ const i=window.__twin.renderer.info; return {draws:i.render.calls, tris:i.render.triangles}; });
  await page.evaluate(([x,y])=>window.__twin.startWalk(x,y,0),ARRIVAL); await page.waitForTimeout(3500);
  const foot=await js(()=>frames(page,12000));
  const mem=await page.evaluate(()=>{ const i=window.__twin.renderer.info; return {heap_mb:+((performance.memory?.usedJSHeapSize||0)/1048576).toFixed(1), geometries:i.memory.geometries, textures:i.memory.textures}; });
  const res={side,width:W,first_picture_ms:first,settled_ms:loaded,data_mb:+(bytes/1048576).toFixed(2),air,foot,...mem,air_draws:r1.draws,air_tris:r1.tris,errors:errors.length};
  await shot(page,`m6-${side}-${W}-foot.png`); await context.close(); return res;
}
const results=[];
const REPEATS=+(process.env.REPEATS||3), SIZES=[[375,812],[820,1180],[1366,768]];
for (const [W,H] of SIZES) for (let i=0;i<REPEATS;i++) for (const side of (i%2?['here','before']:['before','here'])){ const r=await measure(side,W,H); results.push(r); console.log('MEASURE',JSON.stringify(r)); }
const avg=(side,W,f)=>{ const v=results.filter(r=>r.side===side&&r.width===W).map(f); return v.reduce((a,b)=>a+b,0)/v.length; };
const summary=[];
for (const [W] of SIZES){ const row={width:W};
  for (const [k,f] of [['first_picture_ms',r=>r.first_picture_ms],['air_fps',r=>r.air.fps],['foot_fps',r=>r.foot.fps],['air_p95_ms',r=>r.air.p95_ms],['air_script_ms',r=>r.air.script_ms_per_frame],['foot_script_ms',r=>r.foot.script_ms_per_frame],['air_task_ms',r=>r.air.task_ms_per_frame],['foot_p95_ms',r=>r.foot.p95_ms],['heap_mb',r=>r.heap_mb],['data_mb',r=>r.data_mb],['textures',r=>r.textures],['geometries',r=>r.geometries],['air_draws',r=>r.air_draws]])
    row[k]={before:+avg('before',W,f).toFixed(2), here:+avg('here',W,f).toFixed(2)};
  summary.push(row); console.log('SUMMARY',JSON.stringify(row)); }
writeFileSync(join(out,'m6-measure.json'),JSON.stringify({results,summary},null,1));

// The whole visit, here, at both sizes
const problems=[];
for (const [W,H] of [[1366,768],[375,812]]){ const {context,page,errors}=await newPage(W,H); const step=[];
  try{
    await page.route('https://worlds.lemuria.life/**',route=>route.fulfill({contentType:'text/html',body:'<!doctype html><title>Lemuria Worlds stand-in</title><p>Lemuria Worlds</p>'}));
    await page.goto(sides.here.base+'/twin/'); await page.waitForFunction(()=>!!window.__twin,null,{timeout:180000}); await page.evaluate(()=>window.__twin.conceptsReady);
    await page.waitForFunction(()=>window.__twin.collection.length>0,null,{timeout:120000}); step.push('open'); await shot(page,`m6-visit-${W}-1-open.png`);
    await ui.ready(page); await ui.land(page,'today'); assert.equal(await ui.which(page),'today'); assert.equal(await page.evaluate(()=>window.__twin.placed.filter(b=>b.g?.visible&&b.site).length),0); step.push('today'); await shot(page,`m6-visit-${W}-2-today.png`);
    await ui.land(page,'vision'); assert.equal(await ui.which(page),'vision'); step.push('vision');
    await ui.find(page,'Oak Court'); await ui.pick(page,(await ui.rows(page))[0].id); await ui.card(page,/Oak Court/); step.push('find a place'); await shot(page,`m6-visit-${W}-3-place.png`);
    // walk in and out of a building whose rooms are on this map
    const id=await page.evaluate(()=>{ const t=window.__twin, b=t.T.buildings.find(b=>b.enterable&&!t.ownInside(b)&&b.scenario==='phase1'); t.menu.menu.show('hud'); t.walkIn(b); return b.id; });
    await page.waitForFunction(id=>window.__twin.within?.id===id,id,{timeout:30000}); await page.waitForTimeout(1500); step.push('walk in '+id); await shot(page,`m6-visit-${W}-4-inside.png`);
    const out1=page.locator('#menu #hud button').filter({hasText:'Step outside'}).first(); await out1.waitFor({state:'visible',timeout:30000}); await out1.evaluate(e=>e.click()); await page.waitForFunction(()=>!window.__twin.within,null,{timeout:10000}); step.push('walk out'); await shot(page,`m6-visit-${W}-5-outside.png`);
    // a world door: the map hands over to Lemuria Worlds (stand-in page), then Worlds sends the walker back through the same door
    await page.evaluate(()=>window.__twin.goPortal(window.__twin.portals.find(p=>p.id==='sanctuary')));
    await page.waitForURL(/worlds\.lemuria\.life/,{timeout:30000}); step.push('portal -> '+new URL(page.url()).pathname);
    await page.goto(sides.here.base+'/twin/?portal=sanctuary'); await page.waitForFunction(()=>window.__twinArrival?.portal==='sanctuary',null,{timeout:180000});
    step.push('back'); await page.waitForTimeout(2500); await shot(page,`m6-visit-${W}-6-back.png`);
    assert.deepEqual(errors,[]);
  }catch(e){ problems.push(W+' after '+step.join(' > ')+': '+e.message.slice(0,600)); await shot(page,`m6-visit-${W}-failed.png`); }
  console.log('VISIT',W,step.join(' > ')); await context.close(); }
await browser.close(); for (const s of Object.values(sides)) s.server.close();
assert.deepEqual(problems,[],problems.join('\n'));
console.log('m6 visit ok');
