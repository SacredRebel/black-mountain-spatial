import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {screen, onRanch} from '../twin/placements.mjs';

const T = JSON.parse(fs.readFileSync(new URL('../twin/data/twin.json', import.meta.url), 'utf8'));
const P = JSON.parse(fs.readFileSync(new URL('../twin/data/placements.json', import.meta.url), 'utf8')).placements;
const frozen = JSON.parse(fs.readFileSync(new URL('./fixtures/building-ids-frozen.json', import.meta.url), 'utf8'));

test('building ids are frozen: same ids, types and spots as when models were first placed', () => {
  assert.deepEqual(T.buildings.map(b => [b.id, b.type, b.x, b.y, b.rot]), frozen);
});

test('every placement names existing buildings of its type, with a model file and a concept label', () => {
  for (const r of P){
    assert.ok(r.ids.length && r.file.endsWith('.glb') && r.label === 'Concept' && r.footprint.length === 2 && r.height > 0, r.model);
    for (const id of r.ids){ const b = T.buildings.find(x => x.id === id); assert.ok(b, id); assert.equal(b.type, r.type, id);
      assert.ok(r.footprint[0] <= b.w + .5 && r.footprint[1] <= b.d + .5, id + ' model fits its spot'); }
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
