import assert from 'node:assert/strict';
import {test} from 'node:test';
import {characterFromHash,visitorLook} from '../twin/visitor.mjs';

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
