// M2: one Places collection. Every one of the 128 real buildings found, reached and entered in at most three taps;
// Today shows nothing planned; the small card over the land; pictures at 375 and 1366 px.
import * as ui from './ui.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE;
if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const root=process.cwd(); mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.css':'text/css','.woff2':'font/woff2','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary'};
const server=createServer((req,res)=>{ try{ let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname); if(path.endsWith('/'))path+='index.html';
  const file=resolve(root,'.'+path); if(!file.startsWith(root+'/')||!statSync(file).isFile())throw 0; res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream'}); res.end(readFileSync(file)); }catch{ res.writeHead(404); res.end(); } });
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port;
const shot=async(page,file)=>{ await page.screenshot({path:join(out,file),timeout:90000}).catch(()=>{}); if (process.env.LOG_PICTURES){ const buf=await page.screenshot({type:'jpeg',quality:55,timeout:90000}).catch(()=>null); if (buf) console.log(`PICTURE ${file} ${buf.toString('base64')}`); } };
const problems=[], REAL=128;   // 119 kept here, and nine of Mark's homes that the map asks the live Lemuria Worlds for: without them this check would be about the drawings in their place

const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{
 for (const [w,h,touch] of [[375,812,true],[1366,768,false]]){
  const context=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch}), page=await context.newPage(), errors=[], name=String(w);
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
  try{
   await page.goto(base+'/twin/'); await page.waitForFunction(()=>!!window.__twin,null,{timeout:120000});
   await page.evaluate(()=>window.__twin.conceptsReady); await page.waitForFunction(()=>window.__twin.collection.length>0,null,{timeout:120000});
   await ui.ready(page);
   // Map, Places: every place is in the list, and each district can be chosen.
   await ui.show(page,'map','places'); const list=new Set((await ui.allRows(page)).map(r=>r.id));
   const listed=await page.evaluate(ids=>{ const col=window.__twin.collection, has=new Set(ids); return {all:col.length, shown:col.filter(i=>has.has(i.id)).length, real:col.filter(i=>i.modelled).length, realShown:col.filter(i=>i.modelled&&has.has(i.id)).length, districts:window.__twin.menu.menu.root.querySelectorAll('main select option').length-1}; },[...list]);
   assert.equal(listed.real,REAL,JSON.stringify(listed)); assert.equal(listed.realShown,REAL,JSON.stringify(listed)); assert.equal(listed.shown,listed.all,JSON.stringify(listed)); assert.ok(listed.districts>=15,JSON.stringify(listed));
   await shot(page,`m2-${name}-places.png`);
   // every real building: its card leads inside
   const noWalk=await page.evaluate(()=>{ const t=window.__twin, bad=[]; for (const it of t.collection.filter(i=>i.modelled)){ t.menu.place(it.ids[0]); if (![...t.menu.menu.root.querySelectorAll('#detail button')].some(b=>/Go inside/.test(b.textContent))) bad.push(it.id+' '+it.name); } return bad; });
   assert.deepEqual(noWalk,[],'every real building can be walked into');
   // one place: its card, and what is known about it
   await ui.find(page,'temple of sound'); await ui.pick(page,(await ui.rows(page))[0].id); await ui.card(page,/Temple of Sound/); assert.match(await ui.text(page,'#detail .tag'),/Concept/);
   await page.waitForTimeout(2500); await shot(page,`m2-${name}-card.png`);
   await ui.press(page,'Details'); await page.waitForFunction(()=>/Temple of Sound/.test(document.querySelector('#b-ins').textContent)); assert.equal(await page.locator('#b-ins').isVisible(),true);
   // kinds
   await ui.find(page,''); await page.locator('#menu [data-chip="farm"]').evaluate(e=>e.click()); await page.waitForTimeout(300); const farm=(await ui.allRows(page)).map(r=>r.id); assert.ok(farm.length>0); assert.ok(await page.evaluate(ids=>ids.every(id=>window.__twin.collection.find(i=>i.id===id)?.kind==='farm'),farm));
   await page.locator('#menu [data-chip=""]').evaluate(e=>e.click());
   // Today: nothing planned in the list or the search
   await ui.land(page,'today'); const now=(await ui.allRows(page)).map(r=>r.id), today=await page.evaluate(ids=>window.__twin.collection.filter(i=>i.phase>0&&ids.includes(i.id)).length,now);
   assert.equal(today,0); await ui.find(page,'temple'); assert.equal((await ui.rows(page)).length,0);
   await shot(page,`m2-${name}-today.png`);
   assert.deepEqual(errors,[]);
   console.log(name,'passed',JSON.stringify(listed));
  }catch(e){ problems.push(`${name}px: ${e.message.slice(0,600)}`); await shot(page,`m2-${name}-failed.png`); } finally { await context.close(); }
 }
} finally { await browser.close(); server.close(); }
assert.deepEqual(problems,[],problems.join('\n'));
