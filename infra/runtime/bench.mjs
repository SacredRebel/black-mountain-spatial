// Asset optimisation benchmark on real GLBs: size, encode time and runtime cost per variant.
//
//   node infra/runtime/bench.mjs --out DIR GLB [GLB ...]
//
// Variants (glTF Transform 4.5.1, KTX-Software 4.4.2 from infra/tools.lock.json):
//   base       the file as delivered
//   lossless   dedup + prune + weld (no extension added; every app and the twin can load it)
//   meshopt    reorder + quantize + EXT_meshopt_compression (adds KHR_mesh_quantization, EXT_meshopt_compression)
//   etc1s      KTX2 Basis ETC1S textures (KHR_texture_basisu)   - only when the GLB has textures
//   uastc      KTX2 Basis UASTC textures (KHR_texture_basisu)   - only when the GLB has textures
// Each variant is then loaded by load-harness.mjs (profile bench-ktx2: meshopt + KTX2 decoders) and the
// app-compatibility of its extensions is read from infra/contracts/capabilities.json. Nothing is uploaded.
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFileSync, mkdirSync, readFileSync, statSync, writeFileSync} from 'node:fs';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup, prune, weld, reorder, quantize, meshopt} from '@gltf-transform/functions';
import {MeshoptEncoder, MeshoptDecoder} from 'meshoptimizer';

const here = dirname(fileURLToPath(import.meta.url));
const infra = resolve(here, '..');
const args = process.argv.slice(2);
const oi = args.indexOf('--out'); const out = resolve(oi >= 0 ? args.splice(oi, 2)[1] : 'bench-out');
const files = args.map(a => resolve(a));
const caps = JSON.parse(readFileSync(join(infra, 'contracts', 'capabilities.json'), 'utf8'));
const ktxBin = resolve(process.env.LEMURIA_TOOLS || join(process.env.HOME, '.lemuria-tools'), 'ktx', 'bin');
const cli = join(here, 'node_modules', '.bin', 'gltf-transform');
const sha = p => createHash('sha256').update(readFileSync(p)).digest('hex');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder});
mkdirSync(join(out, 'variants'), {recursive: true});

function appsThatLoad(ext) {
  return Object.entries(caps.apps).filter(([, v]) => v?.runtime_3d?.consumes_glb)
    .filter(([, v]) => ext.every(e => (v.runtime_3d.extensions_decodable || []).includes(e)) && (ext.length || true))
    .map(([k]) => k);
}

const rows = [];
for (const file of files) {
  const stem = basename(file, '.glb');
  const doc0 = await io.read(file);
  const textures = doc0.getRoot().listTextures().length;
  const variants = [['base', async p => copyFileSync(file, p)],
    ['lossless', async p => { const d = await io.read(file); await d.transform(dedup(), prune(), weld()); await io.write(p, d); }],
    ['meshopt', async p => { const d = await io.read(file); await d.transform(dedup(), prune(), weld(), reorder({encoder: MeshoptEncoder}), quantize(), meshopt({encoder: MeshoptEncoder, level: 'medium'})); await io.write(p, d); }]];
  if (textures) for (const mode of ['etc1s', 'uastc'])
    variants.push([mode, async p => execFileSync(cli, [mode, file, p], {env: {...process.env, PATH: `${ktxBin}:${process.env.PATH}`}, stdio: 'pipe'})]);
  for (const [name, make] of variants) {
    const p = join(out, 'variants', `${stem}--${name}.glb`);
    const t = performance.now();
    try { await make(p); } catch (e) { rows.push({source: stem, variant: name, error: String(e.stderr || e.message).slice(0, 400)}); continue; }
    const encode_ms = performance.now() - t;
    const d = await io.read(p);
    const ext = d.getRoot().listExtensionsUsed().map(e => e.extensionName).sort();
    rows.push({source: stem, source_sha256: sha(file), variant: name, path: p, bytes: statSync(p).size, sha256: sha(p),
      encode_ms: Math.round(encode_ms), extensions_used: ext, textures, apps_that_load: appsThatLoad(ext)});
  }
}
// runtime cost of every produced variant, through the real loader path
const produced = rows.filter(r => r.path).map(r => r.path);
let harness = null;
try {
  execFileSync(process.execPath, [join(here, 'load-harness.mjs'), '--app', 'bench-ktx2', '--out', join(out, 'harness'), ...produced], {stdio: 'inherit'});
} catch { /* failures are recorded per file in the harness JSON */ }
try { harness = JSON.parse(readFileSync(join(out, 'harness', 'bench-ktx2.harness.json'), 'utf8')); } catch { harness = null; }
for (const r of rows) {
  const h = harness?.results.find(x => x.glb.path === r.path);
  if (h) Object.assign(r, {load_ok: h.ok, load_error: h.error, parse_ms: h.parse_ms, first_frame_ms: h.first_frame_ms, triangles: h.render_info?.triangles,
    geometry_bytes: h.geometry_bytes, texture_bytes_uploaded: h.texture_bytes_uploaded, texture_bytes_by_kind: h.texture_bytes_by_kind,
    heap_delta_bytes: h.heap_delta_bytes, max_texture_px: h.max_texture_px});
}
const base = Object.fromEntries(rows.filter(r => r.variant === 'base').map(r => [r.source, r.bytes]));
for (const r of rows) if (r.bytes && base[r.source]) r.bytes_vs_base = +(r.bytes / base[r.source]).toFixed(3);
const report = {schema: 'lemuria-asset-bench/1', tools: {'gltf-transform': '4.5.1', meshoptimizer: '0.18.1', ktx: execFileSync(join(ktxBin, 'ktx'), ['--version']).toString().trim(), three: '0.176.0'},
  environment: harness?.environment ?? null, rows};
writeFileSync(join(out, 'bench.json'), JSON.stringify(report, null, 1) + '\n');
const md = ['| source | variant | bytes | vs base | encode ms | parse ms | first frame ms | geometry B | texture B uploaded | extensions | apps that load it |', '|---|---|--:|--:|--:|--:|--:|--:|--:|---|---|'];
for (const r of rows) md.push(r.error ? `| ${r.source} | ${r.variant} | error | | | | | | | ${r.error.split('\n')[0]} | |` :
  `| ${r.source} | ${r.variant} | ${r.bytes} | ${r.bytes_vs_base ?? ''} | ${r.encode_ms} | ${r.parse_ms?.toFixed(1) ?? '-'} | ${r.first_frame_ms?.toFixed(1) ?? '-'} | ${r.geometry_bytes ?? '-'} | ${r.texture_bytes_uploaded ?? '-'} | ${r.extensions_used.join(', ') || 'none'} | ${r.apps_that_load.join(', ') || 'none'} |`);
writeFileSync(join(out, 'bench.md'), md.join('\n') + '\n');
console.log(md.join('\n'));
