// Mark's L63-06 collection on the map: every concept accounted for, each on a land-checked candidate site
// (on the ranch, off landslide and habitat, out of water, clear of roads, gentle ground), none overlapping.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {readTerrain} from '../twin/terrain-heights.mjs';
import {checkSite, inLayer, clearance} from '../docs/master-plan/l63/site_l63.mjs';
import {onRanch} from '../twin/placements.mjs';

const read = p => JSON.parse(fs.readFileSync(new URL(p, import.meta.url), 'utf8'));
const T = read('../twin/data/twin.json'), C = read('../docs/master-plan/l63/collection-l63.json').concepts;
const D = read('../twin/data/concept-sites.json'), S = D.sites;
const SITES = read('../twin/data/placements.json').placements.filter(r => r.site), SG = SITES.filter(r => /^s-l63-sg/.test(r.site.id));
const terr = L => [T.layers.territories[T.vision.findIndex(v => v.letter === L)]];

test('every concept of the collection is on the map, SG-01 on Mark\'s own site', () => {
  const ids = new Set(S.map(s => s.asset_id));
  assert.equal(C.length, 60);
  assert.deepEqual(D.missed, []);
  for (const c of C) assert.ok(ids.has(c.asset_id), c.asset_id + ' has no site');
  assert.equal(S.length, 60);
  const sg = S.find(s => s.asset_id === 'L63-SG-01');
  assert.deepEqual([sg.model_site, sg.x, sg.y], [SG[0].site.id, SG[0].site.x, SG[0].site.y]);
  assert.equal(new Set(S.map(s => s.id)).size, S.length);
  for (const s of S) assert.ok(!T.buildings.some(b => b.id === s.id), s.id + ' is not a twin building id');
});

test('each site passes the map\'s land checks on the real terrain, inside its territory', () => {
  const h = readTerrain(T);
  for (const s of S){
    const w = Math.max(s.w, s.d), k = checkSite(T, h, s.x, s.y, w, {type: 'concept', footprint: [w, w], height: s.h}, (x, y) => inLayer(terr(s.territory), x, y));
    assert.ok(k.screen, s.asset_id + ': ' + k.why);
    const bad = k.screen.filter(r => r[1] === 'fail' && r[0] !== 'Height 25 ft');
    assert.deepEqual(bad.map(r => r[0]), [], s.asset_id);
    assert.ok(onRanch(T.layers, s.x, s.y));
    assert.ok(s.slope < 33.3, s.asset_id + ' slope ' + s.slope);   // the county's line; 15% then 25% are tried first
    assert.ok(k.clear >= 20, s.asset_id + ' is ' + k.clear.toFixed(1) + ' m from a twin building');
  }
});

test('each concept sits in its own program territory, near its kind of building where the twin has one', () => {
  for (const s of S){
    const c = C.find(q => q.asset_id === s.asset_id);
    if (s.model_site) continue;                              // SG-01 on Mark's own site
    if (s.asked_territory){                                  // only when its territory has no land-checked spot, and the card says so
      assert.equal(s.asked_territory, c.territory, s.asset_id);
      assert.match(s.why, /its program territory, has no spot that passes the land checks/, s.asset_id);
    } else assert.equal(s.territory, c.territory, s.asset_id);
    assert.equal(s.near, c.nearest_registered);
    if (s.near_on_map){
      const b = T.buildings.find(q => q.id === s.near_on_map.id);
      assert.ok(b && Math.abs(Math.hypot(b.x - s.x, b.y - s.y) - s.near_on_map.m) < 1, s.asset_id);
    }
  }
});

test('no two concepts overlap: centres apart by their half-diagonals plus room', () => {
  const all = S.map(s => ({id: s.asset_id, x: s.x, y: s.y, r: Math.hypot(s.w, s.d) / 2}));
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++){
    const a = all[i], b = all[j]; assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > a.r + b.r, a.id + ' overlaps ' + b.id);
  }
  for (const s of S) assert.ok(clearance(T, s.x, s.y, Math.max(s.w, s.d)) >= 20);
});

test('each site is labelled a concept, marks the simple ones and points at Mark\'s drawings', () => {
  assert.equal(D.status, 'Concept · candidate site · not surveyed, not permitted');
  for (const s of S){
    assert.equal(s.early, C.find(c => c.asset_id === s.asset_id).summary.rooms <= 1);
    for (const f of ['A-100.svg', 'A-500.svg', 'spec-l63.json']) assert.ok(fs.existsSync(new URL('../docs/master-plan/l63/' + s.folder + '/' + f, import.meta.url)), s.folder + '/' + f);
    assert.ok(s.why && s.h > 0 && s.w > 0 && s.d > 0);
  }
  const page = fs.readFileSync(new URL('../twin/index.html', import.meta.url), 'utf8');
  assert.match(page, /const STATUS='Concept · candidate site · not surveyed, not permitted'/);
  assert.match(page, /data\/concept-sites\.json/);
});

test('Oak Sanctuary, on its own candidate site, overlaps no concept and is centred on its footprint', () => {
  const o = SITES.find(r => r.site.id === 's-l65-oak'), [w, d] = o.footprint;
  for (const s of S) assert.ok(Math.hypot(s.x - o.site.x, s.y - o.site.y) > Math.hypot(s.w, s.d) / 2 + Math.max(w, d) / 2 + 5, s.name);
  assert.equal(o.near_on_approach, true);
  assert.ok(o.offset.every(v => Math.abs(v) < 6));
  assert.match(o.source, /not the R10 Blender file/);
  assert.match(o.site.why, /No survey, no approval and no assigned place/);
});
