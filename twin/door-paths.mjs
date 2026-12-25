// A short gravel path from the ground up to a door, and low shrubs beside it, made from the drives' gravel and the land's own shrubs. A concept picture: no land, parcel or drive changes.
const STEP = .6, FAR = 45, OPEN = 12;   // metres: between two points of a path; to a drive it may lead to; its length where no drive is near
export const HALF = 1.5;                // half the path's width
const nearest = (line, x, y) => { let best = null, least = 1e9; for (let i = 0; i+1 < line.length; i++){ const [a, b] = line[i], dx = line[i+1][0]-a, dy = line[i+1][1]-b, t = Math.max(0, Math.min(1, ((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy || 1))), p = [a+dx*t, b+dy*t], d = Math.hypot(p[0]-x, p[1]-y); if (d < least){ least = d; best = p; } } return [best, least]; };
/** From a, leaving in the direction c-a, to e: a soft bend, a point every STEP metres. */
const bend = (a, c, e) => { const n = Math.max(2, Math.ceil((Math.hypot(c[0]-a[0], c[1]-a[1])+Math.hypot(e[0]-c[0], e[1]-c[1]))/STEP)); return Array.from({length:n+1}, (_, i) => { const t = i/n, s = 1-t; return [s*s*a[0]+2*s*t*c[0]+t*t*e[0], s*s*a[1]+2*s*t*c[1]+t*t*e[1]]; }); };
/** at: where the door's steps or the bank meet the land. out: the direction away from the door, length 1. free(x, y): nothing stands or lies there. drives: lines it may lead to.
    To the nearest drive in front of the door if the way is free, else a few metres into the open, round what stands there. */
export function pathLine(at, [ox, oy], free, drives = []){
  const along = d => [at[0]+ox*d, at[1]+oy*d], reach = line => { const i = line.findIndex(([x, y]) => !free(x, y)); return i < 0 ? line : line.slice(0, i); };
  const goals = drives.map(l => nearest(l, ...at)).filter(([p, d]) => p && d > 3 && d < FAR && (p[0]-at[0])*ox+(p[1]-at[1])*oy > d*.25).sort((a, b) => a[1]-b[1]);
  if (goals.length){ const [p, d] = goals[0], line = bend(at, along(Math.min(7, d/2)), p); if (reach(line) === line) return line; }
  let best = []; for (const a of [0, .4, -.4, .8, -.8]){ const c = Math.cos(a), s = Math.sin(a), line = bend(at, along(OPEN*.4), [at[0]+(ox*c-oy*s)*OPEN, at[1]+(ox*s+oy*c)*OPEN]), free = reach(line); if (free === line) return line; if (free.length > best.length) best = free; }
  return best.length > 3 ? best : []; }
/** Shrubs in loose pairs beside a path, never on it. rand(i): 0 to 1, the same every time. */
export function shrubsBeside(line, free, rand){ const list = [], every = Math.round(3.4/STEP);
  for (let i = 2; i+1 < line.length && list.length < 12; i += every) for (const side of [1, -1]){ const k = rand(i*2+(side > 0)); if (k < .22) continue; const [x, y] = line[i], dx = line[i+1][0]-x, dy = line[i+1][1]-y, l = Math.hypot(dx, dy) || 1, off = side*(HALF+.75+k*.7), p = [x-dy/l*off, y+dx/l*off]; if (free(...p)) list.push({x:p[0], y:p[1], s:.24+k*.16, v:'chaparral', door:true}); }
  return list; }
