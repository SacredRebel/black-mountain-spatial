// A move as it is played: sampled at any moment, seen in a mirror if wished, and asked where in it the feet are as they are now.
import { AT, COUNT, MIRROR } from './bones.mjs';
import { clamp, qlerp } from './maths.mjs';
import { LOW } from './real.mjs';

const L = AT.LeftToeBase, R = AT.RightToeBase, LF = AT.LeftFoot, RF = AT.RightFoot;
export class Track {
  /** move: from move-file unpack; rig: anybody's, only for the proportions the feet are found with. */
  constructor(move, rig) {
    this.move = move; this.name = move.name; this.low = LOW.includes(move.name); this.seconds = move.seconds; this.loop = move.loop; this.n = move.n;
    const { n, turns, hips, root } = move, s = rig.size, F = this.feet = new Float32Array(n * 6), D = new Float32Array(COUNT * 4), keep = rig.P.slice();
    for (let f = 0; f < n; f++) { D.set(turns.subarray(f * COUNT * 4, (f + 1) * COUNT * 4)); rig.solve(D, hips[f * 3] * s, (hips[f * 3 + 1] + 1) * s + rig.ball, hips[f * 3 + 2] * s, 0, 16); for (const [k, b, a] of [[0, L, LF], [3, R, RF]]) { F[f * 6 + k] = rig.P[b * 3] / s; F[f * 6 + k + 1] = (rig.P[b * 3 + 1] + rig.P[a * 3 + 1]) / 2 / s; F[f * 6 + k + 2] = rig.P[b * 3 + 2] / s; } }
    rig.P.set(keep); this.mirrored = null;
    /** Ground covered from the first frame on, in body sizes: what turns the clip instead of the clock. */
    const way = this.way = new Float32Array(n); for (let f = 1; f < n; f++) way[f] = way[f - 1] + Math.hypot(root[f * 4] - root[f * 4 - 4], root[f * 4 + 2] - root[f * 4 - 2]);
    this.long = way[n - 1]; this.yaw = root[(n - 1) * 4 + 3]; this.pace = move.pace || 0;
    if (this.loop && this.pace) this.beats = [0, 1].map(k => middle(move.contacts[k], n - 1)); // share of the cycle at which each foot stands right under the body
  }
  /** Turns and hips at `t` seconds. mirror: left and right change places. */
  sample(t, D, H, mirror) {
    const { n, turns, hips, fps } = this.move, last = n - 1; let f = t * fps; f = this.loop ? ((f % last) + last) % last : clamp(f, 0, last); const a = Math.min(last - (last ? 1 : 0), Math.floor(f)), u = f - a, i = a * COUNT * 4, j = Math.min(last, a + 1) * COUNT * 4, h = a * 3, k = Math.min(last, a + 1) * 3;
    if (!mirror) for (let b = 0, o = 0; b < COUNT; b++, o += 4) qlerp(D, o, turns, i + o, turns, j + o, u);
    else for (let b = 0, o = 0; b < COUNT; b++, o += 4) { const m = MIRROR[b] * 4; qlerp(D, o, turns, i + m, turns, j + m, u); D[o + 1] = -D[o + 1]; D[o + 2] = -D[o + 2]; }
    H[0] = (hips[h] * (1 - u) + hips[k] * u) * (mirror ? -1 : 1); H[1] = hips[h + 1] * (1 - u) + hips[k + 1] * u; H[2] = hips[h + 2] * (1 - u) + hips[k + 2] * u;
  }
  /** One of the four numbers of the body's own way (x, y, z, yaw) at `t`. */
  root(t, k, mirror) { const { n, root, fps } = this.move, f = clamp(t * fps, 0, n - 1), a = Math.floor(f), b = Math.min(n - 1, a + 1), v = root[a * 4 + k] * (1 - f + a) + root[b * 4 + k] * (f - a); return mirror && (k === 0 || k === 3) ? -v : v; }
  /** Does this foot (0 left, 1 right) carry weight at `t`? */
  down(t, foot, mirror) { const { n, fps, contacts } = this.move, last = n - 1, f = this.loop ? ((t * fps % last) + last) % last : t * fps; for (const [a, b] of contacts[mirror ? 1 - foot : foot]) if (f >= a - .5 && f <= b + .5 || this.loop && b >= last && f <= .5) return true; return false; }
  /** When has the body covered `way` (in body sizes)? */
  timeAt(way) { const w = this.way, n = this.n; if (way >= this.long - 1e-5) return this.seconds; let a = 0, b = n - 1; while (b - a > 1) { const m = (a + b) >> 1; if (w[m] <= way) a = m; else b = m; } return (a + clamp((way - w[a]) / (w[b] - w[a] || 1), 0, 1)) / this.move.fps; }
  /** When has it turned by this share of its whole turn? */
  timeTurned(share) { const { root, n, fps } = this.move, want = this.yaw * share, up = this.yaw > 0; for (let f = 1; f < n; f++) { const v = root[f * 4 + 3]; if (up ? v >= want : v <= want) { const p = root[f * 4 - 1]; return (f - 1 + clamp((want - p) / (v - p || 1), 0, 1)) / fps; } } return this.seconds; }
  /** The step of a loop: 0 the left foot stands under the body, .5 the right one. */
  step(t, mirror) { const u = t / this.seconds, [a, b] = this.beats, d = ((u - a) % 1 + 1) % 1, half = ((b - a) % 1 + 1) % 1; const s = d < half ? d / half * .5 : .5 + (d - half) / (1 - half) * .5; return mirror ? (s + .5) % 1 : s; }
  atStep(s, mirror) { if (mirror) s = (s + .5) % 1; const [a, b] = this.beats, half = ((b - a) % 1 + 1) % 1; return ((a + (s < .5 ? s * 2 * half : half + (s - .5) * 2 * (1 - half))) % 1) * this.seconds; }
  /** The moment at which this move's feet are most like `now` (six numbers as in `feet`, and how they travel), among moments `ok` accepts; both ways round if `both`. */
  like(now, going, { from = 0, to = this.seconds, cost = () => 0, both = false } = {}) {
    const F = this.feet, { n, fps, root } = this.move, last = this.loop ? n - 1 : n; let best = { cost: 1e9, t: from, mirror: false };
    for (let f = Math.ceil(from * fps - .01); f < last && f / fps <= to + .01; f++) for (const mirror of both ? [false, true] : [false]) {
      let c = cost(f / fps, mirror); const e = Math.min(n - 1, f + 1), g = Math.max(0, e - 1);
      for (let k = 0; k < 6; k++) { const s = mirror ? (k + 3) % 6 : k, sign = mirror && k % 3 === 0 ? -1 : 1, d = F[f * 6 + s] * sign - now[k], axis = k % 3, step = ((F[e * 6 + s] - F[g * 6 + s]) + (axis === 1 ? 0 : root[e * 4 + axis] - root[g * 4 + axis])) * fps * sign - going[k]; c += d * d * (axis === 1 ? 2.5 : 1) + step * step * .012; }
      if (c < best.cost) best = { cost: c, t: f / fps, mirror };
    }
    return best;
  }
}
function middle(spans, last) { // the middle of the one long contact, which may run over the loop's end
  if (!spans.length) return 0; const s = spans.map(([a, b]) => [a, b]); if (s.length > 1 && s[0][0] <= 1 && s.at(-1)[1] >= last - 1) { const e = s.pop(); s[0][0] = e[0] - last; } s.sort((x, y) => (y[1] - y[0]) - (x[1] - x[0])); return ((((s[0][0] + s[0][1]) / 2) / last) % 1 + 1) % 1;
}
