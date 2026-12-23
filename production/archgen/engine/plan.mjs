// Floor plan: rooms side by side along one covered gallery. The layout cannot strand a room, because every room opens on the gallery.
import {makeFrame, deg, hull, lerp, r2} from './frame.mjs';
import {USES} from './brief.mjs';
export const T = {outer: .45, part: .18, glass: .1, end: .45}, FLOOR = .3, MIN_WIDTH = 2.4, DOOR = 1.1;

export function makePlan(b) {
  const g = b.form.gallery, want = b.rooms.map((r) => ({...r})), notes = [];
  let d = b.form.roomDepth, Rc = 0; const total = want.reduce((a, r) => a + r.area, 0);
  if (b.form.kind === 'arc') { // the court radius follows from the rooms; the room depth gives way first when the court would be too tight or too wide
    const D = deg(b.form.sweep), rc = (q) => (2 * (total * 1.04) / (q * D) - q) / 2 - g - T.part;
    while (rc(d) < 5 && d > 4.2) d -= .1; while (rc(d) > 17 && d < 8) d += .1; Rc = rc(d);
    if (Rc < 5) { Rc = 5; notes.push('The rooms are small for this curve, so the building closes less far round than asked.'); }
    d = r2(d); if (d !== b.form.roomDepth) notes.push(`Rooms are ${d} m deep instead of ${b.form.roomDepth} m, so the court keeps a good size.`);
  }
  const ra = g + T.part, rb = ra + d, depth = rb + T.outer, Rm = Rc + depth / 2;
  const wide = (r) => b.form.kind === 'bar' ? r.area / d : r.area / (((Rc + rb) ** 2 - (Rc + ra) ** 2) / 2) * Rm;        // metres of s for an area
  const narrow = b.form.kind === 'bar' ? 1 : (Rc + ra) / Rm;                                                               // the gallery side is the narrow side
  for (const r of want) { r.w = wide(r); if (r.w * narrow < MIN_WIDTH) { r.w = MIN_WIDTH / narrow; notes.push(`${r.name} is wider than asked: ${MIN_WIDTH} m is the least that works beside a door.`); } }
  // active rooms to the left of the door, calm to the right, service next to the hall; then even the two sides out
  const z = (k) => want.filter((r) => USES[r.use].zone === k), left = [...z('active')], right = [...z('calm')], len = (a) => a.reduce((q, r) => q + r.w, 0);
  for (const r of z('service')) (len(left) <= len(right) ? left : right).unshift(r);
  while (Math.abs(len(left) - len(right)) > 0) { const [from, to] = len(left) > len(right) ? [left, right] : [right, left], gap = len(from) - len(to), k = from.length - 1, r = from[k]; if (!r || r.w >= gap || from.length < 2) break; from.splice(k, 1); to.push(r); }
  const order = [...left.reverse(), z('entry')[0], ...right], tp = T.part * (b.form.kind === 'bar' ? 1 : Rm / (Rc + ra + d / 2)); let s = 0;
  const rooms = order.map((r) => { const q = {...r, s0: s, s1: s + r.w, ra, rb}; s = q.s1 + tp; return q; }), L = s - tp;
  const zc = b.form.kind === 'bar' ? 0 : Rc, F = makeFrame({kind: b.form.kind, L, D: depth, Rc, zc: 0}); let swept = b.form.kind === 'bar' ? 0 : L / Rm / deg(1);
  // origin = centre of the footprint on the ground
  const edge = []; for (let i = 0; i <= 48; i++) for (const r of [0, depth]) edge.push(F.at(L * i / 48, r));
  const zs = edge.map((p) => p[1]), xs = edge.map((p) => p[0]), shift = -(Math.min(...zs) + Math.max(...zs)) / 2, G = makeFrame({kind: b.form.kind, L, D: depth, Rc, zc: shift});
  const areaOf = (q) => b.form.kind === 'bar' ? (q.s1 - q.s0) * (q.rb - q.ra) : (q.s1 - q.s0) / Rm * ((Rc + q.rb) ** 2 - (Rc + q.ra) ** 2) / 2;
  const entry = rooms.find((r) => r.use === 'entry'), sE = (entry.s0 + entry.s1) / 2, reach = Math.max(sE, L - sE), lowIn = b.roof.low + .5;
  const inner = (q) => lerp(lowIn, b.roof.high, .5 + .5 * Math.cos(Math.PI * Math.min(1, Math.abs(q - sE) / reach))), outerH = (q) => b.roof.low + (inner(q) - lowIn) * .45;
  /** Height of the ceiling above the ground: the roof rises toward the front door and toward the court. */
  const ceiling = (q, r) => FLOOR + lerp(inner(q), outerH(q), r / depth);
  for (const r of rooms) { r.net = r2(areaOf(r)); r.open = ['entry', 'lounge'].includes(r.use); const w = (r.s1 - r.s0) * G.scale(ra); r.door = {s: (r.s0 + r.s1) / 2, w: r.open ? Math.min(w - .8, 4.2) : DOOR}; if (!r.open && w > 5) r.door.s = r.s0 + (r.s0 < sE ? w - 1.5 : 1.5) / G.scale(ra); }
  // doors in the glazed court wall: the front door, and one garden door toward each end
  const courtDoors = [{s: sE, w: 1.8, front: true}, {s: L * .1, w: 1.2}, {s: L * .9, w: 1.2}].filter((q, i, a) => i === 0 || Math.abs(q.s - sE) > 4);
  const over = {in: 1.0, out: .75, end: .9}, rim = []; for (let i = 0; i <= 64; i++) rim.push(G.at(-T.end - .5 + (L + 2 * T.end + 1) * i / 64, depth + .8));
  const tipZ = Math.max(G.at(-T.end, 0)[1], G.at(-T.end, depth)[1]), front = b.form.kind === 'bar' ? shift + 6 : Math.max(tipZ + 1.2, shift + 4.2), tipX = Math.max(...rim.filter((p) => p[1] > tipZ - 2.5).map((p) => Math.abs(p[0])), 5);
  const plinth = hull([...rim, [tipX * .97, front], [-tipX * .97, front]]);
  const gallery = {id: 'gallery', name: b.form.kind === 'bar' ? 'Gallery' : 'Crescent gallery', use: 'gallery', s0: 0, s1: L, ra: T.glass, rb: g}; gallery.net = r2(areaOf(gallery));
  const pool = b.court.water ? {x: 0, z: b.form.kind === 'bar' ? shift + 3.4 : shift + .5, r: b.form.kind === 'bar' ? 1.3 : Math.min(2.6, Rc - 3.2)} : null;
  // everything that needs level ground: the terrace and the ramp
  const px = plinth.map((p) => p[0]), pz = plinth.map((p) => p[1]), pad = {x0: Math.min(...px), x1: Math.max(...px), z0: Math.min(...pz), z1: front + 4.2};
  return {pad: {w: r2(pad.x1 - pad.x0), d: r2(pad.z1 - pad.z0), offset: [r2(-(pad.x0 + pad.x1) / 2), r2(-(pad.z0 + pad.z1) / 2)]}, form: b.form.kind, F: G, L, Rc: r2(Rc), d, depth, ra, rb, g, swept: r2(swept), rooms, gallery, sE, ceiling, courtDoors, over, plinth, front, pool, notes,
    size: {w: r2(Math.max(...xs) - Math.min(...xs) + 2 * T.end * (b.form.kind === 'bar' ? 1 : 0)), d: r2(Math.max(...zs) - Math.min(...zs))}, netArea: r2(rooms.reduce((a, r) => a + r.net, 0) + gallery.net)};
}
