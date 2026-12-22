// L65: a candidate site on the twin for Oak Sanctuary with its pond garden (63.8 x 57.8 m; checked as a 63.8 m square).
// The same checks as L63-06 (../l63/site_l63.mjs): off mapped landslide and critical habitat, at least 20 m clear of every
// twin building, no mapped rule failed on the real terrain; and at least 5 m clear of every other concept on the map.
// Among the Founders Estates (territory A), the territory the registry gives Oak. It suggests; it does not place.
// Usage: node docs/master-plan/l65/site_oak.mjs
import fs from 'node:fs';
import {checkSite} from '../l63/site_l63.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';

const read = p => JSON.parse(fs.readFileSync(new URL(p, import.meta.url), 'utf8'));
const T = read('../../../twin/data/twin.json'), C = read('../../../twin/data/concept-sites.json').sites, h = readTerrain(T), w = 63.8, out = [];
for (let x = 5000; x <= 6200; x += 5) for (let y = 2200; y <= 3600; y += 5){
  const zs = []; for (let u = -2; u <= 2; u++) for (let v = -2; v <= 2; v++) zs.push(h(x + u * w / 4, y + v * w / 4));
  const falls = Math.max(...zs) - Math.min(...zs); if (falls > 9.5) continue;
  const r = checkSite(T, h, x, y, w, {type: 'estate_home', footprint: [w, w], height: 10.2}); if (!r.ok || r.clear < 20) continue;
  const concepts = Math.min(...C.map(c => Math.hypot(c.x - x, c.y - y) - Math.hypot(c.w, c.d) / 2 - w / 2)); if (concepts < 5) continue;
  out.push({x, y, falls: +falls.toFixed(1), steepest: +r.screen.find(q => q[0].startsWith('Ground slope'))[2].match(/\d+/)[0], clear: Math.round(r.clear), concepts: Math.round(concepts), archaeology: r.archaeology, north_minus_south: +(h(x, y + w / 2) - h(x, y - w / 2)).toFixed(1)});
}
out.sort((a, b) => a.steepest - b.steepest || a.falls - b.falls);
console.log(out.length + ' candidate sites; the gentlest:'); for (const o of out.slice(0, 8)) console.log(JSON.stringify(o));
