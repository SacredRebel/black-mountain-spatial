import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ARRIVAL, BENCH, FORECOURT, PLANTING, decksOf, pathLines } from '../twin/retreat-plan.mjs';

const T = JSON.parse(readFileSync(new URL('../twin/data/twin.json', import.meta.url)));
const solid = T.buildings.filter(b => !b.ground), lines = pathLines();
const inside = (b, x, y, pad = 0) => { const dx = x - b.x, dy = y - b.y, c = Math.cos(b.rot), s = Math.sin(b.rot); return Math.abs(dx * c + dy * s) < b.w / 2 + pad && Math.abs(-dx * s + dy * c) < b.d / 2 + pad; };

test('the bench dresses only recorded phase 2 buildings of its own place', () => {
  for (const id of BENCH) { const b = T.buildings.find(q => q.id === id); assert.ok(b && b.scenario === 'phase2' && Math.hypot(b.x - 4872.5, b.y - 3052.5) < 125, id); }
});
test('no path, forecourt or planted oak runs into a building of any phase, nor an oak into a path', () => {
  const hits = [];
  lines.forEach(([h, p], k) => p.forEach(([x, y]) => { for (const b of solid) if (inside(b, x, y, h * .8)) hits.push(`path ${k} ${b.id}`); }));
  for (let a = 0; a < 6.28; a += .1) for (const b of solid) if (inside(b, FORECOURT[0] + Math.cos(a) * FORECOURT[2], FORECOURT[1] + Math.sin(a) * FORECOURT[2])) hits.push('forecourt ' + b.id);
  for (const t of PLANTING) { for (const b of solid) if (inside(b, t.x, t.y, 3)) hits.push(`oak ${t.x},${t.y} ${b.id}`); lines.forEach(([h, p], k) => { if (p.some(q => Math.hypot(q[0] - t.x, q[1] - t.y) < h + .7)) hits.push(`oak ${t.x},${t.y} path ${k}`); }); }
  assert.deepEqual([...new Set(hits)], []);
});
test('steps run from the porch down to the ground without a gap', () => {
  const lodge = T.buildings.find(b => b.id === 'b057'), { decks, steps } = decksOf(lodge, () => -1.3);
  assert.equal(steps[0].z0, decks[0].z1); let y = decks[0].y; for (const s of steps) { assert.ok(y - s.y < .17); y = s.y; } assert.ok(y - -1.3 < .2 && y > -1.3);
  assert.equal(decksOf(lodge, () => .5).steps.length, 0);
});
test('arrival stands free in front of the lodge, looking at it', () => {
  const [x, y, h] = ARRIVAL, b = T.buildings.find(q => q.id === 'b057'), a = Math.atan2(b.x - x, b.y - y) * 180 / Math.PI; assert.ok(!solid.some(q => inside(q, x, y, 2))); assert.ok(Math.abs(a - h) < 3);
});
