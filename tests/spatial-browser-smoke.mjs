// Native Chromium browser smoke for the existing twin and accessible explorer.
// Local pinned Three.js mirrors the production import map; no hosted account or writes.
// This is desktop software rendering plus a mobile viewport, not physical device evidence.
import * as ui from './ui.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE;
if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const root=process.cwd();
mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.css':'text/css','.woff2':'font/woff2','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg'};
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
let browser;
try{
 browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 for(const mobile of [false,true]){
  const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1280,height:900},isMobile:mobile,hasTouch:mobile,acceptDownloads:true});
  const page=await context.newPage(), errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{
   const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1];
   const folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||'');
   if(!file.startsWith(folder+'/'))return route.abort();
   return route.fulfill({path:file,contentType:'text/javascript'});
  });
  try{
   await page.goto(base+'/twin/explore.html');
   await page.locator('#experience').waitFor({timeout:30000});
   assert.equal(await page.locator('#scenario').inputValue(),'existing');
   await page.locator('#scenario').selectOption('phase1');
   await page.locator('#guideQuestion').fill('Find b001');
   await page.locator('#guideForm button').click();
   await page.locator('#guideAction').click();
   assert.equal(await page.locator('#object').inputValue(),'b001');
   await page.locator('#guideQuestion').fill('Show me the primary bedroom.');
   await page.locator('#guideForm button').click();
   assert.match(await page.locator('#guideAnswer').textContent(),/Primary suite/);
   await page.locator('#idea').fill('Synthetic browser acceptance idea');
   const dl=page.waitForEvent('download');
   await page.locator('#download').click();
   const download=await dl, record=JSON.parse(readFileSync(await download.path(),'utf8'));
   assert.equal(record.status,'unsubmitted');assert.equal(record.object.id,'b001');assert.equal(record.scenario,'phase1');
   await page.locator('#scenario').selectOption('existing');
   await page.locator('#guideQuestion').fill('Take me to Oak Sanctuary.');
   await page.locator('#guideForm button').click();
   assert.match(await page.locator('#guideAnswer').textContent(),/No matching/);
   assert.equal(await page.locator('#guideAction').isVisible(),false);
   await page.screenshot({timeout:120000,path:join(out,mobile?'explorer-phone.png':'explorer-desktop.png'),fullPage:true});
   assert.equal(errors.length,0,errors.join('\n'));
   if(!mobile){
    await page.goto(base+'/twin/');
    await page.waitForFunction(()=>!!window.__twin,null,{timeout:90000});
    await ui.ready(page); await ui.show(page,'map','places'); assert.deepEqual((await page.locator('#menu [data-side]').allTextContents()).map(t=>t.trim()),['Today','Proposals only','Vision (all concepts)']);
    await page.evaluate(()=>window.__twin.applyScenario(1));
    await ui.show(page,'map','study','ask');   // the guide lives under Map, Study
    await page.locator('#guide-question').fill('Find b020');
    await page.locator('#guide-form button').click();
    await page.locator('#guide-inspect').click();
    assert.match(await page.locator('#b-ins h2').textContent(),/Farmworker dwelling/);
    const worldsURL=new URL(await page.locator('#b-worlds').getAttribute('href'));
    assert.equal(worldsURL.origin,'https://worlds.lemuria.life');
    assert.equal(worldsURL.searchParams.get('twin'),'b020');
    assert.equal(worldsURL.searchParams.get('phase'),'phase1');
    assert.equal(worldsURL.searchParams.get('from'),'inspect');
    await page.locator('#b-enter').click();
    await page.waitForFunction(()=>window.__twin.mode==='walk');
    assert.equal(await page.evaluate(()=>window.__twin.within?.id),'b020');
    const outbound=new URL(await page.locator('#b-worlds').getAttribute('href'));
    assert.equal(outbound.origin,'https://worlds.lemuria.life');
    assert.equal(outbound.searchParams.get('twin'),'b020');
    assert.equal(outbound.searchParams.get('phase'),'phase1');
    assert.equal(outbound.searchParams.get('from'),'inside');
    await page.screenshot({timeout:120000,path:join(out,'estate-concept-desktop.png')});
    await ui.land(page,'today');
    assert.equal(await page.evaluate(()=>window.__twin.within??null),null);
    await ui.show(page,'map','study','ask');
    await page.locator('#guide-question').fill('Take me to the water sanctuary.');
    await page.locator('#guide-form button').click();
    assert.match(await page.locator('#guide-answer').textContent(),/No matching/);
    assert.equal(await page.locator('#guide-view').isVisible(),false);
    await page.screenshot({timeout:120000,path:join(out,'3d-guide-desktop.png')});
    assert.equal(errors.length,0,errors.join('\n'));
   }
   // Actual twin return at both viewports; no external navigation or real account.
   await page.goto(base+'/twin/?building=b029&scenario=phase1&enter=1');
   await page.waitForFunction(()=>!!window.__twin,null,{timeout:90000});
   assert.deepEqual(await page.evaluate(()=>window.__twinArrival),{building:'b029',scenario:'phase1',inside:true});
   const backLink=new URL(await page.locator('#b-worlds').getAttribute('href'));
   assert.equal(backLink.searchParams.get('twin'),'b029');
   assert.equal(backLink.searchParams.get('from'),'inside');
   await page.screenshot({timeout:120000,path:join(out,mobile?'worlds-return-phone.png':'worlds-return-desktop.png')});
   assert.equal(errors.length,0,errors.join('\n'));
   console.log((mobile?'Mobile viewport':'Desktop')+' browser smoke passed');
  }catch(e){await page.screenshot({timeout:120000,path:join(out,mobile?'failure-phone.png':'failure-desktop.png')}).catch(()=>{});throw e;}
  finally{await context.close();}
 }
}finally{await browser?.close();server.close();}
