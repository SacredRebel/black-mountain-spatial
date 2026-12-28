// One move on disk: how far every bone has turned away from its rest pose, seen from the body, and where the hips and the
// body itself go. That says nothing about anyone's size, so one file moves every person (see body.mjs). `pack` is used at
// build time, `unpack` in the game.
//   'LMV2' | u32 head length | head as JSON, padded to 4 | int16 numbers
// A turn is kept as its three smaller parts in 15 bits each; which one is left out stands in the last bit of the first two.
// head: n frames, fps, loop, still (bones that keep one turn), hip/root scale, contacts [[from,to] of the left, of the right], pace, name
import { BONES, COUNT } from './bones.mjs';

const Q = 32767, H = 16383 * Math.SQRT2;
const small = (out, q, i) => { let big = 0; for (let k = 1; k < 4; k++) if (Math.abs(q[i + k]) > Math.abs(q[i + big])) big = k; const sign = (q[i + big] < 0 ? -1 : 1) / (Math.hypot(q[i], q[i + 1], q[i + 2], q[i + 3]) || 1); let n = 0; for (let k = 0; k < 4; k++) if (k !== big) out.push(Math.max(-16383, Math.min(16383, Math.round(q[i + k] * sign * H))) * 2 + (n++ < 2 ? big >> n - 1 & 1 : 0)); };
export function pack({ name, fps, n, loop, turns, hips, root, contacts, pace, note }) {
  const still = [], moving = [];
  for (let b = 0; b < COUNT; b++) { let far = 0; for (let f = 1; f < n; f++) { let d = 0; for (let k = 0; k < 4; k++) d += turns[(f * COUNT + b) * 4 + k] * turns[b * 4 + k]; far = Math.max(far, 1 - Math.abs(d)); } (far < 2e-6 ? still : moving).push(b); }
  const hs = Math.max(1e-4, ...Array.from(hips, Math.abs)), rs = Math.max(1e-4, ...Array.from(root, Math.abs)), out = [];
  for (const b of still) small(out, turns, b * 4);
  for (let f = 0; f < n; f++) { for (const b of moving) small(out, turns, (f * COUNT + b) * 4); for (let k = 0; k < 3; k++) out.push(hips[f * 3 + k] / hs * Q); for (let k = 0; k < 4; k++) out.push(root[f * 4 + k] / rs * Q); }
  const json = JSON.stringify({ name, fps, n, loop: !!loop, still, hs, rs, contacts, ...(pace && { pace }), ...(note && { note }) }), head = new TextEncoder().encode(json.padEnd(Math.ceil(json.length / 4) * 4));
  const bytes = new Uint8Array(8 + head.length + out.length * 2), view = new DataView(bytes.buffer); bytes.set([76, 77, 86, 50]); view.setUint32(4, head.length, true); bytes.set(head, 8);
  out.forEach((v, i) => view.setInt16(8 + head.length + i * 2, Math.round(v), true)); return bytes;
}
export function unpack(buffer, offset = 0) {
  const view = new DataView(buffer, offset); if (view.getUint32(0, true) !== 0x32564d4c) throw Error('not a move');
  const long = view.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, offset + 8, long))), { n, still, hs, rs } = head;
  const data = new Int16Array(buffer.slice(offset + 8 + long, offset + 8 + long + 2 * (still.length * 3 + n * ((COUNT - still.length) * 3 + 7)))), turns = new Float32Array(n * COUNT * 4), hips = new Float32Array(n * 3), root = new Float32Array(n * 4);
  const rest = new Set(still), moving = BONES.map((_, i) => i).filter(i => !rest.has(i)); let at = 0;
  const put = (o, v) => { const big = data[v] & 1 | (data[v + 1] & 1) << 1; let left = 1; for (let k = 0, n = 0; k < 4; k++) if (k !== big) { const x = (data[v + n++] >> 1) / H; turns[o + k] = x; left -= x * x; } turns[o + big] = Math.sqrt(Math.max(0, left)); };
  for (const b of still) { for (let f = 0; f < n; f++) put((f * COUNT + b) * 4, at); at += 3; }
  for (let f = 0; f < n; f++) { for (const b of moving) { put((f * COUNT + b) * 4, at); at += 3; } for (let k = 0; k < 3; k++) hips[f * 3 + k] = data[at++] / Q * hs; for (let k = 0; k < 4; k++) root[f * 4 + k] = data[at++] / Q * rs; }
  return { ...head, seconds: (n - 1) / head.fps, turns, hips, root };
}
