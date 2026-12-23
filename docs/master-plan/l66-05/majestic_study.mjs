// L66-05: can the 100-acre, ten-stage Majestic Studios ambition stand on the land the project assigns to it?
// Reads only the map's own data. Every stage is the drawn stage B (44 x 32 m). A pass is a fit on paper: not a siting,
// a permit or a design. Usage: node docs/master-plan/l66-05/majestic_study.mjs   writes majestic-study.json and .svg
import fs from 'node:fs';
import {screen, footprint} from '../../../twin/placements.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';
import {inLayer} from '../l63/site_l63.mjs';
const T = JSON.parse(fs.readFileSync(new URL('../../../twin/data/twin.json', import.meta.url), 'utf8')), h = readTerrain(T), ACRE = 4046.856, W = 44, D = 32, GAP = 20;
const F = T.layers.territories[T.vision.findIndex(v => v.letter === 'F')], ring = F.c[0][0], area = r => Math.abs(r.reduce((a, [x, y], i) => { const [p, q] = r[(i + 1) % r.length]; return a + x * q - p * y; }, 0)) / 2;
const inF = (x, y) => inLayer([F], x, y), mine = T.buildings.filter(b => b.territory === 'F'), stages = mine.filter(b => b.type === 'stage'), rest = mine.filter(b => b.type !== 'stage');
const box = b => ({x: b.x, y: b.y, rot: b.rot, w: b.w, d: b.d}), corners = b => footprint(b, b.w, b.d);
const axes = b => [[Math.cos(b.rot), Math.sin(b.rot)], [-Math.sin(b.rot), Math.cos(b.rot)]];
const apart = (a, b, gap) => [...axes(a), ...axes(b)].some(([u, v]) => { const p = corners(a).map(q => q[0] * u + q[1] * v), r = corners(b).map(q => q[0] * u + q[1] * v); return Math.min(...p) - Math.max(...r) >= gap || Math.min(...r) - Math.max(...p) >= gap; });
const xs = ring.map(p => p[0]), ys = ring.map(p => p[1]), all = T.buildings.map(box), row = {type: 'stage', footprint: [W, D], height: 14.4}, rot = stages[0].rot;
const free = (x, y) => { const s = {x, y, rot, w: W, d: D, type: 'stage'}; if (!corners(s).every(([p, q]) => inF(p, q))) return null;
  const bad = screen(T, s, row, h).filter(r => r[1] === 'fail').map(r => r[0]); return bad.every(n => n === 'Height 25 ft') ? s : null; };
// The six stages the map already shows stay where they are; more are added on the same grid while they clear everything.
const added = [], c = Math.cos(rot), n = Math.sin(rot), o = stages[0];
for (let v = -600; v <= 600; v += 4) for (let u = -600; u <= 600; u += 4) { const s = free(o.x + u * c - v * n, o.y + u * n + v * c); if (s && all.every(b => apart(s, b, GAP)) && added.every(b => apart(s, b, GAP))) added.push(s); }
added.sort((a, b) => Math.hypot(a.x - o.x, a.y - o.y) - Math.hypot(b.x - o.x, b.y - o.y));
const onSlide = b => corners(b).some(([p, q]) => inLayer(T.layers.landslides, p, q)), slides = stages.filter(b => onSlide(box(b))).length;
const four = added.slice(0, Math.max(0, 10 - stages.length)), fArea = F.c.reduce((a, p) => a + area(p[0]), 0) / ACRE;
const out = {status: 'Fit study on mapped data. Not a siting, design, permit or approval.', founder_ambition: {acres: 100, stages: 10}, sources: ['docs/program-allocation.md, row F', 'docs/master-plan/l58/concept-register-l58.json, concept 15 and RV-STUDIOS-SCALE', 'twin/data/twin.json'],
  territory_F_acres: +fArea.toFixed(1), shortfall_acres: +(100 - fArea).toFixed(1), stage_m: [W, D], stage_height_m: 14.4, gap_m: GAP, stages_on_map: stages.map(b => ({id: b.id, phase: b.phase ?? null, x: b.x, y: b.y})), room_for_more: added.length, stages_total_possible: stages.length + added.length,
  proposed_four: four.map(b => ({x: +b.x.toFixed(1), y: +b.y.toFixed(1), rot: b.rot})), ten_stages_floor_acres: +(10 * W * D / ACRE).toFixed(2), on_mapped_landslide_or_liquefaction_zone: {of_the_six_on_the_map: slides, of_the_four_more: four.filter(onSlide).length}, broken_rules: ['Every stage stands on a mapped landslide or liquefaction zone: geotechnical study before anything else', 'Height 25 ft (stage B is 14.4 m; the county exception stops at 35 ft)', 'A studio complex is not an Open Space use: General Plan amendment, rezone and SOAR vote'],
  finding: null};
out.finding = out.stages_total_possible >= 10 ? `Ten stages fit inside territory F with ${GAP} m between them; one hundred acres do not: the parcel is ${out.territory_F_acres} acres.` : `Only ${out.stages_total_possible} stages fit inside territory F with ${GAP} m between them, and the parcel is ${out.territory_F_acres} acres, not 100.`;
fs.writeFileSync(new URL('majestic-study.json', import.meta.url), JSON.stringify(out, null, 1) + '\n');
const x0 = Math.min(...xs) - 30, y1 = Math.max(...ys) + 30, VW = Math.max(...xs) - x0 + 30, VH = y1 - Math.min(...ys) + 30, P = pts => pts.map(([x, y]) => (x - x0).toFixed(1) + ',' + (y1 - y).toFixed(1)).join(' '), poly = (b, f, s, dash = '') => `<polygon points="${P(corners(b))}" fill="${f}" stroke="${s}" stroke-width="1.5"${dash}/>`;
const label = (b, t) => `<text x="${(b.x - x0).toFixed(1)}" y="${(y1 - b.y + 4).toFixed(1)}" text-anchor="middle" font-size="11" fill="#1d2b26">${t}</text>`;
fs.writeFileSync(new URL('majestic-study.svg', import.meta.url), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${VW.toFixed(0)} ${(VH + 70).toFixed(0)}" font-family="Helvetica,Arial,sans-serif"><rect width="100%" height="100%" fill="#f6f2e8"/>
<polygon points="${P(ring)}" fill="#e6ead6" stroke="#5b7350" stroke-width="2"/>${rest.map(b => poly(box(b), '#cfc7b2', '#7a715c') + label(b, b.type.replace('studio_', '')))  .join('')}${stages.map((b, i) => poly(box(b), '#c98f5a', '#6d451f') + label(b, i + 1)).join('')}${four.map((b, i) => poly(b, '#f3dcc3', '#a2612a', ' stroke-dasharray="5 4"') + label(b, stages.length + i + 1)).join('')}
<text x="14" y="${(VH + 22).toFixed(0)}" font-size="14" font-weight="700" fill="#1d2b26">Majestic Studios: ten stages on the ${out.territory_F_acres}-acre parcel</text><text x="14" y="${(VH + 42).toFixed(0)}" font-size="11" fill="#1d2b26">Solid: the six stages the map shows. Dashed: room for four more, ${GAP} m apart. North is up.</text><text x="14" y="${(VH + 58).toFixed(0)}" font-size="11" fill="#1d2b26">All ten stand on a mapped landslide or liquefaction zone. Fit study only: needs geotechnics, a rezone and a SOAR vote.</text></svg>\n`);
console.log(out.finding, 'more:', added.length, JSON.stringify(out.proposed_four));
