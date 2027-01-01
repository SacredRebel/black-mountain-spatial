// Lemuria's movement kit on the map: the same files as in Lemuria Worlds, the same speeds, and a walker that keeps to the map's walls and steps.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { createWalker, movesHome } from '../twin/walk-kit.mjs';
import { TABLE } from '../twin/movement/table.mjs';
import { TUNE } from '../twin/play/tuning.mjs';

const flat = { height: () => 0, stopped: () => false }, dt = 1 / 60;
const go = (w, push, s, each) => { for (let t = 0; t < s; t += dt) { w.step(push, dt); each?.(w); } return w; };

test('the kit is the very same files as in Lemuria Worlds: it is changed there and copied here', () => {
  const dir = new URL('../twin/movement/', import.meta.url), { files, sha256 } = JSON.parse(readFileSync(new URL('fingerprint.json', dir), 'utf8'));
  assert.deepEqual(readdirSync(dir).filter(f => f !== 'fingerprint.json').sort(), files);
  assert.equal(createHash('sha256').update(files.map(f => readFileSync(new URL(f, dir), 'utf8')).join('\n')).digest('hex'), sha256);
});

test('north is forward: walk, run and sprint at the speeds of every world', () => {
  for (const [how, v] of [[{}, 1.6], [{ run: true }, 3.6], [{ sprint: true }, 7]]) { const w = createWalker(flat); w.put(0, 0, 0); go(w, { x: 0, y: 1, ...how }, 3); assert.ok(Math.abs(w.mover.speed - v) < .02, `${w.mover.speed} for ${v}`); assert.ok(Math.abs(w.face) < .01 && w.y > 3 && Math.abs(w.x) < .01); }
  for (const k of ['walk', 'run', 'sprint', 'crouch', 'dash']) assert.equal(TUNE[k], TABLE[k], k + ' of the old walker');
});

test('it comes to rest in a step after a walk and two after a run, and turns round on its feet', () => {
  for (const [how, far] of [[{}, .3], [{ run: true }, 1]]) { const w = go(createWalker(flat), { x: 0, y: 1, ...how }, 2), y = w.y; go(w, { x: 0, y: 0 }, 2); assert.ok(w.y - y <= far && w.y - y > .1, `${w.y - y} m`); }
  const w = createWalker(flat); w.put(0, 0, 0); let t = 0; while (Math.abs(Math.abs(w.face) - Math.PI) > .05 && t < 3) { w.step({ x: 0, y: -1 }, dt); t += dt; } assert.ok(t > .5 && t < 1, `half a turn in ${t} s`);
});

test('a jump of three quarters of a metre, a second one in the air, and a landing that is told', () => {
  const top = second => { const w = createWalker(flat); let high = 0, told = []; for (let i = 0; i < 120; i++) { w.step({ x: 0, y: 0, jump: i === 5 || second && i === 25 }, dt); high = Math.max(high, w.z); told.push(...w.mover.events); } assert.ok(told.includes('land')); return high; };
  assert.ok(Math.abs(top(false) - .75) < .03); assert.ok(top(true) > 1.1);
});

test('the map says what a wall is and which ledge is a step; off an edge the body falls', () => {
  const height = (x, y) => y > 3 && y < 6 ? .55 : 0, walls = { height, stopped: (x, y, feet) => y > 9 || height(x, y) > feet + .6 }, w = createWalker(walls); let air = false, most = 0, was = 0;
  go(w, { x: 0, y: 1, run: true }, 6, () => { air ||= w.air; most = Math.max(most, Math.abs(w.eye - was)); was = w.eye; });
  assert.ok(w.y < 9 && w.y > 8.8, `${w.y}`); assert.ok(air); assert.ok(most < .2, `the eyes jumped ${most} m in a picture`);
  const low = createWalker({ height, stopped: (x, y, feet) => height(x, y) > feet + .35 }); go(low, { x: 0, y: 1 }, 5); assert.ok(low.y < 3 && low.z === 0);
});

test('in first person the body goes sideways and backwards; led along a way it goes where it is led; put elsewhere it starts afresh', () => {
  const w = createWalker(flat); w.put(0, 0, .5); go(w, { x: 0, y: -1, look: .5 }, 2); assert.ok(Math.abs(w.face - .5) < .01 && w.y < -2);
  for (let i = 1; i < 60; i++) w.led(0, w.y + 1.6 * dt, 0, dt); assert.ok(Math.abs(w.mover.speed - 1.6) < .1);
  w.meet(50, 50, 1); assert.deepEqual([w.x, w.y, w.mover.speed], [50, 50, 0]);
});

test('a link that opens the map inside a house: the walker asks for the ground only on its first step', () => {
  let asked = 0; const w = createWalker({ height: () => { asked++; return 2; }, stopped: () => false }); w.left(); assert.equal(asked, 0); w.meet(0, 0, 0); assert.ok(asked > 0 && w.z === 2);
  assert.ok(/walker\?\.left\(\)/.test(readFileSync(new URL('../twin/index.html', import.meta.url), 'utf8').split('function setMode(')[1].split('\nfunction ')[0]));
});

test('moves come from Lemuria Worlds, or from a copy on this computer or one of its own previews, and from nowhere else', () => {
  const usual = 'https://lemuria-worlds.vercel.app/assets/moves/';
  assert.equal(movesHome(null), usual); assert.equal(movesHome('http://localhost:4173'), 'http://localhost:4173/assets/moves/'); assert.equal(movesHome('https://lemuria-worlds-abc1.vercel.app/x'), 'https://lemuria-worlds-abc1.vercel.app/assets/moves/');
  for (const bad of ['https://example.com', 'https://lemuria-worlds.vercel.app.example.com', 'http://lemuria-worlds.vercel.app', 'javascript:1', 'https://xlemuria-worlds.vercel.app']) assert.equal(movesHome(bad), usual, bad);
});
