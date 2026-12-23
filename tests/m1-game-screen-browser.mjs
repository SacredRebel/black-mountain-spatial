// M1, a clean game screen: the first view at 375, 820 and 1366 px, every sheet opened, every old function found again.
// Same harness as spatial-browser-smoke.mjs: pinned Playwright and three from PW_ROOT, pictures to SPATIAL_EVIDENCE.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync,writeFileSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE;
if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const root=process.cwd();
mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.bin':'application/octet-stream','.glb':'model/gltf-binary'};
const server=createServer((req,res)=>{
 try{
  let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
  if(path.endsWith('/'))path+='index.html';
  const file=resolve(root,'.'+path);
  if(!file.startsWith(root+'/')||!statSync(file).isFile())throw Error('missing');
  res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream'});
  res.end(readFileSync(file));
 }catch{res.writeHead(404);res.end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port;

// What a visitor can touch on screen right now, and where it sits.
const visibleControls=page=>page.evaluate(()=>{
  const seen=[], vw=innerWidth, vh=innerHeight;
  const groups=new Set();
  for (const el of document.querySelectorAll('button,a[href],select,input,textarea,summary,canvas#minic')){
    const r=el.getBoundingClientRect(), cs=getComputedStyle(el);
    if (!r.width||!r.height||cs.visibility==='hidden'||el.closest('[hidden]')||el.closest('#loading')) continue;
    if (r.right<=0||r.bottom<=0||r.left>=vw||r.top>=vh) continue;
    const at=document.elementFromPoint(Math.min(vw-1,Math.max(0,r.left+r.width/2)),Math.min(vh-1,Math.max(0,r.top+r.height/2)));
    const group=el.closest('#scen');   // the Today | Vision switch is one control
    if (group){ if (groups.has(group)) continue; groups.add(group); const g=group.getBoundingClientRect(); seen.push({id:'scen',x:g.left,y:g.top,w:g.width,h:g.height,top:true}); continue; }
    seen.push({id:el.id||el.textContent.trim().slice(0,30),x:r.left,y:r.top,w:r.width,h:r.height,top:!!at&&(el===at||el.contains(at))});
  }
  return seen;
});
const box=(page,sel)=>page.evaluate(s=>{ const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(), cs=getComputedStyle(e); return (!r.width||cs.display==='none'||cs.visibility==='hidden'||e.hidden)?null:{x:r.left,y:r.top,w:r.width,h:r.height,text:e.textContent.trim()}; },sel);
const shot=async(page,file)=>{ try{ await page.screenshot({path:join(out,file),timeout:90000}); }catch(e){ await page.waitForTimeout(2000); await page.screenshot({path:join(out,file),timeout:90000}); } if (process.env.LOG_PICTURES){ const buf=await page.screenshot({type:'jpeg',quality:55,timeout:90000}); console.log(`PICTURE ${file} ${buf.toString('base64')}`); } };
const open=async(page,id)=>{ if (await page.locator('#'+id).getAttribute('aria-expanded')!=='true') await page.locator('#'+id).click(); };
const hit=(a,b)=>a.x<b.x+b.w-.5&&b.x<a.x+a.w-.5&&a.y<b.y+b.h-.5&&b.y<a.y+a.h-.5;

const report={}, problems=[];
let browser;
try{
 browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 for (const [w,h,touch] of [[375,812,true],[820,1180,true],[1366,768,false]]){
  const context=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch,acceptDownloads:true});
  const page=await context.newPage(), errors=[], name=String(w), r=report[name]={};
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{
   const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1];
   const folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||'');
   if(!file.startsWith(folder+'/'))return route.abort();
   return route.fulfill({path:file,contentType:'text/javascript'});
  });
  try{
   await page.goto(base+'/twin/');
   await page.waitForFunction(()=>!!window.__twin,{timeout:120000});
   await page.waitForFunction(()=>getComputedStyle(document.querySelector('#loading')).display==='none'||document.querySelector('#loading').hidden||document.querySelector('#loading').style.opacity==='0',{timeout:60000}).catch(()=>{});
   await page.waitForTimeout(2500);

   // first visit: the full proposal notice
   assert.equal(await page.locator('#notice').isVisible(),true,'first visit shows the notice');
   assert.match(await page.locator('#notice').textContent(),/Proposal · not surveyed · not entitled/);
   await shot(page,`m1-${name}-first-visit.png`);
   await page.locator('#noticeOk').click();
   assert.equal(await page.locator('#notice').isVisible(),false);

   // the first view: at most 8 controls, all on screen, none on top of another
   const first=await visibleControls(page);
   r.controls=first.map(c=>c.id);
   assert.ok(first.length<=8,`${first.length} controls in the first view: ${r.controls.join(', ')}`);
   for (const c of first){ assert.ok(c.top,`${c.id} is covered at ${name}px`); assert.ok(c.x>=0&&c.y>=0&&c.x+c.w<=w+.5&&c.y+c.h<=h+.5,`${c.id} runs off the screen at ${name}px`);
     if (touch) assert.ok(c.w>=44&&c.h>=44||c.id==='minic',`${c.id} is smaller than 44 px at ${name}px`); }
   for (let i=0;i<first.length;i++) for (let j=i+1;j<first.length;j++) assert.ok(!hit(first[i],first[j]),`${first[i].id} overlaps ${first[j].id} at ${name}px`);
   const credit=await box(page,'#credit');
   if (credit&&credit.text) for (const c of first) assert.ok(!hit(credit,c),`the photo credit covers ${c.id} at ${name}px`);
   r.words=await page.evaluate(()=>document.body.innerText.split(/\s+/).filter(Boolean).length);
   assert.equal(await page.locator('#aboutBtn .tag').textContent(),'Proposal');
   await shot(page,`m1-${name}-first-view.png`);

   const sheetClear=async label=>{ const s=await box(page,'#right'), d=await box(page,'#bottom'); assert.ok(s,`${label} sheet open`); assert.ok(s.x>=0&&s.y>=0&&s.x+s.w<=w+.5&&s.y+s.h<=h+.5,`${label} sheet runs off the screen at ${name}px`); assert.ok(!hit(s,d),`${label} sheet covers the dock at ${name}px: ${JSON.stringify({sheet:s&&{...s,text:undefined},dock:d&&{...d,text:undefined}})}`); };

   // Places: search, Go to cards with pictures, guided walk, the full list
   await open(page,'d-places'); await sheetClear('Places');
   assert.equal(await page.locator('#d-places').getAttribute('aria-expanded'),'true');
   assert.equal(await page.locator('#goto .place').count(),9);
   assert.equal(await page.locator('#plc-q').isVisible(),true);
   assert.equal(await page.locator('#m-guide').isVisible(),true);
   const painted=await page.evaluate(()=>[...document.querySelectorAll('#b-plc canvas')].every(c=>!!c.dataset.drawn)); r.pictures=await page.evaluate(()=>document.querySelector('#goto canvas').dataset.drawn);
   assert.ok(painted,'Go to cards have their picture');
   await shot(page,`m1-${name}-places.png`);
   const before=await page.evaluate(()=>__twin.fly.target.toArray());
   await page.locator('#goto .place').nth(5).click();
   assert.equal(await page.locator('#right').isVisible(),false,'choosing a stop shows the land');
   await page.waitForFunction(b=>__twin.fly.target.toArray().some((v,i)=>Math.abs(v-b[i])>1),before,{timeout:20000}).catch(()=>{});
   assert.notDeepEqual(await page.evaluate(()=>__twin.fly.target.toArray()),before,'Go to moves the view');

   // Layers: photo, model or study map, then every layer
   await open(page,'d-layers'); await sheetClear('Layers');
   assert.ok(await page.locator('#layers input[type=checkbox]').count()>10);
   await page.locator('#view-map').click(); assert.equal(await page.locator('#view-map').getAttribute('aria-pressed'),'true');
   await page.locator('#view-model').click(); assert.equal(await page.locator('#view-model').getAttribute('aria-pressed'),'true'); assert.equal(await page.locator('#view-map').getAttribute('aria-pressed'),'false');
   await shot(page,`m1-${name}-layers.png`);

   // Today | Vision: one switch in the first view; the phases in between stay under Numbers
   assert.deepEqual(await page.locator('#scen button').allTextContents(),['Today','Vision']);
   await page.locator('#scen button[data-i="0"]').click();
   assert.equal(await page.locator('#scen button[data-i="0"]').getAttribute('aria-pressed'),'true');
   assert.match(await page.locator('#scenDesc').textContent(),/Today/);
   await shot(page,`m1-${name}-today.png`);
   await page.locator('#scen button:last-child').click();
   assert.equal(await page.locator('#scen button:last-child').getAttribute('aria-pressed'),'true');
   await open(page,'d-layers');
   await page.locator('#light [data-look="golden"]').click();
   assert.equal(await page.locator('#light [data-look="golden"]').getAttribute('aria-pressed'),'true');
   // names beside the icons only where they fit
   assert.equal(((await page.locator('#d-places span').boundingBox())?.width||0)>4, w>=1100, 'dock names on computers only');
   // Tools: Inspect, Scenario, Notes, Data, Guide, Add a note, Save picture
   await open(page,'d-tools'); await sheetClear('Tools');
   for (const t of ['ins','met','not','dat','ask']){ await page.locator('#t-'+t).click(); assert.equal(await page.locator('#b-'+t).isVisible(),true,t); }
   assert.equal(await page.locator('#t-met').textContent(),'Numbers'); await page.locator('#t-met').click(); assert.equal(await page.locator('#phases button').count(),4,'the four phases under Numbers');
   for (const id of ['m-note','shot']) assert.equal(await page.locator('#'+id).isVisible(),true,id);
   await shot(page,`m1-${name}-tools.png`);
   // a 4K picture on software graphics holds the page for a while, so the press is made from inside it
   const [download]=await Promise.all([page.waitForEvent('download',{timeout:240000}),page.evaluate(()=>setTimeout(()=>document.querySelector('#shot').click(),0))]);
   assert.match(download.suggestedFilename(),/^black-mountain-/);

   // About: the full text behind the Proposal chip, and every link that was in the header
   await open(page,'aboutBtn'); await sheetClear('About');
   const about=await page.locator('#b-about').textContent();
   for (const words of ['Vision','3,380 acres · 63 parcels · Upper Ojai, Ventura County.','displayed structures are concepts','Existing building inventory incomplete.','Proposal · not surveyed · not entitled','Text-based explorer','land plan','Lemuria Worlds']) assert.ok(about.includes(words),words);
   await page.locator('#sheet-x').click(); assert.equal(await page.locator('#right').isVisible(),false);

   // Walk and back; the dock offers Fly over in Walk's place
   await page.locator('#m-walk').click(); await page.waitForFunction(()=>__twin.mode==='walk');
   assert.equal(await page.locator('#m-fly').isVisible(),true); assert.equal(await page.locator('#m-walk').isVisible(),false);
   await page.waitForTimeout(800);
   const walking=await visibleControls(page);
   for (let i=0;i<walking.length;i++) for (let j=i+1;j<walking.length;j++) assert.ok(!hit(walking[i],walking[j]),`on foot ${walking[i].id} overlaps ${walking[j].id} at ${name}px`);
   const here=await box(page,'#here'); if (here) for (const c of walking) assert.ok(!hit(here,c),`on foot the position line covers ${c.id} at ${name}px`);
   await shot(page,`m1-${name}-walk.png`);
   await page.locator('#m-fly').click(); await page.waitForFunction(()=>__twin.mode==='fly');

   // Guided walk from the Places sheet
   await open(page,'d-places'); await page.locator('#m-guide').click(); await page.waitForFunction(()=>__twin.mode==='guide');
   await page.locator('#m-fly').click(); await page.waitForFunction(()=>__twin.mode==='fly');

   // the notice is shown once
   await page.reload(); await page.waitForFunction(()=>!!window.__twin,{timeout:120000});
   assert.equal(await page.locator('#notice').isVisible(),false,'the notice is shown only the first time');
   assert.deepEqual(errors,[]);
   r.ok=true;
  } catch(e){ problems.push(`${name}px: ${e.message}`); r.error=e.message; await shot(page,`m1-${name}-failed.png`).catch(()=>{}); } finally { await context.close(); }
 }
} finally { await browser?.close(); server.close(); writeFileSync(join(out,'m1-report.json'),JSON.stringify(report,null,1)); }
console.log(JSON.stringify(report));
assert.deepEqual(problems,[],problems.join('\n'));
