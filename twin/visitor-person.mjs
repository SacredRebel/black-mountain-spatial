// The person's own Lemuria Worlds character (about 4.7 MB). The two MIT-licensed Microsoft Rocketbox bodies are not copied
// into this repo: they come from Lemuria Worlds, or from the pinned public source, and are used only when their SHA-256 matches.
// The dye masks and the shader follow lemuria-worlds app/src/avatar-pack/dye.ts. Nothing about the visitor is sent.
// The two linen looks are built by Lemuria Worlds from the same bodies and come only from there.
import { worldsFile } from './worlds-transition.mjs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OLD, activity, asMade, livePerson, myWay } from './walk-kit.mjs';

const MODELS = [worldsFile('https://lemuria-worlds.vercel.app/assets/avatars/'), 'https://raw.githubusercontent.com/927tanmay/react-ai-voice-avatar/fc1398c2f8ba600c3676a5277684ed4f3e2731d7/assets/avatars/'];
const MASKS = 'https://raw.githubusercontent.com/SacredRebel/playground-app/a269c1f2eba7dddee81b5bb27b1f59382cf965eb/src/character/masks/';
const SHA = {
  aarav: 'ebe6b1596256f314d1356cfc2f42d28203b5bf1864d0bf139845cb9d13ee6500', ananya: 'da87409e17292434ce468113888e40e1ce2259ccfe27214a775f8b1cd58066dd',
  'aarav-head': '57d7d9c50032e9f85f16a1537fd1b599fa912788d08f4acbc4fb940565399ca5', 'aarav-body': '01bc8675656ae9c4c7542c770d8f3389b10d2d4b5ff8c7f017ffb206c12cd221',
  'ananya-head': '9395b67f8d171814315c00564a46a32f8c75d524407ea9d0ea6080574db4760b', 'ananya-body': 'a8c3827bb6254dceb917b7096ea3fa113dc21499267b9e7a1ae316695bcb5527',
};
const MEAN = { m006_head: [.1613, .0124, .1206], m006_body: [.1613, 1, .0211], m006_opacity: [1, .0112, 1], f007_head: [.3512, .0243, .1799], f007_body: [.3512, 1, .0169], f007_opacity: [1, .0156, 1] };
const NATURAL = { skin: '#b97a57', hair: '#33251d', outfit: '#176b5b', eyes: '#493525' };

async function checked(urls, sha) {
  for (const url of urls) try {
    const r = await fetch(url, { credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) continue;
    const bytes = await r.arrayBuffer(), hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(b => b.toString(16).padStart(2, '0')).join('');
    if (hash === sha || !sha && new DataView(bytes).getUint32(0, true) === 0x46546c67) return bytes;   // no fixed hash for a linen look: it is rebuilt with the site
  } catch { /* the next source, or the figure made in code */ }
  throw Error('person unavailable');
}

async function dye(THREE, material, id, look) {
  const part = material.name.split('_')[1], mean = MEAN[material.name]; if (!mean) return;
  const pick = k => look[k] && look[k] !== NATURAL[k] ? look[k] : null;
  const c = part === 'opacity' ? [null, pick('hair'), null] : part === 'head' ? [pick('skin'), pick('hair'), pick('eyes')] : [pick('skin'), null, pick('outfit')];
  if (!c.some(Boolean)) return;
  let mask;
  if (part === 'opacity') { mask = new THREE.DataTexture(new Uint8Array([0, 255, 0, 255]), 1, 1); mask.needsUpdate = true; }
  else { const bytes = await checked([`${MASKS}${id}-${part}.png`], SHA[`${id}-${part}`]); mask = new THREE.Texture(await createImageBitmap(new Blob([bytes], { type: 'image/png' }), { colorSpaceConversion: 'none' })); mask.needsUpdate = true; }
  mask.flipY = false; mask.colorSpace = THREE.NoColorSpace;
  const col = i => ({ value: new THREE.Color(c[i] ?? '#fff') });
  material.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { pgMask: { value: mask }, pgR: col(0), pgG: col(1), pgB: col(2), pgOn: { value: new THREE.Vector3(...c.map(v => v ? 1 : 0)) }, pgMean: { value: new THREE.Vector3(...mean) } });
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D pgMask;uniform vec3 pgR,pgG,pgB,pgOn,pgMean;').replace('#include <map_fragment>', `#include <map_fragment>
{ vec3 m=texture2D(pgMask,vMapUv).rgb*pgOn; float l=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
  diffuseColor.rgb=mix(diffuseColor.rgb,pgR*pow(clamp(l/pgMean.r,0.,2.2),.65),m.r);
  diffuseColor.rgb=mix(diffuseColor.rgb,pgG*clamp(l/pgMean.g,0.,2.2),m.g);
  diffuseColor.rgb=mix(diffuseColor.rgb,pgB*clamp(l/pgMean.b,0.,2.2),m.b); }`);
  };
  material.customProgramCacheKey = () => 'visitor-dye';
}

/** The person as a group facing -z with feet at 0, posed by group.userData.pose(gait). Rejects when anything is off. */
export async function loadPerson(THREE, id, look) {
  const bytes = await checked((SHA[id] ? MODELS : MODELS.slice(0, 1)).map(m => `${m}${id}.glb`), SHA[id]);
  const { scene: model } = await new GLTFLoader().parseAsync(bytes, '');
  const mats = new Set(); model.traverse(o => { if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; mats.add(o.material); } });
  for (const m of mats) { m.metalness = 0; m.roughness = Math.max(.7, m.roughness); if (m.transparent) { m.transparent = false; m.alphaTest = .45; m.depthWrite = true; } }
  await Promise.all([...mats].map(m => dye(THREE, m, id, look).catch(() => {})));
  const g = rigPerson(THREE, model, 1.78, /ananya|feminine/.test(id) ? 'feminine' : 'masculine'); g.userData.body = id; return g;
}

/** Any model on this skeleton as a walking group, `height` metres tall (null keeps the size it has). It walks by gait() until the real clips are there. */
export function rigPerson(THREE, model, height = 1.78, sex = 'masculine') {
  const g = new THREE.Group(), body = new THREE.Group(); body.rotation.y = Math.PI; g.add(body); body.add(model);
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model, true), k = height ? height / (box.max.y - box.min.y) : 1; model.scale.multiplyScalar(k); model.position.y = -box.min.y * k;
  const base = model.position.y;
  // Every posed bone keeps the direction it had at rest; the pose turns that by R, whatever the skeleton's own axes are.
  const inv = new THREE.Quaternion(), bones = {}; body.updateMatrixWorld(true); body.getWorldQuaternion(inv).invert();
  const restOf = o => o.getWorldQuaternion(new THREE.Quaternion()).premultiply(inv);
  for (const n of ['Spine', 'LeftArm', 'LeftForeArm', 'RightArm', 'RightForeArm', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot', 'Neck']) {
    const bone = model.getObjectByName(n); if (!bone) throw Error('skeleton'); bones[n] = { bone, rest: restOf(bone), up: restOf(bone.parent).invert() };
  }
  const e = new THREE.Euler(), R = new THREE.Quaternion(), P = new THREE.Quaternion();
  const turn = (name, x, z, px, pz) => { const b = bones[name]; P.setFromEuler(e.set(px, 0, pz)).invert(); R.setFromEuler(e.set(x, 0, z));   // order XYZ: first the side turn, then the swing
    b.bone.quaternion.copy(b.up).multiply(P).multiply(R).multiply(b.rest); };
  // closing the hand: the fingers bend toward the palm, the thumb stays along them
  const fingers = []; model.traverse(o => { if (o.isBone && /Hand(Index|Middle|Ring|Pinky)[123]$/.test(o.name)) {   // they fold about the line across the knuckles
    const s = o.name.startsWith('Left') ? 'Left' : 'Right', at = n => model.getObjectByName(s + 'Hand' + n)?.getWorldPosition(new THREE.Vector3()), a = at('Index1'), b = at('Pinky1');
    if (a && b) fingers.push({ o, open: o.quaternion.clone(), axis: b.sub(a).normalize().multiplyScalar(s === 'Left' ? 1 : -1).applyQuaternion(o.getWorldQuaternion(new THREE.Quaternion()).invert()) });
  } });
  let held = 0; const grip = a => { if (a === held) return; held = a; for (const f of fingers) f.o.quaternion.copy(f.open).multiply(R.setFromAxisAngle(f.axis, a)); };
  // the untouched body, parents first, seen from `body`, where it faces +z: the clips are turned onto it, and gait() starts from it again after them
  const rest = []; model.traverse(o => { if (o.isBone) { const parent = rest.findIndex(r => r.bone === o.parent), over = restOf(o.parent);
    rest.push({ bone: o, parent, over, turn: restOf(o), quaternion: o.quaternion.clone(), position: o.position.clone(), at: body.worldToLocal(o.getWorldPosition(new THREE.Vector3())), into: o.parent.matrixWorld.clone().invert().multiply(body.matrixWorld) }); } });
  g.userData.rest = rest; let clipped = false;
  // Lemuria's movement kit walks this body; the old clips only while its moves cannot be had, and with ?walker=old
  let first = null, asked = false;
  const live = g.userData.live = OLD ? null : livePerson(body, rest, sex), older = () => import('./walk-clips.mjs').then(m => m.createWalk(THREE, g, rest, sex)).then(w => { first = w; if (!live || !live.ready) g.userData.walk = w; }, () => { /* gait() keeps walking */ });
  if (live) live.person.ready.then(() => { g.userData.walk = live; }, older); else older();
  g.userData.pose = p => {
    if (p.mine && globalThis.window){ const b = window.__lemuriaBody ??= {frames:0}, at = g.parent?.position ?? g.position; /* where the visitor stands: the worn person itself stays at 0 in it */ Object.assign(b, {way:myWay(), made:asMade(), doing:activity.now?.id ?? '', x:at.x, y:at.y, z:at.z, yaw:(g.parent ?? g).rotation.y, speed:p.mover?.speed ?? p.speed ?? 0, frames:b.frames+1}); }   // for the check that walks through every world
    // the visitor who chose "As this world was made" goes with the map's first steps
    const made = p.mine && asMade() && !activity.now; if (made && !first && !asked) { asked = true; older(); }
    if (live && !made && p.speed !== undefined && live.pose(p)) { model.position.y = base; clipped = true; return; } live?.left();
    const walk = made ? first : g.userData.walk; if (made && first) g.userData.walk = first; else if (live?.ready && !made) g.userData.walk = live; if (walk && p.speed !== undefined) { walk.pose(p); model.position.y = base; clipped = true; return; }
    if (clipped) { for (const r of rest) { r.bone.quaternion.copy(r.quaternion); r.bone.position.copy(r.position); } clipped = false; held = 0; }
    grip(p.grip || 0);
    turn('Spine', p.lean, 0, 0, 0); turn('Neck', p.lean * .3, 0, p.lean, 0);
    for (const [side, leg, arm, s] of [['Left', p.left, p.armL, -1], ['Right', p.right, p.armR, 1]]) {
      const shin = -(leg.hip - leg.knee), drop = s * .1, reach = -arm + p.lean;   // at rest the arms hang a little out, elbows softly bent
      const out = -s * (p.spread || 0), hang = out * .2;   // astride: knees apart, shins hanging
      turn(side + 'UpLeg', -leg.hip, out, p.lean, 0); turn(side + 'Leg', shin, hang, -leg.hip, out); turn(side + 'Foot', shin - leg.ankle, hang, shin, hang);
      turn(side + 'Arm', reach, drop, p.lean, 0); turn(side + 'ForeArm', reach - p.elbow + .18, drop + s * (p.close || 0), reach, drop);
    }
    model.position.y = base - p.drop;
  };
  return g;
}
