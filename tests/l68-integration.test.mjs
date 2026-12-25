// L68: what no single branch can check about its rows: buildings from different branches keep clear of each other,
// the two places held for consultation are nowhere on the map, and every file the page asks this site for is in it.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {validateCatalog} from '../twin/asset-preflight.mjs';
import {creationRows} from '../twin/creations.mjs';
import {isWorldsLink} from '../twin/worlds-transition.mjs';
import {outline, inRing, onRanch} from '../twin/placements.mjs';
import {inLayer} from '../docs/master-plan/l63/site_l63.mjs';

const at = p => new URL('../' + p, import.meta.url), text = p => fs.readFileSync(at(p), 'utf8'), read = p => JSON.parse(text(p));
const T = read('twin/data/twin.json'), P = read('twin/data/placements.json').placements, C = read('twin/data/concept-sites.json').sites, rows = P.filter(r => r.site);
const corners = b => { const c = Math.cos(b.rot || 0), s = Math.sin(b.rot || 0); return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => [b.x + u * b.w / 2 * c - v * b.d / 2 * s, b.y + u * b.w / 2 * s + v * b.d / 2 * c]); };
/** Two convex rings are apart when a side of one of them separates them. */
const apart = (A, B) => [A, B].some(Q => Q.some((p, i) => { const q = Q[(i + 1) % Q.length], n = [q[1] - p[1], p[0] - q[0]], on = X => X.map(([x, y]) => x * n[0] + y * n[1]), u = on(A), v = on(B); return Math.max(...u) < Math.min(...v) || Math.max(...v) < Math.min(...u); }));
const overlap = (a, b) => !apart(a.ring ?? corners(a), b.ring ?? corners(b));
/** Every vertex of a model up to `top` metres, as [east, north] from its site. */
const ground = (f, top) => { const b = fs.readFileSync(new URL(f, at('twin/index.html'))), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), out = [];
  for (const o of j.nodes) if ('mesh' in o && o.name !== 'collider') for (const q of j.meshes[o.mesh].primitives){ const a = j.accessors[q.attributes.POSITION], v = j.bufferViews[a.bufferView], s = v.byteStride || 12, z = 28 + n + (v.byteOffset || 0) + (a.byteOffset || 0); assert.equal(a.componentType, 5126);
    for (let i = 0; i < a.count; i++) if (b.readFloatLE(z + i * s + 4) < top) out.push([b.readFloatLE(z + i * s), -b.readFloatLE(z + i * s + 8)]); }
  return out; };
const pads = new Map(rows.filter(r => r.type === 'masterwork').map(r => [r.site.id, outline(ground(r.far, .1), .6)]));

test('no building on a candidate site overlaps another one, a concept block or a twin building', () => {
  assert.ok(overlap({x: 0, y: 0, w: 10, d: 10}, {x: 9, y: 0, w: 10, d: 10}) && !overlap({x: 0, y: 0, w: 10, d: 10}, {x: 11, y: 0, w: 10, d: 10}), 'the check itself');
  const mine = rows.map(r => ({id: r.site.id, ring: pads.get(r.site.id)?.map(([u, v]) => [r.site.x + u, r.site.y + v]), x: r.site.x, y: r.site.y, rot: r.site.rot, w: r.footprint[0] + 4, d: r.footprint[1] + 4}));   // 2 m to walk round it; a masterwork by its real outline
  assert.equal(new Set(mine.map(m => m.id)).size, mine.length, 'each site id once');
  for (const [i, a] of mine.entries()) for (const b of [...mine.slice(i + 1), ...C.filter(c => c.model_site !== a.id), ...T.buildings]) assert.ok(!overlap(a, b), a.id + ' and ' + b.id);
});

test('a masterwork stands on its pad to the last flower bed, and its real outline keeps off the mapped exclusions', () => {
  const onWetland = [];
  for (const r of rows.filter(r => r.type === 'masterwork')){
    const pad = pads.get(r.site.id), us = pad.map(p => p[0]), vs = pad.map(p => p[1]); assert.ok(r.turn === 0 && r.site.rot === 0, 'the outline here is not turned');
    for (const [u, v] of ground(r.file, .1)) assert.ok(inRing(pad, u, v), `${r.name} hangs over its pad at ${u.toFixed(1)}, ${v.toFixed(1)}`);
    for (let u = Math.min(...us); u <= Math.max(...us); u++) for (let v = Math.min(...vs); v <= Math.max(...vs); v++) if (inRing(pad, u, v)){ const x = r.site.x + u, y = r.site.y + v;
      for (const k of ['landslides', 'critical_habitat', 'floodplain']) assert.ok(!inLayer(T.layers[k], x, y), r.name + ' on ' + k);
      assert.ok(onRanch(T.layers, x, y), r.name + ' off the ranch'); if (inLayer(T.layers.wetlands, x, y)) onWetland.push(r.site.id); }
  }
  // Known: the walls of the Community Gathering Sanctuary are clear, the edge of its garden is not. Its site is for the designer to move.
  assert.deepEqual([...new Set(onWetland)], ['s-l66-mw-09']);
});

test('the two places held for consultation have no row and no block, and nothing new stands in their territory', () => {
  const held = /white buffalo|indigenous wisdom|l66-mw-0[13]\b/i, made = read('twin/data/creations.json').creations;
  // `near` on a concept block is an old note that names the area it lies by; it places nothing.
  for (const r of [...rows.map(r => ({id: r.site.id, name: r.name, model: r.model, territory: r.site.territory})), ...C.map(c => ({id: c.id, name: c.name, model: c.asset_id, territory: c.territory})), ...made.map(c => ({id: c.id, name: c.name, territory: c.site?.territory}))]) {
    assert.doesNotMatch([r.id, r.name, r.model].join(' '), held); assert.notEqual(r.territory, 'G', r.id);
  }
});

test('every concept block that steps aside for a model names a row that exists', () => {
  for (const c of C.filter(c => c.model_site)) assert.ok(rows.some(r => r.site.id === c.model_site), c.id);
});

test('files served from this site are here; the study pack and the creations list are published empty, not missing', () => {
  for (const r of P) for (const f of [r.file, r.far]) if (!/^https:/.test(f)) assert.ok(fs.existsSync(new URL(f, at('twin/index.html'))), f);
  const pack = read('models/study-packs/pack.json'); assert.equal(validateCatalog(pack.architecture, pack.id).length, 0); assert.deepEqual(pack.destinations, []);
  assert.deepEqual(creationRows(read('twin/data/creations.json')).filter(r => r.review), []);
});

test('Walk inside shows only for a place marked walkable, and every place keeps its Worlds address', () => {
  assert.match(fs.readFileSync(at('twin/index.html'), 'utf8'), /if \(row\.walkable && isWorldsLink\(row\.worlds\)\)/);
  for (const r of rows){ assert.ok(isWorldsLink(r.worlds), r.name); assert.ok(r.walkable === undefined || r.walkable === true, r.name); }
  // Every one of Mark's places on the map can be walked into; publish the page on Lemuria Worlds before the flag.
  // L72-06: the resonance buildings have no Worlds page yet; add the flag to each row when its page is live.
  assert.deepEqual(rows.filter(r => !r.walkable && !/^s-l72-/.test(r.site.id)).map(r => r.site.id), []);
});
