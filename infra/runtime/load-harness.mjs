// Runtime load harness: each app's pinned three.js loader, in a real browser, on real GLB bytes.
//
//   node infra/runtime/load-harness.mjs --app <playground-app|lemuria-worlds|black-mountain-spatial|bench-ktx2> \
//        --out DIR GLB [GLB ...]
//
// What it is: the loader path the app ships (three version, decoders registered) from
// infra/contracts/capabilities.json; for the twin, its real preflight (twin/asset-preflight.mjs) runs first.
// What it is not: the app UI, collision or navigation. Receipts record this as acceptance_level "harness".
// Rendering is software WebGL (SwiftShader) in headless Chromium, so times are CPU-bound and only
// comparable with each other, never with a phone or GPU. Every number is measured; nothing is estimated
// except texture_gpu_bytes_by_format, which is labelled as computed.
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync, existsSync} from 'node:fs';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const infra = resolve(here, '..');
const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { ({chromium} = createRequire('/usr/lib/node_modules/')('playwright')); }

const args = process.argv.slice(2);
const opt = k => { const i = args.indexOf(k); if (i < 0) return null; const v = args[i + 1]; args.splice(i, 2); return v; };
const app = opt('--app'), out = resolve(opt('--out') || '.');
const workspace = resolve(process.env.LEMURIA_WORKSPACE || resolve(infra, '..', '..'));
const glbs = args.map(a => resolve(a));
if (!app || !glbs.length) { console.error('usage: load-harness.mjs --app APP --out DIR GLB...'); process.exit(2); }

const caps = JSON.parse(readFileSync(join(infra, 'contracts', 'capabilities.json'), 'utf8'));
const PROFILES = {
  'playground-app': {three: 'three', meshopt: false, ktx2: false, preflight: null},
  'lemuria-worlds': {three: 'three', meshopt: true, ktx2: false, preflight: null},
  'black-mountain-spatial': {three: 'three-0170', meshopt: false, ktx2: false,
    preflight: join(workspace, 'black-mountain-spatial', 'twin', 'asset-preflight.mjs')},
  // Not an app: what a KTX2 + meshopt capability would cost (benchmark only; capabilities.json says no app has it).
  'bench-ktx2': {three: 'three', meshopt: true, ktx2: true, preflight: null},
};
const prof = PROFILES[app];
if (!prof) { console.error('unknown --app ' + app); process.exit(2); }
const rt = caps.apps?.[app]?.runtime_3d;
if (app !== 'bench-ktx2') {
  const want = rt?.three, have = JSON.parse(readFileSync(join(here, 'node_modules', prof.three, 'package.json'), 'utf8')).version;
  if (want !== have) { console.error(`capabilities.json says ${app} runs three ${want}; harness has ${have}`); process.exit(2); }
}
if (prof.preflight && !existsSync(prof.preflight)) { console.error('twin preflight not found: ' + prof.preflight); process.exit(2); }

const threeDir = join(here, 'node_modules', prof.three);
const sha256 = b => createHash('sha256').update(b).digest('hex');
const page_html = `<!doctype html><meta charset=utf-8><body style="margin:0;background:#000">
<canvas id=c width=640 height=480></canvas>
<script type=importmap>{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type=module>
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
${prof.meshopt ? "import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';" : ''}
${prof.ktx2 ? "import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js';" : ''}
${prof.preflight ? "import {preflightGLB} from '/twin/asset-preflight.mjs';" : ''}
window.run = async (url) => {
  const r = {};
  const renderer = new THREE.WebGLRenderer({canvas: document.getElementById('c'), antialias: false, preserveDrawingBuffer: true});
  try {
    const t0 = performance.now();
    const bytes = new Uint8Array(await (await fetch(url)).arrayBuffer());
    r.fetch_ms = performance.now() - t0;
    ${prof.preflight ? "const tp = performance.now(); preflightGLB(bytes); r.preflight_ms = performance.now() - tp;" : ''}
    const heap0 = performance.memory?.usedJSHeapSize ?? null;
    const loader = new GLTFLoader();
    ${prof.meshopt ? 'loader.setMeshoptDecoder(MeshoptDecoder);' : ''}
    ${prof.ktx2 ? "const k = new KTX2Loader().setTranscoderPath('/three/examples/jsm/libs/basis/').detectSupport(renderer); loader.setKTX2Loader(k);" : ''}
    const t1 = performance.now();
    const gltf = await loader.parseAsync(bytes.buffer, '');
    r.parse_ms = performance.now() - t1;
    const scene = new THREE.Scene(); scene.add(gltf.scene);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x404040, 2)); const d = new THREE.DirectionalLight(0xffffff, 2); d.position.set(5, 10, 7); scene.add(d);
    const box = new THREE.Box3().setFromObject(gltf.scene), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    r.world_bounds = {min: box.min.toArray(), max: box.max.toArray()};
    const cam = new THREE.PerspectiveCamera(50, 640 / 480, Math.max(size.length() / 1000, 0.01), size.length() * 10 + 1);
    cam.position.copy(c).add(new THREE.Vector3(size.length() * 0.6, size.length() * 0.45, size.length() * 0.6)); cam.lookAt(c);
    let geo = 0, tex = 0, texByFmt = {}; const seenG = new Set(), seenT = new Set();
    gltf.scene.traverse(o => { if (!o.isMesh) return;
      if (!seenG.has(o.geometry)) { seenG.add(o.geometry); for (const a of Object.values(o.geometry.attributes)) geo += a.array.byteLength; if (o.geometry.index) geo += o.geometry.index.array.byteLength; }
      for (const m of [].concat(o.material)) for (const v of Object.values(m)) if (v && v.isTexture && !seenT.has(v)) { seenT.add(v);
        const w = v.image?.width ?? 0, h = v.image?.height ?? 0;
        if (v.isCompressedTexture) { const b = (v.mipmaps || []).reduce((s, mm) => s + (mm.data?.byteLength ?? 0), 0); tex += b; texByFmt['compressed:' + v.format] = (texByFmt['compressed:' + v.format] || 0) + b; }
        else { const b = Math.round(w * h * 4 * 4 / 3); tex += b; texByFmt.rgba8 = (texByFmt.rgba8 || 0) + b; }
        r.max_texture_px = Math.max(r.max_texture_px || 0, w, h); } });
    const t2 = performance.now(); renderer.render(scene, cam); renderer.getContext().finish(); r.first_frame_ms = performance.now() - t2;
    const t3 = performance.now(); for (let i = 0; i < 10; i++) renderer.render(scene, cam); renderer.getContext().finish(); r.frame_ms_avg10 = (performance.now() - t3) / 10;
    r.render_info = {calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures};
    r.geometry_bytes = geo; r.texture_bytes_uploaded = tex; r.texture_bytes_by_kind = texByFmt;
    r.heap_delta_bytes = heap0 == null ? null : (performance.memory.usedJSHeapSize - heap0);
    const px = new Uint8Array(640 * 480 * 4); const gl = renderer.getContext(); gl.readPixels(0, 0, 640, 480, gl.RGBA, gl.UNSIGNED_BYTE, px);
    let lit = 0; for (let i = 0; i < px.length; i += 4) if (px[i] | px[i + 1] | px[i + 2]) lit++;
    r.nonblank_ratio = lit / (640 * 480);
    r.ok = r.nonblank_ratio > 0.001;
    if (!r.ok) r.error = 'rendered frame is blank';
  } catch (e) { r.ok = false; r.error = String(e && e.message || e); }
  finally { renderer.dispose(); }
  return r;
};
window.ready = true;
</script>`;

const types = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary'};
mkdirSync(out, {recursive: true});
const browser = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-precise-memory-info']});
const results = [];
try {
  for (const file of glbs) {
    const bytes = readFileSync(file);
    const page = await browser.newPage({viewport: {width: 640, height: 480}, deviceScaleFactor: 1});
    const consoleErrors = [];
    page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 300)); });
    await page.route('http://harness.local/**', route => {
      const u = new URL(route.request().url()); const p = decodeURIComponent(u.pathname);
      if (p === '/') return route.fulfill({body: page_html, contentType: 'text/html'});
      if (p === '/asset.glb') return route.fulfill({body: bytes, contentType: 'model/gltf-binary'});
      let f = null;
      if (p.startsWith('/three/')) f = join(threeDir, p.slice(7));
      if (p === '/twin/asset-preflight.mjs' && prof.preflight) f = prof.preflight;
      if (!f || !existsSync(f)) return route.fulfill({status: 404, body: 'not found'});
      return route.fulfill({body: readFileSync(f), contentType: types[f.slice(f.lastIndexOf('.'))] || 'application/octet-stream'});
    });
    // Any request outside the harness origin is a third-party fetch: refuse and record it.
    const thirdParty = [];
    await page.route(u => !u.href.startsWith('http://harness.local/'), r => { thirdParty.push(r.request().url()); return r.abort(); });
    await page.goto('http://harness.local/');
    await page.waitForFunction('window.ready === true', null, {timeout: 30000});
    const r = await page.evaluate(u => window.run(u), 'http://harness.local/asset.glb');
    const stem = basename(file, '.glb');
    const shot = join(out, `${app}--${stem}.png`);
    await page.locator('#c').screenshot({path: shot});
    await page.close();
    results.push({app, three: JSON.parse(readFileSync(join(threeDir, 'package.json'), 'utf8')).version,
      decoders: {meshopt: prof.meshopt, ktx2: prof.ktx2, twin_preflight: Boolean(prof.preflight)},
      glb: {path: file, bytes: bytes.length, sha256: sha256(bytes)}, ...r,
      third_party_requests: thirdParty, console_errors: consoleErrors,
      screenshot: {path: basename(shot), sha256: sha256(readFileSync(shot))}});
    const last = results.at(-1);
    console.log(`${last.ok ? 'PASS' : 'FAIL'} ${app} ${stem} ${bytes.length}B parse=${(r.parse_ms ?? NaN).toFixed(1)}ms frame=${(r.first_frame_ms ?? NaN).toFixed(1)}ms tris=${r.render_info?.triangles ?? '-'}${r.error ? ' :: ' + r.error : ''}`);
  }
} finally { await browser.close(); }
const env = {node: process.version, chromium: browser.version?.() ?? null, gl: 'SwiftShader (software)', note: 'times are CPU software-rendering times'};
const doc = {schema: 'lemuria-load-harness/1', app, environment: env, results};
writeFileSync(join(out, `${app}.harness.json`), JSON.stringify(doc, null, 1) + '\n');
console.log(`wrote ${join(out, app + '.harness.json')}`);
process.exit(results.every(r => r.ok) ? 0 : 1);
