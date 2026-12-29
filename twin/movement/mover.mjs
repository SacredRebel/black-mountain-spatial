// Where the body is and where it goes. Plain numbers; no three.js, no physics engine, no clip. A world hands in only
//   ground(x, z, fromY)  the floor a person at height fromY stands on there (-Infinity: none)
//   move(from, delta)    how far a body really gets from {x,y,z} by {x,z}: walls, edges; returns {x,z}. Leave out where nothing is in the way.
//   step                 a higher step up than the table's, or Infinity where move() itself knows every ledge. Leave out otherwise.
//   water(x, z)          the height of open water there, or -Infinity. Leave out where there is none.
// and gets the same walk, run, sprint, jump, stop and turn as every other world.
import { TABLE, wayToStop } from './table.mjs';
import { clamp, ease, smooth, wrap } from './maths.mjs';

export const createMover = (x = 0, y = 0, z = 0, yaw = 0) => ({
  x, y, z, yaw, vx: 0, vy: 0, vz: 0, speed: 0, /** speed asked for; 0 stands */ want: 0, /** where the keys point */ aim: yaw,
  mode: 'ground', // ground, air, swim, or held by a climb (climb.mjs)
  turn: null,     // a turn on the spot: {from, by, t, time}
  brake: 0, late: 0, early: 0, jumps: 0, dash: 0, dashCool: 0, crouch: false, slope: 0, fell: 0, steps: 0, events: [],
});
/** Put somewhere else: whatever was held or worn there is let go. */
export const place = (m, x, y, z, yaw = m.yaw) => { Object.assign(m, createMover(x, y, z, yaw), { hand: null, foot: null, pose: null, tilt: null, wing: false }); return m; };

const free = (_, d) => d;
/**
 * One frame. push: {x, z} the way asked for in the world, length 0…1; run, sprint, crouch held; jump, dash pressed this frame.
 * pace: an exact speed instead (someone who is led). look: a yaw to turn to on the spot while nothing is asked for (somebody talks). face: a yaw to keep looking at (first person, talking): the body then goes sideways and backwards instead of turning.
 * Long frames are walked in short steps, so a slow computer covers the same ground.
 */
export function stepMover(m, push, world, dt, t = m.table || TABLE) {
  m.events = []; m.facing = push.face !== undefined; if (!(dt > 0)) return m; dt = Math.min(dt, .5); const n = Math.max(1, Math.ceil(dt / (1 / 60) - .01));
  let once = push; for (let i = 0; i < n; i++) { stepOnce(m, once, world, dt / n, t); if (push.jump || push.dash) once = { ...push, jump: false, dash: false }; }
  return m;
}
function stepOnce(m, push, world, dt, t) {
  const ground = world.ground, go = world.move || free, len = Math.min(1, Math.hypot(push.x, push.z)), moving = len > .05 && m.mode !== 'held';
  if (m.mode === 'held') { m.speed = Math.hypot(m.vx, m.vz); return; }
  const top = m.mode === 'swim' ? (push.sprint || push.run ? t.swimFast : t.swim) : push.crouch ? t.crouch : push.sprint ? t.sprint : push.run ? t.run : t.walk;
  m.crouch = !!push.crouch && m.mode === 'ground'; m.dashCool = Math.max(0, m.dashCool - dt); m.dash = Math.max(0, m.dash - dt);
  // the soft half of a stick walks slower than a walk, never below a stroll
  m.want = !moving ? 0 : push.pace ? push.pace : Math.max(Math.min(.8, top), top * (push.run || push.sprint ? 1 : Math.min(1, len / .7)));
  const depth = world.water ? world.water(m.x, m.z) - ground(m.x, m.z, m.y) : 0; if (m.mode === 'ground' && depth > t.wet) m.want = Math.min(m.want, t.walk) * (depth > t.wade ? .55 : 1);
  if (moving) m.aim = Math.atan2(push.x, push.z);
  const ahead = push.face === undefined ? m.aim : m.aim, off = wrap(ahead - m.yaw), speed = Math.hypot(m.vx, m.vz);

  // --- facing ---
  if (push.face !== undefined) { m.turn = null; m.yaw += wrap(push.face - m.yaw) * ease(14, dt); }
  else if (m.turn) { // on the spot: feet first, then away
    if (moving && Math.abs(wrap(m.aim - m.turn.to)) > .5 && m.turn.t < m.turn.time * .8) startTurn(m, t);
    const u = m.turn; u.t = Math.min(u.time, u.t + dt); m.yaw = u.from + u.by * turning(u.t / u.time); if (u.t >= u.time) { m.yaw = u.to; m.turn = null; }
  } else if (moving && m.mode === 'ground' && speed < 1 && Math.abs(off) > .95) startTurn(m, t);
  else if (!moving && push.look !== undefined && m.mode === 'ground' && speed < .1 && Math.abs(wrap(push.look - m.yaw)) > .45) { m.aim = push.look; startTurn(m, t); }
  else if (moving) { if (m.real && m.mode === 'ground' && speed > 1) { // eased into and out of the turn, as tight as a foot can hold
    const most = Math.min(7, t.grip / speed), goal = clamp(off * 7, -most, most); m.spin = (m.spin || 0) + (goal - (m.spin || 0)) * ease(14, dt); const by = Math.abs(m.spin * dt) > Math.abs(off) ? off : m.spin * dt; m.yaw += by; } else { m.spin = 0; const rate = m.mode === 'air' ? 3 : t.steer + (t.steerFast - t.steer) * clamp((speed - t.run) / (t.sprint - t.run), 0, 1); m.yaw += clamp(off * ease(16, dt), -rate * dt, rate * dt); } }
  m.yaw = wrap(m.yaw);

  // --- speed over the ground ---
  let wx = 0, wz = 0;
  if (moving) { const k = m.want * (m.turn ? smooth((m.turn.t / m.turn.time - .45) / .5) : push.face === undefined && m.mode === 'ground' && Math.abs(off) > (m.real ? 2.3 : 1.9) && speed > 1 ? 0 : 1) / len; wx = push.x * k; wz = push.z * k; if (m.real && m.mode === 'ground' && push.face === undefined && !m.turn && k) { const v = m.want * (1 - .38 * clamp(Math.abs(off) / 1.57, 0, 1)); wx = Math.sin(m.yaw) * v; wz = Math.cos(m.yaw) * v; if (speed > .3) { m.vx = Math.sin(m.yaw) * speed; m.vz = Math.cos(m.yaw) * speed; } } }
  if (m.mode === 'air') { const s = ease(moving ? 2.6 : .5, dt); if (moving) { const k = Math.max(speed, m.want * .8) / (m.want || 1); m.vx += (wx * k - m.vx) * s; m.vz += (wz * k - m.vz) * s; } }
  else if (m.dash > 0) { m.vx = Math.sin(m.yaw) * t.dash; m.vz = Math.cos(m.yaw) * t.dash; }
  else if (!moving || (wx === 0 && wz === 0 && speed > .05)) { // the keys are let go: the last steps, not a wall
    if (!m.brake) m.brake = moving ? 9 : speed / Math.max(.05, wayToStop(speed, t)); const k = Math.exp(-m.brake * dt), less = Math.max(0, speed * k - (m.mode === 'swim' ? .2 : .55) * dt) / (speed || 1); m.vx *= less; m.vz *= less;
  } else {
    m.brake = 0; const s = ease(m.mode === 'swim' ? 3 : t.gather, dt), start = t.start[0] + t.start[1] * m.want; let dx = (wx - m.vx) * s, dz = (wz - m.vz) * s; const d = Math.hypot(dx, dz), most = (Math.hypot(wx, wz) < speed ? start * 1.5 : start) * dt; if (d > most) { dx *= most / d; dz *= most / d; } m.vx += dx; m.vz += dz;
  }
  if (m.mode === 'ground' && depth > t.wet) { const v = Math.hypot(m.vx, m.vz); if (v > t.walk) { const k = (t.walk + (v - t.walk) * Math.exp(-7 * dt)) / v; m.vx *= k; m.vz *= k; } } // knee-deep water stops a run at once
  if (!moving) { /* brake keeps its rate until the body stands */ if (speed < .02) { m.vx = m.vz = 0; } } else if (wx || wz) m.brake = 0;

  // --- jumping ---
  m.late = m.mode === 'air' ? m.late - dt : t.late; m.early = push.jump ? t.early : Math.max(0, m.early - dt);
  if (m.early > 0 && !push.crouch && m.mode !== 'swim') {
    if (m.jumps === 0 && (m.mode === 'ground' || m.late > 0)) { m.vy = Math.sqrt(2 * t.gravity * t.jump); m.mode = 'air'; m.jumps = 1; m.early = m.late = 0; m.turn = null; m.events.push('jump'); }
    else if (world.doubleJump && push.jump && m.mode === 'air' && m.jumps === 1) { m.vy = Math.sqrt(2 * t.gravity * t.doubleJump); m.jumps = 2; m.early = 0; m.events.push('double'); }
  }
  if (push.dash && world.dash && !m.dashCool && m.mode !== 'swim') { m.dash = t.dashTime; m.dashCool = t.dashCool; m.events.push('dash'); }

  // --- going there ---
  const now = ground(m.x, m.z, m.y); let dx = m.vx * dt, dz = m.vz * dt;
  if (dx || dz) {
    let to = go({ x: m.x, y: m.y, z: m.z }, { x: dx, z: dz }), nx = m.x + to.x, nz = m.z + to.z;
    if (m.mode !== 'swim') { // too high to step onto: slide along it
      const high = (x, z) => { const g = ground(x, z, m.y); return g - m.y > (world.step ?? t.step) || g === -Infinity && world.edge !== false && m.mode === 'ground'; };
      if (high(nx, nz)) { if (!high(nx, m.z)) nz = m.z; else if (!high(m.x, nz)) nx = m.x; else { nx = m.x; nz = m.z; } }
    }
    const gx = nx - m.x, gz = nz - m.z, asked = Math.hypot(dx, dz), got = Math.hypot(gx, gz);
    if (got < asked * .98 && m.mode !== 'air' || got < asked * .5) { const k = 1 / dt; m.vx += (gx * k - m.vx) * .5; m.vz += (gz * k - m.vz) * .5; if (got < asked * .2) { m.vx = gx * k; m.vz = gz * k; } } // a wall takes the speed that ran into it
    m.x = nx; m.z = nz;
  }
  const h = ground(m.x, m.z, m.y); m.slope = (dx || dz) && now > -Infinity && h > -Infinity ? (h - now) / Math.max(1e-4, Math.hypot(dx, dz)) : 0;
  const top2 = world.water ? world.water(m.x, m.z) : -Infinity;
  if (m.mode === 'swim') { const rest = top2 - t.float; if (h > rest - .02) { m.mode = 'ground'; m.y = h; m.vy = 0; m.events.push('wade'); } else { m.vy += ((rest - m.y) * 9 - m.vy * 5) * dt; m.y = Math.max(h, m.y + m.vy * dt); } }
  else if (m.mode === 'ground') {
    if (h === -Infinity) { /* the world has no floor here: stay as high as we are */ }
    else if (h < m.y - t.step) { m.mode = 'air'; m.vy = 0; m.jumps = 0; m.fell = 0; m.events.push('fall'); }
    else m.y = h;
    if (top2 - h > t.float && m.y < top2 - t.float + .05) { m.mode = 'swim'; m.turn = null; m.events.push('swim'); }
  }
  if (m.mode === 'air' && m.dash <= 0) {
    m.y += m.vy * dt - t.gravity * dt * dt / 2; m.vy -= t.gravity * dt; m.fell = Math.min(m.fell, m.vy);
    if (top2 > -Infinity && m.y < top2 - t.float && top2 - h > t.float) { m.mode = 'swim'; m.vy *= .4; m.jumps = 0; m.events.push('splash'); }
    else if (m.y <= h && m.vy <= 0) { m.hit = -m.vy; m.y = h; m.vy = 0; m.mode = 'ground'; m.jumps = 0; m.fell = 0; m.events.push('land'); }
    else if (m.y < h) m.y = h; // the hill comes up faster than the jump
  }
  m.speed = Math.hypot(m.vx, m.vz);
}
/** Share of a turn done: it begins at once and settles softly. */
const turning = u => { const s = smooth(u), q = 1 - (1 - u) * (1 - u); return s * .6 + q * .4; };
function startTurn(m, t) { const by = wrap(m.aim - m.yaw), time = t.turn[0] + t.turn[1] * Math.abs(by) / Math.PI; m.turn = { from: m.yaw, by, to: wrap(m.yaw + by), t: 0, time }; m.events.push('turn'); }
