// L66-04: ten contemplative spaces, their models, drawings and map rows; two asked-for places held for consultation.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {build, rows, ORDER, HELD} from '../docs/master-plan/l66-04/manifest_l66.mjs';

const root = new URL('../', import.meta.url), at = p => new URL(p, root), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8')), L = 'docs/master-plan/l66-04/';
const M = read(L + 'manifest-l66-04.json'), P = read('twin/data/placements.json').placements, T = read('twin/data/twin.json');
const glb = f => { const b = fs.readFileSync(at(f)); assert.equal(b.readUInt32LE(0), 0x46546C67, f); assert.equal(b.readUInt32LE(8), b.length, f + ' is whole'); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };

test('the manifest matches the files on disk, hash for hash', () => { assert.deepEqual(M, JSON.parse(JSON.stringify(build()))); assert.deepEqual(M.spaces.map(s => s.slug), ORDER); });

test('the White Buffalo temple and the Indigenous Wisdom Center stay held: named, with a reason, and with no design', () => {
  assert.deepEqual(M.held.map(h => h.id), ['L66-MW-01', 'L66-MW-03']);
  for (const h of HELD){ assert.equal(h.status, 'held'); assert.deepEqual(Object.keys(h).sort(), ['id', 'name', 'status', 'why']); }
  assert.deepEqual(fs.readdirSync(at(L + 'concepts')).sort(), [...ORDER].sort());
  assert.ok(!P.some(r => /l66-mw-0[13]\b/i.test(r.site?.id ?? '')));
});

test('every model has a walk mesh, a start, a tour, sound and a light far copy', () => {
  for (const s of M.spaces){
    const j = glb(L + s.lod0.file), far = glb(L + s.lod1.file), i = j.nodes[0].extras.interaction;
    assert.ok(j.nodes.some(n => n.name === 'collider'), s.slug); assert.equal(far.meshes.length, s.draws[1]); assert.ok(s.draws[1] <= 2 && s.triangles[1] < 12000 && s.lod1.bytes < 600000, s.slug);
    assert.ok(s.lod0.bytes < 5e6 && s.triangles[0] < 1e5 && s.draws[0] <= 24, s.slug);
    assert.ok(i.spawn.length === 3 && i.tour.length >= 5 && i.audio.length >= 2 && i.rooms.length >= 2, s.slug);
    assert.equal(s.skyline.length, 72); assert.ok(s.top_m <= 10.668, s.slug + ' is under 35 ft');
  }
});

test('the map rows come from the manifest, stand outside territory G and link to Worlds', () => {
  const mine = P.filter(r => /^s-l66-mw-/.test(r.site?.id ?? '')); assert.deepEqual(mine.map(({walkable, ...r}) => r), rows(M)); assert.equal(mine.length, 10);
  for (const r of mine){ assert.notEqual(r.site.territory, 'G'); assert.ok(r.height * 1 >= 0 && r.near_on_approach); for (const f of [r.file, r.far]) assert.ok(fs.existsSync(new URL(f, at('twin/index.html'))), f); assert.ok(T.vision.some(v => v.letter === r.site.territory)); }
  assert.equal(read('twin/data/concept-sites.json').sites.find(s => s.asset_id === 'L63-SA-01').model_site, 's-l66-mw-04');
});

test('no text claims a measured, healing or endorsed result', () => {
  for (const s of M.spaces){ if (s.acoustics) assert.match(s.acoustics.status, /computed estimate/); assert.doesNotMatch(JSON.stringify(s), /\bheals?\b|\bcures?\b|endorsed|certified|perfect acoustics/i); }
});
