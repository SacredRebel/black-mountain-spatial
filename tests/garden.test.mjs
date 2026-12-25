import test from 'node:test'; import assert from 'node:assert/strict';
import { layDown } from '../twin/garden.mjs';
// a box as loose triangles, as the models have them
const box = (x, z, w, d, y0, y1) => { const X = [x-w/2, x+w/2], Z = [z-d/2, z+d/2], Y = [y0, y1], c = i => [X[i&1], Y[i>>1&1], Z[i>>2&1]]; return [[0,1,2],[1,3,2],[4,6,5],[5,6,7],[0,4,1],[1,4,5],[2,3,6],[3,7,6],[0,2,4],[2,6,4],[1,5,3],[3,5,7]].flatMap(t => t.flatMap(c)); };
const part = (kind, ...boxes) => ({ kind, pos: Float32Array.from(boxes.flat()) }), at = (moves, k, n) => moves[k].slice(n*72*3/2, n*72*3/2+3), base = { w: 10, d: 6 }, low = () => -1.5;
const go = (parts, land = low, way = null) => layDown(parts, base, land, way).map(m => m && [...m]);
const first = (m, n) => m.slice(n*108, n*108+3).map(v => +v.toFixed(3));
test('a shrub in the air comes down to the land, one on the base or on a terrace stays', () => { const [s, t] = go([part('shrub', box(0, 8, 1, 1, 0, .8), box(3, 2, 1, 1, 0, .8), box(-9, 0, 1, 1, 0, .8)), part('stone', box(-9, 0, 5, 5, -.2, 0))]); assert.deepEqual([0, 1, 2].map(n => first(s, n)), [[0, -1.5, 0], [0, 0, 0], [0, 0, 0]]); assert.equal(t, null); });
test('a tree comes down whole, a post of a pergola does not', () => { const [w, c] = go([part('wood', box(9, 9, .4, .4, 0, 3), box(-9, 9, .2, .2, 0, 2.6)), part('crown', box(9.3, 9, 3, 3, 2.5, 5))]); assert.deepEqual([first(w, 0), first(w, 1), first(c, 0)], [[0, -1.5, 0], [0, 0, 0], [0, -1.5, 0]]); });
test('a narrow path lies on the slope, corner by corner', () => { const [p] = go([part('stone', box(0, 7, 2, 6, 0, .1))], (x, z) => -z/10), y = new Set(p.filter((_, i) => i%3 === 1).map(v => v.toFixed(2))); assert.deepEqual([...y].sort(), ['-0.40', '-1.00']); });
test('a shrub makes room for the steps', () => { const [s] = go([part('shrub', box(.2, 8, 1, 1, 0, .8))], low, { at: 0, half: 1.6 }); const [dx, dy] = first(s, 0); assert.ok(.2+dx-.5 >= 1.6 && dy === -1.5); });
test('nothing to do is nothing changed', () => assert.deepEqual(go([part('shrub', box(0, 0, 1, 1, 0, 1))]), [null]));
test('a shrub on the edge of the terrace makes room too and stays up there; one deeper in stays', () => { const [s] = go([part('shrub', box(.2, 2.8, 1, 1, 0, .8), box(.2, 0, 1, 1, 0, .8))], low, { at: 0, half: 1.6 }); const [dx, dy] = first(s, 0); assert.ok(.2+dx-.5 >= 1.6 && dy === 0); assert.deepEqual(first(s, 1), [0, 0, 0]); });
test('leaves that start at the ground are a shrub, whatever they are made of', () => { const [c] = go([part('crown', box(9, 9, 1, 1, 0, .8))]); assert.deepEqual(first(c, 0), [0, -1.5, 0]); });
