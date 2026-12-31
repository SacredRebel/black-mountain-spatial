// The body: given where the mover is, it finds the move, keeps the steps on the ground, plants the feet and looks about.
// At any moment ONE move plays, never two mixed: when it changes, what is left of the old one fades out of the new one within
// a tenth of a second (inertialization, after Daniel Holden's spring.h, MIT: see LICENCES.md). A walk is turned by the ground
// the body has covered, a turn by how far it has turned, a stop by the way still to go. So no sole has to slide.
import { AT, COUNT, FINGER, PARENT, UPPER } from './bones.mjs';
import { JUMPS } from './real.mjs';
import { applyShape } from './shapes.mjs';
import { AT as FL } from './bones.mjs';
const FLESH = []; for (const [n, r] of Object.entries({ Hips: .12, Spine: .11, Spine1: .12, Spine2: .12, Neck: .08, Head: .1, LeftUpLeg: .1, RightUpLeg: .1, LeftLeg: .06, RightLeg: .06, LeftFoot: .07, RightFoot: .07, LeftToeBase: .025, RightToeBase: .025, LeftArm: .06, RightArm: .06, LeftForeArm: .05, RightForeArm: .05, LeftHand: .03, RightHand: .03, LeftHandMiddle3: .012, RightHandMiddle3: .012 })) FLESH[FL[n]] = r;
import { clamp, ease, qaxis, qexp, qfrom, qlerp, qlog, qmul, qmuli, qrot, smooth, wrap } from './maths.mjs';
import { reach } from './rig.mjs';
import { TABLE, wayToStop } from './table.mjs';

const { Hips, Spine, Spine1, Spine2, Neck, Head } = AT;
const LEGS = [['LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase'], ['RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']].map(l => l.map(n => AT[n]));
/** A point of the world seen from the body, also when the whole body is tilted about a height (person.mjs stand). */
function local(h, m, sin, cos) { if (h.body) return [h.x, h.y, h.z]; const ox = h.x - m.x, oz = h.z - m.z; let x = ox * cos - oz * sin, y = h.y - m.y, z = ox * sin + oz * cos; const t = m.tilt; if (t) { const H = t.high || 0, cx = Math.cos(t.x), sx = Math.sin(t.x), cz = Math.cos(t.z), sz = Math.sin(t.z), v = y - H, a = v * cx + z * sx; z = z * cx - v * sx; y = -x * sz + a * cz + H; x = x * cz + a * sz; } return [x, y, z]; }
/** Turns a foot so that its sole lies on a surface: h.sole = { x, y, z (the surface's normal in the world), w }. */
function stick(D, h, m, sin, cos, [, , foot, toe]) { const at = local(h, m, sin, cos), to = local({ x: h.x + h.sole.x, y: h.y + (h.sole.y || 0), z: h.z + h.sole.z }, m, sin, cos), [nx, ny, nz] = to.map((v, i) => v - at[i]), l = Math.hypot(nz, -nx) || 1; qaxis(q, 0, nz / l, 0, -nx / l, Math.acos(clamp(ny, -1, 1))); for (const b of [foot, toe]) qlerp(D, b * 4, D, b * 4, q, 0, h.sole.w); }
const MID = [AT.LeftHandMiddle1, AT.RightHandMiddle1];
const ARMS = [['LeftArm', 'LeftForeArm', 'LeftHand'], ['RightArm', 'RightForeArm', 'RightHand']].map(l => l.map(n => AT[n]));
const GAITS = ['stroll', 'walk', 'jog', 'run'];
/** Which walk belongs to a speed. Each is worn alone; between two speeds the one you are in is kept a little longer. */
const EDGES = { stroll: [0, 1.12], walk: [1.0, 2.45], jog: [2.2, 5.3], run: [4.8, 99] };
const q = new Float32Array(32), v = new Float32Array(12);

/** A gap that closes like a spring without swinging over: x and its speed, in place. */
function settle(x, s, i, half, dt) { const y = 2 * Math.LN2 / half, e = Math.exp(-y * dt), j = s[i] + x[i] * y; x[i] = e * (x[i] + j * dt); s[i] = e * (s[i] - j * y * dt); }

export class Body {
  /** rig: rig.mjs createRig; moves: { get(name) → Track or null (and starts fetching it) }. */
  constructor(rig, moves, table = TABLE) {
    this.rig = rig; this.moves = moves; this.t = table;
    this.D = new Float32Array(COUNT * 4); this.H = new Float32Array(3); this.out = new Float32Array(COUNT * 4); this.old = new Float32Array(COUNT * 4); this.oldH = new Float32Array(3); this.shownH = new Float32Array(3);
    this.gap = new Float32Array(COUNT * 3); this.gapV = new Float32Array(COUNT * 3); this.gapH = new Float32Array(3); this.gapHV = new Float32Array(3); this.fresh = true;
    this.now = null; this.time = 0; this.mirror = false; this.state = 'idle'; this.way = 0; this.stretch = 1; this.since = 0; this.act = null; this.upper = null; this.upperW = 0; this.lastDt = 1 / 60;
    this.feet = [0, 1].map(() => ({ pin: null, yaw: 0, hx: 0, hz: 0, hy: 0, g: 0, nx: 0, nz: 0, step: 0, stepX: 0, stepZ: 0, stepYaw: 0, down: false, at: new Float32Array(3), was: null }));
    this.base = null; this.baseV = 0; this.drop = 0; this.dip = 0; this.dipV = 0; this.lean = 0; this.roll = 0; this.ax = 0; this.az = 0; this.pvx = 0; this.pvz = 0; this.pyaw = null; this.look = { yaw: 0, pitch: 0, idle: 2, ty: 0, tp: 0 }; this.hands = [null, null]; this.handW = [0, 0]; this.soles = [null, null]; this.lift = 0; this.liftV = 0;
    /** For checks: what plays, and how far a sole that carried weight has slid (m). */
    this.report = { move: '', slid: 0, held: 0, drop: 0 };
  }
  get size() { return this.rig.size; }
  /** The recorded moves, once the first of them have come: { m: by name, s: the size of this body, more(): fetch the climbs }. Null for a classic body. */
  get real() { const m = this.recorded; if (!m?.jr) return null; const r = this.realNow ??= { m, s: 1, more: this.more }; r.s = this.size; return r; }
  /** The next jump or landing of a kind; they take turns. */
  leapOf(kind) { const l = JUMPS[kind], n = this.leaps = (this.leaps || 0) + 1; return this.real.m[l[n % l.length]]; }

  // --- choosing -----------------------------------------------------------------------------------------------------------
  /** Changes to another move; what shows now carries over. */
  go(track, time, mirror = false, half = .1) {
    if (!track) return false; this.half = half; this.changed = true; this.now = track; this.time = time; this.mirror = mirror; this.way = track.loop && track.pace ? 0 : track.way[0] + 0; this.since = 0; return true;
  }
  /** The feet as they are, for finding the matching moment in another move. */
  feel() { const s = this.size, n = [], g = []; for (const f of this.feet) { n.push(f.at[0] / s, f.at[1] / s, f.at[2] / s); const w = f.was, d = this.lastDt; g.push(w ? clamp((f.at[0] - w[0]) / d / s + this.lvx / s, -9, 9) : 0, w ? clamp((f.at[1] - w[1]) / d / s, -5, 5) : 0, w ? clamp((f.at[2] - w[2]) / d / s + this.lvz / s, -9, 9) : 0); } return [n, g]; }
  gaitFor(speed) { if (this.balance && speed < 2 && this.moves.get('tightrope-walk')) return 'tightrope-walk';  const side = this.facing && Math.atan2(this.lvx, this.lvz), far = Math.abs(side || 0); if (far > .8 && speed < 5) { const n = far > 2.2 ? 'walk-backwards' : side > 0 ? 'strafe-right' : 'strafe-left'; if (this.moves.get(n)) return n; } const c = GAITS.find(g => g === this.now?.name); if (c) { const [a, b] = EDGES[c]; if (speed >= a - .15 && speed <= b + .15) return c; } return speed < 1.05 ? 'stroll' : speed < 2.35 ? 'walk' : speed < 5.1 ? 'jog' : 'run'; }
  enterGait(speed, half) { const name = this.gaitFor(speed), g = this.moves.get(name) || this.moves.get('walk'); if (!g) return false; const c = this.now;
    if (c?.pace && c.loop && c.beats) return this.go(g, g.atStep(c.step(this.time, this.mirror), false), false, half); const [n, w] = this.feel(), b = g.like(n, w); return this.go(g, b.t, false, half); }
  enterIdle(half = .16) { const i = this.moves.get('idle'); if (!i) return; if (this.state !== 'idle' || !this.now) this.go(i, this.idleAt ?? Math.random() * i.seconds * .5, false, half); this.state = 'idle'; }

  /** Plays a move by name on top of standing and walking. upper: only from the hips up, so the legs walk on. Returns false while it is being fetched. */
  play(name, { upper = false, then = null, half = .14, from = 0, speed = 1, mirror = false, hold = false } = {}) {
    if (!name) { if (this.act) { this.act = null; this.state = 'ended'; } this.upper = null; return true; } const t = this.moves.get(name); if (!t) return false;
    if (upper) { this.upper = { t, time: from, speed, mirror, on: true }; return true; }
    this.act = { t, then, speed, hold }; this.state = 'act'; this.go(t, from, mirror, half); return true;
  }
  get acting() { return this.act?.t.name ?? null; }

  choose(m, dt) {
    if (m.mode === 'held') this.act = null; const speed = this.mspeed = m.speed; this.stuck = m.want > 0 && speed < .2 && m.mode === 'ground' && !m.turn ? (this.stuck || 0) + dt : 0; // against a wall one stands, and does not freeze in the middle of a step
    const moving = m.want > 0 && this.stuck < .2, s = this.size, c = this.now, has = n => m.events?.includes(n);
    if (this.act) { const a = this.act, over = !a.t.loop && this.time >= (moving && a.end || a.t.seconds) - .02; if (over && !a.hold) { if (a.then && this.play(a.then)) return; this.act = null; if (moving && speed > .6) { this.enterGait(speed, .12); this.state = 'go'; return; } this.state = 'ended'; } else if (moving && a.t.name !== 'roll-rm' && !a.hold && !a.firm) { this.act = null; this.state = 'ended'; } else return; }
    if (m.mode === 'held') { const p = m.pose; if (!p) return; const w = this.real?.m[p.move] || this.moves.get(p.move); if (!w) return; if (c !== w || this.mirror !== !!p.mirror || this.state !== 'held') this.go(w, p.time, !!p.mirror, p.half ?? .11); this.time = p.time; this.state = 'held'; return; }
    if (this.state === 'held') { this.state = m.mode === 'air' ? 'jumpStart' : 'ended'; if (m.mode === 'air') { const w = this.moves.get('jumpAir'); if (w && this.go(w, 0, false, .14)) this.state = 'jumpAir'; } else if (m.mode === 'ground' && m.speed > .6 && moving) { this.enterGait(speed, .13); this.state = 'go'; return; } }
    if (m.mode === 'swim') { const n = speed > .35 ? 'swim' : 'swimIdle', R = this.real, w = n === 'swim' && R?.m.br && m.want < 2 ? R.m.br : this.moves.get(n); R?.more(); if (this.state !== n || R && w && this.now !== w) { if (w && this.go(w, R ? 0 : this.time, false, .25)) this.state = n; } return; }
    if (m.mode === 'air') { this.air(m, dt); return; }
    if (this.state === 'leap' || this.state === 'jumpStart' || this.state === 'jumpAir' || this.state === 'swim' || this.state === 'swimIdle') { // down again
      const hit = m.hit ?? 3, rl = this.real?.m.rl; if (hit > this.t.rollFall) this.real?.more(); if (hit > this.t.rollFall && speed > 1 && (rl ? (this.act = { t: rl, then: null, speed: 1.12, hold: false }, this.go(rl, 0, false, .1), true) : this.play('roll-rm', { from: .62, half: .09 }))) { this.act.firm = true; this.act.end = rl ? .9 : 1.12; this.state = 'act'; return; } this.dipV -= clamp(hit * .16, .1, 1.3); if (moving && speed > .4 || speed > 1) { this.enterGait(Math.max(speed, .6), .12); this.state = 'go'; } else { const l = this.state === 'leap' && this.real && this.leapOf('land') || this.moves.get('jumpLand'); if (l && this.state !== 'swim' && this.state !== 'swimIdle') { this.go(l, .02, false, .08); this.state = 'landing'; } else this.enterIdle(.2); } return; }
    if (m.crouch) { const n = speed > .12 ? 'crouchWalk' : 'crouchIdle', w = this.moves.get(n); if (this.state !== n && w) { if (n === 'crouchWalk' || c?.name !== n) this.go(w, 0, false, .14); this.state = n; } return; }
    if (this.state === 'crouchWalk' || this.state === 'crouchIdle') this.state = 'ended';
    if (this.state === 'landing') { if (moving && speed > .3) { this.enterGait(Math.max(.8, speed), .12); this.state = 'go'; } else if (this.time >= c.seconds - .05) this.enterIdle(.2); return; }

    if (m.turn && this.turn !== m.turn && Math.abs(m.turn.by) > .6) { // round on the spot, and away
      this.turn = m.turn; const a = Math.abs(m.turn.by) * 180 / Math.PI, left = m.turn.by > 0, near = a < 85 ? 60 : a < 150 ? 120 : 180, w = this.moves.get(`turn${left ? 'Left' : 'Right'}${near}${moving ? 'Walk' : ''}`), o = w || this.moves.get(`turn${left ? 'Right' : 'Left'}${near}${moving ? 'Walk' : ''}`);
      if (o) { this.go(o, 0, !w, .09); this.state = 'turn'; this.turnGone = 0; return; } }
    if (this.state === 'turn') { if (!m.turn) { if (!moving && speed < .3) { this.state = 'settle'; this.turn = null; } else if (this.time >= c.seconds - .03 || speed > 1.15 || !moving) { this.enterGait(Math.max(speed, .7), .1); this.state = 'go'; this.turn = null; } } return; }
    if (this.state === 'settle') { if (moving) this.state = 'ended'; else { if (this.time > c.seconds - .08 || this.since > .35) this.enterIdle(.18); return; } }

    if (this.state === 'start') { // the first steps, until they have become a walk
      if (!moving) this.stop(m); else if (this.time >= c.seconds - .035 || speed > (c.name === 'walkStart' ? 2.1 : 5.4)) { this.enterGait(speed, .09); this.state = 'go'; } return; }
    if (this.state === 'stop') { if (moving && speed > .5) { this.enterGait(speed, .1); this.state = 'go'; } else if (moving) this.state = 'ended'; else { if (this.time >= c.seconds - .05) this.enterIdle(.2); return; } }
    if (this.state === 'go') { if (!moving) { this.stop(m); return; } const n = this.gaitFor(speed); if (c?.name !== n) this.enterGait(speed, .12); return; }
    // standing
    if (moving || speed > .25) { const goal = Math.max(m.want, speed), w = this.moves.get(goal > 2.4 ? 'runStart' : 'walkStart'); if (speed < 1 && w && moving) { const [n, g] = this.feel(), both = w.like(n, [0, 0, 0, 0, 0, 0], { to: .05, both: true }); this.go(w, goal > 2.4 ? .13 : .16, both.mirror, .1); this.wayFrom = w.way[Math.round((goal > 2.4 ? .13 : .16) * w.move.fps)]; this.state = 'start'; } else { this.enterGait(Math.max(speed, .6), .12); this.state = 'go'; } return; }
    this.enterIdle();
  }
  /** The last steps: the moment in a captured stop with as much way left as the body has, and with the feet as they are. */
  stop(m) {
    const s = this.size, left = wayToStop(m.speed, this.t) / s, list = (m.speed > 2.4 ? ['runStop', 'walkStop'] : ['walkStop']).map(n => this.moves.get(n)).filter(Boolean); if (m.speed < .35 || !list.length) { this.enterIdle(.2); return; }
    const [n, g] = this.feel(); let best = null; for (const w of list) { const b = w.like(n, g, { both: true, to: w.timeAt(w.long - left * .25), from: Math.min(w.seconds * .5, w.timeAt(w.long - left * 1.7)), cost: t => { const d = (w.long - w.way[Math.round(t * w.move.fps)] - left) / (left + .1); return d * d * .16; } }); if (!best || b.cost < best.b.cost) best = { w, b }; }
    this.go(best.w, best.b.t, best.b.mirror, .1); this.stopLeft = best.w.long - best.w.way[Math.round(best.b.t * best.w.move.fps)]; this.stopWay = left; this.stopGone = 0; this.state = 'stop';
  }
  air(m, dt) {
    if (this.real && !m.events?.includes('double')) { // one whole jump of a real person, as far through it as the body is through its flight
      if (this.state !== 'leap' && m.vy > 2 && this.state !== 'jumpAir') { const w = this.leapOf(m.speed > 5 ? 'sprint' : m.speed > 1 ? 'run' : 'still'), [n, g] = this.feel(); if (w) { this.leapV = m.vy; this.go(w, w.t0, m.speed > 1 && w.like(n, g, { from: Math.max(0, w.t0 - .07), to: w.t0 + .04, both: true }).mirror, .09); this.leapFall = false; this.state = 'leap'; } }
      if (this.state !== 'leap' && !(m.vy > .4) && m.speed > 1) { const w = this.real.m.jr, [n, g] = this.feel(), at = w.t0 + .4 * (w.t1 - w.t0); this.leapFall = true; this.leapV = m.vy; this.go(w, at, w.like(n, g, { from: at - .07, to: at + .04, both: true }).mirror, .12); this.state = 'leap'; }
      if (this.state === 'leap') { const u = this.leapFall ? .4 + .54 * (1 - Math.exp((m.vy - this.leapV) / 4)) : clamp((this.leapV - m.vy) / (2 * this.leapV), 0, .94); this.time = this.now.t0 + u * (this.now.t1 - this.now.t0); return; }
    }
    const up = m.vy > .4; if (this.state !== 'jumpStart' && this.state !== 'jumpAir') { const w = up ? this.moves.get('jumpStart') : this.moves.get('jumpAir'); if (w) { this.go(w, 0, false, .07); this.state = up ? 'jumpStart' : 'jumpAir'; } }
    else if (this.state === 'jumpStart' && (this.time >= this.now.seconds - .04 || m.vy < -1.2)) { const w = this.moves.get('jumpAir'); if (w && this.go(w, 0, false, .14)) this.state = 'jumpAir'; }
    if (m.events?.includes('double')) { const w = this.moves.get('jumpStart'); if (w && this.go(w, 0, true, .07)) this.state = 'jumpStart'; }
  }

  // --- time: by the ground, by the turn, or by the clock --------------------------------------------------------------------
  advance(m, dt) {
    const c = this.now, s = this.size, gone = m.speed * dt / s; if (!c) return; this.since += dt; if (this.state === 'leap') return;
    if (m.mode === 'held' && m.pose) return;
    if (this.state === 'turn') { const share = m.turn ? Math.abs(wrap(m.yaw - m.turn.from)) / Math.abs(m.turn.by) : 1, by = c.timeTurned(Math.min(share, .985)); this.turnGone += gone; const tail = m.turn ? 0 : this.time + Math.max(dt, gone / Math.max(.2, (c.way[c.n - 1] - c.way[Math.max(0, c.n - 7)]) / 6 * c.move.fps)); this.time = Math.min(c.seconds, Math.max(this.time, Math.min(by, this.time + dt * 5), tail)); return; }
    if (this.state === 'start') { this.way += gone; const t = c.timeAt((this.wayFrom || 0) + this.way); this.time = Math.min(c.seconds, Math.max(this.time + dt * .5, Math.min(t, this.time + dt * 2.6))); return; }
    if (this.state === 'stop') { this.stopGone += gone; const t = c.timeAt(c.long - this.stopLeft * Math.max(0, 1 - this.stopGone / (this.stopWay || 1))); this.time = Math.min(c.seconds, Math.max(this.time + dt * (m.speed < .08 ? 1.25 : .7), Math.min(t, this.time + dt * 1.9))); return; }
    if (c.pace && c.loop && !this.act) { const beat = c.long / c.seconds; let k = gone / (beat * dt) || 0; const longer = clamp(Math.pow(Math.max(.2, k), .42), .72, 1.18); this.stretch += (longer - this.stretch) * ease(8, dt); this.time += clamp(k / this.stretch, 0, 2.2) * dt; if (this.time > c.seconds) this.time -= c.seconds; return; }
    if (c.name === 'swim') { this.time += dt * clamp(m.speed / 1.5, .7, 1.5); return; }
    this.time += dt * (this.act?.speed ?? 1);
  }

  // --- one frame ------------------------------------------------------------------------------------------------------------
  /**
   * m: the mover (or anything with x, y, z, yaw, vx, vz, speed, want, mode, events).
   * env.ground(x, z, fromY): the floor, for the feet. env.look: {x,y,z} to look at. env.hand: [left, right] each {x,y,z,w} to touch.
   * detail: 0 whole, 1 without the small things (fingers, looking about), 2 far away: only the move itself.
   */
  update(m, dt, env = {}, detail = 0) {
    if (!(dt > 0)) dt = 1e-3; dt = Math.min(dt, .25); const rig = this.rig, s = this.size, D = this.D, H = this.H, sin = Math.sin(m.yaw), cos = Math.cos(m.yaw);
    this.lvx = m.vx * cos - m.vz * sin; this.lvz = m.vx * sin + m.vz * cos; // the way it goes, seen from the body
    this.facing = m.facing; this.balance = m.balance; this.choose(m, dt); this.advance(m, dt); const c = this.now; if (!c) return;
    c.sample(this.time, D, H, this.mirror); const leap = !c.real && this.state === 'jumpStart' || this.state === 'jumpAir' || !c.real && this.state === 'landing', high = leap && m.mode === 'air' ? this.t.jumpLegs * clamp(((m.y - (env.ground ? env.ground(m.x, m.z, m.y) : 0)) / s - .12) / .4, 0, 1) : 0; if (leap) this.wings(D, high); if (c.loop && this.state === 'idle') this.idleAt = this.time;
    if (this.shaped && !m.shape) this.changed = true; this.shaped = !!m.shape; // a written pose that ends fades out like a move that changes
    if (this.changed) { // whatever the new move shows differently from the old one, and how that was moving, is taken along and fades
      this.changed = false; if (!this.fresh) { const e = this.lastDt || 1 / 60; c.sample(this.time + 1 / 60, this.next ??= new Float32Array(COUNT * 4), this.nextH ??= new Float32Array(3), this.mirror); if (leap) this.wings(this.next, high);
        for (let b = 0; b < COUNT; b++) { const i = b * 4, j = b * 3; qmuli(q, 0, this.out, i, D, i); qlog(this.gap, j, q, 0); qmuli(q, 0, this.out, i, this.old, i); qlog(v, 0, q, 0); qmuli(q, 4, this.next, i, D, i); qlog(v, 3, q, 4); for (let k = 0; k < 3; k++) this.gapV[j + k] = clamp(v[k] / e - v[3 + k] * 60, -14, 14); }
        for (let k = 0; k < 3; k++) { this.gapH[k] = this.shownH[k] - H[k]; this.gapHV[k] = clamp((this.shownH[k] - this.oldH[k]) / e - (this.nextH[k] - H[k]) * 60, -3, 3); } }
    }
    this.old.set(this.out); this.oldH.set(this.shownH);
    for (let b = 0; b < COUNT; b++) { const j = b * 3, i = b * 4; if (this.gap[j] || this.gap[j + 1] || this.gap[j + 2] || this.gapV[j]) { settle(this.gap, this.gapV, j, this.half, dt); settle(this.gap, this.gapV, j + 1, this.half, dt); settle(this.gap, this.gapV, j + 2, this.half, dt); if (Math.abs(this.gap[j]) + Math.abs(this.gap[j + 1]) + Math.abs(this.gap[j + 2]) < 1e-4) this.gap.fill(0, j, j + 3); qexp(q, 0, this.gap[j], this.gap[j + 1], this.gap[j + 2]); qmul(q, 4, q, 0, D, i); D[i] = q[4]; D[i + 1] = q[5]; D[i + 2] = q[6]; D[i + 3] = q[7]; } }
    for (let k = 0; k < 3; k++) { settle(this.gapH, this.gapHV, k, this.half, dt); H[k] += this.gapH[k]; }
    if (m.shape) applyShape(D, H, m.shape);
    this.out.set(D); this.shownH.set(H); this.fresh = false; this.lastDt = dt;
    this.overlay(dt); if (detail < 2) this.bend(m, dt, sin, cos);
    // the height the body shows: steps and kerbs are taken by the legs, not by the whole body in one jerk
    const air = m.mode !== 'ground'; if (this.base === null || air || Math.abs(this.base - m.y) > .6) { this.base = m.y; this.baseV = 0; } else { const y = 2 * Math.LN2 / .055, e = Math.exp(-y * dt), x = this.base - m.y, j = this.baseV + x * y; this.base = m.y + e * (x + j * dt); this.baseV = e * (this.baseV - j * y * dt); }
    this.dipV += (-this.dip * 190 - this.dipV * 21) * dt; this.dip = clamp(this.dip + this.dipV * dt, -.3, .04);
    const hx = H[0] * s, hz = H[2] * s, hy = (H[1] + 1) * s + rig.ball + (this.base - m.y) + this.dip * s;
    rig.solve(D, hx, hy, hz);
    if (detail < 2) this.stand(m, dt, env, sin, cos, hx, hy, hz); else for (const f of this.feet) f.pin = null;
    if (detail < 2) { this.touch(m, dt, env, sin, cos); if (detail < 1) this.gaze(m, dt, env, sin, cos); }
    rig.solve(D, rig.P[0], rig.P[1], rig.P[2]); if (c.low) { let up = 0; for (let b = 0; b < COUNT; b++) if (FLESH[b]) up = Math.max(up, FLESH[b] * this.size / .9 - rig.P[b * 3 + 1]); this.report.up = up; if (up > 0) rig.solve(D, rig.P[0], rig.P[1] + up, rig.P[2]); } rig.write(D, detail < 1); this.report.move = this.act ? this.act.t.name : c.name;
  }
  /** The captured jump throws both arms out level with the shoulders and both knees wide. A part of that is enough: the rest hangs as when standing. */
  wings(D, legs) {
    const rest = this.hang ?? (() => { const i = this.moves.get('idle'); if (!i) return null; i.sample(0, this.hang = new Float32Array(COUNT * 4), new Float32Array(3), false); return this.hang; })(); if (!rest) return;
    for (const [up, fore, hand] of ARMS) { const a = up * 4; q.set(D.subarray(a, a + 4), 0); qlerp(D, a, D, a, rest, a, this.t.jumpArms); qmuli(q, 4, D, a, q, 0); for (const b of [fore, hand]) { qmul(q, 8, q, 4, D, b * 4); D.set(q.subarray(8, 12), b * 4); } }
    if (legs > 0) for (const leg of LEGS) {
      for (const b of leg) qlerp(D, b * 4, D, b * 4, rest, b * 4, legs);
      const near = 1 - this.t.jumpKnees * legs / this.t.jumpLegs; for (let k = 0; k < 2; k++) { // the thigh, then the shin: what points outward is drawn in, the rest of the leg goes along
        qrot(q, 0, D, leg[k] * 4, 0, -1, 0); const x = q[0] * near, l = 1 / (Math.hypot(x, q[1], q[2]) || 1); qfrom(q, 4, q[0], q[1], q[2], x * l, q[1] * l, q[2] * l); for (let i = k; i < leg.length; i++) { qmul(q, 8, q, 4, D, leg[i] * 4); D.set(q.subarray(8, 12), leg[i] * 4); } }
    }
  }
  /** The upper body's own move over the walk. */
  overlay(dt) {
    const u = this.upper; if (!u) return; const k = u.t.loop && u.on || u.time < u.t.seconds - .25; u.w = clamp((u.w ?? 0) + (k ? dt : -dt) / .22, 0, 1); u.time += dt * u.speed; if (!k && u.w <= 0) { this.upper = null; return; }
    const O = this.next ??= new Float32Array(COUNT * 4), h = this.nextH ??= new Float32Array(3); u.t.sample(u.time, O, h, u.mirror); const w = smooth(u.w), D = this.D; for (let b = 0; b < COUNT; b++) if (UPPER[b]) qlerp(D, b * 4, D, b * 4, O, b * 4, b === Spine ? w * .4 : b === Spine1 ? w * .75 : w);
  }
  /** Turns a bone and everything above it on the chain by a turn about an axis of the body. */
  twist(from, x, y, z, a) { qaxis(q, 0, x, y, z, a); const D = this.D; for (let b = from; b < COUNT; b++) if (b === from || under[from][b]) { qmul(q, 4, q, 0, D, b * 4); D[b * 4] = q[4]; D[b * 4 + 1] = q[5]; D[b * 4 + 2] = q[6]; D[b * 4 + 3] = q[7]; } }
  /** Weight: into a start, against a stop, into a bend, up a slope. */
  bend(m, dt, sin, cos) {
    const ax = clamp((m.vx - this.pvx) / dt, -16, 16), az = clamp((m.vz - this.pvz) / dt, -16, 16), e = ease(9, dt); this.pvx = m.vx; this.pvz = m.vz; this.ax += (ax - this.ax) * e; this.az += (az - this.az) * e;
    const on = m.mode === 'ground' && !this.act ? 1 : m.mode === 'air' ? .25 : 0, ahead = this.ax * sin + this.az * cos, aside = this.ax * cos - this.az * sin, swing = this.pyaw === null ? 0 : wrap(m.yaw - this.pyaw) / dt; this.pyaw = m.yaw;
    let roll; const lean = clamp(ahead * .02, -.13, .17) * on + clamp(m.slope || 0, -.5, .5) * .16 * on * Math.min(1, m.speed); roll = clamp(-aside * .014 - swing * Math.min(m.speed, 6) * .006, -.2, .2) * on; if (this.real && on) roll = clamp(-swing * Math.min(m.speed, 7) / 9.81 * this.t.bank, -.38, .38); this.lean += (lean - this.lean) * ease(8, dt); this.roll += (roll - this.roll) * ease(8, dt);
    if (Math.abs(this.lean) > .002) { this.twist(Hips, 1, 0, 0, this.lean * .45); this.twist(Spine, 1, 0, 0, this.lean * .55); } if (Math.abs(this.roll) > .002) { this.twist(Hips, 0, 0, 1, this.roll * .6); this.twist(Spine1, 0, 0, 1, this.roll * .4); }
  }
  /** Legs: soles stay where they came down, lie on the ground that is there, and the hips come down as far as the lower one needs. */
  stand(m, dt, env, sin, cos, hx, hy, hz) {
    const rig = this.rig, P = rig.P, D = this.D, s = this.size, on = m.mode === 'ground' && !(this.act && !this.act.t.move.contacts[0].length && !this.act.t.move.contacts[1].length), c = this.now, still = this.state === 'idle' || this.state === 'settle', stretch = c.loop && c.pace && !this.act ? this.stretch : 1, ground = env.ground;
    const goals = this.goals ??= [0, 1].map(() => ({ x: 0, y: 0, z: 0, yaw: 0, nx: 0, nz: 0, on: 0 })); let need = 0, moved = false;
    for (let k = 0; k < 2; k++) {
      const [, , a, t] = LEGS[k], f = this.feet[k], o = f.other = this.feet[1 - k], g = goals[k]; let tx = P[t * 3], ty = P[t * 3 + 1] - (this.base - m.y) - this.dip * s, tz = P[t * 3 + 2]; tz = hz + (tz - hz) * stretch;
      f.was = f.was ? f.was : new Float32Array(3); f.was.set(f.at); f.at[0] = tx; f.at[1] = (ty + P[a * 3 + 1] - (this.base - m.y) - this.dip * s) / 2; f.at[2] = tz;
      const wx = m.x + tx * cos + tz * sin, wz = m.z - tx * sin + tz * cos, low = ty - rig.ball, down = on && c.down(this.time, k, this.mirror) && low < .09 * s;
      // what this foot is held by
      if (!on) { f.pin = null; f.step = 0; }
      else if (down && !f.pin && !f.step && !f.left) { f.pin = { x: wx + f.hx, z: wz + f.hz }; f.yaw = m.yaw + f.turn0 || m.yaw; f.pinYaw = m.yaw + (f.hold || 0); }
      else if (!down && f.pin) f.pin = null;
      if (!down) f.left = false;
      if (f.pin) { const gx = f.pin.x - wx, gz = f.pin.z - wz, far = Math.hypot(gx, gz), twist = wrap(f.pinYaw - m.yaw), limit = (still ? .07 : .2) * s, spin = still ? .42 : .95;
        if (far > (still ? .3 : .26) * s || Math.abs(twist) > 1.25) { f.pin = null; if (this.real && m.speed > 1.2) f.left = true; }                                            // carried off: let go at once
        else if ((far > limit || Math.abs(twist) > spin) && !o.step && (still ? this.since > .12 || far > .15 * s : true) && !(m.speed > 1.2)) { f.step = 1e-3; f.stepX = f.hx; f.stepZ = f.hz; f.stepYaw = f.hold || 0; f.pin = null; }  // a small step to where the body is now
        else { f.hx = gx; f.hz = gz; f.hold = twist; } }
      let rise = 0;
      if (this.real) { f.up = (f.up || 0) + ((f.left && on ? .07 * s : 0) - (f.up || 0)) * ease(22, dt); rise = f.up; }
      if (f.step) { f.step = Math.min(1, f.step + dt / .26); const u = smooth(f.step); f.hx = f.stepX * (1 - u); f.hz = f.stepZ * (1 - u); f.hold = f.stepYaw * (1 - u); rise = Math.sin(Math.PI * f.step) * .055 * s; if (f.step >= 1) { f.step = 0; if (down) { f.pin = { x: wx, z: wz }; f.pinYaw = m.yaw; } } }
      else if (!f.pin) { const e = Math.exp(-11 * dt); f.hx *= e; f.hz *= e; f.hold = (f.hold || 0) * e; }
      const x = wx + f.hx, z = wz + f.hz; let up = 0, nx = 0, nz = 0, own;
      if (ground && on) { const from = m.y + .5, e = .1 * s; let h = ground(x, z, from); if (h === -Infinity || Math.abs(h - m.y) > .62) h = m.y; const heel = ground(x - sin * .13 * s, z - cos * .13 * s, from);
        if (Math.abs(heel - h) < .13) { if (f.pin || low < .05) { const a = ground(x - e, z, from), b = ground(x + e, z, from), c2 = ground(x, z - e, from), d = ground(x, z + e, from); nx = (a - b) / (2 * e); nz = (c2 - d) / (2 * e); if (!(Math.hypot(nx, nz) < .9)) nx = nz = 0; } } else if (!f.pin) { own = h; h = Math.max(h, heel > m.y + .62 ? h : heel); } else if (f.pin.y === undefined) { const edge = ground(x - sin * .07 * s, z - cos * .07 * s, from); if (edge < m.y + .62) h = Math.max(h, edge); } // toes over the edge of a step: the foot stands on that step
        f.here = own ?? h; if (!f.pin && m.speed > .3) for (const w of [.14, .3]) { const ex = ground(x + m.vx / m.speed * w * s, z + m.vz / m.speed * w * s, from); if (ex > h && ex < m.y + .5) h = ex; } up = h - m.y; }
      let goal = m.y + up; if (f.pin && ground) { if (f.pin.y === undefined || Math.abs(f.pin.y - goal) < .06) f.pin.y = goal; goal = f.pin.y; f.here = Math.min(f.here, goal); } f.high = f.high === undefined || !on || Math.abs(f.high - goal) > 1 ? goal : f.high + (goal - f.high) * ease(f.pin ? 30 : goal > f.high ? 26 : 12, dt); if (ground && on) f.high = Math.max(f.high, f.here - (low + rise < -.012 * s ? low + rise + .012 * s : Math.max(0, low + rise - .012 * s))); f.g = f.high - m.y; const e2 = ease(16, dt); f.nx += (nx - f.nx) * e2; f.nz += (nz - f.nz) * e2;
      // back to the body's own view
      const ox = x - m.x, oz = z - m.z; g.x = ox * cos - oz * sin; g.z = ox * sin + oz * cos; g.y = P[t * 3 + 1] - (this.base - m.y) - this.dip * s + f.g + rise; g.yaw = f.hold || 0; g.low = clamp(1 - low / (.09 * s), 0, 1);
      if (f.pin) { const p = f.seen; if (p && p.pin === f.pin) this.report.slid += Math.hypot(p.x - x, p.z - z); f.seen = { pin: f.pin, x, z }; } else f.seen = null;
      need = Math.min(need, f.g - (this.base - m.y)); moved ||= Math.abs(g.x - tx) + Math.abs(g.z - P[t * 3 + 2]) > .001 || Math.abs(f.g) > .002 || Math.abs(this.base - m.y) > .001 || Math.abs(this.dip) > .001 || g.yaw !== 0 || rise > 0 || Math.abs(f.nx) + Math.abs(f.nz) > .01;
    }
    if (!on) { this.drop *= Math.exp(-10 * dt); return; } if (!moved && this.drop > -.001 && !(this.higher > .001)) return;
    // hips: down to the lower foot, and a little more where a leg would not be long enough
    let lack = 0; const legs = LEGS.map(([u, l, a, t], k) => { const g = goals[k]; qaxis(q, 0, 0, 1, 0, g.yaw); if (g.yaw) { for (const b of [a, t]) { qmul(q, 4, q, 0, D, b * 4); D.set(q.subarray(4, 8), b * 4); } }
      const f = this.feet[k], len = Math.hypot(f.nx, f.nz); if (len > .01) { const nx = f.nx * cos - f.nz * sin, nz = f.nx * sin + f.nz * cos, l3 = Math.hypot(nx, nz); qaxis(q, 0, nz / l3, 0, -nx / l3, Math.atan(l3) * g.low); for (const b of [a, t]) { qmul(q, 4, q, 0, D, b * 4); D.set(q.subarray(4, 8), b * 4); } }
      qrot(v, 0, D, a * 4, rig.off[t * 3], rig.off[t * 3 + 1], rig.off[t * 3 + 2]); return [g.x - v[0], g.y - v[1], g.z - v[2]]; });
    this.drop += (Math.min(0, need) * .3 - this.drop) * ease(13, dt); const [fa, fb] = this.feet, higher = m.speed < .4 ? clamp(Math.min(fa.g, fb.g) - (this.base - m.y), 0, .35) : 0; this.higher = (this.higher || 0) + (higher - (this.higher || 0)) * ease(9, dt); const y0 = hy + this.drop + this.higher; let y = y0;
    LEGS.forEach(([u, l, a], k) => { const [x, yy, z] = legs[k], long = (len3(rig.off, l) + len3(rig.off, a)) * .9985, ux = P[u * 3] - P[0], uy = P[u * 3 + 1] - P[1], uz = P[u * 3 + 2] - P[2], flat = Math.hypot(x - hx - ux, z - hz - uz); const short = this.feet[k].short = flat < long ? y0 + uy - (yy + Math.sqrt(long * long - flat * flat)) : 1; if (flat < long) lack = Math.max(lack, short); });
    this.sink = (this.sink || 0) + (Math.min(lack, .16 * s) - (this.sink || 0)) * ease(lack > (this.sink || 0) ? 45 : 12, dt); y -= this.sink; for (const f of this.feet) if (f.pin && f.short - this.sink > .02 * s) { f.pin = null; f.left = true; } /* longer than the leg: the step is over, the foot comes along instead of being dragged */ this.report.drop = this.drop - this.sink;
    const dy = y - P[1]; for (let i = 1; i < COUNT * 3; i += 3) P[i] += dy;
    LEGS.forEach(([u, l, a], k) => { const [x, yy, z] = legs[k]; qrot(v, 0, D, l * 4, 0, 0, 1); reach(rig, D, u, l, a, x, yy, z, v[0], v[1], v[2]); });
  }
  /** Hands that take hold: of a rail, a ledge, a rope. Feet too, while climbing. */
  touch(m, dt, env, sin, cos) {
    const rig = this.rig, D = this.D; let any = false; for (let k = 0; k < 2; k++) { const h = (env.hand ?? m.hand)?.[k]; this.handW[k] += ((h ? h.w ?? 1 : 0) - this.handW[k]) * ease(h?.rate ?? 12, dt); if (h) this.hands[k] = h; any ||= this.handW[k] > .01; } if (any) {
      rig.solve(D, rig.P[0], rig.P[1], rig.P[2]); for (let k = 0; k < 2; k++) { const w = this.handW[k], h = this.hands[k]; if (w <= .01 || !h) continue; const [a, b, c] = ARMS[k], P = rig.P, i = c * 3, M = MID[k] * 3; let [x, y, z] = local(h, m, sin, cos); if (h.palm) { x -= (P[M] - P[i]) / 2; y -= (P[M + 1] - P[i + 1]) / 2; z -= (P[M + 2] - P[i + 2]) / 2; } /* the palm, not the wrist, goes there */ reach(rig, D, a, b, c, P[i] + (x - P[i]) * w, P[i + 1] + (y - P[i + 1]) * w, P[i + 2] + (z - P[i + 2]) * w, k ? -.3 : .3, -.8, -.5); } }
    const foot = env.foot ?? m.foot; if (foot) { rig.solve(D, rig.P[0], rig.P[1], rig.P[2]); for (let k = 0; k < 2; k++) { const h = foot[k]; if (!h) continue; const w = h.w ?? 1, [u, l, a] = LEGS[k], [x, y, z] = local(h, m, sin, cos), P = rig.P, i = a * 3; reach(rig, D, u, l, a, P[i] + (x - P[i]) * w, P[i + 1] + (y - P[i + 1]) * w, P[i + 2] + (z - P[i + 2]) * w, k ? -.2 : .2, 0, 1); if (h.sole) stick(D, h, m, sin, cos, LEGS[k]); } }
  }
  /** Head: someone or something to look at, else now and then a glance of its own. */
  gaze(m, dt, env, sin, cos) {
    const l = this.look, busy = this.act || m.mode !== 'ground'; let yaw = 0, pitch = 0; if (env.look) { const y = this.rig.P[Head * 3 + 1] + m.y + .08, dx = env.look.x - m.x, dz = env.look.z - m.z, x = dx * cos - dz * sin, z = dx * sin + dz * cos; yaw = Math.atan2(x, z); pitch = Math.atan2(env.look.y - y, Math.hypot(x, z)); if (Math.abs(yaw) > 2) yaw = pitch = 0; }
    else { l.idle -= dt; if (l.idle < 0) { l.idle = 1.8 + Math.random() * 4; const c = Math.random() < .4; l.ty = c ? 0 : (Math.random() - .5) * (m.speed > .5 ? .5 : .9); l.tp = c ? 0 : (Math.random() - .6) * .2; } yaw = l.ty; pitch = l.tp; if (m.turn) yaw = clamp(wrap(m.turn.to - m.yaw), -.8, .8); }
    if (busy && !env.look) yaw = pitch = 0;
    // whoever was captured watched the floor in a crouch or a sprint: the eyes stay on the way
    if (!this.act && m.mode !== 'held') { const D = this.D, i = Head * 4, x = D[i], y = D[i + 1], z = D[i + 2], w = D[i + 3], down = Math.atan2(-2 * (y * z - w * x), 1 - 2 * (x * x + y * y)); l.level = (l.level || 0) + (clamp(-down - .14, 0, .8) - (l.level || 0)) * ease(8, dt); } else l.level = (l.level || 0) * Math.exp(-8 * dt);
    if (l.level > .01) for (const [b, k] of [[Neck, .5], [Head, .5]]) this.twist(b, 1, 0, 0, -l.level * k); const e = ease(env.look || m.turn ? 6 : 2.6, dt); l.yaw += (clamp(yaw, -1.15, 1.15) * .8 - l.yaw) * e; l.pitch += (clamp(pitch, -.5, .5) * .7 - l.pitch) * e;
    if (Math.abs(l.yaw) + Math.abs(l.pitch) < .003) return; for (const [b, k] of [[Spine2, .14], [Neck, .36], [Head, .5]]) { this.twist(b, 0, 1, 0, l.yaw * k); this.twist(b, Math.cos(l.yaw), 0, -Math.sin(l.yaw), -l.pitch * k); }
  }
}
const len3 = (o, i) => Math.hypot(o[i * 3], o[i * 3 + 1], o[i * 3 + 2]);
const under = Array.from({ length: COUNT }, (_, a) => Array.from({ length: COUNT }, (_, b) => { let p = b; while (p >= 0 && p !== a) p = PARENT[p]; return p === a && a !== b; }));
