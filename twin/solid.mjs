// What a drawn building leaves to a walker, read from the building's own triangles: where feet stand and how high, and where the body stops.
// One height for every 25 cm. Only what is reached on foot from the land around it counts as open: a base by its steps, a garden by its edge.
// The rest (walls, pools, closed rooms, roofs, a base without steps) is solid, so nobody can be shut in.
const CELL = .25, BIN = .2, OUT = 1, STEP = .35, CLIMB = .75, LOW = .6, HEAD = 1.65;   // metres; CLIMB: a step's rise on an earth bank, walked up to about 65 degrees

/** parts: [{pos, idx, m (a 4x4 matrix's elements, into the building's frame: x along its width, y up, z against its depth), water, earth, colour(i): a corner's [r, g, b]}]; what is leaf green (crowns, shrubs) stops nobody; ground(u, v): the land's height, which under `earth` (a bank) is no longer ground;
    step: the highest ledge a person steps onto here.
    at(u, v): a height to stand on, undefined where that is the land itself, null where the body stops.
    drop(u, v): beside a ledge there is no room for a body from below, but who comes from above may pass: {from, to} in metres of height, land: down on the natural ground, else undefined. */
export function shapeOf(what){ const work = shaping(what); let r; do r = work.next(); while (!r.done); return r.value; }
/** The same in small pieces, so that no picture waits for it. */
export function* shaping({parts, ground, step = STEP}){
  let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9, high = -1e9; const A = [0,0,0], B = [0,0,0], C = [0,0,0], put = (o, q, pos, m) => { const a = pos[q*3], b = pos[q*3+1], c = pos[q*3+2]; if (m){ o[0] = m[0]*a+m[4]*b+m[8]*c+m[12]; o[1] = m[1]*a+m[5]*b+m[9]*c+m[13]; o[2] = m[2]*a+m[6]*b+m[10]*c+m[14]; } else { o[0] = a; o[1] = b; o[2] = c; } };
  for (const {pos, idx, m, from = 0, to = idx?.length ?? pos.length/3} of parts) for (let t = from; t < to; t++){ put(A, idx ? idx[t] : t, pos, m); x0 = Math.min(x0, A[0]); x1 = Math.max(x1, A[0]); z0 = Math.min(z0, A[2]); z1 = Math.max(z1, A[2]); high = Math.max(high, A[1]); if (!(t%6000)) yield; } if (x1 < x0) return {at:() => undefined, drop:() => undefined};
  x0 -= OUT; z0 -= OUT; const nx = Math.ceil((x1+OUT-x0)/CELL), nz = Math.ceil((z1+OUT-z0)/CELL), n = nx*nz, land = new Float32Array(n), planes = [];
  const leafy = ([r, g, b]) => g > r*1.4 && g > b*1.5;   // no wall, lawn, sedum roof or pool in the models is that green
  let low = 1e9, done = 0; for (let j = 0; j < nz; j++){ if (!(j%5)) yield; for (let i = 0; i < nx; i++){ const g = land[j*nx+i] = ground(x0+(i+.5)*CELL, -(z0+(j+.5)*CELL)); if (g < low) low = g; } } low -= BIN;
  const BINS = Math.ceil((high+HEAD-low)/BIN)+1, buried = new Uint8Array(n), owner = new Int32Array(n*BINS), full = new Uint8Array(n*BINS), top = low+BINS*BIN;   // owner: which flat triangle lies there, counted from 1
  const level = (o, id = owner[o]) => { const k = o%BINS, c = (o-k)/BINS, i = c%nx, j = (c-i)/nx, [y, a, b] = planes[id-1]; return Math.max(low+k*BIN, Math.min(low+(k+1)*BIN, y+a*(x0+(i+.5)*CELL)+b*(z0+(j+.5)*CELL))); };
  for (const {pos, idx, m, water, earth, colour, from = 0, to = idx?.length ?? pos.length/3} of parts) for (let t = from; t+2 < to; t += 3){ if (!(t%600) || done > 6000){ done = 0; yield; }
    if (colour && leafy(colour(idx ? idx[t] : t))) continue;
    put(A, idx ? idx[t] : t, pos, m); put(B, idx ? idx[t+1] : t+1, pos, m); put(C, idx ? idx[t+2] : t+2, pos, m);
    if (Math.min(A[1], B[1], C[1]) > top || Math.max(A[1], B[1], C[1]) < low) continue;
    let p = A, q = B, r = C; const len = (a, b) => (a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2; { const ab = len(A, B), bc = len(B, C), ca = len(C, A); if (bc > ab && bc >= ca){ p = B; q = C; r = A; } else if (ca > ab){ p = C; q = A; r = B; } }   // p-q the longest side
    const ex = q[0]-p[0], ey = q[1]-p[1], ez = q[2]-p[2], fx = r[0]-p[0], fy = r[1]-p[1], fz = r[2]-p[2], X = ey*fz-ez*fy, Y = ez*fx-ex*fz, Z = ex*fy-ey*fx, area = Math.hypot(X, Y, Z), L = Math.hypot(ex, ey, ez); if (!(area > 1e-7)) continue;
    const flat = Math.abs(Y)/area > (earth ? .4 : .7), id = flat && !water ? planes.push([p[1]+(X*p[0]+Z*p[2])/Y, -X/Y, -Z/Y, earth ? CLIMB : step]) : 0, rows = Math.ceil(area/L/.15);
    for (let a = 0; a <= rows; a++){ const e = a/rows, many = Math.ceil(L*(1-e)/.15); done += many; for (let b = 0; b <= many; b++){ const f = many ? b/many*(1-e) : 0, x = p[0]+ex*f+fx*e, y = p[1]+ey*f+fy*e, z = p[2]+ez*f+fz*e, i = Math.floor((x-x0)/CELL), j = Math.floor((z-z0)/CELL); if (i < 0 || j < 0 || i >= nx || j >= nz) continue;
      if (earth && y > land[j*nx+i]+.02) buried[j*nx+i] = 1;
      const k = Math.floor((y-low)/BIN); if (k < 0 || k >= BINS) continue; const o = (j*nx+i)*BINS+k;
      if (water) full.fill(1, o, Math.min(o+7, (j*nx+i+1)*BINS)); else { if (!earth) full[o] = 1; if (flat && owner[o] !== id && (!owner[o] || level(o, id) > level(o))) owner[o] = id; } } } }
  // from the edge inwards, never more than a step up or down between neighbours
  const H = new Float32Array(n).fill(NaN), who = new Int32Array(n).fill(0), queue = [];
  const KNEE = step > STEP ? step*2 : LOW;   // on a steep flight two treads reach into a body's width
  /** Nothing from knee to head within a body's width, its feet at h. */
  const airy = (i, j, h) => { const a = Math.max(0, Math.floor((h+KNEE-low)/BIN)), b = Math.min(BINS-1, Math.floor((h+HEAD-low)/BIN)); for (let J = Math.max(0, j-1); J <= Math.min(nz-1, j+1); J++) for (let I = Math.max(0, i-1); I <= Math.min(nx-1, i+1); I++) for (let o = (J*nx+I)*BINS+a, e = (J*nx+I)*BINS+b; o <= e; o++) if (full[o]) return false; return true; };
  /** Room to stand: and nothing else to stand on right over the feet. */
  const room = (i, j, h) => { if (!airy(i, j, h)) return false;
    for (let o = (j*nx+i)*BINS, b = Math.min(BINS-1, Math.floor((h+HEAD-low)/BIN)), k = Math.max(0, Math.floor((h-low)/BIN)); k <= b; k++) if (owner[o+k] && level(o+k) > h+.03) return false; return true; };
  const reach = (i, j, h) => { const c = j*nx+i, o = c*BINS; for (let k = Math.min(BINS-1, Math.floor((h+CLIMB-low)/BIN)); k >= 0 && low+(k+1)*BIN > h-CLIMB; k--){ if (!owner[o+k]) continue; const f = level(o+k), rise = planes[owner[o+k]-1][3]; if (f > h+rise || f < h-rise) continue; if (land[c] > f) break; if (room(i, j, f)) return take(c, f, owner[o+k]); } const g = land[c]; if (!buried[c] && Math.abs(g-h) <= step && room(i, j, g)) take(c, g, 0); };
  const take = (c, h, k) => { if (h > H[c]+.02 || H[c] !== H[c]){ H[c] = h; who[c] = k; queue.push(c); } };   // where two ways cross, the upper one: a bridge is walked on, not through
  for (let i = 0; i < nx; i++) for (const j of [0, nz-1]) reach(i, j, land[j*nx+i]); for (let j = 0; j < nz; j++) for (const i of [0, nx-1]) reach(i, j, land[j*nx+i]);
  for (let q = 0; q < queue.length; q++){ if (!(q%2000)) yield; const c = queue[q], i = c%nx, j = (c-i)/nx, h = H[c]; if (i) reach(i-1, j, h); if (i < nx-1) reach(i+1, j, h); if (j) reach(i, j-1, h); if (j < nz-1) reach(i, j+1, h); }
  // a cell the rays between two floors missed: its neighbours stand, nothing is in it
  for (let c = nx; c < n-nx; c++){ if (H[c] === H[c]) continue; const by = [c-1, c+1, c-nx, c+nx].filter(k => H[k] === H[k]); if (by.length < 3) continue; const k = by.reduce((a, b) => H[b] < H[a] ? b : a), h = H[k], o = c*BINS; if (!airy(c%nx, (c-c%nx)/nx, h)) continue; let bare = true; for (let q = Math.floor((h+.25-low)/BIN); bare && q < Math.floor((h+LOW-low)/BIN); q++) bare = !full[o+q]; if (bare){ H[c] = h; who[c] = who[k]; } }
  const drops = new Map(), EDGE = 3; for (let j = 0; j < nz; j++){ if (!(j%5)) yield; for (let i = 0; i < nx; i++){ const c = j*nx+i; if (H[c] === H[c]) continue; let from = -1e9, to = 1e9, land = false; for (let J = Math.max(0, j-EDGE); J <= Math.min(nz-1, j+EDGE); J++) for (let I = Math.max(0, i-EDGE); I <= Math.min(nx-1, i+EDGE); I++){ const h = H[J*nx+I]; if (h > from) from = h; if (h < to && planes[who[J*nx+I]-1]?.[3] !== CLIMB){ to = h; land = !who[J*nx+I]; } }   // a bank is walked down, not dropped off
    if (from-to > step && airy(i, j, from)) drops.set(c, {from, to, land}); } }
  { const next = [...drops.keys()].filter(c => [c-1, c+1, c-nx, c+nx].some(k => H[k] < drops.get(c).from-step)), good = new Set(next); for (const c of next) for (const k of [c-1, c+1, c-nx, c+nx]) if (drops.has(k) && !good.has(k)){ good.add(k); next.push(k); } for (const c of drops.keys()) if (!good.has(c)) drops.delete(c); }   // only where the way down goes on
  const used = new Map(), kept = []; for (let c = 0; c < n; c++) if (who[c]){ let k = used.get(who[c]); if (k === undefined){ used.set(who[c], k = kept.push(planes[who[c]-1])); } who[c] = k; }
  return lookup({x0, z0, nx, nz, step, H, who, kept, drops});
}
/** The finished shape, made apart from shaping(): made inside, it would hold on to that function's working grids, 3 MB a building. */
function lookup({x0, z0, nx, nz, step, H, who, kept, drops}){
  const cell = (u, v) => { const i = Math.floor((u-x0)/CELL), j = Math.floor((-v-z0)/CELL); return i < 0 || j < 0 || i >= nx || j >= nz ? -1 : j*nx+i; };
  return {step, drop:(u, v) => drops.get(cell(u, v)), at(u, v){ const c = cell(u, v); if (c < 0) return undefined; const h = H[c]; if (h !== h) return null; if (!who[c]) return undefined; const [y, a, b] = kept[who[c]-1]; return Math.max(h-BIN, Math.min(h+BIN, y+a*u-b*v)); }};
}
