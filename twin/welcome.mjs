// A partner's private welcome: #welcome=<id>.<key>. The file twin/data/welcome/<id>.bin holds the character, the name and the greeting,
// sealed with AES-GCM; the key is only in the part of the link after #, which browsers never send. Without the key: the normal map.
// docs/welcome/CLAIM.md says how the character is claimed later. Nothing about the visitor is sent anywhere.
import {GATE, fromGate} from './ranch-gate.mjs';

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
  hand.remove(toy); const g = rigPerson(THREE, scene, null); hand.add(toy); g.userData.body = 'partner';
  const gait = g.userData.pose, bones = []; scene.traverse(o => { if (o.isBone) bones.push(o); });
  const hips = scene.getObjectByName('Hips'), rest = bones.map(b => b.quaternion.clone()), hip0 = hips.position.clone(), from = rest.map(q => q.clone()), hipF = hip0.clone(), q = new THREE.Quaternion(), v = new THREE.Vector3();
  // the clips are read directly: three's mixer skips a value it thinks is already set, which the melting below has changed
  const clips = Object.fromEntries(animations.map(c => [c.name, {length: c.duration, tracks: c.tracks.map(k => { const [n, what] = k.name.split('.'); return {to: scene.getObjectByName(n)[what], at: k.createInterpolant()}; })}])); let playing = null, melt = 1, last = 0, time = 0;
  const wear = coat => { for (const [n, on] of [['Tee', !coat], ['Shoes1', !coat], ['Coat', coat], ['Shoes2', coat], ['Toy', coat]]) scene.getObjectByName(n).visible = on; };
  const api = {group: g, get playing(){ return playing; }, ended: null,
    play(name){ if (name === playing) return; const was = playing; bones.forEach((b, i) => from[i].copy(b.quaternion)); hipF.copy(hips.position); melt = 0; playing = name; time = 0; wear(name === 'main'); if (was && !name) api.ended?.(was); },
    pose(p, dt){ if (playing && p && Math.abs(p.left.hip) + Math.abs(p.right.hip) > .04) api.play(null);
      if (playing){ const c = clips[playing]; time = (time + dt) % c.length; for (const k of c.tracks) k.to.fromArray(k.at.evaluate(time)); } else { bones.forEach((b, i) => b.quaternion.copy(rest[i])); hips.position.copy(hip0); gait(p); }
      if (melt < 1){ melt = Math.min(1, melt + dt / .45); const k = smooth(melt); bones.forEach((b, i) => { q.copy(b.quaternion); b.quaternion.copy(from[i]).slerp(q, k); }); v.copy(hips.position); hips.position.copy(hipF).lerp(v, k); } }};
  g.userData.pose = p => { const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); last = now; api.pose(p, dt); };
  wear(false); return api;
}

const CSS = `#wl,#wl-menu,#wl-list{font:inherit}#wl{position:fixed;inset:0;z-index:8;pointer-events:none;color:#f4efe2}
#wl-veil{position:absolute;inset:0;background:#0a1413;transition:opacity .9s}#wl-skip{position:absolute;right:16px;top:calc(14px + env(safe-area-inset-top,0px));pointer-events:auto;background:rgba(10,20,19,.55);border:1px solid rgba(239,232,214,.4);border-radius:20px;min-height:44px;padding:8px 18px;color:inherit}
#wl-card{position:absolute;left:50%;bottom:calc(5vh + env(safe-area-inset-bottom,0px));transform:translate(-50%,12px);opacity:0;visibility:hidden;transition:opacity .7s,transform .7s,visibility .7s;text-align:center;width:min(440px,calc(100vw - 32px));padding:18px 20px;border-radius:16px;background:rgba(10,20,19,.72);border:1px solid rgba(239,232,214,.28);pointer-events:auto}
#wl-card.on{opacity:1;visibility:visible;transform:translate(-50%,0)}@media(max-width:760px){#wl-skip{top:calc(66px + env(safe-area-inset-top,0px))}}@media(min-aspect-ratio:1/1){#wl-card{left:auto;right:6vw;bottom:16vh;width:min(360px,40vw);transform:translate(0,12px)}#wl-card.on{transform:none}}#wl-card h2{font:600 24px/1.2 "Palatino Linotype",Palatino,Georgia,serif;margin:0 0 6px}#wl-card p{margin:0 0 14px;text-wrap:balance;font-size:14.5px;line-height:1.45}#wl-card button{min-height:46px;padding:10px 24px;font-weight:700}
body.welcoming :is(#backBtn,#scen,#bottom,#mini,#right,#here,#hud,#joy,.pad,#jumpb,#prompt,#pcard,#credit,#notice,#study-ui,#found,#floor){visibility:hidden!important}
#wl-menu{position:fixed;left:14px;top:calc(50% - 26px);width:52px;height:52px;border-radius:50%;z-index:5;display:none;place-items:center;padding:0;color:#f4efe2;background:rgba(10,20,19,.62);border:1px solid rgba(239,232,214,.45)}#wl-menu svg{width:26px;height:26px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
#wl-list{position:fixed;left:76px;top:50%;transform:translateY(-50%);z-index:7;display:none;flex-direction:column;gap:6px;padding:10px;width:min(230px,calc(100vw - 92px));border-radius:14px;background:rgba(10,20,19,.95);border:1px solid rgba(239,232,214,.28);color:#f4efe2}#wl-list.on{display:flex}#wl-list button{min-height:44px;text-align:left;background:none;border:0;border-radius:9px;padding:8px 12px}#wl-list button:hover,#wl-list button:focus-visible{background:rgba(239,232,214,.14)}#wl-list p{margin:2px 12px 6px;font-size:13px;line-height:1.4;color:#d8d2c2}
body.walking:not(.welcoming) #wl-menu.on{display:grid}body:not(.walking) #wl-list{display:none}@media(prefers-reduced-motion:reduce){#wl-veil{transition:none}}`;

/** host: what the page lends (camera, gate, visitor, startWalk …; see index.html). Always returns an object; it does nothing without a good link. */
export function createWelcome(host){
  const {THREE, gate, camera, still} = host, W = {playing: false, mine: false, step(){}};
  let link = linkFrom(location.hash);
  if (location.hash.startsWith('#welcome=')) history.replaceState(null, '', location.pathname + location.search);   // the key leaves the address bar whatever it was
  const fresh = !!link; if (!link) try { link = linkFrom('#welcome=' + localStorage.getItem(KEPT)); } catch { /* no storage: the link itself still works */ }
  if (!link || !globalThis.crypto?.subtle) return W;
  const opening = fetch(`data/welcome/${link.id}.bin`).then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(b => unseal(link.id, new Uint8Array(b), link.key));
  W.mine = true;   // the stock person is not fetched while this one is on its way; host.stock() asks for it when the link is no good
  let me = null, ready = false, card, veil, ui, t = 0, phase = 'wait', phaseT = 0, start = null; const go = p => { phase = p; phaseT = 0; }, el = (tag, props) => Object.assign(document.createElement(tag), props);

  opening.then(async ({meta, model}) => {
    try { localStorage.setItem(KEPT, link.id + '.' + link.key); } catch { /* private window */ }
    document.head.append(el('style', {textContent: CSS})); menu(); if (fresh || new URLSearchParams(location.search).has('welcome')) entrance(meta);
    me = await dress(THREE, model); await host.prepare(me.group); host.wear(me.group, me.group.userData.pose); ready = true; me.ended = was => { if (was === 'lean' && !W.playing) gate.set(1); };
    document.getElementById('wl-menu').classList.add('on');
  }).catch(() => { W.mine = false; if (W.playing) finish(); host.stock(); });

  // ---- the entrance: the sign first, then down to him, a bow, the greeting; the leaves open and he walks in
  const at = (u, y, w) => gate.root.localToWorld(new THREE.Vector3(u, y, w)), HOME = 1.0, INSIDE = -7;
  function entrance(meta){
    host.vision(); host.startWalk(...fromGate(0, HOME), GATE.out); W.playing = true; me?.play(null); t = 0; go('wait'); gate.set(0); document.body.classList.add('welcoming');
    ui = el('div', {id: 'wl'}); veil = el('div', {id: 'wl-veil'}); const skip = el('button', {id: 'wl-skip', type: 'button', textContent: 'Skip', onclick: () => finish()});
    card = el('div', {id: 'wl-card'}); card.setAttribute('role', 'dialog'); card.setAttribute('aria-labelledby', 'wl-h'); const enter = el('button', {className: 'btn gold', type: 'button', textContent: 'Enter Black Mountain', onclick: () => { if (phase !== 'greet') return; card.classList.remove('on'); if (still) veil.style.opacity = 1; else me.play(null); go('enter'); }});
    card.append(el('h2', {id: 'wl-h', textContent: `Welcome, ${meta.name}`}), el('p', {textContent: meta.greeting}), enter); ui.append(veil, card, skip); document.body.append(ui);
    start = {enter}; W.meta = meta;
  }
  W.replay = () => { if (W.meta && !W.playing) entrance(W.meta); };
  function finish(){ if (!W.playing) return; W.playing = false; document.body.classList.remove('welcoming'); const old = ui; if (still){ old.remove(); } else { veil.style.opacity = 0; card.classList.remove('on'); setTimeout(() => old.remove(), 900); } gate.set(1); me?.play(null); if (phase !== 'enter' || walked < 3) host.startWalk(...fromGate(0, INSIDE), GATE.out + 180); else host.startWalk(...fromGate(0, HOME - walked), GATE.out + 180); walked = 0; }
  let walked = 0;
  const eye = new THREE.Vector3(), look = new THREE.Vector3(), aim = (e, l) => { camera.position.copy(e); camera.lookAt(l); };
  W.step = (dt, now) => { dt = Math.min(dt, .05); t += dt; phaseT += dt; gate.settle(); const tall = camera.aspect < 1, far = tall ? 7.6 : 5.0, v = host.visitor;
    if (phase === 'wait' && t > .35) veil.style.opacity = 0;
    const down = phase === 'wait' ? 0 : phase === 'reveal' ? smooth(phaseT / 2.3) : 1, near = smooth(phase === 'greet' ? phaseT / 3 : phase === 'enter' ? 1 : 0), w = HOME - walked, floor = host.ground(...fromGate(0, w));
    if (phase === 'wait' && ready && t > 1.4){ me.play(still ? 'idle' : 'sky'); go(still ? 'bow' : 'reveal'); if (still) phaseT = 99; }
    if (phase === 'reveal' && phaseT > 3.8){ me.play('bow'); go('bow'); }
    if (phase === 'bow' && phaseT > 2.1){ me.play('idle'); go('greet'); card.classList.add('on'); setTimeout(() => start.enter.focus({preventScroll: true}), 60); }
    let turn = 0, speed = 0;
    if (phase === 'enter'){ if (still){ if (phaseT > .3) return finish(); } else { gate.set(smooth(phaseT / 2.4)); turn = smooth((phaseT - .7) / 1.1); speed = 1.5 * smooth((phaseT - 1.7) / .8); walked += speed * dt; if (walked > 6) return finish(); } }
    const [x, y] = fromGate(0, w), [sx, sz] = host.S(x, y); v.visible = ready; v.position.set(sx, floor, sz); v.rotation.y = Math.PI - GATE.out * Math.PI / 180 + Math.PI + turn * Math.PI;
    if (ready) me.pose(host.gait(walked / .72 / 1.9 * Math.PI, speed), dt);
    // outside: low before the closed leaves, the sign above; then in behind him, where the walk's own camera takes over
    const drift = Math.sin(t * .25) * .12, base = v.position.y - gate.root.position.y;
    eye.copy(at((tall ? .25 : .9) + drift, .75 + near * .75, HOME + far - down * .5 - near * (tall ? 3.7 : 2.0))); eye.y = Math.max(eye.y, host.ground(...fromGate(.9, HOME + far)) + .45);
    look.copy(at(tall ? 0 : .1, 4.05 - down * (tall ? 1.75 : 1.85) - near * (tall ? 1.0 : .85), near * HOME));
    if (phase === 'enter' && !still){ const k = smooth((phaseT - .3) / 3.4), e2 = at(-.42, base + 1.62, w + 4.3), l2 = at(-.42, base + 1.35, w - 4); eye.lerp(e2, k); look.lerp(l2, k); }
    aim(eye, look); if (camera.fov !== 50 + down * 5){ camera.fov = 50 + down * 5; camera.updateProjectionMatrix(); } };

  // ---- his small menu in Walk
  function menu(){
    const b = el('button', {id: 'wl-menu', type: 'button', title: 'Your poses', innerHTML: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="4.6" r="2.1"/><path d="M3 8.5l6.2 1.6h5.6L21 8.5M9.2 10.1V15l-1.4 6M14.8 10.1V15l1.4 6M9.4 15h5.2"/></svg>'}), list = el('div', {id: 'wl-list'}); b.setAttribute('aria-label', 'Your poses'); b.setAttribute('aria-expanded', 'false');
    const open = v => { list.classList.toggle('on', v); b.setAttribute('aria-expanded', v); }, note = el('p', {hidden: true}); note.setAttribute('role', 'status'); b.onclick = () => open(!list.classList.contains('on'));
    W.moves = []; const ICONS = ['wave', 'heart', 'sit', 'map', 'journey', 'character'], add = (text, f) => W.moves.push({name: text, icon: ICONS[W.moves.length], run: f}) && list.append(el('button', {type: 'button', textContent: text, onclick: e => { e.currentTarget.blur(); f(); }})), pose = n => () => { open(false); if (gate.open < 1) gate.set(1); host.face(); me.play(n); };
    add('Action pose', pose('main')); add('Arms open', pose('sky')); add('Head bowed', pose('bow'));
    // leaning needs something to lean on, so this one happens at the closed gate
    add('Lean at the gate', () => { open(false); host.vision(); gate.set(0); host.startWalk(...fromGate(-.67, .235), GATE.out + 180); host.face(GATE.out); me.play('lean'); });
    add('See the entrance again', () => { open(false); if (W.meta) W.replay(); else opening.then(({meta}) => entrance(meta)); });
    add('Claim my character', () => { note.hidden = false; host.say?.(note.textContent = 'Claiming opens when your account is ready. Until then your character stays on this device.'); }); list.append(note);
    addEventListener('keydown', e => { if (e.code === 'Escape') open(false); if (!W.playing && me?.playing && /^(Key[WASD]|Arrow|Space)/.test(e.code) && !e.target?.closest?.('input,textarea,select')) me.play(null); });
    document.body.append(b, list);
  }
  return W;
}
