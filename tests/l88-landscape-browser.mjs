// Actual rendered screenshots at named native scene stops. Uses arrival helpers between stops;
// explicitly not continuous travel certification. No private documents or new locations.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';import {createServer} from 'node:http';
import {readFileSync,statSync,mkdirSync,writeFileSync} from 'node:fs';import {join,resolve,extname} from 'node:path';
import * as ui from './ui.mjs';
const deps=process.env.PW_ROOT,out=process.env.SPATIAL_EVIDENCE;if(!deps||!out)throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
mkdirSync(out,{recursive:true});const {chromium}=createRequire(join(deps,'package.json'))('playwright'),root=process.cwd();
const types={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary','.svg':'image/svg+xml'};
const server=createServer((req,res)=>{try{let p=decodeURIComponent(new URL(req.url,'http://localhost').pathname);if(p.endsWith('/'))p+='index.html';const f=resolve(root,'.'+p);if(!f.startsWith(root+'/')||!statSync(f).isFile())throw Error('missing');res.writeHead(200,{'Content-Type':types[extname(f)]||'application/octet-stream'});res.end(readFileSync(f));}catch{res.writeHead(404);res.end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[],report=[];page.setDefaultTimeout(120000);
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',r=>{const folder=resolve(deps,'node_modules/three'),f=resolve(folder,new URL(r.request().url()).pathname.split('/three@0.170.0/')[1]);return f.startsWith(folder+'/')?r.fulfill({path:f,contentType:'text/javascript'}):r.abort();});
 await page.goto(base+'/twin/?scenario=vision');await ui.ready(page);await page.waitForFunction(()=>!!window.__twin.world);
 for(const [id,name] of [['stop-1','arrival'],['b105','village'],['water-1','mapped-pond'],['s-l72-grand-temple','temple-approach'],['s-l72-botanical-court','botanical-court']]){
  assert.ok(await page.evaluate(id=>window.__twin.world.arrive(id),id));await ui.show(page,'hud');
  if(id.startsWith('s-l72'))await page.waitForFunction(id=>window.__twin.placed.find(b=>b.id===id)?.model.ready,id);
  await page.waitForTimeout(1800);await page.screenshot({path:join(out,'l88-'+name+'.png'),timeout:120000});
  report.push(await page.evaluate(id=>{const b=window.__twin.placed.find(b=>b.id===id);return {id,modelReady:b?.model?.ready??null,pavingMeshes: b?.path?.décor?.children.length??0,fixtures:b?.path?.fixtures?.length??0};},id));
 }
 await ui.find(page,'temple of resonance');const hit=(await ui.rows(page)).find(r=>r.id==='s-l72-grand-temple');assert.ok(hit);await ui.pick(page,hit.id);await ui.card(page,/Temple of Resonance/);await ui.press(page,'Go inside');await ui.walking(page);
 await page.waitForFunction(()=>{const t=window.__twin,b=t.placed.find(q=>q.id==='s-l72-grand-temple'),p=t.walkPos;return Math.abs(p.x-b.x)<b.w/2&&Math.abs(p.y-b.y)<b.d/2&&Math.abs(p.z-b.pad_z)<.5;});
 await page.screenshot({path:join(out,'l88-temple-interior.png'),timeout:120000});
 writeFileSync(join(out,'l88-spot-check.json'),JSON.stringify({method:'native scene arrival helpers; not continuous traversal',report,errors},null,2));assert.deepEqual(errors,[]);
}finally{await browser.close();server.close();}
