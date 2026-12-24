// M2: one Places collection. Every one of the 116 real buildings found, reached and entered in at most three taps;
// Today shows nothing planned; the small card over the land; pictures at 375 and 1366 px.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE;
if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const root=process.cwd(); mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary'};
const server=createServer((req,res)=>{ try{ let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname); if(path.endsWith('/'))path+='index.html';
  const file=resolve(root,'.'+path); if(!file.startsWith(root+'/')||!statSync(file).isFile())throw 0; res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream'}); res.end(readFileSync(file)); }catch{ res.writeHead(404); res.end(); } });
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port;
const shot=async(page,file)=>{ await page.screenshot({path:join(out,file),timeout:90000}).catch(()=>{}); if (process.env.LOG_PICTURES){ const buf=await page.screenshot({type:'jpeg',quality:55,timeout:90000}).catch(()=>null); if (buf) console.log(`PICTURE ${file} ${buf.toString('base64')}`); } };
const problems=[], REAL=116;   // 107 kept here, and nine of Mark's homes that the map asks the live Lemuria Worlds for: without them this check would be about the drawings in their place

const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{
 for (const [w,h,touch] of [[375,812,true],[1366,768,false]]){
  const context=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch}), page=await context.newPage(), errors=[], name=String(w);
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
  try{
   await page.goto(base+'/twin/'); await page.waitForFunction(()=>!!window.__twin,{timeout:120000});
   await page.evaluate(()=>window.__twin.conceptsReady); await page.waitForFunction(()=>window.__twin.collection.length>0,{timeout:120000});
   if (await page.locator('#notice').isVisible()) await page.locator('#noticeOk').click();
   // tap 1: Places. Every place is listed under its district.
   await page.locator('#d-places').click(); await page.waitForFunction(()=>document.querySelectorAll('#col .item').length>0);
   const listed=await page.evaluate(()=>{ const col=window.__twin.collection, ids=new Set([...document.querySelectorAll('#col .item')].map(e=>e.dataset.id)); return {all:col.length, shown:ids.size, real:col.filter(i=>i.modelled).length, realShown:col.filter(i=>i.modelled&&ids.has(i.id)).length, districts:document.querySelectorAll('#col .dist').length}; });
   assert.equal(listed.real,REAL,JSON.stringify(listed)); assert.equal(listed.realShown,REAL,JSON.stringify(listed)); assert.equal(listed.shown,listed.all,JSON.stringify(listed)); assert.ok(listed.districts>=15);
   await shot(page,`m2-${name}-places.png`);
   // every real building: its card offers Walk in (tap 3)
   const noWalk=await page.evaluate(()=>{ const t=window.__twin, bad=[]; for (const it of t.collection.filter(i=>i.modelled)){ const b=t.placed.find(q=>q.id===it.ids[0])||t.T.buildings.find(q=>q.id===it.ids[0]); t.showPlaceCard(b); if (document.querySelector('#pcard').hidden||document.querySelector('#pcard-walk').hidden) bad.push(it.id+' '+it.name); } document.querySelector('#pcard-x').click(); return bad; });
   assert.deepEqual(noWalk,[],'every real building can be walked into');
   // tap 2 on one place: the map flies there and its card opens
   await page.locator('#d-places').click(); await page.locator('#plc-q').fill('temple of sound');
   await page.locator('#col .item').first().click();
   await page.waitForFunction(()=>!document.querySelector('#pcard').hidden);
   assert.match(await page.locator('#pcard-t').textContent(),/Temple of Sound/); assert.equal(await page.locator('#right').isVisible(),false);
   assert.equal(await page.locator('#pcard-tag').textContent(),'Concept · not permitted');
   await page.waitForTimeout(2500); await shot(page,`m2-${name}-card.png`);
   await page.locator('#pcard-more').click(); await page.waitForFunction(()=>/Temple of Sound/.test(document.querySelector('#b-ins').textContent));
   assert.equal(await page.locator('#b-ins').isVisible(),true);
   // kinds and districts
   await page.locator('#d-places').click(); await page.locator('#plc-q').fill('');
   await page.locator('#kinds [data-k="farm"]').click();
   assert.ok(await page.evaluate(()=>{ const c=window.__twin.collection; return [...document.querySelectorAll('#col .item')].every(e=>c.find(i=>i.id===e.dataset.id).kind==='farm'); }));
   await page.locator('#kinds [data-k=""]').click();
   // Today: nothing planned in the list or the search
   await page.locator('#scen button[data-i="0"]').click();
   const today=await page.evaluate(()=>{ const c=window.__twin.collection; return [...document.querySelectorAll('#col .item')].filter(e=>c.find(i=>i.id===e.dataset.id).phase>0).length; });
   assert.equal(today,0); await page.locator('#plc-q').fill('temple'); assert.equal(await page.locator('#col .item').count(),0);
   await shot(page,`m2-${name}-today.png`);
   assert.deepEqual(errors,[]);
   console.log(name,'passed',JSON.stringify(listed));
  }catch(e){ problems.push(`${name}px: ${e.message.slice(0,600)}`); await shot(page,`m2-${name}-failed.png`); } finally { await context.close(); }
 }
} finally { await browser.close(); server.close(); }
assert.deepEqual(problems,[],problems.join('\n'));
