// Writes manifest-l66-04.json from the built specs, the site record and the texts. --write saves it and adds the texts to each spec;
// --place also writes the ten rows of twin/data/placements.json and links the L63-SA-01 block to its model.
import fs from 'node:fs'; import {createHash} from 'node:crypto';
const at = f => new URL(f, import.meta.url), read = f => JSON.parse(fs.readFileSync(at(f), 'utf8')), sha = f => createHash('sha256').update(fs.readFileSync(at(f))).digest('hex');
const TEXT = read('source/texts_l66.json'), SITES = read('sites-l66-04.json').sites, r1 = v => Math.round(v * 10) / 10;
export const ORDER = ['temple-of-sound', 'central-sanctuary', 'meditation-pavilions', 'mountain-observation', 'water-garden', 'amphitheatre', 'gathering-sanctuary', 'botanical-labyrinth', 'celestial-pavilion', 'geometry-trail'];
export const HELD = [
  {id: 'L66-MW-01', name: 'Temple of the White Buffalo', status: 'held', why: 'White Buffalo Calf Woman and the pipe belong to the Lakota and related nations. No written permission is on record here, so no form, image or model is shown.'},
  {id: 'L66-MW-03', name: 'Indigenous Wisdom Center', status: 'held', why: 'Its purpose, name, content and form are for the nations concerned to decide, starting with the Chumash, whose homeland this is. No partner is on record here, so nothing is designed.'}];
export function build(){
  return {schema: 'l66-04-manifest/1', status: 'Concept designs. Not surveyed, not engineered, not permitted, not built. Sites are candidates found by script.', frame: 'metres, +Y up, +Z front (true south), origin at grade', held: HELD,
    spaces: ORDER.map(slug => { const p = read(`concepts/${slug}/spec.json`), s = SITES.find(x => x.asset_id === p.asset_id), f = n => ({file: `concepts/${slug}/${n}`, sha256: sha(`concepts/${slug}/${n}`), bytes: fs.statSync(at(`concepts/${slug}/${n}`)).size});
      return {id: p.asset_id, slug, name: p.name, origin: p.origin, origin_note: p.origin_note, ...TEXT[slug], extent_m: p.summary.extent_m, top_m: p.summary.top_m, seats: p.summary.seats_counted, rooms: p.summary.rooms.map(({name, area_m2, note}) => ({name, area_m2, note})), acoustics: p.acoustics,
        site: {territory: s.territory_name, x: s.x, y: s.y, elevation_m: s.elevation_m, slope_pct: s.slope_pct, archaeology_sensitive: s.archaeology, sunrise: s.sunrise}, skyline: s.skyline.map(r1), triangles: [p.model.lod0.triangles, p.model.lod1.triangles], draws: [p.model.lod0.draws, p.model.lod1.draws], lod0: f(slug + '.glb'), lod1: f(slug + '-lod1.glb'), plan: f('plan.svg'), section: f('section.svg')}; })}; }
export function rows(M){ return M.spaces.map(m => { const s = SITES.find(x => x.asset_id === m.id), k = '../docs/master-plan/l66-04/';
  return {site: {id: 's-' + m.id.toLowerCase(), x: s.x, y: s.y, rot: 0, territory: s.territory, territory_name: s.territory_name, scenario: 'phase1',
      why: `${s.why} Found by script (docs/master-plan/l66-04/site_l66.mjs): no mapped rule failed, ${s.clear_m} m clear of the nearest twin building, ${s.slope_pct}% average ground and ${s.steepest_pct}% at its steepest.${s.archaeology ? ' Mapped as archaeologically sensitive: survey and tribal consultation before any siting.' : ''} No survey, no approval and no assigned place.`},
    type: 'masterwork', model: `${m.id} ${m.slug}`, name: m.name, file: k + m.lod0.file, far: k + m.lod1.file, worlds: 'https://worlds.lemuria.life/worlds/masterworks?space=' + m.slug, footprint: [s.w, s.d], near_on_approach: true, height: Math.ceil(m.top_m * 10) / 10, turn: 0, label: 'Concept', source: 'L66-04 sacred architecture and geometric masterworks (docs/master-plan/l66-04), conceptual'}; }); }
if (process.argv.includes('--write')){
  for (const slug of ORDER){ const f = `concepts/${slug}/spec.json`, p = read(f); p.concept = TEXT[slug]; fs.writeFileSync(at(f), JSON.stringify(p, null, 1) + '\n'); }
  const M = build(); fs.writeFileSync(at('manifest-l66-04.json'), JSON.stringify(M, null, 1) + '\n'); console.log(M.spaces.length, 'spaces,', M.held.length, 'held');
  if (process.argv.includes('--place')){
    const D = '../../../twin/data/', P = read(D + 'placements.json'), C = read(D + 'concept-sites.json'), live = new Set(P.placements.filter(r => r.walkable).map(r => r.model)), R = rows(M).map(r => live.has(r.model) ? {...r, walkable: true} : r);
    P.placements = [...P.placements.filter(r => !/^s-l66-mw-/.test(r.site?.id || '')), ...R]; fs.writeFileSync(at(D + 'placements.json'), JSON.stringify(P, null, 1) + '\n');
    const raw = fs.readFileSync(at(D + 'concept-sites.json'), 'utf8'); if (!C.sites.find(s => s.asset_id === 'L63-SA-01').model_site){ const next = raw.replace(/("id": "c-l63-sa-01",)(\s*)/, '$1$2"model_site": "s-l66-mw-04",$2'); if (next === raw) throw Error('SA-01 row not found'); fs.writeFileSync(at(D + 'concept-sites.json'), next); }
    console.log(R.length, 'rows placed'); } }
