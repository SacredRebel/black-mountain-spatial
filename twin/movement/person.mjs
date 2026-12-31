// One person who moves: a skeleton, the moves of its sex and the body that plays them. This is all a world has to make.
//   const p = createPerson(group, { sex: 'feminine' }); await p.ready;      // group: its origin between the feet, +z ahead
//   each frame:  stepPerson(climber, mover, push, world, dt); p.update(mover, dt, { ground: world.ground });
import { Body } from './body.mjs';
import { createRig } from './rig.mjs';
import { movesFor } from './moves.mjs';
import { COUNT } from './bones.mjs';
import { TABLE } from './table.mjs';
import { Track } from './track.mjs';
import { clamp } from './maths.mjs';
import { followSet } from './ways.mjs';

/** frame: the group the body stands in, in its rest pose now. sex: whose moves. rename: bone names → ours. classic: keeps the library's own walk, run and jumps (a world's own people whose look was made with them). Returns null for a body without a person's skeleton. */
export function createPerson(frame, { sex = 'masculine', rename, base, any, classic, get } = {}) {
  const rig = createRig(frame, { rename }); if (!rig) return null; const moves = movesFor(sex, rig, { base, any, classic, get }), own = new Map(), body = new Body(rig, { get: n => own.get(n) || moves.get(n) }); body.own = own; body.recorded = moves.real; body.more = moves.more; const paces = createPaces();
  return {
    rig, moves, body, ready: moves.core(), /** Metres of this body against the one the moves were made on: put it on mover.scale, so that hands find their holds. */ scale: rig.size / .885,
    /** Poses the skeleton. Place the frame itself with `stand` (or yourself at m.x, m.y, m.z, m.yaw). */
    update(m, dt, env, detail = 0) { followSet(this); paces(body, m, dt); m.real = body.real; body.update(m, dt, env, detail); },
    play: (name, how) => { if (body.play(name, how)) return true; const mine = body.asked = { name }; moves.need(name).then(() => { if (body.asked === mine) body.play(name, how); }).catch(e => console.warn(e.message)); return false; },
    stop: () => { body.asked = null; body.play(null); },
  };
}
/** The mover goes as fast as this body's walk and run do, so that no foot slides. A way without a run of its own goes into the full sprint by keeping on. */
function createPaces() {
  let of = null, walk = 0, run = 0, t = 0; const table = { ...TABLE };
  return (body, m, dt) => {
    if (!body.real) { if (m.table === table) m.table = undefined; return; } const w = body.moves.get('walk'), r = body.moves.get('jog'); if (!w || !r) return;
    if (of !== w) { of = w; walk = clamp((w.pace || 1.4) * body.size, .7, 2.2); } run = clamp((r.pace || 4) * body.size, 2.8, 4.5);
    t = m.speed > 2.3 ? t + dt : 0; table.walk = walk; table.run = run; table.sprint = !body.styled || t > 1.6 ? TABLE.sprint : run; m.table = table;
  };
}
/**
 * A move that a body brings along itself (a greeting made for it, say), taken over so that it plays like every other one.
 * feet: false for a pose that no foot stands in (flying, sitting). Returns the move, so that others of the same build can share it: other.body.own.set(name, move).
 * pose(t): puts the skeleton where it is at t seconds and brings its world matrices up to date. Call right after createPerson, before the frame is moved.
 */
export function ownMove(p, name, { seconds, fps = 20, loop = false, feet = true, pose }) {
  const n = Math.max(2, Math.round(seconds * fps) + 1), turns = new Float32Array(n * COUNT * 4), hips = new Float32Array(n * 3), all = feet ? [[[0, n - 1]], [[0, n - 1]]] : [[], []]; for (let f = 0; f < n; f++) { pose(Math.min(seconds, f / fps)); p.rig.read(turns.subarray(f * COUNT * 4, (f + 1) * COUNT * 4), hips.subarray(f * 3, f * 3 + 3)); }
  const track = new Track({ name, fps, n, loop, contacts: all, seconds: (n - 1) / fps, turns, hips, root: new Float32Array(n * 4) }, p.rig); p.body.own.set(name, track); return track;
}
/** Puts a frame where the mover is, with the lean of a rope, a slide or a dive. */
export function stand(frame, m) {
  frame.rotation.order = 'YXZ'; const t = m.tilt; if (!t) { frame.position.set(m.x, m.y, m.z); frame.rotation.set(0, m.yaw, 0); return; }
  const h = t.high || 0, sx = Math.sin(t.x), cx = Math.cos(t.x), sz = Math.sin(t.z), cz = Math.cos(t.z), sy = Math.sin(m.yaw), cy = Math.cos(m.yaw), ux = -sz * h, uy = cx * cz * h, uz = sx * cz * h; // where the point `high` above the feet goes
  frame.position.set(m.x - (ux * cy + uz * sy), m.y + h - uy, m.z - (-ux * sy + uz * cy)); frame.rotation.set(t.x, m.yaw, t.z);
}
/** What of a body is worth doing at this distance: 0 everything, 1 without fingers and glances, 2 only the move. phone: earlier. */
export const detailFor = (metres, phone = false) => metres < (phone ? 7 : 12) ? 0 : metres < (phone ? 16 : 34) ? 1 : 2;
/** The steps, jumps and landings of the last frame, for sound and dust: calls to('step'|'jump'|'land'|…, foot). */
export function heard(body, m, to) { const down = body.feet.map(f => !!f.pin); if (body.wasDown) down.forEach((d, k) => { if (d && !body.wasDown[k] && m.speed > .4) to('step', k); }); body.wasDown = down; for (const e of m.events || []) to(e); }
