import test from 'node:test'; import assert from 'node:assert/strict';
import { flights, floorEdges, doorways, riser, TREAD } from '../twin/flights.mjs';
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
/** A wall on side 1 (z > 0) from u = a to b, 3 m high. */
const wall = (a, b, z = 5) => [a,0,z, b,0,z, b,3,z, a,0,z, b,3,z, a,3,z];
test('the steps stand at the door the model shows, and not at a blank wall', () => { const tris = [...wall(-12, -8), ...wall(-6.4, 12)], d = doorways(tris, 25.2, 11.2); assert.ok(Math.abs(d[1] + 7.2) < .11, String(d)); const e = floorEdges([...tris, ...slab(-9, -5.4, 4, 7, .3)], 25.2, 11.2, d); assert.equal(e[1].out, 7); assert.equal(e[1].at, d[1]);
  const l = side(flights(25.2, 11.2, 2, () => 0, e), 1); assert.ok(l.length && l.every(f => f[6] === d[1])); });
test('a front that shows no door keeps its steps in the middle', () => { assert.deepEqual(doorways(wall(-12, 12), 25.2, 11.2), [0, 0, 0, 0].map((x, i) => i === 1 ? 0 : doorways(wall(-12, 12), 25.2, 11.2)[i])); assert.equal(doorways(wall(-12, 12), 25.2, 11.2)[1], 0); });
test('a side without a flight gets none, the land is read under the moved one', () => { const seen = [], l = flights(20, 10, 1.7, (u, v) => { seen.push(u); return 0; }, [null, { out: 5, top: .05, at: -6 }, null, null]); assert.ok(l.every(f => f[0] === 1)); assert.ok(seen.every(u => u < -4)); });
