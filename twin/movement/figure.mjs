// For figures without a skeleton: a world with its own robed people keeps them as they are drawn, and moves the points of their cloth
// and legs. While somebody stands, every point is where the artist put it. Plain numbers; the caller hands in the arrays of a mesh.
import { clamp, ease, smooth, wrap } from './maths.mjs';

/** A weight on a spring, for cloth: it lags, swings over a little and comes to rest. */
class Swing {
  constructor(hz, calm, most) { this.w = hz * 2 * Math.PI; this.calm = calm; this.most = most; this.x = 0; this.v = 0; }
  to(goal, dt) { for (let left = Math.min(dt, .25); left > 1e-6;) { const t = Math.min(left, 1 / 90); left -= t; this.v += ((goal - this.x) * this.w * this.w - 2 * this.calm * this.w * this.v) * t; this.x += this.v * t; } if (Math.abs(this.x) > this.most) { this.x = Math.sign(this.x) * this.most; if (this.v * this.x > 0) this.v = 0; } return this.x; }
}
/** One step of a figure at this speed, metres. */
export const strideAt = v => v < 1.6 ? .38 + .165 * v : v < 3.6 ? .644 + (v - 1.6) * .253 : 1.15 + (v - 3.6) * .18;

/**
 * Ways of moving (ways.mjs) that a figure without arms can show: lean, roll and twist with the steps, the rise of a step (bob), how long
 * (pace), high (lift) and wide it is, how low the body goes, a slow sway while standing (idle), and how fast it walks. feet: only legs can tell it.
 */
export const MANNERS = {
  thinker: { lean: .09, bob: .7, walk: .85 }, proud: { lean: -.07, bob: .9, pace: 1.05 }, swagger: { roll: .065, twist: .16, wide: 1.3, walk: .95 }, strut: { lean: -.06, twist: .12, bob: 1.6, lift: 1.4 },
  march: { lean: -.04, bob: 1.2, lift: 2, pace: .95, feet: true }, steps: { lean: .04, bob: 1.5, pace: 1.3, lift: 1.2, walk: 1.15, feet: true }, heavy: { roll: .06, bob: 1.7, low: .03, wide: 1.5, walk: .8 },
  calm: { bob: .5, pace: .85, walk: .75 }, graceful: { lean: -.03, roll: .02, bob: .7, lift: .8 }, tiptoe: { bob: .5, pace: .65, lift: 1.7, walk: .7, feet: true }, sway: { roll: .05, twist: .24, wide: .7, walk: .9 }, balance: { roll: .05, idle: .04, wide: .15, pace: .7, walk: .6, feet: true }, dreamer: { lean: -.05, roll: .04, idle: .03, walk: .8 },
  happy: { roll: .035, bob: 1.9, lift: 1.4, pace: .95 }, bouncy: { bob: 2.6, lift: 1.6, pace: .85, walk: 1.1 }, sad: { lean: .16, bob: .5, lift: .6, pace: .8, walk: .7 }, angry: { lean: .12, bob: 1.4, pace: .9, walk: 1.25 }, nervous: { lean: .06, twist: .05, idle: .015, low: .02, pace: .6, walk: .85 }, dizzy: { roll: .09, twist: .1, idle: .05, wide: 1.4, pace: .8, walk: .7 },
  skip: { bob: 3.4, lift: 1.9, pace: 1.25, walk: 1.25 }, runner: { lean: .1, pace: .6, lift: 1.2, feet: true }, sneak: { lean: .17, bob: .4, low: .1, lift: 1.8, pace: .8, walk: .65 },
};

/** What a robe does, read from where the figure is each frame. step({x, y, z, ry}, dt) */
export class Robe {
  /** The hem behind or beside the body (m), how far it still has to come round (radians), how wide it stands (a share), the body's lean and roll, the phase of the steps (radians, half a turn a step), how much it walks (0…1), the rise of a step. */
  constructor() {
    this.back = this.side = this.twist = this.wide = this.lean = this.roll = this.phase = this.stride = this.bob = 0; this.speed = 0; this.far = 0; this.air = false;
    /** One of MANNERS, or null: as the kit walks. low: how far the body is down besides, for a crouch or a seat (m). */ this.manner = null; this.low = 0; this.t = 0;
    this.s = { back: new Swing(1.5, .34, .34), side: new Swing(1.5, .34, .26), twist: new Swing(1.7, .3, .8), wide: new Swing(2.1, .32, .3), lean: new Swing(1.6, .7, .3), roll: new Swing(1.4, .75, .22) }; this.was = null; this.vx = this.vy = this.vz = 0;
  }
  step(at, dt) {
    const w = this.was; this.was = { x: at.x, y: at.y, z: at.z, ry: at.ry }; this.far = 0; if (!w || !(dt > 0)) return this; const dx = at.x - w.x, dz = at.z - w.z, far = Math.hypot(dx, dz); if (far > 1.5 + dt * 14) { this.vx = this.vy = this.vz = 0; return this; }
    const k = ease(26, dt), ox = this.vx, oz = this.vz, S = this.s; this.vx += (dx / dt - this.vx) * k; this.vz += (dz / dt - this.vz) * k; this.vy += ((at.y - w.y) / dt - this.vy) * k; this.far = far;
    const s = Math.sin(at.ry), c = Math.cos(at.ry), ahead = this.vx * s + this.vz * c, aside = this.vx * c - this.vz * s, push = ((this.vx - ox) * s + (this.vz - oz) * c) / dt, speed = this.speed = Math.hypot(this.vx, this.vz), spin = wrap(at.ry - w.ry) / dt;
    this.back = S.back.to(clamp(ahead * .034, -.12, .3), dt); this.side = S.side.to(clamp(aside * .034, -.2, .2), dt); this.twist = S.twist.to(clamp(-spin * .11, -.7, .7), dt); this.wide = S.wide.to(clamp(-this.vy / 5, -1, 1) * .16 + Math.min(.1, Math.abs(spin) * .012) + Math.min(.05, speed * .007), dt);
    this.lean = S.lean.to(clamp(speed * .022 + push * .012, -.16, .24), dt); this.roll = S.roll.to(clamp(-spin * Math.min(speed, 7) * .008, -.16, .16), dt);
    this.air = at.air ?? Math.abs(this.vy) > 2.5; this.stride += ((this.air ? 0 : Math.min(1, speed / 1.2)) - this.stride) * ease(9, dt); const M = this.manner; this.phase = (this.phase + far / (strideAt(speed) * (M?.pace ?? 1)) * Math.PI) % (Math.PI * 2); this.bob = (1 - Math.cos(this.phase * 2)) / 2 * (.028 + Math.min(.03, speed * .004)) * this.stride * (M?.bob ?? 1);
    if (M) { this.t += dt; const u = Math.sin(this.phase) * this.stride, on = this.air ? .3 : 1, slow = Math.sin(this.t * 1.1) * (M.idle ?? 0) * (1 - this.stride * .6); this.lean += (M.lean ?? 0) * on; this.roll += (M.roll ?? 0) * u + slow; this.twist += (M.twist ?? 0) * u; this.side += slow * .8; }
    return this;
  }
  get still() { return Math.abs(this.back) + Math.abs(this.side) + Math.abs(this.twist) + Math.abs(this.wide) + this.stride < .004; }
}
/**
 * Moves the points of a robe. out, rest: x y z of every point, now and as drawn; at: which points are cloth; top: the height it hangs from; high: from there down to the hem.
 * It trails behind the way it goes, comes round after the turn, stands out in a fall and is pushed by the knees.
 */
export function drape(r, out, rest, at, top = 1.12, high = 1.05, on = true) {
  const k = on ? 1 : 0, stride = r.stride * k, s0 = Math.sin(r.phase);
  for (const i of at) {
    const j = i * 3, x = rest[j], y = rest[j + 1], z = rest[j + 2], w = clamp((top - y) / high, 0, 1), w2 = w * w, a = r.twist * k * w, c = Math.cos(a), s = Math.sin(a), l = Math.hypot(x, z) || 1, wide = 1 + r.wide * k * w2 + stride * .16 * w * Math.max(0, z / l) * Math.max(0, s0 * (x > 0 ? 1 : -1)) * Math.min(1, Math.abs(x) * 7), X = x * wide, Z = z * wide;
    out[j] = X * c + Z * s - r.side * k * w2; out[j + 1] = y + Math.max(0, r.wide) * k * .3 * w2; out[j + 2] = Z * c - X * s - r.back * k * w2;
  }
}

/** Two legs that put a foot down and leave it there. hip: height of the hips; wide: half the way between the legs; thigh, shin: lengths, the ankle at their end. */
export class Legs {
  constructor({ hip, wide, thigh, shin }) { this.o = { hip, wide, thigh, shin }; this.foot = [0, 1].map(() => ({ x: 0, y: 0, z: 0, fx: 0, fy: 0, fz: 0, t: 1, time: .26 })); this.drop = 0; this.first = true; this.angles = [0, 1].map(() => ({ thigh: 0, shin: 0, foot: 0, side: 0 })); }
  /** at: {x, y, z, ry}; r: the Robe stepped with the same place. Returns this; `drop` is how far the body comes down, `angles` go to `bendLeg`. */
  step(at, r, dt, ground) {
    const M = r.manner, { hip, thigh, shin } = this.o, wide = this.o.wide * (M?.wide ?? 1), high = M?.lift ?? 1, low = r.low + (M?.low ?? 0), s = Math.sin(at.ry), c = Math.cos(at.ry), v = r.speed, floor = (x, z) => ground ? ground(x, z) : at.y, run = clamp((v - 1.9) / 1.4, 0, 1), duty = .6 - run * .24 - clamp((v - 3.6) / 3.4, 0, 1) * .1, step = strideAt(v) * (M?.pace ?? 1), air = r.air, walks = r.stride > .25 && !air, place = (k, ahead) => { const w = (k ? -1 : 1) * wide; return [at.x + c * w + s * ahead, at.z - s * w + c * ahead]; };
    if (this.first || Math.hypot(at.x - this.lx, at.z - this.lz) > 1.5) { this.first = false; for (let k = 0; k < 2; k++) { const f = this.foot[k]; [f.x, f.z] = place(k, 0); f.y = floor(f.x, f.z); f.t = 1; f.swing = false; } } this.lx = at.x; this.lz = at.z;
    for (let k = 0; k < 2; k++) {
      const f = this.foot[k], p = (r.phase / (Math.PI * 2) + k * .5) % 1; let lift = 0;
      if (air) { f.swing = false; f.t = 1; const [x, z] = place(k, k ? -.16 : .2); f.x += (x - f.x) * ease(14, dt); f.z += (z - f.z) * ease(14, dt); f.y += (at.y + (k ? .1 : .2) - f.y) * ease(14, dt); f.x += at.x - (f.bx ?? at.x); f.z += at.z - (f.bz ?? at.z); }
      else if (walks) { const reach = step * 2 * duty / 2; if (p < duty) { if (f.swing || f.t < 1) { f.swing = false; f.t = 1; f.y = floor(f.x, f.z); } } else { if (!f.swing) { f.swing = true; f.fx = f.x; f.fz = f.z; f.fy = f.y; } const u = (p - duty) / (1 - duty), e = smooth(u), left = (1 - u) * (1 - duty) * step * 2, d = v > .1 ? 1 / v : 0, [x, z] = place(k, 0), tx = x + r.vx * d * (reach + left), tz = z + r.vz * d * (reach + left); f.x = f.fx + (tx - f.fx) * e; f.z = f.fz + (tz - f.fz) * e; lift = Math.sin(Math.PI * u) * (.09 + run * .16) * high; f.y = f.fy + (floor(tx, tz) - f.fy) * e + lift; } }
      else { // standing: a foot that is no longer under the body takes one small step
        const [x, z] = place(k, 0), o = this.foot[1 - k]; if (f.swing) { f.swing = false; f.t = 0; f.fx = f.x; f.fy = f.y; f.fz = f.z; } if (f.t >= 1 && o.t >= 1 && Math.hypot(x - f.x, z - f.z) > (v < .1 ? .06 : .14)) { f.t = 0; f.fx = f.x; f.fz = f.z; f.fy = f.y; }
        if (f.t < 1) { f.t = Math.min(1, f.t + dt / .24); const e = smooth(f.t); f.x = f.fx + (x - f.fx) * e; f.z = f.fz + (z - f.fz) * e; f.y = f.fy + (floor(x, z) - f.fy) * e + Math.sin(Math.PI * f.t) * .06; } else f.y = floor(f.x, f.z); }
      f.bx = at.x; f.bz = at.z; f.lift = lift;
    }
    // the body comes down as far as the longer leg needs
    const long = (thigh + shin) * .998, ankle = hip - thigh - shin; let need = 0; const L = this.foot.map((f, k) => { const dx = f.x - at.x, dz = f.z - at.z, z = dx * s + dz * c, x = dx * c - dz * s - (k ? -1 : 1) * wide, y = f.y - at.y + ankle; const h = Math.sqrt(Math.max(.05, long * long - Math.min(z * z, long * long * .5))); if (!f.lift) need = Math.max(need, hip - (y + h)); return { x, y, z }; });
    this.drop += (clamp(need, 0, .14) + low - this.drop) * ease(20, dt); const H = hip - this.drop;
    L.forEach((p, k) => { const a = this.angles[k], y = p.y - H, d = clamp(Math.hypot(p.z, y), Math.abs(thigh - shin) + .02, long), dir = Math.atan2(p.z, -y), b = Math.acos(clamp((thigh * thigh + d * d - shin * shin) / (2 * thigh * d), -1, 1)), g = Math.acos(clamp((shin * shin + d * d - thigh * thigh) / (2 * shin * d), -1, 1)); a.thigh = dir + b; a.shin = dir - g; a.side = p.x; const reachLeft = Math.hypot(p.z, y) - d; a.foot = this.foot[k].lift || air ? a.shin * .6 : reachLeft > .004 ? Math.min(0, a.shin) * .8 : 0; });
    return this;
  }
}
/** Bends the points of one leg drawn hanging straight down from its hip (y 0). rest, normals: as drawn. */
export function bendLeg(a, thigh, shin, rest, normal, out, outN) {
  const st = Math.sin(a.thigh), ct = Math.cos(a.thigh), ss = Math.sin(a.shin), cs = Math.cos(a.shin), sf = Math.sin(a.foot), cf = Math.cos(a.foot), ky = -ct * thigh, kz = st * thigh, ay = ky - cs * shin, az = kz + ss * shin, end = thigh + shin;
  for (let i = 0; i < rest.length; i += 3) {
    const x = rest[i], y = rest[i + 1], z = rest[i + 2], k = smooth(clamp((-y - thigh) / .12 + .5, 0, 1)), f = smooth(clamp((-y - end) / .05 + .9, 0, 1)), ty = y * ct + z * st, tz = -y * st + z * ct; // turned about the hip
    const Y = y + thigh, sy = ky + Y * cs + z * ss, sz = kz - Y * ss + z * cs, V = y + end, fy = ay + V * cf + z * sf, fz = az - V * sf + z * cf; let py = ty + (sy - ty) * k, pz = tz + (sz - tz) * k; py += (fy - py) * f; pz += (fz - pz) * f;
    out[i] = x + a.side * clamp(-y / end, 0, 1.1); out[i + 1] = py; out[i + 2] = pz;
    const n = a.thigh + (a.shin - a.thigh) * k + (a.foot - (a.thigh + (a.shin - a.thigh) * k)) * f, sn = Math.sin(n), cn = Math.cos(n), ny = normal[i + 1], nz = normal[i + 2]; outN[i] = normal[i]; outN[i + 1] = ny * cn + nz * sn; outN[i + 2] = -ny * sn + nz * cn;
  }
}
