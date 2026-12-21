import test from 'node:test';
import assert from 'node:assert/strict';
import { clearArm, ease, fall, gait, stride, trail, walk, wrap } from '../twin/walk-motion.mjs';

test('a walk starts and stops softly, and quickly enough', () => {
  const v = { x: 0, y: 0 }; ease(v, 0, 1.6, .016); assert.ok(v.y > 0 && v.y < .25);
  for (let i = 0; i < 40; i++) ease(v, 0, 1.6, .016); assert.equal(v.y, 1.6);
  ease(v, 0, 0, .016); assert.ok(v.y > 1.3); for (let i = 0; i < 40; i++) ease(v, 0, 0, .016); assert.equal(v.y, 0);
  const run = { x: 0, y: 0 }; for (let i = 0; i < 20; i++) ease(run, 0, 5.5, .016); assert.ok(run.y > 5);   // a run is up to speed in a third of a second
  const a = { x: 0, y: 0 }, b = { x: 0, y: 0 }; for (let i = 0; i < 10; i++) ease(a, 0, 3, .01); for (let i = 0; i < 2; i++) ease(b, 0, 3, .05);
  assert.ok(Math.abs(a.y - b.y) < 1e-9);   // the same at 100 and 20 frames a second
  const air = { x: 0, y: 0 }; ease(air, 0, 3, .1, true); assert.ok(air.y < .5);
});

test('a jump rises about 0.8 m and lands with a small dip', () => {
  const body = { z: 0, vz: 4.9, air: true }; let top = 0, dip = 0, t = 0;
  while (body.air && t < 2) { dip = fall(body, 0, .01); top = Math.max(top, body.z); t += .01; }
  assert.ok(top > .7 && top < .9 && t > .55 && t < .75 && dip > .1 && dip <= .16 && body.z === 0);
  assert.equal(fall({ z: 0, vz: 0, air: false }, 0, .01), 0);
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
