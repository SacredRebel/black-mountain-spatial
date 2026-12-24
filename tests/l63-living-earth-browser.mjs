// The living earth twin in real Chromium, desktop and phone viewport. Software rendering: it proves behaviour, not device speed.
// PW_ROOT holds node_modules with playwright and three@0.170.0; SPATIAL_EVIDENCE is where pictures go; ONLY=desktop|phone runs one.
import * as ui from './ui.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync, statSync, mkdirSync, writeFileSync} from 'node:fs';
import {join, resolve, extname} from 'node:path';
const deps=process.env.PW_ROOT, out=process.env.SPATIAL_EVIDENCE; if (!deps||!out) throw Error('PW_ROOT and SPATIAL_EVIDENCE required'); mkdirSync(out,{recursive:true});
const {chromium}=createRequire(join(deps,'package.json'))('playwright'), root=process.cwd(), registry=JSON.parse(readFileSync('structure-registry.json'));
const types={'.html':'text/html','.css':'text/css','.woff2':'font/woff2','.mjs':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml'};
const server=createServer((q,s)=>{ try { let p=decodeURIComponent(new URL(q.url,'http://x').pathname); if (p.endsWith('/')) p+='index.html'; const f=resolve(root,'.'+p); if (!f.startsWith(root+'/')||!statSync(f).isFile()) throw 0; s.writeHead(200,{'Content-Type':types[extname(f)]||'application/octet-stream'}); s.end(readFileSync(f)); } catch { s.writeHead(404); s.end(); } });
await new Promise(r=>server.listen(0,'127.0.0.1',r)); const base='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try { for (const phone of [false,true]){ const name=phone?'phone':'desktop'; if (process.env.ONLY && process.env.ONLY!==name) continue;
  const ctx=await browser.newContext({viewport:phone?{width:390,height:844}:{width:1024,height:640},isMobile:phone,hasTouch:phone}), page=await ctx.newPage(), errors=[]; page.on('pageerror',e=>errors.push(e.message));
  let block=false; await page.route('**/data/regions/**',r=>block?r.abort():r.continue());
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',r=>{ const dir=resolve(deps,'node_modules/three'), f=resolve(dir,new URL(r.request().url()).pathname.split('/three@0.170.0/')[1]); return f.startsWith(dir+'/')?r.fulfill({path:f,contentType:'text/javascript'}):r.abort(); });
  const ready=()=>page.waitForFunction(()=>!!window.__twin,null,{timeout:90000}), settle=()=>page.waitForFunction(()=>window.__twin.regions?.settled,null,{timeout:60000,polling:250});
  const over=async(x,y,up,dx=0,dy=-1)=>{ await page.evaluate(([x,y,up,dx,dy])=>{ const t=__twin,{width:w,height:h}=t.T.terrain,z=t.hBase(x,y); t.fly.target.set(x-w/2,z,h/2-y); t.camera.position.set(x+dx-w/2,z+up,h/2-y-dy); t.fly.update(); },[x,y,up,dx,dy]); await page.waitForTimeout(500); await settle(); };
  const report={viewport:name};
  try {
    // 1. ground streams in, and its height agrees with the lidar range recorded for each structure
    await page.goto(base+'/twin/?place=b105'); await ready(); await ui.ready(page); await ui.reading(page); assert.match(await page.locator('#b-ins h2').first().textContent(),/Visitor/i); await page.waitForTimeout(1800); await settle();
    // the menu looks from further away, where the finest ground could not be seen: come as close as the wheel brings a visitor
    // (on a slow machine the flight there can still be under way, so the wheel turns until the ground is as fine as it gets)
    for (let n=0;n<12;n++){ await page.waitForTimeout(2200); await page.evaluate(()=>{ const g=window.__twin.menu.menu.root.querySelector('#grab'); for (let i=0;i<14;i++) g.dispatchEvent(new WheelEvent('wheel',{deltaY:-100})); }); await page.waitForTimeout(1200); await settle(); if (await page.evaluate(()=>__twin.regions.fine>0)) break; }
    const st=await page.evaluate(()=>__twin.regions); assert.ok(st.held>0&&st.fine>0&&st.failed===0,JSON.stringify(st)); assert.ok(st.held<=(phone?12:44)); report.regions=st;
    // 2. all 199 records stand exactly where the bundle puts them
    const placed=await page.evaluate(()=>__twin.T.buildings.map(b=>{ const p=b.g.position,w=__twin.T.terrain; return [b.id,p.x+w.width/2,w.height/2-p.z,p.y,b.g.rotation.y]; }));
    assert.equal(placed.length,199); placed.forEach(([id,x,y,z,rot],i)=>{ const r=registry.records[i]; assert.equal(id,r.id); assert.ok(Math.abs(x-r.x)<1e-6&&Math.abs(y-r.y)<1e-6&&Math.abs(z-r.pad_z)<1e-6&&Math.abs(rot-r.rot)<1e-9,id); }); report.placed=199;
    // 3. preview the drawn design at the record, then go back to massing
    await page.locator('#b-preview').click(); await page.waitForTimeout(1800); await settle(); assert.deepEqual(await page.evaluate(()=>__twin.preview),{id:'b105',model:'bm-program/l-arrival/visitor'}); assert.match(await page.locator('#preview-note').textContent(),/not assigned to this record and not approved/);
    await page.waitForFunction(()=>document.querySelector('#preview-note img')?.naturalWidth>0,null,{timeout:10000}); await page.screenshot({path:join(out,'l63-preview-'+name+'.png')});
    await page.locator('#b-preview').click(); assert.equal(await page.evaluate(()=>__twin.preview),null);
    // 4. the way into the world keeps the identity, and the way back lands on the same record
    const link=new URL(await page.locator('#b-worlds').getAttribute('href')); assert.equal(link.origin,'https://worlds.lemuria.life'); assert.equal(link.searchParams.get('twin'),'b105');
    // 5. no holes: with the backdrop painted magenta, a steep look down on mixed detail levels shows none of it
    await page.evaluate(()=>{ __twin.applyScenario(0); __twin.day.dome.visible=false; __twin.scene.traverse(o=>{ if (o.isMesh&&o.geometry.type==='PlaneGeometry'&&o.material.emissive){ o.material=o.material.clone(); o.material.color.set('#ff00ff'); o.material.emissive.set('#ff00ff'); } }); __twin.scene.background=null; __twin.renderer.setClearColor('#ff00ff'); });
    const seen=await page.evaluate(()=>{ const t=__twin,g=t.renderer.getContext(),a=new Uint8Array(4),keep=t.scene.children.map(o=>[o,o.visible]); keep.forEach(([o])=>{o.visible=false;}); t.renderer.render(t.scene,t.camera); g.readPixels(20,20,1,1,g.RGBA,g.UNSIGNED_BYTE,a); keep.forEach(([o,v])=>{o.visible=v;}); return [...a]; }); assert.ok(seen[0]>170&&seen[2]>170&&seen[1]<90,'the backdrop itself must be visible when nothing covers it: '+seen);
    let holes=0; for (const [x,y,up] of [[3000,2000,420],[2500,1500,800]]){ await over(x,y,up); holes+=await page.evaluate(()=>{ const t=__twin,g=t.renderer.getContext(),w=g.drawingBufferWidth,h=g.drawingBufferHeight,a=new Uint8Array(w*h*4); t.renderer.render(t.scene,t.camera); g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,a); let n=0; for (let i=0;i<a.length;i+=4) if (a[i]>170&&a[i+2]>170&&a[i+1]<90) n++; return n; }); }
    assert.equal(holes,0,'pixels of backdrop through the ground'); report.holes=holes;
    // 6. walking stands on the finer ground
    await ui.show(page,'hud'); await page.evaluate(()=>{ __twin.setMode('walk'); __twin.startWalk(3010,2030); }); await page.waitForTimeout(1500); await settle();   // the menu closed: behind an open menu the walk waits
    await page.waitForFunction(()=>Math.abs(__twin.walkPos.z-__twin.hAt(__twin.walkPos.x,__twin.walkPos.y))<.3,null,{timeout:30000,polling:300}).catch(()=>{});
    const w=await page.evaluate(()=>({z:__twin.walkPos.z,h:__twin.hAt(__twin.walkPos.x,__twin.walkPos.y)})); assert.ok(Math.abs(w.z-w.h)<.3,JSON.stringify(w));
    // 6b. every lit surface in view answers to the one sun: a material left out is lit once per shadow cascade
    await page.evaluate(()=>{ __twin.applyScenario(2); __twin.startWalk(4858,3077.4,149.7); }); await page.waitForTimeout(2500); await settle(); await page.waitForTimeout(3000);
    const lit=await page.evaluate(()=>{ const out=[]; let all=0; __twin.scene.traverseVisible(o=>{ if (o.isMesh) for (const m of [].concat(o.material)) if (m.isMeshStandardMaterial||m.isMeshLambertMaterial||m.isMeshPhongMaterial){ all++; if (!m.defines?.USE_CSM) out.push(m.type+' in '+(o.parent?.name||o.parent?.type)); } }); return {all,out,bench:__twin.bench.root.visible}; });
    assert.ok(lit.bench&&lit.all>20,JSON.stringify(lit)); assert.deepEqual(lit.out,[]);
    // 7. return from Worlds, and layers with their wording
    await page.goto(base+'/twin/?building=b105&scenario=phase2'); await ready(); assert.deepEqual(await page.evaluate(()=>__twinArrival),{building:'b105',scenario:'phase2',inside:false});
    await ui.ready(page); await ui.show(page,'map','layers'); let words=''; for (const r of await ui.rows(page)){ await ui.pick(page,r.id); words+=await ui.text(page)+'\n'; } assert.match(words,/Land-use zones/); assert.match(words,/proposal/i); assert.match(words,/OpenStreetMap/);
    await ui.find(page,'aqua'); assert.equal((await ui.rows(page)).length,0); assert.match(await page.evaluate(()=>document.querySelector('[slot=gallery]').textContent),/Aqua Sanctuary.*no assigned place/); await ui.show(page,'map','study','gallery'); assert.ok(await page.locator('[slot=gallery]').isVisible());
    await page.waitForFunction(()=>/You are here/.test(document.querySelector('#plc-communities').textContent)); await ui.find(page,'pond'); const pond=(await ui.rows(page))[0]; assert.match(pond.name,/pond/i); await ui.pick(page,pond.id); await ui.press(page,'Details'); assert.match(await page.locator('#b-ins').textContent(),/existing: wetland inventory/); await ui.find(page,'lion canyon'); assert.ok((await ui.rows(page)).some(r=>/Lion Canyon/.test(r.name)));
    // 8. losing the finer ground does not lose the ground
    block=true; await page.goto(base+'/twin/?place=area-g'); await ready(); await page.waitForTimeout(2500); const off=await page.evaluate(()=>({r:__twin.regions,h:__twin.hAt(4322,2252),b:__twin.hBase(4322,2252)})); assert.equal(off.r.held,0); assert.equal(off.h,off.b); block=false;
    report.render=await page.evaluate(()=>({calls:__twin.renderer.info.render.calls,triangles:__twin.renderer.info.render.triangles})); assert.deepEqual(errors,[]);
    writeFileSync(join(out,'l63-'+name+'.json'),JSON.stringify(report,null,1)); console.log(name,'passed',JSON.stringify(report));
  } catch (e){ await page.screenshot({path:join(out,'l63-failure-'+name+'.png')}).catch(()=>{}); throw e; } finally { await ctx.close(); }
} } finally { await browser.close(); server.close(); }
