// Walking and camera rules for Walk mode: plain numbers, no three.js, so they can be tested alone.
// Map frame: x east, y north. Yaw 0 looks north and the forward vector is (-sin yaw, cos yaw).

export const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));

/** Moves velocity v (m/s) towards the wanted one by the same share each second whatever the frame rate: quick to get going (9/s),
 *  quicker to stop (12/s, more from a sprint, and the last slow creep is cut), and barely steerable in the air (1.5/s).
 *  Walking and running both reach speed in about a third of a second and stand still again within a quarter. */
export function ease(v, wantX, wantY, dt, air = false) {
  const stop = !air && !wantX && !wantY, k = 1 - Math.exp(-(air ? 1.5 : stop ? Math.max(12, 4 * Math.hypot(v.x, v.y)) : 9) * dt);
  v.x += (wantX - v.x) * k; v.y += (wantY - v.y) * k;
  if (Math.hypot(wantX - v.x, wantY - v.y) < (stop ? .25 : .01)) { v.x = wantX; v.y = wantY; }
  return v;
}

/** A jump: up at 4.9 m/s, gravity 15 m/s², so about 0.8 m high and 0.65 s in the air. Returns the landing dip (m) once it lands, else 0. */
export function fall(body, ground, dt) {
  if (!body.air) return 0;
  body.vz -= 15 * dt; body.z += body.vz * dt;
  if (body.z > ground || body.vz > 0) return 0;
  const dip = Math.min(.16, -body.vz * .024); body.z = ground; body.vz = 0; body.air = false; return dip;
}

/** Walks p along v for dt. Short sub-steps never jump through a thin wall; a blocked step slides along whatever it met. */
export function walk(p, v, dt, blocked) {
  const far = Math.hypot(v.x, v.y) * dt, n = Math.ceil(far / .15); if (!n) return 0;
  const len = far / n, dir = Math.atan2(v.y, v.x), x0 = p.x, y0 = p.y;
  for (let i = 0; i < n; i++) for (const a of [0, .3, -.3, .6, -.6, .9, -.9, 1.2, -1.2, 1.45, -1.45]) {
    const l = len * Math.cos(a), x = p.x + Math.cos(dir + a) * l, y = p.y + Math.sin(dir + a) * l;
    if (!blocked(x, y)) { p.x = x; p.y = y; break; }
  }
  return Math.hypot(p.x - x0, p.y - y0);   // the ground really covered: feet turn by this, so they stand still against a wall
}

/** Two steps' length in metres at a speed: 1.4 m strolling, 3 m running. */
export const stride = speed => .72 + .42 * speed;

const THIGH = .43, SHIN = .45;
/** Joint angles (radians, + forward) for a phase in radians. `drop` is how far the hips sink so the lower foot stays on the ground. */
export function gait(phase, speed) {
  const go = Math.min(1, speed / .8), run = Math.min(1, Math.max(0, (speed - 2.2) / 2.6));
  const swing = go * Math.min(.78, Math.asin(Math.min(.95, stride(speed) / 4 / (THIGH + SHIN))));
  const leg = p => {
    const hip = swing * Math.sin(p) + run * .12, knee = go * (.06 + (.85 + .7 * run) * Math.max(0, Math.cos(p)) ** 1.5);
    return { hip, knee, ankle: Math.max(-.5, Math.min(.45, knee - hip)) , reach: THIGH * Math.cos(hip) + SHIN * Math.cos(hip - knee) };
  };
  const left = leg(phase), right = leg(phase + Math.PI);
  return { left, right, armL: -swing * .75 * Math.sin(phase), armR: swing * .75 * Math.sin(phase), elbow: .18 + go * .2 + run * 1.1,
    speed, twist: go * .06 * Math.sin(phase), lean: run * .14, drop: THIGH + SHIN - Math.max(left.reach, right.reach) };
}

/** The camera swings in behind someone who keeps walking and has left the view alone for a while; never while they look around. */
export function trail(yaw, face, dt, walkedMs, lookedMs) {
  return walkedMs < 650 || lookedMs < 1600 ? yaw : yaw + wrap(face - yaw) * Math.min(1, dt * 1.1);
}

/** Free share (0..1) of the line from the head to the camera; solid(x,y,z) says where a camera may not be. */
export function clearArm(from, to, solid) {
  const len = Math.hypot(to[0] - from[0], to[1] - from[1], to[2] - from[2]), n = Math.max(1, Math.ceil(len / .12));
  for (let i = 1; i <= n; i++) { const t = i / n; if (solid(from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, from[2] + (to[2] - from[2]) * t)) return Math.max(0, (i - 2) / n); }
  return 1;
}
