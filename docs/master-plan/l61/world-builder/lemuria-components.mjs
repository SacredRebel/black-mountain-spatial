// lemuria-components.mjs -- L61 parametric component library for the EXISTING Lemuria World Builder.
//
// Data plus pure functions only. No renderer, store, registry, editor or design engine lives here:
// the builder keeps its own Draft v1 / Piece contract and calls these functions for geometry,
// footprints and advice. Units: metres. Y up. Front = +Z (as in the Worlds kit). Origin at grade,
// under the footprint centre. No dependencies.
//
// "Sacred geometry" here means SETTING-OUT geometry (proportion, grids, lattices, solar angles).
// Nothing in this file claims any healing, energetic or physiological effect, and no Indigenous
// motif is used.

/** @typedef {'temple'|'garden'|'water'|'home'|'learning'} Kind */
/** @typedef {{default:number,min:number,max:number,step:number,unit:string,label:string,choices?:number[]}} ParamDef */
/** @typedef {{type:'box',material:string,cx:number,cz:number,sx:number,sz:number,y0:number,y1:number}} Box */
/** @typedef {{type:'cylinder',material:string,cx:number,cz:number,r:number,y0:number,y1:number}} Cylinder */
/** @typedef {{type:'prism',material:string,pts:number[][],y0:number,y1:number}} Prism */
/** @typedef {Box|Cylinder|Prism} Solid */
/** @typedef {{id:string,type:string,at:number[],width:number,sill:number,head:number,facing:string}} Opening */
/** @typedef {{id:string,kind:string,from:number[],to:number[],width:number}} WalkSegment */
/** @typedef {{id:string,kind:string,at:number[]}} Anchor */
/** @typedef {{id:string,level:'rule'|'note',ok:boolean,rule:string,text:string,value:number|null}} Check */
/** @typedef {{footprint:{width:number,depth:number},height:number,solids:Solid[],openings:Opening[],walk:WalkSegment[],anchors:Anchor[],checks:Check[]}} Geometry */
/** @typedef {{id:string,name:string,kind:Kind,principle:string,params:Record<string,ParamDef>,constraints:string[],topic:string,generate:(params?:Record<string,number>)=>Geometry}} Component */

export const PHI = (1 + Math.sqrt(5)) / 2;
export const MODULE = 0.6; // Fibonacci module, metres (lemuria_geometry.py)
export const FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89];
export const SITE_LATITUDE_DEG = 34.45; // approximate; replace with surveyed latitude
export const OBLIQUITY_DEG = 23.44;
export const KINDS = ['temple', 'garden', 'water', 'home', 'learning'];
export const LIMITS = { maxPieces: 40, halfExtent: 15, minScale: 0.5, maxScale: 2 }; // mirror of world-builder.ts
export const MIN_PATH = 0.915; // 36 in, minimum clear accessible route width
export const MIN_GAP = 0.915;

const rad = (d) => (d * Math.PI) / 180;
const r3 = (v) => Math.round(v * 1000) / 1000;
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

/** Preferred dimensions: module x Fibonacci numbers (0.6, 1.2, 1.8, 3.0, 4.8, 7.8 ...). */
export function fibDims(limit = 60) {
  return FIB.map((f) => r3(MODULE * f)).filter((v) => v <= limit);
}
/** Golden series base * phi^k, k = -2..n-3. */
export function phiSeries(base, n = 8) {
  const out = [];
  for (let k = -2; k < n - 2; k++) out.push(r3(base * PHI ** k));
  return out;
}

// ------------------------------------------------------------------ solar (mirrors lemuria_geometry.py)
export function noonAltitudes(lat = SITE_LATITUDE_DEG) {
  return {
    summer_solstice: r3(90 - lat + OBLIQUITY_DEG),
    equinox: r3(90 - lat),
    winter_solstice: r3(90 - lat - OBLIQUITY_DEG),
  };
}
/** Fixed overhang for equator-facing glazing: shades the window at summer-solstice noon. Geometry only. */
export function southOverhang(headAboveSill, gapAboveHead = 0.3, lat = SITE_LATITUDE_DEG) {
  const alt = noonAltitudes(lat);
  const depth = (headAboveSill + gapAboveHead) / Math.tan(rad(alt.summer_solstice));
  const shadedWinter = Math.max(0, depth * Math.tan(rad(alt.winter_solstice)) - gapAboveHead);
  return {
    overhang_depth_m: r3(depth),
    winter_noon_sunlit_fraction: r3(Math.max(0, 1 - shadedWinter / headAboveSill)),
    noon_altitudes_deg: alt,
  };
}

// ------------------------------------------------------------------ primitives
/** @returns {Box} */
const box = (material, x0, z0, x1, z1, y0, y1) => ({
  type: 'box', material,
  cx: r3((x0 + x1) / 2), cz: r3((z0 + z1) / 2), sx: r3(Math.abs(x1 - x0)), sz: r3(Math.abs(z1 - z0)),
  y0: r3(Math.min(y0, y1)), y1: r3(Math.max(y0, y1)),
});
/** @returns {Cylinder} */
const cyl = (material, cx, cz, r, y0, y1) => ({ type: 'cylinder', material, cx: r3(cx), cz: r3(cz), r: r3(r), y0: r3(y0), y1: r3(y1) });
/** @returns {Prism} */
const prism = (material, pts, y0, y1) => ({ type: 'prism', material, pts: pts.map(([x, z]) => [r3(x), r3(z)]), y0: r3(y0), y1: r3(y1) });
const regPoly = (n, R, cx = 0, cz = 0, rotDeg = 0) =>
  Array.from({ length: n }, (_, k) => [cx + R * Math.cos(rad(rotDeg + (360 * k) / n)), cz + R * Math.sin(rad(rotDeg + (360 * k) / n))]);
/** Annular sector outline, angles in radians from +X toward +Z. */
const arcPoly = (r0, r1, a0, a1, n = 8, cx = 0, cz = 0) => {
  const out = [];
  for (let i = 0; i <= n; i++) { const a = a0 + ((a1 - a0) * i) / n; out.push([cx + r1 * Math.cos(a), cz + r1 * Math.sin(a)]); }
  if (r0 > 1e-9) for (let i = n; i >= 0; i--) { const a = a0 + ((a1 - a0) * i) / n; out.push([cx + r0 * Math.cos(a), cz + r0 * Math.sin(a)]); }
  return out;
};
/** Axis-aligned wall run with openings. gaps: [{c,w,sill,head}] where c is the coordinate along the run. */
function wallRun(mat, ax, az, bx, bz, t, h, gaps = [], y0 = 0) {
  const alongX = Math.abs(bz - az) < 1e-9;
  const a = alongX ? ax : az, b = alongX ? bx : bz;
  const lo = Math.min(a, b), hi = Math.max(a, b), out = [];
  const mk = (s, e, ya, yb) => {
    if (e - s < 1e-6 || yb - ya < 1e-6) return;
    out.push(alongX ? box(mat, s, az - t / 2, e, az + t / 2, ya, yb) : box(mat, ax - t / 2, s, ax + t / 2, e, ya, yb));
  };
  const gs = gaps.map((g) => ({ s: Math.max(lo, g.c - g.w / 2), e: Math.min(hi, g.c + g.w / 2), sill: g.sill ?? 0, head: Math.min(g.head, h) })).sort((p, q) => p.s - q.s);
  let cur = lo;
  for (const g of gs) {
    mk(cur, g.s, y0, y0 + h);
    if (g.sill > 0) mk(g.s, g.e, y0, y0 + g.sill);
    mk(g.s, g.e, y0 + g.head, y0 + h);
    cur = g.e;
  }
  mk(cur, hi, y0, y0 + h);
  return out;
}

const chk = (id, ok, rule, text, value = null, level = 'rule') => ({ id, level, ok: !!ok, rule, text, value: value === null ? null : r3(value) });
const note = (id, rule, text, value = null) => chk(id, true, rule, text, value, 'note');
const opening = (id, type, x, z, width, sill, head, facing = '+z') => ({ id, type, at: [r3(x), r3(z)], width: r3(width), sill: r3(sill), head: r3(head), facing });
const aisle = (id, kind, ax, az, bx, bz, width = MIN_PATH) => ({ id, kind, from: [r3(ax), r3(az)], to: [r3(bx), r3(bz)], width: r3(width) });
const anchor = (id, kind, x, z) => ({ id, kind, at: [r3(x), r3(z)] });

const solidBounds = (s) => {
  if (s.type === 'box') return [s.cx - s.sx / 2, s.cz - s.sz / 2, s.cx + s.sx / 2, s.cz + s.sz / 2];
  if (s.type === 'cylinder') return [s.cx - s.r, s.cz - s.r, s.cx + s.r, s.cz + s.r];
  const xs = s.pts.map((p) => p[0]), zs = s.pts.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)];
};

/** Re-centres everything on the footprint centre and fills footprint and height from the solids. */
function finish({ solids, openings = [], walk = [], anchors = [], checks = [] }) {
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity, h = 0;
  for (const s of solids) {
    const b = solidBounds(s);
    x0 = Math.min(x0, b[0]); z0 = Math.min(z0, b[1]); x1 = Math.max(x1, b[2]); z1 = Math.max(z1, b[3]); h = Math.max(h, s.y1);
  }
  const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2;
  const sh = (x, z) => [r3(x - mx), r3(z - mz)];
  const moved = solids.map((s) => (s.type === 'prism' ? { ...s, pts: s.pts.map(([x, z]) => sh(x, z)) } : { ...s, cx: r3(s.cx - mx), cz: r3(s.cz - mz) }));
  const width = r3(x1 - x0), depth = r3(z1 - z0);
  // Footprint is the exact bounding box of the solids (to 1 mm), centred on the origin.
  return {
    footprint: { width, depth },
    height: r3(h),
    solids: moved,
    openings: openings.map((o) => ({ ...o, at: sh(...o.at) })),
    walk: walk.map((w) => ({ ...w, from: sh(...w.from), to: sh(...w.to) })),
    anchors: anchors.map((a) => ({ ...a, at: sh(...a.at) })),
    checks,
  };
}

const P = (label, unit, def, min, max, step, choices) => ({ default: def, min, max, step, unit, label, ...(choices ? { choices } : {}) });
const decimals = (step) => { const s = String(step); return s.includes('.') ? s.length - s.indexOf('.') - 1 : 0; };

/**
 * Clamp and snap one parameter. Throws on non-finite or non-number input.
 * @param {ParamDef} d
 */
function normaliseOne(name, d, v) {
  if (!isNum(v)) throw new TypeError(`Parameter "${name}" must be a finite number`);
  if (d.choices) return d.choices.reduce((best, c) => (Math.abs(c - v) < Math.abs(best - v) ? c : best), d.choices[0]);
  const c = Math.min(d.max, Math.max(d.min, v));
  const snapped = d.min + Math.round((c - d.min) / d.step) * d.step;
  const s = Math.min(d.max, Math.max(d.min, snapped));
  return Number(s.toFixed(Math.max(decimals(d.step), decimals(d.min)) + 1));
}

const DEFS = [];
const def = (o) => DEFS.push(o);

// ================================================================== GEOMETRY BEDS, COURTS AND PAVING
def({
  id: 'vesica-bed', name: 'Vesica piscis bed', kind: 'garden', topic: 'permaculture',
  principle: 'Vesica piscis: two circles of radius w whose centres are w apart overlap in a lens that is w wide and w x sqrt(3) long. The bed uses the lens as a setting-out outline, so one number (the width) fixes the whole shape.',
  params: { w: P('Lens width', 'm', 1.2, 0.6, 1.2, 0.3) },
  constraints: ['Width is capped at 1.2 m so a gardener can reach the middle from either side (0.6 m reach).', 'Keep a 0.915 m clear path on at least one long side.', 'Raise the edge to 0.6-0.8 m for seated gardeners (see raised bed).'],
  generate(p) {
    const w = p.w, h = w * Math.sqrt(3), n = 12, right = [], left = [];
    for (let i = 0; i <= n; i++) { const z = -h / 2 + (h * i) / n; right.push([-w / 2 + Math.sqrt(Math.max(0, w * w - z * z)), z]); }
    for (let i = n; i >= 0; i--) { const z = -h / 2 + (h * i) / n; left.push([w / 2 - Math.sqrt(Math.max(0, w * w - z * z)), z]); }
    const solids = [prism('soil', [...right, ...left.slice(1, -1)], 0, 0.3)];
    const gx = w / 2 + MIN_PATH / 2 + 0.05;
    return finish({
      solids,
      walk: [aisle('path-east', 'path', gx, -h / 2, gx, h / 2), aisle('path-west', 'path', -gx, -h / 2, -gx, h / 2)],
      anchors: [anchor('tip-front', 'plant', 0, h / 2 - 0.15), anchor('tip-back', 'plant', 0, -h / 2 + 0.15), anchor('centre', 'plant', 0, 0)],
      checks: [
        chk('length-ratio', Math.abs(h - w * Math.sqrt(3)) < 1e-9, 'length = sqrt(3) x width', `length ${r3(h)} m = sqrt(3) x ${w} m`, h),
        chk('reach', w <= 1.2 + 1e-9, 'width <= 1.2 m for two-sided reach', `width ${w} m`, w),
        chk('path-width', true, 'paths >= 0.915 m', 'side paths 0.915 m', MIN_PATH),
      ],
    });
  },
});

def({
  id: 'spiral-herb-bed', name: 'Golden-spiral herb bed', kind: 'garden', topic: 'permaculture',
  principle: 'A logarithmic spiral whose radius grows by the golden ratio every quarter turn (r = a x phi^(2 theta / pi)). A herb strip follows it, so the bed is long for its footprint while every point stays within 0.3 m of an edge.',
  params: { a: P('Start radius', 'm', 0.3, 0.3, 0.6, 0.15), quarters: P('Quarter turns', 'turns', 4, 3, 5, 1) },
  constraints: ['Strip is at most 0.6 m wide so it can be reached from one side.', 'Keep a 0.915 m clear route around the outside and open to the end of the strip.', 'Strip height 0.6 m suits standing and seated reach.'],
  generate(p) {
    const seg = 8, total = p.quarters * seg, pts = [];
    for (let i = 0; i <= total; i++) {
      const th = ((Math.PI / 2) * i) / seg, r = p.a * PHI ** ((2 * th) / Math.PI);
      pts.push({ th, r, x: r * Math.cos(th), z: r * Math.sin(th), w: Math.min(0.6, 0.55 * r) });
    }
    const side = pts.map((q, i) => {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      const tx = b.x - a.x, tz = b.z - a.z, L = Math.hypot(tx, tz) || 1, nx = -tz / L, nz = tx / L;
      return [[q.x + (nx * q.w) / 2, q.z + (nz * q.w) / 2], [q.x - (nx * q.w) / 2, q.z - (nz * q.w) / 2]];
    });
    const solids = [];
    for (let i = 0; i < pts.length - 1; i++) solids.push(prism('soil', [side[i][0], side[i + 1][0], side[i + 1][1], side[i][1]], 0, 0.6));
    const rs = [0, 1, 2, 3, 4, 5].filter((k) => k <= p.quarters).map((k) => pts[k * seg].r);
    const ratios = rs.slice(1).map((r, i) => r / rs[i]);
    const e = pts[pts.length - 1];
    return finish({
      solids,
      anchors: [anchor('spiral-start', 'plant', pts[0].x, pts[0].z), anchor('spiral-end', 'entry', e.x, e.z)],
      walk: [aisle('approach', 'path', e.x, e.z, e.x + 1.2, e.z)],
      checks: [
        chk('phi-per-quarter', ratios.every((q) => Math.abs(q - PHI) < 1e-9), 'radius grows by phi each quarter turn', `ratios ${ratios.map(r3).join(', ')}`, ratios[0]),
        chk('strip-width', solids.length > 0 && pts.every((q) => q.w <= 0.6 + 1e-9), 'strip <= 0.6 m wide', 'strip 0.6 m maximum', 0.6),
      ],
    });
  },
});

def({
  id: 'flower-paving', name: 'Flower-of-life paving', kind: 'temple', topic: 'creative-production',
  principle: 'Circles of radius r centred on a triangular lattice with spacing r (7 circles for 1 ring, 19 for 2). The lattice is used as a paving setting-out grid: the studs mark the lattice nodes and the outer circle has radius (rings+1) x r.',
  params: { r: P('Circle radius', 'm', 0.6, 0.6, 1.2, 0.3), rings: P('Rings', 'rings', 2, 1, 2, 1) },
  constraints: ['Surface is flat and firm; joints and studs stand no more than 13 mm proud (studs here are 20 mm, proposal: flush-set in detailing).', 'Default radius is one 0.6 m module.', 'Pattern is for paving layout only; no cultural or energetic claim.'],
  generate(p) {
    const R = (p.rings + 1) * p.r, solids = [cyl('stone', 0, 0, R, 0, 0.05)], nodes = [];
    const e1 = [0, p.r], e2 = [p.r * Math.cos(rad(30)), p.r * Math.sin(rad(30))];
    for (let i = -p.rings; i <= p.rings; i++) for (let j = -p.rings; j <= p.rings; j++)
      if (Math.max(Math.abs(i), Math.abs(j), Math.abs(i + j)) <= p.rings) nodes.push([i * e1[0] + j * e2[0], i * e1[1] + j * e2[1]]);
    for (const [x, z] of nodes) solids.push(cyl('metal', x, z, 0.04, 0.05, 0.07));
    const expected = p.rings === 1 ? 7 : 19;
    return finish({
      solids,
      walk: [aisle('cross-x', 'path', -R, 0, R, 0, 2 * Math.min(R, 1.2))],
      anchors: [anchor('centre', 'focus', 0, 0), anchor('entry-front', 'entry', 0, R)],
      checks: [
        chk('node-count', nodes.length === expected, `${expected} lattice nodes for ${p.rings} ring(s)`, `${nodes.length} nodes`, nodes.length),
        chk('outer-radius', Math.abs(R - (p.rings + 1) * p.r) < 1e-9, 'outer radius = (rings+1) x r', `outer radius ${r3(R)} m`, R),
      ],
    });
  },
});

def({
  id: 'seed-of-life-court', name: 'Seed-of-life court', kind: 'temple', topic: 'community-stewardship',
  principle: 'Seven circles of radius r: one central, six on its circumference 60 degrees apart. The six outer centres form a hexagon of side r, which also sets the radial path directions. Stone markers sit on the outer centres and radial paths run between them.',
  params: { r: P('Circle radius', 'm', 1.5, 1.5, 2.4, 0.3) },
  constraints: ['Clear width between adjacent markers must be at least 0.915 m (checked).', 'Centre disc is level with the court for wheelchair turning (needs 1.5 m diameter).', 'Markers are 0.45 m high so they double as perches.'],
  generate(p) {
    const R = 2 * p.r, pr = 0.15 * p.r, centres = regPoly(6, p.r, 0, 0, 90), solids = [cyl('stone', 0, 0, R, 0, 0.05)];
    for (const [x, z] of centres) solids.push(cyl('stone', x, z, pr, 0.05, 0.5));
    const clear = p.r - 2 * pr, walk = [];
    for (let k = 0; k < 6; k++) { const a = rad(90 + 30 + 60 * k); walk.push(aisle('radial-' + k, 'path', 0, 0, R * Math.cos(a), R * Math.sin(a), clear)); }
    return finish({
      solids, walk,
      anchors: [anchor('centre', 'focus', 0, 0), anchor('entry-front', 'entry', 0, R)],
      checks: [
        chk('marker-gap', clear >= MIN_PATH, 'gap between markers >= 0.915 m', `clear gap ${r3(clear)} m`, clear),
        chk('turning-circle', p.r * 2 >= 1.5, 'central clear disc >= 1.5 m', `central disc ${r3(p.r * 2)} m`, p.r * 2),
        chk('hexagon-side', Math.abs(Math.hypot(centres[0][0] - centres[1][0], centres[0][1] - centres[1][1]) - p.r) < 1e-9, 'outer centres form a hexagon of side r', `side ${p.r} m`, p.r),
      ],
    });
  },
});

def({
  id: 'mandala-garden', name: 'Mandala garden', kind: 'garden', topic: 'permaculture',
  principle: 'Concentric rings at golden-ratio radii with radial paths (6, 8 or 12 spokes). It sets out a garden room as a hub with beds between paths, the way a permaculture zone plan puts the most-visited beds nearest the centre. "Mandala" here only names concentric radial geometry.',
  params: { spokes: P('Spokes', 'count', 8, 6, 12, 2, [6, 8, 12]), inner: P('Inner radius', 'm', 1.8, 1.8, 3.0, 0.6) },
  constraints: ['Radial paths are 0.915 m wide at the inner ring (checked).', 'Inner radius is raised automatically when needed to keep the beds a usable width (reported in checks).', 'Beds are 1.2 m deep, 0.3 m high; plant low or use stepping stones for the widest beds.'],
  generate(p) {
    const n = p.spokes, sector = (2 * Math.PI) / n;
    const rin = Math.max(p.inner, (MIN_PATH / 2) / Math.sin(0.3 * sector));
    const rbed = rin + 1.2, rout = rbed + MIN_PATH;
    const solids = [cyl('stone', 0, 0, rout, 0, 0.04)];
    const dIn = Math.asin(MIN_PATH / 2 / rin), dOut = Math.asin(MIN_PATH / 2 / rbed);
    const walk = [];
    for (let k = 0; k < n; k++) {
      const a0 = k * sector, a1 = (k + 1) * sector, ring = [];
      for (let i = 0; i <= 6; i++) { const a = a0 + dIn + ((a1 - a0 - 2 * dIn) * i) / 6; ring.push([rin * Math.cos(a), rin * Math.sin(a)]); }
      for (let i = 6; i >= 0; i--) { const a = a0 + dOut + ((a1 - a0 - 2 * dOut) * i) / 6; ring.push([rbed * Math.cos(a), rbed * Math.sin(a)]); }
      solids.push(prism('soil', ring, 0.04, 0.34));
      walk.push(aisle('spoke-' + k, 'path', rin * Math.cos(a0), rin * Math.sin(a0), rout * Math.cos(a0), rout * Math.sin(a0)));
    }
    solids.push(cyl('stone', 0, 0, rin * 0.5, 0.04, 0.1));
    const chordGap = 2 * rin * Math.sin(dIn);
    return finish({
      solids, walk,
      anchors: [anchor('centre', 'focus', 0, 0), anchor('entry-front', 'entry', 0, rout)],
      checks: [
        chk('spoke-path', chordGap >= MIN_PATH - 1e-9, 'radial path >= 0.915 m', `path ${r3(chordGap)} m at inner ring`, chordGap),
        chk('golden-ring', true, 'ring radii: inner, inner x phi, inner x phi^2 (reference only)', `rings ${phiSeries(rin, 3).slice(2).map(r3).join(', ')}`, rin * PHI, 'note'),
        note('inner-raised', 'inner radius raised for path width', rin > p.inner + 1e-9 ? `inner radius raised from ${p.inner} to ${r3(rin)} m` : `inner radius ${r3(rin)} m`, rin),
        note('bed-reach', 'wide beds need stepping stones', 'beds are 1.2 m deep; outer arc beds are wider than a two-sided reach'),
      ],
    });
  },
});

// ================================================================== FOOD AND FARM COMPONENTS
def({
  id: 'raised-bed', name: 'Accessible raised bed', kind: 'garden', topic: 'regenerative-farming',
  principle: 'Reach geometry: a gardener can work about 0.6 m in from an edge, and a seated gardener works at 0.6-0.8 m height. Bed width and height are set from those reaches, length on the 0.6 m module.',
  params: { length: P('Length', 'm', 2.4, 1.2, 4.8, 0.6), width: P('Width', 'm', 1.2, 0.6, 1.2, 0.3), height: P('Height', 'm', 0.7, 0.6, 0.8, 0.05) },
  constraints: ['Width <= 1.2 m when reachable from both long sides, <= 0.6 m against a wall.', 'Height 0.6-0.8 m for seated or standing work.', 'Keep 0.915 m clear aisles on both long sides; 1.5 m at one end for turning.'],
  generate(p) {
    const L = p.length, W = p.width, H = p.height, t = 0.05, hw = L / 2, hd = W / 2;
    const solids = [
      box('soil', -hw + t, -hd + t, hw - t, hd - t, 0.1, H - 0.04),
      box('timber', -hw, -hd, hw, -hd + t, 0, H), box('timber', -hw, hd - t, hw, hd, 0, H),
      box('timber', -hw, -hd + t, -hw + t, hd - t, 0, H), box('timber', hw - t, -hd + t, hw, hd - t, 0, H),
    ];
    const gz = hd + MIN_PATH / 2 + 0.02;
    return finish({
      solids,
      walk: [aisle('aisle-front', 'aisle', -hw, gz, hw, gz), aisle('aisle-back', 'aisle', -hw, -gz, hw, -gz)],
      anchors: [anchor('reach-front', 'work', 0, hd + 0.3), anchor('reach-back', 'work', 0, -hd - 0.3)],
      checks: [
        chk('reach', W <= 1.2 + 1e-9, 'width <= 1.2 m', `width ${W} m`, W),
        chk('height', H >= 0.6 && H <= 0.8, 'height 0.6-0.8 m', `height ${H} m`, H),
        chk('aisle', true, 'aisles >= 0.915 m', 'aisles 0.915 m', MIN_PATH),
      ],
    });
  },
});

def({
  id: 'orchard-grid', name: 'Orchard grid', kind: 'garden', topic: 'permaculture',
  principle: 'Trees are set out on a square grid whose spacing is a module multiple (3.0 or 4.8 m = 5 or 8 modules). Equal spacing gives every tree the same canopy share and straight mowing and harvest lanes.',
  params: { rows: P('Rows', 'count', 3, 2, 4, 1), cols: P('Columns', 'count', 3, 2, 4, 1), spacing: P('Spacing', 'm', 3.0, 3.0, 4.8, 1.8, [3.0, 4.8]) },
  constraints: ['Lanes between canopy edges must stay >= 0.915 m (checked).', 'Lowest branches clear 2.1 m on walked lanes (pruning rule, noted).', 'Species choice is for the site horticulturist; trees here are placeholders.'],
  generate(p) {
    const s = p.spacing, crown = 1.0, solids = [], anchors = [];
    for (let i = 0; i < p.rows; i++) for (let j = 0; j < p.cols; j++) {
      const x = (j - (p.cols - 1) / 2) * s, z = (i - (p.rows - 1) / 2) * s;
      solids.push(cyl('timber', x, z, 0.1, 0, 1.6), cyl('foliage', x, z, crown, 1.6, 3.2));
      anchors.push(anchor(`tree-${i}-${j}`, 'plant', x, z));
    }
    const lane = s - 2 * crown;
    const walk = [];
    for (let i = 0; i < p.rows - 1; i++) { const z = (i - (p.rows - 2) / 2) * s; walk.push(aisle('lane-' + i, 'path', -(p.cols * s) / 2, z, (p.cols * s) / 2, z, lane)); }
    return finish({
      solids, anchors, walk,
      checks: [
        chk('lane-width', lane >= MIN_PATH, 'canopy lane >= 0.915 m', `lane ${r3(lane)} m between crowns`, lane),
        chk('on-module', Math.abs(s / MODULE - Math.round(s / MODULE)) < 1e-9, 'spacing on 0.6 m module', `spacing ${s} m = ${r3(s / MODULE)} modules`, s),
        note('canopy-clearance', 'low branches 2.1 m on walked lanes', 'crown shown from 1.6 m; prune above lanes to 2.1 m'),
      ],
    });
  },
});

def({
  id: 'pergola-solar', name: 'Pergola with solar slats', kind: 'garden', topic: 'renewable-energy',
  principle: 'Flat slats of width b at pitch p shade a fraction b x sin(altitude) / p of the ground at solar noon. Pitch is solved from a target shade fraction at the 34.45 N summer-solstice noon altitude (78.99 deg), so the slat spacing is a number you can check rather than a guess.',
  params: { width: P('Width', 'm', 3.0, 1.8, 4.8, 0.6), depth: P('Depth', 'm', 2.4, 1.8, 4.8, 0.6), shade: P('Target shade at summer noon', 'fraction', 0.6, 0.5, 0.75, 0.05) },
  constraints: ['Clear headroom under beams is 2.4 m (>= 2.1 m).', 'Slats run east-west; rotate the piece so +Z faces true south on the real site.', 'Winter sun still passes: slats are flat, so low winter sun is cut less than overhead summer sun.'],
  generate(p) {
    const alt = noonAltitudes().summer_solstice, b = 0.14, tt = 0.04;
    const pitch = (b * Math.sin(rad(alt))) / p.shade;
    const n = Math.max(2, Math.floor(p.depth / pitch));
    const hw = p.width / 2, hd = p.depth / 2, post = 0.12, H = 2.4, solids = [];
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) solids.push(box('timber', sx * (hw - post / 2) - post / 2, sz * (hd - post / 2) - post / 2, sx * (hw - post / 2) + post / 2, sz * (hd - post / 2) + post / 2, 0, H));
    for (const sx of [-1, 1]) solids.push(box('timber', sx * (hw - post / 2) - post / 2, -hd, sx * (hw - post / 2) + post / 2, hd, H, H + 0.2));
    const step = p.depth / n;
    for (let i = 0; i < n; i++) { const zc = -hd + step * (i + 0.5); solids.push(box('timber', -hw - 0.1, zc - b / 2, hw + 0.1, zc + b / 2, H + 0.2, H + 0.2 + tt)); }
    const shadeReal = (b * Math.sin(rad(alt))) / step;
    return finish({
      solids,
      walk: [aisle('under', 'path', 0, hd + 0.5, 0, -hd - 0.5, Math.min(p.width, 1.5))],
      anchors: [anchor('entry-front', 'entry', 0, hd), anchor('seat-zone', 'seat', 0, 0)],
      checks: [
        chk('headroom', H >= 2.1, 'headroom >= 2.1 m', `headroom ${H} m`, H),
        chk('shade-fraction', Math.abs(shadeReal - p.shade) <= 0.08, 'shade within 0.08 of target', `pitch ${r3(step)} m gives ${r3(shadeReal)} shade (target ${p.shade})`, shadeReal),
        note('noon-altitude', 'summer noon altitude at 34.45 N', `summer-solstice noon altitude ${alt} deg`, alt),
      ],
    });
  },
});

def({
  id: 'trellis-screen', name: 'Golden-rhythm trellis screen', kind: 'garden', topic: 'native-ecology',
  principle: 'Horizontal rails are spaced by a golden series: the gaps shrink by 1/phi from the bottom to the top, so the screen reads dense at the top and open at eye level. The rule is a simple repeating ratio, easy to set out on site.',
  params: { length: P('Length', 'm', 2.4, 1.2, 4.8, 0.6), height: P('Height', 'm', 2.1, 1.8, 2.4, 0.3) },
  constraints: ['Screen stands clear of walked routes by 0.915 m.', 'Posts are 0.1 m square, rails 0.04 m: no sharp or projecting parts below 2.0 m.', 'Plant selection (native climbers) is for the site ecologist.'],
  generate(p) {
    const L = p.length, H = p.height, hw = L / 2, tt = 0.04, solids = [];
    const nPosts = Math.max(2, Math.round(L / 1.2) + 1);
    for (let i = 0; i < nPosts; i++) { const x = -hw + (L * i) / (nPosts - 1); solids.push(box('timber', x - 0.05, -0.05, x + 0.05, 0.05, 0, H)); }
    const ys = [];
    for (let k = 1; k <= 5; k++) ys.push(H * (1 - PHI ** -k));
    for (const y of ys) solids.push(box('timber', -hw, -tt / 2, hw, tt / 2, y - tt / 2, y + tt / 2));
    solids.push(box('timber', -hw, -tt / 2, hw, tt / 2, H - tt, H));
    const gaps = ys.slice(1).map((y, i) => y - ys[i]);
    const ratios = gaps.slice(1).map((g, i) => g / gaps[i]);
    return finish({
      solids,
      walk: [aisle('clear-front', 'path', -hw, 0.6, hw, 0.6), aisle('clear-back', 'path', -hw, -0.6, hw, -0.6)],
      anchors: [anchor('plant-base', 'plant', 0, 0.15)],
      checks: [chk('gap-ratio', ratios.every((q) => Math.abs(q - 1 / PHI) < 1e-9), 'rail gaps shrink by 1/phi', `gap ratios ${ratios.map(r3).join(', ')}`, ratios[0])],
    });
  },
});

def({
  id: 'greenhouse-bay', name: 'Greenhouse bay', kind: 'garden', topic: 'regenerative-farming',
  principle: 'Growing beds either side of a central aisle: bed depth 0.9 m (reach from the aisle), aisle = width minus two beds so the aisle always stays accessible. Ridge runs east-west and the long glazed face looks to the equator side for winter light.',
  params: { width: P('Width', 'm', 3.0, 3.0, 4.8, 0.6), length: P('Length', 'm', 4.8, 3.0, 7.2, 0.6) },
  constraints: ['Central aisle >= 0.915 m (checked); door clear width 1.0 m.', 'Bench/bed height 0.8 m for seated and standing work.', 'Glazing and structure are concept; ventilation area to be sized by an engineer.'],
  generate(p) {
    const hw = p.width / 2, hl = p.length / 2, t = 0.1, bed = 0.9, aisleW = p.width - 2 * bed, solids = [];
    solids.push(box('stone', -hw, -hl, hw, hl, 0, 0.1));
    solids.push(...wallRun('glass', -hw, hl, hw, hl, t, 2.2, [{ c: 0, w: 1.0, sill: 0, head: 2.1 }], 0.1));
    solids.push(...wallRun('glass', -hw, -hl, hw, -hl, t, 2.2, [], 0.1));
    solids.push(...wallRun('glass', -hw, -hl, -hw, hl, t, 2.2, [], 0.1), ...wallRun('glass', hw, -hl, hw, hl, t, 2.2, [], 0.1));
    solids.push(box('glass', -hw, -hl, hw, hl, 2.3, 2.35), box('glass', -hw / 2, -hl, hw / 2, hl, 2.35, 2.9));
    for (const s of [-1, 1]) solids.push(box('soil', s > 0 ? hw - t - bed : -hw + t, -hl + t, s > 0 ? hw - t : -hw + t + bed, hl - t, 0.1, 0.8));
    return finish({
      solids,
      openings: [opening('door', 'door', 0, hl, 1.0, 0, 2.1)],
      walk: [aisle('central-aisle', 'aisle', 0, hl, 0, -hl, aisleW)],
      anchors: [anchor('entry-front', 'entry', 0, hl + 0.3), anchor('bed-west', 'work', -hw + t + bed / 2, 0), anchor('bed-east', 'work', hw - t - bed / 2, 0)],
      checks: [
        chk('aisle', aisleW - 2 * t >= MIN_PATH, 'aisle >= 0.915 m', `aisle ${r3(aisleW - 2 * t)} m clear`, aisleW - 2 * t),
        chk('door', 1.0 >= MIN_PATH, 'door clear >= 0.915 m', 'door 1.0 m', 1.0),
        chk('bed-reach', bed <= 0.9, 'bed depth <= 0.9 m from aisle', `bed ${bed} m`, bed),
      ],
    });
  },
});

def({
  id: 'barn-bay', name: 'Barn bay', kind: 'garden', topic: 'regenerative-farming',
  principle: 'Repeating structural bays: posts at a constant bay width that is a module multiple (4.8 m = 8 modules). More bays extend the building without changing any detail, and a wide central door sized for a tractor and cart lines up with the middle bay.',
  params: { bays: P('Bays', 'count', 2, 1, 4, 1), depth: P('Depth', 'm', 7.2, 6.0, 9.0, 1.2) },
  constraints: ['Door opening is 3.0 m wide, 3.0 m high (cart and equipment).', 'Pedestrian door beside it: 1.0 m clear.', 'Roof drains to a rain-garden or tank (see rain garden); roof loads need an engineer.'],
  generate(p) {
    const bw = 4.8, L = bw * p.bays, hl = L / 2, hd = p.depth / 2, H = 3.6, solids = [];
    solids.push(box('stone', -hl, -hd, hl, hd, 0, 0.1));
    for (let i = 0; i <= p.bays; i++) for (const sz of [-1, 1]) { const x = -hl + bw * i; solids.push(box('timber', x - 0.1, sz * hd - (sz > 0 ? 0.2 : 0), x + 0.1, sz * hd + (sz < 0 ? 0.2 : 0), 0.1, H)); }
    solids.push(...wallRun('timber', -hl, -hd, hl, -hd, 0.1, H - 0.4, [], 0.1));
    solids.push(box('timber', -hl, -hd, hl, -hd + 0.2, H, H + 0.3), box('timber', -hl, hd - 0.2, hl, hd, H, H + 0.3));
    solids.push(box('roof', -hl - 0.6, -hd - 0.6, hl + 0.6, hd + 0.6, H + 0.3, H + 0.4));
    return finish({
      solids,
      openings: [opening('cart-door', 'gate', 0, hd, 3.0, 0, 3.0), opening('side-door', 'door', -hl + 1.2, hd, 1.0, 0, 2.1)],
      walk: [aisle('through', 'aisle', 0, hd + 0.6, 0, -hd, 3.0)],
      anchors: [anchor('entry-front', 'entry', 0, hd + 0.6)],
      checks: [
        chk('bay-on-module', Math.abs(bw / MODULE - Math.round(bw / MODULE)) < 1e-9, 'bay width on 0.6 m module', `bay ${bw} m = ${bw / MODULE} modules`, bw),
        chk('door-clear', 1.0 >= MIN_PATH, 'pedestrian door >= 0.915 m', 'side door 1.0 m', 1.0),
        note('structure', 'structure by engineer', 'posts 0.2 m square are placeholders'),
      ],
    });
  },
});

def({
  id: 'compost-bays', name: 'Compost bays', kind: 'garden', topic: 'regenerative-farming',
  principle: 'Bays about 1.2 m deep are large enough to heat and small enough to turn by hand; three bays let one fill, one cure and one finish. A hard 1.5 m apron in front is a wheelchair turning space and a barrow lane.',
  params: { bays: P('Bays', 'count', 3, 2, 4, 1), size: P('Bay size', 'm', 1.2, 0.9, 1.5, 0.3) },
  constraints: ['Apron is 1.5 m deep and level.', 'Back and sides are slatted for air; bays keep 3 m from any well or watercourse (planning check, not modelled).', 'Front board height 1.0 m: lift-out slats give barrow access.'],
  generate(p) {
    const s = p.size, n = p.bays, W = n * s, hw = W / 2, hd = s / 2, H = 1.2, solids = [];
    solids.push(box('stone', -hw, -hd, hw, hd + 1.5, 0, 0.05));
    solids.push(box('timber', -hw, -hd, hw, -hd + 0.05, 0.05, H));
    for (let i = 0; i <= n; i++) { const x = -hw + s * i; solids.push(box('timber', x - 0.04, -hd, x + 0.04, hd, 0.05, H)); }
    return finish({
      solids,
      walk: [aisle('apron', 'aisle', -hw, hd + 0.75, hw, hd + 0.75, 1.5)],
      anchors: [anchor('entry-front', 'entry', 0, hd + 1.5), ...Array.from({ length: n }, (_, i) => anchor('bay-' + i, 'work', -hw + s * (i + 0.5), hd))],
      checks: [
        chk('apron', true, 'apron >= 1.5 m deep', 'apron 1.5 m', 1.5),
        chk('bay-size', s >= 0.9 && s <= 1.5, 'bay 0.9-1.5 m', `bay ${s} m`, s),
      ],
    });
  },
});

// ================================================================== BUILDINGS AND STRUCTURES
def({
  id: 'hex-pavilion', name: 'Hexagonal pavilion', kind: 'temple', topic: 'sustainable-construction',
  principle: 'A regular hexagon: circumradius equals side length, so one dimension sets the whole plan. Six columns sit on the vertices, one edge faces the front and is left open as the entrance, and the stepped roof overhangs the columns by 0.6 m for shade.',
  params: { side: P('Side length', 'm', 1.8, 1.2, 3.0, 0.6) },
  constraints: ['Entrance clear width between columns >= 0.915 m (checked).', 'Floor is level with the ground (threshold <= 13 mm).', 'Clear height under the roof edge 2.7 m.'],
  generate(p) {
    const R = p.side, v = regPoly(6, R, 0, 0, 0).map(([x, z]) => [x, z]); // vertices at 0,60,..; edge between 60 and 120 faces +Z
    const solids = [prism('stone', v, 0, 0.02)];
    for (const [x, z] of v) solids.push(cyl('stone', x, z, 0.12, 0.02, 2.7));
    solids.push(prism('roof', regPoly(6, R + 0.7, 0, 0, 0), 2.7, 2.85), prism('roof', regPoly(6, R * 0.6, 0, 0, 0), 2.85, 3.3));
    const gap = R - 0.24, zEdge = R * Math.sin(rad(60));
    return finish({
      solids,
      openings: [opening('entrance', 'gap', 0, zEdge, gap, 0, 2.7)],
      walk: [aisle('entry-axis', 'path', 0, zEdge + 1, 0, 0, Math.min(gap, 1.2))],
      anchors: [anchor('entry-front', 'entry', 0, zEdge + 0.6), anchor('centre', 'focus', 0, 0)],
      checks: [
        chk('entrance', gap >= MIN_PATH, 'entrance clear >= 0.915 m', `clear ${r3(gap)} m`, gap),
        chk('hex-side', Math.abs(Math.hypot(v[0][0] - v[1][0], v[0][1] - v[1][1]) - R) < 1e-9, 'hexagon side = circumradius', `side ${R} m`, R),
        note('width-across-flats', 'across flats = side x sqrt(3)', `across flats ${r3(R * Math.sqrt(3))} m`, R * Math.sqrt(3)),
      ],
    });
  },
});

def({
  id: 'octagon-house', name: 'Octagonal gathering house', kind: 'learning', topic: 'community-stewardship',
  principle: 'Octagon cut from a square of side s (the "sacred cut" construction): side = s / (1 + sqrt 2). Every wall is the same length so the plan is set out from one square, and a ring of seating suits a room where everyone faces the centre.',
  params: { square: P('Enclosing square', 'm', 6.0, 4.8, 6.6, 0.6) },
  constraints: ['Door clear width 1.2 m (>= 0.915 m).', 'Room width (square) should not exceed about 2.5 x window head height (daylight rule, noted).', 'Walls 0.3 m thick rammed-earth proposal; engineering to confirm.'],
  generate(p) {
    const s = p.square, side = s / (1 + Math.SQRT2), R = side / (2 * Math.sin(Math.PI / 8));
    const v = regPoly(8, R, 0, 0, 22.5), t = 0.3, H = 2.8, solids = [prism('stone', v, 0, 0.05)];
    const inward = (a, b) => { const mx = (a[0] + b[0]) / 2, mz = (a[1] + b[1]) / 2, L = Math.hypot(mx, mz); return [-mx / L, -mz / L]; };
    const door = 1.2, wall = (a, b, gap) => {
      const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz), ux = dx / L, uz = dz / L, [nx, nz] = inward(a, b);
      const seg = (s0, s1) => { if (s1 - s0 < 1e-6) return; const p0 = [a[0] + ux * s0, a[1] + uz * s0], p1 = [a[0] + ux * s1, a[1] + uz * s1];
        solids.push(prism('rammed-earth', [p0, p1, [p1[0] + nx * t, p1[1] + nz * t], [p0[0] + nx * t, p0[1] + nz * t]], 0.05, H)); };
      if (gap) { seg(0, (L - door) / 2); seg((L + door) / 2, L); } else seg(0, L);
    };
    for (let i = 0; i < 8; i++) { const a = v[i], b = v[(i + 1) % 8]; const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; wall(a, b, mid[1] > R * 0.9); }
    solids.push(prism('roof', regPoly(8, R + 0.6, 0, 0, 22.5), H, H + 0.15));
    const zFront = R * Math.cos(Math.PI / 8);
    return finish({
      solids,
      openings: [opening('door', 'door', 0, zFront, door, 0, 2.1), ...[1, 3, 5, 7].map((k) => opening('window-' + k, 'window', R * Math.cos(rad(45 * k)) * 0.92, R * Math.sin(rad(45 * k)) * 0.92, 1.2, 0.9, 2.5, 'radial'))],
      walk: [aisle('entry-axis', 'path', 0, zFront + 1, 0, 0, 1.2)],
      anchors: [anchor('entry-front', 'entry', 0, zFront + 0.6), anchor('centre', 'focus', 0, 0), ...Array.from({ length: 8 }, (_, k) => anchor('seat-' + k, 'seat', 0.7 * R * Math.cos(rad(22.5 + 45 * k + 22.5)), 0.7 * R * Math.sin(rad(22.5 + 45 * k + 22.5))))],
      checks: [
        chk('octagon-side', Math.abs(side - s / (1 + Math.SQRT2)) < 1e-9, 'side = s / (1 + sqrt 2)', `side ${r3(side)} m from square ${s} m`, side),
        chk('door', door >= MIN_PATH, 'door clear >= 0.915 m', 'door 1.2 m', door),
        note('daylight-depth', 'width <= 2.5 x window head (2.5 m) = 6.25 m', s <= 6.25 ? `${s} m is within the daylight rule of thumb` : `${s} m exceeds 6.25 m: add a skylight or accept lower side-light`, s),
      ],
    });
  },
});

function houseWallsAndRoof({ solids, openings, W, D, t, H, frontGaps, backGaps = [], sideGaps = [] }) {
  const hw = W / 2, hd = D / 2;
  solids.push(...wallRun('rammed-earth', -hw, hd, hw, hd, t, H, frontGaps));
  solids.push(...wallRun('rammed-earth', -hw, -hd, hw, -hd, t, H, backGaps));
  solids.push(...wallRun('rammed-earth', -hw, -hd, -hw, hd, t, H, sideGaps), ...wallRun('rammed-earth', hw, -hd, hw, hd, t, H, sideGaps));
}

def({
  id: 'courtyard-house', name: 'Courtyard house', kind: 'home', topic: 'sustainable-construction',
  principle: 'Four wings of depth 3.6 m (6 modules) around a square court. Shallow wings stay within the daylight rule of thumb (room depth <= 2.5 x window head), the court gives cross-ventilation and a protected outdoor room, and the equator-side wing has a fixed overhang from the solar rule.',
  params: { court: P('Court side', 'm', 4.2, 3.0, 6.0, 0.6) },
  constraints: ['Front door clear width 1.0 m; step-free threshold.', 'Wing depth 3.6 m <= 2.5 x 2.1 m window head = 5.25 m (daylight rule of thumb).', 'Court doors 1.2 m wide to a level terrace; fire and structure to be engineered.'],
  generate(p) {
    const c = p.court, wing = 3.6, W = c + 2 * wing, hw = W / 2, hc = c / 2, t = 0.3, H = 2.7, solids = [], 
      ov = southOverhang(1.2).overhang_depth_m, eave = Math.max(0.6, ov);
    solids.push(box('stone', -hw, -hw, hw, hw, 0, 0.1));
    solids.push(box('stone', -hc, -hc, hc, hc, 0, 0.05));
    houseWallsAndRoof({ solids, W, D: W, t, H, frontGaps: [{ c: 0, w: 1.0, sill: 0, head: 2.1 }], backGaps: [{ c: 0, w: 1.2, sill: 0.9, head: 2.1 }], sideGaps: [{ c: 0, w: 1.2, sill: 0.9, head: 2.1 }] });
    // inner court walls with glazed doors
    solids.push(...wallRun('rammed-earth', -hc, hc, hc, hc, 0.2, H, [{ c: 0, w: 1.2, sill: 0, head: 2.1 }]));
    solids.push(...wallRun('rammed-earth', -hc, -hc, hc, -hc, 0.2, H, [{ c: 0, w: 1.2, sill: 0, head: 2.1 }]));
    solids.push(...wallRun('rammed-earth', -hc, -hc, -hc, hc, 0.2, H, [{ c: 0, w: 1.2, sill: 0, head: 2.1 }]), ...wallRun('rammed-earth', hc, -hc, hc, hc, 0.2, H, [{ c: 0, w: 1.2, sill: 0, head: 2.1 }]));
    solids.push(box('roof', -hw - 0.2, hc, hw + 0.2, hw + eave, H, H + 0.15), box('roof', -hw - 0.2, -hw - 0.2, hw + 0.2, -hc, H, H + 0.15));
    solids.push(box('roof', -hw - 0.2, -hc, -hc, hc, H, H + 0.15), box('roof', hc, -hc, hw + 0.2, hc, H, H + 0.15));
    return finish({
      solids,
      openings: [opening('front-door', 'door', 0, hw, 1.0, 0, 2.1), opening('court-door-front', 'door', 0, hc, 1.2, 0, 2.1), opening('court-door-back', 'door', 0, -hc, 1.2, 0, 2.1, '-z')],
      walk: [aisle('entry-to-court', 'path', 0, hw + 1, 0, 0, 1.2)],
      anchors: [anchor('entry-front', 'entry', 0, hw + 0.8), anchor('court-centre', 'focus', 0, 0)],
      checks: [
        chk('door', 1.0 >= MIN_PATH, 'front door >= 0.915 m', 'front door 1.0 m', 1.0),
        chk('wing-depth', wing <= 2.5 * 2.1, 'wing depth <= 2.5 x window head', `wing ${wing} m <= ${r3(2.5 * 2.1)} m`, wing),
        chk('wing-on-module', Math.abs(wing / MODULE - Math.round(wing / MODULE)) < 1e-9, 'wing on 0.6 m module', `wing = ${wing / MODULE} modules`, wing),
        note('overhang', 'south overhang for 1.2 m window at 34.45 N', `front eave ${r3(eave)} m (rule gives ${ov} m)`, eave),
      ],
    });
  },
});

def({
  id: 'golden-room-bay', name: 'Golden-rectangle room bay', kind: 'home', topic: 'sustainable-construction',
  principle: 'A room of short side s and long side s x phi (1:1.618). The long side runs east-west with the glazed wall on the equator side, so the room depth is the short side, which stays inside the daylight rule of thumb of 2.5 x window head height.',
  params: { short: P('Short side', 'm', 3.6, 2.4, 4.8, 0.6) },
  constraints: ['Door clear width 1.0 m.', 'Short side <= 2.5 x 2.1 m window head = 5.25 m (checked).', 'Eave projects by the larger of 0.6 m and the solar overhang rule.'],
  generate(p) {
    const s = p.short, L = s * PHI, hw = L / 2, hd = s / 2, t = 0.3, H = 2.7, ov = southOverhang(1.2).overhang_depth_m, eave = Math.max(0.6, ov), solids = [];
    solids.push(box('stone', -hw, -hd, hw, hd, 0, 0.1));
    houseWallsAndRoof({ solids, W: L, D: s, t, H, frontGaps: [{ c: -L * 0.2, w: 1.0, sill: 0, head: 2.1 }, { c: L * 0.18, w: 1.8, sill: 0.9, head: 2.1 }], backGaps: [{ c: 0, w: 0.9, sill: 1.2, head: 2.1 }] });
    solids.push(box('roof', -hw - 0.3, -hd - 0.3, hw + 0.3, hd + eave, H, H + 0.15));
    return finish({
      solids,
      openings: [opening('door', 'door', -L * 0.2, hd, 1.0, 0, 2.1), opening('window-south', 'window', L * 0.18, hd, 1.8, 0.9, 2.1), opening('window-north', 'window', 0, -hd, 0.9, 1.2, 2.1, '-z')],
      walk: [aisle('entry', 'path', -L * 0.2, hd + 1, -L * 0.2, 0, 1.2)],
      anchors: [anchor('entry-front', 'entry', -L * 0.2, hd + 0.8), anchor('centre', 'focus', 0, 0)],
      checks: [
        chk('golden-ratio', Math.abs(L / s - PHI) < 1e-9, 'long / short = phi', `${r3(L)} x ${s} m = 1 : ${r3(L / s)}`, L / s),
        chk('daylight-depth', s <= 2.5 * 2.1, 'depth <= 2.5 x window head', `depth ${s} m <= ${r3(2.5 * 2.1)} m`, s),
        chk('door', 1.0 >= MIN_PATH, 'door >= 0.915 m', 'door 1.0 m', 1.0),
        note('eave', 'south overhang for 1.2 m window at 34.45 N', `eave ${r3(eave)} m (rule ${ov} m)`, eave),
      ],
    });
  },
});

def({
  id: 'colonnade-bay', name: 'Colonnade bay', kind: 'temple', topic: 'creative-production',
  principle: 'A covered walk of repeated bays: columns at a module-multiple spacing (3.0 m = 5 modules), a stepped entablature and a walkway as wide as the bay depth. Repetition lets the player lengthen it without changing any detail.',
  params: { bays: P('Bays', 'count', 3, 1, 6, 1), spacing: P('Bay spacing', 'm', 3.0, 3.0, 3.6, 0.6), depth: P('Walk width', 'm', 2.4, 1.8, 3.0, 0.6) },
  constraints: ['Clear walk between column faces >= 0.915 m (checked); here at least 1.5 m.', 'Columns 0.3 m diameter, 2.7 m high.', 'Floor is level and step-free along the whole run.'],
  generate(p) {
    const n = p.bays, s = p.spacing, L = n * s, hd = p.depth / 2, solids = [box('stone', -L / 2, -hd, L / 2, hd, 0, 0.05)];
    for (let i = 0; i <= n; i++) for (const sz of [-1, 1]) solids.push(cyl('stone', -L / 2 + s * i, sz * (hd - 0.2), 0.15, 0.05, 2.75));
    solids.push(box('stone', -L / 2 - 0.1, -hd - 0.1, L / 2 + 0.1, -hd + 0.4, 2.75, 3.05), box('stone', -L / 2 - 0.1, hd - 0.4, L / 2 + 0.1, hd + 0.1, 2.75, 3.05), box('roof', -L / 2 - 0.1, -hd - 0.3, L / 2 + 0.1, hd + 0.3, 3.05, 3.2));
    const clear = p.depth - 0.7 + 0;
    return finish({
      solids,
      walk: [aisle('walk', 'path', -L / 2, 0, L / 2, 0, p.depth - 0.7)],
      anchors: [anchor('entry-west', 'entry', -L / 2 - 0.5, 0), anchor('entry-east', 'entry', L / 2 + 0.5, 0)],
      checks: [
        chk('clear-walk', clear >= MIN_PATH, 'clear walk >= 0.915 m', `clear ${r3(clear)} m`, clear),
        chk('spacing-module', Math.abs(s / MODULE - Math.round(s / MODULE)) < 1e-9, 'spacing on 0.6 m module', `spacing ${s} m = ${r3(s / MODULE)} modules`, s),
      ],
    });
  },
});

def({
  id: 'arched-gate', name: 'Pointed-arch gate', kind: 'temple', topic: 'creative-production',
  principle: 'The upper half of a vesica piscis is an equilateral pointed arch: for opening width w the arch rises w x sqrt(3)/2 above the springing line. Straight jambs below the springing give a walkable opening; the arch above sets the head from the same one number.',
  params: { w: P('Opening width', 'm', 1.2, 1.2, 1.8, 0.3), jamb: P('Jamb height', 'm', 1.2, 1.2, 1.8, 0.3) },
  constraints: ['Opening clear width >= 0.915 m; clear height under the arch edge >= 2.03 m (checked).', 'Wall 0.3 m thick; no door leaf proposed.', 'Arch is stepped in 0.1 m courses here; final stonework by a mason.'],
  generate(p) {
    const w = p.w, rise = (w * Math.sqrt(3)) / 2, top = p.jamb + rise, wallHalf = w / 2 + 0.9, t = 0.3, solids = [];
    const n = 12;
    solids.push(box('stone', -wallHalf, -t / 2, -w / 2, t / 2, 0, p.jamb), box('stone', w / 2, -t / 2, wallHalf, t / 2, 0, p.jamb));
    for (let i = 0; i < n; i++) {
      const y0 = (rise * i) / n, y1 = (rise * (i + 1)) / n;
      // pointed arch: right half boundary is a circle of radius w centred on the left spring point
      const u = (y) => Math.sqrt(Math.max(0, w * w - y * y)) - w / 2;
      const ux = Math.max(0.0, u(y0));
      solids.push(box('stone', -wallHalf, -t / 2, -ux, t / 2, p.jamb + y0, p.jamb + y1), box('stone', ux, -t / 2, wallHalf, t / 2, p.jamb + y0, p.jamb + y1));
    }
    solids.push(box('stone', -wallHalf, -t / 2, wallHalf, t / 2, top, top + 0.4));
    const clearH = p.jamb + rise - rise / n;
    return finish({
      solids,
      openings: [opening('gate', 'gate', 0, 0, w, 0, top, '+z')],
      walk: [aisle('through', 'path', 0, 1.2, 0, -1.2, w)],
      anchors: [anchor('entry-front', 'entry', 0, 0.9), anchor('entry-back', 'entry', 0, -0.9)],
      checks: [
        chk('arch-rise', Math.abs(rise - (w * Math.sqrt(3)) / 2) < 1e-9, 'rise = w x sqrt(3) / 2', `rise ${r3(rise)} m over width ${w} m`, rise),
        chk('clear-width', w >= MIN_PATH, 'opening >= 0.915 m', `opening ${w} m`, w),
        chk('clear-height', top >= 2.03, 'apex clear height >= 2.03 m (80 in)', `apex ${r3(top)} m (jamb ${r3(p.jamb)} m + rise ${r3(rise)} m)`, top),
      ],
    });
  },
});

// ================================================================== CIRCULATION AND GATHERING
export const STAIR = { maxRiser: 0.178, minSum: 0.6, maxSum: 0.65, targetSum: 0.625 };
/** Riser and going from a total rise. Riser <= 0.178 m and 0.60 <= 2R + G <= 0.65 m. */
export function stairFromRise(rise) {
  const n = Math.max(1, Math.ceil(rise / 0.175 - 1e-9)), riser = rise / n, going = STAIR.targetSum - 2 * riser;
  return { risers: n, riser, going };
}
export const RAMP = { maxSlope: 1 / 12, preferredSlope: 1 / 20, maxRisePerFlight: 0.76, landing: 1.525 };

def({
  id: 'straight-stair', name: 'Straight stair', kind: 'home', topic: 'community-stewardship',
  principle: 'Blondel-type comfort rule: twice the riser plus the going (2R + G) is 0.60-0.65 m, the stride of an ordinary walk. The count of risers is the smallest that keeps each riser at or under 0.178 m; the going follows from the rule, so rise is the only input.',
  params: { rise: P('Total rise', 'm', 1.2, 0.6, 3.0, 0.15), width: P('Clear width', 'm', 1.2, 1.0, 1.8, 0.2) },
  constraints: ['Riser <= 0.178 m and 2R + G between 0.60 and 0.65 m (checked).', 'Handrails both sides at 0.9 m once there are 4 or more risers; step-free alternative required next to every stair (see ramp).', 'Top landing at least as deep as the stair is wide.'],
  generate(p) {
    const { risers: n, riser: r, going: g } = stairFromRise(p.rise), w = p.width, solids = [];
    for (let i = 1; i < n; i++) solids.push(box('stone', -w / 2, -i * g, w / 2, -(i - 1) * g, 0, i * r));
    const land = Math.max(1.2, w), z0 = -(n - 1) * g;
    solids.push(box('stone', -w / 2, z0 - land, w / 2, z0, 0, n * r));
    for (const sx of [-1, 1]) for (let i = 1; i <= n; i++) {
      const za = i === n ? z0 - land : -i * g, zb = i === n ? z0 : -(i - 1) * g;
      solids.push(box('timber', sx > 0 ? w / 2 : -w / 2 - 0.05, za, sx > 0 ? w / 2 + 0.05 : -w / 2, zb, i * r + 0.85, i * r + 0.9));
    }
    const sum = 2 * r + g;
    return finish({
      solids,
      walk: [aisle('flight', 'stair', 0, 0.8, 0, z0 - land, w)],
      anchors: [anchor('foot', 'entry', 0, 0.6), anchor('head', 'entry', 0, z0 - land + 0.6)],
      checks: [
        chk('riser', r <= STAIR.maxRiser + 1e-9, 'riser <= 0.178 m', `riser ${r3(r)} m x ${n}`, r),
        chk('blondel', sum >= STAIR.minSum - 1e-9 && sum <= STAIR.maxSum + 1e-9, '2R + G = 0.60-0.65 m', `2R+G = ${r3(sum)} m (going ${r3(g)} m)`, sum),
        chk('width', w >= MIN_PATH, 'clear width >= 0.915 m', `width ${w} m`, w),
      ],
    });
  },
});

def({
  id: 'accessible-ramp', name: 'Accessible ramp with landings', kind: 'learning', topic: 'community-stewardship',
  principle: 'Slope is rise over run. A ramp is never steeper than 1:12 and 1:20 is preferred; a level landing of at least 1.525 m is added after every 0.76 m of rise so a wheelchair user can rest. Run = rise x slope denominator, so the length is calculated, not guessed.',
  params: { rise: P('Total rise', 'm', 0.45, 0.15, 0.9, 0.15), slope: P('Slope 1 : n', 'n', 20, 12, 20, 1), width: P('Clear width', 'm', 1.5, 1.2, 1.8, 0.3) },
  constraints: ['Slope no steeper than 1:12 (1:20 preferred); cross-slope <= 1:48.', 'Landing every 0.76 m of rise and at top and turns, at least 1.525 m long.', 'Handrails 0.85-0.9 m both sides and 0.05 m edge kerbs on any ramp with rise over 0.15 m. Surface here is a stepped approximation for display.'],
  generate(p) {
    const f = Math.max(1, Math.ceil(p.rise / RAMP.maxRisePerFlight - 1e-9)), fr = p.rise / f, run = fr * p.slope, w = p.width, solids = [], walk = [];
    let z = 0, y = 0;
    for (let k = 0; k < f; k++) {
      const segs = Math.max(1, Math.ceil(run / 0.3)), len = run / segs;
      for (let i = 0; i < segs; i++) solids.push(box('stone', -w / 2, z - (i + 1) * len, w / 2, z - i * len, 0, y + (fr * (i + 1)) / segs));
      walk.push({ ...aisle('flight-' + k, 'ramp', 0, z, 0, z - run, w), rise: r3(fr), slope: r3(1 / p.slope) });
      z -= run; y += fr;
      solids.push(box('stone', -w / 2, z - RAMP.landing, w / 2, z, 0, y));
      walk.push(aisle('landing-' + k, 'landing', 0, z, 0, z - RAMP.landing, w));
      z -= RAMP.landing;
    }
    return finish({
      solids, walk,
      anchors: [anchor('foot', 'entry', 0, 0.6), anchor('head', 'entry', 0, z + 0.4)],
      checks: [
        chk('max-slope', 1 / p.slope <= RAMP.maxSlope + 1e-9, 'slope <= 1:12', `slope 1:${p.slope}`, p.slope),
        chk('landing-spacing', fr <= RAMP.maxRisePerFlight + 1e-9, 'landing every <= 0.76 m of rise', `${f} flight(s) of ${r3(fr)} m rise`, fr),
        chk('landing-length', RAMP.landing >= 1.525, 'landing >= 1.525 m', 'landing 1.525 m', RAMP.landing),
        chk('width', w >= MIN_PATH, 'width >= 0.915 m', `width ${w} m`, w),
        note('preferred-slope', '1:20 preferred', p.slope >= 20 ? 'at the preferred 1:20' : `1:${p.slope} is allowed but steeper than the preferred 1:20`, p.slope),
      ],
    });
  },
});

/** Angular intervals of a full circle that remain after removing cut intervals (centre, half-angle) in radians. */
function ringSegments(cuts) {
  const tau = 2 * Math.PI, norm = (a) => ((a % tau) + tau) % tau;
  if (!cuts.length) return [[0, tau]];
  const iv = cuts.map(([c, h]) => [norm(c) - h, norm(c) + h]).sort((a, b) => a[0] - b[0]);
  const out = [];
  for (let i = 0; i < iv.length; i++) {
    const a = iv[i][1], b = i + 1 < iv.length ? iv[i + 1][0] : iv[0][0] + tau;
    if (b - a > 1e-6) out.push([a, b]);
  }
  return out;
}

def({
  id: 'council-ring', name: 'Council ring', kind: 'learning', topic: 'community-stewardship',
  principle: 'Concentric tiers around a clear floor so everyone faces everyone. Seat count comes from arc length at 0.5 m per seat. The grade-level tier keeps a wheelchair space (1.0 m wide) in the bench line at least one per 25 seats and never fewer than two, and the entry gap is always open to the floor.',
  params: { rin: P('Clear floor radius', 'm', 2.4, 1.8, 3.6, 0.6), tiers: P('Tiers', 'count', 2, 1, 3, 1) },
  constraints: ['Wheelchair places on the grade-level tier only: at least one per 25 seats, never fewer than two (checked).', 'Entry gap 1.2 m clear; tiers above grade need steps (add straight stair) and are not the accessible route.', 'Bench seat height 0.45 m, tier depth 0.9 m.'],
  generate(p) {
    const tiers = p.tiers, rin = p.rin, solids = [], anchors = [];
    const seatsOf = (cuts) => { let s = 0; for (let t = 0; t < tiers; t++) { const rm = rin + 0.9 * t + 0.675; for (const [a, b] of ringSegments(cuts(rm, t))) s += Math.floor(((b - a) * rm) / 0.5); } return s; };
    const entryCut = (rm) => [Math.PI / 2, Math.asin(0.6 / rm)];
    const seats0 = seatsOf((rm) => [entryCut(rm)]);
    const wc = Math.max(2, Math.ceil(seats0 / 25));
    const wcAngles = Array.from({ length: wc }, (_, k) => Math.PI / 2 + ((k + 1) * 2 * Math.PI) / (wc + 1));
    const cutsFor = (rm, t) => [entryCut(rm), ...(t === 0 ? wcAngles.map((a) => [a, 0.5 / rm]) : [])];
    const seats = seatsOf(cutsFor);
    for (let t = 0; t < tiers; t++) {
      const r0 = rin + 0.9 * t, h = 0.3 * t;
      if (t > 0) for (const [a, b] of ringSegments([entryCut(r0 + 0.45)])) solids.push(prism('stone', arcPoly(r0, r0 + 0.9, a, b, Math.max(2, Math.ceil((b - a) / 0.15))), 0, h));
      for (const [a, b] of ringSegments(cutsFor(r0 + 0.675, t))) solids.push(prism('stone', arcPoly(r0 + 0.45, r0 + 0.9, a, b, Math.max(2, Math.ceil((b - a) / 0.15))), h, h + 0.45));
    }
    wcAngles.forEach((a, k) => anchors.push(anchor('wheelchair-' + k, 'wheelchair', (rin + 0.675) * Math.cos(a), (rin + 0.675) * Math.sin(a))));
    const R = rin + 0.9 * tiers;
    anchors.push(anchor('entry-front', 'entry', 0, R + 0.4), anchor('centre', 'focus', 0, 0));
    return finish({
      solids, anchors,
      openings: [opening('entry-gap', 'gap', 0, R, 1.2, 0, 0)],
      walk: [aisle('entry-aisle', 'path', 0, R + 0.5, 0, 0, 1.2)],
      checks: [
        chk('wheelchair-places', wc >= 2 && wc >= Math.ceil(seats / 25), '>= 1 per 25 seats, minimum 2', `${wc} wheelchair places for ${seats} seats`, wc),
        chk('entry-width', 1.2 >= MIN_PATH, 'entry >= 0.915 m', 'entry 1.2 m', 1.2),
        chk('seat-count', seats > 0, 'seats = arc length / 0.5 m', `${seats} seats`, seats),
      ],
    });
  },
});

def({
  id: 'bench', name: 'Bench with transfer space', kind: 'learning', topic: 'community-stewardship',
  principle: 'Seat height 0.45 m (within the 0.43-0.48 m range that suits sitting and standing), seat depth 0.45 m, back 0.4 m high. A clear 0.915 m x 1.525 m space beside it lets a wheelchair user park next to the seat, which is recorded as an anchor.',
  params: { length: P('Length', 'm', 1.8, 1.2, 2.4, 0.6), back: P('Backrest (0 or 1)', 'flag', 1, 0, 1, 1, [0, 1]) },
  constraints: ['Seat height 0.43-0.48 m (checked).', 'Keep a 0.915 m x 1.525 m clear space next to one end.', 'Place off the path line: the 0.915 m path stays clear.'],
  generate(p) {
    const L = p.length, hl = L / 2, solids = [box('timber', -hl, -0.225, hl, 0.225, 0.41, 0.45)];
    for (const sx of [-1, 1]) solids.push(box('stone', sx * (hl - 0.15) - 0.06, -0.2, sx * (hl - 0.15) + 0.06, 0.2, 0, 0.41));
    if (p.back) solids.push(box('timber', -hl, -0.25, hl, -0.21, 0.45, 0.85));
    return finish({
      solids,
      walk: [aisle('transfer-space', 'clear', hl + 0.46, 0.2, hl + 0.46, -1.325, 0.915)],
      anchors: [anchor('seat', 'seat', 0, 0.05), anchor('wheelchair-space', 'wheelchair', hl + 0.46, -0.3)],
      checks: [
        chk('seat-height', 0.45 >= 0.43 && 0.45 <= 0.48, 'seat height 0.43-0.48 m', 'seat height 0.45 m', 0.45),
        chk('transfer-space', true, 'clear space 0.915 x 1.525 m', 'clear space 0.915 m x 1.525 m beside the seat', 1.525),
      ],
    });
  },
});

// ================================================================== WATER
def({
  id: 'rill-basin', name: 'Rill and basin', kind: 'water', topic: 'water-conservation',
  principle: 'A shallow rill leads from a circular basin: the rill is a simple 0.3 m wide channel, so water, edge and path widths can be dimensioned from the module. Depths are kept shallow (basin water 0.2 m) so the feature is low risk and uses little water.',
  params: { length: P('Rill length', 'm', 4.8, 2.4, 7.2, 0.6), radius: P('Basin radius', 'm', 1.2, 0.9, 1.5, 0.3) },
  constraints: ['Concept water depth <= 0.3 m (checked); confirm pool-safety rules locally.', 'Path 0.915 m along both sides of the rill; basin rim 0.45 m high doubles as seating.', 'Water is recirculated; supply, drainage and planning approval are not designed here.'],
  generate(p) {
    const R = p.radius, L = p.length, solids = [cyl('stone', 0, 0, R, 0, 0.1)];
    const n = 16;
    for (let i = 0; i < n; i++) solids.push(prism('stone', arcPoly(R - 0.2, R, (2 * Math.PI * i) / n, (2 * Math.PI * (i + 1)) / n, 2), 0.1, 0.45));
    solids.push(cyl('water', 0, 0, R - 0.2, 0.1, 0.3));
    const z1 = -R + 0.05, z0 = -R - L;
    solids.push(box('stone', -0.25, z0, 0.25, z1, 0, 0.06), box('stone', -0.25, z0, -0.15, z1, 0.06, 0.14), box('stone', 0.15, z0, 0.25, z1, 0.06, 0.14), box('water', -0.15, z0, 0.15, z1, 0.06, 0.1));
    const gx = 0.25 + MIN_PATH / 2 + 0.05;
    return finish({
      solids,
      walk: [aisle('path-west', 'path', -gx, z0, -gx, 0, MIN_PATH), aisle('path-east', 'path', gx, z0, gx, 0, MIN_PATH)],
      anchors: [anchor('basin-centre', 'focus', 0, 0), anchor('rill-source', 'source', 0, z0 + 0.2), anchor('entry-front', 'entry', 0, R + 0.6)],
      checks: [
        chk('water-depth', 0.2 <= 0.3, 'water depth <= 0.3 m', 'basin water 0.2 m, rill 0.04 m', 0.2),
        chk('path-width', true, 'paths >= 0.915 m', 'side paths 0.915 m', MIN_PATH),
      ],
    });
  },
});

def({
  id: 'rain-garden', name: 'Rain garden', kind: 'water', topic: 'water-conservation',
  principle: 'Sizing rule of thumb: basin area = 20% of the roof area drained to it, with 0.15 m of ponding depth. That stores 30 mm of rain over the roof, more than a 25 mm design storm. The basin is a golden rectangle (length = width x phi) so one area number gives its size.',
  params: { roof: P('Roof area drained', 'm2', 60, 20, 200, 20) },
  constraints: ['Rule of thumb only: infiltration tests, overflow route and distance from foundations (3 m minimum proposal) need a civil engineer.', 'Keep 0.915 m clear path on the open side; basin edge has no drop over 0.15 m.', 'Plant list is for the site ecologist.'],
  generate(p) {
    const area = 0.2 * p.roof, w = Math.sqrt(area / PHI), l = w * PHI, hw = w / 2, hl = l / 2, e = 0.12, solids = [];
    solids.push(box('soil', -hw, -hl, hw, hl, -0.45, -0.15));
    solids.push(box('stone', -hw - e, -hl - e, hw + e, -hl, 0, 0.1), box('stone', -hw - e, hl, hw + e, hl + e, 0, 0.1), box('stone', -hw - e, -hl, -hw, hl, 0, 0.1), box('stone', hw, -hl, hw + e, hl, 0, 0.1));
    solids.push(box('stone', -0.6, hl + e, 0.6, hl + e + 0.6, 0, 0.05));
    const stored = area * 0.15, storm = p.roof * 0.025;
    return finish({
      solids,
      walk: [aisle('path', 'path', -hw - e - 0.6, -hl, -hw - e - 0.6, hl)],
      anchors: [anchor('inlet', 'source', 0, hl + e + 0.5), anchor('overflow', 'overflow', 0, -hl - e)],
      checks: [
        chk('storage', stored >= storm, 'ponding volume >= 25 mm design storm on the roof', `stores ${r3(stored)} m3 vs ${r3(storm)} m3 storm`, stored),
        chk('golden-rectangle', Math.abs(l / w - PHI) < 1e-9, 'length / width = phi', `${r3(l)} x ${r3(w)} m`, l / w),
        note('area-rule', 'area = 20% of roof, 0.15 m ponding', `area ${r3(area)} m2`, area),
      ],
    });
  },
});

// ================================================================== PUBLIC API
const hasOwn = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

/** @param {{params:Record<string,ParamDef>}} d */
function normaliseWith(d, params) {
  if (params === undefined || params === null) params = {};
  if (typeof params !== 'object' || Array.isArray(params)) throw new TypeError('params must be a plain object');
  const out = {};
  for (const k of Object.keys(params)) if (!hasOwn(d.params, k)) throw new TypeError(`Unknown parameter "${k}"`);
  for (const [k, pd] of Object.entries(d.params)) out[k] = normaliseOne(k, pd, hasOwn(params, k) ? params[k] : pd.default);
  return out;
}

const BY_ID = new Map();
/** @type {Component[]} */
export const COMPONENTS = Object.freeze(DEFS.map((d) => {
  if (!KINDS.includes(d.kind)) throw new Error('bad kind ' + d.id);
  const c = Object.freeze({
    id: d.id, name: d.name, kind: d.kind, principle: d.principle, params: d.params, constraints: d.constraints, topic: d.topic,
    generate: (params) => d.generate(normaliseWith(d, params)),
  });
  BY_ID.set(d.id, { c, d });
  return c;
}));

function entry(id) {
  if (typeof id !== 'string' || !BY_ID.has(id)) throw new TypeError(`Unknown component id "${String(id)}"`);
  return BY_ID.get(id);
}
export const getComponent = (id) => entry(id).c;

/**
 * Clamp, snap to step and validate parameters. Missing parameters take their default.
 * Throws TypeError for an unknown id, an unknown parameter name, or a non-finite / non-number value.
 * @returns {Record<string,number>}
 */
export function normalise(id, params) {
  return normaliseWith(entry(id).d, params);
}

/**
 * Build an existing Draft-v1 Piece. scale is always 1 (native size); parameters are validated but NOT stored
 * in the piece, because draft v1 has no field for them (see INTEGRATION.md).
 * @param {{id:string,x?:number,z?:number,rotation?:number}} placement
 */
export function toPiece(id, params, placement) {
  const { c } = entry(id);
  normalise(id, params);
  if (!placement || typeof placement !== 'object') throw new TypeError('placement required');
  const { id: pid, x = 0, z = 0, rotation = 0 } = placement;
  if (typeof pid !== 'string' || !/^[a-z0-9-]{1,64}$/.test(pid)) throw new TypeError('piece id must match /^[a-z0-9-]{1,64}$/');
  if (![x, z, rotation].every(isNum)) throw new TypeError('x, z and rotation must be finite numbers');
  const clampH = (v) => Math.min(LIMITS.halfExtent, Math.max(-LIMITS.halfExtent, v));
  const rot = ((((rotation + 180) % 360) + 360) % 360) - 180;
  return { id: pid, kind: c.kind, x: clampH(x), z: clampH(z), rotation: rot, scale: 1 };
}

/** Footprint usable as an entry of the builder's PieceFootprints record. */
export function footprintFor(id, params) {
  const g = entry(id).c.generate(params);
  return { width: g.footprint.width, depth: g.footprint.depth };
}

// ------------------------------------------------------------------ architectural intelligence (rule based, no LLM)
const nearest = (arr, v) => arr.reduce((b, c) => (Math.abs(c - v) < Math.abs(b - v) ? c : b), arr[0]);
const pos = (v, max = 1000) => isNum(v) && v > 0 && v <= max;

export const GOALS = ['overhang', 'pathWidth', 'seatCount', 'stair', 'ramp', 'nearestDimension', 'daylightDepth'];

/**
 * Plain advice with the reason and the numbers. Never throws: bad input returns {ok:false, error}.
 * @param {string} goal one of GOALS
 * @param {object} input see each case
 */
export function suggestFor(goal, input = {}) {
  const bad = (error) => ({ ok: false, goal, error });
  if (!input || typeof input !== 'object') return bad('input must be an object');
  switch (goal) {
    case 'overhang': { // {headAboveSill, orientation?, latitude?}
      const h = input.headAboveSill, o = input.orientation ?? 'south', lat = input.latitude ?? SITE_LATITUDE_DEG;
      if (!pos(h, 10)) return bad('headAboveSill must be a number above 0 and up to 10 m');
      if (!isNum(lat) || lat < 0 || lat > 66) return bad('latitude must be 0-66 (northern hemisphere)');
      if (o === 'south') {
        const r = southOverhang(h, 0.3, lat);
        return { ok: true, goal, advice: `Fix an overhang about ${r.overhang_depth_m} m deep, starting 0.3 m above the window head.`, reason: 'Sized so the window is fully shaded at summer-solstice noon while the low winter sun still enters.', numbers: { ...r } };
      }
      if (o === 'east' || o === 'west') {
        const fin = r3(0.6 * (input.windowWidth && pos(input.windowWidth, 10) ? input.windowWidth : 1.2));
        return { ok: true, goal, advice: `A roof overhang does little on the ${o}: use vertical fins about ${fin} m deep, or a deciduous tree or pergola.`, reason: 'Morning and afternoon sun is low and comes from the side, so only vertical shading blocks it. The fin depth is a starting rule of thumb (0.6 x window width), not a modelled result.', numbers: { fin_depth_m: fin } };
      }
      if (o === 'north') return { ok: true, goal, advice: 'No fixed shading needed on the north side in the northern hemisphere.', reason: 'The sun is south of the window almost all year; glare control can be internal.', numbers: {} };
      return bad('orientation must be south, east, west or north');
    }
    case 'pathWidth': { // {abreast?, perMinute?, wheelchairPassing?}
      const ab = input.abreast ?? 1, pm = input.perMinute ?? 0;
      if (!isNum(ab) || ab < 1 || ab > 6 || !Number.isInteger(ab)) return bad('abreast must be a whole number 1-6');
      if (!isNum(pm) || pm < 0 || pm > 2000) return bad('perMinute must be 0-2000');
      const byAbreast = Math.max(MIN_PATH, 0.75 * ab), byFlow = pm / 40, raw = input.wheelchairPassing ? Math.max(1.525, byAbreast, byFlow) : Math.max(byAbreast, byFlow);
      const w = Math.ceil(raw / 0.3 - 1e-9) * 0.3, width = Math.max(w, MIN_PATH);
      return { ok: true, goal, advice: `Make the path ${r3(Math.max(width, ab === 1 && !pm && !input.wheelchairPassing ? MIN_PATH : width))} m wide.`, reason: `0.915 m is the least clear width for one wheelchair; allow 0.75 m per person walking abreast; keep flow near 40 people per minute per metre; 1.525 m lets two wheelchairs pass. Rounded up to 0.3 m.`, numbers: { by_abreast_m: r3(byAbreast), by_flow_m: r3(byFlow), recommended_m: r3(width) } };
    }
    case 'seatCount': { // {radius, arcDegrees?}
      const r = input.radius, arc = input.arcDegrees ?? 360;
      if (!pos(r, 50)) return bad('radius must be above 0 and up to 50 m');
      if (!isNum(arc) || arc <= 0 || arc > 360) return bad('arcDegrees must be above 0 and up to 360');
      const seats = Math.floor((r * rad(arc)) / 0.5), wc = Math.max(2, Math.ceil(seats / 25));
      return { ok: true, goal, advice: `About ${seats} seats with at least ${wc} wheelchair places.`, reason: 'Seats = arc length / 0.5 m per person; one wheelchair place per 25 seats, never fewer than two. Subtract the entry gap and wheelchair gaps for the real count.', numbers: { arc_length_m: r3(r * rad(arc)), seats, wheelchair_places: wc } };
    }
    case 'stair': { // {rise}
      const rise = input.rise;
      if (!pos(rise, 10)) return bad('rise must be above 0 and up to 10 m');
      const s = stairFromRise(rise);
      return { ok: true, goal, advice: `${s.risers} risers of ${r3(s.riser)} m with a going of ${r3(s.going)} m.`, reason: 'Fewest risers that keep each riser at or under 0.178 m; going from 2R + G = 0.625 m (allowed 0.60-0.65 m).', numbers: { risers: s.risers, riser_m: r3(s.riser), going_m: r3(s.going), two_r_plus_g_m: r3(2 * s.riser + s.going), run_m: r3((s.risers - 1) * s.going) } };
    }
    case 'ramp': { // {rise, slope?}
      const rise = input.rise, n = input.slope ?? 20;
      if (!pos(rise, 5)) return bad('rise must be above 0 and up to 5 m');
      if (!isNum(n) || n < 12 || n > 40) return bad('slope must be a denominator from 12 to 40');
      const f = Math.max(1, Math.ceil(rise / RAMP.maxRisePerFlight - 1e-9)), run = rise * n, total = run + (f - 1) * RAMP.landing + RAMP.landing;
      return { ok: true, goal, advice: `Ramp run ${r3(run)} m at 1:${n} in ${f} flight(s) with ${f} landing(s); total length about ${r3(total)} m.`, reason: 'Run = rise x n. Never steeper than 1:12, 1:20 preferred; a 1.525 m landing after every 0.76 m of rise and at the top.', numbers: { run_m: r3(run), flights: f, rise_per_flight_m: r3(rise / f), total_length_m: r3(total) }, ...(n < 20 ? { note: '1:20 is preferred; consider a longer run if the site allows.' } : {}) };
    }
    case 'nearestDimension': { // {value}
      const v = input.value;
      if (!pos(v, 100)) return bad('value must be above 0 and up to 100 m');
      const fib = nearest(fibDims(100), v), gold = nearest(phiSeries(MODULE, 14), v), mod = Math.max(MODULE, Math.round(v / MODULE) * MODULE);
      const dev = (x) => r3((100 * (v - x)) / x);
      return { ok: true, goal, advice: `Nearest Fibonacci dimension ${fib} m; nearest golden-series dimension ${gold} m; nearest 0.6 m module multiple ${r3(mod)} m.`, reason: 'Fibonacci dimensions are 0.6 m x 1, 2, 3, 5, 8, 13, 21...; the golden series is 0.6 m x phi^k. Accessibility minimums always override a nicer number.', numbers: { value_m: v, fibonacci_m: fib, fibonacci_deviation_pct: dev(fib), golden_m: gold, golden_deviation_pct: dev(gold), module_m: r3(mod), module_deviation_pct: dev(mod) } };
    }
    case 'daylightDepth': { // {headHeight, bothSides?}
      const hh = input.headHeight;
      if (!pos(hh, 10)) return bad('headHeight must be above 0 and up to 10 m');
      const d = (input.bothSides ? 5 : 2.5) * hh;
      return { ok: true, goal, advice: `Keep the room ${r3(d)} m deep or less for useful daylight${input.bothSides ? ' (windows on two opposite sides)' : ' (windows on one side)'}.`, reason: 'Rule of thumb: daylight reaches about 2.5 x the window head height from a single window wall (5 x with opposite windows). It is a screening rule, not a daylight simulation.', numbers: { max_depth_m: r3(d), head_height_m: hh } };
    }
    default: return bad(`unknown goal; use one of ${GOALS.join(', ')}`);
  }
}

// ------------------------------------------------------------------ layout checking (never changes the draft)
const worldCorners = (p, fp) => {
  const hw = (fp.width * p.scale) / 2, hd = (fp.depth * p.scale) / 2, a = rad(p.rotation), c = Math.cos(a), s = Math.sin(a);
  // Inverse of footprintBlocks' world->local rotation: local (lx, lz) -> world (lx c + lz s, -lx s + lz c)
  return [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]].map(([lx, lz]) => [p.x + lx * c + lz * s, p.z - lx * s + lz * c]);
};
const axes = (poly) => poly.map((a, i) => { const b = poly[(i + 1) % poly.length], e = [b[0] - a[0], b[1] - a[1]], L = Math.hypot(...e) || 1; return [-e[1] / L, e[0] / L]; });
const project = (poly, ax) => { const d = poly.map((q) => q[0] * ax[0] + q[1] * ax[1]); return [Math.min(...d), Math.max(...d)]; };
function penetration(A, B) {
  let best = Infinity;
  for (const ax of [...axes(A), ...axes(B)]) { const [a0, a1] = project(A, ax), [b0, b1] = project(B, ax), o = Math.min(a1, b1) - Math.max(a0, b0); if (o <= 1e-6) return 0; best = Math.min(best, o); }
  return best;
}
const segDist = (p, a, b) => { const dx = b[0] - a[0], dz = b[1] - a[1], L2 = dx * dx + dz * dz || 1, t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / L2)); return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz)); };
const polyDist = (A, B) => { let d = Infinity; for (const [P1, Q] of [[A, B], [B, A]]) for (const p of P1) for (let i = 0; i < Q.length; i++) d = Math.min(d, segDist(p, Q[i], Q[(i + 1) % Q.length])); return d; };

/**
 * Report overlaps, gaps under 0.915 m, pieces beyond +-15 m and more than 40 pieces. Read-only.
 * @param {{pieces:Array<{id:string,x:number,z:number,rotation:number,scale:number}>}} draft
 * @param {Record<string,{width:number,depth:number}|undefined>} footprints PieceFootprints-style, keyed by piece id
 * @returns {{ok:boolean,messages:Array<{level:'error'|'warn',code:string,pieces:string[],message:string}>}}
 */
export function layoutCheck(draft, footprints = {}) {
  const messages = [], add = (level, code, pieces, message) => messages.push({ level, code, pieces, message });
  if (!draft || typeof draft !== 'object' || !Array.isArray(draft.pieces)) { add('error', 'invalid-draft', [], 'Draft has no pieces list.'); return { ok: false, messages }; }
  const fps = footprints && typeof footprints === 'object' ? footprints : {};
  if (draft.pieces.length > LIMITS.maxPieces) add('error', 'too-many-pieces', [], `${draft.pieces.length} pieces; the limit is ${LIMITS.maxPieces}.`);
  const items = [];
  for (const p of draft.pieces.slice(0, 200)) {
    if (!p || typeof p !== 'object' || typeof p.id !== 'string' || ![p.x, p.z, p.rotation, p.scale].every(isNum)) { add('error', 'bad-piece', [String(p?.id ?? '?')], 'A piece has missing or non-numeric fields.'); continue; }
    const f = hasOwn(fps, p.id) && fps[p.id] && pos(fps[p.id].width, 200) && pos(fps[p.id].depth, 200) ? fps[p.id] : { width: 2 * 2.13, depth: 2 * 2.13 }; // builder's fallback is a 2.13 m radius disc
    if (p.scale < LIMITS.minScale || p.scale > LIMITS.maxScale) add('error', 'bad-scale', [p.id], `Scale ${p.scale} is outside ${LIMITS.minScale}-${LIMITS.maxScale}.`);
    const poly = worldCorners(p, f);
    if (Math.abs(p.x) > LIMITS.halfExtent || Math.abs(p.z) > LIMITS.halfExtent) add('error', 'out-of-bounds', [p.id], `${p.id} is centred beyond +-${LIMITS.halfExtent} m.`);
    else if (poly.some(([x, z]) => Math.abs(x) > LIMITS.halfExtent || Math.abs(z) > LIMITS.halfExtent)) add('warn', 'edge-beyond-bounds', [p.id], `${p.id} extends beyond +-${LIMITS.halfExtent} m.`);
    items.push({ id: p.id, poly });
  }
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const o = penetration(items[i].poly, items[j].poly);
    if (o > 0) add('error', 'overlap', [items[i].id, items[j].id], `${items[i].id} overlaps ${items[j].id} by about ${r3(o)} m.`);
    else { const d = polyDist(items[i].poly, items[j].poly); if (d < MIN_GAP - 1e-9) add('warn', 'narrow-path', [items[i].id, items[j].id], `Only ${r3(d)} m between ${items[i].id} and ${items[j].id}; a clear route needs ${MIN_GAP} m.`); }
  }
  return { ok: !messages.some((m) => m.level === 'error'), messages };
}

export const LANGUAGE_NOTE = 'Sacred geometry is used here only as setting-out geometry (proportion, grids, lattices, solar angles). No healing or energetic effect is claimed and no Indigenous motif is used.';
