import test from 'node:test'; import assert from 'node:assert/strict';
import { flights, floorEdges, riser, TREAD } from '../twin/flights.mjs';
const side = (list, s) => list.filter(f => f[0] === s).sort((a, b) => b[4] - a[4]);
test('on level ground a flight has the steps of its base and no more', () => { const l = flights(20, 10, 1.7); assert.equal(l.length, 4 * 10); assert.ok(Math.abs(side(l, 1).at(-1)[2] - 1.7) < 1e-9); });
test('where the land falls away the flight goes on down until its lowest step is a normal one', () => { const h = 2.02, land = (u, v) => v < -5 ? -.42 : 0, l = side(flights(22, 10, h, land), 1), rise = riser(h), first = l.find(f => f[2] > -.42);   // the lowest tread over the ground
  assert.ok(first[2] + .42 <= rise + 1e-9, `${first[2] + .42}`); assert.ok(l[0][3] < -.42, 'its foot stands in the ground'); for (let i = 1; i < l.length; i++) { assert.ok(Math.abs(l[i][2] - l[i - 1][2] - rise) < 1e-9); assert.ok(Math.abs(l[i - 1][4] - l[i][4] - TREAD) < 1e-9); }
  assert.equal(side(flights(22, 10, h, land), 0).length, Math.round(h / rise), 'the other sides stay as they were'); });
test('on a slope steeper than stairs the flight ends all the same', () => { assert.ok(side(flights(8, 8, 1, (u, v) => (v + 4) * 3), 1).length < 40); });
const slab = (x0, x1, z0, z1, y) => [x0, y, z0, x1, y, z0, x1, y, z1, x0, y, z0, x1, y, z1, x0, y, z1];
test('the flight starts where the terrace of the model ends, at its height', () => { const tris = [...slab(-11, 11, -4, 7.6, .3), ...slab(-1, 1, 10, 11, .1), ...slab(-1, 1, 6, 9, 3), ...slab(-1, 1, 7, 9, .6)], e = floorEdges(tris, 24, 10);   // a terrace to the front, a stone too far beyond it, a roof above, a planter's top
  assert.deepEqual(e[1], { out: 7.6, top: .3 }); assert.deepEqual([e[0].out, e[2].out, e[3].out], [5, 12, 12]); const l = side(flights(24, 10, 3.15, () => 0, e), 1), last = l.filter(f => f[5] === TREAD).at(-1);
  assert.ok(Math.abs(last[4] - TREAD / 2 - 7.6) < 1e-9 && Math.abs(last[2] - 3.4) < 1e-9); assert.ok(l[0][2] <= .3); });
test('a terrace beside the middle does not move the flight', () => assert.equal(floorEdges(slab(3, 9, 4, 8, .2), 24, 10)[1].out, 5));
test('a path of flat stones goes on from the terrace, with stone under it', () => { const e = floorEdges([...slab(-3, 3, 4, 7, .3), ...slab(-.5, .5, 7.7, 8.3, .1), ...slab(-.5, .5, 8.4, 9, .1)], 24, 10); assert.deepEqual(e[1], { out: 9, top: .1 });
  const under = flights(24, 10, 2, () => 0, e).filter(f => f[5] !== TREAD); assert.equal(under.length, 1); assert.ok(Math.abs(under[0][4] - 7) < 1e-9 && Math.abs(under[0][5] - 4) < 1e-9 && under[0][3] <= 0 && under[0][2] <= 2); });
