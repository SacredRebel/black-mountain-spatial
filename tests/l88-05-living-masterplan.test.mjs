import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {buildCollection} from '../twin/collection.mjs';
import {openNetwork, findRoute} from '../twin/world/router.mjs';
const read = p => JSON.parse(readFileSync(new URL('../'+p, import.meta.url), 'utf8'));
const placements=read('twin/data/placements.json').placements;
const data=read('twin/data/open-world.json'), net=openNetwork(data);
const sacred=placements.filter(r=>r.type==='masterwork' && r.site);
test('all 22 existing sacred candidate models are registered and have continuous routes',()=>{
  assert.equal(sacred.length,22);
  for(const r of sacred){
    const p=net.places.get(r.site.id);
    assert.ok(p && p.status==='concept' && p.node>=0,r.site.id);
    assert.ok(existsSync(new URL('../twin/'+r.file,import.meta.url)),r.file);
    assert.ok(existsSync(new URL('../twin/'+r.far,import.meta.url)),r.far);
    const route=findRoute(net,'stop-1',p.id,{scenario:3});
    assert.ok(route && route.points.length>1,p.id);
    const end=route.points.at(-1);
    assert.ok(Math.hypot(end[0]-p.at[0],end[1]-p.at[1])<2.5,p.id);
    for(let i=1;i<route.points.length;i++)assert.ok(Math.hypot(route.points[i][0]-route.points[i-1][0],route.points[i][1]-route.points[i-1][1])<14,p.id);
  }
});
test('all twelve local walk descriptors are reflected in route and collection discovery',()=>{
  const local=sacred.filter(r=>r.walk);assert.equal(local.length,12);
  for(const r of local){
    assert.equal(net.places.get(r.site.id).enter,true,r.site.id);
    const walk=read('twin/'+r.walk[0]);assert.ok(walk.models[r.walk[1]],r.site.id);
    const [entry]=buildCollection([{...r.site,type:r.type,label:r.name,model:{row:r}}],['today','phase1']);
    assert.equal(entry.walk,true);assert.equal(entry.kind,'sacred');
  }
});
test('consultation holds are not bypassed and the external study is labelled separately',()=>{
  assert.ok(sacred.every(r=>!/white buffalo|indigenous wisdom/i.test(r.name)));
  const temple=sacred.find(r=>r.site.id==='s-l72-grand-temple');
  assert.equal(temple.worlds,'https://worlds.lemuria.life/worlds/masterworks?space=temple-of-resonance');
  assert.equal(temple.walkable,undefined);
  assert.ok(temple.fails.includes('Height 25 ft'));
});
