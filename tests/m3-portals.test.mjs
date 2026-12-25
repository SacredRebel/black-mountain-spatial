// M3: the portal data and the arithmetic of walking through an arch; the hand-over message to Lemuria Worlds.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {checkPortals, before, crossed} from '../twin/portals.mjs';
import {openMessage, framingWorlds, handOff, OPEN} from '../twin/handoff.mjs';
const doc = JSON.parse(fs.readFileSync(new URL('../twin/data/portals.v1.json', import.meta.url), 'utf8'));
const T = JSON.parse(fs.readFileSync(new URL('../twin/data/twin.json', import.meta.url), 'utf8'));
const {placements} = JSON.parse(fs.readFileSync(new URL('../twin/data/placements.json', import.meta.url), 'utf8'));
test('the portal file is valid and names the five worlds of the task', () => {
  assert.deepEqual(checkPortals(doc), []);
  assert.deepEqual(doc.portals.map(p => p.name), ['Living Earth','Sanctuary','Seven Worlds','Skysea','Future Earth']);
});
test('portals are game positions: not in the buildings, placements or program', () => {
  const ids = new Set(doc.portals.map(p => p.id));
  assert.ok(!T.buildings.some(b => ids.has(b.id)));
  assert.ok(!placements.some(r => ids.has(r.site?.id) || (r.ids||[]).some(i => ids.has(i))));
  for (const p of doc.portals) for (const b of T.buildings) assert.ok(Math.hypot(b.x-p.x, b.y-p.y) > Math.max(b.w,b.d)/2 + 6, p.id+' near '+b.id);
});
test('walking through: once, going in, inside the arch only', () => {
  const p = {x:0, y:0, heading:0};   // walking north goes in
  assert.equal(crossed(p, [0,-1], [0,.1]), true);
  assert.equal(crossed(p, [0,.1], [0,-1]), false, 'coming back out is not going in');
  assert.equal(crossed(p, [5,-1], [5,.1]), false, 'beside the arch');
  assert.equal(crossed(p, [0,-900], [0,400]), false, 'set down somewhere beyond it, not walked');
  const [x,y] = before({x:10, y:10, heading:90}, 4); assert.ok(Math.abs(x-6)<1e-9 && Math.abs(y-10)<1e-9);
});
test('the hand-over message carries only a Lemuria Worlds path and where the visitor stood', () => {
  const m = openMessage('https://worlds.lemuria.life/worlds/skysea?from=map&portal=skysea', {portal:'skysea', x:1.234, y:2, heading:157.4});
  assert.deepEqual(m, {type:OPEN, v:1, path:'/worlds/skysea?from=map&portal=skysea', from:{map:'black-mountain', portal:'skysea', x:1.2, y:2, heading:157}});
  assert.equal(openMessage('https://evil.example/worlds/skysea', {}), null);
  assert.equal(openMessage('javascript:alert(1)', {}), null);
  assert.deepEqual(openMessage('https://worlds.lemuria.life/worlds/resort?building=x', {building:'<b>'}).from, {map:'black-mountain'});
});
test('alone, the map follows the link; framed by Lemuria Worlds, it asks and falls back when nobody answers', async () => {
  const alone = {top:null, location:{}, document:{referrer:''}}; alone.top = alone; let went = null;
  assert.equal(framingWorlds(alone), null);
  assert.equal(await handOff(alone, 'https://worlds.lemuria.life/sanctuary', {}, {follow:u=>{went=u;}}), 'link'); assert.equal(went, 'https://worlds.lemuria.life/sanctuary');
  const posted = [], listeners = new Set();
  const framed = {top:{}, location:{ancestorOrigins:['https://worlds.lemuria.life']}, document:{referrer:''}, parent:{postMessage:(m,o)=>posted.push([m,o])},
    addEventListener:(t,f)=>listeners.add(f), removeEventListener:(t,f)=>listeners.delete(f)};
  assert.equal(framingWorlds(framed), 'https://worlds.lemuria.life');
  const answered = handOff(framed, 'https://worlds.lemuria.life/sanctuary', {portal:'sanctuary'}, {follow:()=>{throw Error('should not follow');}});
  assert.equal(posted[0][1], 'https://worlds.lemuria.life'); assert.equal(posted[0][0].path, '/sanctuary');
  for (const f of listeners) f({origin:'https://evil.example', data:{type:'lemuria:open-ack', path:'/sanctuary'}});   // ignored
  for (const f of [...listeners]) f({origin:'https://worlds.lemuria.life', data:{type:'lemuria:open-ack', path:'/sanctuary'}});
  assert.equal(await answered, 'game');
  went = null; const silent = handOff(framed, 'https://worlds.lemuria.life/worlds/skysea', {}, {wait:20, follow:u=>{went=u;}});
  assert.equal(await silent, 'link'); assert.equal(went, 'https://worlds.lemuria.life/worlds/skysea');
});
