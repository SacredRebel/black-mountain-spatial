import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, next) { return s.startsWith('three') ? { url: 'data:text/javascript,export class GLTFLoader {}', shortCircuit: true } : next(s, c); }`));
const { low, measure, mix } = await import('../twin/walk-clips.mjs');

test('one gait alone at a stroll, a run and a sprint, and always a whole body', () => {
  assert.equal(mix(0).idle, 1); assert.equal(mix(1.6).walk, 1); assert.equal(mix(3.6).jog, 1); assert.equal(mix(5.95).run, 1);
  for (let v = 0; v < 8; v += .1) { const m = mix(v); assert.ok(Math.abs(m.idle + m.walk + m.jog + m.run - 1) < 1e-9, `${v} m/s`); }
});

test('a clip is turned by the way its planted toe travels: equal ground, equal toe travel, though the captured walker sped up and slowed down', () => {
  // two steps a second apart; each toe is planted for half the clip and is carried back unevenly
  const n = 61, carried = u => u + .06 * Math.sin(u * 4 * Math.PI), toe = o => Array.from({ length: n }, (_, i) => { const u = (i / (n - 1) + o) % 1, s = carried(u); return s < .5 ? [.35 - 1.4 * s, 0] : [-.35 + 1.4 * (s - .5), .1 * Math.sin((s - .5) * 2 * Math.PI) + .03]; });
  const left = toe(0), m = measure([left, toe(.5)], 1 / (n - 1));
  assert.ok(Math.abs(m.stride - 1.4) < .05, `two steps are 1.4 m, not ${m.stride.toFixed(2)}`); assert.ok(m.start < .03 || m.start > .97);
  const at = d => { const f = m.time(d / m.stride) * (n - 1), i = Math.min(n - 2, f | 0); return left[i][0] + (left[i + 1][0] - left[i][0]) * (f - i); };
  for (let d = .05; d < .6; d += .05) assert.ok(Math.abs(at(.05) - at(d) - (d - .05)) < .012, `after ${d.toFixed(2)} m the toe has slipped ${((at(.05) - at(d) - d + .05) * 100).toFixed(1)} cm`);
});

test('the hips get back the sway the capture lost, so a planted toe does not drift sideways, and the loop closes', () => {
  const n = 41, side = i => .02 * Math.sin(i / (n - 1) * 2 * Math.PI);   // both toes drift with the missing sway
  const toe = o => Array.from({ length: n }, (_, i) => { const u = (i / (n - 1) + o) % 1; return u < .5 ? [.35 - 1.4 * u, 0, -side(i)] : [-.35 + 1.4 * (u - .5), .1 * Math.sin((u - .5) * 2 * Math.PI) + .03, -side(i)]; });
  const m = measure([toe(0), toe(.5)], 1 / (n - 1)), off = m.sway.map((s, i) => s - side(i)); assert.ok(Math.max(...off) - Math.min(...off) < .004); assert.ok(Math.abs(m.sway[0] - m.sway.at(-1)) < 1e-9);
});

test('crouched, only the two low clips play, and they add up to one body', () => {
  for (const v of [0, .1, .2, .4, .8]) { const w = low(v), sum = Object.values(w).reduce((a, b) => a + b, 0); assert.ok(Math.abs(sum - 1) < 1e-9); assert.equal(w.idle + w.walk + w.jog + w.run, 0); }
  assert.equal(low(0).crouchIdle, 1); assert.equal(low(.8).crouchWalk, 1);
});
