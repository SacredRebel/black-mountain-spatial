import test from 'node:test';
import assert from 'node:assert/strict';
import { clearArm, ease, gait, stride, trail, walk, wrap } from '../twin/walk-motion.mjs';

test('a walk starts and stops softly, and quickly enough', () => {
  const v = { x: 0, y: 0 }; ease(v, 0, 1.6, .016); assert.ok(v.y > 0 && v.y < .2);
  for (let i = 0; i < 20; i++) ease(v, 0, 1.6, .016); assert.equal(v.y, 1.6);
  ease(v, 0, 0, .016); assert.ok(v.y > 1.3); for (let i = 0; i < 12; i++) ease(v, 0, 0, .016); assert.equal(v.y, 0);
});

test('nobody passes a thin wall, even running in slow frames, and a slanted wall is slid along', () => {
  const thin = (x, y) => Math.abs(y - 2) < .1, p = { x: 0, y: 0 };
  for (let i = 0; i < 30; i++) walk(p, { x: 0, y: 5.5 }, .1, thin); assert.ok(p.y < 1.91);
  const slant = (x, y) => x * -.505 + y * .863 > 3, q = { x: 0, y: 0 };
  for (let i = 0; i < 100; i++) walk(q, { x: 0, y: 1.6 }, .05, slant); assert.ok(Math.hypot(q.x, q.y) > 4.2 && !slant(q.x, q.y));
  assert.equal(walk({ x: 0, y: 0 }, { x: 0, y: 1.6 }, .016, () => true), 0);
});

test('the standing foot keeps up with the ground and stays on it', () => {
  for (const speed of [1.6, 5.5]) {
    const g = gait(0, speed); assert.ok(g.drop >= 0 && g.drop < .2);
    const top = gait(Math.PI / 2, speed), foot = .43 * Math.sin(top.left.hip) + .45 * Math.sin(top.left.hip - top.left.knee);
    if (speed < 2) assert.ok(Math.abs(foot * 4 - stride(speed)) < .25, `foot reach ${foot}`);
  }
  const still = gait(1, 0); assert.ok(Math.abs(still.left.hip) < 1e-9 && Math.abs(still.drop) < 1e-9);
});

test('the camera follows a steady walk by the short way round, never during a look', () => {
  assert.equal(trail(1, 2, .016, 5000, 200), 1); assert.equal(trail(1, 2, .016, 100, 9000), 1);
  const y = trail(3.1, -3.1, .1, 5000, 9000); assert.ok(y > 3.1 && Math.abs(wrap(y + 3.1)) < Math.abs(wrap(3.1 + 3.1)));
});

test('the camera stops short of a wall', () => {
  const wall = x => x > 2; assert.equal(clearArm([0, 0, 0], [1.5, 0, 0], wall), 1);
  const t = clearArm([0, 0, 0], [4, 0, 0], wall); assert.ok(t * 4 < 2 && t * 4 > 1.7);
  assert.equal(clearArm([0, 0, 0], [4, 0, 0], () => true), 0);
});
