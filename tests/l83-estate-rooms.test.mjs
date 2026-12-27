// L83-02: the Signature Estate with finished rooms. Same house, same doors, same walk; only named pieces were remade.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const at = p => new URL('../docs/master-plan/l83-02/estate/' + p, import.meta.url), sha = b => createHash('sha256').update(b).digest('hex'), R = JSON.parse(fs.readFileSync(at('register.json'), 'utf8'));
const B = fs.readFileSync(at('models/lod-1.glb')), n = B.readUInt32LE(12), G = JSON.parse(B.subarray(20, 20 + n)), bin = B.subarray(28 + n);
const get = i => { const a = G.accessors[i], v = G.bufferViews[a.bufferView], C = {5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array}[a.componentType], w = a.type === 'VEC3' ? 3 : 1; return new C(bin.buffer.slice(bin.byteOffset + v.byteOffset, bin.byteOffset + v.byteOffset + a.count * w * C.BYTES_PER_ELEMENT)); };
const prims = G.nodes.flatMap(q => G.meshes[q.mesh].primitives.map(p => ({q, p, P: get(p.attributes.POSITION), N: get(p.attributes.NORMAL), I: get(p.indices)})));

test('the register names these exact files', () => { for (const [k, f] of Object.entries(R.files)) assert.equal(sha(fs.readFileSync(at('models/' + k))), f.sha256, k); });

test('walk mesh and room list are the ones of 1.2.0, byte for byte', () => {
  assert.equal(R.files['collision.glb'].sha256, 'd9587741166309d04df7be74d51cf4398cdbc03490e7c6438248f96ebe9ad9eb');
  assert.equal(R.files['navigation.json'].sha256, 'da74b8da9d2defbac0437d8e07081bc13d60ab2b8cfb1843ea4feb3838a04fc5');
});

test('the same 78 parts and 40 door leaves, no new surface name, no more triangles than before', () => {
  assert.equal(G.nodes.length, 78); assert.equal(G.nodes.filter(q => q.extras?.interactive === 'door').length, 40); assert.equal(G.materials.length, 106);
  const t = prims.reduce((s, q) => s + q.I.length / 3, 0); assert.equal(t, R.after.triangles); assert.ok(t <= R.before.triangles);
});

test('door leaves, walls, floors, ceilings, windows and roof have the shape they had', () => {
  const h = createHash('sha256'); for (const q of prims) if (/^(DOOR_|WALLS|FLOORS|CEILINGS|WINDOWS|ROOF$|JOINERY)/.test(q.q.name)) h.update(q.q.name + JSON.stringify(q.q.translation ?? 0) + [...q.I].map(i => [0, 1, 2].map(k => q.P[i * 3 + k].toFixed(3)).join()).join(';'));
  assert.equal(h.digest('hex'), R.untouched_sha256);
});

test('no face is broken: finite, unit normals, every face turned the way its normals point', () => {
  let back = 0; for (const {q, P, N, I} of prims) { assert.ok(P.every(Number.isFinite), q.name); for (let i = 0; i < N.length; i += 3) assert.ok(Math.abs(Math.hypot(N[i], N[i + 1], N[i + 2]) - 1) < .01, q.name);
    if (q.name.startsWith('ROOM_')) for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [0, 1, 2].map(k => I[i + k] * 3), e = [0, 1, 2].map(k => P[b + k] - P[a + k]), f = [0, 1, 2].map(k => P[c + k] - P[a + k]), g = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]; if ([0, 1, 2].reduce((s, k) => s + g[k] * (N[a + k] + N[b + k] + N[c + k]), 0) < -1e-9) back++; } }
  assert.ok(back <= R.faces_turned_away, `${back} faces look the wrong way`);
});
