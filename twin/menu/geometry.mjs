// The golden lines: seed, flower, Metatron's cube, and the arch of the signs. Lines that draw themselves once (--i is their turn).
// Shared with Lemuria Worlds, see icons.mjs.
export const ring = (n, r, R, o = 0) =>
  Array.from({ length: n }, (_, i) => {
    const a = (i / n) * 6.28319 + o - 1.5708;
    return [+(R * Math.cos(a)).toFixed(2), +(R * Math.sin(a)).toFixed(2), r];
  });
export const C = (x, y, r, i, k = '') => `<circle class="${k}" pathLength="1" style="--i:${i}" cx="${x}" cy="${y}" r="${r}"/>`,
  LN = (a, b, i) => `<path pathLength="1" style="--i:${i}" d="M${a[0]} ${a[1]}L${b[0]} ${b[1]}"/>`;
export const flower = (r, x = 0, y = 0) => {
  const q = [[0, 0], ...ring(6, 0, r), ...ring(6, 0, 2 * r), ...ring(6, 0, r * Math.sqrt(3), Math.PI / 6)];
  return q.map((a, i) => C(x + a[0], y + a[1], r, i)).join('') + C(x, y, 3 * r, 20) + C(x, y, 3.14 * r, 21);
};
export const seed = (r, x = 0, y = 0) => [[0, 0], ...ring(6, 0, r)].map((a, i) => C(x + a[0], y + a[1], r, i)).join('');
export const metatron = (r, x = 0, y = 0) => {
  const q = [[0, 0], ...ring(6, 0, r), ...ring(6, 0, 2 * r)].map((a) => [x + a[0], y + a[1]]);
  let s = '',
    n = 0;
  for (let i = 1; i < 13; i++) for (let j = i + 1; j < 13; j++) if ((i + j) % 2 == 0 || (j > 6 && i > 6)) s += LN(q[i], q[j], n++ / 3);
  return s + q.map((a, i) => C(a[0], a[1], r * 0.32, i)).join('');
};
export const arch = (w, h, r, b) =>
  `M${r} ${h}H${w - r}Q${w - r} ${h - r} ${w} ${h - r}V${b}A${w / 2} ${b * 0.92} 0 000 ${b}V${h - r}Q${r} ${h - r} ${r} ${h}z`;
export const corners = '<svg class="co" viewBox="0 0 26 26"><path d="M1 26V1h25M1 14A13 13 0 0014 1M6 1v5H1"/></svg>'.repeat(4);
