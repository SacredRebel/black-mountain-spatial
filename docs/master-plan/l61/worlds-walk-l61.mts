// Walks every L61 building with the REAL Lemuria Worlds explorer code (residence-walk.ts, place-interactions.ts).
//   WORLDS=/path/to/lemuria-worlds tsx worlds-walk-l61.mts      (read-only use of that checkout; nothing is written to it)
// For each type: the front door opens on approach, and a guided walker goes from the entry marker to every room.
import {readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url)), W = process.env.WORLDS ?? '/home/claude/sacredrebel/lemuria-worlds';
const walk = await import(pathToFileURL(join(W, 'app/src/worlds/residences/residence-walk.ts')).href);
const place = await import(pathToFileURL(join(W, 'app/src/game/place-interactions.ts')).href);
const idx = JSON.parse(readFileSync(join(HERE, 'interaction-index-l61.json'), 'utf8'));
const pick = process.argv.slice(2), rows: any[] = [];
/** Every simple way from level a to level b through stairs and landings, shortest first. */
function ways(ix: any, a: number, b: number): number[][] {
  const out: number[][] = [], go = (p: number[]) => { const at = p[p.length - 1]; if (at === b) { out.push(p.slice(1)); return; }
    for (const s of ix.stairs) for (const [f, t] of [[s.from, s.to], [s.to, s.from]]) if (f === at && !p.includes(t) && p.length < 5) go([...p, t]); };
  go([a]); return out.sort((x, y) => x.length - y.length);
}
for (const r of idx.rows) {
  if (pick.length && !pick.some((p) => r.type.includes(p))) continue;
  const d = JSON.parse(readFileSync(join(HERE, r.interaction), 'utf8')), ix = walk.readInteraction({nodes: [{extras: d.worlds_interaction}]});
  const w = walk.residenceWorld(ix), e = ix.markers.entry, start = {level: 0, p: {x: e[0], z: e[2]}}, miss: string[] = [], multi: string[] = [], blocked: string[] = [];
  let front = false, walked = 0;
  for (const room of ix.rooms) {
    if (!room.spot) { miss.push(room.name + ' (no spot)'); continue; }
    const goal = {level: room.level, p: {x: room.spot[0], z: room.spot[2]}};
    // One stair: the explorer's own route. More than one (a landing): the same routes chained level by level.
    let s: any = null, plannable = false, n = 0;
    for (const way of ways(ix, 0, room.level)) {
      const chain = way.slice(0, -1).map((l) => { const f = ix.levels[l].floors[0]; return {level: l, p: {x: (f.x0 + f.x1) / 2, z: (f.z0 + f.z1) / 2}}; }); chain.push(goal);
      let t = 0, doors: any = {}, lost = false; s = walk.restingWalk(start); n = chain.length;
      for (const to of chain) {
        const from = {level: s.level, p: s.loco.position}, legs = walk.planRoute(w, from, to); if (!legs) { lost = true; if (process.env.DEBUG) console.log('   no route', room.name, way, from, to); break; }
        let g = {legs, goal: to, stall: 0, last: from.p};
        while (g.legs.length && t < 300) { const m = walk.stepGuided(w, s, g, false, 0.1); s = m.state; g = m.guide; t += 0.1; if (!front) { doors = place.stepDoors(ix.doors, doors, s.loco.position, s.level, 0.1); front = doors[ix.doors[0].name]?.open === 1; } }
      }
      if (!lost) { plannable = true; break; }
    }
    if (!plannable) { miss.push(room.name); continue; }
    if (n > 1) multi.push(room.name);
    const q = s.loco.position; if (s.level !== goal.level || Math.hypot(q.x - goal.p.x, q.z - goal.p.z) > 0.6) blocked.push(room.name); else walked++;
  }
  const interior = place.interiorRooms(ix).length, labels = place.doorways(ix).map((x: any) => x.label);
  rows.push({type: r.type, rooms: ix.rooms.length, walked, multi_hop: multi, unreached: miss, stopped_short: blocked, front_door_opens: front, interior_rooms: interior, doors: labels.length, first_door: labels[0], tour_stops: place.tourPlan(ix.rooms, [], {level: 0, x: e[0], z: e[2]}).length});
  const x = rows[rows.length - 1]; console.log(`${x.type}: ${x.walked}/${x.rooms} walked, multi-hop ${multi.length}, unreached ${JSON.stringify(miss)}, short ${JSON.stringify(blocked)}, front ${front}`);
}
const sum = (k: string) => rows.reduce((n, r) => n + (Array.isArray(r[k]) ? r[k].length : r[k]), 0);
const out = {schema: 'bm-arch-worlds-walk/1', revision: 'L61', worlds_commit: process.env.WORLDS_COMMIT ?? null, types: rows.length, rooms: sum('rooms'), walked: sum('walked'), needs_multi_hop: sum('multi_hop'), unreached: sum('unreached'), stopped_short: sum('stopped_short'), front_doors_open: rows.filter((r) => r.front_door_opens).length, rows};
if (!pick.length) writeFileSync(join(HERE, 'worlds-walk-l61.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({...out, rows: undefined}));
process.exit(out.unreached || out.stopped_short ? 1 : 0);
