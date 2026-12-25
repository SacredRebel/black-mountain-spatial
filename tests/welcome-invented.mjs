// An invented visitor for the checks of the private welcome; the real sealed file is never opened.
import { readFileSync } from 'node:fs';
/** The linen look with the parts and the clip names the welcome expects. */
export function invented(avatars) { const b = readFileSync(`${avatars}/lemurian-linen-masculine.glb`), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), hand = j.nodes.find(x => x.name === 'RightHand');
  for (const name of ['Toy', 'Tee', 'Coat', 'Shoes1', 'Shoes2']) { j.nodes.push({ name }); (name === 'Toy' ? hand.children ||= [] : j.scenes[0].nodes).push(j.nodes.length - 1); }
  const names = { Idle: 'idle', Wave: 'sky', Listen: 'bow', Gesture: 'main', Speak: 'lean' }; for (const a of j.animations) { a.name = names[a.name] || a.name; a.channels = a.channels.filter(c => c.target.path !== 'weights'); }   // the welcome moves bones only
  let t = Buffer.from(JSON.stringify(j)); t = Buffer.concat([t, Buffer.alloc((4 - t.length % 4) % 4, 32)]); const head = Buffer.from(b.subarray(0, 20)); head.writeUInt32LE(20 + t.length + b.length - 20 - n, 8); head.writeUInt32LE(t.length, 12); return Buffer.concat([head, t, b.subarray(20 + n)]); }
