// A partner's private welcome: #welcome=<id>.<key>. The file twin/data/welcome/<id>.bin holds the character, the name and the greeting,
// sealed with AES-GCM; the key is only in the part of the link after #, which browsers never send. Without the key: the normal map.
// docs/welcome/CLAIM.md says how the character is claimed later. Nothing about the visitor is sent anywhere.
import {GATE, fromGate} from './ranch-gate.mjs';
import {corners} from './menu/geometry.mjs';
import {WORLDS_ORIGINS} from './worlds-transition.mjs';
import {createBills} from './bills.mjs';

const KEPT = 'bmr-welcome', LINK = /^([a-z0-9]{16})\.([A-Za-z0-9_-]{43})$/;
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

const smooth = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };

/** The person with his clips: wears an outfit, plays a pose, or walks with the map's own gait. Every change melts over a third of a second. */
async function dress(THREE, bytes){
  const [{GLTFLoader}, {rigPerson}] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('./visitor-person.mjs')]);
  const {scene, animations} = await new GLTFLoader().parseAsync(bytes.buffer, ''), toy = scene.getObjectByName('Toy'), hand = toy.parent;
  scene.traverse(o => { if (o.isMesh){ o.castShadow = true; o.frustumCulled = false; o.material.metalness = 0; } });
  hand.remove(toy); const g = rigPerson(THREE, scene, null); hand.add(toy); g.userData.body = 'partner'; const carry = carrier(THREE, g, scene, toy);
  const gait = g.userData.pose, bones = []; scene.traverse(o => { if (o.isBone) bones.push(o); });
  const hips = scene.getObjectByName('Hips'), rest = bones.map(b => b.quaternion.clone()), hip0 = hips.position.clone(), from = rest.map(q => q.clone()), hipF = hip0.clone(), q = new THREE.Quaternion(), v = new THREE.Vector3();
  // the clips are read directly: three's mixer skips a value it thinks is already set, which the melting below has changed
  const clips = Object.fromEntries(animations.map(c => [c.name, {length: c.duration, tracks: c.tracks.map(k => { const [n, what] = k.name.split('.'); return {to: scene.getObjectByName(n)[what], at: k.createInterpolant()}; })}])); let playing = null, melt = 1, last = 0, time = 0, kept = false;
  for (const k of clips.main.tracks) k.to.fromArray(k.at.evaluate(0)); carry.learn(); bones.forEach((b, i) => b.quaternion.copy(rest[i])); hips.position.copy(hip0);
  const wear = coat => { for (const [n, on] of [['Tee', !coat], ['Shoes1', !coat], ['Coat', coat], ['Shoes2', coat], ['Toy', coat]]) scene.getObjectByName(n).visible = on; };
  const api = {group: g, get playing(){ return playing; }, ended: null,
    play(name){ if (name === playing) return; const was = playing; bones.forEach((b, i) => from[i].copy(b.quaternion)); hipF.copy(hips.position); melt = 0; playing = name; time = 0; wear(kept ||= name === 'main'); if (was && !name) api.ended?.(was); },
    /** The coat and the blaster stay on (or off again, for the entrance). */
    keep(on){ kept = on; wear(on || playing === 'main'); }, get armed(){ return kept; }, carry,
    pose(p, dt){ if (playing && p && Math.abs(p.left.hip) + Math.abs(p.right.hip) > .04) api.play(null);
      if (playing){ const c = clips[playing]; time = (time + dt) % c.length; for (const k of c.tracks) k.to.fromArray(k.at.evaluate(time)); } else { bones.forEach((b, i) => b.quaternion.copy(rest[i])); hips.position.copy(hip0); gait(p); if (kept) carry.hold(p, dt); }
      if (melt < 1){ melt = Math.min(1, melt + dt / .45); const k = smooth(melt); bones.forEach((b, i) => { q.copy(b.quaternion); b.quaternion.copy(from[i]).slerp(q, k); }); v.copy(hips.position); hips.position.copy(hipF).lerp(v, k); } }};
  g.userData.pose = p => { const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); last = now; api.pose(p, dt); };
  wear(false); return api;
}

/** Carrying the toy blaster while he walks or rides: both hands hold it as in his Action pose, across the chest, and level it where he aims. */
function carrier(THREE, g, scene, toy){
  const get = n => scene.getObjectByName(n), arm = s => ['Arm', 'ForeArm', 'Hand'].map(n => get(s + n)), right = arm('Right'), left = arm('Left'), rel = new THREE.Matrix4(), fingers = [], V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
  const a = V(), b = V(), c = V(), d = V(), n = V(), to = V(), elbow = V(), size = V(), q = Q(), q2 = Q(), gq = Q(), want = Q(), m = new THREE.Matrix4(), X = V(), Y = V(), Z = V(), UP = new THREE.Vector3(0, 1, 0); let raise = 0;
  const turnTo = (bone, world) => { bone.parent.getWorldQuaternion(q2).invert(); bone.quaternion.copy(q2.multiply(world)); bone.updateWorldMatrix(false, true); };
  const point = (bone, child, goal) => { bone.getWorldPosition(a); child.getWorldPosition(b); q.setFromUnitVectors(b.sub(a).normalize(), c.copy(goal).sub(a).normalize()); turnTo(bone, q.multiply(bone.getWorldQuaternion(want))); };
  /** Two bones reach for a point, the elbow towards `pole`. */
  const reach = ([up, low, end], goal, pole) => { const A = up.getWorldPosition(V()), l1 = A.distanceTo(low.getWorldPosition(b)), l2 = low.getWorldPosition(a).distanceTo(end.getWorldPosition(b)); d.copy(goal).sub(A); const l = Math.min(d.length(), (l1 + l2) * .985); d.normalize(); const k = (l * l + l1 * l1 - l2 * l2) / (2 * l), h = Math.sqrt(Math.max(0, l1 * l1 - k * k));
    n.copy(pole).addScaledVector(d, -pole.dot(d)).normalize(); elbow.copy(A).addScaledVector(d, k).addScaledVector(n, h); point(up, low, elbow); point(low, end, goal); };
  return {aim: null,
    /** Called once in the Action pose: how the left hand lies on the blaster and how the fingers close. */
    learn(){ g.updateWorldMatrix(true, true); rel.copy(toy.matrixWorld).invert().multiply(left[2].matrixWorld); scene.traverse(o => { if (o.isBone && /Hand(Index|Middle|Ring|Pinky|Thumb)/.test(o.name)) fingers.push([o, o.quaternion.clone()]); }); },
    hold(p, dt){ const riding = p.speed === undefined, aim = this.aim; raise += ((aim ? 1 : 0) - raise) * (1 - Math.exp(-dt * (aim ? 16 : 6))); for (const [o, r] of fingers) if (!riding || o.name.startsWith('Right')) o.quaternion.copy(r);
      g.updateWorldMatrix(true, true); g.getWorldQuaternion(gq); const s = smooth(raise), yaw = (aim ?? this.was)?.yaw ?? 0, tilt = (aim ?? this.was)?.pitch ?? 0; if (aim) this.was = aim;
      // the barrel: across the chest and up to his left at rest, straight ahead when he aims
      X.set(-.64, .5, -.58).normalize().lerp(Y.set(-Math.sin(yaw) * Math.cos(tilt), Math.sin(tilt), -Math.cos(yaw) * Math.cos(tilt)), s).normalize().applyQuaternion(gq); Z.crossVectors(X, UP).normalize(); Y.crossVectors(Z, X); want.setFromRotationMatrix(m.makeBasis(X, Y, Z)).multiply(q.copy(toy.quaternion).invert()); const hand = want.clone();
      right[0].getWorldPosition(to); d.set(-.06, -.4, -.23).lerp(size.set(-.05, -.13, -.33).applyAxisAngle(UP, yaw * .8), s).applyQuaternion(gq); to.add(d); reach(right, to.clone(), X.set(.7, -1, .25).applyQuaternion(gq)); turnTo(right[2], hand);
      if (riding) return; m.copy(toy.matrixWorld).multiply(rel); m.decompose(to, want, size); const palm = want.clone(); reach(left, to.clone(), X.set(-.7, -1, .1).applyQuaternion(gq)); turnTo(left[2], palm); },
    /** Where a bill leaves, and which way. */
    muzzle(){ toy.updateWorldMatrix(true, false); const from = toy.localToWorld(V().set(.52, .03, 0)), back = toy.localToWorld(V().set(0, .03, 0)); return [from, back.sub(from).negate().normalize()]; }};
}

/** The light he calls: a flower of life under him, sparks that rise into his hands, a glow in each hand, one ring that travels to the gate. */
/** Christmas over the ranch: soft light falling round the camera, one draw. */
function snowfall(THREE, parent){
  const N = 900, SIZE = 22, c = Object.assign(document.createElement('canvas'), {width: 32, height: 32}), x = c.getContext('2d'), g = x.createRadialGradient(16, 16, 0, 16, 16, 16); g.addColorStop(0, 'rgba(255,250,236,1)'); g.addColorStop(.35, 'rgba(255,244,214,.7)'); g.addColorStop(1, 'rgba(255,240,200,0)'); x.fillStyle = g; x.fillRect(0, 0, 32, 32);
  const seed = Float32Array.from({length: N * 3}, Math.random), p = new THREE.BufferAttribute(new Float32Array(N * 3), 3), geo = new THREE.BufferGeometry().setAttribute('position', p), map = new THREE.CanvasTexture(c), pts = new THREE.Points(geo, new THREE.PointsMaterial({map, size: .2, transparent: true, opacity: 0, depthWrite: false})), wrap = (a, m) => ((a - m) % SIZE + SIZE) % SIZE + m;
  pts.frustumCulled = false; parent.add(pts);
  return {step(t, cam, power){ for (let i = 0; i < N; i++){ const a = seed[i * 3], b = seed[i * 3 + 1], d = seed[i * 3 + 2]; p.setXYZ(i, wrap(a * SIZE + Math.sin(t * .5 + b * 9) * .7, cam.x - SIZE / 2), wrap(b * SIZE - t * (.55 + d * .5), cam.y - SIZE / 2), wrap(d * SIZE + Math.cos(t * .4 + a * 9) * .7, cam.z - SIZE / 2)); } p.needsUpdate = true; pts.material.opacity = power * .85; },
    gone(){ pts.removeFromParent(); geo.dispose(); map.dispose(); pts.material.dispose(); }};
}
const smoother = x => { x = Math.min(1, Math.max(0, x)); return x * x * x * (x * (6 * x - 15) + 10); };
const FLOWER = '<svg viewBox="-2.1 -2.1 4.2 4.2" aria-hidden="true">' + [[0, 0], ...[0, 1, 2, 3, 4, 5].map(i => [Math.cos(i * Math.PI / 3), Math.sin(i * Math.PI / 3)])].map(([x, y]) => `<circle cx="${x.toFixed(3)}" cy="${y.toFixed(3)}" r="1"/>`).join('') + '<circle r="2"/></svg>';
function light(THREE, parent, me){
  const root = new THREE.Group(), GOLD = 0xffb21f, N = 240, hands = ['LeftHandMiddle1', 'RightHandMiddle1'].map(n => me.group.getObjectByName(n) ?? me.group.getObjectByName(n.replace('Middle1', ''))), at = [new THREE.Vector3(), new THREE.Vector3()], v = new THREE.Vector3();
  const flower = []; const circle = (x, y, r) => { for (let i = 0; i < 48; i++) for (const k of [i, i + 1]) flower.push(x + r * Math.cos(k * Math.PI / 24), y + r * Math.sin(k * Math.PI / 24), 0); };
  circle(0, 0, .5); for (let i = 0; i < 6; i++) circle(.5 * Math.cos(i * Math.PI / 3), .5 * Math.sin(i * Math.PI / 3), .5); circle(0, 0, 1); circle(0, 0, 1.05);
  const lines = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(flower, 3)), ring = () => new THREE.LineSegments(lines, new THREE.LineBasicMaterial({color: GOLD, transparent: true, opacity: 0, depthWrite: false}));
  const c = Object.assign(document.createElement('canvas'), {width: 64, height: 64}), x = c.getContext('2d'), grad = x.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [k, a] of [[0, 'rgba(255,244,205,1)'], [.16, 'rgba(255,214,110,.95)'], [.42, 'rgba(255,170,40,.42)'], [1, 'rgba(255,150,20,0)']]) grad.addColorStop(k, a); x.fillStyle = grad; x.fillRect(0, 0, 64, 64);
  const map = new THREE.CanvasTexture(c), glow = () => new THREE.Sprite(new THREE.SpriteMaterial({map, transparent: true, opacity: 0, depthWrite: false}));
  const floor = ring(), wave = ring(), orbs = [glow(), glow()], flash = glow(), dots = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)), sparks = new THREE.Points(dots, new THREE.PointsMaterial({map, size: .09, transparent: true, opacity: 0, depthWrite: false}));
  floor.rotation.x = -Math.PI / 2; for (const o of [floor, wave, flash, sparks, ...orbs]){ o.frustumCulled = false; root.add(o); } parent.add(root);
  return {
    /** power 0..1: how much light he holds; burst 0..1: one flash that fades; sent: null or 0..1, the ring on its way to `gate` */
    step(t, foot, power, burst, sent, gate){
      hands.forEach((h, i) => { h.getWorldPosition(at[i]); orbs[i].position.copy(at[i]); orbs[i].scale.setScalar(.2 + .34 * power * (1 + .08 * Math.sin(t * 3 + i))); orbs[i].material.opacity = power; });
      floor.position.copy(foot).y += .05; floor.rotation.z = t * .18; floor.scale.setScalar(.3 + 1.05 * power); floor.material.opacity = .95 * power;
      const p = dots.attributes.position; for (let i = 0; i < N; i++){ const k = (t * .34 + i * .618) % 1, e = k * k, a = i * 2.4 + t * .9 + k * 3.4, q = at[i & 1], rad = 1.35 * (1 - e) * (.55 + .45 * ((i * .37) % 1)); p.setXYZ(i, foot.x + (q.x - foot.x) * e + Math.cos(a) * rad, foot.y + .06 + (q.y - foot.y) * k, foot.z + (q.z - foot.z) * e + Math.sin(a) * rad); } p.needsUpdate = true; sparks.material.opacity = .95 * power;
      v.copy(at[0]).add(at[1]).multiplyScalar(.5); flash.position.copy(v); flash.scale.setScalar(2.1 + 2 * smooth(1 - burst)); flash.material.opacity = burst;
      wave.visible = sent != null; if (sent != null){ v.copy(foot).y += 1.2; wave.position.lerpVectors(v, gate, sent); wave.lookAt(foot.x, wave.position.y, foot.z); wave.rotateZ(t * .5); wave.scale.setScalar(.4 + 2.5 * sent); wave.material.opacity = Math.sin(Math.PI * Math.min(1, sent)) * .95; }
    },
    gone(){ root.removeFromParent(); lines.dispose(); dots.dispose(); map.dispose(); for (const o of root.children) o.material.dispose(); }};
}

const CSS = `#wl{font:inherit}#wl{position:fixed;inset:0;z-index:8;pointer-events:none;color:#f4efe2}
#wl-veil{position:absolute;inset:0;background:#0a1413;transition:opacity .9s}#wl button{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:4px;font:700 16px/1.2 Manrope,system-ui,sans-serif;cursor:pointer;transition:transform .15s,border-color .2s}#wl button:active{transform:scale(.97)}#wl button:focus-visible{outline:2px solid #ecd08f;outline-offset:3px}
#wl-skip{position:absolute;right:16px;top:calc(14px + env(safe-area-inset-top,0px));pointer-events:auto;background:rgba(8,29,27,.84);border:1px solid rgba(236,208,143,.34);color:#f8f2e2}
#wl-card{position:absolute;left:50%;bottom:calc(5vh + env(safe-area-inset-bottom,0px));transform:translate(-50%,12px);opacity:0;visibility:hidden;transition:opacity .28s ease-out,transform .28s cubic-bezier(.2,.8,.25,1),visibility .28s;text-align:center;width:min(440px,calc(100vw - 32px));padding:24px 26px;border-radius:4px;background:linear-gradient(rgba(23,60,54,.9),rgba(6,24,22,.93));border:1px solid rgba(236,208,143,.34);pointer-events:auto}
#wl-card.on{opacity:1;visibility:visible;transform:translate(-50%,0)}@media(max-width:760px){#wl-skip{top:auto;bottom:calc(14px + env(safe-area-inset-bottom,0px))}#wl-card{bottom:calc(72px + env(safe-area-inset-bottom,0px))}}@media(min-aspect-ratio:1/1){#wl-card{left:auto;right:6vw;bottom:16vh;width:min(380px,40vw);transform:translate(0,12px)}#wl-card.on{transform:none}}
#wl-card h2{font:600 29px/1.1 "Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",serif;color:#ecd08f;margin:0 0 8px;text-wrap:balance}#wl-card p{margin:0 0 18px;text-wrap:balance;font:500 16px/1.45 Manrope,system-ui,sans-serif;color:#f8f2e2}#wl-card button{background:#ecd08f;border:1px solid #ecd08f;color:#112b27}#wl-card a{display:flex;align-items:center;justify-content:center;min-height:44px;margin:8px 0 -10px;font:600 16px/1.2 Manrope,system-ui,sans-serif;color:#ecd08f;text-underline-offset:4px}#wl-card a:focus-visible{outline:2px solid #ecd08f;outline-offset:-4px}
@media(max-width:760px){#wl-card{padding:14px 18px 16px}#wl-card h2{font-size:24px;margin-bottom:4px}#wl-card p{font-size:15px;line-height:1.38;margin-bottom:12px}}
.wl-line+.wl-line{transition-delay:.05s}#wl>i{position:absolute;left:0;right:0;height:9vh;background:#050d0c;transition:transform .9s cubic-bezier(.23,1,.32,1)}#wl>i:nth-of-type(1){top:0;transform:translateY(-101%)}#wl>i:nth-of-type(2){bottom:0;transform:translateY(101%)}#wl.film>i{transform:none}
@media(max-height:500px){#wl-card{bottom:8vh;padding:16px 20px}#wl-card h2{font-size:23px}#wl-card p{font-size:15px;margin-bottom:12px}}
.wl-line{position:absolute;left:24px;right:24px;top:27%;margin:0;text-align:center;text-wrap:balance;font:600 clamp(34px,6.4vw,76px)/1.08 "Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",serif;color:#fff3cf;text-shadow:0 2px 6px rgba(4,18,16,.75),0 0 44px rgba(4,18,16,.7);opacity:0;transform:translateY(calc(-50% + 14px));transition:opacity .9s ease-out,transform 1.4s cubic-bezier(.23,1,.32,1)}.wl-line.on{opacity:1;transform:translateY(-50%)}
#wl #wl-card.gift{left:50%;right:auto;top:50%;bottom:auto;width:min(420px,calc(100vw - 32px));transform:translate(-50%,-47%) scale(.97);background:none;border:0}#wl #wl-card.gift.on{transform:translate(-50%,-50%)}.gift>:not(svg,h2,p,button),.gift svg~svg{display:none}.gift svg{display:block;width:min(148px,26vh);margin:0 auto 22px;overflow:visible;fill:none;stroke:#ecd08f;stroke-width:.018}.gift circle{stroke-dasharray:12.6;animation:wl-draw 2.4s cubic-bezier(.65,0,.2,1) both}.gift circle:nth-child(n+2){animation-delay:.25s}@keyframes wl-draw{from{stroke-dashoffset:12.6}}
body.welcoming :is(#joy,#study-ui){visibility:hidden!important}
@media(prefers-reduced-motion:reduce){#wl :is(div,button){transition:none}.gift circle{animation:none}}`;

/** host: what the page lends (camera, gate, visitor, startWalk …; see index.html). Always returns an object; it does nothing without a good link. */
export function createWelcome(host){
  const {THREE, gate, camera, still} = host, W = {playing: false, mine: false, step(){}, carry: u => u};
  const NOW = 'bmr-welcome-now', done = () => { try { sessionStorage.removeItem(NOW); } catch { /* no storage */ } document.documentElement.classList.remove('gifting'); document.getElementById('gifting')?.remove(); };
  let link = linkFrom(location.hash), again = null; try { again = sessionStorage.getItem(NOW); } catch { /* no storage */ } if (!link && again) link = linkFrom('#welcome=' + again); else if (link) try { sessionStorage.setItem(NOW, link.id + '.' + link.key); } catch { /* no storage */ }   // a phone short of memory loads the page again by itself: the entrance then starts over instead of being lost
  if (location.hash.startsWith('#welcome=')) history.replaceState(null, '', location.pathname + location.search);   // the key leaves the address bar whatever it was
  const fresh = !!link; if (!link) try { link = linkFrom('#welcome=' + localStorage.getItem(KEPT)); } catch { /* no storage: the link itself still works */ }
  if (!link || !globalThis.crypto?.subtle){ done(); return W; }
  const opening = fetch(`data/welcome/${link.id}.bin`).then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(b => unseal(link.id, new Uint8Array(b), link.key));
  W.mine = true;   // the stock person is not fetched while this one is on its way; host.stock() asks for it when the link is no good
  /** A door into Lemuria Worlds takes this character along, while it is the one worn: the same link, behind the # again. Nobody else's address ever gets it. */
  W.carry = u => { try { return W.mine && ready && host.visitor.userData.person === 'partner' && WORLDS_ORIGINS.includes(new URL(u).origin) ? u.split('#')[0] + '#welcome=' + link.id + '.' + link.key : u; } catch { return u; } };
  let me = null, ready = false, card, veil, ui, t = 0, phase = 'wait', phaseT = 0, start = null; const go = p => { phase = p; phaseT = 0; }, el = (tag, props) => Object.assign(document.createElement(tag), props);

  opening.then(async ({meta, model}) => {
    try { localStorage.setItem(KEPT, link.id + '.' + link.key); } catch { /* private window */ }
    document.head.append(el('style', {textContent: CSS})); menu(); if (fresh || new URLSearchParams(location.search).has('welcome')) entrance(meta);
    me = await dress(THREE, model); await host.prepare(me.group); host.wear(me.group, me.group.userData.pose); ready = true; if (!W.playing) me.keep(true); bills = createBills(THREE, host.visitor.parent, host.floor); void host.prepare(bills.mesh); host.armed?.(); me.ended = was => { if (was === 'lean' && !W.playing) gate.set(1); };
  }).catch(() => { W.mine = false; if (W.playing) finish(); done(); host.stock(); });

  // ---- the entrance: with `film` in the sealed words, first a flight over the ranch with those lines. Then the sign, then down to him; arms wide, he calls the light. The greeting. He turns, opens the gate with it, walks in,
  // turns round, and the light becomes what he holds in his Action pose. Then the invitation, and the walk is his
  const at = (u, y, w) => gate.root.localToWorld(new THREE.Vector3(u, y, w)), HOME = 1.0, INSIDE = -7, WALK = 6; const FILM = 12; let beam = null, snow = null, hush = null, lines = [];
  function entrance(meta, again = false){
    host.vision(); host.startWalk(...fromGate(0, HOME), GATE.out); W.playing = true; me?.play(null); me?.keep(false); t = 0; go('wait'); gate.set(0); document.body.classList.add('welcoming');
    ui = el('div', {id: 'wl'}); veil = el('div', {id: 'wl-veil'}); lines = (still ? [] : meta.film ?? []).map(textContent => el('p', {className: 'wl-line', textContent})); for (const l of lines) l.setAttribute('role', 'status'); const skip = el('button', {id: 'wl-skip', type: 'button', textContent: 'Skip', onclick: () => finish()});
    card = el('div', {id: 'wl-card'}); card.setAttribute('role', 'dialog'); card.setAttribute('aria-labelledby', 'wl-h'); const enter = el('button', {className: 'btn gold', type: 'button', textContent: 'Enter Black Mountain', onclick: () => { if (phase === 'open') return begin(meta); if (phase === 'ready') return leave(); if (phase !== 'greet') return; card.classList.remove('on'); if (still) veil.style.opacity = 1; else me.play('sky'); go('enter'); }});
    card.append(el('h2', {id: 'wl-h', textContent: `Welcome, ${meta.name}`}), el('p', {textContent: meta.greeting}), enter); card.insertAdjacentHTML('beforeend', corners); ui.append(veil, el('i'), el('i'), ...lines, card, skip); if (lines.length && !still) snow = snowfall(THREE, gate.root.parent); document.body.append(ui); document.documentElement.classList.remove('gifting'); document.getElementById('gifting')?.remove();
    start = {enter}; W.meta = meta;
    // his gift, still closed: opening it is the press a browser asks for before it plays a sound, and the land loads behind it meanwhile
    if (meta.open && !again){ go('open'); card.classList.add('gift'); card.insertAdjacentHTML('afterbegin', FLOWER); card.querySelector('h2').textContent = `For ${meta.name}`; card.querySelector('p').textContent = meta.open; enter.textContent = 'Open'; requestAnimationFrame(() => requestAnimationFrame(show)); } else begin(meta);
  }
  function begin(meta){
    host.sound?.start(); if (lines.length) hush = host.sound?.carol(); t = 0; go(lines.length ? 'film' : 'wait'); if (!card.classList.contains('gift')) return; card.classList.remove('on');
    setTimeout(() => { card.classList.remove('gift'); card.querySelector('svg').remove(); card.querySelector('h2').textContent = `Welcome, ${meta.name}`; card.querySelector('p').textContent = meta.greeting; start.enter.textContent = 'Enter Black Mountain'; }, 320);
  }
  const show = () => { card.classList.add('on'); setTimeout(() => start.enter.focus({preventScroll: true}), 320); };
  /** Inside: the same card, now the way into Lemuria. Joining is a page of its own and opens beside the walk. */
  function invite(){
    card.querySelector('h2').textContent = `You are in, ${W.meta.name}`; card.querySelector('p').textContent = 'This is your opening into Lemuria. Walk the land, visit the worlds from the menu, or join us.'; start.enter.textContent = 'Start walking';
    if (!card.querySelector('a')) start.enter.after(el('a', {href: 'https://lemuria.life/join', target: '_blank', rel: 'noopener', textContent: 'Join Lemuria'})); show();
  }
  const leave = () => { card.classList.remove('on'); if (still) return finish(); me.play(null); go('leave'); };
  W.replay = () => { if (W.meta && !W.playing) entrance(W.meta, true); };
  function finish(){ if (!W.playing) return; W.playing = false; done(); me?.keep(true); beam?.gone(); beam = null; snow?.gone(); snow = null; hush?.(); hush = null; document.body.classList.remove('welcoming'); const old = ui; if (still){ old.remove(); } else { veil.style.opacity = 0; card.classList.remove('on'); setTimeout(() => old.remove(), 900); } gate.set(1); me?.play(null); if (phase !== 'enter' || walked < 3) host.startWalk(...fromGate(0, INSIDE), GATE.out + 180); else host.startWalk(...fromGate(0, HOME - walked), GATE.out + 180); walked = 0; }
  let walked = 0;
  const eye = new THREE.Vector3(), look = new THREE.Vector3(), aim = (e, l) => { camera.position.copy(e); camera.lookAt(l); };
  W.step = (dt, now) => { dt = Math.min(dt, .05); t += dt; phaseT += dt; gate.settle(); const tall = camera.aspect < 1, far = tall ? 7.6 : 5.0, v = host.visitor;
    if (t > .35 && phase !== 'enter' && phase !== 'open') veil.style.opacity = 0; ui.classList.toggle('film', phase === 'film' || phase === 'wait' || phase === 'reveal');
    snow?.step(now / 1000, camera.position, phase === 'open' ? 0 : 1 - (phase === 'ready' || phase === 'leave' ? smooth(phaseT / 2) : 0));
    if (phase === 'film'){ lines.forEach((l, i) => l.classList.toggle('on', phaseT > 1.2 + i * 4.6 && phaseT < 5 + i * 4.6)); if (phaseT > FILM){ lines.forEach(l => l.classList.remove('on')); go('wait'); t = 1; } }
    const down = phase === 'wait' || phase === 'film' || phase === 'open' ? 0 : phase === 'reveal' ? smooth(phaseT / 2.3) : 1, near = smooth(phase === 'greet' ? phaseT / 3 : phase === 'enter' ? 1 : 0), w = HOME - walked, floor = host.ground(...fromGate(0, w));
    if (phase === 'wait' && ready && t > 1.4){ me.play(still ? 'idle' : 'sky'); go(still ? 'bow' : 'reveal'); if (still) phaseT = 99; }
    if (phase === 'reveal' && phaseT > 3.8){ me.play('bow'); go('bow'); }
    if (phase === 'bow' && phaseT > 1.9){ if (still) me.play('idle'); go('greet'); show(); }
    let turn = 0, speed = 0, power = 0, burst = 0, sent = null;
    if (phase === 'reveal') power = smooth((phaseT - .8) / 2.6); else if (phase === 'bow' || phase === 'greet') power = 1;
    if (phase === 'enter'){ if (still){ if (phaseT > .3){ walked = WALK; gate.set(1); me.play('main'); veil.style.opacity = 0; go('ready'); invite(); } }
      else { turn = smooth(phaseT / 1.2); gate.set(smooth((phaseT - 1.9) / 2.2)); sent = phaseT > 1.2 && phaseT < 2.8 ? (phaseT - 1.2) / 1.6 : null; power = 1 - smooth((phaseT - 2.4) / 1.4); if (phaseT > 3.5 && me.playing) me.play(null);
        speed = 1.7 * smooth((phaseT - 3.6) / .7) * Math.min(1, .25 + (WALK - walked) / .8); walked = Math.min(WALK, walked + speed * dt); if (walked > WALK - .02){ me.play('idle'); go('turn'); } } }
    if (phase === 'turn'){ turn = 1 - smooth(phaseT / 1.1); power = smooth((phaseT - .5) / 1.1); if (phaseT > 1.75){ me.play('main'); go('ready'); start.at = 1.5; host.sound?.chime(); } }
    if (phase === 'ready' && !still){ burst = 1 - smooth(phaseT / 1.1); power = .0; if (start.at && phaseT > start.at){ start.at = 0; invite(); } }
    if (phase === 'leave'){ turn = smooth(phaseT / .9); if (phaseT > .95) return finish(); }
    const [x, y] = fromGate(0, w), [sx, sz] = host.S(x, y); v.visible = ready; v.position.set(sx, floor, sz); v.rotation.y = Math.PI - GATE.out * Math.PI / 180 + Math.PI + turn * Math.PI;
    if (ready) me.pose(host.gait(walked / .72 / 1.9 * Math.PI, speed), dt);
    if (ready && !still){ beam ??= light(THREE, v.parent, me); v.updateWorldMatrix(true, true); beam.step(t, v.position, power, burst, sent, at(0, v.position.y - gate.root.position.y + 1.6, -.2)); }
    // outside: low before the closed leaves, the sign above; then in behind him, where the walk's own camera takes over
    const drift = Math.sin(t * .25) * .12, base = v.position.y - gate.root.position.y;
    eye.copy(at((tall ? .25 : .9) + drift, .75 + near * .75, HOME + far - down * .5 - near * (tall ? 2.5 : 2.0))); eye.y = Math.max(eye.y, host.ground(...fromGate(.9, HOME + far)) + .45);
    look.copy(at(tall ? 0 : .1, 4.05 - down * (tall ? 1.75 : 1.85) - near * (tall ? 1.35 : .85), near * HOME));
    // the flight: high over the road, down to the closed gate, and it arrives without a jolt
    if (phase === 'film' || phase === 'open'){ const k = phase === 'open' ? 0 : smoother(phaseT / FILM), q = 1 - k, e2 = at(95 * q * q, 4 + 118 * q * q, HOME + far + 250 * q), l2 = at(-30 * q, 4.05 + 14 * q * k, -260 * q); e2.y = Math.max(e2.y, host.ground(...fromGate(95 * q * q, HOME + far + 250 * q)) + 3 + 9 * q); if (k < .999){ eye.lerpVectors(eye, e2, smooth(q * 12)); look.lerpVectors(look, l2, smooth(q * 5)); } }
    // behind him while he opens the gate and walks; closer and in front once he has turned round; then where the walk's own camera stands
    if (walked || !still && phase === 'enter'){ const side = tall ? 0 : -.42, open = 1 - smooth(walked / 4), back = 4.3 + open * (tall ? 1.7 : .9), hero = phase === 'turn' ? smooth(phaseT / 1.6) : phase === 'ready' ? 1 : phase === 'leave' ? 1 - smooth(phaseT / .9) : 0, k = phase === 'enter' && !still ? smooth(phaseT / 2) : 1;
      const e2 = at(side * (1 - hero) + hero * (tall ? 0 : .35), base + 1.62 - hero * .22, w + back - hero * (tall ? .2 : 1.1)), l2 = at(side * (1 - hero) + hero * (tall ? 0 : .55), base + 1.35 - hero * (tall ? .95 : .25), w - 4 * (1 - hero)); eye.lerp(e2, k); look.lerp(l2, k); }
    aim(eye, look); if (camera.fov !== 50 + down * 5){ camera.fov = 50 + down * 5; camera.updateProjectionMatrix(); } };

  // ---- the blaster: he keeps it, and it shoots money
  let bills = null, wait = 0, until = 0, was = null;
  Object.defineProperty(W, 'armed', {get: () => !W.playing && ready && me.armed && host.visitor.userData.person === 'partner'});
  /** One frame after the walk or the ride. fire: the key, the button or the mouse is down. */
  W.shoot = (dt, fire, now) => {
    if (!bills) return; const p = host.visitor.position, speed = was && dt > 0 ? [(p.x - was[0]) / dt, 0, (p.z - was[1]) / dt].map(v => Math.max(-12, Math.min(12, v))) : [0, 0, 0]; was = [p.x, p.z]; bills.step(dt); wait -= dt;
    fire &&= W.armed; if (fire){ if (me.playing) me.play(null); until = now + 700; } if (!W.armed || now > until){ me.carry.aim = null; return; }
    if (!me.carry.aim) wait = Math.max(wait, .13);   // first it comes up, then it shoots
    me.carry.aim = host.aim(); if (!fire || wait > 0) return; wait = .085;
    const [from, dir] = me.carry.muzzle(); for (let i = 0; i < 2; i++) bills.shoot(from.toArray(), dir.toArray(), speed); if (++shots % 2) host.sound?.bill?.();
  };
  let shots = 0;

  // ---- his own movements: the menu shows them under Character, Movements
  function menu(){
    W.moves = []; const ICONS = ['wave', 'heart', 'sit', 'map', 'journey', 'character'], add = (text, f) => W.moves.push({name: text, icon: ICONS[W.moves.length], run: () => setTimeout(f, 0)}), pose = n => () => { if (gate.open < 1) gate.set(1); host.face(); me.play(n); };
    add('Action pose', pose('main')); add('Arms open', pose('sky')); add('Head bowed', pose('bow'));
    // leaning needs something to lean on, so this one happens at the closed gate
    add('Lean at the gate', () => { host.vision(); gate.set(0); host.startWalk(...fromGate(-.67, .235), GATE.out + 180); host.face(GATE.out); me.play('lean'); });
    add('See the entrance again', () => { if (W.meta) W.replay(); else opening.then(({meta}) => entrance(meta)); });
    add('Claim my character', () => host.say?.('Claiming opens when your account is ready. Until then your character stays on this device.'));
    addEventListener('keydown', e => { if (!W.playing && me?.playing && /^(Key[WASD]|Arrow|Space)/.test(e.code) && !e.target?.closest?.('input,textarea,select')) me.play(null); });
  }
  return W;
}
