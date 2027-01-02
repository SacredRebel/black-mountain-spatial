// Ways across the land: the route network, the movement grid and the route finder. Pure: no page, no three.js.
// Data: twin/data/open-world.json (scripts/l70/build_open_world.py). Frame: metres east and north, as everywhere in the twin.
export const KINDS = ['highway', 'road', 'track', 'trail', 'drive', 'path', 'cross-country'];
const [HWY, ROAD, TRACK, TRAIL, DRIVE, PATH, OPEN] = KINDS.keys();
export const KIND_NAME = {highway:'highway', road:'road', track:'existing track', trail:'existing trail', drive:'proposed drive', path:'proposed path', 'cross-country':'open ground, no path'};
/** Metres an hour on the flat, and how much a metre of each kind counts. Infinity: not allowed. */
export const PROFILES = {
  walk:   {name:'On foot',      speed:4800,  weight:[4,1.1,1,1,1.05,.95,1.35]},
  gentle: {name:'Gentlest way', speed:3600,  weight:[6,1.1,1.1,1.2,1,1,1.6], gentle:true},
  drive:  {name:'By car',       speed:22000, weight:[1,1,1.5,Infinity,1.2,Infinity,Infinity], onFoot:true},
  cycle:  {name:'By bicycle',   speed:14000, weight:[2.5,1,1.2,1.4,1,1.3,Infinity], onFoot:true},
  ride:   {name:'On horseback', speed:9000,  weight:[8,1.4,1,1,1.4,1.1,1.5]},
};
const FOOT = 4800, LIMITS = [5, 8.33, 12, 20];

export function openNetwork(data){
  if (data?.schema !== 'bmr-open-world/1') throw Error('open-world data');
  const edges = data.edges.map((e, id) => { const n = e[14].length/2, p = new Float32Array(n*2), z = new Float32Array(n);
    for (let i = 0; i < n; i++){ p[i*2] = e[14][i*2]/2; p[i*2+1] = e[14][i*2+1]/2; z[i] = e[15][i]/10; }
    return {id, a:e[0], b:e[1], kind:e[2], s:e[3], name:data.names[e[4]], ranch:!!(e[5]&1), kept:!!(e[5]&2), L:e[6], steep:e[7], over:e.slice(8,12), up:e[12], down:e[13], p, z, n}; });
  let nodes = 0; for (const e of edges) nodes = Math.max(nodes, e.a+1, e.b+1);
  const out = Array.from({length:nodes}, () => []); for (const e of edges){ out[e.a].push(e); if (e.b !== e.a) out[e.b].push(e); }
  const places = new Map(data.places.map(p => [p.id, p])), cells = new Map(), C = 60;
  edges.forEach(e => { for (let i = 1; i < e.n; i++){ const x0 = Math.min(e.p[i*2-2], e.p[i*2]), x1 = Math.max(e.p[i*2-2], e.p[i*2]), y0 = Math.min(e.p[i*2-1], e.p[i*2+1]), y1 = Math.max(e.p[i*2-1], e.p[i*2+1]);
    for (let c = Math.floor(x0/C); c <= Math.floor(x1/C); c++) for (let r = Math.floor(y0/C); r <= Math.floor(y1/C); r++){ const k = c*1000+r; (cells.get(k) || cells.set(k, []).get(k)).push(e, i); } } });
  /** The closest point of the network, among kinds the caller accepts. */
  function nearest(x, y, ok = () => true, far = 60){
    let best = null, d2 = far*far; const R = Math.ceil(far/C), c0 = Math.floor(x/C), r0 = Math.floor(y/C);
    for (let ring = 0; ring <= R; ring++){ if (best && (ring-1)*C > Math.sqrt(d2)) break;
      for (let c = c0-ring; c <= c0+ring; c++) for (let r = r0-ring; r <= r0+ring; r++){ if (Math.max(Math.abs(c-c0), Math.abs(r-r0)) !== ring) continue; const l = cells.get(c*1000+r); if (!l) continue;
        for (let k = 0; k < l.length; k += 2){ const e = l[k], i = l[k+1]; if (!ok(e)) continue; const ax = e.p[i*2-2], ay = e.p[i*2-1], dx = e.p[i*2]-ax, dy = e.p[i*2+1]-ay, q = dx*dx+dy*dy, t = q ? Math.max(0, Math.min(1, ((x-ax)*dx+(y-ay)*dy)/q)) : 0, px = ax+dx*t, py = ay+dy*t, w = (px-x)**2+(py-y)**2;
          if (w < d2){ d2 = w; best = {e, i, t, x:px, y:py, dx, dy}; } } } }
    if (best) best.d = Math.sqrt(d2); return best; }
  return {data, edges, out, places, nearest, nodes};
}

/** What one edge costs, in seconds at the profile's pace. rise: metres climbed in the direction of travel. */
function cost(P, e, forward, foot = false){
  let w = P.weight[e.kind], v = P.speed; if (foot){ if (e.kind === HWY) return Infinity; w = 8*PROFILES.walk.weight[e.kind]; v = FOOT; } else if (w === Infinity) return Infinity;   // walking to or from the car counts for a lot
  let s = e.L*w/v*3600+(forward ? e.up : e.down)*(v === FOOT || P.speed <= FOOT ? 6 : 1.5);
  if (P.gentle) s += (e.over[0]*1.5+e.over[1]*12+e.over[2]*20+e.over[3]*30)/v*3600; else s += e.over[3]*2/v*3600;
  return e.ranch ? s : s*3;                                    // stay on the ranch where there is a choice
}
/** Smallest-first queue of [key, value]. */
function heap(){ const h = []; return {get size(){ return h.length; },
  push(k, v){ let i = h.push([k, v])-1; while (i){ const p = (i-1)>>1; if (h[p][0] <= h[i][0]) break; [h[p], h[i]] = [h[i], h[p]]; i = p; } },
  pop(){ const top = h[0], last = h.pop(); if (h.length){ h[0] = last; let i = 0; for (;;){ let m = i; for (const c of [2*i+1, 2*i+2]) if (c < h.length && h[c][0] < h[m][0]) m = c; if (m === i) break; [h[m], h[i]] = [h[i], h[m]]; i = m; } } return top; }}; }

const slice = (e, from, to) => { const o = [], back = from > to, [a, b] = back ? [to, from] : [from, to]; let run = 0;        // the part of an edge between two distances along it
  const at = d => { let q = 0; for (let i = 1; i < e.n; i++){ const l = Math.hypot(e.p[i*2]-e.p[i*2-2], e.p[i*2+1]-e.p[i*2-1]); if (q+l >= d || i === e.n-1){ const t = l ? Math.min(1, Math.max(0, (d-q)/l)) : 0; return [e.p[i*2-2]+(e.p[i*2]-e.p[i*2-2])*t, e.p[i*2-1]+(e.p[i*2+1]-e.p[i*2-1])*t, e.z[i-1]+(e.z[i]-e.z[i-1])*t]; } q += l; } };
  o.push(at(a)); for (let i = 0; i < e.n; i++){ if (i) run += Math.hypot(e.p[i*2]-e.p[i*2-2], e.p[i*2+1]-e.p[i*2-1]); if (run > a+.05 && run < b-.05) o.push([e.p[i*2], e.p[i*2+1], e.z[i]]); } o.push(at(b)); return back ? o.reverse() : o; };
const along = (e, i, t) => { let d = 0; for (let k = 1; k < i; k++) d += Math.hypot(e.p[k*2]-e.p[k*2-2], e.p[k*2+1]-e.p[k*2-1]); return d+t*Math.hypot(e.p[i*2]-e.p[i*2-2], e.p[i*2+1]-e.p[i*2-1]); };

/** The way from a spot {x,y} or a place id to a place id. scenario: what is taken as built (0 today). null when there is none. */
export function findRoute(net, from, to, opt = {}){
  const r = search(net, from, to, opt); if (opt.profile !== 'gentle' || !r) return r;
  const w = search(net, from, to, {...opt, profile:'walk'}); return w && steepness(w) < steepness(r) ? {...w, profile:'gentle'} : r;   // the direct way is sometimes the gentler one
}
/** Metres steeper than a ramp, with the steepest stretches counted again. */
export const steepness = r => r.over[8.33]+r.over[12]+2*r.over[20];
function search(net, from, to, {profile = 'walk', scenario = 0, height = null, pathOnly = false, ranchOnly = false} = {}){
  const P = PROFILES[profile], goal = net.places.get(to), start = typeof from === 'string' ? net.places.get(from) : null; if (!P || !goal || goal.node < 0) return null;
  // A car or bicycle has three parts: walk to it, ride, walk on. Each part is a layer of the search; there is no way back up.
  const built = e => e.s <= Math.max(scenario, goal.s) && (!pathOnly || e.kind !== OPEN && e.kind !== HWY) && (!ranchOnly || e.ranch), N = net.nodes, layers = P.onFoot ? 3 : 1, D = new Float64Array(N*layers).fill(Infinity), via = new Array(N*layers), Q = heap(); let near = null, whole = 0;
  const reach = (k, c, v) => { if (c < D[k]){ D[k] = c; via[k] = v; Q.push(c, k); } }, onFoot = l => layers === 3 && l !== 1;
  if (start) reach(start.node, 0, null);
  else { near = net.nearest(from.x, from.y, e => built(e) && e.kind !== HWY, 2500); if (!near || pathOnly && near.d>3) return null; const e = near.e; near.s = along(e, near.i, near.t); for (let i = 1; i < e.n; i++) whole += Math.hypot(e.p[i*2]-e.p[i*2-2], e.p[i*2+1]-e.p[i*2-1]); near.whole = whole;
    for (const [n, fwd] of [[e.a, false], [e.b, true]]) for (let l = 0; l < Math.min(2, layers); l++){ const share = whole ? (fwd ? whole-near.s : near.s)/whole : 0, c = cost(P, e, fwd, onFoot(l)); if (c < Infinity) reach(l*N+n, c*share, {first:true, e, fwd, foot:onFoot(l)}); } }
  let end = -1;
  while (Q.size){ const [d, k] = Q.pop(); if (d > D[k]) continue; const n = k%N, l = (k-n)/N; if (n === goal.node){ end = k; break; }
    if (l < layers-1) reach(k+N, d, {k, stay:true});
    for (const e of net.out[n]){ if (!built(e)) continue; const fwd = e.a === n, c = cost(P, e, fwd, onFoot(l)); if (c < Infinity) reach(l*N+(fwd ? e.b : e.a), d+c, {e, fwd, k, foot:onFoot(l)}); } }
  if (end < 0) return null;
  const steps = []; for (let k = end; via[k]; k = via[k].k){ if (!via[k].stay) steps.push(via[k]); if (via[k].first) break; } steps.reverse();
  const pts = [], legs = []; let last = null;
  if (near && near.d > 1){ const a = [from.x, from.y, height ? height(from.x, from.y) : near.e.z[near.i]]; pts.push(a); const b = [near.x, near.y, height ? height(near.x, near.y) : near.e.z[near.i]]; legs.push(last = {kind:'cross-country', name:'', from:0, L:near.d, ranch:true, foot:true}); pts.push(b); }
  for (const v of steps){ const {e, fwd} = v, q = v.first ? slice(e, near.s, fwd ? near.whole : 0) : fwd ? slice(e, 0, 1e9) : slice(e, 1e9, 0), kind = KINDS[e.kind];
    const L = q.reduce((s, p, i) => i ? s+Math.hypot(p[0]-q[i-1][0], p[1]-q[i-1][1]) : 0, 0); if (!last || last.kind !== kind || last.name !== e.name || last.foot !== v.foot) legs.push(last = {kind, name:e.name, from:Math.max(0, pts.length-1), L:0, ranch:true, foot:v.foot}); last.L += L; if (!e.ranch) last.ranch = false; if (e.kept) last.kept = true;
    for (const p of q){ const o = pts.at(-1); if (!o || Math.hypot(p[0]-o[0], p[1]-o[1]) > .05) pts.push(p); } }
  if (!pts.length) pts.push([...goal.at, height ? height(...goal.at) : 0]);
  return {...measure(pts, P, legs), points:pts, legs, profile, to, scenario};
}
/** Length, climb and honest grades of a line of [x, y, z], taken over 20 m pieces. */
export function measure(pts, P = PROFILES.walk, legs = null){
  let L = 0; const d = [0]; for (let i = 1; i < pts.length; i++) d.push(L += Math.hypot(pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1]));
  const n = Math.max(1, Math.round(L/20)), over = [0, 0, 0, 0]; let k = 1, up = 0, down = 0, steepest = 0, prev = pts[0]?.[2] ?? 0;
  for (let i = 1; i <= n && L > 3; i++){ const q = L*i/n; while (k < d.length-1 && d[k] < q) k++; const t = d[k]-d[k-1] ? (q-d[k-1])/(d[k]-d[k-1]) : 0, z = pts[k-1][2]+(pts[k][2]-pts[k-1][2])*t, g = Math.abs(z-prev)/(L/n)*100; steepest = Math.max(steepest, g); LIMITS.forEach((lim, j) => { if (g > lim) over[j] += L/n; }); z > prev ? up += z-prev : down += prev-z; prev = z; }
  let s = 0; if (legs) for (const l of legs) s += l.L/(l.foot ? FOOT : P.speed)*3600; else s = L/P.speed*3600; s += up*(P.speed <= FOOT ? 6 : 1.5);
  return {length:L, minutes:s/60, climb:up, descent:down, steepest, over:{5:over[0], 8.33:over[1], 12:over[2], 20:over[3]}};
}
const COMPASS = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'];
export const compassWord = (dx, dy) => COMPASS[Math.round(((Math.atan2(dx, dy)*180/Math.PI+360)%360)/45)%8];
export const distanceText = m => m < 1000 ? `${Math.max(1, Math.round(m/(m < 100 ? 1 : 10))*(m < 100 ? 1 : 10))} m` : `${(m/1000).toFixed(1)} km`;
/** The route in words. */
export function routeSteps(r){
  return r.legs.map((l, i) => { const a = r.points[l.from], b = r.points[(r.legs[i+1]?.from) ?? r.points.length-1] || a, way = l.name && !/^Proposed/.test(l.name) ? l.name : KIND_NAME[l.kind];
    return {kind:l.kind, metres:l.L, foot:l.foot, text:`${l.foot && r.profile !== 'walk' && r.profile !== 'gentle' ? 'On foot: ' : ''}${l.kind === 'cross-country' ? 'Cross open ground' : 'Follow '+(l.name && way === l.name ? way : 'the '+way)} ${compassWord(b[0]-a[0], b[1]-a[1])} for ${distanceText(l.L)}${l.ranch ? '' : ' (leaves the ranch)'}`}; });
}
/** What to say about a route before anyone relies on it. */
export function routeCautions(r){
  const o = [], open = r.legs.filter(l => l.kind === 'cross-country').reduce((s, l) => s+l.L, 0), idea = r.legs.filter(l => l.kind === 'drive' || l.kind === 'path').reduce((s, l) => s+l.L, 0);
  if (r.profile === 'gentle'){ o.push(r.over[8.33] < 1 ? 'No 20 m piece is steeper than a ramp (8.33 %). Surface, width and side slope are not known, so this is not a certified accessible route.' : `Not wheelchair accessible: ${distanceText(r.over[8.33])} is steeper than a ramp (8.33 %).`); }
  if (idea > 1) o.push(`${distanceText(idea)} follows proposed ways that are not built.`); if (open > 25) o.push(`${distanceText(open)} crosses open ground where no path exists.`);
  if (r.legs.some(l => !l.ranch)) o.push('Part of it leaves the ranch.'); if (r.legs.some(l => l.kept)) o.push('It passes conservation land: keep to the line.');
  o.push('Mapped, not walked. Rights of way are not confirmed.'); return o;
}

/** The 10 m movement grid from its picture's bytes (one value a cell, north row first). */
export function openGrid(meta, bytes){
  const {nx, ny, step, ytop} = meta, at = (x, y) => { const c = Math.floor(x/step), r = Math.floor((ytop-y)/step); return c < 0 || r < 0 || c >= nx || r >= ny ? 0 : bytes[r*nx+c]; };
  return {at, open:(x, y) => at(x, y) > 0, kept:(x, y) => at(x, y) === 170,
    /** The nearest open spot, for a landing or a fall outside. */
    safe(x, y, ok = () => true){ if (at(x, y) && ok(x, y)) return [x, y]; for (let q = 1; q < 80; q++){ let best = null, d = Infinity; for (let a = 0; a < q*6; a++){ const t = a/(q*6)*2*Math.PI, X = x+Math.cos(t)*q*step, Y = y+Math.sin(t)*q*step, w = Math.hypot(X-x, Y-y); if (at(X, Y) && w < d && ok(X, Y)){ best = [X, Y]; d = w; } } if (best) return best; } return null; }};
}
