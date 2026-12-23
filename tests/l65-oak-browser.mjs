// Oak Sanctuary on the map, in real Chromium at desktop and phone size, with the model files built from Lemuria Worlds.
// Software rendering: it proves behaviour, not device speed.
// PW_ROOT holds node_modules with playwright and three@0.170.0; OAK_MODELS holds estate-oak-sanctuary.glb and -lod1.glb;
// SPATIAL_EVIDENCE is where pictures go. LOG_PICTURES=1 also prints them to the log as base64.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync, statSync, mkdirSync} from 'node:fs';
import {join, resolve, extname} from 'node:path';

const deps = process.env.PW_ROOT, out = process.env.SPATIAL_EVIDENCE, models = process.env.OAK_MODELS;
if (!deps || !out || !models) throw Error('PW_ROOT, SPATIAL_EVIDENCE and OAK_MODELS required');
mkdirSync(out, {recursive: true});
const {chromium} = createRequire(join(deps, 'package.json'))('playwright'), root = process.cwd();
const row = JSON.parse(readFileSync('twin/data/placements.json', 'utf8')).placements.find(p => p.model === 'estate-oak-sanctuary');
const types = {'.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml'};
const server = createServer((q, s) => { try { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html'; const f = resolve(root, '.' + p);
  if (!f.startsWith(root + '/') || !statSync(f).isFile()) throw 0; s.writeHead(200, {'content-type': types[extname(f)] || 'application/octet-stream'}); s.end(readFileSync(f)); } catch { s.writeHead(404); s.end(); } });
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = 'http://127.0.0.1:' + server.address().port, browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
try { for (const phone of [false, true]){
  const name = phone ? 'phone' : 'desktop', page = await (await browser.newContext({viewport: phone ? {width: 390, height: 844} : {width: 1280, height: 720}, isMobile: phone, hasTouch: phone})).newPage(), errors = [], asked = [];
  page.on('pageerror', e => errors.push(e.message));
  let lost = false;
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', r => { const dir = resolve(deps, 'node_modules/three'), f = resolve(dir, new URL(r.request().url()).pathname.split('/three@0.170.0/')[1]); return f.startsWith(dir + '/') ? r.fulfill({path: f, contentType: 'text/javascript'}) : r.abort(); });
  await page.route('https://lemuria-worlds.vercel.app/**', r => { const f = new URL(r.request().url()).pathname.split('/').pop(); if (!f.startsWith('estate-oak')) return r.fulfill({status: 404, body: ''}); asked.push(f);
    return lost && !f.includes('lod1') ? r.abort() : r.fulfill({path: join(models, f), contentType: 'model/gltf-binary', headers: {'access-control-allow-origin': '*'}}); });
  await page.route(/fonts\.(googleapis|gstatic)\.com/, r => r.fulfill({status: 200, contentType: 'text/css', body: ''}));
  const open = async () => { await page.goto(base + '/twin/'); await page.waitForFunction(() => !!window.__twin, null, {timeout: 90000}); await page.waitForFunction(() => __twin.placed.some(b => b.id === 's-l65-oak'), null, {timeout: 60000}); await page.evaluate(() => __twin.applyScenario(1)); };
  // Look at the house from (east, south, up) metres off its site.
  const look = (e, s, up) => page.evaluate(([e, s, up]) => { const t = __twin, b = t.placed.find(q => q.id === 's-l65-oak'), p = b.g.position; t.setMode('fly'); t.fly.target.set(p.x, p.y + 3, p.z); t.camera.position.set(p.x + e, p.y + up, p.z + s); t.fly.update(); }, [e, s, up]);
  const state = () => page.evaluate(() => { const b = __twin.placed.find(q => q.id === 's-l65-oak'), m = b.model; return {near: m.n.visible, far: m.f.visible, ready: !!m.ready, asked: !!m.asked, shown: m.g.visible, pad: b.pad_z}; });
  const picture = async n => { await page.waitForTimeout(2500); const buf = await page.screenshot({path: join(out, `l65-oak-${n}-${name}.jpg`), type: 'jpeg', quality: 72}); if (process.env.LOG_PICTURES) console.log(`PICTURE ${n}-${name} ${buf.toString('base64')}`); };
  try {
    // 1. From far off the light copy stands there and the large file is not asked for.
    await open(); await look(300, 420, 260); await page.waitForTimeout(1500); let s = await state();
    assert.ok(s.shown && s.far && !s.near && !s.asked, JSON.stringify(s)); assert.deepEqual(asked, ['estate-oak-sanctuary-lod1.glb']); await picture('far');
    // 2. Near, the detailed copy arrives and takes over.
    await look(-8, -88, 24); await page.waitForFunction(() => { const m = __twin.placed.find(q => q.id === 's-l65-oak').model; return m.ready && m.n.visible; }, null, {timeout: 90000});
    s = await state(); assert.ok(s.near && !s.far, JSON.stringify(s)); await picture('pond');
    // 3. It stands inside its plinth, on it, with the land below its floor everywhere.
    const fit = await page.evaluate(() => { const t = __twin, b = t.placed.find(q => q.id === 's-l65-oak'), V = b.g.position.constructor, lo = [1e9, 1e9], hi = [-1e9, -1e9], v = new V(); let base = 1e9, tris = 0; b.g.updateWorldMatrix(true, true);
      b.model.n.traverse(o => { if (!o.isMesh) return; const p = o.geometry.attributes.position; tris += (o.geometry.index ? o.geometry.index.count : p.count) / 3; if (/oak_leaf|boulder/.test(o.material.name)) return; for (let i = 0; i < p.count; i++){ v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).sub(b.g.position); lo[0] = Math.min(lo[0], v.x); hi[0] = Math.max(hi[0], v.x); lo[1] = Math.min(lo[1], v.z); hi[1] = Math.max(hi[1], v.z); base = Math.min(base, v.y); } });
      let over = -1e9; for (let u = -.5; u <= .5; u += .05) for (let q = -.5; q <= .5; q += .05){ const x = b.x + u * b.w, y = b.y + q * b.d; over = Math.max(over, t.grade(x, y, t.meshAt(x, y)) - b.pad_z); } return {lo, hi, base, tris, over, w: b.w, d: b.d}; });
    assert.ok(Math.max(-fit.lo[0], fit.hi[0]) <= fit.w / 2 + .3 && Math.max(-fit.lo[1], fit.hi[1]) <= fit.d / 2 + .3, JSON.stringify(fit)); assert.ok(Math.abs(fit.base) < .05 && fit.over < .3 && fit.tris > 100000, JSON.stringify(fit));
    await look(40, 78, 30); await picture('entrance');
    // 4. Its card says what it is and leads inside.
    const [cx, cy] = await page.evaluate(() => { const t = __twin, b = t.placed.find(q => q.id === 's-l65-oak'), v = b.g.position.clone(); v.y += 6; v.project(t.camera); const r = t.renderer.domElement.getBoundingClientRect(); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; });
    await (phone ? page.touchscreen.tap(cx, cy) : page.mouse.click(cx, cy)); await page.waitForFunction(() => !document.querySelector('#pcard').hidden && /Oak Sanctuary/.test(document.querySelector('#pcard').textContent), null, {timeout: 15000});
    assert.equal(await page.locator('#pcard-walk').isVisible(), true); await page.locator('#pcard-more').click();   // M2: a visitor's tap opens the small card; More opens the full card
    await page.waitForFunction(() => /Oak Sanctuary/.test(document.querySelector('#b-ins').textContent), null, {timeout: 15000});
    const card = await page.locator('#b-ins').textContent(); assert.match(card, /Oak Sanctuary/); assert.match(card, /Concept · candidate site · not surveyed, not permitted/); assert.match(card, /not the R10 Blender file/); assert.equal(await page.locator('#b-worlds').getAttribute('href'), row.worlds);
    // 5. When the large file never comes, the light copy stays.
    lost = true; await open(); await look(-8, -88, 24); await page.waitForTimeout(4000); s = await state(); assert.ok(s.asked && s.far && !s.near, JSON.stringify(s));
    assert.deepEqual(errors, []); console.log(name, 'passed', JSON.stringify(fit));
  } catch (e) { await page.screenshot({path: join(out, 'l65-oak-failure-' + name + '.png')}).catch(() => {}); console.log(name, 'errors', errors, 'asked', asked); throw e; }
  await page.context().close();
} } finally { await browser.close(); server.close(); }
