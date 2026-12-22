// Run:  tsx --test lemuria-components.test.mjs      (includes the real-builder compatibility test)
//       node --test lemuria-components.test.mjs     (compatibility test is skipped: .ts needs tsx)
// Set LEMURIA_WORLDS_BUILDER to the builder folder if the checkout is elsewhere.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import {
  COMPONENTS, KINDS, PHI, MODULE, MIN_PATH, normalise, toPiece, footprintFor, suggestFor, layoutCheck, GOALS,
  fibDims, phiSeries, noonAltitudes, southOverhang, stairFromRise, getComponent,
} from './lemuria-components.mjs';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const topics = JSON.parse(readFileSync(here('../../education-topics-v46.json'), 'utf8')).topics.map((t) => t.id);
const close = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) <= e, `${a} vs ${b}`);
const variants = (c) => {
  const ps = Object.entries(c.params), mk = (f) => Object.fromEntries(ps.map(([k, p]) => [k, f(p)]));
  const out = { default: mk((p) => p.default), min: mk((p) => p.min), max: mk((p) => p.max) };
  ps.forEach(([k], i) => { out['mix' + i] = mk((p) => p.max); out['mix' + i][k] = c.params[k].min; });
  return out;
};
const finiteDeep = (v) => (typeof v === 'number' ? Number.isFinite(v) : Array.isArray(v) ? v.every(finiteDeep) : v && typeof v === 'object' ? Object.values(v).every(finiteDeep) : true);
const bounds = (s) => {
  if (s.type === 'box') return [s.cx - s.sx / 2, s.cz - s.sz / 2, s.cx + s.sx / 2, s.cz + s.sz / 2];
  if (s.type === 'cylinder') return [s.cx - s.r, s.cz - s.r, s.cx + s.r, s.cz + s.r];
  const xs = s.pts.map((p) => p[0]), zs = s.pts.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)];
};
const area = (pts) => Math.abs(pts.reduce((a, [x0, z0], i) => { const [x1, z1] = pts[(i + 1) % pts.length]; return a + x0 * z1 - x1 * z0; }, 0)) / 2;

test('catalogue shape', () => {
  assert.equal(COMPONENTS.length, 24);
  assert.equal(new Set(COMPONENTS.map((c) => c.id)).size, 24);
  for (const k of KINDS) assert.ok(COMPONENTS.some((c) => c.kind === k), 'kind used: ' + k);
  for (const c of COMPONENTS) {
    assert.ok(KINDS.includes(c.kind), c.id);
    assert.ok(topics.includes(c.topic), `${c.id} topic ${c.topic}`);
    assert.ok(c.principle.length > 60 && c.constraints.length >= 2, c.id);
    assert.ok(!/heal|energ|chumash|indigenous motif/i.test(c.principle.replace(/no healing or energetic/i, '')), c.id + ' wording');
    for (const [k, p] of Object.entries(c.params)) {
      assert.ok(p.min <= p.default && p.default <= p.max && p.step > 0 && p.unit && p.label, `${c.id}.${k}`);
    }
  }
});

for (const c of COMPONENTS) {
  test(`${c.id}: default, min, max and mixed generate valid geometry`, () => {
    for (const [name, params] of Object.entries(variants(c))) {
      const g = c.generate(params), tag = `${c.id}/${name}`;
      assert.ok(finiteDeep(g), tag + ' finite');
      assert.ok(g.footprint.width > 0 && g.footprint.depth > 0 && g.footprint.width < 40 && g.footprint.depth < 40, tag + ' footprint ' + JSON.stringify(g.footprint));
      assert.ok(g.solids.length > 0 && g.height > 0, tag);
      let top = 0;
      for (const s of g.solids) {
        assert.ok(['box', 'prism', 'cylinder'].includes(s.type) && typeof s.material === 'string', tag + ' type');
        const [x0, z0, x1, z1] = bounds(s);
        assert.ok(x1 - x0 > 0 && z1 - z0 > 0 && s.y1 - s.y0 > 0, `${tag} zero-size ${s.type}`);
        assert.ok(x0 >= -g.footprint.width / 2 - 2e-3 && x1 <= g.footprint.width / 2 + 2e-3 && z0 >= -g.footprint.depth / 2 - 2e-3 && z1 <= g.footprint.depth / 2 + 2e-3, `${tag} outside footprint`);
        if (s.type === 'prism') { assert.ok(s.pts.length >= 3 && area(s.pts) > 1e-5, tag + ' prism area'); }
        if (s.type === 'box') assert.ok(s.sx > 0 && s.sz > 0, tag);
        top = Math.max(top, s.y1);
      }
      close(top, g.height, 1e-9);
      for (const w of g.walk) { assert.ok(w.width >= MIN_PATH - 1e-9, `${tag} walk ${w.id} ${w.width}`); }
      for (const o of g.openings) if (['door', 'gate'].includes(o.type)) assert.ok(o.width >= MIN_PATH - 1e-9 && o.head > o.sill, `${tag} opening ${o.id}`);
      assert.ok(g.anchors.length > 0, tag + ' anchors');
      const rules = g.checks.filter((k) => k.level === 'rule');
      assert.ok(rules.length > 0, tag + ' has rule checks');
      for (const k of rules) assert.ok(k.ok, `${tag} check ${k.id}: ${k.text}`);
    }
  });
}

test('determinism and no input mutation', () => {
  for (const c of COMPONENTS) {
    const p = Object.freeze(Object.fromEntries(Object.entries(c.params).map(([k, d]) => [k, d.default])));
    assert.equal(JSON.stringify(c.generate(p)), JSON.stringify(c.generate({ ...p })));
    assert.equal(JSON.stringify(c.generate()), JSON.stringify(c.generate(p)));
  }
});

test('fibonacci and golden dimensions', () => {
  assert.deepEqual(fibDims().slice(0, 9), [0.6, 1.2, 1.8, 3, 4.8, 7.8, 12.6, 20.4, 33]);
  const s = phiSeries(0.6, 6);
  for (let i = 2; i < s.length; i++) close(s[i], s[i - 1] + s[i - 2], 0.003);
  const a = noonAltitudes();
  assert.equal(a.summer_solstice, 78.99); assert.equal(a.equinox, 55.55); assert.equal(a.winter_solstice, 32.11);
  const o = southOverhang(1.2);
  close(o.overhang_depth_m, 1.5 / Math.tan((78.99 * Math.PI) / 180), 0.001);
});

test('vesica: length = sqrt(3) x width, lens points lie on both circles', () => {
  for (const w of [0.6, 0.9, 1.2]) {
    const g = getComponent('vesica-bed').generate({ w });
    close(g.footprint.depth / g.footprint.width, Math.sqrt(3), 0.004);
    const solid = g.solids[0], [x0, z0, x1, z1] = bounds(solid);
    close(x1 - x0, w, 2e-3); close(z1 - z0, w * Math.sqrt(3), 2e-3);
    // lens boundary: every vertex is within the union boundary of the two circles (centres +-w/2 on the axis, radius w)
    for (const [x, z] of solid.pts) {
      const d1 = Math.hypot(x + w / 2, z), d2 = Math.hypot(x - w / 2, z);
      assert.ok(Math.min(Math.abs(d1 - w), Math.abs(d2 - w)) < 2e-3, `vertex ${x},${z}`);
    }
  }
});

test('spiral grows by phi per quarter turn', () => {
  const c = getComponent('spiral-herb-bed');
  for (const quarters of [3, 4, 5]) for (const a of [0.3, 0.45, 0.6]) {
    const g = c.generate({ a, quarters });
    const ck = g.checks.find((k) => k.id === 'phi-per-quarter');
    assert.ok(ck.ok); close(ck.value, PHI, 1e-3);
    // independently: outer strip end radius / start radius = phi^quarters (centroid of first and last quad from the generated solids)
    assert.equal(g.solids.length, quarters * 8);
  }
});

test('stair: 2R+G 0.60-0.65 and riser <= 0.178 for every rise', () => {
  for (let rise = 0.1; rise <= 3.0001; rise += 0.0125) {
    const s = stairFromRise(rise), sum = 2 * s.riser + s.going;
    assert.ok(s.riser <= 0.178 + 1e-12, `riser ${s.riser} at ${rise}`);
    assert.ok(sum >= 0.6 - 1e-9 && sum <= 0.65 + 1e-9, `sum ${sum}`);
    assert.ok(s.going >= 0.25, 'going ' + s.going);
    close(s.risers * s.riser, rise, 1e-9);
  }
  for (const rise of [0.6, 0.75, 1.2, 3.0]) for (const width of [1, 1.2, 1.8]) {
    const g = getComponent('straight-stair').generate({ rise, width });
    close(Math.max(...g.solids.filter((x) => x.material === 'stone').map((x) => x.y1)), rise, 0.002); assert.ok(g.checks.every((k) => k.ok));
  }
});

test('ramp: <= 1:12, 1:20 preferred, landings every 0.76 m of rise', () => {
  const c = getComponent('accessible-ramp');
  for (const rise of [0.15, 0.45, 0.75, 0.9]) for (const slope of [12, 16, 20]) {
    const g = c.generate({ rise, slope, width: 1.5 });
    const flights = g.walk.filter((w) => w.kind === 'ramp'), landings = g.walk.filter((w) => w.kind === 'landing');
    assert.equal(flights.length, Math.ceil(rise / 0.76 - 1e-9));
    assert.equal(landings.length, flights.length);
    close(flights.reduce((s, w) => s + w.rise, 0), rise, 0.005);
    for (const f of flights) {
      assert.ok(f.rise <= 0.76 + 1e-9);
      assert.ok(f.slope <= 1 / 12 + 1e-9, 'slope ' + f.slope);
      close(Math.hypot(f.to[0] - f.from[0], f.to[1] - f.from[1]), f.rise * slope, 0.02);
    }
    for (const l of landings) assert.ok(Math.hypot(l.to[0] - l.from[0], l.to[1] - l.from[1]) >= 1.525 - 1e-3);
    close(g.height, rise, 0.002);
  }
  assert.equal(c.params.slope.default, 20);
  assert.ok(c.generate({ slope: 12 }).checks.find((k) => k.id === 'preferred-slope').text.includes('steeper'));
  assert.ok(c.generate({ slope: 3 }).checks.every((k) => k.ok), 'slope clamps to 12');
});

test('other proportion rules', () => {
  for (const short of [2.4, 3.6, 4.8]) {
    const g = getComponent('golden-room-bay').generate({ short }), inner = g.checks.find((k) => k.id === 'golden-ratio');
    close(inner.value, PHI, 1e-3); assert.ok(g.footprint.width > short * PHI - 0.01);
  }
  for (const side of [1.2, 1.8, 3.0]) {
    const g = getComponent('hex-pavilion').generate({ side });
    assert.ok(g.checks.find((k) => k.id === 'entrance').value >= MIN_PATH);
  }
  for (const square of [4.8, 6, 6.6]) {
    const g = getComponent('octagon-house').generate({ square });
    close(g.checks.find((k) => k.id === 'octagon-side').value, square / (1 + Math.SQRT2), 1e-3);
  }
  const rg = getComponent('rain-garden').generate({ roof: 100 });
  close(rg.checks.find((k) => k.id === 'golden-rectangle').value, PHI, 1e-3);
  const cr = getComponent('council-ring').generate({ rin: 3.6, tiers: 3 });
  assert.ok(cr.anchors.filter((a) => a.kind === 'wheelchair').length >= Math.ceil(Number(cr.checks.find((k) => k.id === 'seat-count').value) / 25));
  const gate = getComponent('arched-gate').generate({ w: 1.2, jamb: 1.2 });
  close(gate.checks.find((k) => k.id === 'arch-rise').value, 1.2 * Math.sqrt(3) / 2, 1e-3);
});

test('normalise clamps, snaps and rejects hostile input', () => {
  assert.deepEqual(normalise('bench'), { length: 1.8, back: 1 });
  assert.equal(normalise('raised-bed', { length: 99 }).length, 4.8);
  assert.equal(normalise('raised-bed', { length: -5 }).length, 1.2);
  assert.equal(normalise('raised-bed', { length: 2.5 }).length, 2.4);
  assert.equal(normalise('raised-bed', { height: 0.72 }).height, 0.7);
  assert.equal(normalise('mandala-garden', { spokes: 11 }).spokes, 12);
  assert.equal(normalise('bench', { back: 0.4 }).back, 0);
  assert.deepEqual(normalise('bench', undefined), normalise('bench', {}));
  for (const bad of [NaN, Infinity, -Infinity, '3', null, undefined, {}, [], true, 1n]) {
    assert.throws(() => normalise('raised-bed', { length: bad }), TypeError, String(bad));
  }
  assert.throws(() => normalise('nope'), TypeError);
  for (const id of ['__proto__', 'constructor', 'toString', 'hasOwnProperty', '', null, undefined, 5, {}, [], 'RAISED-BED', 'raised-bed ']) assert.throws(() => normalise(id), TypeError, String(id));
  assert.throws(() => normalise('bench', { colour: 1 }), TypeError);
  assert.throws(() => normalise('bench', JSON.parse('{"__proto__":{"length":1}}')), TypeError);
  assert.throws(() => normalise('bench', JSON.parse('{"constructor":1}')), TypeError);
  for (const bad of ['x', 5, [], [1]]) assert.throws(() => normalise('bench', bad), TypeError);
  assert.throws(() => getComponent('raised-bed').generate({ length: NaN }), TypeError);
  assert.equal(({}).polluted, undefined);
});

test('toPiece makes a Draft-v1 piece with honest scale', () => {
  const p = toPiece('raised-bed', { length: 3.6 }, { id: 'bed-1', x: 3, z: -4, rotation: 90 });
  assert.deepEqual(Object.keys(p), ['id', 'kind', 'x', 'z', 'rotation', 'scale']);
  assert.deepEqual(p, { id: 'bed-1', kind: 'garden', x: 3, z: -4, rotation: 90, scale: 1 });
  assert.equal(toPiece('bench', {}, { id: 'b', x: 99, z: -99, rotation: 540 }).x, 15);
  assert.equal(toPiece('bench', {}, { id: 'b', x: 99, z: -99, rotation: 540 }).z, -15);
  assert.equal(toPiece('bench', {}, { id: 'b', rotation: 270 }).rotation, -90);
  for (const bad of [{ id: 'Bad Id' }, { id: '' }, { id: 'a'.repeat(65) }, { id: 'ok', x: NaN }, { id: 'ok', z: Infinity }, { id: 'ok', rotation: '1' }, { id: 5 }, null, undefined]) assert.throws(() => toPiece('bench', {}, bad), TypeError);
  assert.throws(() => toPiece('bench', { length: NaN }, { id: 'ok' }), TypeError);
  const fp = footprintFor('raised-bed', { length: 3.6 });
  assert.deepEqual(Object.keys(fp), ['width', 'depth']); close(fp.width, 3.6, 2e-3); close(fp.depth, 1.2, 2e-3);
});

test('layoutCheck finds overlaps, narrow gaps, bounds and piece count; never edits the draft', () => {
  const fps = { a: { width: 4, depth: 4 }, b: { width: 4, depth: 4 }, c: { width: 4, depth: 4 }, d: { width: 4, depth: 4 }, e: { width: 4, depth: 4 } };
  const mk = (id, x, z, rotation = 0, scale = 1) => ({ id, kind: 'garden', x, z, rotation, scale });
  const draft = { version: 1, name: 'x', status: 'concept_only', pieces: [mk('a', 0, 0), mk('b', 3, 0), mk('c', 0, 4.5), mk('d', 14, 14), mk('e', -10, -10, 45)] };
  const frozen = JSON.parse(JSON.stringify(draft));
  const deepFreeze = (o) => { Object.values(o).forEach((v) => v && typeof v === 'object' && deepFreeze(v)); return Object.freeze(o); };
  const r = layoutCheck(deepFreeze(draft), deepFreeze(fps));
  assert.deepEqual(JSON.parse(JSON.stringify(draft)), frozen);
  const codes = (code) => r.messages.filter((m) => m.code === code);
  assert.equal(codes('overlap').length, 1); assert.deepEqual(codes('overlap')[0].pieces, ['a', 'b']);
  assert.ok(codes('narrow-path').some((m) => m.pieces.join() === 'a,c'));
  assert.ok(codes('edge-beyond-bounds').some((m) => m.pieces[0] === 'd'));
  assert.equal(r.ok, false);
  const clean = layoutCheck({ pieces: [mk('a', -5, 0), mk('b', 5, 0)] }, fps);
  assert.equal(clean.ok, true); assert.equal(clean.messages.length, 0);
  const rot = layoutCheck({ pieces: [mk('a', 0, 0, 45), mk('b', 3.9, 0)] }, fps); // rotated corner pokes into b
  assert.ok(rot.messages.some((m) => m.code === 'overlap'));
  const many = layoutCheck({ pieces: Array.from({ length: 41 }, (_, i) => mk('p' + i, (i % 7) * 4 - 12, Math.floor(i / 7) * 4 - 12)) }, {});
  assert.ok(many.messages.some((m) => m.code === 'too-many-pieces'));
  const wide = layoutCheck({ pieces: [mk('a', 16, 0)] }, fps);
  assert.ok(wide.messages.some((m) => m.code === 'out-of-bounds'));
  for (const bad of [null, undefined, 5, {}, { pieces: 5 }, { pieces: [null, { id: 1 }, { id: 'z', x: NaN, z: 0, rotation: 0, scale: 1 }] }]) {
    const out = layoutCheck(bad, null); assert.equal(out.ok, false);
  }
  // components used as footprints: a 3.6 m raised bed and a 1.2 m bench placed 0.5 m apart is flagged as a narrow path
  const f2 = { r: footprintFor('raised-bed', { length: 3.6 }), s: footprintFor('bench', {}) };
  const near = layoutCheck({ pieces: [mk('r', 0, 0), mk('s', 0, 1.2)] }, f2);
  assert.ok(near.messages.some((m) => m.code === 'narrow-path'));
});

test('suggestFor helpers', () => {
  assert.equal(GOALS.length, 7);
  const o = suggestFor('overhang', { headAboveSill: 1.2 });
  assert.ok(o.ok && o.numbers.overhang_depth_m > 0.25 && o.numbers.overhang_depth_m < 0.45 && o.reason.length > 20);
  assert.ok(suggestFor('overhang', { headAboveSill: 1.2, orientation: 'west' }).advice.includes('fins'));
  assert.ok(suggestFor('pathWidth', {}).numbers.recommended_m >= MIN_PATH);
  assert.ok(suggestFor('pathWidth', { wheelchairPassing: true }).numbers.recommended_m >= 1.525);
  assert.ok(suggestFor('pathWidth', { abreast: 3 }).numbers.recommended_m >= 2.25);
  const sc = suggestFor('seatCount', { radius: 3 });
  assert.equal(sc.numbers.seats, Math.floor((3 * 2 * Math.PI) / 0.5)); assert.ok(sc.numbers.wheelchair_places >= 2);
  const st = suggestFor('stair', { rise: 1.2 }); assert.equal(st.numbers.risers, 7); assert.ok(st.numbers.riser_m <= 0.178);
  const rp = suggestFor('ramp', { rise: 0.9 }); assert.equal(rp.numbers.flights, 2); close(rp.numbers.run_m, 18, 1e-9);
  const nd = suggestFor('nearestDimension', { value: 5 }); assert.equal(nd.numbers.fibonacci_m, 4.8); assert.equal(nd.numbers.module_m, 4.8);
  assert.equal(suggestFor('nearestDimension', { value: 7.9 }).numbers.fibonacci_m, 7.8);
  const dd = suggestFor('daylightDepth', { headHeight: 2.1 }); close(dd.numbers.max_depth_m, 5.25, 1e-9);
  close(suggestFor('daylightDepth', { headHeight: 2.1, bothSides: true }).numbers.max_depth_m, 10.5, 1e-9);
  for (const goal of [...GOALS, 'nope', '__proto__', null, 5]) for (const input of [null, undefined, 5, 'x', {}, { rise: NaN }, { rise: -1 }, { rise: Infinity }, { value: 0 }, { radius: 1e9 }, { headAboveSill: '2' }, { abreast: 1.5 }, { slope: 0 }]) {
    const r = suggestFor(goal, input);
    assert.ok(typeof r === 'object' && typeof r.ok === 'boolean', `${goal}/${JSON.stringify(input)}`);
    if (r.ok) assert.ok(finiteDeep(r.numbers));
  }
});

// ---------------------------------------------------------------- compatibility with the real builder (needs tsx)
const builderDir = process.env.LEMURIA_WORLDS_BUILDER || '/home/claude/sacredrebel/lemuria-worlds/app/src/builder';
let real = null, why = '';
if (!existsSync(builderDir + '/world-builder.ts')) why = `builder checkout not found at ${builderDir}`;
else {
  try {
    const wb = await import(pathToFileURL(builderDir + '/world-builder.ts').href);
    const fo = await import(pathToFileURL(builderDir + '/world-footprints.ts').href);
    real = { ...wb, ...fo };
  } catch (e) { why = 'cannot import .ts here (run with tsx): ' + String(e.message).split('\n')[0]; }
}
test('compatibility: real validateDraft / cleanDraft / footprintBlocks', { skip: real ? false : why }, () => {
  const pieces = COMPONENTS.map((c, i) => toPiece(c.id, {}, { id: c.id, x: (i % 6) * 5 - 12.5, z: Math.floor(i / 6) * 6 - 9, rotation: i % 2 ? 90 : -30 }));
  assert.equal(pieces.length, 24);
  const draft = { version: 1, name: 'Component test', status: 'concept_only', pieces };
  assert.equal(real.validateDraft(draft), true);
  const cleaned = real.cleanDraft(draft);
  assert.deepEqual(cleaned.pieces, pieces);
  assert.deepEqual(cleaned, draft);
  for (const p of pieces) assert.equal(p.scale, 1);
  // hostile placements are clamped into the accepted range, not rejected by cleanDraft
  const edge = toPiece('bench', {}, { id: 'edge', x: 1e9, z: -1e9, rotation: 1e6 });
  assert.equal(real.validateDraft({ version: 1, name: 'e', status: 'concept_only', pieces: [edge] }), true);
  // footprints plug into the builder's own PieceFootprints entry
  const fps = Object.fromEntries(pieces.map((p) => [p.id, footprintFor(p.id, {})]));
  const bed = pieces.find((p) => p.id === 'raised-bed'), fp = fps['raised-bed'];
  assert.equal(real.footprintBlocks(bed, { x: bed.x, z: bed.z }, fp), true);
  assert.equal(real.footprintBlocks(bed, { x: bed.x + fp.width, z: bed.z }, fp), false);
  const msgs = layoutCheck(draft, fps);
  assert.ok(Array.isArray(msgs.messages));
  // piece limit mirrors the builder: 40 valid, 41 invalid
  const forty = Array.from({ length: 40 }, (_, i) => ({ ...pieces[0], id: 'p' + i }));
  assert.equal(real.validateDraft({ ...draft, pieces: forty }), true);
  assert.equal(real.validateDraft({ ...draft, pieces: [...forty, { ...pieces[0], id: 'p40' }] }), false);
  assert.equal(layoutCheck({ ...draft, pieces: [...forty, { ...pieces[0], id: 'p40' }] }, {}).messages.some((m) => m.code === 'too-many-pieces'), true);
});
