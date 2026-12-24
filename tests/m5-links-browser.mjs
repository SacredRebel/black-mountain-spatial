// M5: all maps lead here. Each kind of link the other lanes are given opens the right place, at 375 and 1366 px.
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
const problems=[];
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{
 for (const [W,H] of [[375,812],[1366,768]]){
 const context=await browser.newContext({viewport:{width:W,height:H},isMobile:W<500,hasTouch:W<500}), page=await context.newPage(), errors=[];
 await context.addInitScript(()=>{ try{ localStorage.setItem('bmr-notice','1'); }catch(e){} });
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
 try{
  const open=async q=>{ await page.goto(base+'/twin/'+q); await page.waitForFunction(()=>!!window.__twin,null,{timeout:120000}); await page.evaluate(()=>window.__twin.conceptsReady);
    await ui.ready(page); await page.waitForTimeout(1500); };
  const pressed=async()=>{ await ui.show(page,'map','places'); return ui.which(page); };
  await page.evaluate(()=>localStorage.setItem('bmr-notice','1')).catch(()=>{});
  // a Worlds residence page -> the same house, card open
  await open('?worlds='+encodeURIComponent('/worlds/residences?residence=oak-court'));
  await ui.card(page,/Oak Court/);
  await shot(page,`m5-${W}-worlds-residence.png`);
  // a Worlds village page (no worlds field in the data, read from the model's file name)
  await open('?worlds='+encodeURIComponent('https://worlds.lemuria.life/worlds/village?building=shop-row'));
  await ui.card(page,/./); console.log('village card',await ui.text(page,'#detail h2'));
  // a masterwork
  await open('?worlds='+encodeURIComponent('/worlds/masterworks?space=temple-of-sound'));
  await ui.card(page,/Temple of Sound/i);
  // the switch by link
  await open('?scenario=today'); const t=await pressed(); assert.match(t||'',/today/i,'today: '+t);
  await open('?scenario=vision'); const v=await pressed(); assert.doesNotMatch(v||'today',/today/i,'vision: '+v);
  // the Places collection, filtered to homes
  await open('?open=places&kind=homes'); await page.waitForFunction(()=>window.__twin.menu.menu.tab==='places',null,{timeout:30000}); assert.equal(await page.locator('#menu [data-chip="homes"]').getAttribute('aria-pressed'),'true');
  await shot(page,`m5-${W}-places-homes.png`);
  // the old ways in still work: a site id, a twin building with Today/Vision, a portal return
  await open('?place=s-l65-oak'); await ui.card(page,/Oak Sanctuary/);
  await open('?building=b003&scenario=phase1'); assert.equal(await page.evaluate(()=>window.__twinArrival?.building),'b003');
  await open('?portal=sanctuary'); await page.waitForFunction(()=>window.__twinArrival?.portal==='sanctuary',null,{timeout:60000});
  await open('?worlds=nonsense'); assert.equal(await ui.at(page),'circle');
  assert.deepEqual(errors,[]);
 }catch(e){ problems.push(W+': '+e.message.slice(0,700)); await shot(page,`m5-${W}-failed.png`); }
 await context.close();
 }
} finally { await browser.close(); server.close(); }
assert.deepEqual(problems,[],problems.join('\n'));
console.log('m5 links ok');
