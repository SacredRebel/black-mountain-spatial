import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {validateBundle,visibleObjects,localProposal,scenarioLabel} from '../twin/explorer-model.mjs';
const real=JSON.parse(readFileSync(new URL('../twin/data/twin.json',import.meta.url),'utf8'));
const fixture={
  "schema": 1,
  "id": "synthetic-community",
  "name": "Synthetic test community (not a real place)",
  "generated": "2026-12-07",
  "scenarios": [
    {
      "id": "existing",
      "name": "Today",
      "metrics": {
        "buildings": 0
      }
    },
    {
      "id": "garden",
      "name": "Garden",
      "metrics": {
        "buildings": 1
      }
    },
    {
      "id": "workshop",
      "name": "Workshop",
      "metrics": {
        "buildings": 2
      }
    }
  ],
  "buildings": [
    {
      "id": "x1",
      "type": "garden",
      "label": "Food garden",
      "scenario": "garden",
      "rooms": []
    },
    {
      "id": "x2",
      "type": "shed",
      "label": "Tool shed",
      "scenario": "workshop",
      "rooms": []
    }
  ]
};
const hash='a'.repeat(64),time='2026-12-07T00:00:00.000Z';
test('real pack validates and counts match',()=>{validateBundle(real);for(const s of real.scenarios)assert.equal(visibleObjects(real,s.id).length,s.metrics.buildings);});
test('synthetic community uses same scenario and filter logic',()=>{validateBundle(fixture);assert.equal(visibleObjects(fixture,'existing').length,0);assert.deepEqual(visibleObjects(fixture,'garden').map(b=>b.id),['x1']);assert.equal(visibleObjects(fixture,'workshop').length,2);assert.deepEqual(visibleObjects(fixture,'workshop',' TOOL ').map(b=>b.id),['x2']);assert.equal(scenarioLabel(fixture.scenarios[1]),'Garden — concept');});
test('reject malformed bundle and invalid selection',()=>{assert.throws(()=>validateBundle({...fixture,schema:2}));assert.throws(()=>validateBundle({...fixture,buildings:[fixture.buildings[0],fixture.buildings[0]]}));assert.throws(()=>validateBundle({...fixture,buildings:[{...fixture.buildings[0],scenario:'unknown'},fixture.buildings[1]]}));assert.throws(()=>validateBundle({...fixture,buildings:[{...fixture.buildings[0],scenario:'existing'},fixture.buildings[1]]}));assert.throws(()=>validateBundle({...fixture,scenarios:fixture.scenarios.map((s,i)=>i===1?{...s,metrics:{buildings:99}}:s)}));assert.throws(()=>visibleObjects(fixture,'missing'));});
test('local proposal is scoped to exact snapshot and visible object',()=>{const p=localProposal(fixture,'workshop','x2',' Idea ',hash,time);assert.equal(p.property,fixture.id);assert.equal(p.object.id,'x2');assert.equal(p.source_sha256,hash);assert.equal(p.idea,'Idea');assert.equal(p.status,'unsubmitted');assert.equal(p.coordinates,undefined);assert.equal(localProposal(fixture,'existing','','Idea',hash,time).object,null);});
test('reject invalid draft',()=>{assert.throws(()=>localProposal(fixture,'garden','x2','Idea',hash,time));assert.throws(()=>localProposal(fixture,'garden','x1','  ',hash,time));assert.throws(()=>localProposal(fixture,'garden','x1','a'.repeat(1201),hash,time));assert.throws(()=>localProposal(fixture,'garden','x1','Idea','',time));});
