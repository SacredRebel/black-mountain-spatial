import assert from 'node:assert/strict';
import {test} from 'node:test';
import {characterFromHash,characterHash,chosenCharacter,visitorLook,visitorModel} from '../twin/visitor.mjs';
import {readFileSync} from 'node:fs';
import {RIDES,poseFor} from '../twin/world/travel.mjs';

const card={v:1,body:'ananya',colors:{skin:'#8D5A3B',hair:'#1f1410',outfit:'#2f7d6d',eyes:null},outfit:null,items:['sun-hat']};
const hashOf=o=>'#character='+Buffer.from(JSON.stringify(o)).toString('base64url');

test('decodes the Playground card (same format lemuria-worlds reads)',()=>{
  const c=characterFromHash(hashOf(card));
  assert.equal(c.body,'ananya');
  assert.equal(c.colors.skin,'#8d5a3b');
  assert.deepEqual(visitorLook(c),{body:'ananya',skin:'#8d5a3b',hair:'#1f1410',outfit:'#2f7d6d',eyes:null,shoulders:.92,longHair:true});
});

test('no card gives the plain neutral figure',()=>{
  assert.equal(characterFromHash(''),null);
  assert.equal(characterFromHash('#perf'),null);
  assert.equal(visitorLook(null).body,'neutral');
});

test('broken, oversized or extra-field cards are ignored, never thrown',()=>{
  for(const h of ['#character=', '#character=%%%', '#character=bm90LWpzb24', '#character='+'A'.repeat(4097),
    hashOf({...card,v:2}), hashOf({...card,name:'Someone'}), hashOf({...card,colors:{...card.colors,skin:'red'}}),
    hashOf({...card,body:'robot'}), hashOf({...card,items:Array(33).fill('x')}), hashOf([card]), 42, null])
    assert.equal(characterFromHash(h),null,String(h).slice(0,40));
});

const shelf=()=>{ const m=new Map(); return {getItem:k=>m.get(k)??null, setItem:(k,v)=>void m.set(k,v)}; };
test('the character brought by a link is kept for the next visit, and a newer one replaces it',()=>{
  const store=shelf();
  assert.equal(chosenCharacter('',store),null);
  assert.equal(chosenCharacter(hashOf(card),store).body,'ananya');
  assert.equal(chosenCharacter('',store).colors.skin,'#8d5a3b');
  chosenCharacter(hashOf({...card,body:'aarav'}),store);
  assert.equal(chosenCharacter('#character=broken',store).body,'aarav');
  assert.equal(chosenCharacter(hashOf(card),{getItem(){throw 1},setItem(){throw 1}}).body,'ananya');   // storage blocked
  store.setItem('bmr-character-v1','{"v":1,"name":"x"}'); assert.equal(chosenCharacter('',store),null);
});

test('the way back to Lemuria Worlds carries the same card',()=>{
  const c=characterFromHash(hashOf(card));
  assert.deepEqual(characterFromHash(characterHash(c)),c);
  assert.equal(characterHash(null),'');
});

test('the same body as Lemuria Worlds shows: chosen, linen, simple figure, or Aarav',()=>{
  assert.deepEqual(visitorModel(null),{id:'aarav',colors:{}});
  assert.equal(visitorModel(characterFromHash(hashOf(card))).id,'ananya');
  assert.equal(visitorModel(characterFromHash(hashOf(card))).colors.outfit,'#2f7d6d');
  assert.deepEqual(visitorModel(characterFromHash(hashOf({...card,outfit:'lemurian-linen-feminine'}))),{id:'lemurian-linen-feminine',colors:{}});
  assert.equal(visitorModel(characterFromHash(hashOf({...card,outfit:'someone-elses-model'}))).id,'ananya');
  assert.equal(visitorModel(characterFromHash(hashOf({...card,body:'figure'}))),null);
});

test('riders: feet stay on the turning pedals, and nobody sits through the horse',()=>{
  for(let t=0;t<6.3;t+=.3){ const p=poseFor('cycle',t),[,y,z]=RIDES.cycle.seat;
    for(const [leg,s] of [[p.left,-1],[p.right,1]]){
      const fy=y+.95-.43*Math.cos(leg.hip)-.45*Math.cos(leg.hip-leg.knee), fz=z-.43*Math.sin(leg.hip)-.45*Math.sin(leg.hip-leg.knee);
      assert.ok(Math.hypot(fy-(.4+s*.165*Math.cos(t)),fz-(.05+s*.165*Math.sin(t)))<.01,`pedal at ${t}`); } }
  for(const k of Object.keys(RIDES)) for(const v of [poseFor(k,1).armL,poseFor(k,1).elbow,poseFor(k,1).left.hip,poseFor(k,1).right.knee]) assert.ok(Number.isFinite(v),k);
  assert.ok(poseFor('ride').spread>.5);
});

test('the horse: its model, hair and tack, four gaits, and the maker named',()=>{
  const b=readFileSync(new URL('../twin/assets/horse.glb',import.meta.url)), j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));
  assert.equal(b.readUInt32LE(0),0x46546c67); assert.equal(b.readUInt32LE(8),b.length); assert.ok(b.length<1.1e6,'stays light');
  assert.deepEqual(j.animations.map(a=>a.name),['Idle','Walk','Trot','Canter']); assert.deepEqual(j.materials.map(m=>m.name),['Coat','Tack']);
  const s=j.asset.extras.stride; assert.ok(s.Walk<s.Trot&&s.Trot<s.Canter);
  assert.match(j.asset.copyright,/Microsoft, MIT/); assert.match(readFileSync(new URL('../twin/assets/HORSE-LICENSE.txt',import.meta.url),'utf8'),/Copyright \(c\) 2020 Microsoft/);
});
