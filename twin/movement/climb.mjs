// Climbing, vaulting, ladders, ropes, slides, wall runs, diving and gliding, with one button that does what fits the place in front.
// Only what a world has marked can be climbed (markClimb below), so nobody gets over a wall that ends the world.
// How a place is found, how a body is brought onto a ledge by its own hands ("motion warping") and how one hold leads to the next
// follow Dynamic-Parkour-System (Èric Canela), Traverser (Aitor Simona Bouzas) and Kinema (Pranshul Chandhok), all MIT: see LICENCES.md. Their
// code is C# for Unity and Rapier; this is written anew on plain numbers. No animation of theirs is used.
import { PATHS } from './real.mjs';
import { TABLE } from './table.mjs';
import { stepMover } from './mover.mjs';
import { clamp, ease, smooth, wrap } from './maths.mjs';

// --- marking -----------------------------------------------------------------------------------------------------------------
/**
 * What a world hands in, in metres; n is the side a person stands on, as a yaw (0 looks along +z) or worked out.
 *   { kind: 'block', x, z, yaw, w, d, top, bottom }     a wall, crate or rock with a flat top: vaulted, climbed onto, hung from
 *   { kind: 'ledge', a: [x, z], b: [x, z], y, n }       an edge for the hands only; stand: true if one can pull up and stand there
 *   { kind: 'wall', a, b, n, bottom, top, stand }       a face with holds all over
 *   { kind: 'ladder', x, z, n, bottom, top, rung, stand }
 *   { kind: 'pole' | 'rope', x, z, bottom, top }        a rope hangs free below and swings; a pole with a radius r is a trunk to hug
 *   a wall may name its holds, [metres from a, height]: hands and feet then go from one to the next
 *   { kind: 'run', a, b, n, bottom, top }               a wall to run along
 *   { kind: 'slide', a: [x, y, z], b: [x, y, z], w }
 *   { kind: 'beam', a: [x, z], b: [x, z], w }           walked with care; the world's own ground carries it
 */
export function markClimb(list) {
  const out = [], line = (kind, a, b, n, more) => { const dx = b[0] - a[0], dz = b[1] - a[1], long = Math.hypot(dx, dz); out.push({ kind, ax: a[0], az: a[1], tx: dx / long, tz: dz / long, long, nx: Math.sin(n), nz: Math.cos(n), ...more }); };
  for (const m of list) {
    if (m.kind === 'block') { const s = Math.sin(m.yaw || 0), c = Math.cos(m.yaw || 0), at = (x, z) => [m.x + x * c + z * s, m.z - x * s + z * c], w = m.w / 2, d = m.d / 2, P = [at(-w, d), at(w, d), at(w, -d), at(-w, -d)];
      for (let i = 0; i < 4; i++) line('edge', P[i], P[(i + 1) % 4], (m.yaw || 0) + i * Math.PI / 2, { y: m.top, bottom: m.bottom ?? 0, stand: m.stand !== false, thick: i % 2 ? m.w : m.d, group: m, next: 1 }); }
    else if (m.kind === 'ledge') line('edge', m.a, m.b, m.n, { y: m.y, bottom: m.bottom ?? -1e3, stand: !!m.stand, thick: 9, group: m });
    else if (m.kind === 'wall') { line('wall', m.a, m.b, m.n, { bottom: m.bottom ?? 0, y: m.top, stand: m.stand !== false, thick: 9, group: m, holds: m.holds }); if (m.stand !== false) line('edge', m.a, m.b, m.n, { y: m.top, bottom: m.bottom ?? 0, stand: true, thick: 9, group: m }); }
    else if (m.kind === 'run') line('run', m.a, m.b, m.n, { bottom: m.bottom ?? 0, y: m.top });
    else if (m.kind === 'ladder') out.push({ kind: 'ladder', x: m.x, z: m.z, nx: Math.sin(m.n), nz: Math.cos(m.n), bottom: m.bottom ?? 0, y: m.top, rung: m.rung ?? .3, stand: m.stand !== false });
    else out.push({ ...m, y: m.top });
  }
  return out;
}

// --- the shape of the captured climbs: how the body itself goes, so that a place of another height is met exactly ---------------
const HOP = { time: .63, y: [0, .144, .289, .423, .546, .67, .784, .887, .948, .99, 1], z: [0, .11, .23, .37, .51, .66, .81, .98, 1.16, 1.35, 1.54], edge: .7 };
const PULL = { time: 3.46, y: [0, .184, .41, .527, .652, .705, .802, .957, 1, 1, 1], z: [0, 0, 0, .05, .2, .54, .88, .97, 1, 1, 1], high: 2.07, rate: 1.9, end: .74 };
const HANG = 2.04, OFF = .21, GRIP = [.17, -.17];
const curve = (a, u) => { const f = clamp(u, 0, 1) * (a.length - 1), i = Math.min(a.length - 2, Math.floor(f)); return a[i] + (a[i + 1] - a[i]) * (f - i); };
const back = (a, v) => { for (let i = 1; i < a.length; i++) if (a[i] >= v) return (i - 1 + clamp((v - a[i - 1]) / (a[i] - a[i - 1] || 1), 0, 1)) / (a.length - 1); return 1; };

export const createClimber = () => ({ doing: null, offer: null, wait: 0, cool: 0, grips: null });
export const WORDS = { vault: 'Vault', hop: 'Climb', pull: 'Climb', grab: 'Grab', ladder: 'Ladder', pole: 'Climb', rope: 'Rope', wall: 'Climb', slide: 'Slide', run: 'Wall run', dive: 'Dive', glide: 'Glide', up: 'Climb up', over: 'Climb down', drop: 'Let go', reach: 'Reach', out: 'Climb out', fold: 'Drop' };

/** The nearest point of a marked line: how far along, how far in front of it (positive: on the climber's side). */
function toLine(e, x, z) { const dx = x - e.ax, dz = z - e.az; return { s: dx * e.tx + dz * e.tz, d: dx * e.nx + dz * e.nz }; }
const facing = e => Math.atan2(-e.nx, -e.nz);

/** What the button would do here. list: from markClimb. Returns {act, thing, word, ...} or null. */
export function findClimb(m, push, world, list = world.climb || []) {
  const moving = Math.hypot(push.x || 0, push.z || 0) > .1, yaw = moving ? Math.atan2(push.x, push.z) : m.yaw, fx = Math.sin(yaw), fz = Math.cos(yaw), k = m.scale || 1, fast = m.speed > 2, air = m.mode === 'air', reachOut = fast ? .75 + m.speed * .3 : air ? .8 : 1.05; let best = null;
  const take = (act, thing, cost, more) => { if (!best || cost < best.cost) best = { act, thing, cost, word: WORDS[act], ...more }; };
  for (const e of list) {
    if (e.kind === 'edge' || e.kind === 'wall' || e.kind === 'run') {
      const { s, d } = toLine(e, m.x, m.z), into = -(fx * e.nx + fz * e.nz), h = e.y - m.y;
      if (e.kind === 'run') { const along = m.speed > 1 ? (m.vx * e.tx + m.vz * e.tz) / m.speed : 0; if (m.speed > 3 && d > .1 && d < 1.3 && s > -.2 && s < e.long - .6 && Math.abs(along) > .72 && m.y < e.y - 1.7 && (along > 0 ? e.long - s : s) > 1.5) take('run', e, d * .8, { dir: Math.sign(along) }); continue; }
      if (s < .12 || s > e.long - .12) continue;
      if (e.kind === 'wall') { if (d > .05 && d < reachOut && into > .5 && m.y < e.y - 1.2 && m.y > e.bottom - 1 && !(h < 2.7 && e.stand)) take('wall', e, d + .1); continue; }
      if (d > .02 && d < reachOut && into > .45) { // in front of it
        if (h > .45 && h <= 1.3 * k && e.stand && !air) take(e.thick <= .75 && h < 1.2 && (fast || moving && m.speed > 1.2) && world.ground(m.x - e.nx * (d + e.thick + .5), m.z - e.nz * (d + e.thick + .5), m.y + .5) < e.y - .35 ? 'vault' : 'hop', e, d, {});
        else if (h > (air ? .9 : 1.3) * k && h <= 2.12 * k && e.stand) take(m.mode === 'swim' ? 'out' : 'pull', e, d);
        else if (h > 2.12 * k && h <= (HANG + (air ? .35 : TABLE.jump)) * k + .1) take('grab', e, d + .05);
      }
      else if (d <= .05 && d > -.7 && e.stand && Math.abs(h) < .25 && into < -.4 && m.speed < 2.4 && !air && e.y - world.ground(m.x + e.nx * (.5 - d), m.z + e.nz * (.5 - d), m.y + .3) > 1.9) take('fold', e, .4 - d, {}); // at the top, looking over the edge
    } else if (e.kind === 'ladder') {
      const dx = m.x - e.x, dz = m.z - e.z, d = dx * e.nx + dz * e.nz, side = Math.abs(-dx * e.nz + dz * e.nx), into = -(fx * e.nx + fz * e.nz); if (side > .7) continue;
      if (d > 0 && d < 1.1 && into > .4 && m.y < e.y - 1 && m.y > e.bottom - .6) take('ladder', e, d * .8); else if (e.stand && Math.abs(m.y - e.y) < .3 && d > -1 && d < .3 && into < -.3) take('over', e, .5 - d * .2);
    } else if (e.kind === 'pole' || e.kind === 'rope') {
      const dx = e.x - m.x, dz = e.z - m.z, d = Math.hypot(dx, dz), into = d > .05 ? (dx * fx + dz * fz) / d : 1, grab = (e.kind === 'rope' ? e.bottom : m.y) - m.y; if (d < (fast || air ? 1.5 : 1.1) && into > .35 && m.y < e.y - 1.9 && grab < 2.7) take(e.kind, e, d * .8);
    } else if (e.kind === 'slide') { const dx = m.x - e.a[0], dz = m.z - e.a[2], lx = e.b[0] - e.a[0], lz = e.b[2] - e.a[2], l = Math.hypot(lx, lz), along = (dx * lx + dz * lz) / l, side = Math.abs(dx * lz - dz * lx) / l; if (Math.abs(m.y - e.a[1]) < .4 && along > -1.2 && along < .5 && side < e.w / 2 + .1 && (fx * lx + fz * lz) / l > .4) take('slide', e, .3 + side); }
  }
  if (best) return best;
  if (air && world.glide && m.vy < .5 && m.y - world.ground(m.x, m.z, m.y) > 1.8) return { act: 'glide', word: WORDS.glide };
  if (m.mode === 'ground' && world.water && (moving || m.speed < .3)) { const x = m.x + fx * 1.5, z = m.z + fz * 1.5, w = world.water(x, z), g = world.ground(x, z, m.y); if (w > -Infinity && m.y - w > .6 && w - g > 1.2) return { act: 'dive', word: WORDS.dive, water: w }; }
  return null;
}

/** The hold of a wall that is nearest to where a hand or foot wants to go: hands lie on its upper side, feet stand on it. Without holds: anywhere. */
function holdNear(e, s, y, hand) { if (!e.holds) return [s, y]; let best = .16, to = null; for (const h of e.holds) { const q = (h[0] - s) ** 2 + (h[1] - y) ** 2; if (q < best) { best = q; to = h; } } return to ? [to[0], to[1] + (hand ? .02 : .06)] : [s, y]; }

// --- hands and feet that go from hold to hold --------------------------------------------------------------------------------
/** places: function(limb 0..3, ahead) → the hold a limb would take now; limbs: left hand, right hand, left foot, right foot. */
function grips(c, places, gone, dt, stride) {
  let g = c.grips; if (!g) g = c.grips = [0, 1, 2, 3].map(i => { const p = places(i, 0); return { ...p, from: p, to: p, u: 1 }; });
  const busy = g.some(l => l.u < 1); if (!busy) { const far = i => { const n = places(i, 0), l = g[i]; return Math.hypot(n.x - l.x, n.y - l.y, n.z - l.z); }, a = far(1) + far(2), b = far(0) + far(3); if (Math.max(a, b) > stride * .5) for (const i of (Math.abs(a - b) < .02 ? c.last !== 1 : a > b) ? [1, 2] : [0, 3]) { c.last = i === 1 || i === 2 ? 1 : 0; g[i].from = { x: g[i].x, y: g[i].y, z: g[i].z }; g[i].to = places(i, stride * .5); g[i].u = 0; } }
  for (const l of g) if (l.u < 1) { l.u = Math.min(1, l.u + Math.max(gone / (stride * .42), dt / .3)); const u = smooth(l.u), o = Math.sin(Math.PI * l.u) * .07; l.x = l.from.x + (l.to.x - l.from.x) * u + (l.to.nx || 0) * o; l.y = l.from.y + (l.to.y - l.from.y) * u + (l.to.rise || 0) * o; l.z = l.from.z + (l.to.z - l.from.z) * u + (l.to.nz || 0) * o; }
  return g;
}
const letGo = (c, m) => { c.grips = null; m.hand = m.foot = m.pose = null; };
function leave(c, m, mode, vx = 0, vy = 0, vz = 0) { letGo(c, m); c.doing = null; c.cool = .28; m.mode = mode; m.vx = vx; m.vy = vy; m.vz = vz; m.speed = Math.hypot(vx, vz); m.jumps = mode === 'air' ? 1 : 0; m.fell = 0; m.turn = null; m.brake = 0; m.late = 0; if (m.speed > .3) m.want = m.speed; }
const pose = (m, move, time, more) => { m.pose = { move, time, ...more }; };

function begin(c, m, o, push, world) {
  const e = o.thing, d = c.doing = { act: o.act, e, t: 0, x0: m.x, y0: m.y, z0: m.z, yaw0: m.yaw, speed: m.speed, k: m.scale || 1 }; m.mode = 'held'; m.turn = null; c.grips = null; m.events.push(o.act); m.want = 0;
  if (e?.nx !== undefined && e.ax !== undefined) { const l = toLine(e, m.x, m.z); d.s = clamp(l.s, .25, Math.max(.25, e.long - .25)); d.s0 = l.s; d.d0 = l.d; d.side = m.vx * e.tx + m.vz * e.tz; }
  d.air = m.y - world.ground(m.x, m.z, m.y) > .15; if (m.real?.m.wc && !d.air && runsUp(o, m)) d.act = 'pull'; d.old = o.act === 'out'; if (o.act === 'pull' || o.act === 'out') { d.act = 'pull'; d.from = Math.max(0, back(PULL.y, clamp(1 - (e.y - m.y) / (PULL.high * d.k), 0, .9))); }
  if (o.act === 'fold') { d.act = 'pull'; d.down = true; d.u = PULL.end; d.from = 0; }
  if (o.act === 'over') { d.act = 'ladderTop'; d.down = true; }
  if (o.act === 'grab') d.time = clamp(.24 + Math.max(0, e.y - HANG * d.k - m.y) * .22, .24, .42);
  if (o.act === 'run') { d.dir = o.dir; d.v = clamp(m.speed, 4.6, 6.4); d.lift = Math.max(0, m.vy) * .12; }
  if (o.act === 'rope') { const a = Math.min(.5, m.speed * .11); d.down = clamp(e.y - m.y - HANG * d.k, .3, e.y - e.bottom - .1); d.ax = a * Math.sin(m.yaw); d.az = a * Math.cos(m.yaw); d.wx = d.wz = 0; }
  if (o.act === 'dive') { d.wind = m.speed > 1.5 ? .12 : .45; d.v = Math.max(3, m.speed); d.vy = 3.4; d.go = m.speed > 1.5 ? m.speed : 0; }
  if (o.act === 'slide') d.v = Math.max(1.6, m.speed * .7);
}
/** Going to a hold from where the body happens to be: the difference melts away in the first moments. */
const meet = (m, d, x, y, z, yaw, time) => { const w = 1 - smooth(d.t / time); if (d.mx === undefined) { d.mx = d.x0 - x; d.my = d.y0 - y; d.mz = d.z0 - z; d.mt = wrap(d.yaw0 - yaw); } m.x = x + d.mx * w; m.y = y + d.my * w; m.z = z + d.mz * w; m.yaw = wrap(yaw + d.mt * w); return 1 - w; };
const edgeAt = (e, s, out, y) => ({ x: e.ax + e.tx * s + e.nx * out, y, z: e.az + e.tz * s + e.nz * out });
/** Left on the climber is the way back along a line whose front faces him, as seen by him: +1 if the line runs to his left. */
const leftOf = e => Math.sign(e.tx * Math.cos(facing(e)) - e.tz * Math.sin(facing(e))) || 1;

/**
 * One frame of everything a person does: call this in place of stepMover. push as there, and action: pressed this frame, hold: kept down
 * (then one thing leads into the next by itself). c.offer says what the button would do now, with its word.
 */
export function stepPerson(c, m, push, world, dt, t = m.table || TABLE) {
  if (!c.doing) m.shape = null; if (m.tilt && !c.doing) { const f = Math.exp(-11 * dt); m.tilt.x *= f; m.tilt.z *= f; if (Math.abs(m.tilt.x) + Math.abs(m.tilt.z) < .01) m.tilt = null; }
  if (!world.climb && !world.glide && !world.water) { stepMover(m, push, world, dt, t); return m; }
  if (!(dt > 0)) return m; c.cool = Math.max(0, c.cool - dt); c.wait = push.action ? .45 : Math.max(0, c.wait - dt);
  if (!c.doing) {
    beam(m, world); stepMover(m, m.balance ? { ...push, run: false, sprint: false } : push, world, dt, t); if (world.climb?.length) m.real?.more(); const o = c.offer = c.cool ? null : findClimb(m, push, world);
    if (o && (c.wait > 0 || push.hold && m.speed > 1.5)) { // running up to it: the feet carry on until it is in reach
      const e = o.thing, d = e?.ax !== undefined && o.act !== 'fold' && o.act !== 'run' ? toLine(e, m.x, m.z).d : 0, near = m.real?.m.vt && (o.act === 'vault' || o.act === 'hop') ? realNear(o, m) : m.real?.m.wc && runsUp(o, m) ? PATHS.wc.out0 * (m.scale || 1) : o.act === 'vault' || o.act === 'hop' ? HOP.edge + .06 : o.act === 'grab' || o.act === 'pull' || o.act === 'wall' ? .62 + m.speed * .05 : 9;
      if (d <= near || m.speed < 1.2) { c.wait = 0; const was = m.events; begin(c, m, o, push, world); m.events = was; } else c.wait = Math.max(c.wait, dt * 1.5);
    }
    return m;
  }
  m.events = []; dt = Math.min(dt, .1); const n = Math.max(1, Math.ceil(dt / (1 / 60) - .01)); let p = push; for (let i = 0; i < n && c.doing; i++) { DO[c.doing.act](c, m, c.doing, p, world, dt / n, t); if (c.doing) c.doing.t += dt / n; p = { ...push, action: false, jump: false }; }
  m.speed = Math.hypot(m.vx, m.vz); if (c.doing) c.offer = c.doing.offer ? { act: c.doing.offer, word: WORDS[c.doing.offer] } : null; return m;
}
function beam(m, world) { m.balance = false; for (const e of world.climb || []) if (e.kind === 'beam') { const lx = e.b[0] - e.a[0], lz = e.b[1] - e.a[1], l = Math.hypot(lx, lz), dx = m.x - e.a[0], dz = m.z - e.a[1], along = (dx * lx + dz * lz) / l; if (along > .1 && along < l - .1 && Math.abs(dx * lz - dz * lx) / l < e.w / 2 + .12 && Math.abs(m.y - (e.y ?? m.y)) < .2) { m.balance = true; const side = (dx * lz - dz * lx) / l, k = side * .08; m.x -= k * lz / l; m.z += k * lx / l; } } }

const DO = {
  /** A run-up, one hand on top, up and on. */
  hop(c, m, d, push, world, dt, t) { if (m.real?.m.up) return realUp(c, m, d, push, t); const e = d.e, rate = clamp(d.speed / 2.5, .85, 1.45), u = d.t * rate / HOP.time, h = e.y - d.y0; if (u >= 1) { const go = Math.hypot(push.x, push.z) > .1, v = go ? Math.max(1.5, Math.min(d.speed, t.run)) : .9; m.y = e.y; leave(c, m, 'ground', -e.nx * v, 0, -e.nz * v); return; }
    d.s += d.side * .7 * dt; hopTo(m, d, e, u, h); hopHands(m, d, e, u); pose(m, 'climbup-1m-rm', u * HOP.time); },
  /** The same way up, but over: off the top with the pushing foot, and running on the other side. */
  vault(c, m, d, push, world, dt, t) { if (m.real?.m.vt) return realOver(c, m, d, push, world, dt, t); const e = d.e, rate = clamp(d.speed / 2.5, 1, 1.6), u = d.t * rate / HOP.time, h = e.y - d.y0; d.s += d.side * .7 * dt; const v = Math.max(2.9, d.speed); if (u >= .7) { hopTo(m, d, e, .7, h); leave(c, m, 'air', -e.nx * v + e.tx * d.side * .7, 1.1, -e.nz * v + e.tz * d.side * .7); m.events.push('over'); return; } hopTo(m, d, e, u, h); hopHands(m, d, e, u); pose(m, 'climbup-1m-rm', u * HOP.time); },
  /** Up from the hands: a pull, a knee, and on the feet. Backwards it is the way down into a hang. */
  pull(c, m, d, push, world, dt, t) { if (m.real?.m.hc && !d.old) return realPull(c, m, d, push, dt); const e = d.e, k = d.k; d.u = d.down ? d.u - dt * PULL.rate * 1.15 / PULL.time : (d.u ?? d.from) + dt * PULL.rate / PULL.time * (push.hold || push.x || push.z ? 1.15 : 1);
    if (d.down && d.u <= 0) { d.act = 'hang'; d.t = 9; d.off = 0; m.vx = m.vz = 0; return; }
    if (!d.down && d.u >= PULL.end) { const v = Math.hypot(push.x, push.z) > .1 ? 1.2 : 0; m.y = e.y; leave(c, m, 'ground', -e.nx * v, 0, -e.nz * v); c.cool = .1; return; }
    const out = OFF * k - (OFF * k + .32) * curve(PULL.z, d.u), y = e.y - PULL.high * k + PULL.high * k * curve(PULL.y, d.u), p = edgeAt(e, d.s, out, y); d.x1 ??= 0; meet(m, d, p.x, p.y, p.z, d.down && d.t < .4 ? facing(e) : facing(e), d.down ? .35 : .2);
    const w = (d.down ? smooth((PULL.end - d.u) / .18) : smooth(d.t / .15)) * (1 - smooth((d.u - .5) / .12)); m.hand = GRIP.map((g, i) => ({ ...edgeAt(e, d.s + g * leftOf(e) * k, .02 - .27 * k * smooth((d.u - .29) / .11), e.y - .02 + .1 * k * smooth((d.u - .2) / .1)), w, rate: 30 })); m.foot = null; pose(m, 'ledge-climb-up', d.u * PULL.time); m.vx = m.vz = 0; },
  /** A jump for the edge. */
  grab(c, m, d, push, world, dt) { if (m.real?.m.gr) return realGrab(c, m, d); const e = d.e, u = d.t / d.time, y = e.y - HANG * d.k, p = edgeAt(e, d.s, OFF * d.k, 0); if (u >= 1) { d.act = 'hang'; d.t = 0; d.swing = clamp(d.speed * .05, .03, .2); m.events.push('hold'); return; }
    const w = smooth(u); m.x = d.x0 + (p.x - d.x0) * w; m.z = d.z0 + (p.z - d.z0) * w; m.y = d.y0 + (y - d.y0) * (1 - (1 - u) * (1 - u)) + Math.sin(Math.PI * u) * .06; m.yaw = wrap(d.yaw0 + wrap(facing(e) - d.yaw0) * smooth(u * 1.5)); m.hand = GRIP.map(g => ({ ...edgeAt(e, d.s + g * leftOf(e) * d.k, .02, e.y - .02), w: smooth((u - .35) / .5), rate: 40 })); m.foot = null; if (m.real?.m.jb && u < .5) pose(m, 'jb', PATHS.jb.t0 * .6 + d.t, { half: .08 }); else pose(m, u < .45 ? 'jumpStart' : 'ledge-hang', u < .45 ? .1 + d.t : 0, { half: .09 }); },
  hang(c, m, d, push, world, dt, t) {
    const e = d.e, k = d.k, left = leftOf(e), into = -(push.x * e.nx + push.z * e.nz), along = push.x * e.tx + push.z * e.tz, next = up(world, e, d.s, k); d.offer = e.stand ? 'up' : next ? 'reach' : 'drop';
    if (d.t > .12 && (push.action || push.jump || push.hold && d.t > .2)) { if (into > -.3 && Math.abs(along) < .7 && e.stand && !push.away) { d.hung = true; d.sh = null; d.act = 'pull'; d.from = 0; d.u = 0; d.down = false; d.t = 0; d.mx = undefined; d.x0 = m.x; d.y0 = m.y; d.z0 = m.z; d.yaw0 = m.yaw; c.grips = null; m.events.push('up'); return; }
      const to = into > -.3 && Math.abs(along) < .6 ? next : Math.abs(along) >= .6 ? aside(world, e, d.s, Math.sign(along), k) : null; if (to) { reachFor(c, m, d, to); return; } if (into < -.5) { const v = 3; leave(c, m, 'air', e.nx * v, 3.2, e.nz * v); m.yaw = wrap(facing(e) + Math.PI); m.events.push('jump'); return; } if (push.action && Math.abs(along) < .6) { leave(c, m, 'air', e.nx * .6, 0, e.nz * .6); return; } } // sideways it only looks for the next hold, nobody falls by pressing early
    if (push.crouch) { leave(c, m, 'air', e.nx * .4, 0, e.nz * .4); return; }
    if (m.real?.m.hi) return realHang(c, m, d, world, dt, along);
    let v = Math.abs(along) > .35 ? along * .62 : 0, s = d.s + v * dt; const end = .2; if (s < end || s > e.long - end) { const turn = corner(world, e, s < end ? -1 : 1, d.k); if (turn && d.t > .3) { d.x0 = m.x; d.y0 = m.y; d.z0 = m.z; d.yaw0 = m.yaw; d.e = turn.e; d.s = turn.s; d.mx = undefined; d.t = 0; d.round = .45; c.grips = null; return; } s = clamp(s, end, e.long - end); v = 0; } const gone = Math.abs(s - d.s); d.s = s; d.v = (d.v || 0) + (v - (d.v || 0)) * ease(8, dt);
    const p = edgeAt(e, s, OFF * k, e.y - HANG * k); if (d.round) { meet(m, d, p.x, p.y, p.z, facing(e), d.round); if (d.t > d.round) d.round = 0; } else { m.x = p.x; m.y = p.y; m.z = p.z; m.yaw = facing(e); }
    d.swing = (d.swing || 0) * Math.exp(-1.6 * dt); d.lag = (d.lag || 0) + ((d.v || 0) * left * .22 - (d.lag || 0)) * ease(5, dt); m.tilt = { x: Math.sin(d.t * 5) * d.swing, z: -d.lag, high: HANG * k };
    const g = grips(c, (i, ahead) => i < 2 ? { ...edgeAt(e, clamp(s + GRIP[i] * left * k + Math.sign(v) * ahead * .7, .05, e.long - .05), .02, e.y - .02), nx: e.nx * .4, nz: e.nz * .4, rise: .5 } : edgeAt(e, s, .1, e.y), gone, dt, .34); m.hand = [0, 1].map(i => ({ x: g[i].x, y: g[i].y, z: g[i].z, w: 1, rate: 40 })); m.foot = null; m.vx = m.vz = 0; pose(m, 'ledge-hang', d.t % 1.83); },
  /** From one hold to the next through the air. */
  reach(c, m, d, push, world, dt) { if (m.real?.m.hu) return realReach(c, m, d); const e = d.e, u = d.t / d.time, k = d.k, p = edgeAt(e, d.s, OFF * k, e.y - HANG * k), dip = u < .22 ? -Math.sin(u / .22 * Math.PI) * .1 : 0, w = smooth((u - .18) / .72); if (u >= 1) { d.act = 'hang'; d.t = 0; d.swing = .12; c.grips = null; m.events.push('hold'); return; }
    m.x = d.x0 + (p.x - d.x0) * w + e.nx * Math.sin(Math.PI * w) * d.arc; m.z = d.z0 + (p.z - d.z0) * w + e.nz * Math.sin(Math.PI * w) * d.arc; m.y = d.y0 + (p.y - d.y0) * w + dip + Math.sin(Math.PI * w) * .1; m.yaw = wrap(d.yaw0 + wrap(facing(e) - d.yaw0) * w); m.tilt = null; const old = u < .3;
    m.hand = GRIP.map((g, i) => old ? { ...d.held[i], w: 1 - smooth((u - .18) / .1), rate: 60 } : { ...edgeAt(e, d.s + g * leftOf(e) * k, .02, e.y - .02), w: smooth((u - .5) / .4), rate: 60 }); m.foot = null; if (m.real?.m.jb && u > .2 && u < .7) pose(m, 'jb', PATHS.jb.t0 + (d.t - .2 * d.time) * .7, { half: .1 }); else pose(m, u > .2 && u < .75 ? 'jumpAir' : 'ledge-hang', 0, { half: .12 }); },
  ladder(c, m, d, push, world, dt) {
    const e = d.e, k = d.k, yaw = facing(e), v = climbing(push, yaw, e.nx, e.nz) * (push.sprint || push.run ? 1.35 : .95); d.y ??= Math.max(e.bottom, d.y0); if (d.t > .15 && push.jump) { leave(c, m, 'air', e.nx * 2.4, 2.4, e.nz * 2.4); m.events.push('jump'); return; } if (d.t > .25 && push.action && v <= 0) { leave(c, m, 'air', e.nx * .8, 0, e.nz * .8); return; } d.offer = 'drop';
    const was = d.y; if (d.t > .18) d.y += (d.v = (d.v || 0) + (v - (d.v || 0)) * ease(10, dt)) * dt; const top = e.y - (e.stand ? 1.45 : 1.75) * k; if (d.y >= top) { d.y = top; if (e.stand && v > 0) { toTop(c, m, d, e); return; } } if (d.y <= e.bottom && v < 0) { m.y = e.bottom; leave(c, m, 'ground', 0, 0, 0); return; } d.y = Math.max(d.y, e.bottom);
    meet(m, d, e.x + e.nx * .36 * k, d.y, e.z + e.nz * .36 * k, yaw, .22); const r = e.rung, tx = Math.cos(yaw), tz = -Math.sin(yaw), high = [1.52, 1.52, .36, .36];
    const g = grips(c, (i, ahead) => { const s = (i % 2 ? -1 : 1) * (i < 2 ? .16 : .11) * k, y = e.bottom + Math.max(i < 2 ? 3 : 1, Math.round((d.y + high[i] * k + Math.sign(v) * ahead - e.bottom) / r)) * r; return { x: e.x + tx * s + e.nx * (i < 2 ? .05 : .13), y: y + (i < 2 ? -.01 : .1), z: e.z + tz * s + e.nz * (i < 2 ? .05 : .13), nx: e.nx, nz: e.nz }; }, Math.abs(d.y - was), dt, .6); limbs(m, g, smooth(d.t / .25)); d.beat = ((d.beat || 0) + (d.y - was) / 1.2 * 3.58 + 35.8) % 3.58; pose(m, 'climb-ladder', d.beat); m.vx = m.vz = 0; },
  /** Turning round at the top and feeling for the first rung. */
  ladderTop(c, m, d, push, world, dt) { const e = d.e, k = d.k, end = back(PULL.y, 1 - 1.45 / PULL.high); d.u = (d.u ?? PULL.end) - dt * PULL.rate * 1.15 / PULL.time; if (d.u <= end) { const y = e.y - 1.45 * k; d.act = 'ladder'; d.t = 0; d.x0 = m.x; d.y0 = m.y; d.z0 = m.z; d.yaw0 = m.yaw; d.mx = undefined; d.y = y; c.grips = null; return; }
    const out = .36 * k - (.36 * k + .32) * curve(PULL.z, d.u); meet(m, d, e.x + e.nx * out, e.y - PULL.high * k * (1 - curve(PULL.y, d.u)), e.z + e.nz * out, facing(e), .35); m.hand = m.foot = null; pose(m, 'ledge-climb-up', d.u * PULL.time); m.vx = m.vz = 0; },
  /** Up a pole, a pipe or, with a radius r, round the trunk of a tree: hands and feet on its skin, one diagonal pair after the other. */
  pole(c, m, d, push, world, dt) {
    const e = d.e, k = d.k, r = e.r ?? .035, trunk = r > .09; d.yaw ??= Math.atan2(e.x - d.x0, e.z - d.z0); const fx = Math.sin(d.yaw), fz = Math.cos(d.yaw), round = push.x * Math.cos(d.yaw) - push.z * Math.sin(d.yaw); d.y ??= Math.max(e.bottom, d.y0); d.offer = 'drop';
    const slide = !!push.crouch && !trunk && d.y > e.bottom, v = slide ? -2.1 : climbing(push, d.yaw, -fx, -fz) * (push.sprint || push.run ? 1.1 : .8) * (trunk ? .7 : 1);
    if (d.t > .15 && push.jump) { leave(c, m, 'air', -fx * 2.6, 2.6, -fz * 2.6); m.yaw = wrap(d.yaw + Math.PI); m.events.push('jump'); return; } if (d.t > .25 && push.action) { leave(c, m, 'air', 0, 0, 0); return; }
    const was = d.y; if (d.t > .15) { d.y += (d.v = (d.v || 0) + (v - (d.v || 0)) * ease(slide ? 4 : 10, dt)) * dt; if (!v && Math.abs(round) > .5) d.yaw = wrap(d.yaw + round * 1.4 * dt); } d.y = Math.min(d.y, e.y - 1.85 * k); if (d.y <= e.bottom && v < 0) { m.y = e.bottom; leave(c, m, 'ground', 0, 0, 0); return; } d.y = Math.max(d.y, e.bottom);
    const out = trunk ? r + .15 * k : .29 * k, lx = fz, lz = -fx, on = (a, side, y, lift) => { const nx = -fx * Math.cos(a) + lx * Math.sin(a) * side, nz = -fz * Math.cos(a) + lz * Math.sin(a) * side; return { x: e.x + nx * (r + lift), y, z: e.z + nz * (r + lift), nx, nz }; };
    meet(m, d, e.x - fx * out, d.y, e.z - fz * out, d.yaw, .22); const high = [1.32, 1.62, .42, .26].map(h => h * k), at = (i, ahead) => on(i < 2 ? (trunk ? 2.15 : 1.5) : (trunk ? 1.35 : 1.3), i % 2 ? -1 : 1, d.y + high[i] + ahead, i < 2 ? .012 : .055);
    let g; if (slide) { c.grips = null; g = [0, 1, 2, 3].map(i => at(i, 0)); } else g = grips(c, (i, ahead) => at(i, Math.sign(v) * ahead), Math.abs(d.y - was), dt, trunk ? .55 : .7);
    // the weight goes over to the side that holds, the hips sag while a hand is on its way
    const moving = i => g[i].u < 1 ? Math.sin(Math.PI * g[i].u) : 0, shift = slide ? 0 : (moving(0) - moving(1)) * -.035; d.lat = (d.lat || 0) + (shift - (d.lat || 0)) * ease(8, dt); m.x += lx * d.lat; m.z += lz * d.lat; m.y -= .025 * Math.max(moving(0), moving(1)) * (trunk ? 1.5 : 1);
    const w = smooth(d.t / .25), f = i => ({ x: g[i].x, y: g[i].y, z: g[i].z, w, rate: 40 }); m.hand = [{ ...f(0), palm: true }, { ...f(1), palm: true }]; m.foot = [f(2), f(3)];
    d.beat = ((d.beat || 0) + (d.y - was) / 1.04 * 1.83 + 18.3) % 1.83; pose(m, 'climb-pipe', d.beat); m.vx = m.vz = 0; },
  /** A weight on a string. Climbing it, the hands go over each other and the feet clamp the rope and push. */
  rope(c, m, d, push, world, dt, t) {
    const e = d.e, k = d.k, long = d.down + .2, g = 9.8 / Math.max(1, long); // a weight on a string, pushed along by the legs
    const far = Math.hypot(d.ax, d.az), room = clamp(1.15 - far / .8, 0, 1), help = (p, w) => p * (p * w >= 0 ? .95 * room : .25); d.wx += (-g * Math.sin(d.ax) + help(push.x, d.wx)) * dt; d.wz += (-g * Math.sin(d.az) + help(push.z, d.wz)) * dt; const f = Math.exp(-(.18 + (far > .75 ? 1.5 : 0)) * dt); d.wx *= f; d.wz *= f; d.ax += d.wx * dt; d.az += d.wz * dt; d.offer = 'drop';
    if (d.t > .2 && (push.jump || push.action)) { const vx = d.wx * long * Math.cos(d.ax), vz = d.wz * long * Math.cos(d.az), up2 = push.jump ? 2.6 : 0; leave(c, m, 'air', vx * 1.15, Math.max(up2, up2 + Math.hypot(vx, vz) * .25), vz * 1.15); if (Math.hypot(vx, vz) > .8) m.yaw = Math.atan2(vx, vz); m.events.push('jump'); return; }
    const climb = push.run || push.sprint ? 0 : push.up || 0, was = d.down; d.climbed ??= 0; d.down = clamp(d.down - climb * .5 * (1 + .6 * Math.sin(d.climbed / .22 * Math.PI)) * dt, .3, e.y - e.bottom - .1); d.climbed += was - d.down;
    const swing = Math.hypot(d.ax, d.az), sx = Math.sin(d.ax), sz = Math.sin(d.az), sy = -Math.cos(swing), at = L => ({ x: e.x + sx * L, y: e.y + sy * L, z: e.z + sz * L }), end = at(d.down);
    d.yaw ??= Math.atan2(e.x - d.x0, e.z - d.z0) || d.yaw0; if (Math.hypot(push.x, push.z) > .3 && swing < .5) { const a = wrap(Math.atan2(push.x, push.z) - d.yaw), b = Math.abs(a) > 1.7 ? wrap(a + Math.PI) : a; d.yaw = wrap(d.yaw + clamp(b, -1.6 * dt, 1.6 * dt)); }
    const fx = Math.sin(d.yaw), fz = Math.cos(d.yaw), high = HANG * k, lean = Math.asin(clamp((d.ax * fx + d.az * fz) * .9, -.9, .9)), side = Math.asin(clamp((d.ax * fz - d.az * fx) * .9, -.9, .9)); meet(m, d, end.x - fx * .14, end.y - high, end.z - fz * .14, d.yaw, .22); m.tilt = { x: -lean, z: side, high };
    // how far a hold is from where the climber is: it stays put on the rope while the body goes by, then moves on
    const hold = (period, lag) => { const n = Math.floor((d.climbed + lag) / period), a = (d.climbed + lag) / period - n; return { rel: (n - 1 + smooth(a / .4)) * period - lag - d.climbed, a: a < .4 ? Math.sin(Math.PI * a / .4) : 0 }; };
    const rest = smooth(d.t / .2), palm = i => { const h = hold(.44, i * .22), p = at(d.down - h.rel - .22 - (i ? .06 : 0) + (i ? .12 : 0)), s = i ? -1 : 1; return { x: p.x + (fz * s * .022 - fx * h.a * .06) , y: p.y, z: p.z + (-fx * s * .022 - fz * h.a * .06), w: rest, rate: 40, palm: true }; };
    m.hand = [palm(0), palm(1)];
    const feet = hold(.44, .1), L = Math.min(e.y - e.bottom + .2, d.down + high - .62 - feet.rel - .22); m.foot = [0, 1].map(i => { const p = at(L + i * .09), s = i ? -1 : 1; return { x: p.x + fz * s * .05 - fx * (.07 + feet.a * .05), y: p.y, z: p.z - fx * s * .05 - fz * (.07 + feet.a * .05), w: rest }; });
    // upright on the rope whether it hangs or swings: the tilt carries the swing, the feet keep their clamp
    pose(m, 'rope-hang', d.t % 2.96, { half: .16 }); m.vx = d.wx * long; m.vz = d.wz * long; m.ropeEnd = { ...end, thing: e }; },
  wall(c, m, d, push, world, dt) {
    const e = d.e, k = d.k, yaw = facing(e), left = leftOf(e), fast = push.sprint || push.run ? 1.35 : 1, v = climbing(push, yaw, e.nx, e.nz) * .75 * fast, along = push.x * e.tx + push.z * e.tz, h = Math.abs(along) > .35 ? along * .65 * fast : 0; d.y ??= Math.max(e.bottom, d.y0); d.offer = 'drop';
    if (d.t > .15 && push.jump) { leave(c, m, 'air', e.nx * 2.6, 2.6, e.nz * 2.6); m.yaw = wrap(yaw + Math.PI); m.events.push('jump'); return; } if (d.t > .25 && push.action) { leave(c, m, 'air', e.nx * .5, 0, e.nz * .5); return; }
    const y0 = d.y, s0 = d.s; if (d.t > .15) { d.v = (d.v || 0) + (v - (d.v || 0)) * ease(10, dt); d.h = (d.h || 0) + (h - (d.h || 0)) * ease(10, dt); d.y += d.v * dt; d.s = clamp(d.s + d.h * dt, .3, e.long - .3); } const top = e.y - (e.stand ? 1.6 : 1.95) * k; if (d.y >= top) { d.y = top; if (e.stand && v > 0) { toTop(c, m, d, e); return; } } if (d.y <= e.bottom && v < 0) { m.y = e.bottom; leave(c, m, 'ground', 0, 0, 0); return; } d.y = Math.max(d.y, e.bottom);
    const p = edgeAt(e, d.s, .33 * k, d.y); meet(m, d, p.x, p.y, p.z, yaw, .22); const gone = Math.hypot(d.y - y0, d.s - s0), l = Math.hypot(d.v || 0, d.h || 0) || 1, high = [1.62, 1.62, .36, .36], wide = [.21, -.21, .2, -.2];
    const g = grips(c, (i, ahead) => { const [s, y] = holdNear(e, d.s + wide[i] * left * k + (d.h || 0) / l * ahead * .7, Math.max(e.bottom + .1, Math.min(e.y - .03, d.y + high[i] * k + (d.v || 0) / l * ahead)), i < 2); return { ...edgeAt(e, s, i < 2 ? .05 : .13, y), nx: e.nx, nz: e.nz }; }, gone, dt, .62); limbs(m, g, smooth(d.t / .25)); m.hand = m.hand.map(h => ({ ...h, palm: true })); d.beat = ((d.beat || 0) + (d.y - y0 + Math.abs(d.s - s0)) / 1.05 * 2.04 + 20.4) % 2.04; pose(m, 'climb-wall', d.beat); m.vx = m.vz = 0; },
  run(c, m, d, push, world, dt, t) {
    const e = d.e, k = d.k, end = d.dir > 0 ? e.long - d.s : d.s, time = 1.15, u = d.t / time, yaw = Math.atan2(e.tx * d.dir, e.tz * d.dir), left = Math.sin(yaw) * -e.nz + Math.cos(yaw) * e.nx > 0; // the wall is on his right when its front looks to his left
    d.offer = 'drop'; if (push.jump && d.t > .1) { leave(c, m, 'air', e.tx * d.dir * d.v * .8 + e.nx * 3, 4.2, e.tz * d.dir * d.v * .8 + e.nz * 3); m.yaw = Math.atan2(m.vx, m.vz); m.events.push('jump'); return; }
    if (u >= 1 || end < .2 || push.action && d.t > .2) { leave(c, m, 'air', e.tx * d.dir * d.v + e.nx * .9, u > .5 ? -.6 : .6, e.tz * d.dir * d.v + e.nz * .9); return; }
    d.s += d.dir * d.v * dt; const y = Math.min(e.y - 1.9 * k, d.y0 + d.lift + Math.sin(Math.min(1, u * 1.15) * Math.PI * .62) * .95), p = edgeAt(e, d.s, .47 * k, y), w = smooth(d.t / .2); d.out0 ??= toLine(e, d.x0, d.z0).d; m.x = p.x + e.nx * (d.out0 - .47 * k) * (1 - w); m.z = p.z + e.nz * (d.out0 - .47 * k) * (1 - w); m.y = d.y0 + (y - d.y0) * w; m.yaw = wrap(d.yaw0 + wrap(yaw - d.yaw0) * w); m.vx = e.tx * d.dir * d.v; m.vz = e.tz * d.dir * d.v;
    const lean = w * smooth((1 - u) / .25); m.tilt = { x: 0, z: (left ? -.36 : .36) * lean, high: .95 * k }; // the body leans out, the feet go to the wall
    // real steps: a sole stays where it lands on the wall while the body passes, then swings forward clear of it
    d.gone = (d.gone || 0) + d.v * dt; const on = (ahead, out, up) => edgeAt(e, d.s + d.dir * ahead * k, out * k, m.y + up * k);
    m.foot = [0, 1].map(i => { const p = (d.gone / 2.1 + i * .5) % 1, v = p < .4 ? 0 : (p - .4) / .6, lift = Math.sin(Math.PI * v), rel = p < .4 ? .42 - p * 2.1 : -.42 + .84 * smooth(v), wall = (i === 1) === left; // the foot on the wall's side steps a little higher
      return { ...on(rel, .1 + lift * .12, .2 + (wall ? .18 : 0) + lift * .22), w: lean, sole: { x: e.nx, z: e.nz, w: lean * (1 - lift * .7) } }; });
    m.hand = [null, null]; m.hand[left ? 1 : 0] = { ...on(.12, .02, 1.12), w: lean, rate: 30, palm: true };
    pose(m, 'run', (d.gone / 2.1 * .7) % .7, { half: .12 }); },
  slide(c, m, d, push, world, dt, t) {
    const { a, b } = d.e, lx = b[0] - a[0], ly = b[1] - a[1], lz = b[2] - a[2], flat = Math.hypot(lx, lz), long = Math.hypot(flat, ly), yaw = Math.atan2(lx, lz), side = push.x * Math.cos(yaw) - push.z * Math.sin(yaw); d.g ??= clamp(((d.x0 - a[0]) * lx + (d.z0 - a[2]) * lz) / flat, 0, 1); d.off ??= clamp((d.x0 - a[0]) * Math.cos(yaw) - (d.z0 - a[2]) * Math.sin(yaw), -d.e.w / 2 + .3, d.e.w / 2 - .3);
    d.v = clamp(d.v + (9.8 * -ly / long - .9 - d.v * .14) * dt, 1.5, 9); d.g += d.v * dt * flat / long; d.off = clamp(d.off + side * 1.1 * dt, -d.e.w / 2 + .3, d.e.w / 2 - .3); d.offer = null;
    if (push.jump && d.t > .3) { leave(c, m, 'air', lx / flat * d.v, 3.6, lz / flat * d.v); m.events.push('jump'); return; }
    const x = a[0] + lx * d.g / flat + Math.cos(yaw) * d.off, z = a[2] + lz * d.g / flat - Math.sin(yaw) * d.off, y = a[1] + ly * d.g / flat, over = d.g - flat; if (over > .9) { m.x = x; m.z = z; m.y = b[1]; const v = Math.min(d.v, t.run); leave(c, m, 'ground', lx / flat * v, 0, lz / flat * v); return; }
    meet(m, d, x, over > 0 ? b[1] : y, z, yaw, .25); const slope = Math.atan2(-ly, flat); m.tilt = { x: slope * smooth(d.t / .3) * (1 - smooth((over + .5) / .7)), z: 0, high: 0 }; m.vx = lx / flat * d.v; m.vz = lz / flat * d.v; m.hand = m.foot = null; if (over > -.1) { d.out ??= d.t; pose(m, 'slide-exit', (d.t - d.out) * clamp(d.v / 2.6, .8, 2)); } else if (m.real?.m.sl) pose(m, 'sl', d.t % PATHS.sl.T, { half: .2 }), m.tilt.x = slope * smooth(d.t / .3) * clamp(-over / .95, 0, 1); else pose(m, d.t < .5 ? 'slide-start' : 'slide', d.t < .5 ? d.t : d.t % 1.96); },
  /** A wind-up (the knees give, the arms go back), both feet push off, then one straight line from hands to toes that follows its own flight
   *  into the water, glides on and curves up to the surface. */
  dive(c, m, d, push, world, dt, t) {
    const fx = Math.sin(d.yaw0), fz = Math.cos(d.yaw0), k = d.k; m.hand = m.foot = m.tilt = null;
    if (d.t < d.wind) { const u = smooth(d.t / d.wind); m.x += fx * d.go * dt; m.z += fz * d.go * dt; m.shape = d.go ? null : { crouch: u }; pose(m, 'idle', d.t, { half: .1 }); return; }
    const air = d.t - d.wind, w = world.water(m.x, m.z), hips = .95 * k;
    if (!d.in) d.vy -= t.gravity * .8 * dt; else { d.v += (1.5 - d.v) * ease(1.8, dt); d.vy += (1.8 - d.vy) * ease(2.3, dt); }
    m.x += fx * d.v * dt; m.z += fz * d.v * dt; m.y += d.vy * dt; m.vx = fx * d.v; m.vz = fz * d.v; m.vy = d.vy;
    const g = world.ground(m.x, m.z, m.y), deep = w - (m.y + hips); let along = clamp(Math.PI / 2 - Math.atan2(d.vy, d.v), .2, 2.95);
    if (d.in && d.vy > 0) along += (Math.PI / 2 - along) * smooth((.9 - deep) / .6);
    d.pitch = (d.pitch ?? 0) + (along - (d.pitch ?? 0)) * ease(d.in ? 7 : 12, dt) * (d.in ? 1 : smooth(air / .25));
    m.shape = { crouch: d.go ? 0 : 1 - smooth(air / .22), line: smooth(air / .28), pitch: d.pitch }; pose(m, 'idle', d.t, { half: .1 });
    if (!d.in && w > -Infinity && m.y + hips + 1.2 * k * Math.cos(d.pitch) < w) { d.in = true; m.events.push('splash'); }
    if (d.in) { if (m.y < g + .2) { m.y = g + .2; d.vy = Math.max(d.vy, .6); } if (d.vy > 0 && deep < .3 || air > 4) { m.shape = null; leave(c, m, 'swim', fx * d.v, 0, fz * d.v); } }
    else if (m.y <= g) { m.y = g; m.hit = -d.vy; m.shape = null; leave(c, m, 'ground', 0, 0, 0); m.events.push('land'); } },
  glide(c, m, d, push, world, dt, t) {
    const len = Math.hypot(push.x, push.z); d.v = (d.v ?? Math.max(3, d.speed)) + ((len > .1 ? 7.2 : 5) - (d.v ?? 3)) * ease(1, dt); d.vy = (d.vy ?? m.vy) + (-1.35 - (d.vy ?? m.vy)) * ease(2.4, dt); d.offer = 'drop'; const by = len > .1 ? clamp(wrap(Math.atan2(push.x, push.z) - m.yaw), -1, 1) : 0; d.bank = (d.bank || 0) + (by * .5 - (d.bank || 0)) * ease(3, dt); m.yaw = wrap(m.yaw + d.bank * 2.6 * dt);
    const to = (world.move || ((_, q) => q))({ x: m.x, y: m.y, z: m.z }, { x: Math.sin(m.yaw) * d.v * dt, z: Math.cos(m.yaw) * d.v * dt }); m.x += to.x; m.z += to.z; m.y += d.vy * dt; m.vx = Math.sin(m.yaw) * d.v; m.vz = Math.cos(m.yaw) * d.v; m.vy = d.vy; m.tilt = { x: .12, z: -d.bank, high: 1.9 }; m.hand = m.foot = null; if (m.real) { const s = Math.sin(m.yaw), c = Math.cos(m.yaw), w = smooth(d.t / .25); m.hand = [.21, -.21].map(x => ({ x: m.x + c * x - s * .03, y: m.y + 1.96, z: m.z - s * x - c * .03, w, rate: 40 })); m.tilt.x = .3 * smooth(d.t / .5); pose(m, 'ledge-hang', d.t % 1.83, { half: .16 }); } else pose(m, 'glide', d.t % .75, { half: .16 }); m.wing = true;
    const g = world.ground(m.x, m.z, m.y), w = world.water ? world.water(m.x, m.z) : -Infinity; if (m.y <= Math.max(g, w > g + 1.2 ? w - .6 : g) + .02) { m.wing = false; if (w > g + 1.2) { leave(c, m, 'swim', m.vx * .4, 0, m.vz * .4); m.events.push('splash'); } else { m.y = g; m.hit = 2.5; const v = Math.min(d.v, t.run); leave(c, m, 'ground', Math.sin(m.yaw) * v, 0, Math.cos(m.yaw) * v); m.events.push('land'); } } else if (push.action && d.t > .25) { m.wing = false; leave(c, m, 'air', m.vx, d.vy, m.vz); } },
};
// --- TRIAL: over and up as real people do it ---
/** The climber's beat goes with the hand and the foot that are on their way. */
/** A wall that is met at a run is gone up in one go: a foot on it, both hands on the edge, over. */
const runsUp = (o, m) => { if (o.act !== 'pull' && o.act !== 'grab') return false; const h = o.thing.y - m.y; return o.thing.stand && m.mode !== 'air' && m.mode !== 'swim' && h > 1.3 && h < 2.85 && m.speed > 1.2; };
/** The hands where the recording has them along the edge, and on the edge in height and depth. */
function onEdge(e, s, k, n, u, w, flip) { const R = PATHS[n], l = leftOf(e) * k; let x = [curve(R.HL, u), curve(R.HR, u)], y = [curve(R.HY, u), curve(R.RY, u)]; if (flip) { x = [-x[1], -x[0]]; y = [y[1], y[0]]; } return [0, 1].map(i => ({ ...edgeAt(e, s + x[i] * l, .05, e.y - .02 + clamp(y[i], 0, .16) * k), w: Array.isArray(w) ? w[i] : w, rate: 40 })); }
const at30 = (n, f) => f / (PATHS[n].n - 1), win = (f, a, b) => smooth((f - a) / (b - a));
function realPull(c, m, d, push, dt) {
  const e = d.e, k = d.k, n = d.hung || d.down ? 'hc' : 'wc', R = PATHS[n], go = Math.hypot(push.x, push.z) > .1, last = R.n - 1;
  if (d.n !== n || d.v0 === undefined) { d.n = n; d.v0 = 0; d.mx = undefined; if (d.down) d.v = 1; else if (n === 'hc') { const p = clamp(1 - (e.y - m.y) / (HANG * k), 0, .9); let i = 0; while (p > .02 && R.Py[i] < p) i++; d.v = i / last; } else d.v = at30('wc', d.air ? 9 : m.speed > 2 ? 0 : 3); d.p0 = [curve(R.Py, d.v), curve(R.Pz, d.v)]; }
  d.v += (d.down ? -1 : 1) * dt * (n === 'wc' ? 1.3 : 1.25) * (push.hold || go ? 1.1 : 1) / R.T; const f = d.v * last, hung = e.y - HANG * k; m.tilt = null;
  if (d.down && d.v <= 0) { d.act = 'hang'; d.t = 9; d.off = 0; d.down = false; d.v0 = undefined; m.vx = m.vz = 0; return; }
  const from = (P, i) => (curve(P, d.v) - d.p0[i]) / (1 - d.p0[i] || 1); let p;
  if (n === 'hc') { p = edgeAt(e, d.s, OFF * k + (R.out1 - OFF) * k * curve(R.Pz, d.v), hung + (e.y - hung) * curve(R.Py, d.v)); meet(m, d, p.x, p.y, p.z, facing(e), d.down ? .35 : .2); }
  else { p = edgeAt(e, d.s, d.d0 + (R.out1 * k - d.d0) * from(R.Pz, 1), d.y0 + (e.y - d.y0) * from(R.Py, 0)); m.x = p.x; m.y = p.y; m.z = p.z; m.yaw = wrap(d.yaw0 + wrap(facing(e) - d.yaw0) * smooth(d.t / .2)); }
  m.hand = onEdge(e, d.s, k, n, d.v, n === 'hc' ? (d.down ? 1 : smooth(d.t / .1)) * (1 - win(f, 17, 22)) : win(f, d.air ? 6 : 7, 10) * (1 - win(f, 23, 28))); m.foot = null; m.vx = m.vz = 0; pose(m, n, clamp(d.v, 0, 1) * R.T, { half: .09 });
  if (!d.down && (d.v >= 1 || go && f > last - 9)) { const v = go ? 1.3 : 0; m.y = e.y; leave(c, m, 'ground', -e.nx * v, 0, -e.nz * v); c.cool = .1; }
}
function realGrab(c, m, d) {
  const e = d.e, k = d.k, R = PATHS.gr, a = d.air ? 5 : 0, f = a + d.t * 30 * 1.25, u = at30('gr', f), Q = P => { const p = curve(P, at30('gr', a)); return (curve(P, u) - p) / (1 - p); }, w = smooth(d.t / .25);
  if (f >= 21) { d.act = 'hang'; d.t = 0; d.sh = null; m.events.push('hold'); return; }
  const p = edgeAt(e, d.s0 + (d.s - d.s0) * w, d.d0 + (OFF * k - d.d0) * Q(R.Pz), d.y0 + (e.y - HANG * k - d.y0) * Q(R.Py)); m.x = p.x; m.y = p.y; m.z = p.z; m.yaw = wrap(d.yaw0 + wrap(facing(e) - d.yaw0) * w); m.hand = onEdge(e, d.s, k, 'gr', u, win(f, 7, 12)); m.foot = null; pose(m, 'gr', u * R.T, { half: .07 });
}
/** Hanging with the feet on the wall. Sideways goes whole reaches of the hands, there or back again. */
function realHang(c, m, d, world, dt, along) {
  const e = d.e, k = d.k, left = leftOf(e), R = PATHS.sh, end = .32, dir = Math.abs(along) > .35 ? Math.sign(along) : 0, room = q => q > 0 ? e.long - end - d.s : d.s - end; m.tilt = null; m.vx = m.vz = 0; c.grips = null;
  if (!d.sh && dir) { const r = room(dir); if (r > .12) d.sh = { dir, u: 0, s: d.s, way: Math.min(r, R.way * k) }; else { const turn = corner(world, e, dir, k); if (turn && d.t > .3) { d.x0 = m.x; d.y0 = m.y; d.z0 = m.z; d.yaw0 = m.yaw; d.e = turn.e; d.s = turn.s; d.mx = undefined; d.t = 0; d.round = .5; return; } } }
  const h = d.sh; let n = 'hi', u = d.t / PATHS.hi.T % 1, flip = false;
  if (h) { const on = dir === h.dir ? 1 : dir ? -1 : h.u < .3 ? -1 : 1; h.u += on * dt * 1.4 / R.T; d.s = h.s + h.dir * h.way * clamp(h.u, 0, 1); flip = h.dir * left > 0; n = 'sh'; u = clamp(h.u, 0, 1); if (h.u >= 1) { const r = room(dir), over = h.u - 1; d.sh = dir === h.dir && r > .12 ? { dir, u: over, s: d.s, way: Math.min(r, R.way * k) } : null; } else if (h.u <= 0) d.sh = null; }
  const p = edgeAt(d.e, d.s, OFF * k, d.e.y - HANG * k); if (d.round) { meet(m, d, p.x, p.y, p.z, facing(d.e), d.round); if (d.t > d.round) d.round = 0; } else if (d.t < .3 && d.t > 0 && Math.hypot(m.x - p.x, m.y - p.y, m.z - p.z) > .02) { const w = ease(18, dt); m.x += (p.x - m.x) * w; m.y += (p.y - m.y) * w; m.z += (p.z - m.z) * w; m.yaw = facing(e); } else { m.x = p.x; m.y = p.y; m.z = p.z; m.yaw = facing(d.e); }
  m.hand = onEdge(d.e, d.s, k, n, u, d.round ? smooth((d.t - d.round * .5) / .2) : 1, flip); m.foot = null; pose(m, n, u * PATHS[n].T, { mirror: flip, half: .1 });
}
/** Off one hold and onto the next: straight up, or sideways. */
function realReach(c, m, d) {
  const e = d.e, k = d.k, p = edgeAt(e, d.s, OFF * k, e.y - HANG * k), side = (p.x - d.x0) * e.tx + (p.z - d.z0) * e.tz, n = Math.abs(side) > Math.abs(p.y - d.y0) ? 'hr' : 'hu', R = PATHS[n], up = n === 'hu', flip = !up && side * leftOf(e) > 0, a = up ? 2 : 0, b = up ? 36 : 31, f = a + d.t * 30 * (up ? 1.35 : 1.2), u = at30(n, f), w = curve(up ? R.Py : R.Px, u);
  if (f >= b) { d.act = 'hang'; d.t = 0; d.sh = null; m.events.push('hold'); return; }
  m.x = d.x0 + (p.x - d.x0) * w; m.y = d.y0 + (p.y - d.y0) * w; m.z = d.z0 + (p.z - d.z0) * w; m.yaw = wrap(d.yaw0 + wrap(facing(e) - d.yaw0) * w); m.tilt = null; const old = f < (up ? 13 : 9), [q, r] = up ? [9, 13] : [4, 9], [s, t] = up ? [19, 23] : [17, 22];
  m.hand = old && d.held ? d.held.map(h => ({ ...h, w: 1 - win(f, q, r), rate: 60 })) : onEdge(e, d.s, k, 'hi', 0, win(f, s, t)); m.foot = null; pose(m, n, u * R.T, { mirror: flip, half: .07 });
}
const OVER = { vt: 1.12, vh: 1.5 }, UPON = .7; // where the middle of the wall, or its edge, was in the recordings (m); a set with other recordings says so itself (over, edge in real.json)
/** When each hand comes onto the wall and leaves it: the numbers of the recordings, or of the set itself (hands, in its own frames). */
const HOLD = { vt: [[6847, 6852, 6872, 6876], [6833, 6837, 6849, 6853]], up: [[5894, 5898, 5918, 5923], [5896, 5900, 5904, 5908]] };
const over = n => PATHS[n].over ?? OVER[n], upon = () => PATHS.up.edge ?? UPON, frame = (R, u) => R.f ? curve(R.f, u) : clamp(u, 0, 1) * (R.Z.length - 1);
const lean2 = (n, u, at, wide) => { const R = PATHS[n], f = frame(R, u); return (R.hands || HOLD[n]).map((h, i) => h && { ...at((R.apart ?? wide) * (i ? -1 : 1)), w: win(f, h[0], h[1]) * (1 - win(f, h[2], h[3])), rate: 40 }); };
const overName = (speed, h) => speed > 4.8 && h < 1.02 ? 'vh' : 'vt';
function realNear(o, m) { const e = o.thing, S = m.real.s, n = overName(m.speed, e.y - m.y); return o.act === 'hop' ? (upon() - PATHS.up.Z[0] * S) + .04 : (over(n) - PATHS[n].Z[0] * S) - e.thick / 2 + .04; }
function realOver(c, m, d, push, world, dt, t) {
  const e = d.e, S = m.real.s * d.k, n = d.name ??= overName(d.speed, e.y - m.y), R = PATHS[n], low = n === 'vh', rate = low ? clamp(d.speed / 4.4, .9, 1.45) : clamp(d.speed / 2.1, 1.2, 1.7), u = d.t * rate / R.T, z = curve(R.Z, u) * S, half = e.thick / 2, out = over(n) * d.k - z - half;
  if (d.mx === undefined) { d.y0 = m.y; const p = edgeAt(e, d.s, over(n) * d.k - R.Z.at(-1) * S - half, 0); d.y1 = world.ground(p.x, p.z, e.y - .3); if (d.y1 < e.y - 1.7) d.y1 = null; } d.s = clamp(d.s + d.side * .7 * dt, .2, e.long - .2);
  const y1 = d.y1 ?? e.y - .5, h = e.y - d.y0, y = low ? d.y0 + (y1 - d.y0) * smooth((u - .45) / .5) + Math.max(0, h - .7 * d.k) * 4 * u * (1 - u) : u < .5 ? d.y0 + h * curve(R.Y, u) : y1 + (e.y - y1) * curve(R.Y, u), p = edgeAt(e, d.s, out, y);
  const v = low ? d.speed : Math.max(2.4, d.speed * .85); meet(m, d, p.x, p.y, p.z, facing(e), .16); m.vx = -e.nx * v; m.vz = -e.nz * v;
  if (low) m.hand = null; else { const l = leftOf(e); m.hand = lean2('vt', u, g => edgeAt(e, d.s + g * l * d.k, -half, e.y + .05), .2); } m.foot = null; pose(m, n, Math.min(u, 1) * R.T, { half: .1 });
  if (u >= 1 || d.y1 === null && u > .72) { const go = Math.hypot(push.x, push.z) > .1; if (d.y1 !== null) m.y = d.y1; leave(c, m, d.y1 === null ? 'air' : 'ground', -e.nx * (go ? v : 1.2), 0, -e.nz * (go ? v : 1.2)); m.events.push('over'); }
}
function realUp(c, m, d, push, t) {
  const e = d.e, S = m.real.s * d.k, R = PATHS.up, rate = clamp(d.speed / 1.6, 1.25, 1.75), u = d.t * rate / R.T, go = Math.hypot(push.x, push.z) > .1; if (d.mx === undefined) d.y0 = m.y;
  const f = frame(R, u), p = edgeAt(e, d.s, upon() * d.k - curve(R.Z, u) * S, d.y0 + (e.y - d.y0) * curve(R.Y, u)); meet(m, d, p.x, p.y, p.z, facing(e), .16); m.vx = -e.nx * 1.4; m.vz = -e.nz * 1.4;
  const l = leftOf(e); m.hand = lean2('up', u, g => edgeAt(e, d.s + g * l * d.k, -.1, e.y + .05), .22); m.foot = null; pose(m, 'up', Math.min(u, 1) * R.T, { half: .1 });
  if (u >= 1 || go && f > (R.done ?? 5927)) { const v = go ? 1.5 : 0; m.y = e.y; leave(c, m, 'ground', -e.nx * v, 0, -e.nz * v); }
}
const hopTo = (m, d, e, u, h) => { const out = HOP.edge * d.k - curve(HOP.z, u) * d.k, p = edgeAt(e, d.s, out, d.y0 + h * curve(HOP.y, u)); if (d.mx === undefined) d.y0 = m.y; meet(m, d, p.x, p.y, p.z, facing(e), .16); m.vx = -e.nx * 2.4; m.vz = -e.nz * 2.4; };
const hopHands = (m, d, e, u) => { const w = smooth((u - .14) / .12) * (1 - smooth((u - .55) / .12)), l = leftOf(e); m.hand = [{ ...edgeAt(e, d.s + .3 * l * d.k, -.08, e.y + .05), w, rate: 60 }, null]; m.foot = null; };
const limbs = (m, g, w) => { const f = i => ({ x: g[i].x, y: g[i].y, z: g[i].z, w, rate: 40 }); m.hand = [f(0), f(1)]; m.foot = [f(2), f(3)]; };
/** Up or down: pushing towards the wall climbs, pushing away comes down, whichever way the camera looks. */
const climbing = (push, yaw, nx, nz) => { const v = push.up ?? -(push.x * nx + push.z * nz); return Math.abs(v) > .3 ? clamp(v, -1, 1) : 0; };
function toTop(c, m, d, e) { const edge = e.ax !== undefined ? e : { ...e, ax: e.x, az: e.z, tx: 1, tz: 0, long: 0 }; if (e.ax === undefined) { edge.tx = Math.cos(facing(e)); edge.tz = -Math.sin(facing(e)); } c.doing = { act: 'pull', hung: true, e: edge, s: d.s ?? 0, k: d.k, t: 0, x0: m.x, y0: m.y, z0: m.z, yaw0: m.yaw, from: back(PULL.y, clamp(1 - (e.y - m.y) / (PULL.high * d.k), 0, .9)), speed: 0 }; c.grips = null; m.events.push('up'); }
function reachFor(c, m, d, to) { const far = Math.hypot(to.e.ax + to.e.tx * to.s - m.x, to.e.y - HANG * d.k - m.y, to.e.az + to.e.tz * to.s - m.z); d.held = m.hand; Object.assign(d, { sh: null, act: 'reach', e: to.e, s: to.s, t: 0, time: clamp(.42 + far * .12, .45, .75), x0: m.x, y0: m.y, z0: m.z, yaw0: m.yaw, arc: .12, swing: 0, offer: null }); c.grips = null; m.events.push('jump'); }
const edges = world => (world.climb || []).filter(e => e.kind === 'edge');
/** The next hold straight above. */
function up(world, e, s, k) { const p = edgeAt(e, s, 0, e.y); let best = null; for (const o of edges(world)) { if (o === e) continue; const l = toLine(o, p.x, p.z), h = o.y - e.y; if (h > .4 && h < 1.55 * k && Math.abs(l.d) < .45 && l.s > .2 && l.s < o.long - .2 && o.nx * e.nx + o.nz * e.nz > .7 && (!best || h < best.h)) best = { e: o, s: l.s, h }; } return best; }
/** One to the side, over a gap, a little higher or lower. */
function aside(world, e, s, dir, k) { const p = edgeAt(e, dir > 0 ? e.long : 0, 0, e.y); if ((dir > 0 ? e.long - s : s) > .6) return null; let best = null; for (const o of edges(world)) { if (o === e || o.nx * e.nx + o.nz * e.nz < .7) continue; const l = toLine(o, p.x, p.z), same = o.tx * e.tx + o.tz * e.tz > 0 ? dir : -dir, gap = same > 0 ? -l.s : l.s - o.long; if (gap > -.1 && gap < 1.9 * k && Math.abs(l.d) < .5 && Math.abs(o.y - e.y) < .8 && (!best || gap < best.gap)) best = { e: o, s: same > 0 ? .3 : o.long - .3, gap }; } return best; }
/** Round the corner of a block, hand over hand. */
function corner(world, e, dir) { const p = edgeAt(e, dir > 0 ? e.long : 0, 0, e.y); for (const o of edges(world)) { if (o === e || Math.abs(o.y - e.y) > .05 || o.long < .7) continue; for (const [s, x, z] of [[.3, o.ax, o.az], [o.long - .3, o.ax + o.tx * o.long, o.az + o.tz * o.long]]) if (Math.hypot(x - p.x, z - p.z) < .08) return { e: o, s }; } return null; }
