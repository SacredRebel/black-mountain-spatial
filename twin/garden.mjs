// The shrubs, trees and paths a house brings along stand at the height of its floor. Where the land lies lower they would hang in the air: here they come down to it.
const STANDS = .28, NARROW = 2.4;   // STANDS: this near the floor's zero a thing stands on it; NARROW: a path, not a terrace
/** Pieces that hang together, by shared corners: [{v: vertices, x0, x1, y0, y1, z0, z1, area of what faces up}]. */
function pieces(pos){ const n = pos.length/3, up = Int32Array.from({length:n}, (_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, seen = new Map();
  for (let i = 0; i < n; i++){ const k = [0, 1, 2].map(a => Math.round(pos[i*3+a]*1000)).join(); if (seen.has(k)) up[root(i)] = root(seen.get(k)); else seen.set(k, i); } for (let t = 0; t+2 < n; t += 3) for (const o of [1, 2]) up[root(t+o)] = root(t);
  const out = new Map(); for (let i = 0; i < n; i++){ const r = root(i), [x, y, z] = pos.subarray(i*3, i*3+3); let p = out.get(r); if (!p) out.set(r, p = {v:[], x0:x, x1:x, y0:y, y1:y, z0:z, z1:z, area:0}); p.v.push(i); p.x0 = Math.min(p.x0, x); p.x1 = Math.max(p.x1, x); p.y0 = Math.min(p.y0, y); p.y1 = Math.max(p.y1, y); p.z0 = Math.min(p.z0, z); p.z1 = Math.max(p.z1, z); }
  for (let t = 0; t+2 < n; t += 3){ const [a, b, c] = [0, 3, 6].map(o => pos.subarray(t*3+o, t*3+o+3)), flat = Math.abs((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])); out.get(root(t)).area += flat/4; }   // top and bottom, half a triangle each
  return [...out.values()].map(p => ({...p, x:(p.x0+p.x1)/2, z:(p.z0+p.z1)/2})); }
/** parts: [{kind: 'shrub' | 'crown' | 'wood' | 'stone', pos: x along the width, y over the floor's zero, z out of the front; three corners a triangle}]. base: {w, d}. land(x, z): the ground over that zero.
    way: {at, half} the front steps, which shrubs stand clear of. Returns for each part how far each corner moves, x y z, or null where nothing does. */
export function layDown(parts, base, land, way){
  const all = parts.map(p => pieces(p.pos)), on = (p, r) => p.x > r.x0 && p.x < r.x1 && p.z > r.z0 && p.z < r.z1, moves = parts.map(p => null), move = (k, p, f) => { const m = moves[k] ??= new Float32Array(parts[k].pos.length); for (const i of p.v) m.set(f(i), i*3); };
  const low = p => p.y0 > -.6 && p.y1 < .35, path = p => p.area/Math.max(.1, Math.hypot(p.x1-p.x0, p.z1-p.z0)) < NARROW, floors = [{x0:-base.w/2, x1:base.w/2, z0:-base.d/2, z1:base.d/2}], floor = p => floors.some(r => on(p, r)), stands = p => p.y0 > -.6 && p.y0 < STANDS;
  parts.forEach((q, k) => { if (q.kind === 'stone') floors.push(...all[k].filter(p => low(p) && !path(p))); });
  const crowns = parts.flatMap((q, k) => q.kind === 'crown' ? all[k].filter(p => p.y0 >= STANDS).map(p => ({k, p})) : []), trunks = [];
  parts.forEach((q, k) => { for (const p of all[k]){ if (!stands(p)) continue; const up = floor(p); const bush = q.kind === 'shrub' || q.kind === 'crown'; if (up && !bush) continue;
    if (bush){ const r = (p.x1-p.x0)/2, off = p.x-(way?.at ?? 0), room = way ? way.half+r-Math.abs(off) : 0, dx = room > 0 && p.z1 > base.d/2-.2 ? Math.sign(off || 1)*room : 0, dy = up ? 0 : land(p.x+dx, p.z); if (dx || dy) move(k, p, () => [dx, dy, 0]); }
    if (q.kind === 'stone' && low(p) && path(p)) move(k, p, i => [0, land(q.pos[i*3], q.pos[i*3+2]), 0]);
    if (q.kind === 'wood' && p.y1-p.y0 > 1.2 && p.x1-p.x0 < 1.6 && p.z1-p.z0 < 1.6 && crowns.some(c => Math.hypot(c.p.x-p.x, c.p.z-p.z) < 1.5 && c.p.y0 < p.y1+.6 && c.p.x1-c.p.x0 > 1.2)){ const dy = land(p.x, p.z); trunks.push({x:p.x, z:p.z, dy}); move(k, p, () => [0, dy, 0]); } } });
  for (const {k, p} of crowns){ const t = trunks.reduce((a, b) => !a || Math.hypot(b.x-p.x, b.z-p.z) < Math.hypot(a.x-p.x, a.z-p.z) ? b : a, null); if (t && Math.hypot(t.x-p.x, t.z-p.z) < 3.2) move(k, p, () => [0, t.dy, 0]); }
  return moves; }
