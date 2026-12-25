// L72-06: the map rows for the twelve buildings, from models-l72.json and sites-l72.json. Usage: node docs/master-plan/l72-06/manifest_l72.mjs --place
import fs from 'node:fs';
const at = p => new URL(p, import.meta.url), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const NAME = {'grand-temple': 'Temple of Resonance', 'lotus-court': 'Lotus Court', 'thermal-courts': 'Thermal Courts', 'secluded-pavilions': 'Secluded Pavilions', 'botanical-court': 'Botanical Court'};
export const nameOf = s => NAME[s] || s.split('-')[0].replace(/^./, c => c.toUpperCase()) + ' Chamber';
export function rows(){ const M = read('./models-l72.json').models, S = read('./sites-l72.json').sites, f = s => `../docs/master-plan/l72-06/concepts/${s}/${s}`;
  return S.map((s, i) => ({site: {id: 's-l72-' + s.asset_id, x: s.x, y: s.y, rot: 0, territory: s.territory, territory_name: s.territory_name, scenario: 'phase1',
      why: `${i ? `Stands with the Temple of Resonance, ${s.from_temple_m} m from it. ` : ''}The plan was drawn as one campus, but no single spot on the ranch passes the mapped rules for it, so each building stands on its own candidate site, found by script (docs/master-plan/l72-06/site_l72.mjs). ${s.fails.length ? `It breaks the mapped 25 ft height rule: ${Math.round(s.h / .3048)} ft as drawn. ` : 'No mapped rule failed. '}The ground falls ${s.relief_m} m across the footprint, so it needs grading. Outside the mapped archaeology layer, which is no substitute for a survey and tribal consultation. No survey, no approval and no assigned place.`},
    type: 'masterwork', model: `L72-06 ${s.asset_id}`, name: nameOf(s.asset_id), file: f(s.asset_id) + '.glb', far: f(s.asset_id) + '-lod1.glb', worlds: `https://worlds.lemuria.life/worlds/resonance?space=${s.asset_id}`,
    footprint: [M[s.asset_id].w, M[s.asset_id].d], near_on_approach: true, walk: ['../docs/master-plan/l72-06/walk-l72.json', s.asset_id], height: M[s.asset_id].top, turn: 0, label: 'Concept', source: 'L72-06 Temple of Resonance and Sanctuary District (docs/master-plan/l72-06), conceptual', ...(s.fails.length ? {fails: s.fails} : {})})); }
if (import.meta.url === `file://${process.argv[1]}` && process.argv.includes('--place')){ const p = at('../../../twin/data/placements.json'); let text = fs.readFileSync(p, 'utf8');
  // Text edit: the other rows keep their exact bytes. Our rows are always the last ones.
  const cut = text.search(/,\n  \{\n   "site": \{\n    "id": "s-l72-/); text = cut < 0 ? text.replace(/\n \]\n\}\n?$/, '') : text.slice(0, cut);
  text += rows().map(r => ',\n' + JSON.stringify(r, null, 1).replace(/^/gm, '  ')).join('') + '\n ]\n}\n'; console.log(JSON.parse(text).placements.length, 'rows'); fs.writeFileSync(p, text); }
