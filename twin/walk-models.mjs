// L72-06: buildings on candidate sites that can be walked through on this map. A row with `walk` names a file of plain boxes per
// model: [x, z, width, depth, yaw, bottom, top] in the model's own metres (Y up, +Z south). Pure functions, no three.js.
const R = .32, CELL = 4;
/** Boxes in a grid, so a step asks only about the few near it. */
export function solids(list){ const g = new Map(); for (const b of list){ if (!Array.isArray(b) || b.length !== 7 || !b.every(Number.isFinite)) throw Error('bad walk box'); const r = Math.hypot(b[2], b[3]) / 2 + R;
  for (let i = Math.floor((b[0] - r) / CELL); i <= Math.floor((b[0] + r) / CELL); i++) for (let j = Math.floor((b[1] - r) / CELL); j <= Math.floor((b[1] + r) / CELL); j++){ const k = i + ',' + j; (g.get(k) || g.set(k, []).get(k)).push(b); } } return g; }
const near = (g, x, z) => g.get(Math.floor(x / CELL) + ',' + Math.floor(z / CELL)) || [];
const gap = (b, x, z) => { const c = Math.cos(b[4]), s = Math.sin(b[4]), dx = x - b[0], dz = z - b[1]; return Math.hypot(Math.max(0, Math.abs(c * dx - s * dz) - b[2] / 2), Math.max(0, Math.abs(s * dx + c * dz) - b[3] / 2)); };
/** Whether someone of 1.9 m standing on the floor at u east, v north meets a wall, a column or furniture. */
export const meets = (g, u, v, r = R) => near(g, u, -v).some(b => b[6] > .1 && b[5] < 1.9 && gap(b, u, -v) < r);
/** Whether a point `h` metres above the floor lies in one of the boxes (for the camera). */
export const inside = (g, u, v, h) => near(g, u, -v).some(b => h > b[5] && h < b[6] && gap(b, u, -v) < .15);
/** Height of the walking surface: the floor on the pad, then a bank falling 1 in 1.5 to the land round it; null when the land is higher. */
export function surface(w, d, pad, land, u, v){ const out = Math.hypot(Math.max(0, Math.abs(u) - w / 2), Math.max(0, Math.abs(v) - d / 2)), z = out ? pad - out / 1.5 : pad + .03; return z > land ? z : null; }
