// Poses written by hand, for the moments no recording has: where each bone points, seen from the body (+z ahead, +x its left).
// shape(D, hips, m.shape) lays them over the move that plays: m.shape = { crouch: 0..1, line: 0..1, pitch }.
import { AT, BONES, COUNT, FINGER } from './bones.mjs';
import { CANON } from './canon.mjs';
import { qaxis, qlerp, qmul, smooth } from './maths.mjs';

/** The shortest turn that takes direction a onto direction b. */
const from = (a, b) => { const l = Math.hypot(...b), [x, y, z] = b.map(v => v / l), w = 1 + a[0] * x + a[1] * y + a[2] * z, q = [a[1] * z - a[2] * y, a[2] * x - a[0] * z, a[0] * y - a[1] * x, w], n = Math.hypot(...q); return q.map(v => v / n); };
/** dirs: for the left side and the middle; the right side is its mirror. A hand takes its fingers along. */
function shape(dirs) {
  const Q = new Float32Array(COUNT * 4); for (let b = 0; b < COUNT; b++) Q[b * 4 + 3] = 1;
  for (const [name, d] of Object.entries(dirs)) for (const [bone, side] of name.startsWith('Left') ? [[name, 1], [name.replace('Left', 'Right'), -1]] : [[name, 1]]) { const b = AT[bone], c = CANON[b]; if (c) Q.set(from(c, [d[0] * side, d[1], d[2]]), b * 4); }
  // what has no direction of its own goes with the bone before it
  const like = (b, a) => Q.set(Q.slice(AT[a] * 4, AT[a] * 4 + 4), b * 4);
  BONES.forEach((n, b) => { const side = n.startsWith('Left') ? 'Left' : 'Right'; if (FINGER[b]) like(b, side + 'Hand'); else if (n.endsWith('ToeBase')) like(b, side + 'Foot'); else if (n === 'Head') like(b, 'Neck'); });
  return Q;
}
const LINE = shape({ LeftShoulder: [.85, .52, 0], LeftArm: [-.3, .95, 0], LeftForeArm: [-.2, .98, 0], LeftHand: [-.08, 1, 0], LeftUpLeg: [-.06, -1, 0], LeftLeg: [-.025, -1, 0], LeftFoot: [-.02, -.95, .3], Neck: [0, 1, .12] });
const CROUCH = shape({ LeftArm: [.3, -.6, -.74], LeftForeArm: [.22, -.55, -.8], LeftHand: [.18, -.55, -.8], LeftUpLeg: [.08, -.55, .83], LeftLeg: [0, -.72, -.69], Spine: [0, .88, .47], Spine1: [0, .8, .6], Spine2: [0, .8, .6], Neck: [0, .93, .37] });
/** How far the hips come down in the crouch, in hips heights. */
const DROP = .3;
const t = new Float32Array(4), r = new Float32Array(4);
export function applyShape(D, H, s) {
  const c = smooth(s.crouch || 0), l = smooth(s.line || 0);
  if (c) { for (let i = 0; i < COUNT * 4; i += 4) qlerp(D, i, D, i, CROUCH, i, c); H[0] *= 1 - c; H[1] += (-DROP - H[1]) * c; H[2] *= 1 - c; }
  if (l) { qaxis(t, 0, 1, 0, 0, s.pitch || 0); for (let i = 0; i < COUNT * 4; i += 4) { qmul(r, 0, t, 0, LINE, i); qlerp(D, i, D, i, r, 0, l); } H[0] *= 1 - l; H[1] *= 1 - l; H[2] *= 1 - l; }
}
