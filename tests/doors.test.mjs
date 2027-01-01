// The map follows the doors of the Sanctuary: the same record, the same rule, and nobody who has been somewhere is shut out.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {beenIn, GATEKEEPERS, isOpenDoor, KEEPERS, openDoors} from '../twin/menu/doors.mjs';
import {DOORS, WORLDS} from '../twin/menu/worlds.mjs';
import {oneAddress} from '../twin/worlds-transition.mjs';
const read = f => readFileSync(new URL('../' + f, import.meta.url), 'utf8'), adapter = read('twin/menu-map.mjs'), page = read('twin/index.html');
const store = (had = {}) => { const m = new Map(Object.entries(had)); return {getItem:k => m.get(k) ?? null, setItem:(k, v) => { m.set(k, v); }, key:i => [...m.keys()][i] ?? null, get length(){ return m.size; }}; };
test('one switch: every world open while the game is tested; behind the keepers a new player finds home and Future Earth open, and this land open for good', () => {
  const s = store(), was = GATEKEEPERS.on, open = () => WORLDS.map(w => w.id).filter(id => isOpenDoor(id, openDoors(undefined, s)));
  try { GATEKEEPERS.on = false; assert.deepEqual(open(), WORLDS.map(w => w.id)); GATEKEEPERS.on = true; assert.deepEqual(open(), ['sanctuary', 'future-earth']); } finally { GATEKEEPERS.on = was; } beenIn('black-mountain', s, new Date('2027-01-01T00:00:00Z')); beenIn('black-mountain', s); assert.equal(JSON.parse(s.getItem('lemuria-doors-v1')).open['black-mountain'], '2027-01-01T00:00:00.000Z'); assert.ok(openDoors(undefined, s).has('black-mountain')); });
test('old saves and earlier visits keep their doors', () => { assert.deepEqual([...openDoors(undefined, store({'lemuria:living-earth:v1:anybody':'{}', 'lemuria-shared-v1':'{"last":"sacred"}', 'playground:sanctuary-campaign:v1:x':'no'}))].sort(), ['living-earth', 'sacred']); });
test('every closed door has somebody to ask, and every way out of the map asks the same rule', () => {
  for (const id of DOORS) assert.match(KEEPERS[id], /^[A-Z][a-z]+$/, id); assert.match(adapter, /isOpen = id => !oneAddress\(\) \|\| isOpenDoor\(id, openDoors\(\)\)/); assert.match(adapter, /through = id => \{ if \(!isOpen\(id\)\) return toKeeper\(id\)/); assert.match(adapter, /from=black-mountain&keeper=/); assert.match(page, /if \(menu\?\.closed\?\.\(p\.id\)\) return;/); });
test('on an address of its own the map locks nothing', () => { assert.equal(oneAddress({protocol:'https:', pathname:'/twin/', origin:'https://a.example'}), null); assert.equal(oneAddress({protocol:'https:', pathname:'/black-mountain/twin/', origin:'https://a.example'}), 'https://a.example'); });
