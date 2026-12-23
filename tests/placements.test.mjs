import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {screen, onRanch} from '../twin/placements.mjs';
import {readTerrain} from '../twin/terrain-heights.mjs';
import {checkSite, inLayer} from '../docs/master-plan/l63/site_l63.mjs';

const T = JSON.parse(fs.readFileSync(new URL('../twin/data/twin.json', import.meta.url), 'utf8'));
const P = JSON.parse(fs.readFileSync(new URL('../twin/data/placements.json', import.meta.url), 'utf8')).placements;
const frozen = JSON.parse(fs.readFileSync(new URL('./fixtures/building-ids-frozen.json', import.meta.url), 'utf8'));

test('building ids are frozen: same ids, types and spots as when models were first placed', () => {
  assert.deepEqual(T.buildings.map(b => [b.id, b.type, b.x, b.y, b.rot]), frozen);
});

test('every placement names existing buildings of its type, with a model file and a concept label', () => {
  for (const r of P.filter(x => !x.site)){
    assert.ok(r.ids.length && r.file.endsWith('.glb') && r.label === 'Concept' && r.footprint.length === 2 && r.height > 0, r.model);
    // 1.5 m: a drawn roof may reach past its box, the tolerance the same buildings already have on the walkable land in Lemuria Worlds
    for (const id of r.ids){ const b = T.buildings.find(x => x.id === id); assert.ok(b, id); assert.equal(b.type, r.type, id);
      assert.ok(r.footprint[0] <= b.w + 1.5 && r.footprint[1] <= b.d + 1.5, id + ' model fits its spot'); }
  }
});

test('the screen gives pass, fail or cannot tell with a reason for every rule', () => {
  const r = P.find(x => x.type === 'village_shop'), b = T.buildings.find(x => x.id === r.ids[0]);
  const s = screen(T, b, r, () => 0);
  assert.ok(s.length >= 10 && s.every(([n, v, why]) => n && ['pass', 'fail', 'cannot tell'].includes(v) && why));
  assert.equal(s.find(x => x[0] === 'Use allowed in Open Space')[1], 'fail');
  assert.equal(s.find(x => x[0] === 'Height 25 ft')[1], 'cannot tell');   // 9.3 m = 31 ft
  const off = {...b, x: -500, y: -500};   // off the ranch: fails the first rule
  assert.equal(screen(T, off, r, () => 0)[0][1], 'fail');
  assert.equal(onRanch(T.layers, T.spawn.x, T.spawn.y), true);
  assert.equal(screen(T, b, r, (x, y) => x)[6][1], 'fail');   // a 100% slope fails
});

test('a candidate-site row stands on its own ground: no twin ids, labelled, clear of buildings and screened on the real terrain', () => {
  const sites = P.filter(x => x.site), h = readTerrain(T);
  assert.ok(sites.length >= 1);
  for (const r of sites){
    const s = r.site;
    assert.ok(!r.ids && r.label === 'Concept' && r.file.endsWith('.glb') && r.far.endsWith('.glb') && /^s-/.test(s.id) && s.why, r.model);
    assert.ok(!T.buildings.some(b => b.id === s.id), 'the site id is not a twin building id');
    assert.match(r.worlds, /^https:\/\/worlds\.lemuria\.life\/worlds\//);
    // The default asks for the Founders Estates, where the homes go; a civic concept (L66-05) or a masterwork (L66-04) must stand inside the territory its row names.
    const c = checkSite(T, h, s.x, s.y, Math.max(...r.footprint), r, ...(['concept', 'masterwork'].includes(r.type) ? [(x, y) => inLayer([T.layers.territories[T.vision.findIndex(v => v.letter === s.territory)]], x, y)] : []));
    // L66-05: a design may break a mapped rule as drawn, but only one its row admits to; the siting rules have no exceptions.
    const known = r.fails || [], fails = (c.screen || []).filter(q => q[1] === 'fail').map(q => q[0]);
    assert.ok(c.screen, r.model + ': ' + c.why); assert.deepEqual(fails, known, r.model); assert.ok(known.every(n => n === 'Height 25 ft'), r.model);
    if (!known.length) assert.equal(c.ok, true, r.model + ': ' + c.why);
    assert.ok(c.clear >= 20, r.model + ' is ' + c.clear.toFixed(1) + ' m from the nearest twin building');
    assert.ok(c.screen.every(([n, v, why]) => n && (['pass', 'cannot tell'].includes(v) || known.includes(n)) && why));
  }
});
