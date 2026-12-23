// M5: every Lemuria Worlds page of a building has an address on this map, and the switch and Places sheet can be opened by link.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {worldsPath, findByWorlds, switchFromQuery} from '../twin/collection.mjs';

const rows = JSON.parse(readFileSync(new URL('../twin/data/placements.json', import.meta.url))).placements;
const items = rows.map((r,i)=>({id:'x'+i, ids:[(r.ids||[r.site?.id])[0]], worlds:worldsPath(r)}));

test('every placed model knows its Worlds page', ()=>{
  const missing = rows.filter(r=>!worldsPath(r)).map(r=>r.file);
  assert.deepEqual(missing, []);
});
test('the three village models get the village page form', ()=>{
  const v = rows.filter(r=>/village-\d+-/.test(r.file)).map(worldsPath).sort();
  assert.deepEqual(v, ['/worlds/village?building=farm-stand','/worlds/village?building=shop-row','/worlds/village?building=visitor-centre']);
});
test('a Worlds page, written any of the usual ways, finds its building', ()=>{
  for (const w of ['/worlds/residences?residence=oak-court','https://worlds.lemuria.life/worlds/residences?residence=oak-court',
    'https://lemuria-worlds.vercel.app/worlds/residences/?residence=Oak-Court','/worlds/masterworks?space=temple-of-sound'])
    assert.ok(findByWorlds(items, w), w);
  assert.equal(findByWorlds(items,'/worlds/residences?residence=oak-court').ids[0], 'b003');
});
test('anything else finds nothing', ()=>{
  for (const w of [null, '', '/portal/land', '/worlds/residences?residence=nope', 'javascript:alert(1)', 'x'.repeat(300)])
    assert.equal(findByWorlds(items, w), null);
});
test('the switch by link', ()=>{
  assert.equal(switchFromQuery('today',4), 0); assert.equal(switchFromQuery('vision',4), 3);
  assert.equal(switchFromQuery('phase1',4), -1); assert.equal(switchFromQuery(null,4), -1);
});
