import test from 'node:test'; import assert from 'node:assert/strict';
import { pathLine, shrubsBeside, HALF } from '../twin/door-paths.mjs';
const end = l => l.at(-1), all = () => true, rand = i => (i * 37 % 100) / 100;
test('a path leads from the door to the drive in front of it', () => { const l = pathLine([0, 0], [0, -1], all, [[[-50, -20], [50, -20]], [[-50, 8], [50, 8]]]); assert.deepEqual(l[0], [0, 0]); assert.ok(Math.abs(end(l)[1] + 20) < 1e-6, 'not to the one behind the house'); assert.ok(l[1][1] < 0 && Math.abs(l[1][0]) < .1, 'straight out of the door first'); });
test('with something in the way it goes round, and never over it', () => { const tree = (x, y) => Math.hypot(x, y + 8) > 2; const l = pathLine([0, 0], [0, -1], tree, [[[-5, -20], [5, -20]]]); assert.ok(l.length > 10 && l.every(p => tree(...p))); });
test('shut in on all sides there is no path', () => assert.deepEqual(pathLine([0, 0], [0, -1], (x, y) => Math.hypot(x, y) < 1), []));
test('shrubs stand beside the path, not on it, and only where it is free', () => { const l = pathLine([0, 0], [0, -1], all), s = shrubsBeside(l, x => x > 0, rand); assert.ok(s.length > 1); for (const p of s) assert.ok(p.x > 0 && l.every(q => Math.hypot(q[0] - p.x, q[1] - p.y) > HALF)); });
