// The steps of a base: a flight in the middle of each side, since a model's own door may face any of them. Steps of about 17 cm, treads of 32 cm.
const SPARE = 2, MOST = 24, EDGE = .05;   // SPARE: treads under the ground, since the finer land that arrives near the walker can lie lower; EDGE: the base's top over the floor's zero
export const TREAD = .32;
/** The height of one step on a base h high. */
export const riser = h => h/Math.max(1, Math.min(14, Math.ceil(h/.17)));
const wideOf = len => Math.min(3.2, len*.4), SIDES = (W, D) => [[0, W, D/2], [1, W, D/2], [2, D, W/2], [3, D, W/2]];
/** Where the floor ends in the middle of each side, and how high it lies there: a model's own terrace may reach over its base, and a path of flat stones may go on from it. tris: flat [x, y, z] corners, nine numbers a triangle, y over the floor's zero, z against the depth. */
export function floorEdges(tris, W, D){
  return SIDES(W, D).map(([side, len, wall]) => { const half = wideOf(len)/2, spans = [], turn = side === 0 ? (x, z) => [x, -z] : side === 1 ? (x, z) => [x, z] : side === 2 ? (x, z) => [z, -x] : (x, z) => [z, x];
    for (let i = 0; i < tris.length; i += 9){ const y = [tris[i+1], tris[i+4], tris[i+7]]; if (Math.max(...y) > .4 || Math.min(...y) < -.1) continue; const p = [0, 3, 6].map(k => turn(tris[i+k], tris[i+k+2]));
      const area = Math.abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(p[1][1]-p[0][1])); if (area < .02 || Math.max(...y)-Math.min(...y) > .05) continue;
      let c = p; for (const s of [1, -1]) c = c.flatMap((a, k) => { const b = c[(k+1)%c.length], A = s*a[0] <= half, B = s*b[0] <= half, at = () => { const t = (s*half-a[0])/(b[0]-a[0]); return [s*half, a[1]+(b[1]-a[1])*t]; }; return [...(A ? [a] : []), ...(A !== B ? [at()] : [])]; });
      if (c.length > 2) spans.push([Math.min(...c.map(q => q[1])), Math.max(...c.map(q => q[1])), Math.max(...y)]); }
    let out = wall, top = EDGE, grown = true; while (grown){ grown = false; for (const [a, b, y] of spans) if (a <= out+.8 && b > out+.02 && b-a > .35 && b < wall+10){ out = b; top = y; grown = true; } }
    return {out, top}; }); }
/** W, D, h: the base. land(u, v): the ground's height over the foot of the base, u along the width, v against the depth. edges: floorEdges.
    Each flight goes on down, with the same steps, until it stands in the ground. Under a terrace or a path that reaches over the base stands stone, so nothing hangs in the air.
    Returns boxes [side, wide, top, foot, out, deep]: heights over the foot of the base, out from the middle to the box's middle. */
export function flights(W, D, h, land = () => 0, edges = floorEdges([], W, D)){ const list = []; if (!(h >= .35)) return list;
  for (const [side, len, base] of SIDES(W, D)){ const wide = wideOf(len), {out:wall, top} = edges[side], high = h+top-EDGE, rise = riser(high), n = Math.round(high/rise), at = (o, a) => side === 0 ? land(a, o) : side === 1 ? land(a, -o) : side === 2 ? land(-o, a) : land(o, a);
    const low = o => Math.min(...[-.5, 0, .5].map(k => at(wall+o, k*wide))); let more = 0; while (more < MOST && low(TREAD*(n+more)+.1) < -more*rise) more++; if (more) more = Math.min(MOST, more+SPARE);
    if (wall > base+.1) list.push([side, wide, h-EDGE, -more*rise, (wall+base)/2, wall-base]);
    for (let k = -more; k < n; k++) list.push([side, wide, rise*(k+1), -more*rise, wall+TREAD*(n-k-.5), TREAD]); }
  return list; }
