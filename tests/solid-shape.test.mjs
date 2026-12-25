import test from 'node:test';
import assert from 'node:assert/strict';
import { setFlagsFromString } from 'node:v8';
import { runInNewContext } from 'node:vm';
import { shapeOf } from '../twin/solid.mjs';

/** Boxes [u0, u1, v0, v1, bottom, top] as triangles in the building's own frame: u to the right, y up, z = -v. */
const boxes = (...list) => { const pos = [], idx = []; for (const [u0, u1, v0, v1, a, b] of list) { const n = pos.length / 3; for (const y of [a, b]) for (const [u, v] of [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]) pos.push(u, y, -v);
  for (const q of [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]) idx.push(n + q[0], n + q[1], n + q[2], n + q[0], n + q[2], n + q[3]); } return { pos, idx }; };
const shape = (parts, ground = () => 0, water = []) => shapeOf({ parts: [boxes(...parts), ...water.map(b => ({ ...boxes(b), water: true }))], ground });
const stairs = Array.from({ length: 5 }, (_, k) => [-1.6, 1.6, -4 - .32 * (5 - k), -4 - .32 * (4 - k), -1, .17 * (k + 1)]);

test('a house stops you on every side; open ground beside it does not', () => {
  const s = shape([[-3, 3, -3, 3, -1, 4]]); assert.equal(s.at(0, 0), null); assert.equal(s.at(3.1, 0), null); assert.equal(s.at(3.7, 0), undefined, 'the natural ground'); assert.equal(s.at(0, -3.7), undefined);
});
test('a stone base is climbed by its steps at the height they are drawn, and by nothing else', () => {
  const s = shape([[-4, 4, -4, 4, -1, 1.02], ...stairs, [-2, 2, -1, 3, 1, 5]]);
  assert.ok(Math.abs(s.at(0, -3.4) - 1.02) < .01); assert.ok(Math.abs(s.at(0, -4 - .32 * 2.5) - .51) < .01); assert.equal(s.at(0, 1), null, 'the house on it'); assert.ok(Math.abs(s.at(3.5, 3.5) - 1.02) < .01, 'all round the house');
  assert.equal(shape([[-4, 4, -4, 4, -1, 1.02]]).at(0, 0), null, 'without steps nobody gets up');
});
test('a base level with the slope behind it is walked onto from there', () => {
  const s = shape([[-4, 4, -4, 4, -3, 0]], (u, v) => v > 4 ? 0 : -1.5); assert.ok(Math.abs(s.at(0, 3)) < .01); assert.ok(Math.abs(s.at(0, -3.5)) < .01); assert.equal(s.at(0, -4.8), undefined, 'below the ledge: the ground');
});
test('open ground of a garden stays open; a pool, a post and a room without a way in do not', () => {
  const s = shape([[-6, 6, -6, 6, -1, .05], [-.1, .1, -4, -3.8, 0, 3], [2, 5, 2, 2.2, 0, 3], [2, 5, 4.8, 5, 0, 3], [2, 2.2, 2, 5, 0, 3], [4.8, 5, 2, 5, 0, 3]], () => 0, [[-5, -2, 2, 5, 0, .08]]);
  assert.ok(Math.abs(s.at(0, 0) - .05) < .01); assert.equal(s.at(0, -3.9), null); assert.equal(s.at(-3.5, 3.5), null, 'water'); assert.equal(s.at(3.5, 3.5), null, 'the closed room');
});
test('a slope is walked on its surface, not in stairs', () => {
  const pos = [-4, 0, 4, 4, 0, 4, 4, 2, -4, -4, 2, -4], s = shapeOf({ parts: [{ pos, idx: [0, 1, 2, 0, 2, 3] }], ground: (u, v) => v > 4 ? 2 : 0 });
  for (const v of [-3.1, -1.03, .4, 2.77]) assert.ok(Math.abs(s.at(1, v) - (v + 4) / 4) < .01, `${v}: ${s.at(1, v)}`);
});
test('under a low beam nobody walks, under a roof everybody does', () => {
  const s = shape([[-4, 4, 0, 1, 1.2, 1.4], [-4, 4, 3, 5, 2.6, 2.8]]); assert.equal(s.at(0, .5), null); assert.equal(s.at(0, 4), undefined);
});
test('an earth bank is walked up; the land buried under it and under the garden is not ground any more', () => {
  const ring = (r, y) => [[-r, y, r], [r, y, r], [r, y, -r], [-r, y, -r]], pos = [...ring(3, 12), ...ring(23, -.5), ...ring(3, 12)].flat(), idx = [8, 9, 10, 8, 10, 11]; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; idx.push(i, i + 4, j + 4, i, j + 4, j); }
  const s = shapeOf({ parts: [{ pos, idx, earth: true }], ground: () => 0 }); assert.ok(Math.abs(s.at(0, 0) - 12) < .01, 'the garden, 12 m up'); assert.ok(Math.abs(s.at(13, 0) - 5.75) < .1, `${s.at(13, 0)}`); assert.equal(s.at(23.5, 0), undefined);
  const low = shapeOf({ parts: [{ pos: [...ring(4, 1), ...ring(5, -.8), ...ring(4, 1)].flat(), idx, earth: true }], ground: () => 0 }); assert.ok(Math.abs(low.at(0, 0) - 1) < .01, 'a low steep bank is climbed too');
});
test('from a high base you may drop off the edge on every side, and only from above; into a wall never', () => {
  const s = shape([[-4, 4, -4, 4, -1, 1.02], ...stairs, [-2, 2, -1, 3, 1, 5]]);
  for (const [u, v] of [[3, 0], [-3, 0], [0, 3.5], [-3, -3.5]]) { const l = Math.hypot(u, v), out = []; for (let d = 0; d < 3; d += .05) { const U = u + u / l * d, V = v + v / l * d, z = s.at(U, V); out.push(z === null ? s.drop(U, V) : 'open'); } assert.ok(out.every(x => x), `${u}/${v}: a gap in the way down`); const edge = out.filter(x => x !== 'open'); assert.ok(edge.length, 'the strip beside the ledge'); for (const e of edge) assert.ok(Math.abs(e.from - 1.02) < .05 && Math.abs(e.to) < .05, JSON.stringify(e)); }
  assert.equal(s.drop(0, 1), undefined, 'the middle of the house'); assert.equal(shape([[-3, 3, -3, 3, -1, 4]]).drop(3.1, 0), undefined, 'a plain wall');
});
test('a crack in a floor is no hole to be caught in, a low post is still a post', () => {
  const crack = .24, plate = (u0, u1, v0, v1) => [u0, u1, v0, v1, -.5, 0], ring = [plate(-4, 0, -4, 4), plate(crack, 4, -4, 4), plate(0, crack, -4, 0), plate(0, crack, crack, 4)];
  assert.ok(Math.abs(shape(ring, (u, v) => Math.max(Math.abs(u), Math.abs(v)) > 4 ? 0 : -3).at(.12, .12)) < .01, 'one open cell');
  assert.equal(shape([plate(-4, 4, -4, 4), [.02, .22, .02, .22, 0, .55]]).at(.12, .12), null, 'a post to the knee');
});
test('a steep drawn flight is climbed when the building says how high its steps are', () => {
  const steep = Array.from({ length: 5 }, (_, k) => [-1.6, 1.6, -4 - .32 * (5 - k), -4 - .32 * (4 - k), -1, .5 * (k + 1)]), part = boxes([-4, 4, -4, 4, -1, 2.55], ...steep);
  assert.equal(shapeOf({ parts: [part], ground: () => 0 }).at(0, -3), null); const s = shapeOf({ parts: [part], ground: () => 0, step: .52 }); assert.ok(Math.abs(s.at(0, -3) - 2.55) < .01); assert.equal(s.step, .52);
});
test('a tree\u2019s crown at head height and a shrub stop nobody, the same block in stone does', () => {
  const crown = green => { const p = boxes([-1, 1, -1, 1, .3, 2]); p.colour = i => green ? [.09, .17, .06] : [.5, .45, .4]; return p; };
  assert.equal(shapeOf({ parts: [crown(true)], ground: () => 0 }).at(0, 0), undefined); assert.equal(shapeOf({ parts: [crown(false)], ground: () => 0 }).at(0, 0), null);
});
test('a shape that was read keeps its result, not the grids it was read with', () => {
  setFlagsFromString('--expose_gc'); const gc = runInNewContext('gc'), used = () => { gc(); gc(); const m = process.memoryUsage(); return (m.heapUsed + m.arrayBuffers) / 1e6; }, before = used(), kept = Array.from({ length: 10 }, () => shape([[-15, 15, -10, 10, -1, 8]]));
  const each = (used() - before) / kept.length; assert.ok(each < .6, each.toFixed(2) + ' MB for one house');
});
