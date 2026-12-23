// The whole chain from a brief to a finished design description. Pure: same brief in, same building out, in a browser or on a server.
import {validateBrief} from './brief.mjs';
import {makePlan} from './plan.mjs';
import {buildShell} from './shell.mjs';
import {furnish} from './interior.mjs';
import {landscape} from './landscape.mjs';
import {navigation} from './nav.mjs';
import {check} from './check.mjs';
export const ENGINE = 'archgen/1.0.0';
export function design(brief) {
  const errors = validateBrief(brief); if (errors.length) throw Error(errors.join(' '));
  const plan = makePlan(brief), shell = buildShell(brief, plan), land = landscape(brief, plan), skip = new Set(); let inner, nav;
  for (let tries = 0; tries < 24; tries++) { // a piece of furniture that seals a room off goes, not the way in
    inner = furnish(brief, plan, shell, skip); nav = navigation(brief, plan, shell, inner, land); const shut = nav.reach.rooms.filter((r) => !r.ok); if (!shut.length) break;
    const room = plan.rooms.find((r) => shut.some((q) => q.name === r.name)), last = room && inner.placed.filter((q) => q.room === room.id && q.blocks).at(-1); if (!last) break; skip.add(last.key);
  }
  const d = {engine: ENGINE, brief, plan, shell, inner, land, nav, objects: [...shell.objects, ...inner.objects, ...land.objects]}; d.checks = check(d); return d;
}
/** The file Blender reads. Lengths in metres, y up, front toward +z. */
export function modelFile(d) { const {brief, plan, shell, inner, land, nav} = d; return {schema: 'lemuria-arch-model/1', engine: d.engine, brief, status: 'conceptual design study — not surveyed, engineered, permitted, placed or entitled', summary: summary(d), objects: d.objects.map((o) => o.toJSON()), lamps: inner.lamps, trees: land.trees, shrubs: land.shrubs, beds: land.beds, cameras: cameras(d), interaction: nav.interaction}; }
export function summary(d) { const {plan, shell, inner, land} = d, a = (k) => shell.windows.length; return {name: d.brief.name, form: plan.form, sweep: plan.swept, footprint: {width: plan.size.w, depth: plan.size.d, height: Math.round(shell.height * 100) / 100}, level_pad: plan.pad, net_m2: plan.netArea, rooms: [...plan.rooms, plan.gallery].map((r) => ({name: r.name, use: r.use, net_m2: r.net, asked_m2: r.area ?? null})), windows: a(), doors: shell.doors.length, furniture: inner.placed.length, trees: land.trees.length, notes: [...d.brief.notes, ...plan.notes]}; }
function cameras(d) {
  const {plan: P, nav} = d, F = P.F, w = P.size.w, eye = 1.62, out = [], cam = (name, kind, pos, look, lens) => out.push({name, kind, pos: pos.map((v) => Math.round(v * 1e3) / 1e3), look: look.map((v) => Math.round(v * 1e3) / 1e3), lens}), z = P.front;
  const [ex, ez] = F.at(P.sE, 0); cam('arrival', 'exterior', [-w * .3, eye + .05, z + 11.5], [ex * .4, 2.7, (ez + z) / 2 - 2], 28); cam('court', 'exterior', [w * .25, .3 + eye, z - .6], [-w * .16, 2.7, ez - .5], 22); cam('garden side', 'exterior', [-w * .62, 2.3, -P.size.d / 2 - 9], [0, 2.1, -P.size.d * .1], 30); cam('above', 'aerial', [w * .85, w * .72, z + w * .72], [0, .5, -1], 38);
  const inside = (name, s0, r0, y0, s1, r1, y1, lens) => { const [a, c] = F.at(s0, r0), [e, f] = F.at(s1, r1); cam(name, 'interior', [a, .3 + y0, c], [e, .3 + y1, f], lens); };
  inside('gallery', P.L * .5 + (P.sE > P.L / 2 ? -1 : 1) * P.L * .02, P.g * .62, 1.6, P.L * .5 + (P.sE > P.L / 2 ? -1 : 1) * P.L * .22, P.g * .5, 1.7, 18);
  // a room is seen from the standing place with the longest clear view through it
  const ok = (r, x, z) => { const [s, q] = F.inv(x, z), m = .3; return q > r.ra + m && q < r.rb - m && (s - r.s0) * F.scale(q) > m && (r.s1 - s) * F.scale(q) > m; };
  for (const r of [...P.rooms].filter((q) => ['studio', 'library', 'kitchen', 'teaching', 'lounge', 'dining', 'quiet', 'entry'].includes(q.use)).sort((a, c) => c.net - a.net).slice(0, 5)) {
    let best = null; const at = (u, v) => F.at(r.s0 + (r.s1 - r.s0) * u, r.ra + (r.rb - r.ra) * v), tall = d.inner.placed.filter((q) => q.room === r.id && ['yarn_wall', 'book_wall', 'cabinet', 'hanging_cloth', 'loom', 'pot'].includes(q.type)).map((q) => q.L(0, 0));
    for (const u of [.07, .1, .14, .86, .9, .93]) for (const v of [.1, .2, .3, .5, .7, .85]) for (const e of [.2, .35, .5, .65, .8]) { const p = at(u, v), t = at(u < .5 ? .97 : .03, e), L = Math.hypot(t[0] - p[0], t[1] - p[1]); if (!ok(r, ...p) || tall.some((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) < (r.use === 'studio' ? 1.75 : 1.25))) continue; let k = 0; while (k < L && ok(r, p[0] + (t[0] - p[0]) * k / L, p[1] + (t[1] - p[1]) * k / L)) k += .1; const score = k - Math.abs(e - .6) - (v > .4 ? .6 : 0); if (!best || score > best.score) best = {score, p, t}; }
    if (best) cam(r.name.toLowerCase(), 'interior', [best.p[0], .3 + 1.62, best.p[1]], [best.t[0], .3 + 1.2, best.t[1]], 17);
  }
  // one walk for the film: up the ramp, round the pool, through the front door, along the gallery into the largest room
  const big = [...P.rooms].filter((q) => q.use !== 'entry').sort((a, c) => c.net - a.net)[0], dir = big.door.s < P.sE ? -1 : 1, at = (s, r) => F.at(s, r), pr = P.pool ? P.pool.r + 1.35 : 0, path = [[0, z + 10], [0, z + 4], [dir * -1.2, z - .3]]; if (P.pool) path.push([-dir * pr, P.pool.z + pr * .35], [-dir * pr * .9 + ex * .2, P.pool.z - pr * .55]); path.push(at(P.sE, -1.1), at(P.sE, P.g * .5), at(P.sE + dir * 2.4, P.g * .55), at(big.door.s - dir * 1.8, P.g * .55), at(big.door.s, P.g * .6), at(big.door.s, P.ra + .9), at(big.door.s + (((big.s0 + big.s1) / 2) - big.door.s) * .35, P.ra + 1.25));
  out.push({name: 'walk', kind: 'path', points: path.map(([x, y]) => [Math.round(x * 100) / 100, Math.round(y * 100) / 100]), end: at((big.s0 + big.s1) / 2, P.rb - 1).map((v) => Math.round(v * 100) / 100), eye: 1.6});
  return out;
}
