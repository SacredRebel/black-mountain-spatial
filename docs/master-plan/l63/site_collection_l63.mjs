// L63-06 collection on the map: a candidate site for every concept in collection-l63.json, by the SG-01 method
// (site_l63.mjs checkSite on the real 10 m terrain), one village per territory Mark gave each concept.
// For each territory: an 8 m grid inside its mapped polygon, nearest its centre first; a concept takes the first
// spot that is on the ranch, off landslide and critical habitat, out of floodplain and wetlands, 30 ft from roads
// and parcel lines, off fault traces, on gentle ground (steepest under the footprint at most 15%, else 25%),
// at least 20 m clear of every twin building and clear of the other concepts by its own size plus 8 m.
// The height rule is shown on the card but does not move a site: it is about the design, not the land.
// It suggests; nothing is surveyed or permitted. Usage: node docs/master-plan/l63/site_collection_l63.mjs
import fs from 'node:fs';
import {checkSite, inLayer, clearance} from './site_l63.mjs';
import {readTerrain} from '../../../twin/terrain-heights.mjs';

const here = p => new URL(p, import.meta.url);
const T = JSON.parse(fs.readFileSync(here('../../../twin/data/twin.json'), 'utf8')), h = readTerrain(T);
const C = JSON.parse(fs.readFileSync(here('./collection-l63.json'), 'utf8')).concepts;
const P = JSON.parse(fs.readFileSync(here('../../../twin/data/placements.json'), 'utf8')).placements.filter(r => r.site);
const LAND = new Set(['Height 25 ft']);                    // not a land rule
const terr = L => [T.layers.territories[T.vision.findIndex(v => v.letter === L)]];
const steep = c => +c.screen.find(r => r[0].startsWith('Ground slope'))[2].match(/\d+/)[0];
const side = c => Math.max(...c.summary.extent_m);
const grids = new Map();
function gridOf(L){ // every 8 m inside the territory's mapped polygon, nearest its centre first
  if (grids.has(L)) return grids.get(L);
  const v = T.vision.find(q => q.letter === L), poly = terr(L), ring = poly[0].c.flatMap(p => p[0]), xs = ring.map(p => p[0]), ys = ring.map(p => p[1]), g = [];
  for (let x = Math.min(...xs); x <= Math.max(...xs); x += 8) for (let y = Math.min(...ys); y <= Math.max(...ys); y += 8)
    if (inLayer(poly, x, y)) g.push([Math.round(x), Math.round(y), Math.hypot(x - v.x, y - v.y)]);
  g.sort((a, b) => a[2] - b[2]); grids.set(L, g); return g; }
export const EARLY = c => c.summary.rooms <= 1;          // shelters, decks, viewpoints: drawn as early concepts

export function siteCollection(){
  const placed = P.map(r => ({x: r.site.x, y: r.site.y, s: Math.max(...r.footprint), id: r.site.id, asset: 'L63-SG-01'}));
  const out = [], missed = [];
  for (const L of [...new Set(C.map(c => c.territory))]){
    const v = T.vision.find(q => q.letter === L);
    for (const c of C.filter(q => q.territory === L && !placed.some(p => p.asset === q.asset_id)).sort((a, b) => side(b) - side(a))){
      const w = side(c), row = {type: 'concept', footprint: [w, w], height: c.summary.height_m};
      // its own territory first; with no open land there, the nearest territory that hosts the same kind of concept, then any nearest
      const same = new Set(C.filter(q => q.category === c.category).map(q => q.territory)), order = [L, ...T.vision.filter(q => q.letter !== L)
        .sort((a, b) => (same.has(b.letter) - same.has(a.letter)) || Math.hypot(a.x - v.x, a.y - v.y) - Math.hypot(b.x - v.x, b.y - v.y)).map(q => q.letter)];
      let hit = null;
      for (const at of order){ const poly = terr(at), u = T.vision.find(q => q.letter === at), grid = gridOf(at);
      for (const lim of [15, 25]){
        for (const [x, y] of grid){
          if (placed.some(p => Math.hypot(p.x - x, p.y - y) < (p.s + w) / Math.SQRT2 + 8)) continue;
          const g = Math.hypot(h(x + w / 2, y) - h(x - w / 2, y), h(x, y + w / 2) - h(x, y - w / 2)) / w * 100;   // quick look before the full screen
          if (g > lim || clearance(T, x, y, w) < 20) continue;
          const k = checkSite(T, h, x, y, w, row, (px, py) => inLayer(poly, px, py));
          if (!k.screen || k.screen.some(r => r[1] === 'fail' && !LAND.has(r[0])) || steep(k) > lim) continue;
          hit = {x, y, k, at, u}; break;
        }
        if (hit) break;
      }
      if (hit) break; }
      if (!hit){ missed.push(c.asset_id); console.error(L, c.asset_id, 'no site'); continue; }
      console.error(L, '->', hit.at, c.asset_id, hit.x, hit.y, steep(hit.k) + '%');
      const {x, y, k, at, u} = hit, [ew, ed] = c.summary.extent_m, moved = at !== L;
      placed.push({x, y, s: w, asset: c.asset_id});
      out.push({id: 'c-' + c.asset_id.toLowerCase(), asset_id: c.asset_id, name: c.name, category: c.category, territory: at, territory_name: u.name, ...(moved ? {asked_territory: L} : {}),
        x, y, rot: 0, w: ew, d: ed, h: c.summary.height_m, levels: c.summary.levels, rooms: c.summary.rooms, early: EARLY(c), folder: c.folder,
        slope: steep(k), clear: Math.round(k.clear), archaeology: k.archaeology,
        height_rule: k.screen.find(r => r[0] === 'Height 25 ft').slice(1),
        why: `${moved ? `${v.name} (${L}), its territory in the collection, has no open land for its ${Math.round(w)} m footprint, so it sits with the ${u.name}. ` : ''}Nearest open spot to the ${u.name} centre (${Math.round(Math.hypot(x - u.x, y - u.y))} m) that the land checks allow: on the ranch, off mapped landslide and critical habitat, out of floodplain and wetlands, 30 ft from roads and parcel lines, steepest ground ${steep(k)}%, ${Math.round(k.clear)} m clear of every twin building and clear of the other concepts.${k.archaeology ? ' Mapped as archaeologically sensitive: survey and review before any siting.' : ''}`});
    }
  }
  // SG-01 keeps Mark's own site and model (placements.json); it is listed here too so the map can draw its block if the model does not load
  for (const r of P){ const c = C.find(q => q.asset_id === 'L63-SG-01'), [w, d] = r.footprint, k = checkSite(T, h, r.site.x, r.site.y, Math.max(w, d), r);
    out.push({id: 'c-l63-sg-01', model_site: r.site.id, asset_id: c.asset_id, name: c.name, category: c.category, territory: r.site.territory, territory_name: r.site.territory_name,
      x: r.site.x, y: r.site.y, rot: r.site.rot, w, d, h: r.height, levels: c.summary.levels, rooms: c.summary.rooms, early: EARLY(c), folder: c.folder,
      slope: steep(k), clear: Math.round(k.clear), archaeology: k.archaeology, height_rule: k.screen.find(q => q[0] === 'Height 25 ft').slice(1), why: r.site.why}); }
  return {out, missed};
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith('site_collection_l63.mjs')){
  const {out, missed} = siteCollection();
  const doc = {schema: 'bmr-concept-sites/1', source: 'docs/master-plan/l63/collection-l63.json (L63-06)', method: 'docs/master-plan/l63/site_collection_l63.mjs on site_l63.mjs checkSite',
    status: 'Concept · candidate site · not surveyed, not permitted', count: out.length, model_sites: 'L63-SG-01 is on Mark\'s own site with its model (twin/data/placements.json); its row here is the block shown if the model does not load', missed, sites: out};
  fs.writeFileSync(here('../../../twin/data/concept-sites.json'), JSON.stringify(doc, null, 1) + '\n');
  console.log(out.length + ' sited, missed: ' + (missed.join(', ') || 'none'));
}
