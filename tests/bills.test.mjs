import test from 'node:test';
import assert from 'node:assert/strict';
import { fall } from '../twin/bills.mjs';

test('a bill flies out, flutters down within seconds and stays on the ground, at any frame rate', () => {
  for (const fps of [20, 60, 144]) { const b = { p: [0, 1.4, 0], v: [0, 1, -12], age: 0, rest: 0, seed: 1 }; let t = 0; while (!b.rest && t < 9) { fall(b, 1 / fps, 0); t += 1 / fps; }
    assert.ok(t > .8 && t < 5, `${t} s in the air`); assert.ok(b.p[2] < -3 && b.p[2] > -9, `${b.p[2]} m`); for (let i = 0; i < 50; i++) fall(b, 1 / fps, 0); assert.ok(Math.abs(b.p[1] - .02) < 1e-9); }
});
