// The animals of the map: the kit is the same files as in Lemuria Worlds, the list is sound, and the switch and the trees answer. node --test tests/animals.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { KINDS } from '../twin/animals/kinds.mjs';
import { createHerd } from '../twin/animals/herd.mjs';

const at = p => new URL(p, import.meta.url), text = p => readFileSync(at(p), 'utf8'), list = JSON.parse(text('../twin/data/animals.json'));
// creatures.mjs imports three from the page's import map; its two plain questions are read out of the file
const plain = name => new Function('globalThis', `const CELL = 16; return ${text('../twin/world/creatures.mjs').match(new RegExp(`export (?:const ${name} = (.+?;? *\\}?);\\n|(function ${name}[\\s\\S]+?)\\n\\n)`)).slice(1).find(Boolean)}`)({});

test('the animal kit is the same files in both games', () => {
  const dir = at('../twin/animals/'), { files, sha256 } = JSON.parse(readFileSync(new URL('fingerprint.json', dir), 'utf8'));
  assert.deepEqual(readdirSync(dir).filter(f => f !== 'fingerprint.json').sort(), files);
  assert.equal(createHash('sha256').update(files.map(f => readFileSync(new URL(f, dir), 'utf8')).join('\n')).digest('hex'), sha256);
});

test('everybody in the list is known, has a body, and there are fewer on a phone', () => {
  assert.equal(list.schema, 'lemuria-animals/1'); assert.equal(typeof list.on, 'boolean'); assert.equal(new Set(list.who.map(e => e.id)).size, list.who.length);
  for (const e of list.who) {
    assert.ok(KINDS[e.kind], e.kind); assert.ok(existsSync(at(`../twin/assets/animals/${KINDS[e.kind].body}.glb`)), KINDS[e.kind].body);
    assert.ok(e.home.length === 2 && e.home.every(Number.isFinite) && e.r > 0, e.id); if (/deer|fawn/.test(e.kind)) assert.ok(e.r >= 40, `${e.id}: a small place looks as if they do not flee`);
    for (const [place] of Object.values(e.day ?? {})) assert.ok(place === 'home' || list.places[place], `${e.id}: ${place}`);
  }
  const pc = createHerd(list).animals.length, phone = createHerd(list, true).animals.length; assert.ok(phone < pc * .75, `${phone} of ${pc}`);
});

test('one switch: the list says it for everybody, the address for one look', () => {
  const wanted = plain('wanted');
  assert.equal(wanted({ on: true }, ''), true); assert.equal(wanted({ on: false }, ''), false); assert.equal(wanted({}, ''), false);
  assert.equal(wanted({ on: true }, '?animals=off'), false); assert.equal(wanted({ on: false }, '?animals=on'), true); assert.equal(wanted({ on: true }, '?animals=constructor'), true);
});

test('a stem stands where the tree is, not beside it, and not when it is cut or a bush', () => {
  const cut = new Set([1]), land = { trees: { n: 3, x: [15.9, 40, 60], y: [0, 40, 60], h: [10, 10, 10], k: [0, 0, 2] }, isHidden: i => cut.has(i) }, hit = plain('stems')(land);
  assert.ok(hit(16.2, 0)); assert.ok(!hit(17, 0)); assert.ok(!hit(40, 40)); assert.ok(!hit(60, 60)); assert.ok(!plain('stems')(null)(0, 0));
});
