// L72-06 in the real map: every building loads its near model, its card opens from Places, someone can walk up to it. Needs PW_ROOT and SPATIAL_EVIDENCE.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync, statSync, mkdirSync} from 'node:fs';
import {join, resolve, extname} from 'node:path';
import * as ui from './ui.mjs';
const deps = process.env.PW_ROOT, out = process.env.SPATIAL_EVIDENCE; if (!deps || !out) throw Error('PW_ROOT and SPATIAL_EVIDENCE required');
const {chromium} = createRequire(join(deps, 'package.json'))('playwright'), root = process.cwd(); mkdirSync(out, {recursive: true});
const types = {'.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.glb': 'model/gltf-binary'};
const server = createServer((req, res) => { try { let path = decodeURIComponent(new URL(req.url, 'http://localhost').pathname); if (path.endsWith('/')) path += 'index.html'; const file = resolve(root, '.' + path); if (!file.startsWith(root + '/') || !statSync(file).isFile()) throw 0; res.writeHead(200, {'Content-Type': types[extname(file)] || 'application/octet-stream'}); res.end(readFileSync(file)); } catch { res.writeHead(404); res.end(); } });
await new Promise(r => server.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + server.address().port;
const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']}), errors = [];
try {
  const page = await browser.newPage({viewport: {width: 1366, height: 768}}); page.setDefaultTimeout(180000); page.on('pageerror', e => errors.push(e.message)); page.on('console', m => { if (/L72|l72/.test(m.text())) errors.push(m.text()); });
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', route => { const rel = new URL(route.request().url()).pathname.split('/three@0.170.0/')[1], folder = resolve(deps, 'node_modules/three'), file = resolve(folder, rel || ''); return file.startsWith(folder + '/') ? route.fulfill({path: file, contentType: 'text/javascript'}) : route.abort(); });
  await page.goto(base + '/twin/?scenario=vision'); await ui.ready(page);
  const got = await page.evaluate(() => window.__twin.placed.filter(b => /^s-l72-/.test(b.id)).map(b => ({id: b.id, pad: b.pad?.length ?? 0, bank: +(b.pad_z - b.base_z).toFixed(1)}))); assert.equal(got.length, 12); assert.ok(got.every(g => g.pad > 2)); console.log(JSON.stringify(got));
  const cam = (e, t) => page.evaluate(([e, t]) => { const T = window.__twin, [ax, az] = T.S(e[0], e[1]), [bx, bz] = T.S(t[0], t[1]); T.flyTo?.stop?.(); T.camera.position.set(ax, e[2], az); T.rig?.target?.set?.(bx, t[2], bz); T.camera.lookAt(bx, t[2], bz); }, [e, t]);
  const shot = f => page.screenshot({path: join(out, f), timeout: 120000});
  for (const g of got){ const id = g.id; await page.evaluate(id => { const t = window.__twin, b = t.placed.find(q => q.id === id), r = b.d / 2 + 16; t.startWalk(b.x + 7, b.y - r, 350); }, id);
    await page.waitForFunction(id => window.__twin.placed.find(q => q.id === id).model.ready, id); await page.waitForTimeout(2500); await shot(`l72-walk-${id.slice(6)}.png`); }
  // L81-02: use the actual layer switch, not a camera or visibility override, to recover the sacred concept district.
  await ui.show(page,'map','places');
  await ui.land(page,'proposed');
  assert.equal(await ui.which(page),'proposed');
  await ui.find(page,'temple of resonance');
  assert.equal((await ui.rows(page)).filter(r=>r.id==='s-l72-grand-temple').length,0);
  await ui.land(page,'vision');
  assert.equal(await ui.which(page),'vision');
  await ui.find(page,'temple of resonance');
  assert.equal((await ui.rows(page)).filter(r=>r.id==='s-l72-grand-temple').length,1);
  await ui.pick(page,'s-l72-grand-temple');
  await ui.card(page,/Temple of Resonance/);
  assert.match(await ui.text(page),/Explore full virtual temple/);
  await shot('l81-02-sacred-discovery.png');
  // Its card in Places leads inside, on this map: real floors, the walls hold, and the card says it is a proposal.
  await ui.find(page, 'temple of resonance'); await ui.pick(page, (await ui.rows(page)).find(r => r.id === 's-l72-grand-temple' || /Temple of Resonance/.test(r.name)).id); await ui.card(page, /Temple of Resonance/); assert.match(await ui.text(page), /Concept/); await ui.press(page, 'Go inside'); await ui.walking(page);
  await page.waitForFunction(() => { const t = window.__twin, b = t.placed.find(q => q.id === 's-l72-grand-temple'), p = t.walkPos; return t.mode === 'walk' && Math.abs(p.x-b.x) < b.w/2 && Math.abs(p.y-b.y) < b.d/2 && Math.abs(p.z-b.pad_z) < .5; }); await page.waitForTimeout(2500); await shot('l72-inside-temple.png');
  assert.deepEqual(errors, []); console.log('L72 in the map: 12 near models ready, no errors');
} finally { await browser.close(); server.close(); }
