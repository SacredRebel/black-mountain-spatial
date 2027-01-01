// For everyone who is not at the keys: other players, whose place arrives a few times a second, and villagers on their own way.
import { clamp, ease, wrap } from './maths.mjs';

/** Somebody else says every frame where this body is: read from that how it moves. now: {x, y, z, yaw, air?, swim?, crouch?}. */
export function carried(m, now, dt) {
  if (!(dt > 0)) return m; const dx = now.x - m.x, dz = now.z - m.z, far = Math.hypot(dx, dz), jump = far > Math.max(1.5, 14 * dt); m.events = [];
  if (jump || m.first === undefined) { m.vx = m.vz = m.speed = 0; m.want = 0; m.first = false; if (jump) m.events.push('place'); }
  else { const e = ease(22, dt); m.vx += (dx / dt - m.vx) * e; m.vz += (dz / dt - m.vz) * e; if (far < 1e-5) { m.vx *= .6; m.vz *= .6; } const was = m.speed; m.speed = Math.hypot(m.vx, m.vz); if (m.speed < .03) m.vx = m.vz = m.speed = 0; m.want = m.speed > .16 && m.speed > was * .8 ? m.speed : m.speed < .1 || m.speed < was * .8 ? 0 : m.want; }
  const was = m.mode; m.vy = (now.y - m.y) / dt; m.mode = now.swim ? 'swim' : now.air ? 'air' : 'ground'; if (was === 'air' && m.mode === 'ground') { m.hit = clamp(-(m.fall || 0), 0, 9); m.fall = 0; m.events.push('land'); } if (m.mode === 'air') m.fall = Math.min(m.fall || 0, m.vy);
  m.x = now.x; m.y = now.y; m.z = now.z; m.yaw = now.yaw; m.crouch = !!now.crouch; const aside = m.speed > .3 && Math.abs(wrap(Math.atan2(m.vx, m.vz) - m.yaw)) > .9; m.askew = aside ? (m.askew || 0) + dt : 0; m.facing = m.askew > .25; m.turn = null; return m;
}
/** What to press to reach a place: a push for stepMover that walks there, runs when it is behind, and slows down before it arrives. near: how close is there. */
export function towards(m, to, { near = .12, run = 2.2, sprint = 7, pace = 0 } = {}) {
  const dx = to.x - m.x, dz = to.z - m.z, d = Math.hypot(dx, dz); if (d < near || m.want === 0 && d < near * 2) return { x: 0, z: 0 };
  const stop = m.speed * m.speed * .06 + .1, k = d < stop && !(pace > .5) ? .5 : 1; return { x: dx / d * k, z: dz / d * k, run: d > run || pace > 2.4, sprint: d > sprint || pace > 5.2 };
}
/**
 * A body in another place, shown from messages: to {x, y, z, yaw, speed?}. It walks after them with real steps; where it has fallen far behind it is set down there.
 * world as for stepMover; stepMover is handed in so that this file stays small to read.
 */
export function chase(m, to, world, dt, step) {
  const d = Math.hypot(to.x - m.x, to.z - m.z); if (d > 12 || Math.abs((to.y ?? m.y) - m.y) > 3) { m.x = to.x; m.z = to.z; m.y = to.y ?? m.y; m.yaw = to.yaw ?? m.yaw; m.vx = m.vz = m.vy = m.speed = m.want = 0; m.turn = null; m.mode = 'ground'; m.events = ['place']; return m; }
  const push = towards(m, to, { pace: to.speed ?? 0 }); if (to.jump) push.jump = true; step(m, push, world, dt);
  if (!m.want && m.speed < .3 && to.yaw !== undefined && !m.turn) { const off = wrap(to.yaw - m.yaw); if (Math.abs(off) > .05) m.yaw = wrap(m.yaw + clamp(off * ease(5, dt), -2.6 * dt, 2.6 * dt)); }
  return m;
}
