import assert from 'node:assert/strict';
import test from 'node:test';
import {Pace} from '../twin/pace.mjs';
test('at most two pictures wait for the graphics chip, and a chip that never answers does not stop the map',()=>{
  const done=new Set(),made=[],p=new Pace({SYNC_GPU_COMMANDS_COMPLETE:1,SYNC_STATUS:2,SIGNALED:3,fenceSync:()=>{const s={};made.push(s);return s},getSyncParameter:s=>done.has(s)?3:0,deleteSync(){},flush(){},isContextLost:()=>false});
  p.drawn(0);assert(p.ready(1));p.drawn(1);assert(!p.ready(2));done.add(made[0]);assert(p.ready(3));p.drawn(3);assert(!p.ready(4));assert(p.ready(2500));assert(new Pace({}).ready());
});
