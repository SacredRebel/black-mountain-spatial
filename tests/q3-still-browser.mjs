// Q3: a browser leaves the camera alone and gets the sharp picture; the first movement takes it away. Prints both pictures of the same view.
//   SIZE=640x360 DPR=2 node tests/q3-still-browser.mjs        (?sharp=1 draws it even on a machine without a graphics card)
import assert from 'node:assert/strict'; import {mkdirSync,writeFileSync} from 'node:fs'; import {join} from 'node:path';
process.env.PARTS='none'; process.env.SIDES='here'; process.env.SIZE??='640x360'; process.env.DPR??='2'; const {open}=await import('./x-map-bench-browser.mjs'), out=process.env.SPATIAL_EVIDENCE||'test-results'; mkdirSync(out,{recursive:true});
const {context,page,errors}=await open('here','?quality=max&sharp=1'), want=Number(process.env.DPR); await page.evaluate(()=>window.__twin.conceptsReady);
await page.evaluate(()=>{ window.__twin.menu.covers=()=>false; });   // the land rests behind the start picture; here it is looked at from the air
for (const [name,x,y,z,tx,ty,tz] of [['estates',5560,2560,170,5555,2945,0],['pentagram',5600,2860,45,5555,2945,2]]){
  await page.evaluate(([x,y,z,tx,ty,tz])=>{ const t=window.__twin, [ax,az]=t.S(x,y), [bx,bz]=t.S(tx,ty); if (t.fly){ t.fly.enableDamping=false; t.fly.target.set(bx,t.hAt(tx,ty)+tz,bz); } t.camera.position.set(ax,t.hAt(x,y)+z,az); t.fly?.update?.(); },[x,y,z,tx,ty,tz]);
  await page.waitForFunction(()=>window.__twin.sharp.stats.state==='off',null,{timeout:120000,polling:200}).catch(()=>{});
  const host=await page.evaluate(()=>{ const t=window.__twin, c=t.renderer.domElement; t.renderer.render(t.scene,t.camera); return {url:c.toDataURL('image/jpeg',.9),w:c.width,h:c.height}; });
  const t0=Date.now(); await page.waitForFunction(()=>window.__twin.sharp.stats.state==='shown',null,{timeout:900000,polling:1000}); const s=await page.evaluate(()=>({...window.__twin.sharp.stats,css:[window.__twin.renderer.domElement.clientWidth,window.__twin.renderer.domElement.clientHeight],shown:getComputedStyle(window.__twin.sharp.canvas).display,url:window.__twin.sharp.canvas.toDataURL('image/jpeg',.9)}));
  writeFileSync(join(out,`still-${name}-moving.jpg`),Buffer.from(host.url.split(',')[1],'base64')); writeFileSync(join(out,`still-${name}-resting.jpg`),Buffer.from(s.url.split(',')[1],'base64'));
  if (process.env.LOG_PICTURES) for (const [k,u] of [['moving',host.url],['resting',s.url]]) console.log('PICTURE',`still-${name}-${k}.jpg`,u.split(',')[1]);
  console.log('STILL',name,JSON.stringify({moving:[host.w,host.h],resting:[s.width,s.height],finer:s.finer,tiles:s.tiles,seconds:Math.round((Date.now()-t0)/1000)}));
  assert.equal(s.shown,'block'); assert.equal(s.width,Math.round(s.css[0]*want)); assert.equal(s.height,Math.round(s.css[1]*want));
  // it goes for one picture and may come back at once at the new view, so the moment is noted, not looked for
  await page.evaluate(()=>{ const t=window.__twin, c=t.sharp.canvas; window.__gone=false; new MutationObserver(()=>{ if (c.style.display==='none') window.__gone=true; }).observe(c,{attributes:true,attributeFilter:['style']}); t.camera.position.x+=4; t.fly?.update?.(); }); await page.waitForFunction(()=>window.__gone,null,{timeout:120000,polling:200}); }
assert.deepEqual(errors,[]); await context.close(); console.log('ok the sharp picture comes at rest and goes at the first movement'); process.exit(0);
