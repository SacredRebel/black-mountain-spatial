// M2: the Places collection over the real records of twin.json, placements.json and concept-sites.json.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildCollection, filterCollection, kindOf, districts, lineOf, thumbOf, KINDS} from '../twin/collection.mjs';
const read = p => JSON.parse(fs.readFileSync(new URL('../twin/data/'+p, import.meta.url), 'utf8'));
const T = read('twin.json'), {placements} = read('placements.json'), {sites} = read('concept-sites.json');
const SCN = T.scenarios.map(s => s.id);
// the records as the page holds them once its models are placed
const byId = new Map(T.buildings.map(b => [b.id, {...b}]));
const recs = [...byId.values()];
for (const row of placements){ for (const id of row.ids||[]) if (byId.has(id) && !byId.get(id).ground) byId.get(id).model = {row};
  if (row.site){ const s=row.site; recs.push({id:s.id, type:row.type, label:row.name, territory:s.territory, territory_name:s.territory_name, scenario:s.scenario, x:s.x, y:s.y, site:true, model:{row}}); } }
const modelSites = new Set(placements.filter(r=>r.site).map(r=>r.site.id));
for (const s of sites) if (!s.model_site || !modelSites.has(s.model_site)) recs.push({id:s.id, type:'concept', label:s.name, territory:s.territory, territory_name:s.territory_name, scenario:'phase1', x:s.x, y:s.y, concept:s, model:{row:{}}});
const items = buildCollection(recs, SCN);

test('every one of the 128 real buildings is in the collection, once', () => {
  const real = recs.filter(b => b.model?.row?.model && !b.concept && !b.ground);
  assert.equal(real.length, 128);
  const ids = items.flatMap(i => i.ids);
  for (const b of real) assert.equal(ids.filter(id => id===b.id).length, 1, b.id);
  assert.equal(items.filter(i => i.modelled).length, 128);
});
test('nothing on the land is lost: every record is an entry or inside a counted group', () => {
  const ids = new Set(items.flatMap(i => i.ids));
  for (const b of recs) if (!b.ground) assert.ok(ids.has(b.id), b.id);
  for (const i of items) assert.equal(i.count, i.ids.length);
});
test('every entry has a kind from the seven and a district', () => {
  const kinds = new Set(KINDS.map(k => k[0]));
  for (const i of items){ assert.ok(kinds.has(i.kind), i.id+' '+i.kind); assert.match(i.district, /^[A-R]$/, i.id); }
  for (const [k] of KINDS) assert.ok(items.some(i => i.kind===k), 'no '+k);
});
test('Today shows nothing planned; Vision shows everything', () => {
  assert.equal(filterCollection(items, {phase:0}).length, items.filter(i=>i.phase===0).length);
  assert.ok(filterCollection(items, {phase:0}).every(i => i.phase===0));
  assert.equal(filterCollection(items, {phase:SCN.length-1}).length, items.length);
  assert.equal(filterCollection(items, {phase:0, query:'temple'}).length, 0);
});
test('search, kind and district narrow the list', () => {
  const v = SCN.length-1;
  assert.ok(filterCollection(items, {phase:v, query:'temple of sound'}).some(i => /Temple of Sound/.test(i.name)));
  assert.ok(filterCollection(items, {phase:v, kind:'farm'}).every(i => i.kind==='farm'));
  assert.ok(filterCollection(items, {phase:v, district:'A'}).every(i => i.district==='A'));
  assert.ok(districts(items).length >= 15);
});
test('names lose their codes, lines read plainly, pictures have one address per model', () => {
  for (const i of items){ assert.doesNotMatch(i.name, /\(L6\d-/); assert.ok(lineOf(i).length < 70, lineOf(i)); }
  assert.equal(thumbOf('L66-MW-02 temple-of-sound'), 'data/thumbs/l66-mw-02-temple-of-sound.webp');
  const cluster = items.find(i => i.count > 10); assert.ok(cluster, 'repeated blocks are grouped'); assert.match(lineOf(cluster), /of them/);
});
test('the kind of a concept model follows its code', () => {
  assert.equal(kindOf({type:'concept', model:{row:{name:'Seed Vault (L63-AG-01)'}}}), 'farm');
  assert.equal(kindOf({type:'concept', model:{row:{name:'Thermal Bath House (L63-WR-01)'}}}), 'wellness');
  assert.equal(kindOf({type:'masterwork'}), 'sacred');
});

// L81-02: local walk meshes are not the same as an approved or published Worlds handoff.
test('the twelve L72 sacred concepts are discoverable and classified as locally walkable in Vision', () => {
  const district = items.filter(i => /^s-l72-/.test(i.id));
  assert.equal(district.length,12);
  assert.ok(district.every(i=>i.walk && i.modelled && i.kind==='sacred'));
  assert.equal(filterCollection(items,{phase:0,query:'temple of resonance'}).length,0);
  assert.equal(filterCollection(items,{phase:SCN.length-1,query:'temple of resonance'}).filter(i=>i.id==='s-l72-grand-temple').length,1);
  assert.ok(!items.some(i=>/white buffalo|indigenous wisdom/i.test(i.name)));
});
