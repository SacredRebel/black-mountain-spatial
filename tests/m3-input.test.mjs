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

