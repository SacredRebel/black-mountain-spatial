// The seal of a private welcome, and nothing else, so that the gift can stand before the map is there (welcome-gift.mjs). welcome.mjs says what is in the file.
const LINK = /^([a-z0-9]{16})\.([A-Za-z0-9_-]{43})$/;
const b64 = b => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), un64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));

/** {id, key} from a link's hash, or null. */
export function linkFrom(hash){ const m = typeof hash === 'string' && hash.startsWith('#welcome=') && LINK.exec(hash.slice(9)); return m ? {id: m[1], key: m[2]} : null; }
/** One sealed file: 12 bytes nonce, then AES-GCM over [length of meta][meta as JSON][model]. The id is bound in, so files cannot be swapped. */
export async function seal(id, meta, model, key = crypto.getRandomValues(new Uint8Array(32))){
  const m = new TextEncoder().encode(JSON.stringify(meta)), plain = new Uint8Array(4 + m.length + model.length); new DataView(plain.buffer).setUint32(0, m.length); plain.set(m, 4); plain.set(model, 4 + m.length);
  const iv = crypto.getRandomValues(new Uint8Array(12)), k = await crypto.subtle.importKey('raw', key, 'AES-GCM', false, ['encrypt']), sealed = new Uint8Array(await crypto.subtle.encrypt({name: 'AES-GCM', iv, additionalData: new TextEncoder().encode(id)}, k, plain));
  const file = new Uint8Array(12 + sealed.length); file.set(iv); file.set(sealed, 12); return {file, key: b64(key)};
}
/** {meta, model} or a rejection: a wrong key and a changed file look the same. */
export async function unseal(id, file, key){
  const k = await crypto.subtle.importKey('raw', un64(key), 'AES-GCM', false, ['decrypt']), plain = new Uint8Array(await crypto.subtle.decrypt({name: 'AES-GCM', iv: file.slice(0, 12), additionalData: new TextEncoder().encode(id)}, k, file.slice(12)));
  const n = new DataView(plain.buffer).getUint32(0); return {meta: JSON.parse(new TextDecoder().decode(plain.subarray(4, 4 + n))), model: plain.slice(4 + n)};
}
