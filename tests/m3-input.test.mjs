// M3: a drag only looks, a plain click captures the mouse, and nothing but a held key or a pushed stick moves the body.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { TUNE, createInput } from '../twin/play/index.mjs';

const emitter = () => { const on = {}; return { on, addEventListener: (n, f) => (on[n] ||= []).push(f), fire: (n, e = {}) => (on[n] || []).forEach(f => f(e)) }; };
function rig(){
  const win = emitter(), surface = emitter(), doc = Object.assign(emitter(), { pointerLockElement: null }), stick = Object.assign(emitter(), { style: {}, setPointerCapture(){} });
  globalThis.document = doc; const play = createInput({ target: win }); play.attach({ surface, stick });
  const mouse = (type, x, y, t, buttons = 1) => { const e = { pointerId: 1, pointerType: 'mouse', clientX: x, clientY: y, timeStamp: t, buttons, button: 0 }; if (type === 'pointerdown') surface.fire(type, e); win.fire(type, e); };
  const lock = (on, t) => { doc.pointerLockElement = on ? surface : null; doc.fire('pointerlockchange', { timeStamp: t }); };
  return { win, play, mouse, lock, look: () => play.frame(0, 1 / 60).look, move: (dx, dy, t) => win.fire('mousemove', { movementX: dx, movementY: dy, timeStamp: t }) };
}

test('a drag looks and is no click, wherever it ends; a short still press is one', () => {
  const r = rig();
  r.mouse('pointerdown', 100, 100, 0); r.mouse('pointermove', 180, 110, 60); r.mouse('pointermove', 101, 100, 120); r.mouse('pointerup', 101, 100, 130, 0);
  assert.equal(r.play.plainClick, false, 'out and back again is still a drag');
  assert.ok(Math.abs(r.look().dx) > 0);
  r.mouse('pointerdown', 100, 100, 1000); r.mouse('pointermove', 103, 102, 1050); r.mouse('pointerup', 103, 102, 1100, 0);
  assert.equal(r.play.plainClick, true);
  r.mouse('pointerdown', 100, 100, 2000); r.mouse('pointerup', 100, 100, 2900, 0);
  assert.equal(r.play.plainClick, false, 'a long press is not a click');
});

test('the one oversized jump right after capture is not a look; a quick turn later is', () => {
  const r = rig(); r.lock(true, 1000);
  r.move(640, -300, 1040); assert.deepEqual(r.look(), { dx: 0, dy: 0 });
  r.move(12, 0, 1050); assert.ok(Math.abs(r.look().dx - 12 * TUNE.lookMouse) < 1e-9);
  r.move(300, 0, 1600); assert.ok(Math.abs(r.look().dx - 300 * TUNE.lookMouse) < 1e-9);
});

test('when capture ends only the look starts afresh: a held W keeps walking', () => {
  const r = rig(); r.win.fire('keydown', { code: 'KeyW' }); r.lock(true, 0); r.move(20, 5, 900); r.lock(false, 1000);
  const f = r.play.frame(0, 1 / 60); assert.equal(f.move.y, 1); assert.equal(f.look.dx, 0);
  const page = readFileSync(new URL('../twin/index.html', import.meta.url), 'utf8');
  assert.doesNotMatch(page, /pointerlockchange[^\n]*resetInput/);
});

test('a drag whose release was never seen ends with the first move that has no button down', () => {
  const r = rig(); r.mouse('pointerdown', 100, 100, 0); r.mouse('pointermove', 200, 100, 50, 0); r.mouse('pointermove', 300, 100, 60, 0);
  assert.equal(r.look().dx, 0);
});

// ---- standing still
const controller = (axes, pressed = [], mapping = 'standard') => ({ connected: true, mapping, axes, buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: pressed.includes(i) })) });
const withPad = (pad, f) => { const was = Object.getOwnPropertyDescriptor(globalThis, 'navigator'); Object.defineProperty(globalThis, 'navigator', { value: { getGamepads: () => [pad.now] }, configurable: true }); try { f(); } finally { Object.defineProperty(globalThis, 'navigator', was); } };

test('a controller lying on the desk does not walk: worn sticks rest up to .24 off their middle', () => withPad({ now: controller([.12, -.2, .1, .2]) }, () => {
  const f = createInput({ target: emitter() }).frame(0, 1 / 60); assert.equal(f.amount, 0); assert.deepEqual(f.look, { dx: 0, dy: 0 });
}));

test('a device that is no standard controller moves nothing; a pushed standard stick walks', () => {
  withPad({ now: controller([-1, -1, 0, 0], [], '') }, () => assert.equal(createInput({ target: emitter() }).frame(0, 1 / 60).amount, 0));
  withPad({ now: controller([0, -1, 0, 0]) }, () => assert.equal(createInput({ target: emitter() }).frame(0, 1 / 60).move.y, 1));
});

test('while the menu holds the walk no stick, key or button reaches the body, and a button that closed the menu is no jump', () => {
  const pad = { now: controller([0, -1, 0, 0], [0]) };
  withPad(pad, () => { const play = createInput({ target: emitter() }); play.enabled = false; play.stick.y = -1; play.keys.KeyW = true;
    const f = play.frame(0, 1 / 60); assert.equal(f.amount, 0); assert.equal(f.jump, false); assert.equal(f.sprint, false);
    play.reset(); play.enabled = true; pad.now = controller([0, 0, 0, 0], [1]); assert.equal(play.frame(16, 1 / 60).dash, false, 'B closed the menu');
    pad.now = controller([0, 0, 0, 0]); play.frame(32, 1 / 60); pad.now = controller([0, 0, 0, 0], [1]); assert.equal(play.frame(48, 1 / 60).dash, true); });
});

test('from a stroll, a run or a sprint the body stands within a quarter of a second, at 60 and at 25 frames a second', async () => {
  const { ease } = await import('../twin/walk-motion.mjs');
  for (const from of [1.6, 3.6, 7]) for (const dt of [1 / 60, 1 / 25]) { const v = { x: 0, y: from }; let t = 0; while (v.y && t < 2) { ease(v, 0, 0, dt); t += dt; } assert.ok(t <= .285, `${from} m/s at ${Math.round(1 / dt)} fps: ${t.toFixed(2)} s`); }
});
