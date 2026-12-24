// M4: up close. Steps where a plinth stands above the ground, the found and left count, and pictures at eye level.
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
 const context=await browser.newContext({viewport:{width:1366,height:768}}), page=await context.newPage(), errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',route=>{ const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder=resolve(deps,'node_modules/three'), file=resolve(folder,rel||''); if(!file.startsWith(folder+'/'))return route.abort(); return route.fulfill({path:file,contentType:'text/javascript'}); });
 try{
  await page.goto(base+'/twin/'); await page.waitForFunction(()=>!!window.__twin,null,{timeout:120000}); await page.evaluate(()=>window.__twin.conceptsReady);
  await page.waitForFunction(()=>window.__twin.collection.length>0,null,{timeout:120000});
  await ui.ready(page);
  // steps: every raised plinth has them, none where the ground is level
  const st=await page.evaluate(()=>{ const t=window.__twin, out={raised:0, with:0, list:[]}; for (const b of t.placed){ if (b.model.row.type==='masterwork') continue; const h=b.pad_z-b.base_z, has=!!b.model.g.children.find(o=>o.userData.steps); if (h>=.35){ out.raised++; if (has) out.with++; else out.list.push(b.id); } } return out; });
  assert.equal(st.with,st.raised,JSON.stringify(st)); console.log('steps',JSON.stringify(st));
  // eye level at four raised buildings: nothing floats, the steps meet the ground
  const ids=await page.evaluate(()=>window.__twin.placed.filter(b=>b.model.row.type!=='masterwork'&&b.pad_z-b.base_z>=.35).sort((a,b)=>(b.pad_z-b.base_z)-(a.pad_z-a.base_z)).slice(0,4).map(b=>b.id));
  for (const id of ids){ await page.evaluate(id=>{ const t=window.__twin, b=t.placed.find(q=>q.id===id), r=Math.max(b.w,b.d)/2+9, a=b.rot; const x=b.x-Math.sin(a)*r, y=b.y-Math.cos(a)*r; t.startWalk(x, y, (Math.atan2(b.x-x,b.y-y)*180/Math.PI+360)%360); },id);
    await page.waitForTimeout(3500); await shot(page,`m4-eye-${id}.png`); }
  // found and left: walking up to a building finds it, once, and the count in Places says so
  const tally=async()=>{ await ui.show(page,'journey','found'); return (/(\d+ of \d+ found)/.exec(await ui.text(page,'main .hint'))||[])[1]||''; }, before=await tally(); await ui.show(page,'hud');
  await page.evaluate(()=>{ const t=window.__twin, b=t.placed.find(q=>q.id==='s-l66-mw-02'); window.__had=JSON.parse(localStorage.getItem('twin.found')||'[]').length; t.startWalk(b.x+2,b.y-Math.max(b.w,b.d)/2-4,0); });
  await page.waitForFunction(()=>JSON.parse(localStorage.getItem('twin.found')||'[]').length>window.__had,null,{timeout:60000});
  const after=await tally();
  assert.notEqual(after,before); assert.match(after,/^\d+ of \d+ found$/); const n=t=>+(/^(\d+) of/.exec(t)||[0,0])[1]; assert.ok(n(after)>n(before),before+' -> '+after);   // the walk can pass a second building on the way
  await shot(page,'m4-found.png'); console.log('found',before,'->',after);
  assert.deepEqual(errors,[]);
 }catch(e){ problems.push(e.message.slice(0,700)); await shot(page,'m4-failed.png'); }
 await context.close();
} finally { await browser.close(); server.close(); }
assert.deepEqual(problems,[],problems.join('\n'));
