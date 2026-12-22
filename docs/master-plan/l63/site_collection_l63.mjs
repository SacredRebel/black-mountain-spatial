// L63-06 collection on the map: a candidate site for every concept in collection-l63.json, by the SG-01 method
// (site_l63.mjs checkSite on the real 10 m terrain), inside the program territory Mark gave each concept.
// For each territory: an 8 m grid (then 4 m) inside its mapped polygon, nearest the twin building of the kind Mark's
// `nearest_registered` names (else the territory centre) first; a concept takes the first
// spot that is on the ranch, off landslide and critical habitat, out of floodplain and wetlands, 30 ft from roads
// and parcel lines, off fault traces, on gentle ground (steepest under the footprint at most 15%, else 25%, else under the county's 33.3% line),
// at least 20 m clear of every twin building and clear of the other concepts by its own size plus 8 m.
// The height rule is shown on the card but does not move a site: it is about the design, not the land.
// A territory with no spot that passes for a concept (M, N and O are almost all mapped landslide) leaves it on the
// nearest territory that passes, with the reason on its card.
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
const grids = new Map(), slid = [T.layers.landslides];
function gridOf(L, step){ // every `step` m inside the territory's mapped polygon and off mapped landslide (checkSite would refuse it)
  const key = L + step; if (grids.has(key)) return grids.get(key);
  const poly = terr(L), ring = poly[0].c.flatMap(p => p[0]), xs = ring.map(p => p[0]), ys = ring.map(p => p[1]), g = []; let n = 0;
  for (let x = Math.min(...xs); x <= Math.max(...xs); x += step) for (let y = Math.min(...ys); y <= Math.max(...ys); y += step)
    if (inLayer(poly, x, y)){ n++; if (!inLayer(slid[0], x, y)) g.push([Math.round(x), Math.round(y)]); }
  g.slid = 1 - g.length / n; grids.set(key, g); return g; }
// Mark's nearest_registered -> the twin building type that stands for it on the map (the named estates are unplaced designs)
const NEAR = [['Earth Village pods', 'pod_home'], ['Farmworker homes', 'farmworker'], ['Market farm greenhouses', 'greenhouse'], ['Retreat lodge', 'lodge'],
  ['Healing gardens', 'garden'], ['Research and demonstration shed', 'research'], ['Chalets / ridge retreat', 'chalet'], ['Retreat resort spa', 'spa'],
  ['Retreat center cabins', 'cabin'], ['Healing campus pavilions', 'pavilion'], ['Partner campus hall', 'partner_hall'], ['Retreat center hall', 'retreat_hall'],
  ['Healing campus kitchen hall', 'kitchen_hall'], ['Market barn', 'barn'], ['Pond boathouse', 'boathouse']];
export function anchorOf(c, L){ // the twin building of its kind inside the territory, else the nearest one to its centre; null when none is on the map
  const t = NEAR.find(([n]) => c.nearest_registered.startsWith(n))?.[1], v = T.vision.find(q => q.letter === L), poly = terr(L);
  const bs = T.buildings.filter(b => b.type === t).sort((a, b) => (inLayer(poly, b.x, b.y) ? 0 : 1) - (inLayer(poly, a.x, a.y) ? 0 : 1) || Math.hypot(a.x - v.x, a.y - v.y) - Math.hypot(b.x - v.x, b.y - v.y));
  return bs[0] ? {id: bs[0].id, label: bs[0].label, x: bs[0].x, y: bs[0].y} : null; }
export const EARLY = c => c.summary.rooms <= 1;          // shelters, decks, viewpoints: drawn as early concepts

export function siteCollection(){
  const placed = P.map(r => ({x: r.site.x, y: r.site.y, s: Math.max(...r.footprint), id: r.site.id, asset: 'L63-SG-01'}));
  const out = [], missed = [];
  for (const L of [...new Set(C.map(c => c.territory))]){
    const v = T.vision.find(q => q.letter === L);
    for (const c of C.filter(q => q.territory === L && !placed.some(p => p.asset === q.asset_id)).sort((a, b) => side(b) - side(a))){
      const w = side(c), row = {type: 'concept', footprint: [w, w], height: c.summary.height_m}, near = anchorOf(c, L), to = near || v;
      // its own territory first; with no open land there, the nearest territory that hosts the same kind of concept, then any nearest
      const same = new Set(C.filter(q => q.category === c.category).map(q => q.territory)), order = [L, ...T.vision.filter(q => q.letter !== L)
        .sort((a, b) => (same.has(b.letter) - same.has(a.letter)) || Math.hypot(a.x - v.x, a.y - v.y) - Math.hypot(b.x - v.x, b.y - v.y)).map(q => q.letter)];
      let hit = null;
      for (const at of order){ const poly = terr(at), u = T.vision.find(q => q.letter === at), o = at === L ? to : u;
      for (const step of at === L ? [8, 4] : [8]){ const grid = gridOf(at, step).slice().sort((a, b) => Math.hypot(a[0] - o.x, a[1] - o.y) - Math.hypot(b[0] - o.x, b[1] - o.y));
      for (const lim of at === L ? [15, 25, 33] : [15, 25]){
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
      if (hit) break; }
      if (!hit){ missed.push(c.asset_id); console.error(L, c.asset_id, 'no site'); continue; }
      console.error(L, '->', hit.at, c.asset_id, hit.x, hit.y, steep(hit.k) + '%');
      const {x, y, k, at, u} = hit, [ew, ed] = c.summary.extent_m, moved = at !== L, by = !moved && near, g = gridOf(L, 8);
      placed.push({x, y, s: w, asset: c.asset_id});
      out.push({id: 'c-' + c.asset_id.toLowerCase(), asset_id: c.asset_id, name: c.name, category: c.category, territory: at, territory_name: u.name, ...(moved ? {asked_territory: L} : {}),
        x, y, rot: 0, w: ew, d: ed, h: c.summary.height_m, levels: c.summary.levels, rooms: c.summary.rooms, early: EARLY(c), folder: c.folder, near: c.nearest_registered,
        ...(by ? {near_on_map: {id: near.id, label: near.label, m: Math.round(Math.hypot(x - near.x, y - near.y))}} : {}),
        slope: steep(k), clear: Math.round(k.clear), archaeology: k.archaeology,
        height_rule: k.screen.find(r => r[0] === 'Height 25 ft').slice(1),
        why: `${moved ? `${v.name} (${L}), its program territory, has no spot that passes the land checks for its ${Math.round(w)} m footprint${g.slid > .5 ? ` (${Math.round(g.slid * 100)}% of it is mapped landslide or liquefaction zone)` : ''}, so it sits with the ${u.name}. ` : ''}${by ? `Nearest open spot to the twin's ${near.label.toLowerCase()} (${Math.round(Math.hypot(x - near.x, y - near.y))} m), the kind of building it relates to (${c.nearest_registered}),` : `Nearest open spot to the ${u.name} centre (${Math.round(Math.hypot(x - u.x, y - u.y))} m)`} inside the ${u.name} that the land checks allow: on the ranch, off mapped landslide and critical habitat, out of floodplain and wetlands, 30 ft from roads and parcel lines, steepest ground ${steep(k)}%, ${Math.round(k.clear)} m clear of every twin building and clear of the other concepts.${k.archaeology ? ' Mapped as archaeologically sensitive: survey and review before any siting.' : ''}`});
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
