// Design checks a machine can honestly make. They catch mistakes; they never say a building is safe, legal or permitted.
import {FLOOR as F0} from './plan.mjs';
export const NOT_CHECKED = ['Structure: no member, wall, foundation or seismic design has been made.', 'Building code, fire, exits, energy and accessibility law: not assessed.', 'Permits, zoning use and entitlement: not assessed here; the map shows a screen against mapped rules only.', 'Soil, drainage, water and power: not assessed.'];
export function check(d) {
  const {plan: P, shell, nav, inner, brief: b} = d, out = [], add = (name, ok, detail) => out.push({name, result: ok ? 'pass' : 'fail', detail}), note = (name, detail) => out.push({name, result: 'note', detail});
  const miss = nav.reach.rooms.filter((r) => !r.ok).map((r) => r.name); add('Every room can be reached on foot', !miss.length, miss.length ? 'No way into ' + miss.join(', ') : `${nav.reach.rooms.length} spaces reached from the front door by a 0.7 m wide body`);
  add('You can walk out again', nav.reach.exit, 'front door to the end of the approach path');
  const narrow = shell.doors.filter((q) => q.width < .9); add('Doorways are at least 0.9 m clear', !narrow.length, `${shell.doors.length} doorways, the narrowest ${Math.min(...shell.doors.map((q) => q.width)).toFixed(2)} m`);
  note('Approach', 'a ramp drawn at 1 in 14, without handrails or landings');
  const off = P.rooms.filter((r) => Math.abs(r.net - r.area) / r.area > .12); add('Rooms are close to the sizes asked for', off.every((r) => r.net > r.area && P.notes.some((n) => n.startsWith(r.name))), off.length ? 'all within 12% except ' + off.map((r) => `${r.name}, ${r.net} m² for ${r.area} asked`).join('; ') : 'all within 12%');
  const lowest = Math.min(...P.rooms.flatMap((r) => [P.ceiling(r.s0, P.rb), P.ceiling(r.s1, P.rb)])) - F0 - .3; add('Headroom under the beams is at least 2.3 m', lowest >= 2.3, `lowest ${lowest.toFixed(2)} m`);
  const ft = shell.height / .3048; add('Roof is under 25 ft', ft <= 25, `${shell.height.toFixed(2)} m, ${ft.toFixed(1)} ft above the entrance ground`);
  const dark = P.rooms.filter((r) => !['wc', 'store'].includes(r.use)).map((r) => ({r, a: shell.windows.filter((w) => w.room === r.name).reduce((q, w) => q + w.w * w.h, 0) / r.net})).filter((q) => q.a < .06); add('Rooms people stay in have outside windows', !dark.length, dark.length ? dark.map((q) => q.r.name).join(', ') + ' have little outside glass' : 'window area at least 6% of floor area, before the borrowed light from the gallery');
  let bad = 0; for (const o of d.objects) for (const f of o.f) if (f.length < 3 || f.some((i) => !o.v[i].every(Number.isFinite))) bad++; add('Geometry is sound', !bad, `${d.objects.length} objects, ${d.objects.reduce((q, o) => q + o.f.reduce((a, f) => a + f.length - 2, 0), 0).toLocaleString('en')} triangles`);
  note('Furniture', `${inner.placed.length} pieces placed, ${inner.left.length} left out for want of space`);
  return out;
}
