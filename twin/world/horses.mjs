// Horses that stand on the land: walk up, get on, and it waits wherever you get off. Part of the Vision, a concept: no horses stand there today.
// The horse and the ride are travel.mjs' own. Nothing is fetched before someone on foot comes near one.
import {lie} from './travel.mjs';
import {GATE, fromGate} from '../ranch-gate.mjs';

/** x, y and heading (radians, counted from north to the west like the walk's yaw). Level, open spots clear of buildings, trees and ways. */
export const HORSES = [
  {x:4868, y:3071.7, h:1.15},                                        // by the arrival, to the left of the way ahead
  {x:4233.8, y:1717.5, h:.7}, {x:4228.2, y:1721.5, h:-2.1},          // by the riding arena
];
/** One more, only for a partner who comes in by the welcome: a big black stallion a few steps inside the gate, beside the drive. */
export const STALLION = {...(([x, y]) => ({x, y}))(fromGate(-3.1, -13.5)), h:.75-GATE.out*Math.PI/180, dark:true, size:1.15};
const SEEN = 260, FETCHED = 170, ALIVE = 70, REACH = 2.6, EVEN = .35;   // metres; radians: steeper than this under a horse is a step or a wall, so it waits where it last stood well

/** c: S, groundAt(x, y) in metres, make(horse) a horse from travel.mjs, extra: more horses than HORSES, prepare(object) before it is first drawn, travel() the rides, touch() new shadows. */
export function createHorses(c){
  const list = [...HORSES, ...c.extra || []].map(h => ({...h, body:null, ready:false, laid:0})); let mounted = null, near = null, clock = 0, shown = false;
  /** Metres from a point to the horse's length. */
  const off = (h, x, y) => { const dx = x-h.x, dy = y-h.y, a = Math.max(-1, Math.min(1, -Math.sin(h.h)*dx+Math.cos(h.h)*dy)); return Math.hypot(dx+Math.sin(h.h)*a, dy-Math.cos(h.h)*a); };
  function lay(h){ const [sx, sz] = c.S(h.x, h.y), {tip, side} = lie(c.groundAt, h.x, h.y, h.h); h.body.position.set(sx, c.groundAt(h.x, h.y), sz); h.body.rotation.set(tip, h.h, side, 'YXZ'); h.laid = clock; }
  return {list, get near(){ return near; },
    /** One frame, with the walker's place. on: the Vision is shown and someone is on foot or riding. */
    step(dt, x, y, on){
      clock += dt; near = null; shown = on; const t = c.travel();
      if (mounted){ if (t?.kind === 'ride'){ const head = t.heading ?? mounted.h, {tip, side} = lie(c.groundAt, x, y, head); if (Math.abs(tip) < EVEN && Math.abs(side) < EVEN){ mounted.x = x; mounted.y = y; mounted.h = head; } } else { lay(mounted); mounted.body.visible = true; mounted = null; c.touch(); } }   // on the frame after getting off, x and y are already the walker's: its place was noted while riding
      let best = REACH; for (const h of list){ const d = off(h, x, y);
        if (on && !h.body && d < FETCHED){ h.body = c.make(h); h.body.visible = false; h.body.userData.ready.then(ok => ok && c.prepare(h.body)).then(ok => { if (ok){ h.ready = true; lay(h); c.touch(); } }); }
        if (!h.ready) continue; const see = on && h !== mounted && d < SEEN; if (h.body.visible !== see){ h.body.visible = see; c.touch(); } if (!see) continue;
        if (clock-h.laid > .5) lay(h);   // finer ground may have arrived under it
        if (d < ALIVE) h.body.userData.move(0, 0, dt); if (d < best && !t?.kind){ best = d; near = h; } }
    },
    /** Get on the one that is near. */
    ride(){ const h = near; if (!h || !c.travel()) return false; near = null; mounted = h; h.body.visible = false; if (c.travel().start('ride', h)) return true; mounted = null; h.body.visible = true; return false; },
    solid(x, y){ return shown && list.some(h => h.ready && h !== mounted && off(h, x, y) < .62); } };
}
