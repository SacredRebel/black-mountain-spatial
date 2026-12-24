// X2: from the map into each of the nine sacred residences: the card, its picture and name, and Walk in, which leaves for the
// same house in Lemuria Worlds. What happens inside is checked there (scripts/drawn-check.mjs --sacred), room by room.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
process.env.PARTS='none'; process.env.SIDES='here';
const {open}=await import('./x-map-bench-browser.mjs'), nine=JSON.parse(readFileSync('docs/master-plan/l70-residences/proposed-placements.json','utf8')).placements, problems=[];
const {context,page,errors}=await open('here'); await page.evaluate(()=>window.__twin.conceptsReady); if (await page.locator('#notice').isVisible()) await page.locator('#noticeOk').click();
await page.evaluate(()=>{ window.__opened=[]; window.open=(u,t)=>{ window.__opened.push([String(u),t]); return null; }; });
for (const r of nine) try{
  // Going to Worlds leaves the soft fade over the map; the Back button takes it away (pageshow). Each home starts as if you came back.
  const id=r.site.id, name=r.name.replace(/ \(L63-.*\)/,''); await page.evaluate(id=>{ const t=window.__twin; window.__opened.length=0; window.dispatchEvent(new Event('pageshow')); if (t.mode!=='fly') t.setMode('fly'); t.showPlaceCard(t.placed.find(b=>b.id===id)); },id);
  await page.waitForFunction(n=>!document.querySelector('#pcard').hidden&&document.querySelector('#pcard').textContent.includes(n),name,{timeout:15000});
  assert.equal(await page.evaluate(()=>getComputedStyle(document.querySelector('#pcard-walk')).display!=='none'&&document.querySelector('#pcard-walk').textContent),'Walk in',name);
  await page.locator('#pcard-walk').click({timeout:90000}); await page.waitForFunction(()=>window.__opened.length>0,null,{timeout:30000}); const [url,target]=await page.evaluate(()=>window.__opened[0]), u=new URL(url);
  assert.equal(u.origin,'https://worlds.lemuria.life',name); assert.equal(u.pathname,'/worlds/sacred',name); assert.equal(r.model.replace(/^l63-sg-\d\d-/,''),u.searchParams.get('building'),name); assert.equal(target,'_top'); console.log('ok',name,u.search);
}catch(e){ problems.push(r.name+': '+e.message.slice(0,400)); }
if (errors.length) problems.push('page: '+errors.slice(0,3).join(' | ')); await context.close(); assert.deepEqual(problems,[],problems.join('\n')); process.exit(0);
