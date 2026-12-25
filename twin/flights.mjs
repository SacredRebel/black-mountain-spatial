// The steps of a base: a flight at the door of each side, or in the middle where nothing tells of a door. Steps of about 17 cm, treads of 32 cm.
const SPARE = 2, MOST = 24, EDGE = .05;   // SPARE: treads under the ground, since the finer land that arrives near the walker can lie lower; EDGE: the base's top over the floor's zero
export const TREAD = .32;
/** The height of one step on a base h high. */
export const riser = h => h/Math.max(1, Math.min(14, Math.ceil(h/.17)));
const wideOf = len => Math.min(3.2, len*.4), SIDES = (W, D) => [[0, W, D/2], [1, W, D/2], [2, D, W/2], [3, D, W/2]];
const turned = side => side === 0 ? (x, z) => [x, -z] : side === 1 ? (x, z) => [x, z] : side === 2 ? (x, z) => [z, -x] : (x, z) => [z, x];
/** Where the door of each side is, in metres along it from its middle; null: a wall without one. As long as the front (side 1) shows none, a closed one may be anywhere: then a wall counts as its middle.
    Read at the height of a body: an opening of .8 to 5 m with wall on both sides is a door, one across the middle is taken as it is. */
export function doorways(tris, W, D){ const BIN = .2, IN = 1.5, found = SIDES(W, D).map(([side, len, wall]) => { const turn = turned(side), n = Math.round(len/BIN), shut = new Uint8Array(n);
    for (let i = 0; i < tris.length; i += 9){ const p = [0, 3, 6].map(k => [...turn(tris[i+k], tris[i+k+2]), tris[i+k+1]]), o = p.map(q => q[1]), y = p.map(q => q[2]); if (Math.max(...y) < .5 || Math.min(...y) > 1.7 || Math.max(...o) < wall-IN || Math.min(...o) > wall+.2) continue;
      const e = p[1].map((c, k) => c-p[0][k]), f = p[2].map((c, k) => c-p[0][k]), ne = Math.ceil(Math.hypot(...e)/.19), nf = Math.ceil(Math.hypot(...f)/.19);
      for (let a = 0; a <= ne; a++) for (let b = 0; b <= nf*(1-a/ne); b++){ const q = p[0].map((c, k) => c+e[k]*a/ne+f[k]*b/nf); if (q[2] < .5 || q[2] > 1.7 || q[1] < wall-IN || q[1] > wall+.2) continue; const k = Math.floor((q[0]+len/2)/BIN); if (k >= 0 && k < n) shut[k] = 1; } }
    const gaps = []; for (let k = 0, from = 0; k <= n; k++) if (k === n || shut[k]){ if ((k-from)*BIN >= .79) gaps.push([from*BIN-len/2, k*BIN-len/2, from > 0 && k < n]); from = k+1; }
    if (gaps.some(([a, b]) => Math.min(b, .6)-Math.max(a, -.6) >= .79)) return 0;
    const doors = gaps.filter(([a, b, walled]) => walled && b-a <= 5 && Math.max(-a, b) < len/2-.7).sort((a, b) => (b[1]-b[0])-(a[1]-a[0]) || Math.abs(a[0]+a[1])-Math.abs(b[0]+b[1])); return doors.length ? (doors[0][0]+doors[0][1])/2 : null; });
  return found[1] === null ? found.map(d => d ?? 0) : found; }
/** Where the floor ends in front of the door (at, metres from the middle) of each side, and how high it lies there: a model's own terrace may reach over its base, and a path of flat stones may go on from it. tris: flat [x, y, z] corners, nine numbers a triangle, y over the floor's zero, z against the depth. */
export function floorEdges(tris, W, D, doors = [0, 0, 0, 0]){
  return SIDES(W, D).map(([side, len, wall]) => { const half = wideOf(len)/2, spans = [], turn = turned(side), mid = doors[side]; if (mid === null) return null;
    for (let i = 0; i < tris.length; i += 9){ const y = [tris[i+1], tris[i+4], tris[i+7]]; if (Math.max(...y) > .4 || Math.min(...y) < -.1) continue; const p = [0, 3, 6].map(k => { const q = turn(tris[i+k], tris[i+k+2]); q[0] -= mid; return q; });
      const area = Math.abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(p[1][1]-p[0][1])); if (area < .02 || Math.max(...y)-Math.min(...y) > .05) continue;
      let c = p; for (const s of [1, -1]) c = c.flatMap((a, k) => { const b = c[(k+1)%c.length], A = s*a[0] <= half, B = s*b[0] <= half, at = () => { const t = (s*half-a[0])/(b[0]-a[0]); return [s*half, a[1]+(b[1]-a[1])*t]; }; return [...(A ? [a] : []), ...(A !== B ? [at()] : [])]; });
      if (c.length > 2) spans.push([Math.min(...c.map(q => q[1])), Math.max(...c.map(q => q[1])), Math.max(...y)]); }
    let out = wall, top = EDGE, grown = true; while (grown){ grown = false; for (const [a, b, y] of spans) if (a <= out+.8 && b > out+.02 && b-a > .35 && b < wall+10){ out = b; top = y; grown = true; } }
    return mid ? {out, top, at:mid} : {out, top}; }); }
/** W, D, h: the base. land(u, v): the ground's height over the foot of the base, u along the width, v against the depth. edges: floorEdges; a side without one gets no flight.
    Each flight goes on down, with the same steps, until it stands in the ground. Under a terrace or a path that reaches over the base stands stone, so nothing hangs in the air.
    Returns boxes [side, wide, top, foot, out, deep, along]: heights over the foot of the base, out from the middle to the box's middle, along the side from its middle. */
export function flights(W, D, h, land = () => 0, edges = floorEdges([], W, D)){ const list = []; if (!(h >= .35)) return list;
  for (const [side, len, base] of SIDES(W, D)){ if (!edges[side]) continue; const wide = wideOf(len), {out:wall, top, at:mid = 0} = edges[side], high = h+top-EDGE, rise = riser(high), n = Math.round(high/rise), at = (o, a) => side === 0 ? land(mid+a, o) : side === 1 ? land(mid+a, -o) : side === 2 ? land(-o, a-mid) : land(o, a-mid);
    const low = o => Math.min(...[-.5, 0, .5].map(k => at(wall+o, k*wide))); let more = 0; while (more < MOST && low(TREAD*(n+more)+.1) < -more*rise) more++; if (more) more = Math.min(MOST, more+SPARE);
    if (wall > base+.1) list.push([side, wide, h-EDGE, -more*rise, (wall+base)/2, wall-base, mid]);
    for (let k = -more; k < n; k++) list.push([side, wide, rise*(k+1), -more*rise, wall+TREAD*(n-k-.5), TREAD, mid]); }
  return list; }
