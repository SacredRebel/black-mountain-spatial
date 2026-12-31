// Shared by the M3 browser checks: a local server and real Edge with the machine's own graphics.
// PW_ROOT: a folder with playwright (else the global one is given). THREE_ROOT, WORLDS_ROOT: local copies of three.js and of Lemuria Worlds' avatars, optional.
import { createRequire } from 'node:module'; import { createServer } from 'node:http'; import { readFileSync, statSync, mkdirSync } from 'node:fs'; import { resolve, extname, sep } from 'node:path';
const { chromium } = createRequire(import.meta.url)(process.env.PW_ROOT || 'playwright'), root = resolve(process.env.TWIN_ROOT || '.');
const TYPE = { '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.css': 'text/css', '.svg': 'image/svg+xml', '.mjs': 'text/javascript', '.js': 'text/javascript', '.woff2': 'font/woff2' };
export const out = resolve(process.env.SPATIAL_EVIDENCE || 'evidence/m3'); mkdirSync(out, { recursive: true });
/** wide: 1280 px with a mouse; otherwise a 390 px phone; size: another one. framed: the map inside another page's frame, as Lemuria Worlds shows it. */
export async function open({ wide = true, size, framed = false, query = '', before } = {}) {
  const server = createServer((q, r) => { try { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname);
    if (p === '/frame') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end('<body style="margin:0"><input id="own"><iframe id="map" style="border:0;width:100vw;height:95vh" src="/twin/"></iframe>'); }
    if (p.endsWith('/')) p += 'index.html'; const f = resolve(root, '.' + p); if (!f.startsWith(root + sep) || !statSync(f).isFile()) throw 0; r.writeHead(200, { 'Content-Type': TYPE[extname(f)] || 'application/octet-stream' }); r.end(readFileSync(f)); } catch { r.writeHead(404); r.end(); } });
  await new Promise(r => server.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] } : { channel: 'msedge', args: ['--use-angle=d3d11', '--enable-gpu'] });   // CHROMIUM_PATH: a computer without Edge or a graphics card
  const ctx = await browser.newContext(wide ? { viewport: size || { width: 1280, height: 800 } } : { viewport: size || { width: 390, height: 844 }, isMobile: true, hasTouch: true }), page = await ctx.newPage(), errors = []; page.setDefaultTimeout(60000);
  page.on('pageerror', e => errors.push(e.message));
  // a tab that dies says why: the browser's own words, and what the page held shortly before
  { process.on('uncaughtException', e => { console.error(e); setTimeout(() => process.exit(1), 1500); }); const c = await browser.newBrowserCDPSession(), t0 = Date.now(); let held = ''; await c.send('Target.setDiscoverTargets', { discover: true }); c.on('Target.targetCrashed', e => console.log('TAB DIED after', Math.round((Date.now() - t0) / 1000), 's:', e.status, (e.errorCode >>> 0).toString(16), held)); const p = await ctx.newCDPSession(page); await p.send('Performance.enable'); setInterval(() => p.send('Performance.getMetrics').then(({ metrics }) => { const m = Object.fromEntries(metrics.map(q => [q.name, q.value])); held = `heap ${Math.round(m.JSHeapUsedSize / 1e6)} of ${Math.round(m.JSHeapTotalSize / 1e6)} MB`; }).catch(() => {}), 3000).unref(); }
  if (process.env.THREE_ROOT) await ctx.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', rt => rt.fulfill({ path: resolve(process.env.THREE_ROOT, new URL(rt.request().url()).pathname.split('/three@0.170.0/')[1]), contentType: 'text/javascript' }));
  if (process.env.WORLDS_ROOT) await ctx.route('**/assets/avatars/*.glb', rt => rt.fulfill({ path: resolve(process.env.WORLDS_ROOT, new URL(rt.request().url()).pathname.split('/').pop()), contentType: 'model/gltf-binary', headers: { 'Access-Control-Allow-Origin': '*' } }));
  // a controller that lies on the desk, for the checks that need one
  await ctx.addInitScript(() => { window.__pad = null; navigator.getGamepads = () => [window.__pad]; });
  await before?.(page);
  await page.goto(base + (framed ? '/frame' : '/twin/' + query), { waitUntil: 'domcontentloaded', timeout: 90000 });
  const map = framed ? await (await page.waitForSelector('#map')).contentFrame() : page;
  await map.waitForFunction(() => window.__twin?.world && window.__twin.menu && document.querySelector('#loading')?.offsetParent == null, null, { timeout: 120000 });
  return { page, map, errors, close: async () => { await browser.close(); server.close(); } };
}
/** An open, flat piece of the ranch with room to walk: nothing solid within `r` metres. */
export const meadow = (map, r = 60) => map.evaluate(r => { const t = __twin, w = t.world, G = w.grid; let best = null;
  for (let y = 400; y < 2600; y += 40) for (let x = 400; x < 2600; x += 40) { let lo = 1e9, hi = -1e9, ok = true; for (let a = 0; a < 12 && ok; a++) for (let d = 0; d <= r; d += r / 3) { const X = x + Math.cos(a * Math.PI / 6) * d, Y = y + Math.sin(a * Math.PI / 6) * d; if (!G.open(X, Y) || t.T.buildings.some(b => Math.hypot(b.x - X, b.y - Y) < 25)) { ok = false; break; } const z = t.meshAt(X, Y); lo = Math.min(lo, z); hi = Math.max(hi, z); } if (ok && (!best || hi - lo < best[2])) best = [x, y, hi - lo]; }
  return best; }, r);
