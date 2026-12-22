// The body's moves as a small state machine: idle, walk, run, sprint, jump, double, fall, land, dash, crouch.
// Plain numbers, no three.js. Height z is measured above the ground under the feet; the caller moves the feet across the ground.
import { TUNE } from './tuning.mjs';

export const createMover = () => ({ state: 'idle', z: 0, vz: 0, air: false, jumps: 0, coyote: 0, buffer: 0, dash: 0, dashCd: 0, land: 0 });

/** The ground fell away under the feet by h metres (a ledge): the body falls, and a jump still counts for the coyote time. */
export function dropBy(m, h) { if (h <= 0) return; m.z += h; if (!m.air) { m.air = true; m.vz = 0; m.jumps = 0; } }

/** One step. inp: amount (0..1 of the move), run, sprint, crouch, and jump / dash pressed this frame.
 *  Returns the ground speed to move at, the landing dip (m, once) and what happened: jump, double, dash, land. */
export function stepMover(m, inp, dt, t = TUNE) {
  const events = [];
  m.coyote = m.air ? m.coyote - dt : t.coyote;
  m.buffer = inp.jump ? t.buffer : Math.max(0, m.buffer - dt);
  m.dashCd = Math.max(0, m.dashCd - dt); m.dash = Math.max(0, m.dash - dt); m.land = Math.max(0, m.land - dt);
  if (m.buffer > 0 && !inp.crouch) {
    if (m.jumps === 0 && (!m.air || m.coyote > 0)) { m.vz = t.jump; m.air = true; m.jumps = 1; m.buffer = 0; m.coyote = 0; events.push('jump'); }
    else if (inp.jump && m.air && m.jumps < 2) { m.vz = t.doubleJump; m.jumps = 2; m.buffer = 0; events.push('double'); }   // only a fresh press, and once in the air
  }
  if (inp.dash && m.dashCd === 0 && !inp.crouch) { m.dash = t.dashTime; m.dashCd = t.dashCool; events.push('dash'); }
  let landed = 0;
  if (m.air && !(m.dash > 0)) {                       // a dash in the air holds its height
    m.vz -= t.gravity * dt; m.z += m.vz * dt;
    if (m.z <= 0 && m.vz <= 0) { landed = Math.min(t.dipMax, -m.vz * t.dipPer); m.z = 0; m.vz = 0; m.air = false; m.jumps = 0; m.land = t.landTime; events.push('land'); }
  }
  const moving = inp.amount > .05;
  const speed = m.dash > 0 ? t.dash : inp.crouch ? t.crouch : inp.sprint ? t.sprint : inp.run ? t.run : t.walk;
  m.state = m.dash > 0 ? 'dash' : m.air ? (m.jumps === 2 && m.vz > 0 ? 'double' : m.vz > 0 ? 'jump' : 'fall')
    : m.land > 0 && !moving ? 'land' : inp.crouch ? 'crouch' : !moving ? 'idle' : inp.sprint ? 'sprint' : inp.run ? 'run' : 'walk';
  return { speed, landed, events };
}
