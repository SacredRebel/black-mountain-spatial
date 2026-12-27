// L83-02: the carved Temple of Resonance and its district. The same walls to walk into, instruments where they were, daylight through the glass.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {LIST} from '../docs/master-plan/l72-06/source/make.mjs';
import {write} from '../docs/master-plan/l72-06/source/glb.mjs';
import {temple} from '../docs/master-plan/l72-06/source/temple-craft.mjs';
import {grand} from '../docs/master-plan/l72-06/source/buildings.mjs';
const at = p => fileURLToPath(new URL('../docs/master-plan/l72-06/' + p, import.meta.url)), read = p => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const M = read('models-l72.json').models, W = read('walk-l72.json').models, T = temple(false);
const corners = (g, i) => [0, 1, 2].map(j => { const q = g.i[i + j] * 3; return [g.p[q], g.p[q + 1], g.p[q + 2]]; });

test('the published files are what the source makes, near and far', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'l83-'));
  for (const [s, f] of LIST) for (const [far, k] of [[false, M[s].lod0], [true, M[s].lod1]]) assert.equal(write(path.join(dir, 'a.glb'), f(far).k, at('source/textures'), s).sha256, k.sha256, s + (far ? ' far' : ''));
  fs.rmSync(dir, {recursive: true});
});

test('the walls to walk into are the published ones, in all twelve', () => {
  for (const [s, f] of LIST){ const got = f(false).k.solid.map(b => [b.x, b.z, b.w, b.d, b.yaw, b.min, b.max]); assert.equal(got.length, W[s].length, s);
    got.forEach((b, i) => b.forEach((v, e) => assert.ok(Math.abs(v - W[s][i][e]) < .0011, `${s} wall ${i}`))); }
});

test('no face is broken: finite, whole, unit normals, texture coordinates wherever there is a picture', () => {
  for (const [s, f] of LIST) for (const [m, g] of f(false).k.m){ const n = g.p.length / 3; assert.equal(g.n.length, n * 3); assert.equal(g.u.length, n * 2);
    assert.ok(g.p.every(Number.isFinite) && g.n.every(Number.isFinite) && g.u.every(Number.isFinite), `${s} ${m}`); assert.ok(g.i.every(i => i < n)); for (let i = 0; i < g.i.length; i++){ const q = g.i[i] * 3, l = Math.hypot(g.n[q], g.n[q + 1], g.n[q + 2]); if (!(l > .9 && l < 1.1)) assert.fail(`${s} ${m} normal ${l}`); } }
});

test('gong and bowls stand where they stood, and are the same shapes', () => {
  const near = (k, m) => { const g = k.m.get(m), o = []; for (let i = 0; i < g.p.length; i += 3) if (Math.hypot(g.p[i] - 4, g.p[i + 2] + 4) < 2.6 && g.p[i + 1] > .1 && g.p[i + 1] < 3.2) o.push([g.p[i], g.p[i + 1], g.p[i + 2]].map(v => v.toFixed(3)).join()); return o.sort(); };
  const a = near(T.k, 'bronze'), b = near(grand(false).k, 'bronze'); assert.ok(b.length > 500); assert.deepEqual(a, b);
});

test('all 28 windows are open: a level ray from the hall meets only glass and bronze until it is outside', () => {
  const opaque = [...T.k.m].filter(([m]) => m !== 'glass' && m !== 'bronze'); let n = 0;
  for (let w = 0; w < 32; w++){ if (w % 8 === 0) continue; n++; const a = 2 * Math.PI * w / 32, s = Math.sin(a), c = Math.cos(a), o = [13 * s, 7, 13 * c], d = [s, 0, c];
    for (const [m, g] of opaque) for (let i = 0; i < g.i.length; i += 3){ const [A, B, C] = corners(g, i); if (Math.max(A[1], B[1], C[1]) < 7 || Math.min(A[1], B[1], C[1]) > 7) continue;
      const e = B.map((v, k) => v - A[k]), f = C.map((v, k) => v - A[k]), p = [-d[2] * f[1], d[2] * f[0] - d[0] * f[2], d[0] * f[1]], D = e[0] * p[0] + e[1] * p[1] + e[2] * p[2]; if (Math.abs(D) < 1e-12) continue;
      const t = o.map((v, k) => v - A[k]), u = (t[0] * p[0] + t[1] * p[1] + t[2] * p[2]) / D; if (u < 0 || u > 1) continue; const q = [t[1] * e[2] - t[2] * e[1], t[2] * e[0] - t[0] * e[2], t[0] * e[1] - t[1] * e[0]], v = (d[0] * q[0] + d[2] * q[2]) / D; if (v < 0 || u + v > 1) continue;
      const r = (f[0] * q[0] + f[1] * q[1] + f[2] * q[2]) / D; assert.ok(r <= 0 || r > 2.2, `window ${w} is closed by ${m} at ${r.toFixed(2)} m`); } }
  assert.equal(n, 28);
});
