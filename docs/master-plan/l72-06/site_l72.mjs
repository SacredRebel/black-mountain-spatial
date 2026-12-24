// L72-06: a candidate site for each of the twelve buildings. The plan was drawn as one campus; no single spot on the ranch passes
// the mapped rules for it, so each building stands alone. Rules on top of the map's own: never territory G (held for consultation)
// or K, clear of every other placement and concept block, and off the mapped archaeology layer.
// It suggests; nothing is surveyed, approved or permitted. Usage: node docs/master-plan/l72-06/site_l72.mjs [--write]
import fs from 'node:fs';
import {checkSite, inLayer, clearance} from '../l63/site_l63.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';
const at = p => new URL(p, import.meta.url), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const T = read('../../../twin/data/twin.json'), h = readTerrain(T), R = read('./models-l72.json').models;
const ORDER = ['grand-temple', 'lotus-court', 'resonance-chamber', 'celestial-chamber', 'thermal-courts', 'earth-chamber', 'water-chamber', 'solar-chamber', 'air-chamber', 'silence-chamber', 'secluded-pavilions', 'botanical-court'];
const BAD = ['landslides', 'archaeology', 'critical_habitat', 'floodplain', 'wetlands'].map(k => T.layers[k]);
// One raster of the search area, 1 m cells, as a summed-area table: a footprint is clean when its sum is zero.
const X0 = 5120, Y0 = 2070, NX = 700, NY = 660, SUM = new Int32Array((NX + 1) * (NY + 1)), W1 = NX + 1;
const inn = (r, x, y) => { let q = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) q = !q; return q; };
{ const rings = BAD.flat().filter(f => f.g === 'poly').flatMap(f => f.c.map(p => p[0])).map(r => ({r, b: [Math.min(...r.map(p => p[0])), Math.min(...r.map(p => p[1])), Math.max(...r.map(p => p[0])), Math.max(...r.map(p => p[1]))]})).filter(q => q.b[2] >= X0 && q.b[0] <= X0 + NX && q.b[3] >= Y0 && q.b[1] <= Y0 + NY);
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++){ const x = X0 + i, y = Y0 + j, v = rings.some(q => x >= q.b[0] && x <= q.b[2] && y >= q.b[1] && y <= q.b[3] && inn(q.r, x, y)) ? 1 : 0; SUM[(j + 1) * W1 + i + 1] = v + SUM[j * W1 + i + 1] + SUM[(j + 1) * W1 + i] - SUM[j * W1 + i]; } }
/** Every metre of the footprint, and 2 m round it, is off the mapped exclusions. */
const clean = (x, y, m) => { const i0 = Math.floor(x - m.w / 2 - 2 - X0), i1 = Math.ceil(x + m.w / 2 + 2 - X0) + 1, j0 = Math.floor(y - m.d / 2 - 2 - Y0), j1 = Math.ceil(y + m.d / 2 + 2 - Y0) + 1; return i0 >= 0 && j0 >= 0 && i1 <= NX && j1 <= NY && SUM[j1 * W1 + i1] - SUM[j0 * W1 + i1] - SUM[j1 * W1 + i0] + SUM[j0 * W1 + i0] === 0; };
const terr = (x, y) => T.vision[T.layers.territories.findIndex(f => inLayer([f], x, y))];
export function sites(){
  const C = read('../../../twin/data/concept-sites.json').sites, P = read('../../../twin/data/placements.json').placements.filter(r => r.site && !/^s-l72-/.test(r.site.id));
  const taken = [...C.map(s => ({x: s.x, y: s.y, w: Math.hypot(s.w, s.d), d: Math.hypot(s.w, s.d)})), ...P.map(r => ({x: r.site.x, y: r.site.y, w: Math.hypot(...r.footprint), d: Math.hypot(...r.footprint)}))], out = []; let hub = null;
  const gap = (a, b, g) => Math.abs(a.x - b.x) < (a.w + b.w) / 2 + g && Math.abs(a.y - b.y) < (a.d + b.d) / 2 + g;
  for (const id of ORDER){ const m = R[id], W = Math.max(m.w, m.d), row = {type: 'masterwork', footprint: [m.w, m.d], height: m.top}, L = [];
    for (let x = 5150; x <= 5790; x += 2) for (let y = 2100; y <= 2700; y += 2){ const b = {x, y, w: m.w, d: m.d};
      if (!clean(x, y, m) || clearance(T, x, y, W) < 20 || taken.some(t => gap(b, t, 5)) || out.some(t => gap(b, t, 12))) continue;
      let lo = 1e9, hi = -1e9; for (let u = 0; u <= 6; u++) for (let v = 0; v <= 6; v++){ const z = h(x + (u / 6 - .5) * m.w, y + (v / 6 - .5) * m.d); lo = Math.min(lo, z); hi = Math.max(hi, z); }
      L.push({x, y, relief: hi - lo, cost: (hi - lo) * 9 + (hub ? Math.hypot(x - hub.x, y - hub.y) * .35 + Math.abs(h(x, y) - hub.z) * 1.2 : 0)}); }
    L.sort((a, b) => a.cost - b.cost || a.x - b.x || a.y - b.y); let best = null;
    for (const c of L){ const t = terr(c.x, c.y); if (!t || 'GK'.includes(t.letter)) continue; const k = checkSite(T, h, c.x, c.y, W, row, () => true); const f = (k.screen || []).filter(q => q[1] === 'fail').map(q => q[0]); if (!k.screen || k.archaeology || k.clear < 20 || f.some(n => n !== 'Height 25 ft')) continue; best = {c, t, k, f}; break; }
    if (!best) throw Error(id + ' has no site'); const {c, t, k, f} = best; if (!hub) hub = {x: c.x, y: c.y, z: h(c.x, c.y)};
    out.push({asset_id: id, x: c.x, y: c.y, w: m.w, d: m.d, h: m.top, territory: t.letter, territory_name: t.name, elevation_m: +h(c.x, c.y).toFixed(1), relief_m: +c.relief.toFixed(1), clear_m: Math.round(k.clear), archaeology: k.archaeology, from_temple_m: Math.round(Math.hypot(c.x - hub.x, c.y - hub.y)), fails: f, screen: k.screen}); }
  return {schema: 'l72-06-sites/1', status: 'Candidate sites found by script. Not surveyed, not approved, not permitted. The approved position of the Temple of Resonance is still open.', method: 'site_l72.mjs on site_l63.mjs checkSite; 2 m grid, every metre of ground under each building checked; mapped archaeology, landslide, habitat, floodplain and wetland avoided; territories G and K excluded', whole_campus: 'Searched on a 16 m grid: no spot on the ranch passes for the whole campus (172 x 298 m), the temple campus alone (172 x 188 m) or the Sanctuary District alone (128 x 110 m).', sites: out};
}
if (import.meta.url === `file://${process.argv[1]}`){ const r = sites(); for (const s of r.sites) console.log(s.asset_id, s.territory, s.x, s.y, 'z' + s.elevation_m, 'relief', s.relief_m, 'clear', s.clear_m, 'from temple', s.from_temple_m, 'arch', s.archaeology, s.fails.join()); if (process.argv.includes('--write')) fs.writeFileSync(at('./sites-l72.json'), JSON.stringify(r, null, 1) + '\n'); }
