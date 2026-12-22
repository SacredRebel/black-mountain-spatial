// L63-06: a candidate site on the twin for L63-SG-01 Octave Hearth House (23.4 m square over its plinth). No twin
// building spot is that size (the territory-A estate spots are 24 x 15 m), so this searches the ground around the
// territory-A estates on a 5 m grid and keeps spots that are off mapped landslide and critical habitat, at least
// 20 m clear of every twin building, and fail none of the mapped rules in twin/placements.mjs (real terrain).
// It suggests; it does not place. Usage: node docs/master-plan/l63/site_l63.mjs
import fs from 'node:fs';
import {screen, footprint} from '../../../twin/placements.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';

const inRing = (r, x, y) => { let inn = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++){ const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inn = !inn; } return inn; };
export const inLayer = (layer, x, y) => layer.some(f => f.g === 'poly' && f.c.some(p => inRing(p[0], x, y)));
/** Clear distance from a square of side `w` at (x, y) to the nearest twin building (by its half-diagonal). */
export const clearance = (T, x, y, w) => Math.min(...T.buildings.map(o => Math.hypot(o.x - x, o.y - y) - Math.hypot(o.w, o.d) / 2 - w / Math.SQRT2));
export const nearestBuilding = (T, x, y) => T.buildings.reduce((m, o) => Math.hypot(o.x - x, o.y - y) < Math.hypot(m.x - x, m.y - y) ? o : m);

/** Hard exclusions and the rule screen for one square site; returns {ok, why, screen}.
 *  `within(x, y)` says where to look; by default among the territory-A estates (SG-01). */
export function checkSite(T, heightAt, x, y, w, row, within = (px, py) => nearestBuilding(T, px, py).territory === 'A'){
  const L = T.layers, b = {x, y, rot: 0, type: row.type}, P = footprint(b, w, w);
  if (!within(x, y)) return {ok: false, why: 'not among the territory-A estates'};
  if (P.concat([[x, y]]).some(([px, py]) => inLayer(L.landslides, px, py))) return {ok: false, why: 'on a mapped landslide or liquefaction zone'};
  if (P.concat([[x, y]]).some(([px, py]) => inLayer(L.critical_habitat, px, py))) return {ok: false, why: 'in mapped critical habitat'};
  if (clearance(T, x, y, w) < 0) return {ok: false, why: 'overlaps a twin building'};
  const s = screen(T, b, row, heightAt);
  return {ok: !s.some(r => r[1] === 'fail'), why: s.filter(r => r[1] === 'fail').map(r => r[0]).join(', '), screen: s,
    archaeology: P.some(([px, py]) => inLayer(L.archaeology, px, py)), clear: clearance(T, x, y, w)};
}

if (import.meta.url === `file://${process.argv[1]}`){
  const T = JSON.parse(fs.readFileSync(new URL('../../../twin/data/twin.json', import.meta.url), 'utf8')), h = readTerrain(T);
  const row = {type: 'estate_home', footprint: [23.4, 23.4], height: 9.3}, out = [];
  for (let x = 5350; x <= 5900; x += 5) for (let y = 2800; y <= 3500; y += 5){
    const r = checkSite(T, h, x, y, 23.4, row);
    if (r.ok && r.clear >= 20) out.push({x, y, clear: +r.clear.toFixed(1), slope: r.screen.find(q => q[0].startsWith('Ground slope'))[2], archaeology: r.archaeology});
  }
  out.sort((a, b) => parseInt(a.slope.match(/\d+/)) - parseInt(b.slope.match(/\d+/)) || b.clear - a.clear);
  console.log(out.length + ' candidate sites; the flattest:');
  for (const o of out.slice(0, 8)) console.log(JSON.stringify(o));
}
