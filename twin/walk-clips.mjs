// The walking body's real motion: Lemuria Worlds' motion kit (idle, walk, jog, sprint, jump, land, crouch), captured from people on this very skeleton.
// Each clip is turned once onto the body that is worn, and its own pace is measured there. Then the ground the body really covers turns the
// clips, so a planted foot stays where it is. Until they have arrived, and whenever they cannot, walk-motion's gait() moves the body.
import { worldsFile } from './worlds-transition.mjs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const FROM = worldsFile('https://lemuria-worlds.vercel.app/assets/motion/'), FPS = 30, TAU = Math.PI * 2, GAITS = ['walk', 'jog', 'run'], STEPS = [...GAITS, 'crouchWalk'];
const ease = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const files = new Map(), once = (key, f) => { if (!files.has(key)) files.set(key, f().catch(e => { files.delete(key); throw e; })); return files.get(key); };

/** Pure: how much of each clip at a ground speed (m/s). One clip alone at a stroll, a run and a sprint: two gaits at once always slide. */
export function mix(speed) {
  const go = ease((speed - .1) / .4), jog = ease((speed - 2.2) / .5), run = ease((speed - 4.6) / .7);
  return { idle: 1 - go, walk: go * (1 - jog), jog: go * jog * (1 - run), run: go * run };
}

/** Pure: the same with bent knees. */
export function low(speed) { const go = ease((speed - .05) / .3); return { idle: 0, walk: 0, jog: 0, run: 0, crouchIdle: 1 - go, crouchWalk: go }; }

/** Pure: a clip's own rhythm from the toes' path. toes: [left, right], each a list of [forward, height, side] in metres, `dt` seconds apart; the last is the first again.
 *  stride: the ground two steps cover. pace: that per second. time(share of the stride) gives the share of the clip: whoever was captured sped up and
 *  slowed down within each step, so a clip is turned by how far its planted toe is carried back, not by the clock. start: where the left toe is farthest forward.
 *  sway: how far to the side the hips belong at each sample: the capture took that out, and without it the planted toe drifts sideways instead. */
export function measure(toes, dt) {
  const n = toes[0].length, low = toes.map(t => Math.min(...t.map(p => p[1]))), steps = [], back = [], sway = [0];
  for (let i = 1; i < n; i++) { let d = 0, w = 0, x = 0; toes.forEach((t, s) => { const on = 1 - ease(((t[i][1] + t[i - 1][1]) / 2 - low[s] - .012) / .02), far = t[i - 1][0] - t[i][0]; if (on > 0 && far > 0) { d += far * on; x += ((t[i - 1][2] || 0) - (t[i][2] || 0)) * on; w += on; } });
    steps.push(w > .05 ? d / w : null); sway.push(sway.at(-1) + (w > .05 ? x / w : 0)); if (w > .5) back.push(d / w); }
  back.sort((a, b) => a - b); const usual = back[back.length >> 1] || 0, sum = [0];
  for (const d of steps) sum.push(sum.at(-1) + (d === null ? usual : Math.max(usual * .3, Math.min(usual * 2, d))));   // in the air: the usual pace
  const stride = sum.at(-1), time = u => { const d = (u - Math.floor(u)) * stride; let i = 1; while (i < n - 1 && sum[i] < d) i++; return (i - 1 + (d - sum[i - 1]) / (sum[i] - sum[i - 1] || 1)) / (n - 1); };
  const drift = sway.at(-1), even = sway.map((v, i) => v - drift * i / (n - 1)), middle = (Math.max(...even) + Math.min(...even)) / 2; let first = 0; toes[0].forEach((q, i) => { if (q[0] > toes[0][first][0]) first = i; });
  return { stride, pace: stride / dt / (n - 1), start: sum[first] / (stride || 1), time, sway: even.map(v => v - middle) };
}

/** rest: what rigPerson noted of the untouched body, bone by bone, parents first. Rejects when the kit or the skeleton does not fit. */
export async function createWalk(THREE, person, rest, sex) {
  const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), rests = await once('rest', () => fetch(FROM + 'rest.json', { credentials: 'omit', referrerPolicy: 'no-referrer' }).then(r => r.ok ? r.json() : Promise.reject(Error('motion kit'))));
  const by = Object.fromEntries(rest.map((r, i) => [r.bone.name, i])), hips = by.Hips, n = rest.length;
  const child = i => { const name = rest[i].bone.name, m = /^(Left|Right)?(.*)$/.exec(name), next = { Hips: 'Spine', Spine: 'Spine1', Spine1: 'Spine2', Spine2: 'Neck', Neck: 'Head', Shoulder: 'Arm', Arm: 'ForeArm', ForeArm: 'Hand', Hand: 'HandMiddle1', UpLeg: 'Leg', Leg: 'Foot', Foot: 'ToeBase' }[m[2]], f = /^(Hand\D+)([12])$/.exec(m[2]);
    return next ? (m[1] || '') + next : f ? m[1] + f[1] + (+f[2] + 1) : null; };

  /** One clip on this body: a turn for every bone and a place for the hips, 30 times a second. */
  async function read(name, own) {
    const gltf = await once(`${sex}-${name}`, () => new GLTFLoader().loadAsync(`${FROM}${sex}-${name}.glb`)), src = gltf.scene.clone(true), clip = gltf.animations[0], bones = {};
    src.traverse(o => { bones[o.name] = o; const r = own[o.name]; if (r) { o.position.fromArray(r.p); o.quaternion.fromArray(r.q); } }); src.updateMatrixWorld(true);
    const at = o => V().setFromMatrixPosition(o.matrixWorld), turn = o => o.getWorldQuaternion(Q()), used = rest.map(r => bones[r.bone.name]);
    for (const need of ['Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftFoot', 'LeftToeBase', 'RightToeBase']) if (!bones[need] || by[need] === undefined) throw Error('skeleton');
    const across = (a, b) => Math.atan2(b.z - a.z, b.x - a.x), face = across(at(bones.LeftUpLeg), at(bones.RightUpLeg)) - across(rest[by.LeftUpLeg].at, rest[by.RightUpLeg].at);
    const F = Q().setFromAxisAngle(V().set(0, 1, 0), face), Fi = F.clone().invert(), was = used.map(o => o && turn(o).invert());
    // the two bodies may rest differently (arms out, arms down): each bone first points where the captured one rested
    const base = rest.map((r, i) => { const to = child(i), q = r.turn.clone(); if (!used[i]) return null;
      if (to && by[to] !== undefined && bones[to]) q.premultiply(Q().setFromUnitVectors(rest[by[to]].at.clone().sub(r.at).normalize(), at(bones[to]).sub(at(used[i])).normalize().applyQuaternion(F)));
      return q; });
    rest.forEach((r, i) => { if (base[i] && !child(i) && base[r.parent]) base[i].premultiply(base[r.parent].clone().multiply(rest[r.parent].turn.clone().invert())); });
    const k = (rest[hips].at.y - rest[by.LeftFoot].at.y) / (at(bones.Hips).y - at(bones.LeftFoot).y), hip0 = at(bones.Hips);
    const mixer = new THREE.AnimationMixer(src); mixer.clipAction(clip).play();
    const count = Math.max(2, Math.round(clip.duration * FPS) + 1), dt = clip.duration / (count - 1), quats = new Float32Array(count * n * 4), places = new Float32Array(count * 3), toes = [[], []], w = rest.map(() => Q()), p = rest.map(V), q = Q(), v = V();
    for (let s = 0; s < count; s++) {
      mixer.setTime(Math.min(s * dt, clip.duration - 1e-4)); src.updateMatrixWorld(true);
      rest.forEach((r, i) => { const up = r.parent < 0 ? null : r.parent;
        if (used[i]) w[i].copy(F).multiply(turn(used[i]).multiply(was[i])).multiply(Fi).multiply(base[i]); else w[i].copy(up === null ? r.over : w[up]).multiply(r.quaternion);
        if (i === hips) { p[i].copy(at(used[i]).sub(hip0).multiplyScalar(k).applyQuaternion(F)).add(r.at); p[i].toArray(places, s * 3); }
        else if (up !== null) p[i].copy(r.at).sub(rest[up].at).applyQuaternion(q.copy(rest[up].turn).invert()).applyQuaternion(w[up]).add(p[up]);
        else p[i].copy(r.at);
        q.copy(up === null ? r.over : w[up]).invert().multiply(w[i]).toArray(quats, (s * n + i) * 4); });
      ['Left', 'Right'].forEach((side, t) => { const toe = p[by[side + 'ToeBase']]; toes[t].push([toe.z, toe.y, toe.x]); });
    }
    // the lowest toe touches the ground where it does at rest; travelling clips get their sway back
    const m = measure(toes, dt), up = name === 'jumpAir' ? 0 : ['Left', 'Right'].reduce((h, side, t) => h + rest[by[side + 'ToeBase']].at.y - Math.min(...toes[t].map(p => p[1])), 0) / 2;
    for (let s = 0; s < count; s++) { v.fromArray(places, s * 3); v.y += up; if (STEPS.includes(name)) v.x += m.sway[s]; v.applyMatrix4(rest[hips].into).toArray(places, s * 3); }
    mixer.stopAllAction(); await new Promise(r => setTimeout(r));   // one clip at a time, so no frame waits for all of them
    return { count, length: clip.duration, quats, places, weight: 0, ...m };
  }

  const clips = {}; for (const name of ['idle', 'walk', 'jog', 'run']) clips[name] = await read(name, rests[sex]);
  if (!(clips.walk.pace > .5 && clips.jog.pace > 1 && clips.run.pace > 2)) throw Error('pace');
  for (const name of ['jumpAir', 'jumpLand', 'crouchIdle', 'crouchWalk']) clips[name] = await read(name, rests.quaternius).catch(() => null);   // a missing jump keeps the stride, a missing crouch stays upright
  clips.idle.weight = 1;
  const a = Q(), b = Q(), sum = rest.map(() => Q()), place = V(), out = V(), list = Object.entries(clips).filter(([, c]) => c), gaits = STEPS.map(m => clips[m]).filter(Boolean);
  let phase = 0, time = 0, last = 0, x = null, z = 0, land = 9, air = false;
  const api = { ready: true, get phase() { return phase; }, paces: Object.fromEntries(GAITS.map(m => [m, clips[m].pace])),
    /** p: what gait() returned, with the speed and, in a jump, air, or crouch. How far to turn the clips is read off the ground: where the body stands now and stood before. */
    pose(p) {
      const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); last = now; time += dt; land += dt;
      const g = person.parent?.position, far = x === null || !g ? 0 : Math.hypot(g.x - x, g.z - z); if (g) { x = g.x; z = g.z; }
      if (air && !p.air) land = 0; air = !!p.air;
      const want = { crouchIdle: 0, crouchWalk: 0, ...(p.crouch && clips.crouchIdle && clips.crouchWalk ? low : mix)(p.speed), jumpAir: 0, jumpLand: 0 }, only = (m, share) => { if (clips[m]) { for (const c in want) want[c] *= 1 - share; want[m] = share; } };
      if (air) only('jumpAir', .65); else if (land < .45 && p.speed < 1) only('jumpLand', .7 * (1 - ease(land / .45)));
      const quick = 1 - Math.exp(-(air ? 9 : 14) * dt); for (const [m, c] of list) { c.weight += (want[m] - c.weight) * quick; if (c.weight < .004) c.weight = 0; else if (c.weight > .996) c.weight = 1; }
      let w = 0, step = 0; for (const c of gaits) { w += c.weight; step += c.weight * c.stride; }
      if (!air && far < 2) phase += far / (w ? step / w : clips.walk.stride) * TAU;
      let total = 0; out.set(0, 0, 0);
      for (const [m, c] of list) { if (!c.weight) continue; total += c.weight; const share = c.weight / total;
        const t = gaits.includes(c) ? c.time((phase - Math.PI / 2) / TAU + c.start) : m === 'jumpLand' ? Math.min(.999, (.12 + land) / c.length) : time / c.length % 1;
        const f = t * (c.count - 1), i = Math.min(c.count - 2, f | 0), u = f - i, A = i * n * 4, B = A + n * 4;
        for (let j = 0; j < n; j++) { a.fromArray(c.quats, A + j * 4); b.fromArray(c.quats, B + j * 4); a.slerp(b, u); if (share === 1) sum[j].copy(a); else sum[j].slerp(a, share); }
        place.fromArray(c.places, i * 3).multiplyScalar(1 - u); out.addScaledVector(place, c.weight); place.fromArray(c.places, i * 3 + 3).multiplyScalar(u); out.addScaledVector(place, c.weight); }
      for (let j = 0; j < n; j++) rest[j].bone.quaternion.copy(sum[j]); rest[hips].bone.position.copy(out.multiplyScalar(1 / total));
    } };
  return api;
}
