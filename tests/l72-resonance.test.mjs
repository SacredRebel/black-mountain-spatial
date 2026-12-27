// L72-06: Temple of Resonance, seven chambers and the Sanctuary District buildings on the map as candidate concepts.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {rows} from '../docs/master-plan/l72-06/manifest_l72.mjs';
import {inLayer} from '../docs/master-plan/l63/site_l63.mjs';
const at = p => new URL('../' + p, import.meta.url), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8')), L = 'docs/master-plan/l72-06/';
const P = read('twin/data/placements.json').placements, T = read('twin/data/twin.json'), M = read(L + 'models-l72.json').models, S = read(L + 'sites-l72.json').sites, mine = P.filter(r => /^s-l72-/.test(r.site?.id ?? ''));

test('the twelve map rows come from the generator', () => { assert.equal(mine.length, 12); assert.deepEqual(mine, JSON.parse(JSON.stringify(rows()))); });

test('every model is whole, matches its hash, and stays light enough for the map', () => {
  for (const [s, m] of Object.entries(M)) for (const [f, k] of [[s, m.lod0], [s + '-lod1', m.lod1]]){ const b = fs.readFileSync(at(`${L}concepts/${s}/${f}.glb`));
    assert.equal(b.readUInt32LE(8), b.length); assert.equal(createHash('sha256').update(b).digest('hex'), k.sha256, f); }
  for (const [s, m] of Object.entries(M)){ assert.ok(m.lod0.triangles < 160000 && m.lod0.draws <= 24 && m.lod0.bytes < 5.6e6, s); assert.ok(m.lod1.triangles < 12000 && m.lod1.draws === 1 && m.lod1.bytes < 200000, s); assert.equal(m.step_free_route_checked, true, s); }
});

test('no building stands on mapped archaeology or in the held territory, and only the temple breaks the height rule', () => {
  for (const s of S){ assert.notEqual(s.territory, 'G'); for (const [u, v] of [[0, 0], [-1, -1], [1, -1], [1, 1], [-1, 1]]) assert.ok(!inLayer(T.layers.archaeology, s.x + u * s.w / 2, s.y + v * s.d / 2), s.asset_id); }
  assert.deepEqual(mine.filter(r => r.fails).map(r => r.site.id), ['s-l72-grand-temple']);
});

test('nothing here is called approved, healing or the held temple, and no walk-in is offered before its Worlds page exists', () => {
  for (const r of mine){ assert.equal(r.walkable, undefined); assert.equal(r.label, 'Concept'); assert.match(r.site.why, /No survey, no approval/); assert.doesNotMatch(JSON.stringify(r), /\bheal|\bcure|certified|white buffalo/i); }
});

test('every building can be entered on this map: floor, open door line, solid walls, and a bank down to the land', async () => {
  const W = await import('../twin/walk-models.mjs'), J = read(L + 'walk-l72.json').models;
  for (const r of mine){ const [f, s] = r.walk, g = W.solids(J[s]), [w, d] = r.footprint; assert.ok(fs.existsSync(new URL(f, at('twin/index.html'))));
    for (let v = -d / 2 + .3; v < (s === 'lotus-court' ? -6.5 : s === 'botanical-court' ? -1.6 : s === 'thermal-courts' ? -1 : 0); v += .1) assert.equal(W.meets(g, 0, v), false, `${s} is blocked ${(-v).toFixed(1)} m south of its centre`); }
  assert.equal(W.meets(W.solids(J['grand-temple']), 14.7 * Math.sin(.8), 14.7 * Math.cos(.8)), true, 'the temple wall stops you');
  assert.equal(W.surface(10, 10, 5, 0, 0, 0), 5.03); assert.ok(Math.abs(W.surface(10, 10, 5, 0, 8, 0) - 3) < 1e-9); assert.equal(W.surface(10, 10, 5, 4, 8, 0), null);
  assert.throws(() => W.solids([[1, 2, 3]]));
});

test('the virtual campus link resolves to the existing Worlds masterworks route without making a siting claim', () => {
 const temple = mine.find(r=>r.site.id==='s-l72-grand-temple');
 assert.equal(temple.worlds,'https://worlds.lemuria.life/worlds/masterworks?space=temple-of-resonance');
 assert.equal(temple.walkable,undefined); assert.equal(temple.label,'Concept');
 assert.match(temple.site.why,/No survey, no approval/);
});
