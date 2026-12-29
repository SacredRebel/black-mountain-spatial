// One camera for every place seen over the shoulder: it follows softly, comes closer when something is behind it, and is never
// inside a wall or under the ground. Looking round stays the player's: yaw and pitch come from the drag, the stick or the mouse.
import { clamp, ease, wrap } from './maths.mjs';

/** What the camera does with the body: near and calm at a walk, low, far and wide at a sprint; tips into bends and off walls; drops with a landing. Off for whoever asked for less motion. */
export const FEEL = { on: true, walk: [.95, -.25, 56], sprint: [1.07, -.52, 68], held: [1.18, -.1, 60], bend: .035, wall: .16, dip: .035, still: !!globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches };

export const VIEW = { back: 3.4, side: .38, high: 1.62, near: .45, ground: .28, pitch: .1, low: -1.1, top: .75, wide: 60, rush: 6 };
export const createCamera = (yaw = 0, pitch = VIEW.pitch) => ({ yaw, pitch, arm: VIEW.back, y: null, lead: [0, 0], eye: [0, 0, 0], aim: [0, 0, 0], fov: VIEW.wide, looked: 0, swing: 0, side: 0, pace: 0, grip: 0, roll: 0, was: null, dip: 0, dipV: 0 });
/** Climbing or running along a wall the camera goes round to the side that is open; tried in this order, radians. */
const SIDES = [0, .6, -.6, 1.2, -1.2, 1.9, -1.9];
/** The player looks: angles in radians. */
export function look(c, yaw, pitch) { c.yaw = wrap(c.yaw + yaw); c.pitch = clamp(c.pitch + pitch, VIEW.low, VIEW.top); c.looked = 1.6; }
/**
 * m: the mover. world.clear(from [x,y,z], to [x,y,z]) → how much of the way is free, 0…1 (leave out where nothing stands); world.ground as for the mover.
 * back, side, high: another distance here; first: 0…1 through the eyes. Yaw 0 looks along -z. Writes c.eye, c.aim and c.fov.
 */
export function stepCamera(c, m, world, dt, { back = VIEW.back, side = VIEW.side, high = VIEW.high, first = 0, behind = false } = {}) {
  let fov = VIEW.wide + (m.speed > 5 ? VIEW.rush : 0), lag = .06; c.roll = FEEL.on ? c.roll : 0;
  if (FEEL.on && first < .5 && back > .5) {
    const hold = m.mode === 'held', go = hold ? c.pace : clamp((m.speed - 1.7) / 5.1, 0, 1), W = FEEL.walk, S = FEEL.sprint, H = FEEL.held, mix = (i) => { const a = W[i] + (S[i] - W[i]) * c.pace; return a + (H[i] - a) * c.grip; };
    c.pace += (go - c.pace) * ease(go > c.pace ? 2.6 : 1.7, dt); c.grip += ((hold ? 1 : 0) - c.grip) * ease(3, dt); back *= mix(0); high += mix(1); if (!FEEL.still) fov = mix(2); lag = .06 - .07 * c.pace;
    const way = Math.atan2(m.vx, m.vz), turn = c.was === null || m.speed < 1 ? 0 : wrap(way - c.was) / Math.max(dt, .004); c.was = m.speed < 1 ? null : way;
    const wall = hold && m.pose?.move === 'wall-run' ? (m.pose.mirror ? 1 : -1) * FEEL.wall : 0, roll = FEEL.still ? 0 : wall || clamp(-turn * Math.min(m.speed, 7) * .1 * FEEL.bend, -.07, .07); c.roll += (roll - c.roll) * ease(wall ? 7 : 4, dt);
    if (m.events?.includes('land') && !FEEL.still) c.dipV -= clamp((m.hit || 0) - 2, 0, 9) * FEEL.dip * 10; c.dipV += (-c.dip * 170 - c.dipV * 19) * dt; c.dip = clamp(c.dip + c.dipV * dt, -.4, .1); high += c.dip;
  }
  c.looked = Math.max(0, c.looked - dt); if (behind && !c.looked && m.speed > .5) c.yaw = wrap(c.yaw + clamp(wrap(m.yaw + Math.PI - c.yaw) * ease(1.6, dt), -1.4 * dt, 1.4 * dt));
  if (c.y === null || Math.abs(c.y - m.y) > 3) { c.y = m.y; c.lead = [0, 0]; } c.y += (m.y - c.y) * ease((m.mode === 'ground' ? 11 : 6) + 12 * Math.min(1, Math.abs(m.y - c.y)), dt); // a hop stays calm, a slide or a fall is followed at once
  const e = ease(3, dt); c.lead[0] += (m.vx * lag - c.lead[0]) * e; c.lead[1] += (m.vz * lag - c.lead[1]) * e;
  const held = m.mode === 'held' && world.clear && first < .5 && back > .5;
  if (held) { const free = o => { const s = Math.sin(c.yaw + o), k = Math.cos(c.yaw + o), y = c.y + high, x = m.x + k * side, z = m.z - s * side, l = Math.cos(c.pitch) * back; return world.clear([m.x, y, m.z], [x + s * l, y + Math.sin(c.pitch) * back, z + k * l]); }; if (free(c.side) < .7) { let best = -1; for (const o of SIDES) { const f = Math.min(free(o), free(o - Math.sign(o) * .3)); if (f > best + .01) { best = f; c.side = o; } if (f > .75) break; } } } else if (m.mode !== 'air') c.side = 0;
  c.swing += (c.side - c.swing) * ease(held ? 9 : 2.5, dt); if (Math.abs(c.swing) < .001) c.swing = 0;
  const yaw = c.yaw + c.swing, s = Math.sin(yaw), k = Math.cos(yaw), up = Math.sin(-c.pitch), flat = Math.cos(c.pitch), px = m.x + c.lead[0] * (1 - first), pz = m.z + c.lead[1] * (1 - first), py = c.y + high, over = side * (1 - first), sx = px + k * over, sz = pz - s * over;
  const far = back * (1 - first), to = [sx + s * flat * far, py - up * far, sz + k * flat * far], from = [px, py, pz]; let free = 1;
  if (world.clear && far > .1) { free = world.clear(from, to); }
  if (world.ground && far > .1) for (let i = 1; i <= 6; i++) { const u = i / 6, x = from[0] + (to[0] - from[0]) * u, y = from[1] + (to[1] - from[1]) * u, z = from[2] + (to[2] - from[2]) * u, g = world.ground(x, z, y + .5); if (g > -Infinity && y < g + VIEW.ground) { if (g + VIEW.ground - y < 1.1 && u > .4) to[1] = Math.max(to[1], from[1] + (g + VIEW.ground - from[1]) / u); else free = Math.min(free, (i - 1) / 6); } }
  const want = Math.max(VIEW.near / Math.max(far, .5), free); c.arm += (want - c.arm) * (want < c.arm ? ease(40, dt) : ease(held ? 9 : 4, dt)); if (free < c.arm) c.arm = Math.max(free, Math.min(c.arm, want + .02)); const a = first > .98 ? 1 : c.arm;
  for (let i = 0; i < 3; i++) c.eye[i] = from[i] + (to[i] - from[i]) * a; c.aim[0] = c.eye[0] - s * flat; c.aim[1] = c.eye[1] + up; c.aim[2] = c.eye[2] - k * flat;
  c.fov += (fov - c.fov) * ease(5, dt); return c;
}
