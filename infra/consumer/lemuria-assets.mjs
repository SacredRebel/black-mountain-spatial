// Lemuria asset consumer for browsers and Node >= 20 (V44-C). No dependencies.
//
// Applications load a promoted release (written by `infra/lemuria asset promote`) through this
// module instead of fetching GLBs directly. It never parses bytes it has not verified:
//
//   import { loadAsset } from './lemuria-assets.mjs';
//   const { buffer, file, device } = await loadAsset(releaseUrl);   // release.json URL
//   new GLTFLoader().parse(buffer, '', gltf => scene.add(gltf.scene));
//
// * device: 'xr' when an immersive-vr session is supported, 'mobile' for coarse pointers or
//   small screens, otherwise 'desktop'; the release names the exact file per device (chosen by
//   the gate against infra/contracts/device-profiles.json). An app may force one.
// * every file is checked for exact byte length and SHA-256 (WebCrypto) before it is returned;
//   a mismatch throws AssetRejected and nothing is cached.
// * verified bytes are cached by SHA-256 (Cache API when present): the key is immutable, so a
//   cached entry never needs revalidation. A cached entry is re-hashed on read.
// * transient failures (network error, 5xx, 429) retry with backoff; 401/403/404 do not.
// * credentials are never put in URLs. Pass `fetchInit` (e.g. credentials: 'include') when the
//   app's own authenticated origin serves the files.

export class AssetRejected extends Error {
  constructor(msg, detail = {}) { super(msg); this.name = 'AssetRejected'; this.detail = detail; }
}

const RELEASE_SCHEMA = 'lemuria-asset-release/1';
const HEX = /^[0-9a-f]{64}$/;

export async function sha256Hex(buf) {
  const d = await globalThis.crypto.subtle.digest('SHA-256', buf);
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join('');
}

export async function detectDevice(env = globalThis) {
  try {
    if (env.navigator?.xr?.isSessionSupported && await env.navigator.xr.isSessionSupported('immersive-vr')) return 'xr';
  } catch { /* not supported */ }
  const coarse = env.matchMedia?.('(pointer: coarse)')?.matches;
  const small = (env.screen?.width ?? 1920) < 900;
  return coarse || small ? 'mobile' : 'desktop';
}

async function fetchRetry(url, init, { attempts = 4, backoffMs = 300, fetchImpl = globalThis.fetch } = {}) {
  let last;
  for (let i = 0; i < attempts; i++) {
    try {
      const r = await fetchImpl(url, init);
      if ([401, 403, 404].includes(r.status)) throw new AssetRejected(`storage refused (${r.status})`, { url, status: r.status, final: true });
      if (r.status === 429 || r.status >= 500) throw new Error(`HTTP ${r.status}`);
      if (!r.ok) throw new AssetRejected(`HTTP ${r.status}`, { url, status: r.status, final: true });
      return r;
    } catch (e) {
      if (e instanceof AssetRejected && e.detail.final) throw e;
      last = e;
      await new Promise(res => setTimeout(res, backoffMs * 2 ** i));
    }
  }
  throw new AssetRejected(`gave up after ${attempts} attempts: ${last?.message}`, { url });
}

export function validateRelease(rel) {
  const errs = [];
  if (rel?.schema !== RELEASE_SCHEMA) errs.push(`schema must be ${RELEASE_SCHEMA}`);
  if (!HEX.test(rel?.content_digest ?? '')) errs.push('content_digest missing');
  if (rel?.gate !== 'passed') errs.push('release was not produced by a passed gate');
  for (const [dev, f] of Object.entries(rel?.selections ?? {})) {
    if (!f || !HEX.test(f.sha256 ?? '') || !(f.bytes > 0) || !f.path || f.path.includes('..') || f.path.startsWith('/') || f.path.includes('://'))
      errs.push(`selections.${dev}: need relative path, sha256 and bytes`);
  }
  if (!Object.keys(rel?.selections ?? {}).length) errs.push('no device selections');
  if (errs.length) throw new AssetRejected('release rejected: ' + errs.join('; '), { errors: errs });
  return rel;
}

async function cacheGet(sha) {
  if (!globalThis.caches) return null;
  const c = await caches.open('lemuria-assets-v1');
  const r = await c.match(`/sha256/${sha}`);
  if (!r) return null;
  const buf = await r.arrayBuffer();
  if (await sha256Hex(buf) === sha) return buf;
  await c.delete(`/sha256/${sha}`);
  return null;
}

async function cachePut(sha, buf) {
  if (!globalThis.caches) return;
  const c = await caches.open('lemuria-assets-v1');
  await c.put(`/sha256/${sha}`, new Response(buf.slice(0)));
}

export async function loadFile(baseUrl, file, opts = {}) {
  const cached = await cacheGet(file.sha256);
  if (cached) return { buffer: cached, cached: true };
  const r = await fetchRetry(new URL(file.path, baseUrl).href, opts.fetchInit, opts);
  const buf = await r.arrayBuffer();
  if (buf.byteLength !== file.bytes) throw new AssetRejected(`${file.path}: ${buf.byteLength} bytes, release says ${file.bytes}`, { file });
  const got = await sha256Hex(buf);
  if (got !== file.sha256) throw new AssetRejected(`${file.path}: sha256 mismatch`, { file, got });
  await cachePut(file.sha256, buf);
  return { buffer: buf, cached: false };
}

export async function loadAsset(releaseUrl, opts = {}) {
  releaseUrl = new URL(releaseUrl, globalThis.location?.href).href;  // relative URLs resolve against the page
  const r = await fetchRetry(releaseUrl, opts.fetchInit, opts);
  const rel = validateRelease(await r.json());
  const device = opts.device ?? await detectDevice(opts.env);
  const file = rel.selections[device];
  if (!file) throw new AssetRejected(`release has no variant for device ${device}`, { device });
  const base = new URL(rel.files_base ?? './files/', releaseUrl).href;
  const { buffer, cached } = await loadFile(base, file, opts);
  return { buffer, file, device, cached, release: rel };
}
