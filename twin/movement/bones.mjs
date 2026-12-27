// The 52 bones every person in Lemuria carries (Rocketbox bodies, plain Mixamo-style names), parents first.
const FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky'];
const arm = s => [[s + 'Shoulder', 'Spine2'], [s + 'Arm', s + 'Shoulder'], [s + 'ForeArm', s + 'Arm'], [s + 'Hand', s + 'ForeArm'],
  ...FINGERS.flatMap(f => [1, 2, 3].map(i => [`${s}Hand${f}${i}`, i === 1 ? s + 'Hand' : `${s}Hand${f}${i - 1}`]))];
const leg = s => [[s + 'UpLeg', 'Hips'], [s + 'Leg', s + 'UpLeg'], [s + 'Foot', s + 'Leg'], [s + 'ToeBase', s + 'Foot']];
const LIST = [['Hips', null], ['Spine', 'Hips'], ['Spine1', 'Spine'], ['Spine2', 'Spine1'], ['Neck', 'Spine2'], ['Head', 'Neck'],
  ...leg('Left'), ...leg('Right'), ...arm('Left'), ...arm('Right')];
export const BONES = LIST.map(([n]) => n), COUNT = BONES.length;
export const AT = Object.fromEntries(BONES.map((n, i) => [n, i]));
export const PARENT = LIST.map(([, p]) => p === null ? -1 : AT[p]);
/** The bone each bone points at, for matching two rest poses; -1 for tips. */
export const TOWARDS = BONES.map(n => {
  const m = /^(Left|Right)?(.*)$/.exec(n), side = m[1] || '', next = {Hips: 'Spine', Spine: 'Spine1', Spine1: 'Spine2', Spine2: 'Neck', Neck: 'Head',
    Shoulder: 'Arm', Arm: 'ForeArm', ForeArm: 'Hand', Hand: 'HandMiddle1', UpLeg: 'Leg', Leg: 'Foot', Foot: 'ToeBase'}[m[2]], f = /^(Hand\D+)([12])$/.exec(m[2]);
  return next ? AT[(side && next !== 'Spine' ? side : '') + next] : f ? AT[side + f[1] + (+f[2] + 1)] : -1; });
export const MIRROR = BONES.map(n => AT[n.replace(/^(Left|Right)/, s => s === 'Left' ? 'Right' : 'Left')]);
/** Bones that belong to the upper body: what a wave or a talk may take over while the legs walk on. */
export const UPPER = BONES.map(n => !/^(Hips|Left(UpLeg|Leg|Foot|Toe)|Right(UpLeg|Leg|Foot|Toe))/.test(n));
export const FINGER = BONES.map(n => /Hand\D+\d$/.test(n));
/** Bones whose rest says how a body stands (upright, soles flat) and not how it was posed: two skeletons only place their joints differently
 *  there, so nothing is turned. Arms, legs and hands do rest in different poses (arms out, arms down) and are turned onto each other. */
export const AS_IS = BONES.map(n => /^(Hips|Spine\d?|Neck|Head)$|Shoulder$|Foot$|ToeBase$/.test(n));
