// The movements of the menu's Character part (Wave, Heart greeting, Meditation, Dance). The clips are Lemuria Worlds' own: they
// travel inside its linen looks and fit every body on the same bones, so a body without clips borrows them from there.
// Read directly, not through three's mixer: the walk writes the same bones between two movements, and the melt must see that.
import { worldsFile } from './worlds-transition.mjs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const FROM = worldsFile('https://lemuria-worlds.vercel.app/assets/avatars/'), MELT = .45, ONCE = new Set(['Wave', 'HeartGreeting']);
const smooth = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const files = new Map();
const read = file => { if (!files.has(file)) files.set(file, new GLTFLoader().loadAsync(`${FROM}${file}.glb`).catch(e => { files.delete(file); throw e; })); return files.get(file); };

/** Plays one movement on a person from rigPerson. `file`: the linen look its clips come in. */
export async function createMoves(THREE, person, file) {
  const { scene, animations } = await read(file), bones = [];
  person.traverse(o => { if (o.isBone) bones.push(o); });
  const byName = new Map(bones.map(b => [b.name, b])), hips = byName.get('Hips'), theirs = scene.getObjectByName('Hips');
  if (!hips || !animations.length) throw Error('no movements for this body');
  const leg = r => r.getObjectByName('LeftLeg')?.position.length() || 1, k = leg(person) / leg(scene), rest = theirs.position.clone();   // the hips move from where this body's hips are, by its own size
  const clips = Object.fromEntries(animations.map(c => [c.name, { length: c.duration, tracks: c.tracks.flatMap(t => {
    const dot = t.name.lastIndexOf('.'), bone = byName.get(t.name.slice(0, dot)), what = t.name.slice(dot + 1);
    if (!bone || what !== 'quaternion' && !(what === 'position' && bone === hips)) return [];   // bone lengths stay this body's own
    return [{ to: bone[what], at: t.createInterpolant(), shift: what === 'position' }]; }) }]));
  const from = bones.map(b => b.quaternion.clone()), home = (person.userData.rest?.find(r => r.bone === hips) ?? hips).position.clone(), base = home.toArray(), rested = rest.toArray(), hipFrom = home.clone(), q = new THREE.Quaternion(), v = new THREE.Vector3(), out = [];
  let playing = null, time = 0, melt = 1;
  const hold = () => { bones.forEach((b, i) => from[i].copy(b.quaternion)); hipFrom.copy(hips.position); melt = 0; };
  const api = { names: Object.keys(clips), get playing() { return playing; }, get busy() { return !!playing || melt < 1; },
    play(name) { if (!clips[name]) return false; hold(); playing = name; time = 0; return true; },
    stop() { if (!playing) return; hold(); playing = null; },
    /** After the walk's own pose of this frame; without a movement it only melts back into that pose. */
    step(dt) {
      if (!api.busy) return false; dt = Math.min(dt, .1);
      if (playing) { const c = clips[playing]; time += dt; if (time >= c.length) { if (ONCE.has(playing)) { time = c.length; } else time %= c.length; }
        for (const t of c.tracks) { const a = t.at.evaluate(time); if (t.shift) { for (let i = 0; i < 3; i++) out[i] = base[i] + (a[i] - rested[i]) * k; t.to.fromArray(out); } else t.to.fromArray(a); }
        if (ONCE.has(playing) && time >= c.length) { hold(); playing = null; } }
      if (melt < 1) { melt = Math.min(1, melt + dt / MELT); const s = smooth(melt); bones.forEach((b, i) => { q.copy(b.quaternion); b.quaternion.copy(from[i]).slerp(q, s); }); v.copy(hips.position); hips.position.copy(hipFrom).lerp(v, s); }
      return true;
    } };
  return api;
}
