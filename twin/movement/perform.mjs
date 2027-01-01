// Somebody does an activity where they stand: a dance, a kata, a yoga class, a breath (activities.mjs). Any step ends it.
// A cartwheel really goes somewhere: what a move covers is walked (`carry`), so the world's own walls and floor hold.
import { BREATHS, breathAt } from './breath.mjs';
import { AT } from './bones.mjs';
import { fetchMove } from './moves.mjs';
import { SET } from './real.mjs';
import { Track } from './track.mjs';

/** How far a move has to go before it is walked and not only shown, in body sizes. */
const FAR = .55;
/** The way of the hips over the ground becomes the way of the body; what is left is its own swing. Half a second is smoothed. null for a move that stays where it is. */
export function goes(move) {
  const { n, hips, fps } = move; let far = 0; for (let f = 0; f < n; f++) far = Math.max(far, Math.hypot(hips[f * 3] - hips[0], hips[f * 3 + 2] - hips[2])); if (far < FAR) return null;
  const out = hips.slice(), root = new Float32Array(n * 4), half = Math.round(fps * .25), mean = (f, k) => { let s = 0; const w = Math.min(half, f, n - 1 - f); for (let i = f - w; i <= f + w; i++) s += hips[i * 3 + k]; return s / (w * 2 + 1); };
  for (let f = 0; f < n; f++) for (const k of [0, 2]) { const go = mean(f, k) - hips[k]; root[f * 4 + k] = go; out[f * 3 + k] = hips[f * 3 + k] - go; }
  return { ...move, hips: out, root };
}
/** One person's activities, for a game that has nothing more than the kit. act: {id, file | kit | breath, once}. */
export class Doer {
  constructor(person) { this.p = person; this.act = null; /** The word of a breath. */ this.word = ''; this.held = null; this.t = 0; this.on = ''; }
  start(act) {
    this.stop(); this.act = act; this.t = 0; const mine = this.on = act.id + '@' + SET.now, k = this.p, go = name => { if (this.on === mine) k.play(name, { hold: true, half: .2 }); }, no = () => this.stop();
    if (act.breath) { const b = BREATHS.find(x => x.id === act.breath); if (b.base === 'idle') k.stop(); else go(b.base); }
    else if (act.kit) k.moves.need(act.kit).then(() => go(act.kit)).catch(no);
    else fetchMove('acts/' + act.file).then(f => { if (!k.body.own.has(mine)) { const way = goes(f), t = new Track(way ?? f, k.rig); k.body.own.set(mine, Object.create(t, { name: { value: mine }, goes: { value: !!way } })); } go(mine); const t = k.body.own.get(mine); this.held = t.goes ? { t, x: 0, z: 0, at: 0 } : null; }).catch(no);
  }
  stop() { if (!this.act) return; if (this.full) this.fill(0, 0); this.act = null; this.on = this.word = ''; this.held = null; this.p.stop(); }
  /** Before the person's own step. False once it is over. */
  step(m, dt) {
    const a = this.act; if (!a) return false; if (m.mode !== 'ground' || m.want > 0 || m.crouch || m.speed > .5) { this.stop(); return false; } this.t += dt; const b = this.p.body, on = b.act; if (!on || a.breath) return true;
    if (!on.t.loop && b.time > on.t.seconds + (a.once ? .05 : .5)) { if (a.once) { this.stop(); return false; } b.time = 0; b.changed = true; if (this.held) this.held.at = this.held.x = this.held.z = 0; } return true;
  }
  /** After it: the way over the ground (`carry(dx, dz)`, in the world), and the breath in the back and the shoulders. */
  after(m, dt, carry) {
    if (!this.act) return; const b = this.p.body, h = this.held;
    if (h && carry && b.act?.t.name === this.on) { const s = b.size, t = Math.min(b.time, h.t.seconds); if (t < h.at - .01) { h.x = h.t.root(0, 0) * s; h.z = h.t.root(0, 2) * s; } h.at = t; const x = h.t.root(t, 0) * s, z = h.t.root(t, 2) * s, dx = x - h.x, dz = z - h.z, sin = Math.sin(m.yaw), cos = Math.cos(m.yaw); h.x = x; h.z = z; if (dx || dz) carry(dx * cos + dz * sin, dz * cos - dx * sin); }
    if (this.act.breath) { const now = breathAt(BREATHS.find(x => x.id === this.act.breath), this.t); this.word = now.word; this.fill(now.belly, now.chest); }
  }
  /** Belly and chest stand out a little; what hangs on them keeps its size. */
  fill(belly, chest) {
    const B = this.p.rig.bones, low = B[AT.Spine1], up = B[AT.Spine2]; if (!low || !up) return; const a = 1 + belly * .045, b = 1 + chest * .05, set = (o, k) => o.scale.set(k, k, k);
    set(low, a); for (const o of low.children) if (o.isBone) set(o, 1 / a); set(up, b / (up.parent === low ? a : 1)); for (const o of up.children) if (o.isBone) set(o, 1 / b); this.full = belly + chest > 0;
  }
}
