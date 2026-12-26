// One action map from keyboard (physical key codes), mouse and pointer lock, gamepad and touch:
// move, look, jump, sprint, dash, crouch, camera, use (+ up / down for free fly, zoom for the views from above).
import { TUNE } from './tuning.mjs';

export const KEYS = {
  forward: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'],
  jump: ['Space'], sprint: ['ShiftLeft', 'ShiftRight'], dash: ['KeyX'], crouch: ['KeyZ'], camera: ['KeyC'], use: ['KeyE'], fire: ['KeyF'],
  up: ['KeyE'], down: ['KeyQ'],
};
// standard gamepad: A jump, B dash, X crouch, Y camera, LB sprint, RB use, L3 sprint, right trigger fire (the partner's money blaster)
const PAD = { jump: 0, dash: 1, crouch: 2, camera: 3, sprint: 4, use: 5, sprint2: 10, fire: 7 };
/** A radial deadzone on the stick's length (a worn stick rests up to .24 off its middle), rescaled from its edge, so diagonals are never clipped into the axes (input-systems). */
export const radial = (x, y, d = .25) => { const l = Math.hypot(x, y); if (l < d) return { x: 0, y: 0 }; const k = Math.min(1, (l - d) / (1 - d)) / l; return { x: x * k, y: y * k }; };

/** Pure: the move vector from held keys, a touch stick and a pad stick, clamped to length 1. `analog` is the strongest analogue push. */
export function moveFrom(keys, stick, pad, bind = KEYS) {
  const on = a => bind[a].some(c => keys[c]) ? 1 : 0;
  let x = on('right') - on('left') + stick.x + pad.x, y = on('forward') - on('back') - stick.y - pad.y;
  const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
  return { x, y, amount: Math.min(1, l), analog: Math.max(Math.hypot(stick.x, stick.y), Math.hypot(pad.x, pad.y)) };
}

/** Pure: a second push forward within `gap` seconds latches sprint until forward is let go. state: {t, up, latch}. */
export function doubleTap(state, y, now, gap = TUNE.doubleTap) {
  if (y > .6 && state.up) { state.latch = state.latch || now - state.t < gap; state.t = now; state.up = false; }
  if (y < .3) state.up = true;
  if (y < .2) state.latch = false;
  return state.latch;
}

export function createInput({ target = globalThis, accept = () => true, bind = KEYS } = {}) {
  const keys = {}, edges = new Set(), held = {}, stick = { x: 0, y: 0, id: null }, look = { dx: 0, dy: 0 }, tap = { t: -9, up: true, latch: false }, none = { x: 0, y: 0 };
  let zoom = 0, padPrev = null, surface = null, drag = null, pinch = null, stickEl = null;
  let lockedAt = -1e9;
  const api = { keys, stick, enabled: true, touched: false, onTouch: null, plainClick: false };   // plainClick: the last press on the surface was short and still, so it was a click and no look
  const actionsOf = code => Object.keys(bind).filter(a => bind[a].includes(code));
  target.addEventListener?.('keydown', e => { if (!accept(e)) return; if (!e.repeat) for (const a of actionsOf(e.code)) edges.add(a); keys[e.code] = true; });
  target.addEventListener?.('keyup', e => { keys[e.code] = false; });

  api.press = action => edges.add(action);
  api.hold = (action, on) => { held[action] = on; };
  /** An on-screen button: a tap is a press, holding keeps it held. With toggle (Sprint on a phone) a tap turns it on and the next off,
   *  so a thumb is free for the stick; aria-pressed says which. */
  const toggles = new Map();
  api.button = (el, action, { toggle = false } = {}) => {
    if (toggle) { toggles.set(action, el); el.setAttribute?.('aria-pressed', 'false'); }
    el.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); edges.add(action); held[action] = toggle ? !held[action] : true; if (toggle) el.setAttribute('aria-pressed', String(held[action])); else el.setPointerCapture?.(e.pointerId); });
    if (!toggle) for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(ev, () => { held[action] = false; });
  };
  const restStick = () => { stick.id = null; stick.x = stick.y = 0; if (stickEl) { stickEl.style.left = stickEl.style.top = stickEl.style.bottom = ''; stickEl.toggleAttribute?.('data-on', false); stickEl.toggleAttribute?.('data-run', false); stickEl.firstElementChild && (stickEl.firstElementChild.style.transform = ''); } };
  api.restStick = restStick;
  const stickMove = e => { const r = stickEl.getBoundingClientRect(), half = r.width / 2, reach = half - 10; let x = (e.clientX - r.left - half) / reach, y = (e.clientY - r.top - half) / reach;
    const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } stick.x = x; stick.y = y; stickEl.toggleAttribute?.('data-on', true); stickEl.toggleAttribute?.('data-run', l > .95); stickEl.firstElementChild && (stickEl.firstElementChild.style.transform = `translate(${x * (reach - 10)}px,${y * (reach - 10)}px)`); };

  /** The floating stick: a thumb landing on the lower left `zone` of the surface brings the stick to it. The rest of the surface drags to look,
   *  the wheel and two fingers zoom, and with pointer lock the mouse looks. */
  api.attach = ({ surface: s, stick: el, zone = .45 }) => {
    surface = s; stickEl = el;
    el.addEventListener('pointerdown', e => { stick.id = e.pointerId; el.setPointerCapture(e.pointerId); stickMove(e); });
    el.addEventListener('pointermove', e => { if (stick.id === e.pointerId) stickMove(e); });
    for (const ev of ['pointerup', 'lostpointercapture']) el.addEventListener(ev, e => { if (stick.id === e.pointerId) restStick(); });
    s.addEventListener('pointerdown', e => {
      if (!api.enabled) return;
      if (e.pointerType === 'touch') { if (!api.touched) { api.touched = true; api.onTouch?.(); }
        if (stick.id === null && e.clientX < innerWidth * zone && e.clientY > innerHeight * .5) { const half = el.offsetWidth / 2 || 60; el.style.display = 'block'; el.style.left = e.clientX - half + 'px'; el.style.top = e.clientY - half + 'px'; el.style.bottom = 'auto';
          el.setPointerCapture(e.pointerId); stick.id = e.pointerId; stickMove(e); return; }
        if (drag && drag.id !== e.pointerId) { pinch = { a: drag, b: { id: e.pointerId, x: e.clientX, y: e.clientY }, d: Math.hypot(e.clientX - drag.x, e.clientY - drag.y) }; return; } }
      if (document.pointerLockElement === s) held.fire = e.button === 0; else drag = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, far: 0, t: e.timeStamp };
    });
    target.addEventListener('pointermove', e => {
      if (pinch && (e.pointerId === pinch.a.id || e.pointerId === pinch.b.id)) { const p = e.pointerId === pinch.a.id ? pinch.a : pinch.b; p.x = e.clientX; p.y = e.clientY;
        const d = Math.hypot(pinch.a.x - pinch.b.x, pinch.a.y - pinch.b.y); zoom += Math.log(pinch.d / Math.max(1, d)) * 10; pinch.d = d; return; }
      if (drag && e.buttons === 0) drag = null;   // its release was never seen
      if (drag && e.pointerId === drag.id && api.enabled) { drag.far = Math.max(drag.far, Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0)); look.dx += (e.clientX - drag.x) * TUNE.lookDrag; look.dy += (e.clientY - drag.y) * TUNE.lookDrag; drag.x = e.clientX; drag.y = e.clientY; }
    });
    const up = e => { if (e.pointerType === 'mouse') held.fire = false; if (drag && e.pointerId === drag.id) { api.plainClick = drag.far < 6 && e.timeStamp - drag.t < 500; drag = null; } if (pinch && (e.pointerId === pinch.a.id || e.pointerId === pinch.b.id)) pinch = null; };
    target.addEventListener('pointerup', up); target.addEventListener('pointercancel', up);
    // capture starts or ends: only the look starts afresh, held keys keep walking
    document.addEventListener('pointerlockchange', e => { look.dx = look.dy = 0; drag = pinch = null; if (document.pointerLockElement === s) lockedAt = e.timeStamp; });
    target.addEventListener('mousemove', e => { if (api.enabled && document.pointerLockElement === s && !(e.timeStamp - lockedAt < 200 && Math.hypot(e.movementX, e.movementY) > 80)) {   // some browsers send one huge jump right after capture
      look.dx += e.movementX * TUNE.lookMouse; look.dy += e.movementY * TUNE.lookMouse; } });
    s.addEventListener('wheel', e => { if (api.enabled) zoom += Math.sign(e.deltaY); }, { passive: true });
  };

  /** Everything since the last frame. Presses are counted once. While disabled nothing moves, looks or acts, whatever is held or pushed. */
  api.frame = (now = performance.now(), dt = 0) => {
    const pads = globalThis.navigator?.getGamepads?.() || [], pad = [...pads].find(p => p?.connected && p.mapping === 'standard'), pv = { x: 0, y: 0 }, pb = [];
    if (pad) { Object.assign(pv, radial(pad.axes[0] || 0, pad.axes[1] || 0)); const r = radial(pad.axes[2] || 0, pad.axes[3] || 0); look.dx += r.x * TUNE.lookPad * dt; look.dy += r.y * TUNE.lookPad * dt;
      pad.buttons.forEach((b, i) => { pb[i] = b.pressed; if (b.pressed && padPrev && !padPrev[i]) for (const [a, n] of Object.entries(PAD)) if (n === i) edges.add(a.replace('2', '')); }); }
    padPrev = pb; if (!api.enabled) { edges.clear(); look.dx = look.dy = 0; zoom = 0; }
    const on = a => api.enabled && (bind[a].some(c => keys[c]) || !!held[a] || !!(pad && pb[PAD[a]]));
    const m = api.enabled ? moveFrom(keys, stick, pv, bind) : moveFrom({}, none, none, bind);
    const out = { move: { x: m.x, y: m.y }, amount: m.amount, look: { dx: look.dx, dy: look.dy * TUNE.lookUp }, zoom,
      sprint: on('sprint') || !!(api.enabled && pad && pb[PAD.sprint2]) || doubleTap(tap, m.y, now / 1000), run: m.analog > .95,
      crouch: on('crouch'), jump: edges.has('jump'), dash: edges.has('dash'), camera: edges.has('camera'), use: edges.has('use'),
      up: on('up'), down: on('down'), fire: on('fire') };
    edges.clear(); look.dx = look.dy = 0; zoom = 0;
    return out;
  };
  api.reset = () => { for (const k of Object.keys(keys)) keys[k] = false; for (const k of Object.keys(held)) held[k] = false; for (const el of toggles.values()) el.setAttribute?.('aria-pressed', 'false'); edges.clear(); look.dx = look.dy = 0; zoom = 0; drag = pinch = null; tap.latch = false; padPrev = null; restStick(); };   // a button still down from the menu is no fresh press
  return api;
}
