// A skeleton the kit can pose. A pose is "how far has each bone turned from its rest" seen from the body (looking along +z,
// left at +x, metres), so the same pose fits a tall man, a small woman and a robed elder. Nothing here is three.js beyond
// reading the bones once and writing their position and quaternion at the end.
import { AS_IS, AT, BONES, COUNT, PARENT, TOWARDS } from './bones.mjs';
import { CANON } from './canon.mjs';
import { clamp, qfrom, qimul, qmul, qmuli, qrot } from './maths.mjs';

const t4 = new Float32Array(8), t3 = new Float32Array(6);
/** m: a three.js world matrix (column-major) → its turn, without its scale. */
function turnOf(o, i, e) {
  const sx = Math.hypot(e[0], e[1], e[2]), sy = Math.hypot(e[4], e[5], e[6]), sz = Math.hypot(e[8], e[9], e[10]) * (e[0] * (e[5] * e[10] - e[6] * e[9]) - e[4] * (e[1] * e[10] - e[2] * e[9]) + e[8] * (e[1] * e[6] - e[2] * e[5]) < 0 ? -1 : 1);
  const a = e[0] / sx, b = e[1] / sx, c = e[2] / sx, d = e[4] / sy, f = e[5] / sy, g = e[6] / sy, h = e[8] / sz, k = e[9] / sz, l = e[10] / sz, tr = a + f + l; let x, y, z, w;
  if (tr > 0) { const s = .5 / Math.sqrt(tr + 1); w = .25 / s; x = (g - k) * s; y = (h - c) * s; z = (b - d) * s; }
  else if (a > f && a > l) { const s = 2 * Math.sqrt(1 + a - f - l); w = (g - k) / s; x = .25 * s; y = (d + b) / s; z = (h + c) / s; }
  else if (f > l) { const s = 2 * Math.sqrt(1 + f - a - l); w = (h - c) / s; x = (d + b) / s; y = .25 * s; z = (k + g) / s; }
  else { const s = 2 * Math.sqrt(1 + l - a - f); w = (b - d) / s; x = (h + c) / s; y = (k + g) / s; z = .25 * s; }
  const n = 1 / Math.hypot(x, y, z, w); o[i] = x * n; o[i + 1] = y * n; o[i + 2] = z * n; o[i + 3] = w * n; return sx;
}

/**
 * frame: the group the body stands in: its own origin between the feet, +z ahead. The body must be in its rest pose now.
 * rename: (bone name) → our name, for a skeleton that speaks another language.
 * Returns null when this is no person's skeleton.
 */
export function createRig(frame, { rename = n => n } = {}) {
  const bones = Array(COUNT).fill(null);
  frame.traverse(o => { const i = AT[rename(o.name)]; if (i !== undefined && !bones[i]) bones[i] = o; });
  for (const need of ['Hips', 'Spine', 'Head', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot', 'LeftArm', 'RightArm']) if (!bones[AT[need]]) return null;
  frame.updateWorldMatrix(true, true);
  const fq = new Float32Array(4), fs = turnOf(fq, 0, frame.matrixWorld.elements), fm = frame.matrixWorld.elements;
  /** World place and turn → the body's own. */
  const read = (node, q, i, p, j) => { const e = node.matrixWorld.elements, s = turnOf(t4, 0, e); qimul(q, i, fq, 0, t4, 0); const v = [e[12] - fm[12], e[13] - fm[13], e[14] - fm[14]]; t4.set([-fq[0], -fq[1], -fq[2], fq[3]], 4); qrot(p, j, t4, 4, v[0] / fs, v[1] / fs, v[2] / fs); return s / fs; };
  const restQ = new Float32Array(COUNT * 4), restP = new Float32Array(COUNT * 3), base = new Float32Array(COUNT * 4), fit = new Float32Array(COUNT * 4), off = new Float32Array(COUNT * 3), link = new Float32Array(COUNT * 4), has = bones.map(Boolean);
  // who hangs on whom in this very body: a Rocketbox thigh hangs on the spine and a collarbone on the neck
  const up = PARENT.map((p, i) => { if (bones[i]) for (let o = bones[i].parent; o; o = o.parent) { const k = bones.indexOf(o); if (k >= 0) return k < i ? k : p; } return p; });
  for (let i = 0; i < COUNT; i++) { if (has[i]) read(bones[i], restQ, i * 4, restP, i * 3); else { restQ[i * 4 + 3] = 1; restP.copyWithin(i * 3, up[i] * 3, up[i] * 3 + 3); } }
  for (let i = 0; i < COUNT; i++) {
    const c = TOWARDS[i], q = i * 4; let done = false; if (AS_IS[i]) { fit[q + 3] = 1; done = true; }
    if (!done && has[i] && c >= 0 && has[c] && CANON[i]) { const x = restP[c * 3] - restP[i * 3], y = restP[c * 3 + 1] - restP[i * 3 + 1], z = restP[c * 3 + 2] - restP[i * 3 + 2], l = Math.hypot(x, y, z); if (l > 1e-4) { qfrom(fit, q, x / l, y / l, z / l, ...CANON[i]); done = true; } }
    if (!done) { if (PARENT[i] >= 0) fit.copyWithin(q, PARENT[i] * 4, PARENT[i] * 4 + 4); else fit[q + 3] = 1; }
    qmul(base, q, fit, q, restQ, q);
    if (up[i] >= 0) { const p = up[i]; qrot(off, i * 3, fit, p * 4, restP[i * 3] - restP[p * 3], restP[i * 3 + 1] - restP[p * 3 + 1], restP[i * 3 + 2] - restP[p * 3 + 2]); }
  }
  // between a bone and the bone above it there may be others that never move: their turn, once
  const upQ = new Float32Array(4), upP = new Float32Array(3); let upS = 1;
  for (let i = 0; i < COUNT; i++) if (has[i]) { const above = bones[i].parent, q = new Float32Array(4), p = new Float32Array(3), s = read(above, q, 0, p, 0); if (i === 0) { upQ.set(q); upP.set(p); upS = s; } let k = up[i]; while (k >= 0 && !has[k]) k = up[k]; if (k >= 0) { qimul(link, i * 4, restQ, k * 4, q, 0); } else link.set(q, i * 4); }
  const floor = Math.min(restP[AT.LeftToeBase * 3 + 1] || restP[AT.LeftFoot * 3 + 1], restP[AT.RightToeBase * 3 + 1] || restP[AT.RightFoot * 3 + 1]);
  const rig = {
    frame, bones, has, rest: restP, restQ, off, /** Hips above the balls of the feet: the measure every move is scaled by. */ size: restP[1] - floor, ball: floor, ankle: restP[AT.LeftFoot * 3 + 1],
    P: new Float32Array(COUNT * 3), W: new Float32Array(COUNT * 4),
    /** Where every joint is, for turns D and a place of the hips. Bones without a source follow the one above. */
    solve(D, hx, hy, hz, from = 0, to = COUNT) {
      const P = rig.P; if (from === 0) { P[0] = hx; P[1] = hy; P[2] = hz; from = 1; }
      for (let i = from; i < to; i++) { const p = up[i]; qrot(t3, 0, D, p * 4, off[i * 3], off[i * 3 + 1], off[i * 3 + 2]); P[i * 3] = P[p * 3] + t3[0]; P[i * 3 + 1] = P[p * 3 + 1] + t3[1]; P[i * 3 + 2] = P[p * 3 + 2] + t3[2]; }
    },
    /** The other way round: how the bones stand now → turns D and the hips H as a move holds them. Only while the frame stands where it stood when the rig was made. */
    read(D, H) { const q = new Float32Array(4), p = new Float32Array(3); for (let i = 0; i < COUNT; i++) if (has[i]) { read(bones[i], q, 0, p, 0); qmuli(D, i * 4, q, 0, base, i * 4); if (i === 0) { H[0] = p[0] / rig.size; H[1] = (p[1] - floor) / rig.size - 1; H[2] = p[2] / rig.size; } } else D.copyWithin(i * 4, up[i] * 4, up[i] * 4 + 4); },
    /** Hands the pose over to the bones. */
    write(D, fingers = true) {
      const W = rig.W, P = rig.P;
      for (let i = 0; i < COUNT; i++) {
        const b = bones[i]; if (!b || (!fingers && FINGERS[i])) continue; qmul(W, i * 4, D, i * 4, base, i * 4);
        let k = up[i]; while (k >= 0 && !has[k]) k = up[k];
        if (k >= 0) { qmul(t4, 0, W, k * 4, link, i * 4); qimul(t4, 4, t4, 0, W, i * 4); } else qimul(t4, 4, link, i * 4, W, i * 4);
        b.quaternion.set(t4[4], t4[5], t4[6], t4[7]);
      }
      t4[0] = -upQ[0]; t4[1] = -upQ[1]; t4[2] = -upQ[2]; t4[3] = upQ[3]; qrot(t3, 0, t4, 0, P[0] - upP[0], P[1] - upP[1], P[2] - upP[2]); bones[0].position.set(t3[0] / upS, t3[1] / upS, t3[2] / upS);
    },
  };
  return rig;
}
const FINGERS = BONES.map(n => /Hand\D+\d$/.test(n));

const v = new Float32Array(24), q = new Float32Array(16);
/** Two joints that reach: `a` (thigh, upper arm), `b`, `c` (ankle, wrist) with c going to (x,y,z), bending the way it bends already.
 *  px,py,pz: where the middle joint points when the limb is straight. Turns D of a and b; whoever hangs on c keeps its own turn. Returns how far short it fell (m). */
export function reach(rig, D, a, b, c, x, y, z, px, py, pz) {
  const P = rig.P, ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2], bx = P[b * 3] - ax, by = P[b * 3 + 1] - ay, bz = P[b * 3 + 2] - az, cx = P[c * 3] - ax, cy = P[c * 3 + 1] - ay, cz = P[c * 3 + 2] - az;
  const l1 = Math.hypot(bx, by, bz), l2 = Math.hypot(cx - bx, cy - by, cz - bz), lc = Math.hypot(cx, cy, cz) || 1e-6; let tx = x - ax, ty = y - ay, tz = z - az; const far = Math.hypot(tx, ty, tz) || 1e-6, d = clamp(far, Math.abs(l1 - l2) + 1e-3, (l1 + l2) * .9995); tx /= far; ty /= far; tz /= far;
  // the bend: off the straight line from a to c, carried round with the limb
  const k = (bx * cx + by * cy + bz * cz) / (lc * lc); let ox = bx - cx * k, oy = by - cy * k, oz = bz - cz * k; const bent = Math.hypot(ox, oy, oz), firm = clamp((bent / l1 - .02) / .1, 0, 1);
  qfrom(q, 0, cx / lc, cy / lc, cz / lc, tx, ty, tz); if (bent > 1e-6) { qrot(v, 0, q, 0, ox / bent, oy / bent, oz / bent); } else v[0] = v[1] = v[2] = 0;
  ox = v[0] * firm + px * (1 - firm); oy = v[1] * firm + py * (1 - firm); oz = v[2] * firm + pz * (1 - firm); const dot = ox * tx + oy * ty + oz * tz; ox -= dot * tx; oy -= dot * ty; oz -= dot * tz; const lo = Math.hypot(ox, oy, oz) || 1; ox /= lo; oy /= lo; oz /= lo;
  const along = (l1 * l1 - l2 * l2 + d * d) / (2 * d), up = Math.sqrt(Math.max(0, l1 * l1 - along * along)), mx = tx * along + ox * up, my = ty * along + oy * up, mz = tz * along + oz * up;
  qfrom(q, 0, bx / l1, by / l1, bz / l1, mx / l1, my / l1, mz / l1); qmul(q, 4, q, 0, D, a * 4); D.set(q.subarray(4, 8), a * 4);
  qrot(v, 3, q, 0, cx - bx, cy - by, cz - bz); const ex = tx * d - mx, ey = ty * d - my, ez = tz * d - mz; qfrom(q, 8, v[3] / l2, v[4] / l2, v[5] / l2, ex / l2, ey / l2, ez / l2);
  qmul(q, 4, q, 0, D, b * 4); qmul(q, 12, q, 8, q, 4); D.set(q.subarray(12, 16), b * 4);
  P[b * 3] = ax + mx; P[b * 3 + 1] = ay + my; P[b * 3 + 2] = az + mz; P[c * 3] = ax + tx * d; P[c * 3 + 1] = ay + ty * d; P[c * 3 + 2] = az + tz * d; return Math.max(0, far - d);
}
