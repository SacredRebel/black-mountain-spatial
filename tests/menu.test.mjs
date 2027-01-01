// The new menu's parts that need no browser: the keys, the kept settings, the story copied from Lemuria Worlds, and what the pages promise.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, readdirSync, statSync} from 'node:fs';
import {KEYS, allowed, change, nameOf, readKeys, standard} from '../twin/menu/keys.mjs';
import {I} from '../twin/menu/icons.mjs';
import {KEYS as KIT} from '../twin/play/input.mjs';
import {WORDS, GROUP_SOURCE, GROUP_ICON} from '../twin/menu-layers.mjs';

const read = f => readFileSync(new URL('../' + f, import.meta.url), 'utf8'), twin = JSON.parse(read('twin/data/twin.json')), page = read('twin/index.html'), adapter = read('twin/menu-map.mjs');

test('a key that is already in use swaps places, and what no key may be is refused', () => {
  const k = standard(), a = change(k, 'jump', 'KeyE'); assert.equal(a.jump, 'KeyE'); assert.equal(a.use, 'Space'); assert.equal(k.jump, 'Space', 'the old keys stay as they were');
  for (const bad of ['Escape', 'Enter', 'F5', 'ArrowUp', 'MetaLeft', '', null, '<b>']) { assert.equal(allowed(bad), false); assert.equal(change(k, 'jump', bad), k); }
  assert.equal(new Set(Object.values(a)).size, KEYS.length); assert.equal(nameOf('KeyQ'), 'Q'); assert.equal(nameOf('ShiftLeft'), 'Shift');
});
test('kept keys are repaired: unknown rows go, two rows on one key give the standard back', () => {
  assert.deepEqual(readKeys(null), standard()); assert.deepEqual(readKeys({jump: 'KeyJ', nothing: 'KeyL'}), {...standard(), jump: 'KeyJ'}); assert.deepEqual(readKeys({jump: 'KeyW'}), standard()); assert.deepEqual(readKeys('x'), standard());
});
test('the standard keys are the ones the walk has always had', () => { for (const [id, , , code] of KEYS) if (KIT[id]) assert.equal(KIT[id][0], code, id); });
test('every icon a page names exists', () => {
  for (const [id, icon] of KEYS) assert.ok(I[icon], id + ' ' + icon); for (const i of Object.values(GROUP_ICON)) assert.ok(I[i], i);
  for (const f of ['twin/menu-map.mjs', 'twin/menu/menu.mjs']) for (const [, i] of read(f).matchAll(/(?:icon:|\bic\()'([a-z-]+)'/g)) assert.ok(I[i], f + ' names the icon ' + i);
});
test('every layer of the land has a sentence that says what it shows and where it comes from', () => {
  const ids = [...page.matchAll(/\{g:'([^']+)',\s*id:'([^']+)'/g)]; assert.ok(ids.length > 20, 'found ' + ids.length);
  for (const [, g, id] of ids) { const w = WORDS[id]; assert.ok(w || GROUP_SOURCE[g], id); if (w) assert.ok(String(w[0]).length > 12, id); }
});
test('the story is the one of Lemuria Worlds, whole and in its order', () => {
  const j = JSON.parse(read('twin/data/journey.v1.json')); assert.equal(j.schema, 'bmr-journey/1'); assert.equal(j.notes.length, 7); assert.equal(j.people.length, 8); assert.equal(j.story.length, 12); assert.match(j.source, /^[0-9a-f]{40}$/);
  const people = new Set(j.people.map(p => p.id)); for (const n of j.notes) assert.ok(people.has(n.who), n.id);
});
test('the pictures of the menu are there and stay small', () => {
  const dir = new URL('../twin/data/menu/', import.meta.url); let sum = 0; for (const f of readdirSync(dir)) { const s = statSync(new URL(f, dir)).size; sum += s; assert.ok(s < 330e3, f + ' ' + s); } assert.ok(sum < 1.3e6, 'all together ' + sum);
  for (const n of ['start', 'start-small', 'journey']) assert.ok(existsSync(new URL(n + '.webp', dir)), n);
});
test('the menu is its own and shared: no page code, no library, one fingerprint for both games', () => {
  const {files, sha256} = JSON.parse(read('twin/menu/fingerprint.json')), all = files.map(f => read('twin/menu/' + f)).join('\n'); assert.doesNotMatch(all, /from '(?!\.\/)/, 'imports only its own files'); assert.doesNotMatch(all, /https?:\/\/(?!www\.w3\.org)/, 'loads nothing from elsewhere');
  assert.equal(createHash('sha256').update(all).digest('hex'), sha256, 'the menu is written in Lemuria Worlds and copied here: node app/scripts/menu-fingerprint.mjs <path to this repository>'); assert.deepEqual(files, ['icons.mjs', 'geometry.mjs', 'keys.mjs', 'worlds.mjs', 'shared.mjs', 'doors.mjs', 'credits.mjs', 'thumbs.mjs', 'menu.mjs', 'menu.css']);
});
test('one interface: the menu is all there is, no old panel, bar, drawer or button is left', () => {
  assert.doesNotMatch(page, /menu-new|get\('menu'\)/); for (const id of ['top', 'scen', 'pcard', 'notice', 'right', 'bottom', 'mini', 'hud', 'here', 'prompt', 'floor', 'found', 'loading', 'jumpb', 'm-walk', 'm-fly', 'shot', 'layers', 'credit', 'fade']) assert.doesNotMatch(page, new RegExp(`id="${id}"|\\$\\('${id}'\\)`), id); assert.equal([...page.matchAll(/import\('\.\/menu-map\.mjs'\)/g)].length, 1); assert.doesNotMatch(page, /^import .*menu-(map|stage|layers)/m);
  assert.doesNotMatch(adapter, /TODO|lorem|example\.com/i); assert.ok(twin.buildings.length > 100);
});

test('one list of worlds: the arches of the menu and on the land are the ones Lemuria Worlds lists', async () => {
  const {WORLDS} = await import('../twin/menu/worlds.mjs'), {named} = await import('../twin/portals.mjs'), land = JSON.parse(read('twin/data/portals.v1.json'));
  for (const p of land.portals) { assert.deepEqual(Object.keys(p).sort(), ['heading', 'id', 'status', 'x', 'y'], 'an arch keeps only its spot here'); assert.ok(WORLDS.some(w => w.id === p.id && w.path), p.id); }
  assert.equal(named(land).portals.length, land.portals.length); assert.match(adapter, /ARCHES = \[\.\.\.WORLDS/); assert.equal(WORLDS.length, 11);
});
test('what a player chose is one record for both games', async () => {
  const S = await import('../twin/menu/shared.mjs'), store = () => { const m = new Map(); return {getItem:k => m.get(k) ?? null, setItem:(k, v) => void m.set(k, v)}; };
  const a = store(); a.setItem('bmr-settings', JSON.stringify({text:1.3, sound:20, look:50, quality:'compact', calm:true})); a.setItem('bmr-keys', JSON.stringify({jump:'KeyF'})); a.setItem(S.SHARED, JSON.stringify({sound:60}));
  assert.deepEqual(S.adoptOld(a), {text:1.3, calm:true, sound:60, quality:'light', keys:{jump:'KeyF'}}, 'old values come over once, a newer one stays');
  a.setItem('bmr-settings', JSON.stringify({text:1.15})); assert.equal(S.adoptOld(a).text, 1.3, 'and only once');
  const b = store(), link = S.carry('https://worlds.lemuria.life/sanctuary?from=black-mountain', a, 'https://black-mountain-spatial.vercel.app'); assert.equal(S.arrive(link, b), 'https://worlds.lemuria.life/sanctuary?from=black-mountain'); assert.deepEqual(S.readShared(b), S.readShared(a));
  assert.equal(S.carry('https://a.example/x', a, 'https://a.example'), 'https://a.example/x', 'on one address nothing travels'); assert.deepEqual(S.clean({text:7, sound:'x', keys:{jump:'Escape'}, way:'<b>', other:1}), {});
});
test('under the address of Lemuria Worlds the ways to other worlds stay on that site', async () => {
  const {toWorlds, isWorldsLink} = await import('../twin/worlds-transition.mjs'), {wayOf} = await import('../twin/ways-out.mjs'), old = new URL('https://black-mountain-spatial.vercel.app/twin/'), one = new URL('https://worlds.lemuria.life/black-mountain/twin/'), lab = new URL('http://localhost:4173/black-mountain/twin/');
  const {worldsFile} = await import('../twin/worlds-transition.mjs'); assert.equal(worldsFile('../docs/a.glb', lab), '../docs/a.glb'); assert.equal(worldsFile('https://lemuria-worlds.vercel.app/a.glb', lab), 'http://localhost:4173/a.glb'); assert.equal(worldsFile('https://lemuria-worlds.vercel.app/a.glb', old), 'https://lemuria-worlds.vercel.app/a.glb');
  assert.equal(toWorlds('/sanctuary', old), 'https://worlds.lemuria.life/sanctuary'); assert.equal(toWorlds('https://worlds.lemuria.life/sanctuary?a=1', lab), 'http://localhost:4173/sanctuary?a=1'); assert.equal(toWorlds('https://example.com/', lab), 'https://example.com/');
  assert.equal(isWorldsLink('https://worlds.lemuria.life/black-mountain/docs/a.svg', one), false); assert.equal(wayOf('../docs/a.svg', one.href), 'sheet'); assert.equal(wayOf('explore.html', one.href), 'text'); assert.equal(wayOf('https://worlds.lemuria.life/sanctuary', one.href), 'world'); assert.equal(wayOf('http://localhost:4173/sanctuary', lab.href), 'world');
});
