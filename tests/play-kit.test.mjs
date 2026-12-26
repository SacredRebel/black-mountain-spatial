import assert from 'node:assert/strict';
import { test } from 'node:test';
import { TUNE, createMover, stepMover, dropBy, createRig, cycleCamera, stepRig, feel, MODES, moveFrom, doubleTap, createInput, radial, forward, pitchSpan } from '../twin/play/index.mjs';

const idle = { amount: 0 };
const run = (m, inp, s, dt = 1 / 60) => { const ev = []; for (let t = 0; t < s; t += dt) ev.push(...stepMover(m, inp, dt).events); return ev; };

test('a jump, then one double jump in the air and no third', () => {
  const m = createMover();
  assert.deepEqual(stepMover(m, { ...idle, jump: true }, 1 / 60).events, ['jump']);
  run(m, idle, .1);
  assert.deepEqual(stepMover(m, { ...idle, jump: true }, 1 / 60).events, ['double']);
  run(m, idle, .05);
  assert.deepEqual(stepMover(m, { ...idle, jump: true }, 1 / 60).events, []);
  assert.ok(run(m, idle, 2).includes('land'));
  assert.equal(m.air, false); assert.equal(m.jumps, 0);
});

test('the double jump goes higher than one jump', () => {
  const top = presses => { const m = createMover(); let h = 0; for (let i = 0; i < 180; i++) { stepMover(m, { ...idle, jump: presses.includes(i) }, 1 / 60); h = Math.max(h, m.z); } return h; };
  const one = top([0]), two = top([0, 20]);
  assert.ok(one > .75 && one < .85, `one jump ${one}`); assert.ok(two > one + .4, `double ${two}`);
});

test('coyote time: a jump just after the ground fell away counts as the first jump, a late one as the air jump', () => {
  const m = createMover(); stepMover(m, idle, 1 / 60); dropBy(m, 2); run(m, idle, .06);
  assert.deepEqual(stepMover(m, { ...idle, jump: true }, 1 / 60).events, ['jump']);
  const late = createMover(); stepMover(late, idle, 1 / 60); dropBy(late, 2); run(late, idle, .2);
  assert.deepEqual(stepMover(late, { ...idle, jump: true }, 1 / 60).events, ['double']);
});

test('a jump pressed just before landing is kept and fires on touchdown', () => {
  const b = createMover(); stepMover(b, { ...idle, jump: true }, 1 / 60); stepMover(b, idle, 1 / 60); b.jumps = 2;   // both jumps used up
  while (!(b.vz < 0 && b.z < .05)) stepMover(b, idle, 1 / 60);
  const ev = [...stepMover(b, { ...idle, jump: true }, 1 / 60).events, ...run(b, idle, .1)];
  assert.ok(ev.includes('land') && ev.includes('jump'), ev.join());
});

test('dash bursts, then waits for its cooldown', () => {
  const m = createMover();
  const first = stepMover(m, { amount: 1, dash: true }, 1 / 60);
  assert.deepEqual(first.events, ['dash']); assert.equal(first.speed, TUNE.dash); assert.equal(m.state, 'dash');
  run(m, { amount: 1 }, .3);
  assert.deepEqual(stepMover(m, { amount: 1, dash: true }, 1 / 60).events, []);
  run(m, { amount: 1 }, TUNE.dashCool);
  assert.deepEqual(stepMover(m, { amount: 1, dash: true }, 1 / 60).events, ['dash']);
});

test('speeds by state: walk, run, sprint, crouch', () => {
  const m = createMover(), sp = inp => (stepMover(m, inp, 1 / 60), [stepMover(m, inp, 1 / 60).speed, m.state]);
  assert.deepEqual(sp({ amount: 1 }), [TUNE.walk, 'walk']);
  assert.deepEqual(sp({ amount: 1, run: true }), [TUNE.run, 'run']);
  assert.deepEqual(sp({ amount: 1, sprint: true }), [TUNE.sprint, 'sprint']);
  assert.deepEqual(sp({ amount: 1, crouch: true }), [TUNE.crouch, 'crouch']);
  assert.deepEqual(sp({ amount: 0 }), [TUNE.walk, 'idle']);
  assert.ok(TUNE.sprint > TUNE.run && TUNE.run > TUNE.walk);
});

test('a double tap forward latches sprint until forward is let go', () => {
  const s = { t: -9, up: true, latch: false };
  assert.equal(doubleTap(s, 1, 0), false); doubleTap(s, 0, .1);
  assert.equal(doubleTap(s, 1, .2), true); assert.equal(doubleTap(s, 1, 1), true);
  assert.equal(doubleTap(s, 0, 1.1), false);
  doubleTap(s, 1, 2); doubleTap(s, 0, 2.2); assert.equal(doubleTap(s, 1, 2.6), false);   // too slow
});

test('keys and a stick make one move, never longer than 1', () => {
  const m = moveFrom({ KeyW: true, KeyD: true }, { x: 0, y: 0 }, { x: 0, y: 0 });
  assert.ok(Math.abs(Math.hypot(m.x, m.y) - 1) < 1e-9 && m.x > 0 && m.y > 0);
  assert.equal(moveFrom({}, { x: 0, y: -1 }, { x: 0, y: 0 }).analog, 1);
});

test('the input counts a press once and forgets everything on reset', () => {
  const listeners = {}, target = { addEventListener: (t, f) => (listeners[t] ??= []).push(f) };
  const inp = createInput({ target });
  listeners.keydown.forEach(f => f({ code: 'KeyC' })); listeners.keydown.forEach(f => f({ code: 'KeyW' }));
  const a = inp.frame(0, 1 / 60); assert.equal(a.camera, true); assert.equal(a.move.y, 1);
  assert.equal(inp.frame(16, 1 / 60).camera, false);
  inp.reset(); assert.equal(inp.frame(32, 1 / 60).move.y, 0);
});

test('the camera cycles through five views, easing each change without NaN', () => {
  const rig = createRig(), ctx = { feet: [10, 50, -20], eye: TUNE.eye, yaw: .4, pitch: -.1, floor: () => 45, solid: () => false };
  stepRig(rig, ctx, 1 / 60);
  const seen = [];
  for (let i = 0; i < MODES.length; i++) {
    const before = [...rig.pos]; cycleCamera(rig); seen.push(rig.mode);
    const first = stepRig(rig, ctx, 1 / 60);
    for (const v of [...first.pos, ...first.look]) assert.ok(Number.isFinite(v));
    if (rig.mode !== 'fly') assert.ok(Math.hypot(first.pos[0] - before[0], first.pos[1] - before[1], first.pos[2] - before[2]) < 3, `${rig.mode} jumped`);
    for (let k = 0; k < 40; k++) stepRig(rig, ctx, 1 / 60);
    assert.equal(rig.blend, 1);
  }
  assert.deepEqual(seen, [...MODES.slice(1), MODES[0]]);
});

test('views keep their rules: behind stops at a wall, fly-around stays above the ground, free fly hands back where it is', () => {
  const ctx = { feet: [0, 0, 0], eye: TUNE.eye, yaw: 0, pitch: 0, floor: () => 0 };
  const rig = createRig('third'); for (let i = 0; i < 60; i++) stepRig(rig, { ...ctx, solid: (x, y, z) => z > 1.5 }, 1 / 60);
  assert.ok(rig.pos[2] < 1.5, `behind ${rig.pos[2]}`);
  const orbit = createRig('orbit'); for (let i = 0; i < 60; i++) stepRig(orbit, { ...ctx, floor: () => 20 }, 1 / 60);
  assert.ok(orbit.pos[1] >= 21);
  const fly = createRig('fly'); stepRig(fly, ctx, 1 / 60);
  for (let i = 0; i < 60; i++) stepRig(fly, { ...ctx, move: { f: 1 } }, 1 / 60);
  assert.ok(fly.pos[2] < -8, `flew ${fly.pos[2]}`);
  const { drop } = cycleCamera(fly); assert.deepEqual(drop, fly.pos);
  const still = createRig(); stepRig(still, ctx, 1 / 60); cycleCamera(still); stepRig(still, { ...ctx, still: true }, 1 / 60); assert.equal(still.blend, 1);
});

// from the Game Studios / gamedev guides: radial deadzone, frame-rate independence, trauma shake, toggle for a busy thumb
test('the stick deadzone is radial: rest is zero, diagonals are not clipped, full push is length 1', () => {
  assert.deepEqual(radial(.1, .05), { x: 0, y: 0 });
  const d = radial(.5, .5); assert.ok(Math.abs(d.x - d.y) < 1e-9 && d.x > 0);
  const f = radial(1, 0); assert.ok(Math.abs(f.x - 1) < 1e-9);
});

const ctx = (solid) => ({ feet: [0, 0, 0], eye: TUNE.eye, yaw: 0, pitch: 0, solid, floor: () => 0 });
const settle = (fps, s, fn) => { const rig = createRig(); fn?.(rig); for (let i = Math.round(s * fps); i > 0; i--) stepRig(rig, ctx(), 1 / fps); return rig; };
test('the camera feels the same at 30 and 144 frames a second', () => {
  const a = settle(30, .4, r => { r.shown = 'third'; r.arm = .6; }), b = settle(144, .4, r => { r.shown = 'third'; r.arm = .6; });
  assert.ok(Math.abs(a.arm - b.arm) < .08, `arm ${a.arm} vs ${b.arm}`);
  const c = settle(30, .3, r => feel(r, ['double'])), e = settle(144, .3, r => feel(r, ['double']));
  assert.ok(Math.abs(c.trauma - e.trauma) < .06, `trauma ${c.trauma} vs ${e.trauma}`);
});

test('a double jump shakes the view a little and fades; reduced motion never shakes', () => {
  const rig = createRig(), still = stepRig(rig, ctx(), 1 / 60).pos;
  feel(rig, ['double']); const p = stepRig(rig, ctx(), 1 / 60);
  assert.ok(Math.hypot(p.pos[0] - still[0], p.pos[1] - still[1], p.pos[2] - still[2]) > .005 && p.fovAdd > 0);
  for (let i = 0; i < 90; i++) stepRig(rig, ctx(), 1 / 60); assert.equal(rig.trauma, 0);
  const calm = createRig(); feel(calm, ['double', 'dash'], true); assert.equal(stepRig(calm, { ...ctx(), still: true }, 1 / 60).fovAdd, 0);
});

test('the phone Sprint button toggles, so one thumb steers while it runs', () => {
  const ls = {}, el = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, addEventListener(t, f) { ls[t] = f; } };
  const play = createInput({ target: { addEventListener() {} } }); play.button(el, 'sprint', { toggle: true });
  const tap = () => ls.pointerdown({ preventDefault() {}, stopPropagation() {} });
  tap(); assert.equal(play.frame(0, 1 / 60).sprint, true); assert.equal(play.frame(16, 1 / 60).sprint, true); assert.equal(el.attrs['aria-pressed'], 'true');
  tap(); assert.equal(play.frame(32, 1 / 60).sprint, false); assert.equal(el.attrs['aria-pressed'], 'false');
});

test('from above and around you the look turns and tilts the view, nothing turns by itself, and forward leads away from the camera', () => {
  for (const mode of ['bird', 'orbit']) {
    const at = (yaw, pitch, zoom = 0) => { const r = createRig(mode); for (let i = 0; i < 90; i++) stepRig(r, { ...ctx(), yaw, pitch, zoom: i ? 0 : zoom }, 1 / 60); return r.pos; };
    const [low, top] = pitchSpan(mode), a = at(0, 0), tall = p => p[1] / Math.hypot(p[0], p[2]), long = Math.hypot(...a);
    const r = createRig(mode); for (let i = 0; i < 300; i++) stepRig(r, ctx(), 1 / 60); r.pos.forEach((v, i) => assert.ok(Math.abs(v - a[i]) < 1e-6, `${mode} moved by itself`));
    assert.ok(tall(at(0, low)) > 8, `${mode} looks straight down`); assert.ok(tall(at(0, top)) < .5, `${mode} looks along the land`); assert.ok(at(0, top)[1] > 0);
    const q = at(.9, 0), f = forward(.9, 0); assert.ok((-q[0] * f[0] - q[2] * f[2]) / Math.hypot(q[0], q[2]) > .999, `${mode}: forward is away from the camera`);
    assert.ok(Math.hypot(...at(0, 0, 5)) > long * 1.3); assert.ok(Math.hypot(...at(0, 0, -5)) < long * .8);
  }
});

test('free fly is quick, much quicker with Sprint, glides to a stop, and only a real flight sets the walker down elsewhere', () => {
  const run = fast => { const r = createRig('fly'); r.pos = [0, 60, 0]; for (let i = 0; i < 60; i++) stepRig(r, { ...ctx(), move: { f: 1, fast } }, 1 / 60); const z = r.pos[2]; for (let i = 0; i < 60; i++) stepRig(r, { ...ctx(), move: { f: 1, fast } }, 1 / 60); return [z - r.pos[2], r]; };
  const [slow] = run(false), [fast, r] = run(true); assert.ok(slow > 20 && slow < 60, `${slow} m/s`); assert.ok(fast > slow * 3 && fast < 200, `${fast} m/s`);
  const z = r.pos[2]; for (let i = 0; i < 120; i++) stepRig(r, ctx(), 1 / 60); assert.ok(r.pos[2] < z); const rest = r.pos[2]; stepRig(r, ctx(), 1 / 60); assert.ok(Math.abs(r.pos[2] - rest) < .01);
  const pass = createRig(); stepRig(pass, ctx(), 1 / 60); cycleCamera(pass, 'fly'); stepRig(pass, ctx(), 1 / 60); assert.equal(cycleCamera(pass, 'third').drop, null);
});
