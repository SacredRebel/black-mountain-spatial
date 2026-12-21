// The retreat bench as plain numbers: which buildings, where paths, steps and planting lie. No three.js, so it can be tested alone.
// Concept only. Building ids, positions and sizes stay in twin.json; paths and trees here are not part of the land record.
export const LODGE = 'b057', SPA = 'b058', POOL = 'b059', FLOOR = .2;
export const BENCH = [LODGE, SPA, POOL, 'b060', 'b061', 'b062', 'b063', 'b064', 'b065', 'b066', 'b067', 'b068', 'b069', 'b070', 'b071'];
/** Where Walk begins when nothing else was asked for: in the forecourt, looking at the lodge. x, y, heading. */
export const ARRIVAL = [4858, 3077.4, 149.7];
export const FORECOURT = [4861.6, 3071.2, 8.5];   // x, y, radius
const PATHS = [   // width, then the way (map metres: x east, y north)
  [2.6, [4866.4, 3062.9], [4861.6, 3071.2]],
  [2.4, [4861.6, 3071.2], [4872, 3084], [4880, 3099], [4878, 3114], [4867, 3126.5], [4853, 3126], [4845.2, 3115.4]],
  [2.4, [4861.6, 3071.2], [4880, 3077], [4899, 3079], [4908, 3069], [4903, 3054], [4893, 3036], [4884, 3021], [4877, 3011.8]],
  [2.2, [4861.6, 3071.2], [4848, 3062], [4838, 3052], [4836, 3040], [4833, 3028], [4824, 3021.6], [4818.8, 3018.8]],
  [1.8, [4838, 3052], [4826, 3066], [4814, 3081], [4808.9, 3078.7]], [1.8, [4836, 3040], [4818, 3043], [4800, 3054], [4787.4, 3047.6]],
  [1.8, [4833, 3028], [4838, 3010], [4846, 2997], [4848.8, 2988.7]], [1.8, [4846, 2997], [4861, 2990], [4868, 2979], [4868.8, 2968.7]],
  [1.8, [4893, 3036], [4902, 3030], [4909, 3025], [4910.6, 3019.4]], [1.8, [4903, 3054], [4918, 3050], [4928, 3045], [4930.6, 3039.4]],
  [1.8, [4918, 3050], [4932, 3058], [4946, 3066], [4950.6, 3059.4]], [1.8, [4899, 3079], [4908, 3090], [4915, 3103], [4920.6, 3099.4]],
  [1.8, [4880, 3099], [4889, 3112], [4895, 3131], [4900.6, 3129.4]], [1.8, [4909, 3025], [4924, 3019], [4936, 3016], [4940.6, 3009.4]],
  [1.8, [4909, 3025], [4900, 3012], [4899, 2998], [4898.8, 2988.7]],
];
/** Oaks set out as planting: a concept, not a record of trees that stand there. */
export const PLANTING = [[4842, 3075, 1.02], [4889, 3092, 1.1], [4828, 3096, .95], [4913, 3042, .92], [4823, 3034, 1], [4858, 3026, .9], [4858, 2996, 1.05], [4920, 3068, 1], [4886, 2987, .86], [4884, 3122, 1.05], [4938, 3072, .95], [4804, 3064, .9], [4925, 3008, .88], [4840, 2972, 1], [4834, 3120, 1.1]].map(([x, y, s]) => ({ x, y, s, v: 'oak' }));

function curve(pts) {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(pts.length - 1, i + 2)], n = Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / .9);
    for (let k = 0; k < n; k++) { const t = k / n; out.push([0, 1].map(q => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3))); } }
  out.push(pts.at(-1)); return out;
}
/** Every path as [half width, points about 0.9 m apart]. */
export const pathLines = () => PATHS.map(([w, ...p]) => [w / 2, curve(p)]);

/** Porch, terrace and steps in a building's own frame (x along it, z out of the door, y from its pad). drop(x,z) is the ground there. */
export function decksOf(b, drop) {
  const D = b.d / 2, W = b.w / 2, pool = b.id === POOL, wide = b.id === LODGE || b.id === SPA, decks = [];
  if (pool) decks.push({ x0: -W - 4, x1: W + 4, z0: D, z1: D + 5, y: 0 }, { x0: -W - 4, x1: W + 4, z0: -D - 3, z1: -D, y: 0 }, { x0: -W - 4, x1: -W, z0: -D, z1: D, y: 0 }, { x0: W, x1: W + 4, z0: -D, z1: D, y: 0 });
  else decks.push({ x0: wide ? -W : -2.7, x1: wide ? W : 2.7, z0: D, z1: D + (wide ? 3.3 : 2.3), y: FLOOR });
  const p = decks[0], half = { [LODGE]: 3, [SPA]: 2.4, [POOL]: 2.2 }[b.id] ?? 1.1, steps = [];
  for (let i = 0; i < 24; i++) { const y = p.y - .16 * (i + 1), z = p.z1 + .34 * i; if (y < drop(0, z + .17) + .03) break; steps.push({ x0: -half, x1: half, z0: z, z1: z + .34, y }); }
  return { decks, steps, half };
}
