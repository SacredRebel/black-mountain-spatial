// The frame loop: the herd, its bodies and the one prompt. The kit knows nothing of any world; the world hands in:
//   height(x, y)  open(x, y)  solid(x, y) (without the animals themselves)  water(x, y)
//   player() -> {x, y}   hour() -> 0..24   prompt(offer | null)   play(move)   keep: {load(), save(text)}
//   optional: time() seconds shared by everybody, seen(x, y), place(object, x, y, height), busy(x, y) what stands in the way today
//   and may move. open, solid, water and the slope are asked once a quarter metre and remembered: changed() when a house is new.
// An offer is {icon, name, run, more: [offers]}; icon is a name of the menu's icons. A world without a list need not import this at all.
import {KINDS, actsFor, moveFor} from './kinds.mjs';
import {partOf} from './day.mjs';
import {createHerd, stepHerd} from './herd.mjs';
import {createBodies, STEPS} from './body.mjs';
import * as trust from './trust.mjs';

const ICON = {stroke: 'hand', feed: 'leaf', brush: 'paw', call: 'talk'}, WORD = {'hen-white': 'hen', 'cow-black': 'cow'};
const say = (act, a) => { const who = a.name ?? 'the ' + (WORD[a.kind] ?? a.kind); return act === 'stroke' ? `Stroke ${who}` : act === 'feed' ? `Feed ${who}` : act === 'brush' ? `Brush ${who}` : `Call ${who}`; };

export function createAnimals({list, world, scene, base, small = false, loader}) {
  let herd = createHerd(list, small), record = trust.load(world.keep?.load()), last = null, offered = '', clock = 0;
  const follow = {}, until = {}, quiet = {}, coming = new Set();
  if (!herd.animals.length) return {step() {}, changed() {}, solid: () => false, dispose() {}, near: null, get animals() { return []; }};
  const bodies = scene && createBodies({scene, base, small, loader, count: herd.animals.length, height: world.height, place: world.place, water: world.water});

  let known = new Map(); // square of .25 m -> 0 closed, 1 water, 2 land
  function ground(x, y) {
    if (!world.open(x, y) || world.solid(x, y)) return 0;
    if (world.water(x, y)) return 1;
    // steeper than 20 degrees is gone round
    return Math.hypot(world.height(x + .5, y) - world.height(x - .5, y), world.height(x, y + .5) - world.height(x, y - .5)) <= .36 ? 2 : 0;
  }
  function groundAt(x, y) {
    const i = Math.floor(x * 4), j = Math.floor(y * 4), at = i * 1e6 + j;
    let g = known.get(at);
    if (g === undefined) { if (known.size > 2e5) known = new Map(); known.set(at, g = ground((i + .5) / 4, (j + .5) / 4)); }
    return g;
  }
  const may = (x, y, kind) => { const g = groundAt(x, y); return g === 2 || (g === 1 && !!KINDS[kind]?.swims); };
  const free = (x, y, kind) => may(x, y, kind) && !world.busy?.(x, y);
  function keep(id, what, part) {
    record = trust.join(record, trust.load(world.keep?.load())); // another window may have added
    const got = trust.act(record, id, what, part);
    if (!got.ok) return;
    record = got.record;
    const text = trust.save(record);
    if (text) world.keep?.save(text);
  }
  function hold(id, at, seconds) { follow[id] = at; until[id] = clock + seconds; }
  function offer(a, act, part) {
    return {icon: ICON[act], name: say(act, a), run() {
      const now = herd.animals.find((o) => o.id === a.id);
      world.play(moveFor(a.kind, act));
      if (act === 'call') { coming.add(a.id); hold(a.id, world.player(), 30); }
      else { coming.delete(a.id); hold(a.id, {x: now.x, y: now.y}, 3); keep(a.id, act, part); }
      offered = '';
    }};
  }

  const kit = {
    near: null,
    changed() { known = new Map(); },
    get animals() { return herd.animals; },
    solid: (x, y) => herd.animals.some((a) => !a.hidden && Math.hypot(a.x - x, a.y - y) < a.radius),
    step(dt) {
      clock += dt;
      const at = world.player(), moved = last ? Math.hypot(at.x - last.x, at.y - last.y) : 0;
      const speed = dt > 0 && moved < 15 ? moved / dt : 0; // a jump across the map frightens nobody
      last = {x: at.x, y: at.y};
      for (const id in until) if (clock > until[id]) { delete until[id]; delete follow[id]; coming.delete(id); }
      // who was called walks to where the player is now
      for (const id of coming) follow[id] = {x: at.x, y: at.y};
      const hour = world.hour(), part = partOf(hour);
      herd = stepHerd(herd, dt, {free, hour, time: world.time?.() ?? Date.now() / 1000, seen: world.seen, lost: (a) => !may(a.x, a.y, a.kind), awake: (a) => Math.hypot(a.x - at.x, a.y - at.y) < STEPS[2] + 40 || !!follow[a.id], follow, trust: (id) => trust.stepOf(record, id), threats: [{x: at.x, y: at.y, speed}]});
      bodies?.update(herd.animals, at, dt);

      let near = null, best = 2.5, friend = null, called = 30;
      for (const a of herd.animals) {
        if (a.hidden) continue;
        const d = Math.hypot(a.x - at.x, a.y - at.y);
        // a quiet minute near it counts
        quiet[a.id] = d < 6 && speed < .3 && a.fright === 0 ? (quiet[a.id] ?? 0) + dt : 0;
        if (quiet[a.id] >= 60) { quiet[a.id] = 0; keep(a.id, 'quiet', part); }
        const step = trust.stepOf(record, a.id);
        if (d - a.radius < best && actsFor(a.kind, step).length) { best = d - a.radius; near = a; }
        else if (step === 2 && d < called && !follow[a.id]) { called = d; friend = a; }
      }
      kit.near = near;
      let acts = [], who = near;
      if (near) {
        const all = actsFor(near.kind, trust.stepOf(record, near.id)).filter((x) => x !== 'call');
        // what has not been done in this part of the day first, then stroking
        const fresh = all.filter((x) => !trust.done(record, near.id, x, part));
        acts = [...fresh, ...all.filter((x) => !fresh.includes(x))].sort((p, q) => (fresh.includes(q) - fresh.includes(p)) || (q === 'stroke') - (p === 'stroke')).slice(0, 4);
      } else if (friend) { who = friend; acts = ['call']; }
      const key = acts.length ? who.id + acts.join() : '';
      if (key === offered) return;
      offered = key;
      if (!key) return world.prompt(null);
      const [first, ...more] = acts.map((x) => offer(who, x, part));
      world.prompt({...first, more});
    },
    dispose() { bodies?.dispose(); world.prompt(null); },
  };
  return kit;
}
