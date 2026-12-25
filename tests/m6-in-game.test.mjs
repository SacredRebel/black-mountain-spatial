import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {comfortFrom, question, wayOf, withComfort} from '../twin/ways-out.mjs';
import {dxfPicture, specHTML} from '../twin/viewer.mjs';

const base = 'https://black.example/twin/?scenario=vision';
test('every kind of link has its own way out', () => {
  const kinds = {'./?building=b001':'here', '?x=1':'here', 'index.html':'here', 'explore.html#studies':'text', '../docs/a/A-100.svg':'sheet', '../docs/a/spec-l63.json':'sheet', '../docs/a/plan.dxf':'sheet',
    'architect/?creation=1':'page', 'https://example.org/':'outside', 'mailto:a@b.c':null, 'blob:https://black.example/1':null, 'http://[':null};
  for (const [href, kind] of Object.entries(kinds)) assert.equal(wayOf(href, base), kind, href);
  assert.equal(wayOf('https://worlds.lemuria.life/', base), 'world');
});
test('the question names the address and says what happens to the game', () => {
  const tab = question('https://www.example.org/a', true), leave = question('https://example.org/a', false);
  assert.equal(tab.open, 'Open example.org'); assert.match(tab.text, /new tab/); assert.match(leave.text, /leave the game/);
});
test('a spec is readable and its words cannot become markup', () => {
  const h = specHTML({name:'<img src=x>', outline:[[0, 1], [2, 3]], size_m:[3, 4], summary:{ok:true, none:null}});
  assert.ok(!h.includes('<img')); assert.match(h, /outline of 2 points/); assert.match(h, /3 × 4/); assert.match(h, /<details open>/); assert.match(h, /not given/);
});
test('every CAD plan of the drawings becomes a picture with finite numbers', () => {
  const root = new URL('../docs/master-plan/l63/', import.meta.url), files = readdirSync(root, {recursive:true}).filter(f => String(f).endsWith('.dxf')); assert.ok(files.length > 0);
  for (const f of files){ const s = dxfPicture(readFileSync(new URL(String(f).replaceAll('\\', '/'), root), 'utf8')); assert.ok(s, f); assert.ok(!/NaN|Infinity/.test(s), f); }
  assert.equal(dxfPicture('0\nEOF\n'), null);
});
test('comfort travels between the worlds, and only as values the settings know', () => {
  assert.deepEqual(comfortFrom('?walk=1&text=1.3&calm=1&contrast=1'), {text:1.3, calm:true, strong:true});
  assert.deepEqual(comfortFrom('?text=9&calm=yes&contrast=1&contrast=1'), {}); assert.deepEqual(comfortFrom('?text=constructor'), {});
  const there = 'https://worlds.lemuria.life/worlds/village?building=barn#character=abc';
  assert.equal(withComfort(there, {text:1.15, calm:true, strong:false}), 'https://worlds.lemuria.life/worlds/village?building=barn&text=1.15&calm=1#character=abc');
  assert.equal(withComfort(there, {text:1}), there); assert.equal(withComfort('https://example.org/', {calm:true}), 'https://example.org/');
});
