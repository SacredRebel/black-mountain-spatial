import test from 'node:test';
import assert from 'node:assert/strict';
import { createHorses, HORSES } from '../twin/world/horses.mjs';

const world = (groundAt = x => x * .1) => { const T = { kind: null, start(k, from) { T.kind = k; T.from = from; return true; } }, W = { made: 0 };
  const node = () => ({ position: { set(...p) { this.p = p; } }, rotation: { set(...r) { this.r = r; } }, visible: true, userData: { ready: Promise.resolve(true), move() {}, loaded: true } });
  const h = createHorses({ S: (x, y) => [x, -y], groundAt, make: () => { W.made++; return node(); }, prepare: async o => o, travel: () => T, touch() {} }); return { h, T, W }; };
const settle = () => new Promise(r => setTimeout(r));

test('no horse is fetched before someone walks near one, and none stands on the land of today', async () => {
  const { h, W } = world(), [a] = HORSES; h.step(.016, a.x + 900, a.y, true); assert.equal(W.made, 0); h.step(.016, a.x + 5, a.y, false); assert.equal(W.made, 0); assert.equal(h.near, null); assert.equal(h.solid(a.x, a.y), false);
  h.step(.016, a.x + 5, a.y, true); await settle(); assert.equal(W.made, 1);
});

test('up close it can be ridden; it is solid until then, and stands where you got off', async () => {
  const { h, T } = world(), a = { ...HORSES[0] }; h.step(.016, a.x + 2, a.y, true); await settle(); h.step(.016, a.x + 2, a.y, true);
  assert.ok(h.near); assert.equal(h.solid(a.x, a.y), true); assert.equal(h.solid(a.x + 3, a.y + 3), false);
  h.ride(); assert.equal(T.kind, 'ride'); assert.deepEqual([T.from.x, T.from.y], [a.x, a.y]); assert.equal(h.solid(a.x, a.y), false, 'the horse you sit on is not in your own way');
  T.heading = 1; h.step(.016, a.x + 40, a.y + 9, true); assert.equal(h.near, null);
  T.kind = null; h.step(.016, a.x + 41.6, a.y + 9, true); assert.ok(h.near, 'it waits beside you'); assert.equal(h.solid(a.x + 40, a.y + 9), true); assert.equal(h.solid(a.x, a.y), false);
});

test('it stands on the ground it is on, tilted with it', async () => {
  const { h } = world(), a = HORSES[0]; h.step(.016, a.x + 5, a.y, true); await settle(); h.step(.016, a.x + 5, a.y, true); const o = h.list[0].body; assert.ok(Math.abs(o.position.p[1] - a.x * .1) < 1e-6);
  const [tip, , roll] = o.rotation.r; assert.ok(Math.abs(Math.hypot(tip, roll) - Math.atan(.1)) < .01);
});

test('got off against a raised terrace, it waits on the last even ground, not half on the step', async () => {
  const a = HORSES[0], { h, T } = world(x => x > a.x + 20 ? 1.2 : 0); h.step(.016, a.x + 2, a.y, true); await settle(); h.step(.016, a.x + 2, a.y, true); h.ride(); T.heading = 0;
  for (let d = 0; d <= 20; d += .1) h.step(.016, a.x + d, a.y, true); T.kind = null; h.step(.016, a.x + 21.6, a.y, true);
  const b = h.list[0]; assert.ok(b.x > a.x + 18 && b.x < a.x + 19.3, `${b.x - a.x}`); assert.ok(Math.abs(b.body.rotation.r[2]) < .01);
});

test('the partner\'s black stallion stands inside the ranch gate, beside the drive, and is ridden as itself', async () => {
  const { STALLION } = await import('../twin/world/horses.mjs'), { GATE } = await import('../twin/ranch-gate.mjs'); assert.ok(STALLION.dark && STALLION.size > 1); assert.equal(HORSES.length, 3, 'nobody else meets it');
  const d = Math.hypot(STALLION.x - GATE.x, STALLION.y - GATE.y); assert.ok(d > 9 && d < 20, `${d} m from the gate`);
  const got = [], T = { kind: null, start(k, from) { got.push(from); return true; } }, h = createHorses({ S: (x, y) => [x, -y], groundAt: () => 0, extra: [STALLION], make: q => { got.push(q); return { position: { set() {} }, rotation: { set() {} }, userData: { ready: Promise.resolve(true), move() {} } }; }, prepare: async o => o, travel: () => T, touch() {} });
  h.step(.016, STALLION.x + 1, STALLION.y, true); await settle(); h.step(.016, STALLION.x + 1, STALLION.y, true); assert.ok(h.ride()); assert.ok(got[0].dark && got.at(-1).dark && got.at(-1).size === STALLION.size);
});
