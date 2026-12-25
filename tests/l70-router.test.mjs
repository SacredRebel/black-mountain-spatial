import test from 'node:test'; import assert from 'node:assert/strict'; import {readFileSync} from 'node:fs';
import {openNetwork, findRoute, measure, steepness, routeSteps, routeCautions, KINDS, PROFILES} from '../twin/world/router.mjs';
const read = f => JSON.parse(readFileSync(new URL('../'+f, import.meta.url)));
const data = read('twin/data/open-world.json'), T = read('twin/data/twin.json'), R = read('structure-registry.json'), net = openNetwork(data);
const PLACED = read('twin/data/placements.json').placements.filter(r => r.site);

test('every registered structure is a destination under its own stable identity', () => {
  const by = new Map(data.places.map(p => [p.uid, p])); assert.equal(by.size, data.places.length); assert.equal(T.buildings.length, 199);
  for (const r of R.records){ const p = by.get(r.uid); assert.ok(p, r.uid); assert.equal(p.x, Math.round(r.x*10)/10); assert.equal(p.y, Math.round(r.y*10)/10); assert.equal(p.status, 'proposed'); }
  assert.equal(T.buildings.filter(b => b.enterable).length, 163); assert.equal(data.places.filter(p => p.kind === 'masterwork').length, PLACED.filter(r => r.type === 'masterwork').length);
});
test('no destination is called approved, and designs without a place are not destinations', () => {
  assert.deepEqual([...new Set(data.places.map(p => p.status))].sort(), ['concept', 'existing', 'proposed']);
  const g = read('twin/data/open-world-gallery.json'), ids = new Set(data.places.map(p => p.uid)); for (const d of g.designs){ assert.ok(!ids.has(d.uid)); for (const k of ['x','y','lat','lng','at']) assert.ok(!(k in d), d.id+' '+k); }
  assert.doesNotMatch(JSON.stringify(g), /buffalo|indigenous/i);
});
test('every model that stands on the land can be walked to; if not, run scripts/l70/build_open_world.py again', () => {
  const from = data.places.find(p => p.id === 'stop-1').at; for (const r of PLACED) assert.ok(findRoute(net, {x:from[0], y:from[1]}, r.site.id, {scenario:3}), r.site.id+' has no way to it');
});
test('every destination has an arrival point and a node of the network', () => { for (const p of data.places){ assert.ok(p.at && p.node >= 0, p.id); } });
test('the network is whole: ends meet, heights are ground heights, nothing jumps', () => {
  const at = new Map(); for (const e of net.edges){ for (const [n, i] of [[e.a, 0], [e.b, e.n-1]]){ const q = at.get(n); if (q) assert.ok(Math.hypot(q[0]-e.p[i*2], q[1]-e.p[i*2+1]) < 1.6, 'node '+n); else at.set(n, [e.p[i*2], e.p[i*2+1]]); }
    for (let i = 0; i < e.n; i++){ assert.ok(e.z[i] > 190 && e.z[i] < 865); if (i) assert.ok(Math.hypot(e.p[i*2]-e.p[i*2-2], e.p[i*2+1]-e.p[i*2-1]) < 13); } }
});
for (const profile of Object.keys(PROFILES)) test(`${profile}: a joined-up way from the arrival to every destination`, () => {
  for (const p of data.places){ const r = findRoute(net, 'stop-1', p.id, {profile, scenario:3}); assert.ok(r, p.id); const q = r.points.at(-1); assert.ok(Math.hypot(q[0]-p.at[0], q[1]-p.at[1]) < 2.5, p.id+' ends '+Math.hypot(q[0]-p.at[0], q[1]-p.at[1]));
    for (let i = 1; i < r.points.length; i++) assert.ok(Math.hypot(r.points[i][0]-r.points[i-1][0], r.points[i][1]-r.points[i-1][1]) < 14, p.id+' jumps'); assert.ok(routeCautions(r).length); assert.ok(routeSteps(r).every(s => /for \d/.test(s.text))); }
});
test('today, only what exists is used', () => { for (const p of data.places.filter(p => p.status === 'existing')){ const r = findRoute(net, 'stop-1', p.id, {scenario:0}); assert.ok(r, p.id); assert.ok(!r.legs.some(l => l.kind === 'drive' || l.kind === 'path')); } });
test('cars and bicycles keep to roads, tracks and drives, and are left only once', () => { for (const profile of ['drive', 'cycle']) for (const p of data.places){ const r = findRoute(net, 'stop-1', p.id, {profile, scenario:3}), foot = r.legs.map(l => !!l.foot);
  for (const l of r.legs) if (!l.foot) assert.ok(PROFILES[profile].weight[KINDS.indexOf(l.kind)] < Infinity, p.id+' '+l.kind); const first = foot.indexOf(false), last = foot.lastIndexOf(false); if (first >= 0) assert.ok(!foot.slice(first, last+1).includes(true), p.id); } });
test('the gentle way is never steeper than the direct way, and often clearly gentler', () => { let better = 0; for (const p of data.places){ const a = findRoute(net, 'stop-1', p.id, {scenario:3}), b = findRoute(net, 'stop-1', p.id, {profile:'gentle', scenario:3}); assert.ok(steepness(b) <= steepness(a)+1, p.id); better += b.over[8.33] < a.over[8.33]-20; } assert.ok(better > 20, String(better)); });
test('grades are measured, not assumed', () => { const r = measure([[0,0,0],[100,0,10],[200,0,10]]); assert.equal(Math.round(r.steepest), 10); assert.equal(Math.round(r.over[8.33]), 100); assert.equal(Math.round(r.climb), 10); });
test('a route can start anywhere on the land', () => { const r = findRoute(net, {x:3000, y:2000}, 'b057', {scenario:3}); assert.ok(r && r.length > 500); assert.equal(r.points[0][0], 3000); });
