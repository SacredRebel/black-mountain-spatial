// Furniture: each room use has a short recipe; a piece is kept only where it fits, clears the door and leaves room to pass.
import {Solid} from './solids.mjs';
import {local, rng, lerp} from './frame.mjs';
import {FLOOR as F0, T} from './plan.mjs';
const YARN = ['yarn_madder', 'yarn_weld', 'yarn_indigo', 'yarn_sage', 'yarn_cream'];

/** kind -> [width along, depth out, blocks walking?, build(o, L, w, d, rand)] in metres; v points toward the piece's back. */
export const PIECES = {
  loom: [1.8, 1.5, 1, (o, L, w, d, R) => { const h = 1.55, c = YARN[Math.floor(R() * 4)]; for (const u of [-w / 2, w / 2 - .08]) { for (const v of [-d / 2, d / 2 - .1]) o.box(L, u, u + .08, v, v + .1, F0, F0 + (v < 0 ? .92 : h), 'oak'); o.box(L, u, u + .08, -d / 2, d / 2, F0 + .3, F0 + .4, 'oak'); o.box(L, u, u + .08, -d / 2, d / 2, F0 + .82, F0 + .9, 'oak'); o.box(L, u, u + .08, -.05, .05, F0 + .9, F0 + h, 'oak'); }
    o.box(L, -w / 2, w / 2, -.06, .06, F0 + h - .1, F0 + h, 'oak'); for (const v of [-d / 2 + .05, d / 2 - .05]) o.box(L, -w / 2, w / 2, v - .05, v + .05, F0 + .84, F0 + .94, 'oak'); o.box(L, -w / 2 + .16, w / 2 - .16, -d / 2 + .08, -.12, F0 + .925, F0 + .935, c); o.box(L, -w / 2 + .16, w / 2 - .16, -.12, d / 2 - .08, F0 + .925, F0 + .931, 'linen'); for (const v of [-.03, .03]) o.box(L, -w / 2 + .12, w / 2 - .12, v - .012, v + .012, F0 + .72, F0 + 1.2, 'linen'); o.box(L, -w / 2 + .1, w / 2 - .1, -.16, -.12, F0 + .88, F0 + 1.02, 'oak'); }],
  bench: [1.4, .38, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .41, F0 + .46, 'oak'); for (const u of [-w / 2 + .08, w / 2 - .14]) o.box(L, u, u + .06, -d / 2 + .03, d / 2 - .03, F0, F0 + .41, 'oak'); }],
  table: [2.4, 1, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .7, F0 + .75, 'oak'); for (const u of [-w / 2 + .08, w / 2 - .15]) for (const v of [-d / 2 + .08, d / 2 - .15]) o.box(L, u, u + .07, v, v + .07, F0, F0 + .7, 'oak'); }],
  round_table: [1.2, 1.2, 1, (o, L, w) => { o.cyl(L, 0, 0, w / 2, F0 + .7, F0 + .74, 'oak', 24); o.cyl(L, 0, 0, .07, F0, F0 + .7, 'bronze', 10); o.cyl(L, 0, 0, .28, F0, F0 + .03, 'bronze', 18); }],
  chair: [.48, .5, 1, (o, L) => { o.box(L, -.22, .22, -.22, .22, F0 + .43, F0 + .47, 'linen'); o.box(L, -.22, .22, .2, .24, F0 + .55, F0 + .85, 'oak'); for (const u of [-.22, .18]) for (const v of [-.22, .2]) o.box(L, u, u + .04, v, v + .04, F0, F0 + (v > 0 ? .85 : .43), 'oak'); }],
  stool: [.38, .38, 1, (o, L) => { o.cyl(L, 0, 0, .18, F0 + .43, F0 + .47, 'oak', 14); for (let i = 0; i < 3; i++) o.cyl(L, .12 * Math.cos(i * 2.09), .12 * Math.sin(i * 2.09), .018, F0, F0 + .43, 'oak', 6); }],
  yarn_wall: [2.6, .42, 1, (o, L, w, d, R) => { const h = 2.05, n = Math.round(w / .55), k = 5; o.box(L, -w / 2, w / 2, d / 2 - .02, d / 2, F0, F0 + h, 'oak'); for (let i = 0; i <= n; i++) { const u = lerp(-w / 2, w / 2 - .03, i / n); o.box(L, u, u + .03, -d / 2, d / 2 - .02, F0, F0 + h, 'oak'); } for (let j = 0; j <= k; j++) { const y = lerp(F0 + .06, F0 + h - .03, j / k); o.box(L, -w / 2, w / 2, -d / 2, d / 2 - .02, y, y + .03, 'oak'); }
    for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const c = YARN[Math.floor(R() * 5)], u = lerp(-w / 2, w / 2, (i + .5) / n), y = lerp(F0 + .06, F0 + h - .03, j / k) + .03, b = w / n * .4; for (const q of [-.5, .5]) o.blob(L, u + q * b, -.03, y + .085, b * .47, .14, .085, c, 7, 4, .8); } }],
  book_wall: [2.4, .34, 1, (o, L, w, d, R) => { const h = 2.05, k = 5; o.box(L, -w / 2, w / 2, d / 2 - .02, d / 2, F0, F0 + h, 'oak'); for (const u of [-w / 2, -.015, w / 2 - .03]) o.box(L, u, u + .03, -d / 2, d / 2, F0, F0 + h, 'oak'); for (let j = 0; j <= k; j++) { const y = lerp(F0 + .06, F0 + h - .03, j / k); o.box(L, -w / 2, w / 2, -d / 2, d / 2, y, y + .03, 'oak'); if (j < k) for (let u = -w / 2 + .06; u < w / 2 - .2;) { const q = .07 + R() * .12; if (R() > .18 && !(u < .02 && u + q > -.05)) o.box(L, u, u + q, -d / 2 + .05, d / 2 - .04, y + .03, y + .19 + R() * .09, YARN[Math.floor(R() * 5)]); u += q + .008; } } }],
  counter: [2.6, .7, 1, (o, L, w, d) => { o.box(L, -w / 2 + .02, w / 2 - .02, -d / 2 + .05, d / 2, F0 + .08, F0 + .86, 'oak'); o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .86, F0 + .9, 'limestone'); o.box(L, -w / 4 - .3, -w / 4 + .3, -.2, .2, F0 + .9, F0 + .912, 'bronze'); o.cyl(L, -w / 4, d / 2 - .1, .018, F0 + .9, F0 + 1.22, 'bronze', 8); o.box(L, -w / 4 - .015, -w / 4 + .015, -.05, d / 2 - .09, F0 + 1.2, F0 + 1.23, 'bronze'); }],
  dye_vat: [.9, .9, 1, (o, L, w, d, R) => { const c = YARN[Math.floor(R() * 3)]; o.cyl(L, 0, 0, .4, F0, F0 + .78, 'copper', 22, .43, c); for (const y of [.12, .7]) o.cyl(L, 0, 0, .445, F0 + y, F0 + y + .04, 'bronze', 22); }],
  hanging_cloth: [2.2, .5, 1, (o, L, w, d, R) => { for (const u of [-w / 2, w / 2 - .05]) { o.box(L, u, u + .05, -.03, .03, F0, F0 + 1.95, 'oak'); o.box(L, u, u + .05, -d / 2, d / 2, F0, F0 + .05, 'oak'); } o.box(L, -w / 2, w / 2, -.025, .025, F0 + 1.9, F0 + 1.95, 'oak'); for (let i = 0; i < 4; i++) { const u = lerp(-w / 2 + .1, w / 2 - .55, i / 3); o.box(L, u, u + .45, -.034, .034, F0 + .55 + R() * .3, F0 + 1.955, YARN[i % 4]); } }],
  desk: [2.2, .8, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, -d / 2 + .06, F0, F0 + 1.02, 'oak'); o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + 1.02, F0 + 1.07, 'limestone'); o.box(L, -w / 2, -w / 2 + .06, -d / 2, d / 2, F0, F0 + 1.02, 'oak'); o.box(L, w / 2 - .06, w / 2, -d / 2, d / 2, F0, F0 + 1.02, 'oak'); }],
  sofa: [2.1, .9, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .1, F0 + .3, 'oak'); for (const u of [-w / 4, w / 4]) { o.blob(L, u, -.08, F0 + .38, w / 4 - .02, .36, .1, 'linen', 14, 6, .45); o.blob(L, u, d / 2 - .14, F0 + .62, w / 4 - .03, .13, .22, 'yarn_sage', 14, 6, .5); } }],
  daybed: [1.9, .85, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .16, F0 + .3, 'oak'); o.blob(L, 0, 0, F0 + .39, w / 2 - .02, d / 2 - .02, .11, 'linen', 18, 6, .35); o.blob(L, -w / 2 + .25, 0, F0 + .56, .18, .32, .09, 'yarn_indigo', 12, 6, .6); }],
  bed: [1.7, 2.1, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .15, F0 + .32, 'oak'); o.blob(L, 0, -.02, F0 + .44, w / 2 - .02, d / 2 - .04, .14, 'linen', 18, 6, .3); o.box(L, -w / 2, w / 2, d / 2 - .06, d / 2, F0, F0 + 1.05, 'oak'); for (const u of [-.4, .4]) o.blob(L, u, d / 2 - .34, F0 + .62, .32, .2, .09, 'linen', 12, 6, .6); o.box(L, -w / 2 + .02, w / 2 - .02, -d / 2 + .04, -d / 2 + .7, F0 + .575, F0 + .6, 'yarn_madder'); }],
  toilet: [.42, .7, 1, (o, L) => { o.box(L, -.2, .2, .18, .35, F0, F0 + .95, 'ceramic'); o.blob(L, 0, -.08, F0 + .33, .19, .27, .1, 'ceramic', 14, 6, .7); o.box(L, -.11, .11, -.18, .2, F0, F0 + .3, 'ceramic'); }],
  basin: [.9, .5, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .74, F0 + .82, 'limestone'); o.cyl(L, 0, -.02, .2, F0 + .82, F0 + .92, 'ceramic', 18, .24); o.cyl(L, 0, .19, .015, F0 + .82, F0 + 1.08, 'bronze', 8); o.box(L, -.35, .35, d / 2 - .02, d / 2, F0 + 1.1, F0 + 1.95, 'bronze'); }],
  cabinet: [1.4, .5, 1, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .06, F0 + 1.9, 'oak'); for (const u of [-.04, .02]) o.box(L, u, u + .02, -d / 2 - .02, -d / 2, F0 + .9, F0 + 1.2, 'bronze'); }],
  pot: [.6, .6, 1, (o, L, w, d, R) => { o.cyl(L, 0, 0, .19, F0, F0 + .45, 'terracotta', 16, .26, 'soil'); for (let i = 0; i < 4; i++) o.blob(L, (R() - .5) * .22, (R() - .5) * .22, F0 + .75 + R() * .4, .2, .2, .24, 'oak_leaf', 8, 5); }],
  rug: [3, 2, 0, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0, F0 + .012, 'rug'); o.box(L, -w / 2 + .18, w / 2 - .18, -d / 2 + .18, d / 2 - .18, F0 + .012, F0 + .014, 'yarn_madder'); o.box(L, -w / 2 + .3, w / 2 - .3, -d / 2 + .3, d / 2 - .3, F0 + .014, F0 + .016, 'rug'); }],
  board: [2.4, .06, 0, (o, L, w, d) => { o.box(L, -w / 2, w / 2, -d / 2, d / 2, F0 + .85, F0 + 2.05, 'oak'); o.box(L, -w / 2 + .05, w / 2 - .05, -d / 2 - .01, -d / 2, F0 + .9, F0 + 2, 'linen'); }],
};
// where: out = outer wall, in = gallery wall, a / b = side walls, mid = open floor. t = 0..1 across the room.
const RECIPES = {
  entry: (w) => [['desk', 'out', .3], ['rug', 'mid', .5, .45], ['bench', 'a', .45], ['yarn_wall', 'b', .55], ['pot', 'out', .06], ['pot', 'out', .72]],
  studio: (w, d) => { const n = Math.max(1, Math.floor((w - 1.6) / 2.6)), q = []; q.push(['yarn_wall', 'a', .6], ['yarn_wall', 'b', .6]); const t = (i, k) => .1 + .8 * (i + .5) / k; for (let i = 0; i < n; i++) q.push(['loom', 'mid', t(i, n), .72, Math.PI]); const k = Math.max(1, n - 1); for (let i = 0; i < k; i++) if (d > 5) q.push(i === Math.floor(k / 2) ? ['table', 'mid', t(i, k), .27] : ['loom', 'mid', t(i, k), .27, Math.PI]); return q; },
  kitchen: (w) => [['counter', 'out', .2], ['counter', 'out', .8], ['dye_vat', 'mid', .24, .46], ['dye_vat', 'mid', .46, .46], ['dye_vat', 'mid', .68, .46], ['hanging_cloth', 'b', .4], ['cabinet', 'a', .3]],
  dining: (w) => [['table', 'mid', .28, .55], ['table', 'mid', .74, .55], ['cabinet', 'out', .5], ['pot', 'out', .05]],
  library: (w) => [['book_wall', 'a', .55], ['book_wall', 'b', .55], ['rug', 'mid', .5, .5], ['round_table', 'mid', .5, .5], ['pot', 'out', .5]],
  teaching: (w) => [['board', 'a', .5], ['cabinet', 'out', .5], ['table', 'mid', .26, .6], ['table', 'mid', .76, .6], ['pot', 'out', .95], ['table', 'mid', .62, .2], ['table', 'mid', .36, .2]],
  quiet: () => [['rug', 'mid', .5, .5], ['daybed', 'out', .5], ['pot', 'out', .08], ['stool', 'mid', .7, .4], ['bench', 'a', .5]],
  lounge: () => [['rug', 'mid', .5, .5], ['sofa', 'out', .5], ['round_table', 'mid', .5, .42], ['book_wall', 'a', .6], ['pot', 'out', .06], ['sofa', 'b', .5]],
  bedroom: () => [['bed', 'out', .5], ['cabinet', 'a', .3], ['rug', 'mid', .5, .35], ['pot', 'out', .05]],
  office: () => [['table', 'out', .5], ['chair', 'mid', .5, .55], ['cabinet', 'a', .4]],
  wc: () => [['toilet', 'out', .28], ['basin', 'b', .55]], store: () => [['cabinet', 'a', .72], ['cabinet', 'a', .44], ['cabinet', 'out', .75]],
};
const SEATS = {loom: [['bench', 0, -1.02, 0]], table: [['stool', -.7, -.78, 0], ['stool', .7, -.78, 0], ['stool', -.7, .78, 0], ['stool', .7, .78, 0]], round_table: [['chair', 0, -.92, Math.PI], ['chair', .8, .46, -Math.PI / 3], ['chair', -.8, .46, Math.PI / 3]]};
const corners = (q, pad = 0) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, c]) => q.L(a * (q.w / 2 + pad), c * (q.d / 2 + pad)));
const apart = (A, B) => { for (const P of [A, B]) for (let i = 0; i < 2; i++) { const nx = P[i + 1][1] - P[i][1], nz = P[i][0] - P[i + 1][0], f = (Q) => Q.map((p) => p[0] * nx + p[1] * nz), a = f(A), b = f(B); if (Math.max(...a) <= Math.min(...b) || Math.max(...b) <= Math.min(...a)) return true; } return false; };

export function furnish(b, P, shell, skip = new Set()) {
  const F = P.F, placed = [], left = [];
  for (const q of P.rooms) {
    const sc = (r) => F.scale(r), w = (q.s1 - q.s0) * sc((q.ra + q.rb) / 2), d = q.rb - q.ra, R = rng(b.id + q.id), mine = [], slope = b.form.kind === 'bar' ? 0 : (q.s1 - q.s0) / P.F.Rm / 2;
    const inside = (c, m) => c.every(([x, z]) => { const [s, r] = F.inv(x, z); return r > q.ra + m - 1e-6 && r < q.rb - m + 1e-6 && (s - q.s0) * sc(r) > m - 1e-6 && (q.s1 - s) * sc(r) > m - 1e-6; });
    const doorL = local(F, q.door.s, q.ra + .7), door = {L: doorL, w: q.door.w + .5, d: 1.5};
    for (const [n, e] of (RECIPES[q.use]?.(w, d) ?? []).entries()) {
      const [type, where, t, tr = .5, extra = 0] = e, key = q.id + ':' + n; if (skip.has(key)) continue; const spec = PIECES[type]; let [pw, pd, blocks] = spec, s, r, turn = extra; const g = .04;
      if (type === 'rug') { pw = Math.min(w - 1.4, 3.4); pd = Math.min(d - 2.2, 2.4); if (pw < 1 || pd < 1) continue; } if (['yarn_wall', 'book_wall', 'counter', 'board', 'table', 'cabinet'].includes(type) && where !== 'mid') pw = Math.min(pw, (where === 'out' ? w * .42 : d * .55));
      if (where === 'out') { r = q.rb - pd / 2 - g - (b.form.kind === 'bar' ? 0 : (pw / 2) ** 2 / (2 * (P.Rc + q.rb))) ; s = lerp(q.s0, q.s1, t); const m = (pw / 2 + .06) / sc(r); s = Math.max(q.s0 + m, Math.min(q.s1 - m, s)); }
      else if (where === 'in') { r = q.ra + pd / 2 + g; s = lerp(q.s0, q.s1, t); turn = Math.PI; }
      else if (where === 'a' || where === 'b') { r = lerp(q.ra, q.rb, t); const off = (pd / 2 + g + .02) / sc(r); s = where === 'a' ? q.s0 + off : q.s1 - off; turn = where === 'a' ? Math.PI / 2 : -Math.PI / 2; if (b.form.kind !== 'bar') { /* square to the radial side wall */ const at = F.rot(s), wallAt = F.rot(where === 'a' ? q.s0 : q.s1); turn += at - wallAt; } }
      else { s = lerp(q.s0, q.s1, t); r = lerp(q.ra, q.rb, tr); }
      const make = (type, L, w, d, blocks) => ({type, room: q.id, key, L, w, d, blocks}), it = make(type, local(F, s, r, turn), pw, pd, blocks), set = [it];
      for (const [k, u, v, a] of (SEATS[type] ?? [])) { const [x, z] = it.L(u * pw / PIECES[type][0], v), c = Math.cos(a), h = Math.sin(a), o = [it.L(0, 0), it.L(1, 0), it.L(0, 1)], U = [o[1][0] - o[0][0], o[1][1] - o[0][1]], V = [o[2][0] - o[0][0], o[2][1] - o[0][1]]; set.push(make(k, (p, m) => { const pp = p * c - m * h, mm = p * h + m * c; return [x + pp * U[0] + mm * V[0], z + pp * U[1] + mm * V[1]]; }, PIECES[k][0], PIECES[k][1], 1)); }
      const seatGap = ['table', 'round_table'].includes(type) ? .3 : .62, good = (i, gap) => inside(corners(i), .02) && (!i.blocks || apart(corners(i), corners(door))) && mine.every((m) => !m.blocks || !i.blocks || m.key === i.key || apart(corners(i, gap), corners(m)));
      if (!good(it, seatGap)) { left.push({room: q.name, piece: type}); continue; } mine.push(it); for (const c of set.slice(1)) if (good(c, .25)) mine.push(c);
    }
    placed.push(...mine);
  }
  const objects = placed.map((q, i) => { const n = placed.slice(0, i).filter((o) => o.type === q.type).length + 1, o = new Solid(`${q.type.replace(/_/g, ' ')} ${n}`, 'Furniture', {kind: 'furniture', bevel: ['oak'].length ? .004 : 0, props: {room: P.rooms.find((r) => r.id === q.room).name, piece: q.type}}); PIECES[q.type][3](o, q.L, q.w, q.d, rng(b.id + q.key + i)); return o; });
  // pendant lamps under the ceiling, and a wall of light along the gallery
  const lamps = []; for (const q of P.rooms) { const n = Math.max(1, Math.round((q.s1 - q.s0) / 3.2)); for (let i = 0; i < n; i++) { const s = lerp(q.s0, q.s1, (i + .5) / n), r = lerp(q.ra, q.rb, .52), y = Math.min(P.ceiling(s, r) - .75, F0 + 2.75), L = local(F, s, r), o = new Solid(`Lamp ${lamps.length + 1}`, 'Lighting', {kind: 'lamp', props: {room: q.name}}); o.cyl(L, 0, 0, .008, y + .2, P.ceiling(s, r), 'bronze', 5); o.cyl(L, 0, 0, .23, y, y + .2, 'paper', 16, .15); objects.push(o); const [x, z] = L(0, 0); lamps.push({x, y: y - .08, z, room: q.name}); } }
  return {objects, placed, left, lamps};
}
