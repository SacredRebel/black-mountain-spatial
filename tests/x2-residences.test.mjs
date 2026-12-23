// X2: nine of Mark's sacred residences stand on the map in place of their blocks; the two that are not ready do not.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {kindOf} from '../twin/collection.mjs';
const at = p => new URL('../' + p, import.meta.url), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const L = 'docs/master-plan/l70-residences/', {placements} = read('twin/data/placements.json'), {sites} = read('twin/data/concept-sites.json'), made = read(L + 'manifest.json'), rows = read(L + 'proposed-placements.json').placements;
const READY = ['02', '03', '04', '06', '07', '08', '09', '10', '11'].map(n => 'L63-SG-' + n), WAITING = ['L63-SG-05', 'L63-SG-12'];

test('the nine rows are on the map exactly as Mark proposed them, and each one replaces its block', () => {
  assert.deepEqual(rows.map(r => r.site.id.slice(2).toUpperCase()), READY);
  for (const r of rows){ assert.deepEqual(placements.filter(p => p.site?.id === r.site.id), [r]); assert.equal(sites.find(s => 's-' + s.asset_id.toLowerCase() === r.site.id).model_site, r.site.id); assert.equal(r.walkable, true); assert.equal(kindOf({type: r.type, model: {row: r}}), 'homes'); }
});
test('Vesica House and the Spiral Ramp Observatory keep their blocks and have no row', () => {
  for (const id of WAITING){ assert.ok(!placements.some(p => p.site?.id === 's-' + id.toLowerCase() || p.model?.includes(id.toLowerCase())), id); assert.equal(sites.find(s => s.asset_id === id).model_site, undefined); }
});
test('the delivered models are the ones the manifest names, near and far, and each has a picture for its card', () => {
  for (const h of made.homes) for (const f of h.files) assert.equal(createHash('sha256').update(fs.readFileSync(at(L + f.file))).digest('hex'), f.sha256, f.file);
  for (const r of rows) assert.ok(fs.existsSync(at('twin/data/thumbs/' + r.model + '.webp')), r.model);
});
