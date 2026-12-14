// node --test infra/tests/consumer.test.mjs : browser consumer module (lemuria-assets.mjs)
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadAsset, validateRelease, detectDevice, sha256Hex, AssetRejected } from '../consumer/lemuria-assets.mjs';

const bytes = new TextEncoder().encode('glTF-fixture-bytes');
const sha = await sha256Hex(bytes);
const release = { schema: 'lemuria-asset-release/1', content_digest: 'a'.repeat(64), gate: 'passed', files_base: './files/',
  selections: { desktop: { path: 'a.glb', sha256: sha, bytes: bytes.length }, mobile: { path: 'a.glb', sha256: sha, bytes: bytes.length } } };

function fakeFetch(map, log = []) {
  return async (url) => {
    log.push(url);
    const v = map[url];
    if (typeof v === 'function') return v();
    if (v === undefined) return new Response('', { status: 404 });
    return new Response(typeof v === 'string' ? v : v, { status: 200 });
  };
}
const R = 'https://assets.test/rel/release.json', F = 'https://assets.test/rel/files/a.glb';

test('verified load returns bytes for the device', async () => {
  const r = await loadAsset(R, { device: 'mobile', fetchImpl: fakeFetch({ [R]: JSON.stringify(release), [F]: bytes }) });
  assert.equal(r.device, 'mobile'); assert.equal(r.buffer.byteLength, bytes.length);
});

test('sha256 mismatch is rejected', async () => {
  const bad = bytes.slice(); bad[0] ^= 1;
  await assert.rejects(loadAsset(R, { device: 'desktop', fetchImpl: fakeFetch({ [R]: JSON.stringify(release), [F]: bad }) }), /sha256 mismatch/);
});

test('size mismatch is rejected', async () => {
  await assert.rejects(loadAsset(R, { device: 'desktop', fetchImpl: fakeFetch({ [R]: JSON.stringify(release), [F]: bytes.slice(1) }) }), /bytes, release says/);
});

test('no variant for device is rejected', async () => {
  await assert.rejects(loadAsset(R, { device: 'xr', fetchImpl: fakeFetch({ [R]: JSON.stringify(release) }) }), /no variant for device xr/);
});

test('release not from a passed gate is rejected', () => {
  assert.throws(() => validateRelease({ ...release, gate: 'rejected' }), AssetRejected);
  assert.throws(() => validateRelease({ ...release, selections: { desktop: { ...release.selections.desktop, path: '../x.glb' } } }), /relative path/);
  assert.throws(() => validateRelease({ ...release, selections: {} }), /no device selections/);
});

test('404 is final, 503 retried', async () => {
  const log = [];
  await assert.rejects(loadAsset(R, { device: 'desktop', backoffMs: 1, fetchImpl: fakeFetch({ [R]: JSON.stringify(release) }, log) }), /refused \(404\)/);
  assert.equal(log.filter(u => u === F).length, 1);
  let n = 0;
  const flaky = () => (++n < 3 ? new Response('', { status: 503 }) : new Response(bytes, { status: 200 }));
  const r = await loadAsset(R, { device: 'desktop', backoffMs: 1, fetchImpl: fakeFetch({ [R]: JSON.stringify(release), [F]: flaky }) });
  assert.equal(n, 3); assert.equal(r.buffer.byteLength, bytes.length);
});

test('device detection', async () => {
  assert.equal(await detectDevice({ navigator: { xr: { isSessionSupported: async () => true } } }), 'xr');
  assert.equal(await detectDevice({ matchMedia: () => ({ matches: true }), screen: { width: 1920 } }), 'mobile');
  assert.equal(await detectDevice({ matchMedia: () => ({ matches: false }), screen: { width: 390 } }), 'mobile');
  assert.equal(await detectDevice({ matchMedia: () => ({ matches: false }), screen: { width: 1920 } }), 'desktop');
});
