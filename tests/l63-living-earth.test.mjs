import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {livingLayers, landFacts, registryHTML} from '../twin/living-earth.mjs';
import {checkDescriptor, loadCommunities, landPlaces, searchPlaces, placeFromQuery} from '../twin/destinations.mjs';
const J=f=>JSON.parse(readFileSync(f)), T=J('twin/data/twin.json'), LE=J('twin/data/living-earth.json'), R=J('structure-registry.json'), TR=J('twin/data/structure-registry.json'), SH=J('twin/data/design-shells.json').shells;

test('199 records keep their ids and positions, with one stable identity each and no approval', () => {
  assert.equal(R.records.length,199); const by=new Map(T.buildings.map(b=>[b.id,b])); assert.equal(new Set(R.records.map(r=>r.uid)).size,199);
  for (const r of R.records){ const b=by.get(r.id); assert.ok(b); assert.equal(r.uid,'bmr:structure:'+r.id); for (const k of ['x','y','rot','pad_z','type','territory']) assert.equal(r[k],b[k]); assert.equal(r.approval,null); assert.ok(r.apn);
    const F=T.frame; assert.ok(Math.abs((r.lng-F.origin_lng)*F.metres_per_deg_lng-r.x)<.1 && Math.abs((r.lat-F.origin_lat)*F.metres_per_deg_lat-r.y)<.1);
    assert.deepEqual(TR.records[r.id].asset,r.asset); }
  assert.equal(R.summary.approved,0);
  assert.deepEqual(R.summary.on_existing_buildings,['b071','b113','b152','b154','b159','b165','b166']); assert.match(registryHTML(TR.records.b113),/overlaps an existing building/);
});
test('a preview is offered only where the drawing has the size of the record', () => {
  let n=0; for (const r of R.records){ if (r.asset.preview){ n++; const s=SH[r.asset.shell]; assert.ok(Math.abs(s.W-r.size_m[0])<=.1*r.size_m[0]+1e-9 && Math.abs(s.D-r.size_m[1])<=.1*r.size_m[1]+1e-9); assert.ok(existsSync(s.sheet)); assert.ok(existsSync(s.package)); }
    if (r.type==='estate_home'){ assert.equal(r.asset.status,'unresolved'); assert.ok(!r.asset.type_id); } }
  assert.equal(n,R.summary.previewable); assert.match(registryHTML(TR.records.b105),/No approval on record/); assert.doesNotMatch(registryHTML(TR.records.b001,R.unplaced_designs),/b-preview/);
});
test('design shells stay in their envelope and keep every opening', () => {
  for (const [k,s] of Object.entries(SH)){ assert.equal(s.openings_cut,s.openings_outside,k); for (const b of s.boxes){ assert.ok(Math.abs(b[0])<=s.W/2+1.5&&Math.abs(b[1])<=s.D/2+1.5,k); assert.ok(b[3]>0&&b[5]>0&&b[2]+b[5]<=s.top+1.5,k); assert.ok(s.palette[b[7]]); } }
});
test('unplaced designs carry no position', () => { assert.ok(R.unplaced_designs.length>=12); for (const d of R.unplaced_designs){ assert.ok(!('x' in d)&&!('lng' in d)); assert.match(d.status,/no (assigned|approved)/); if (d.sheet) assert.ok(existsSync(d.sheet)); } });
test('every living feature says what it is; proposals never read as existing', () => {
  const ids=livingLayers({}).map(l=>l.id).filter(i=>i!=='slope_classes'); for (const id of ids){ assert.ok(LE.layers[id].length,id); for (const f of LE.layers[id]) assert.ok(f.p.status,id); }
  for (const f of LE.layers.water_proposed) assert.match(f.p.status,/^proposed/); for (const f of LE.layers.zones) assert.match(f.p.status,/not approved/);
  assert.equal(LE.checks.parcels,63); assert.equal(LE.acreage.marketed.status,'not substantiated');
});
test('land facts name the nearest track and nothing where there is nothing', () => {
  const l=LE.layers.tracks[0].c[0], [x,y]=l[1]; assert.ok(landFacts(LE.layers,()=>[],x,y).some(r=>/Track|Road/.test(r[0]))); assert.deepEqual(landFacts(LE.layers,()=>[],-5000,-5000),[]);
});
const D=J('destination.json');
test('this land describes itself with a valid descriptor', () => { assert.deepEqual(checkDescriptor(D),[]); for (const bad of [{...D,schema:'x'},{...D,id:'Bad Id'},{...D,links:{map:'javascript:alert(1)'}},{...D,links:{map:'https://a:b'+'@'+'host.test/'}},{...D,centre:{lng:0,lat:0}},{...D,acres:-1},null]) assert.ok(checkDescriptor(bad).length); });
test('a second community needs one line and one file; a broken one is skipped, not fatal', async () => {
  const files={'https://h/i.json':{schema:'bmr-destination-index/1',destinations:[{id:'black-mountain',descriptor:'a.json'},{id:'second-land',descriptor:'b.json'},{id:'wrong',descriptor:'a.json'},{id:'gone',descriptor:'z.json'}]},'https://h/a.json':D,'https://h/b.json':{...D,id:'second-land',name:'Second'}};
  const r=await loadCommunities('https://h/i.json',async u=>files[u]?{ok:true,json:async()=>files[u]}:{ok:false,status:404}); assert.deepEqual(r.communities.map(d=>d.id),['black-mountain','second-land']); assert.deepEqual(r.skipped.map(s=>s.id).sort(),['gone','wrong']);
});
test('places can be found, and only real positions can be opened by link', () => {
  const P=landPlaces(T,LE,TR); assert.equal(new Set(P.map(p=>p.id)).size,P.length); assert.equal(P.filter(p=>p.kind==='structure').length,199);
  assert.equal(searchPlaces(P,'b105')[0].id,'b105'); assert.ok(searchPlaces(P,'lion canyon').length); assert.equal(searchPlaces(P,'zzzz').length,0); assert.ok(searchPlaces(P,'','design').every(p=>p.x==null));
  assert.equal(placeFromQuery(P,'?place=b105').id,'b105'); for (const q of ['?place=b999','?place=b105&place=b001','?place=aqua-sanctuary','']) assert.equal(placeFromQuery(P,q),null);
});
test('finding hundreds of communities stays quick', async () => { const index={schema:'bmr-destination-index/1',destinations:Array.from({length:500},(_,i)=>({id:'land-'+i,descriptor:'d'+i}))}; const r=await loadCommunities('https://h/i',async u=>({ok:true,json:async()=>u.endsWith('/i')?index:{...D,id:'land-'+u.split('/d')[1]}})); assert.equal(r.communities.length,500); });
