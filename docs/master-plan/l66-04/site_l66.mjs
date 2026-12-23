// L66-04: a candidate site for each of the ten spaces, by the L63 method (checkSite on the real 10 m terrain), and what the
// land gives the design there: slope, fall direction, horizon by azimuth, and solstice/equinox sunrise over the real skyline.
// Rules on top of the map's own: never territory G (held for consultation), clear of every L63 concept site and every placement.
// It suggests; nothing is surveyed, approved or permitted. Usage: node docs/master-plan/l66-04/site_l66.mjs [--write]
import fs from 'node:fs';
import {checkSite, inLayer, clearance} from '../l63/site_l63.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';

const at = p => new URL(p, import.meta.url), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const T = read('../../../twin/data/twin.json'), h = readTerrain(T), LAT = 34.403138;
const poly = L => [T.layers.territories[T.vision.findIndex(v => v.letter === L)]], vis = L => T.vision.find(v => v.letter === L);
// id, map footprint w x d, height, territories in order of fit, and what the design asks of the ground
export const SPACES = [
  {id: 'L66-MW-04', w: 30.72, d: 44.36, h: 10.6, fixed: [3652, 2993], in: ['P'], why: 'The candidate site already recorded for L63-SA-01 Sanctuary of Stillness, which this develops.'},
  {id: 'L66-MW-12', w: 52, d: 38, h: 6.2, in: ['L', 'F', 'C'], slope: [0, 12], why: 'An easy loop needs gentle ground near the arrival.'},
  {id: 'L66-MW-10', w: 37, d: 37, h: 4.2, in: ['H', 'D', 'P'], slope: [0, 9], why: 'A labyrinth path is walked level.'},
  {id: 'L66-MW-08', w: 38, d: 36, h: 8.4, in: ['J', 'C', 'F', 'L', 'D', 'H'], slope: [9, 25], fall: 0, why: 'Ground that falls to the north, so a later design can cut the seats into the slope and nobody faces the midday sun. The model itself stands on a level pad.'},
  {id: 'L66-MW-07', w: 34, d: 34, h: 4.6, in: ['D', 'P', 'H', 'I'], slope: [0, 15], why: 'Near the healing gardens, on gentle ground out of the creek and wetlands.'},
  {id: 'L66-MW-02', w: 26, d: 36, h: 10.5, in: ['C', 'D', 'E'], slope: [0, 15], why: 'Far from the highway, by the wellness campus.', quiet: true},
  {id: 'L66-MW-09', w: 22, d: 36, h: 8.9, in: ['L', 'F', 'C'], slope: [0, 15], why: 'By the arrival village, where people already gather.'},
  {id: 'L66-MW-05', w: 34, d: 34, h: 5.4, in: ['D', 'E', 'C', 'P'], slope: [0, 18], why: 'Small pavilions for the retreat grounds.'},
  {id: 'L66-MW-06', w: 28, d: 28, h: 6.6, in: ['E', 'M', 'N', 'J', 'A', 'O'], slope: [0, 33], high: true, why: 'The highest open ground that passes, for the long view.'},
  {id: 'L66-MW-11', w: 26, d: 26, h: 8.4, in: ['N', 'O', 'E', 'J', 'A', 'F'], slope: [0, 25], low: true, why: 'The lowest skyline that passes, for the widest sky.'},
];
// after a design's own list: any other territory but G (held), K (energy) and B (homes)
const REST = ['P', 'D', 'C', 'E', 'H', 'I', 'F', 'L', 'J', 'Q', 'O', 'N', 'M', 'A', 'R'];
/** Skyline altitude (deg) seen from eye height, by azimuth from north. The terrain file ends about a ridge beyond the ranch. */
export function horizon(x, y, eye = 2, step = 5){ const z0 = h(x, y) + eye, out = [];
  for (let a = 0; a < 360; a += step){ const s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180); let best = -9, far = 0;
    for (let r = 40; r < 5200; r += r < 600 ? 10 : 25){ const px = x + s * r, py = y + c * r; if (px < 10 || py < 10 || px > 6245 || py > 4665) break; far = r;
      const e = Math.atan2(h(px, py) - z0 - r * r / 1.49e7, r) * 180 / Math.PI; if (e > best) best = e; }
    out.push({az: a, alt: +best.toFixed(2), checked_m: far}); }
  return out; }
const smooth = (H, i, k) => { let s = 0; for (let j = -k; j <= k; j++) s += H[(i + j + H.length) % H.length].alt; return s / (2 * k + 1); };
/** Sun azimuth from north when its centre first clears the skyline (morning), for a declination. */
export function sunrise(H, decl){ const la = LAT * Math.PI / 180, d = decl * Math.PI / 180, S = H.length;
  for (let m = 0; m < 720; m++){ const t = (m / 60 * 15 - 180) * Math.PI / 180, alt = Math.asin(Math.sin(la) * Math.sin(d) + Math.cos(la) * Math.cos(d) * Math.cos(t));
    const az = (Math.atan2(-Math.cos(d) * Math.sin(t), Math.sin(d) * Math.cos(la) - Math.cos(d) * Math.cos(t) * Math.sin(la)) * 180 / Math.PI + 360) % 360, a = alt * 180 / Math.PI, i = Math.floor(az / (360 / S)), f = az / (360 / S) - i;
    const sky = Math.max(0, H[i % S].alt * (1 - f) + H[(i + 1) % S].alt * f); if (a + .3 > sky) return {az: +az.toFixed(1), alt: +a.toFixed(1), solar_time: +(m / 60).toFixed(2)}; }
  return null; }

export function sites(){
  const C = read('../../../twin/data/concept-sites.json').sites, P = read('../../../twin/data/placements.json').placements.filter(r => r.site && !/^s-l66-mw/.test(r.site.id));
  const taken = [...C.map(s => ({id: s.asset_id, x: s.x, y: s.y, r: Math.hypot(s.w, s.d) / 2})), ...P.map(r => ({id: r.model, x: r.site.x, y: r.site.y, r: Math.hypot(...r.footprint) / 2}))], G = poly('G'), out = [];
  for (const s of SPACES){ const w = Math.max(s.w, s.d), R = Math.hypot(s.w, s.d) / 2, row = {type: 'concept', footprint: [s.w, s.d], height: s.h}, found = [];
    const grade = (x, y) => { const k = w / 2, gx = (h(x + k, y) - h(x - k, y)) / w, gy = (h(x, y + k) - h(x, y - k)) / w; return {pct: Math.hypot(gx, gy) * 100, fall: (Math.atan2(-gx, -gy) * 180 / Math.PI + 360) % 360}; };
    const test = (x, y, L) => { const k = checkSite(T, h, x, y, w, row, (px, py) => inLayer(poly(L), px, py) && !inLayer(G, px, py)); if (!k.ok || k.clear < 20) return null;
      return {x, y, L, k, g: grade(x, y), steep: +k.screen.find(r => r[0].startsWith('Ground slope'))[2].match(/\d+/)[0]}; };
    if (s.fixed){ const [x, y] = s.fixed, t = test(x, y, s.in[0]); if (!t) throw Error(s.id + ' fixed site fails'); found.push(t); }
    else search: for (const lim of [s.slope[1], s.slope[1] + 7]) for (const tier of s.high || s.low ? [s.in] : [...s.in, ...REST.filter(q => !s.in.includes(q))].map(q => [q])){ const list = [];
      for (const L of tier){ const v = vis(L), ring = poly(L)[0].c.flatMap(p => p[0]), xs = ring.map(p => p[0]), ys = ring.map(p => p[1]);
        for (let x = Math.min(...xs); x <= Math.max(...xs); x += 8) for (let y = Math.min(...ys); y <= Math.max(...ys); y += 8){ const X = Math.round(x), Y = Math.round(y), g = grade(X, Y);
          if (g.pct < s.slope[0] || g.pct > lim || s.fall !== undefined && Math.abs(((g.fall - s.fall + 540) % 360) - 180) > 40) continue;
          if (taken.some(t => Math.hypot(t.x - X, t.y - Y) < t.r + R + 8) || clearance(T, X, Y, w) < 20 || !inLayer(poly(L), X, Y) || inLayer(T.layers.landslides, X, Y)) continue;
          list.push({X, Y, L, cost: s.high ? -h(X, Y) : s.low ? horizon(X, Y, 2, 45).reduce((a, b) => a + Math.max(b.alt, 0), 0) : s.fall !== undefined ? Math.abs(g.pct - 16) : g.pct * 12 + Math.hypot(X - v.x, Y - v.y) * .15}); } }
      list.sort((a, b) => a.cost - b.cost); s.n = list.length;        // cheapest first: the full rule screen runs only until one passes
      for (const c of list){ const t = test(c.X, c.Y, c.L); if (t && t.steep <= lim + 12){ found.push(t); break search; } } }
    if (!found.length){ console.error(s.id, 'NO SITE'); continue; }
    const b = found[0], H = horizon(b.x, b.y); taken.push({id: s.id, x: b.x, y: b.y, r: R});
    let view = 0, bv = 1e9; for (let i = 0; i < H.length; i++){ const v = smooth(H, i, 6); if (v < bv){ bv = v; view = i; } }
    out.push({asset_id: s.id, x: b.x, y: b.y, w: s.w, d: s.d, h: s.h, territory: b.L, territory_name: vis(b.L).name, elevation_m: +h(b.x, b.y).toFixed(1), slope_pct: +b.g.pct.toFixed(1), steepest_pct: b.steep, falls_toward_deg: Math.round(b.g.fall), clear_m: Math.round(b.k.clear), archaeology: b.k.archaeology, candidates: s.n || 1,
      open_view_deg: H[view].az, open_view_alt: +bv.toFixed(2), sunrise: {summer_solstice: sunrise(H, 23.436), equinox: sunrise(H, 0), winter_solstice: sunrise(H, -23.436)}, skyline: H.map(q => q.alt),
      screen: b.k.screen, why: s.why}); }
  return {schema: 'l66-04-sites/1', status: 'Candidate sites found by script. Not surveyed, not approved, not permitted. Territory G is excluded and held for consultation.', skyline_note: 'Altitude in degrees every 5 degrees from north, from the 10 m terrain only; it ends 1 to 5 km out, so a farther ridge is not counted.', sites: out};
}
if (import.meta.url === `file://${process.argv[1]}`){ const r = sites(); for (const s of r.sites) console.log(s.asset_id, s.territory, s.x, s.y, `z${s.elevation_m}`, `${s.slope_pct}% (steepest ${s.steepest_pct})`, 'falls', s.falls_toward_deg, 'view', s.open_view_deg, s.open_view_alt, 'of', s.candidates, 'arch', s.archaeology, JSON.stringify(s.sunrise));
  if (process.argv.includes('--write')) fs.writeFileSync(at('./sites-l66-04.json'), JSON.stringify(r, null, 1) + '\n'); }
