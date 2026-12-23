// L66: a candidate site on the twin for the Lemuria Signature Estate (43.8 x 48.0 m house; checked as a 48 m square).
// Adapted from ../l65/site_oak.mjs. The same checks as L63-06 (../l63/site_l63.mjs): off mapped landslide and critical habitat, at least 20 m clear of every
// twin building, no mapped rule failed on the real terrain; and at least 5 m clear of every other concept on the map.
// Among the Founders Estates (territory A). D3 and D4 are open: it suggests a view context for the renders; it does not place.
// Usage: node docs/master-plan/l66/site_signature.mjs
import fs from 'node:fs';
import {checkSite} from '../l63/site_l63.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';

const read = p => JSON.parse(fs.readFileSync(new URL(p, import.meta.url), 'utf8'));
// concept-sites.json does not list Oak Sanctuary or L63-SG-01: they stand in placements.json with a site of their own.
const placed = read('../../../twin/data/placements.json').placements.filter(p => p.site).map(p => ({x: p.site.x, y: p.site.y, w: p.footprint[0], d: p.footprint[1]}));
const T = read('../../../twin/data/twin.json'), C = read('../../../twin/data/concept-sites.json').sites.concat(placed), h = readTerrain(T), w = 48, out = [];
for (let x = 5000; x <= 6200; x += 10) for (let y = 2200; y <= 3600; y += 10){
  const zs = []; for (let u = -2; u <= 2; u++) for (let v = -2; v <= 2; v++) zs.push(h(x + u * w / 4, y + v * w / 4));
  const falls = Math.max(...zs) - Math.min(...zs); if (falls > 9.5) continue;
  const r = checkSite(T, h, x, y, w, {type: 'estate_home', footprint: [w, w], height: 6.9}); if (!r.ok || r.clear < 20) continue;
  const concepts = Math.min(...C.map(c => Math.hypot(c.x - x, c.y - y) - Math.hypot(c.w, c.d) / 2 - w / 2)); if (concepts < 5) continue;
  out.push({x, y, falls: +falls.toFixed(1), steepest: +r.screen.find(q => q[0].startsWith('Ground slope'))[2].match(/\d+/)[0], clear: Math.round(r.clear), concepts: Math.round(concepts), archaeology: r.archaeology, north_minus_south: +(h(x, y + w / 2) - h(x, y - w / 2)).toFixed(1)});
}
out.sort((a, b) => a.steepest - b.steepest || a.falls - b.falls);
console.log(out.length + ' candidate sites; the gentlest:'); for (const o of out.slice(0, 8)) console.log(JSON.stringify(o));
