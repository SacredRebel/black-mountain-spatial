// Quaternions [x,y,z,w] and vectors in flat arrays: every function reads from (array, offset) and writes to (array, offset).
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v, smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
/** How much of a gap is closed in dt at this rate, the same at any frame rate. */
export const ease = (rate, dt) => 1 - Math.exp(-rate * dt);
export function qmul(o, i, a, j, b, k) {
  const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
/** conj(a) * b */
export function qimul(o, i, a, j, b, k) {
  const ax = -a[j], ay = -a[j + 1], az = -a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
/** a * conj(b) */
export function qmuli(o, i, a, j, b, k) {
  const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = -b[k], by = -b[k + 1], bz = -b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
export function qrot(o, i, q, j, x, y, z) {
  const qx = q[j], qy = q[j + 1], qz = q[j + 2], qw = q[j + 3], tx = 2 * (qy * z - qz * y), ty = 2 * (qz * x - qx * z), tz = 2 * (qx * y - qy * x);
  o[i] = x + qw * tx + qy * tz - qz * ty; o[i + 1] = y + qw * ty + qz * tx - qx * tz; o[i + 2] = z + qw * tz + qx * ty - qy * tx;
}
/** The short way from a to b by t, normalized. */
export function qlerp(o, i, a, j, b, k, t) {
  const s = a[j] * b[k] + a[j + 1] * b[k + 1] + a[j + 2] * b[k + 2] + a[j + 3] * b[k + 3] < 0 ? -t : t, r = 1 - t;
  const x = a[j] * r + b[k] * s, y = a[j + 1] * r + b[k + 1] * s, z = a[j + 2] * r + b[k + 2] * s, w = a[j + 3] * r + b[k + 3] * s, l = 1 / (Math.sqrt(x * x + y * y + z * z + w * w) || 1);
  o[i] = x * l; o[i + 1] = y * l; o[i + 2] = z * l; o[i + 3] = w * l;
}
/** The smallest turn that takes direction a to direction b (both of length 1). */
export function qfrom(o, i, ax, ay, az, bx, by, bz) {
  let x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx, w = 1 + ax * bx + ay * by + az * bz;
  if (w < 1e-6) { if (Math.abs(ax) > Math.abs(az)) { x = -ay; y = ax; z = 0; } else { x = 0; y = -az; z = ay; } w = 0; }
  const l = 1 / Math.hypot(x, y, z, w); o[i] = x * l; o[i + 1] = y * l; o[i + 2] = z * l; o[i + 3] = w * l;
}
export function qaxis(o, i, x, y, z, angle) { const s = Math.sin(angle / 2); o[i] = x * s; o[i + 1] = y * s; o[i + 2] = z * s; o[i + 3] = Math.cos(angle / 2); }
/** A turn as axis times angle, always the short way. */
export function qlog(o, i, q, j) {
  const s = q[j + 3] < 0 ? -1 : 1, x = q[j] * s, y = q[j + 1] * s, z = q[j + 2] * s, l = Math.sqrt(x * x + y * y + z * z), k = l < 1e-8 ? 2 : 2 * Math.atan2(l, q[j + 3] * s) / l;
  o[i] = x * k; o[i + 1] = y * k; o[i + 2] = z * k;
}
export function qexp(o, i, x, y, z) { const a = Math.sqrt(x * x + y * y + z * z), k = a < 1e-8 ? .5 : Math.sin(a / 2) / a; o[i] = x * k; o[i + 1] = y * k; o[i + 2] = z * k; o[i + 3] = a < 1e-8 ? 1 : Math.cos(a / 2); }
/** The turn about the upright axis inside q. */
export const yawOf = (q, j = 0) => 2 * Math.atan2(q[j + 1], q[j + 3]);
