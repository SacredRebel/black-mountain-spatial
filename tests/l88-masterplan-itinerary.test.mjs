import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
import {openNetwork,findRoute} from '../twin/world/router.mjs';
const data=JSON.parse(readFileSync(new URL('../twin/data/open-world.json',import.meta.url))),net=openNetwork(data);
// Existing named destinations, not new locations; conceptual gameplay sequence, not physical access.
const itinerary=['stop-1','b105','water-1','s-l66-mw-10','s-l72-grand-temple','s-l72-botanical-court','area-c','area-a','area-f','s-l63-ag-05','area-n','area-r','stop-1'];
test('the living masterplan has a connected conceptual itinerary',()=>{
 for(let i=1;i<itinerary.length;i++){const from=itinerary[i-1],to=itinerary[i],r=findRoute(net,from,to,{profile:'walk',scenario:3});assert.ok(r&&r.points.length>1,from+' -> '+to);
 const q=r.points.at(-1),p=net.places.get(to);assert.ok(Math.hypot(q[0]-p.at[0],q[1]-p.at[1])<2.5);for(let j=1;j<r.points.length;j++)assert.ok(Math.hypot(r.points[j][0]-r.points[j-1][0],r.points[j][1]-r.points[j-1][1])<14);}
});

test('strict route screen never silently uses open ground, a highway or off-ranch edges',()=>{ for(let i=1;i<itinerary.length;i++){const r=findRoute(net,itinerary[i-1],itinerary[i],{scenario:3,pathOnly:true,ranchOnly:true});if(r)assert.ok(r.legs.every(l=>l.ranch&&l.kind!=='cross-country'&&l.kind!=='highway'));} });
