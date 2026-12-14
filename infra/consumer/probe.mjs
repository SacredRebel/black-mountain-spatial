// Three.js load/render probe for one GLB on one device profile (V44-C).
//   node infra/consumer/probe.mjs <release-dir> <device> <out-dir>
// release-dir holds release.json + files/ (as written by `asset promote` or the gate's staging).
// Serves it on 127.0.0.1 only, opens headless Chromium (SwiftShader WebGL) with the device's
// viewport, loads three@0.170.0 (the Spatial twin's pinned version) from LEMURIA_THREE,
// fetches the file through lemuria-assets.mjs (byte length + SHA-256 verified), parses it with
// GLTFLoader, frames it, renders, and records: parse ms, first-frame ms, drawn triangles,
// non-background pixel share, console errors, and a PNG screenshot. CPU rendering: timings are
// not device performance.
import http from 'node:http';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const [relDir, device, outDir] = process.argv.slice(2);
const three = process.env.LEMURIA_THREE;
if (!relDir || !device || !outDir || !three) {
  console.error('usage: LEMURIA_THREE=<node_modules/three> node probe.mjs <release-dir> <device> <out-dir>');
  process.exit(2);
}
const profiles = JSON.parse(await readFile(path.join(here, '..', 'contracts', 'device-profiles.json'), 'utf8')).profiles;
const prof = profiles[device];
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.html': 'text/html' };
const roots = { '/three/': three, '/consumer/': here, '/release/': path.resolve(relDir) };
const page_html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#20242a;overflow:hidden}</style>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script></head><body>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadAsset } from '/consumer/lemuria-assets.mjs';
const out = { errors: [] };
try {
  const t0 = performance.now();
  const { buffer, file, device } = await loadAsset('/release/release.json', { device: ${JSON.stringify(device)} });
  out.file = file; out.device = device; out.fetch_ms = performance.now() - t0;
  const t1 = performance.now();
  const gltf = await new Promise((res, rej) => new GLTFLoader().parse(buffer, '', res, rej));
  out.parse_ms = performance.now() - t1;
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  renderer.setSize(innerWidth, innerHeight); document.body.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x20242a);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x444444, 2.5)); const sun = new THREE.DirectionalLight(0xffffff, 2); sun.position.set(30, 60, 20); scene.add(sun);
  scene.add(gltf.scene);
  const box = new THREE.Box3().setFromObject(gltf.scene); const size = box.getSize(new THREE.Vector3()); const c = box.getCenter(new THREE.Vector3());
  out.bounds = { min: box.min.toArray(), max: box.max.toArray() };
  const cam = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.05, Math.max(size.length() * 10, 100));
  const r = size.length() * 0.75; cam.position.set(c.x + r * 0.8, c.y + r * 0.6, c.z + r * 0.9); cam.lookAt(c);
  const t2 = performance.now(); renderer.render(scene, cam); renderer.getContext().finish(); out.first_frame_ms = performance.now() - t2;
  out.triangles_drawn = renderer.info.render.triangles; out.draw_calls = renderer.info.render.calls;
  let meshes = 0, textures = 0; gltf.scene.traverse(o => { if (o.isMesh) { meshes++; for (const k of ['map','normalMap','roughnessMap','metalnessMap','emissiveMap','aoMap']) if (o.material?.[k]) textures++; } });
  out.meshes = meshes; out.texture_slots = textures;
  const gl = renderer.getContext(); const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight; const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let fg = 0; for (let i = 0; i < px.length; i += 16) if (Math.abs(px[i] - 0x20) + Math.abs(px[i+1] - 0x24) + Math.abs(px[i+2] - 0x2a) > 12) fg++;
  out.foreground_share = fg / (px.length / 16);
  renderer.setAnimationLoop(() => renderer.render(scene, cam));
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
} catch (e) { out.errors.push(String(e && e.message || e)); }
window.__probe = out;
</script></body></html>`;

const server = http.createServer(async (req, res) => {
  const u = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (u === '/' || u === '/probe.html') { res.writeHead(200, { 'content-type': 'text/html' }); return res.end(page_html); }
  const root = Object.keys(roots).find(k => u.startsWith(k));
  if (!root) { res.writeHead(404); return res.end(); }
  const p = path.resolve(roots[root], u.slice(root.length));
  if (!p.startsWith(path.resolve(roots[root]))) { res.writeHead(403); return res.end(); }
  try { const b = await readFile(p); res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await browser.newContext({ viewport: { width: prof.browser.viewport[0], height: prof.browser.viewport[1] },
  deviceScaleFactor: 1, isMobile: !!prof.browser.isMobile, hasTouch: !!prof.browser.hasTouch });
const page = await ctx.newPage();
const consoleErrors = [];
page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
page.on('pageerror', e => consoleErrors.push(String(e)));
await page.goto(`http://127.0.0.1:${port}/probe.html`);
await page.waitForFunction(() => window.__probe, null, { timeout: 180000 });
const out = await page.evaluate(() => window.__probe);
await mkdir(outDir, { recursive: true });
const shot = path.join(outDir, `${device}.png`);
await page.screenshot({ path: shot });
await browser.close(); server.close();
out.console_errors = consoleErrors; out.screenshot = path.basename(shot);
out.renderer = 'headless Chromium, SwiftShader (CPU) WebGL; three@0.170.0';
out.status = !out.errors.length && !consoleErrors.length && out.triangles_drawn > 0 && out.foreground_share > 0.01 ? 'passed' : 'failed';
await writeFile(path.join(outDir, `${device}.json`), JSON.stringify(out, null, 2));
console.log(JSON.stringify(out));
