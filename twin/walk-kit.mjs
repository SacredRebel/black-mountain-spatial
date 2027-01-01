// The walker of the map on Lemuria's movement kit (twin/movement: the very same files as in Lemuria Worlds, checked by their fingerprint).
// Everything the kit asks of a world is here: how high the ground is, what stands in the way, and where the picked-up steps are heard.
// Map frame: x east, y north, yaw 0 looks north. The kit's: x east, z south, yaw 0 looks south; so its yaw is ours plus half a turn.
// ?walker=old walks with twin/play/move.mjs, walk-motion.mjs and walk-clips.mjs as before; so does a visitor who chose "As this world was made".
import { Doer, TABLE, WAYS, carried, createMover, createPerson, heard, movesFrom, place, stepMover, wearWay } from './movement/index.mjs';
import { readShared, writeShared } from './menu/shared.mjs';
import { walk, wrap } from './walk-motion.mjs';
import { worldsFile } from './worlds-transition.mjs';

const ask = new URLSearchParams(globalThis.location?.search ?? '');
export const OLD = ask.get('walker') === 'old';
/** "As this world was made", on top of the ways of moving: the map's first walk. */
export const MADE = 'made';
/** Where the moves come from: Lemuria Worlds. ?moves= names another copy of it, on this computer or one of its own previews; nothing else is taken. */
export function movesHome(wanted) {
  try { const u = new URL(wanted); if (/^(localhost|127\.0\.0\.1)$/.test(u.hostname) || u.protocol === 'https:' && /^lemuria-worlds(-[a-z0-9-]+)?\.vercel\.app$/.test(u.hostname)) return u.origin + '/assets/moves/'; } catch { /* the usual place */ }
  return worldsFile('https://lemuria-worlds.vercel.app/assets/moves/');
}
movesFrom(movesHome(ask.get('moves')));

const HALF = Math.PI;

/**
 * land.height(x, y): where feet stand. land.stopped(x, y, feet): whoever stands `feet` high may not go there. land.free(x, y): someone who began inside something may walk out.
 * Returns the walker: step() once a frame, then x, y, z (metres), face (map yaw), air, and what happened in events.
 */
export function createWalker(land) {
  let gone = false; const m = createMover(), w = {
    mover: m, dt: 1 / 60, get x() { return m.x; }, get y() { return -m.z; }, get z() { return m.y; }, get face() { return wrap(m.yaw - HALF); }, get air() { return m.mode === 'air'; }, /** how high the eyes ride, without the jerk of a step */ eye: 0,
    get state() { return m.dash > 0 ? 'dash' : m.mode === 'air' ? (m.jumps === 2 && m.vy > 0 ? 'double' : m.vy > 0 ? 'jump' : 'fall') : m.crouch ? 'crouch' : !m.want ? 'idle' : m.want > (TABLE.run + TABLE.sprint) / 2 ? 'sprint' : m.want > (TABLE.walk + TABLE.run) / 2 ? 'run' : 'walk'; },
    /** The visitor goes with the map's first steps now ("As this world was made"); an activity is always the kit's. */
    get made() { return asMade() && !doing; },
    /** Set down somewhere: standing still. */
    put(x, y, face) { place(m, x, land.height(x, y), -y, face + HALF); w.eye = m.y; gone = false; },
    /** Somewhere else from now on, nobody knows where yet: the next meet() sets the walker down there. */
    left() { gone = true; },
    /** Wherever someone else has put the walker since the last frame, the walk goes on from there. */
    meet(x, y, face) { if (gone || Math.abs(x - m.x) + Math.abs(y + m.z) > 1e-6) w.put(x, y, face); else if (Math.abs(wrap(face + HALF - m.yaw)) > 1e-6) { m.yaw = wrap(face + HALF); m.turn = null; } },
    /** push: {x, y} on the map, length 0…1, with run, sprint, crouch, jump, dash; look: the map yaw the body keeps facing (first person). */
    step({ x, y, look, ...how }, dt) { w.dt = dt; stepMover(m, { ...how, x, z: -y, face: look === undefined ? undefined : look + HALF }, world, dt); ride(dt); return m; },
    /** What a move itself covers (a cartwheel, a kata), by the same walls and the same ground; never off an edge. */
    carry(x, z) { const by = world.move(m, { x, z }), y = ground(m.x + by.x, m.z + by.z); if (!Number.isFinite(y) || Math.abs(y - m.y) > .35) return false; m.x += by.x; m.z += by.z; m.y = y; return true; },
    /** Led along a way: x, y, face say where the body is now. */
    led(x, y, face, dt) { w.dt = dt; carried(m, { x, y: land.height(x, y), z: -y, yaw: face + HALF }, dt); m.facing = false; ride(dt); return m; },
  };
  const ride = dt => { if (m.mode === 'air') w.eye += (m.y - w.was || 0) + (m.y - w.eye) * (1 - Math.exp(-6 * dt)); else w.eye += (m.y - w.eye) * (1 - Math.exp(-14 * dt)); if (Math.abs(w.eye - m.y) > 1.5) w.eye = m.y; w.was = m.y; };
  const ground = (x, z) => land.height(x, -z);
  const world = { ground, doubleJump: true, dash: true, edge: false, step: Infinity,   // a building says itself which ledge is a step: land.stopped knows
    move(from, by) { const p = { x: from.x, y: -from.z }, out = land.free?.(p.x, p.y); walk(p, { x: by.x, y: -by.z }, 1, out ? () => false : (x, y) => land.stopped(x, y, from.y)); return { x: p.x - from.x, z: -p.y - from.z }; } };
  w.ground = ground; return w;
}

/** The way of moving the visitor chose, in any world of Lemuria. */
let way = readShared().way || WAYS[0].id;
export const myWay = () => way;
/** The visitor walks as the map was made. Asked every frame: the choice counts at once. */
export const asMade = () => OLD || way === MADE;
/** What the visitor is doing of their own choice (the movement kit's ACTIVITIES), on the land or only shown in the menu. */
let doing = null, count = 0, word = '';
export const activity = { get now() { return doing; }, get word() { return word; }, start(a) { doing = a; count++; word = ''; }, stop() { doing = null; word = ''; } };
export function chooseWay(id) { way = id; writeShared({ way: id }); }
/**
 * A body from visitor-person.mjs's rigPerson, now in its rest pose, that moves by the kit. frame: +z ahead, feet at its origin. rest: its bones as they rest.
 * pose({mover, dt, ground}) with the walker of this map; without a mover the way the body is carried about says how it walks. false until the moves are here.
 */
export function livePerson(frame, rest, sex) {
  const p = createPerson(frame, { sex }); if (!p) return null; const own = createMover(), others = rest.filter(r => !p.rig.bones.includes(r.bone)); const doer = new Doer(p); let seen = 0, ready = false, last = 0, away = true, worn = null; p.ready.then(() => { ready = true; }, () => { /* the old clips walk on */ });
  return { person: p, get ready() { return ready; }, /** Something else posed the bones: the next step starts afresh. */ left() { away = true; },
    pose({ mover, dt, ground, air, crouch, heard: hear, mine, carry } = {}) {
      if (!ready) return false; const now = performance.now(); dt ??= Math.min(.1, (now - last) / 1000); last = now;
      if ((mover || mine) && worn !== way) { worn = way; void wearWay(p, way); }   // the visitor's own body
      if (away) { p.body.fresh = true; p.body.base = null; for (const f of p.body.feet) f.pin = null; away = false; }
      if (!mover) { frame.updateWorldMatrix(true, false); const e = frame.matrixWorld.elements; mover = carried(own, { x: e[12], y: e[13], z: e[14], yaw: Math.atan2(e[8], e[10]), air, crouch }, dt); ground = null; }
      if (mine && doing && count !== seen) { if (mover.speed < .3 || mover.want > 0) { seen = count; if (mover.want > 0) activity.stop(); else doer.start(doing); } }
      if (doer.act && (!doing || doing !== doer.act)) doer.stop(); const had = !!doer.act; doer.step(mover, dt); if (had && !doer.act && doing) activity.stop();
      for (const r of others) { r.bone.quaternion.copy(r.quaternion); r.bone.position.copy(r.position); }
      p.update(mover, dt, { ground }); doer.after(mover, dt, carry); if (doer.act) word = doer.word; if (hear) heard(p.body, mover, hear); return true;
    } };
}
