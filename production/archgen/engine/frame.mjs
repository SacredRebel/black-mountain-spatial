// A plan frame turns wall-following coordinates into metres on the ground, so one set of rules lays out a curved or a straight building.
//   s = metres along the building (measured on its middle line), r = metres outward from the court side.
// Ground axes follow glTF: x right, z toward the front (the court opens to +z), y up.
export const TAU = Math.PI * 2, deg = (a) => a * Math.PI / 180;
export function makeFrame(p) {
  if (p.kind === 'bar') return {
    kind: 'bar', L: p.L, D: p.D, zc: p.zc, step: 3, R: () => 1, scale: () => 1,
    at: (s, r) => [s - p.L / 2, p.zc - r], rot: () => 0, inv: (x, z) => [x + p.L / 2, p.zc - z],
  };
  const Rm = p.Rc + p.D / 2, th = (s) => (s - p.L / 2) / Rm;
  return {
    kind: 'arc', L: p.L, D: p.D, Rc: p.Rc, Rm, zc: p.zc, step: Rm * deg(5),
    R: (r) => p.Rc + r, scale: (r) => (p.Rc + r) / Rm,                       // true metres per metre of s at radius r
    at: (s, r) => [(p.Rc + r) * Math.sin(th(s)), p.zc - (p.Rc + r) * Math.cos(th(s))],
    rot: (s) => th(s),
    inv: (x, z) => [Math.atan2(x, p.zc - z) * Rm + p.L / 2, Math.hypot(x, p.zc - z) - p.Rc],
  };
}
/** Local (u along the wall, v outward) at (s, r) turned by `turn`, to ground x, z. */
export function local(F, s, r, turn = 0) {
  const [x, z] = F.at(s, r), a = F.rot(s), T = [Math.cos(a), Math.sin(a)], N = [Math.sin(a), -Math.cos(a)], c = Math.cos(turn), q = Math.sin(turn);
  return (u, v) => { const p = u * c - v * q, w = u * q + v * c; return [x + p * T[0] + w * N[0], z + p * T[1] + w * N[1]]; };
}
export const lerp = (a, b, t) => a + (b - a) * t, r2 = (v) => Math.round(v * 100) / 100, r3 = (v) => Math.round(v * 1000) / 1000;
export function hull(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), x = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (q) => { const h = []; for (const c of q) { while (h.length > 1 && x(h.at(-2), h.at(-1), c) <= 1e-9) h.pop(); h.push(c); } h.pop(); return h; };
  return [...half(p), ...half(p.reverse())];
}
export const inPoly = (poly, x, z) => { let k = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [a, b] = poly[i], [c, d] = poly[j]; if ((b > z) !== (d > z) && x < (c - a) * (z - b) / (d - b) + a) k = !k; } return k; };
/** A small seeded random, so the same brief always gives the same building. */
export function rng(seed) { let a = 2166136261; for (const c of String(seed)) a = Math.imul(a ^ c.charCodeAt(0), 16777619); return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
