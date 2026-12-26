// The camera rig: five views, cycled with C or the phone's Camera button, each change eased, never a cut.
// Scene frame: x east, y up, z south (three.js). Yaw 0 looks north (-z); forward = (-sin yaw cos p, sin p, -cos yaw cos p).
import { TUNE } from './tuning.mjs';

export const MODES = ['third', 'first', 'bird', 'orbit', 'fly'];
export const MODE_NAMES = { third: 'Behind', first: 'Your eyes', bird: 'From above', orbit: 'Around you', fly: 'Free fly' };

export const createRig = (mode = 'third') => ({ mode, shown: mode, blend: 1, from: null, pos: [0, 0, 0], look: [0, 0, -1], arm: 9, ring: 1,
  birdH: TUNE.birdHeight, orbitR: TUNE.orbitRadius, fly: null, flyV: [0, 0, 0], trauma: 0, shakeT: 0, streak: 0 });

/** How far a view may look up and down, in radians: the views round the walker stop between nearly straight above and nearly level. */
export const pitchSpan = mode => mode === 'bird' ? [TUNE.birdTilt - 1.5, TUNE.birdTilt - .3] : mode === 'orbit' ? [TUNE.orbitTilt - 1.45, TUNE.orbitTilt - .02] : [-1.3, 1.3];

export const forward = (yaw, pitch) => [-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)];

/** Free share (0..1) of the line from `from` to `to`; solid(x,y,z) says where a camera may not be. */
export function springArm(from, to, solid) {
  const len = Math.hypot(to[0] - from[0], to[1] - from[1], to[2] - from[2]), n = Math.max(1, Math.ceil(len / .12));
  for (let i = 1; i <= n; i++) { const t = i / n; if (solid(from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, from[2] + (to[2] - from[2]) * t)) return Math.max(0, (i - 2) / n); }
  return 1;
}

/** The next view (or `to`). Leaving free fly hands back where the camera is, so the caller can set the walker down there. */
export function cycleCamera(rig, to) {
  const was = rig.mode; rig.mode = to ?? MODES[(MODES.indexOf(rig.mode) + 1) % MODES.length];
  if (rig.mode === 'fly') { rig.fly = [...rig.pos]; rig.flyFrom = [...rig.pos]; rig.flyV = [0, 0, 0]; }
  return { was, drop: was === 'fly' && rig.fly && Math.hypot(...rig.fly.map((v, i) => v - (rig.flyFrom?.[i] ?? 1e9))) > 1 ? [...rig.fly] : null };   // only stepping through the views moves nobody
}

/** Snaps the rig to its view on the next step (a new walk, a teleport). */
export const snapRig = rig => { rig.from = null; rig.blend = 1; rig.arm = 9; rig.trauma = rig.streak = 0; };

/** A double jump adds trauma (a short smooth shake, game-feel's trauma model: hits add, the shake is trauma squared),
 *  a dash leaves a streak; all fade within a second, none with reduced motion. */
export function feel(rig, events, still) {
  if (still) return;
  if (events.includes('double')) rig.trauma = Math.min(1, rig.trauma + .6);
  if (events.includes('dash')) rig.streak = 1;
}

const lerp = (a, b, s) => [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s];
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

/** ctx: feet [x,y,z], eye (m above the feet), yaw, pitch, tall (a portrait screen), solid(x,y,z), floor(x,z) the ground height there,
 *  move {f,s,u,fast} for free fly, zoom (+ out, - in), force (a view the place needs, e.g. first person indoors), still (reduced motion).
 *  own {pos, look, body}: a ride's own seat behind or in the saddle, shown and eased like any other view.
 *  Returns pos, look, the view shown, whether the walker's body should show, and extra field of view from the feel. */
export function stepRig(rig, ctx, dt, t = TUNE) {
  const { feet, yaw, pitch, still } = ctx, fwd = forward(yaw, pitch), floor = ctx.floor || (() => -Infinity);
  const view = ctx.force || rig.mode;
  const fresh = view !== rig.shown;
  if (fresh) { rig.from = { pos: [...rig.pos], look: [...rig.look] }; rig.blend = still ? 1 : 0; rig.shown = view; if (view === 'third') rig.arm = .6; }
  if (ctx.zoom) { const k = Math.exp(ctx.zoom * .1); rig.birdH = Math.min(t.birdMax, Math.max(t.birdMin, rig.birdH * k)); rig.orbitR = Math.min(40, Math.max(4, rig.orbitR * k)); }
  let pos, look, body = true;
  // round the walker: the look turns it, up and down tilts it, forward stays away from the camera
  const round = (r, el, up) => [feet[0] + Math.sin(yaw) * Math.cos(el) * r, feet[1] + up + Math.sin(el) * r, feet[2] + Math.cos(yaw) * Math.cos(el) * r], span = pitchSpan(view), p = Math.max(span[0], Math.min(span[1], pitch));
  if (ctx.own) ({ pos, look, body = true } = ctx.own);
  else if (view === 'first') { pos = [feet[0], feet[1] + ctx.eye, feet[2]]; look = add(pos, fwd); body = false; }
  else if (view === 'third') {
    const side = ctx.tall ? -.32 : t.thirdSide, back = ctx.tall ? t.thirdBackTall : t.thirdBack;
    const from = [feet[0] + Math.cos(yaw) * side, feet[1] + t.shoulder - (t.eye - ctx.eye), feet[2] - Math.sin(yaw) * side], to = add(from, fwd, -back);
    const free = (ctx.solid ? springArm(from, to, ctx.solid) : 1) * back;
    rig.arm = rig.arm > free ? free : rig.arm + (free - rig.arm) * (1 - Math.exp(-3 * dt));   // in at once, out slowly, the same at any frame rate
    pos = add(from, fwd, -rig.arm); look = add(pos, fwd); body = rig.arm > .8;
  } else if (view === 'bird') {
    pos = round(rig.birdH, t.birdTilt - p, 1); pos[1] = Math.max(pos[1], floor(pos[0], pos[2]) + 1.5); look = [feet[0], feet[1] + 1, feet[2]];
  } else if (view === 'orbit') {
    pos = round(rig.orbitR, t.orbitTilt - p, 1);
    pos[1] = Math.max(pos[1], floor(pos[0], pos[2]) + 1); look = [feet[0], feet[1] + 1, feet[2]];
    // never inside leaves, a stem or a wall: the circle draws in towards the walker, softly, and widens again once it is clear
    const hits = ctx.leafy || ctx.solid; if (hits) { const len = Math.hypot(pos[0] - look[0], pos[1] - look[1], pos[2] - look[2]), free = Math.max(Math.min(1, t.orbitMin / len), springArm(look, pos, hits));
      rig.ring = fresh || still ? free : rig.ring + (free - rig.ring) * (1 - Math.exp(-(free < rig.ring ? 9 : 1.5) * dt)); if (free < rig.ring - .25) rig.ring = free + .25; pos = lerp(look, pos, rig.ring); pos[1] = Math.max(pos[1], floor(pos[0], pos[2]) + .6); }
  } else {
    if (!rig.fly) rig.fly = [...rig.pos];
    const m = ctx.move || {}, high = rig.fly[1] - floor(rig.fly[0], rig.fly[2]), v = (m.fast ? t.flyFast : t.fly) * Math.min(2, .7 + Math.max(0, high) / 90), side = [Math.cos(yaw), 0, -Math.sin(yaw)];
    const want = add(add(add([0, 0, 0], fwd, (m.f || 0) * v), side, (m.s || 0) * v), [0, 1, 0], (m.u || 0) * v * .6);
    rig.flyV = lerp(rig.flyV, want, 1 - Math.exp(-t.flyEase * dt)); rig.fly = add(rig.fly, rig.flyV, dt);   // it gathers speed and glides to a stop
    rig.fly[1] = Math.max(rig.fly[1], floor(rig.fly[0], rig.fly[2]) + .5);
    pos = [...rig.fly]; look = add(pos, fwd);
  }
  if (rig.from && rig.blend < 1) {
    rig.blend = Math.min(1, rig.blend + dt / t.blend); const s = rig.blend * rig.blend * (3 - 2 * rig.blend);
    pos = lerp(rig.from.pos, pos, s); look = lerp(rig.from.look, look, s);
  }
  rig.trauma = Math.max(0, rig.trauma - 1.6 * dt); rig.streak *= Math.exp(-6 * dt); rig.shakeT += dt * 30;
  const sh = still ? 0 : rig.trauma * rig.trauma;   // smooth sines, never a random buzz; moves the view only, never the body
  if (sh) { pos = [pos[0] + Math.sin(rig.shakeT * 1.7) * .06 * sh, pos[1] + Math.sin(rig.shakeT * 2.3) * .05 * sh - .05 * sh, pos[2] + Math.sin(rig.shakeT * 1.3) * .06 * sh]; }
  rig.pos = pos; rig.look = look;
  return { pos, look, view, body, fovAdd: rig.streak * t.fovDash + sh * t.fovKick };
}
