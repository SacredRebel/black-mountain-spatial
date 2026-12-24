// A new version of a building's model arrives, whatever its file is called.
//   node scripts/l71/new_version.mjs <file.glb> [--for <model, building or site id>] [--far <light copy.glb>] [--write]
// Finds the building it is for, measures the file, and says what changes. With --write it changes twin/data/placements.json and takes
// the old picture away, so that the check of Places takes a new one. It never edits the delivered file.
// A building that Lemuria Worlds serves (its address starts with https://) is swapped there: docs/design/new-version-of-an-asset.md in that repository.
import {existsSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {basename, dirname, join, relative, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {pictureSize} from '../../twin/arrivals.mjs';
import {thumbOf} from '../../twin/collection.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url)), DATA = join(root, 'twin/data/placements.json');
const mul = (a, b) => { const o = Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const local = n => { if (n.matrix) return n.matrix; const [x, y, z, w] = n.rotation ?? [0, 0, 0, 1], [a, b, c] = n.scale ?? [1, 1, 1], [p, q, r] = n.translation ?? [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * a, 2 * (x * y + z * w) * a, 2 * (x * z - y * w) * a, 0, 2 * (x * y - z * w) * b, (1 - 2 * (x * x + z * z)) * b, 2 * (y * z + x * w) * b, 0, 2 * (x * z + y * w) * c, 2 * (y * z - x * w) * c, (1 - 2 * (x * x + y * y)) * c, 0, p, q, r, 1]; };
/** Triangles, draws, size and pictures of a GLB. The size comes from the bounds that every glTF file states. */
export function measure(bytes){ const b = new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength), v = new DataView(b.buffer, b.byteOffset, b.byteLength); if (v.getUint32(0, true) !== 0x46546c67) throw Error('not a .glb file');
  const n = v.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(b.subarray(20, 20 + n))), bin = b.subarray(28 + n), low = [1e9, 1e9, 1e9], high = [-1e9, -1e9, -1e9]; let triangles = 0, draws = 0;
  const walk = (i, up) => { const q = j.nodes[i], m = mul(up, local(q)); if (q.mesh !== undefined && q.name !== 'collider') for (const p of j.meshes[q.mesh].primitives){ const a = j.accessors[p.attributes.POSITION]; draws++; triangles += (p.indices === undefined ? a.count : j.accessors[p.indices].count) / 3;
      for (let k = 0; k < 8; k++){ const c = [0, 1, 2].map(d => (k >> d & 1 ? a.max : a.min)[d]); for (let d = 0; d < 3; d++){ const x = m[d] * c[0] + m[4 + d] * c[1] + m[8 + d] * c[2] + m[12 + d]; low[d] = Math.min(low[d], x); high[d] = Math.max(high[d], x); } } } for (const c of q.children ?? []) walk(c, m); };
  for (const i of j.scenes[j.scene ?? 0].nodes) walk(i, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  return {triangles, draws, size: [0, 1, 2].map(d => +(high[d] - low[d]).toFixed(2)), pictures: (j.images ?? []).map(q => { const w = j.bufferViews[q.bufferView]; return w ? pictureSize(bin.subarray(w.byteOffset ?? 0, (w.byteOffset ?? 0) + w.byteLength)) : null; }), unread: (j.extensionsRequired ?? []).filter(e => /draco|meshopt|basisu/i.test(e))}; }
const words = s => new Set(String(s).toLowerCase().replace(/\.glb$/, '').split(/[^a-z0-9]+/).filter(w => w.length > 2 && !/^(the|house|building|final|new|lod\d?|v\d+|\d+k?|drawn|mw|l\d+)$/.test(w)));
const number = s => /(sg|le|ev|wr|sa|ce|lp|ag|mw)[-_ ]?(\d{2})(?!\d)/i.exec(String(s))?.slice(1).join('-').toLowerCase();
/** The row a file is for: {row, why}, or {nearest} when it is not sure. */
export function rowFor(file, rows, size, ask){ const stem = basename(file).replace(/\.glb$/i, '').toLowerCase(), fits = r => { const a = [...r.footprint].sort((x, y) => x - y), b = [size[0], size[2]].sort((x, y) => x - y); return a.every((v, i) => Math.abs(v - b[i]) <= Math.max(2, v * .2)); };
  if (ask){ const row = rows.find(r => r.model === ask || r.site?.id === ask || r.ids?.includes(ask)); return row ? {row, why: 'you said so'} : {nearest: []}; }
  const same = rows.find(r => r.model.toLowerCase() === stem || basename(r.file, '.glb').toLowerCase() === stem); if (same) return {row: same, why: 'same name'};
  const no = number(stem), hit = no ? rows.filter(r => number(r.model) === no) : []; if (hit.length === 1) return {row: hit[0], why: 'same catalogue number'};
  const w = words(stem), list = rows.map(r => { const q = new Set([...words(r.model), ...words(r.name)]); return {r, n: [...w].filter(x => q.has(x)).length / Math.max(1, Math.min(w.size, words(r.name).size))}; }).sort((a, b) => b.n - a.n || fits(b.r) - fits(a.r)), good = list.filter(q => q.n >= .99 && fits(q.r));
  return good.length === 1 ? {row: good[0].r, why: 'same words and the same size'} : {nearest: list.filter(q => q.n > 0).slice(0, 5).map(q => q.r.model)}; }
/** What changes in the row. A map-only model points at the new files; every row takes the new size and drops the map's own facade. */
export function renew(row, m, {file, far} = {}){ const [w, h, d] = m.size, was = row.footprint, out = {...row}; delete out.dress; if (!/^https:/.test(row.file) && file) Object.assign(out, {file, far: far ?? row.far});
  if (!/^https:/.test(row.file) || Math.abs(w - was[0]) > Math.max(2, was[0] * .2) || Math.abs(d - was[1]) > Math.max(2, was[1] * .2)) Object.assign(out, {footprint: [w, d], height: h}); return out; }

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href){
  const arg = k => { const i = process.argv.indexOf('--' + k); return i < 0 ? null : process.argv[i + 1]; }, file = process.argv[2]; if (!file || !existsSync(file)) throw Error('Name the delivered .glb first.');
  const doc = JSON.parse(readFileSync(DATA, 'utf8')), m = measure(readFileSync(file)), hit = rowFor(file, doc.placements, m.size, arg('for')); console.log(`${basename(file)}: ${m.triangles} triangles in ${m.draws} draws, ${m.size.join(' x ')} m (width, height, depth), pictures ${m.pictures.map(p => p?.join('x') ?? '?').join(', ') || 'none'}`);
  if (m.unread.length){ console.log('Stop: the map cannot read ' + m.unread.join(', ') + '. Ask for a plain export.'); process.exit(1); } if (!hit.row){ console.log('Not sure which building this is. Nearest: ' + (hit.nearest.join(', ') || 'none') + '. Say it with --for <id>.'); process.exit(2); }
  const served = /^https:/.test(hit.row.file), at = f => relative(join(root, 'twin'), resolve(f)).split('\\').join('/'), now = renew(hit.row, m, {file: at(file), far: arg('far') && at(arg('far'))}), thumb = join(root, 'twin', thumbOf(hit.row.model)); console.log(`For ${hit.row.name} (${hit.row.model}), ${hit.why}.`);
  for (const k of ['file', 'far', 'footprint', 'height', 'dress']) if (JSON.stringify(now[k]) !== JSON.stringify(hit.row[k])) console.log(`  ${k}: ${JSON.stringify(hit.row[k])} becomes ${JSON.stringify(now[k]) ?? 'nothing'}`);
  if (served) console.log('  Its file is served by Lemuria Worlds: swap it there, the address stays.'); else if (!arg('far')) console.log('  No light copy given: the old one stays. In lemuria-worlds, node scripts/assets/swap.mjs <file.glb> --light-copy <out.glb> makes one.');
  if (process.argv.includes('--write')){ doc.placements[doc.placements.indexOf(hit.row)] = now; writeFileSync(DATA, JSON.stringify(doc, null, 1) + '\n'); rmSync(thumb, {force: true}); console.log('Done. Run the tests; the check "m2-thumbs" on a duet/ branch takes the new picture and prints it.'); } }
