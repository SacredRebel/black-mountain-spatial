// Building models placed on the twin's existing building spots, and their screen against the mapped county rules.
// Rules: the land-check audit of 2026-12-21 (zoning.md); uses: docs/master-plan/l58/regulatory/ventura-regulatory-matrix.json.
// A pass is a screen against mapped rules, never a permit.
const FT = 0.3048, SF = 10.7639;

// Use in Open Space by twin type, from the county matrix rows "Farm stand / agricultural sales", "Visitor centre / interpretive", "Community / commercial village retail".
const USE = {
  farm_stand: sf => sf <= 400 ? ['pass', 'farm stand up to 400 sf: zoning clearance if it meets Sec. 8107-20.5'] : ['cannot tell', 'farm stand over 400 sf: conditional use permit'],
  visitor: () => ['cannot tell', 'interpretive centre: conditional use permit (Planning Commission)'],
  village_shop: () => ['fail', 'village retail is not listed for Open Space: General Plan amendment, SOAR vote and rezone'],
};

export function inRing(r, x, y){ let inn = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++){ const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inn = !inn; }
  return inn; }
const rings = layer => layer.flatMap(f => f.g === 'poly' ? f.c.map(p => p[0]) : []);
const lines = layer => layer.flatMap(f => f.g === 'line' ? f.c : f.c.map(p => p[0]));
/** The ranch is its parcels. */
export function onRanch(L, x, y){ return rings(L.parcels).some(r => inRing(r, x, y)); }

function segDist(px, py, [ax, ay], [bx, by]){ const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(px - ax - t * dx, py - ay - t * dy); }
function cross(a, b, c, d){ const o = (p, q, r) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
  return o(a, b, c) !== o(a, b, d) && o(c, d, a) !== o(c, d, b); }
/** Shortest distance from a footprint (closed ring) to polylines; 0 when they touch or cross. */
function distTo(P, pls){ let d = Infinity;
  for (const pl of pls) for (let k = 1; k < pl.length; k++){ const a = pl[k - 1], b = pl[k];
    for (let i = 0; i < P.length; i++){ const p = P[i], q = P[(i + 1) % P.length]; if (cross(p, q, a, b)) return 0; d = Math.min(d, segDist(p[0], p[1], a, b), segDist(a[0], a[1], p, q)); }
    if (inRing(P, a[0], a[1])) return 0; }
  return d; }
const touches = (P, rs) => rs.some(r => P.some(([x, y]) => inRing(r, x, y))) || distTo(P, rs) === 0;

/** The model's footprint on the ground, as the audit builds a building's: centre, turn, width along u, depth along v. */
export function footprint(b, w, d){ const c = Math.cos(b.rot), s = Math.sin(b.rot);
  return [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(([u, v]) => [b.x + u * c - v * s, b.y + u * s + v * c]); }

/** The outline round a set of ground points (convex, counter-clockwise), `margin` metres wider: the pad under a model whose garden reaches past its walls. */
export function outline(points, margin = 0){
  const ps = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = q => { const o = []; for (const p of q){ while (o.length > 1 && (o.at(-1)[0] - o.at(-2)[0]) * (p[1] - o.at(-2)[1]) - (o.at(-1)[1] - o.at(-2)[1]) * (p[0] - o.at(-2)[0]) <= 0) o.pop(); o.push(p); } o.pop(); return o; };
  const ring = half(ps).concat(half(ps.reverse())), cx = ring.reduce((t, p) => t + p[0], 0) / ring.length, cy = ring.reduce((t, p) => t + p[1], 0) / ring.length;
  return ring.map(([x, y]) => { const k = 1 + margin / (Math.hypot(x - cx, y - cy) || 1); return [cx + (x - cx) * k, cy + (y - cy) * k]; }); }

/** Each rule: [name, 'pass' | 'fail' | 'cannot tell', why]. heightAt(x,y) gives the ground in metres. */
export function screen(T, b, row, heightAt){
  const L = T.layers, [w, d] = row.footprint, P = footprint(b, w, d), ft = m => Math.round(m / FT), out = [];
  const rule = (name, ok, why) => out.push([name, ok, why]);
  rule('Inside the ranch', P.every(([x, y]) => onRanch(L, x, y)) ? 'pass' : 'fail', 'all four corners on the ranch parcels');
  const dl = distTo(P, rings(L.parcels)); rule('30 ft from parcel lines', dl >= 30 * FT ? 'pass' : 'fail', ft(dl) + ' ft to the nearest parcel line');
  const dr = distTo(P, lines(L.roads)); rule('30 ft from road centrelines', dr >= 30 * FT ? 'pass' : 'fail', ft(dr) + ' ft to the nearest mapped road');
  rule('Out of the FEMA 100-year floodplain', touches(P, rings(L.floodplain)) ? 'fail' : 'pass', 'mapped FEMA zone');
  rule('Off mapped wetlands and ponds', touches(P, rings(L.wetlands)) ? 'fail' : 'pass', 'National Wetlands Inventory');
  rule('Not on a mapped fault trace', distTo(P, lines(L.faults)) === 0 ? 'fail' : 'pass', 'no fault setback distance is recorded');
  let sl = 0; const c = Math.cos(b.rot), s = Math.sin(b.rot);   // steepest 5 m step inside the footprint, like the 5 m slope grid
  for (let u = -w / 2; u <= w / 2; u += 2.5) for (let v = -d / 2; v <= d / 2; v += 2.5){ const x = b.x + u * c - v * s, y = b.y + u * s + v * c;
    sl = Math.max(sl, Math.hypot(heightAt(x + 2.5, y) - heightAt(x - 2.5, y), heightAt(x, y + 2.5) - heightAt(x, y - 2.5)) / 5 * 100); }
  rule('Ground slope under 33.3%', sl < 33.3 ? 'pass' : 'fail', 'steepest ' + Math.round(sl) + '% under the footprint');
  const h = ft(row.height); rule('Height 25 ft', h <= 25 ? 'pass' : h <= 35 ? 'cannot tell' : 'fail', h + ' ft to the ridge' + (h > 25 && h <= 35 ? '; needs the 35 ft exception (15 ft side yards)' : ''));
  const use = USE[b.type]?.(w * d * SF); rule('Use allowed in Open Space', ...(use || ['cannot tell', 'this use is not in the screen\'s table']));
  rule('Oak driplines', 'cannot tell', 'the record has no tree positions');
  return out;
}
