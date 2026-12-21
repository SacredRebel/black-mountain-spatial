// The ground, plants, trees, light and sky around someone who walks: dry Upper Ojai hills late in the day.
// Pictures only. Heights, vegetation record and tree positions come from the map; everything here is made in code.
// Everything is drawn from a few instanced meshes that travel with the walker, and only in Walk mode.

const rand = (x, y, k = 0) => { let n = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(k + 1, 1274126177); n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
const mod = (a, n) => ((a % n) + n) % n;

/** Grey noise that repeats without a seam: r fine grain, g soft patches. */
function noiseTexture(THREE, px = 256) {
  const data = new Uint8Array(px * px * 4);
  const field = (x, y, cells, k) => { const u = x / px * cells, v = y / px * cells, i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, a = f * f * (3 - 2 * f), b = g * g * (3 - 2 * g), r = (p, q) => rand(mod(p, cells), mod(q, cells), k);
    return (r(i, j) * (1 - a) + r(i + 1, j) * a) * (1 - b) + (r(i, j + 1) * (1 - a) + r(i + 1, j + 1) * a) * b; };
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) { const o = (y * px + x) * 4;
    data[o] = 255 * (field(x, y, 128, 1) * .45 + field(x, y, 64, 2) * .35 + field(x, y, 24, 3) * .2);
    data[o + 1] = 255 * (field(x, y, 6, 4) * .55 + field(x, y, 13, 5) * .3 + field(x, y, 31, 6) * .15); data[o + 3] = 255; }
  const t = new THREE.DataTexture(data, px, px); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

function geometry(THREE, tri) {   // tri: list of [x,y,z, nx,ny,nz, r,g,b] vertices, three per triangle
  const g = new THREE.BufferGeometry(), pick = (a, n) => new THREE.Float32BufferAttribute(tri.flatMap(v => v.slice(a, a + n)), n);
  g.setAttribute('position', pick(0, 3)); g.setAttribute('normal', pick(3, 3)); g.setAttribute('color', pick(6, 3)); return g;
}
const unit = v => { const l = Math.hypot(...v) || 1; return v.map(c => c / l); };

/** A tuft of dry grass: narrow bent blades, pale at the tips, lit as if they stood on flat ground. */
function tuft(THREE, blades, spread, seed) {
  const t = [];
  for (let i = 0; i < blades; i++) { const r = k => rand(i, seed, k), a = r(1) * 6.283, d = Math.sqrt(r(2)) * spread, x = Math.cos(a) * d, z = Math.sin(a) * d, h = .55 + r(3) * .55, w = .011 + r(4) * .009, b = r(5) * 6.283, lean = .1 + r(6) * .34, c = Math.cos(b), s = Math.sin(b), g = .8 + r(7) * .35;
    const n = [c * .25, 1, s * .25], low = [.44 * g, .38 * g, .25 * g], tip = [1.08 * g, 1 * g, .78 * g], mid = [.86 * g, .78 * g, .55 * g];
    const p0 = [x - s * w, -.06, z + c * w], p1 = [x + s * w, -.06, z - c * w], m0 = [x + c * lean * .3 * h - s * w * .7, h * .55, z + s * lean * .3 * h + c * w * .7], m1 = [x + c * lean * .3 * h + s * w * .7, h * .55, z + s * lean * .3 * h - c * w * .7], top = [x + c * lean * h, h, z + s * lean * h];
    t.push([...p0, ...n, ...low], [...p1, ...n, ...low], [...m0, ...n, ...mid], [...p1, ...n, ...low], [...m1, ...n, ...mid], [...m0, ...n, ...mid], [...m0, ...n, ...mid], [...m1, ...n, ...mid], [...top, ...n, ...tip]); }
  return geometry(THREE, t);
}
/** A small leaf shape folded along its middle: two triangles. */
function leaf(t, p, n, size, spin, col) {
  const a = Math.abs(n[1]) < .9 ? [0, 1, 0] : [1, 0, 0], u = unit([a[1] * n[2] - a[2] * n[1], a[2] * n[0] - a[0] * n[2], a[0] * n[1] - a[1] * n[0]]), v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
  const c = Math.cos(spin), s = Math.sin(spin), e = u.map((q, i) => q * c + v[i] * s), f = u.map((q, i) => v[i] * c - q * s), at = (l, w, up) => p.map((q, i) => q + e[i] * l * size + f[i] * w * size + n[i] * up * size);
  const A = at(-.5, 0, 0), B = at(.5, 0, -.12), L = at(0, .27, .1), R = at(0, -.27, .1);
  for (const q of [A, L, B, A, B, R]) t.push([...q, ...n, ...col]);
}
/** A shrub (coyote brush, sage): a low heap of small leaves around a dark inside, about 1 m across. */
function shrub(THREE, leaves, seed) {
  const t = [], ico = new THREE.IcosahedronGeometry(1, 1).toNonIndexed().attributes.position;
  for (let i = 0; i < ico.count; i++) { const v = [ico.getX(i), ico.getY(i), ico.getZ(i)]; t.push([v[0] * .4, .27 + v[1] * .32, v[2] * .4, ...v, .3, .3, .24]); }
  for (let i = 0; i < leaves; i++) { const r = k => rand(i, seed, k), a = r(1) * 6.283, y = r(2) * 1.15 - .2, q = Math.sqrt(Math.max(0, 1 - y * y)), n = unit([Math.cos(a) * q, y + .15, Math.sin(a) * q]), d = .82 + r(3) * .3, k = .62 + Math.max(0, y) * .5 + r(6) * .2;
    leaf(t, [n[0] * .5 * d, .28 + y * .42 * d, n[2] * .5 * d], unit(n.map((c, j) => c + (r(7 + j) - .5) * .9)), .11 + r(4) * .08, r(5) * 6.283, [k, k, k * .92]); }
  return geometry(THREE, t);
}
function stone(THREE, seed) {
  const p = new THREE.IcosahedronGeometry(1, 1).toNonIndexed().attributes.position, t = [];
  for (let i = 0; i < p.count; i += 3) { const v = [0, 1, 2].map(k => { const q = [p.getX(i + k), p.getY(i + k), p.getZ(i + k)], d = .72 + rand(Math.round(q[0] * 50), Math.round(q[1] * 50) + Math.round(q[2] * 50) * 131, seed) * .5; return [q[0] * d, q[1] * d * .62, q[2] * d]; });
    for (const q of v) { const k = .72 + q[1] * .4; t.push([...q, ...unit([q[0], q[1] * 1.6, q[2]]), k, k * .97, k * .9]); } }
  return geometry(THREE, t);
}

/** A California live oak: short trunk, spreading limbs, a wide crown of clumps with a clear underside. Unit: metres, crown radius about 4.6. */
function oakParts(THREE, seed, cards) {
  const wood = [], r = (i, k) => rand(i, seed, k), clumps = [];
  const tube = (pts, radii, sides = 7) => { const ring = pts.map((p, i) => { const q = pts[Math.min(i + 1, pts.length - 1)], o = pts[Math.max(i - 1, 0)], d = unit(q.map((c, k) => c - o[k])), a = Math.abs(d[1]) > .8 ? [1, 0, 0] : [0, 1, 0], u = unit([a[1] * d[2] - a[2] * d[1], a[2] * d[0] - a[0] * d[2], a[0] * d[1] - a[1] * d[0]]), v = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]];
      return Array.from({ length: sides }, (_, s) => { const an = s / sides * 6.283, n = u.map((c, k) => c * Math.cos(an) + v[k] * Math.sin(an)), g = .75 + rand(s, i, seed) * .4; return [...p.map((c, k) => c + n[k] * radii[i] * (.9 + rand(s, i + 9, seed) * .2)), ...n, g, g * .97, g * .92]; }); });
    for (let i = 0; i < ring.length - 1; i++) for (let s = 0; s < sides; s++) { const a = ring[i][s], b = ring[i][(s + 1) % sides], c = ring[i + 1][s], d = ring[i + 1][(s + 1) % sides]; wood.push(a, b, c, b, d, c); } };
  const lean = [(r(0, 1) - .5) * .7, (r(0, 2) - .5) * .7], fork = [lean[0], 1.9, lean[1]];
  tube([[0, -.5, 0], [0, .12, 0], [lean[0] * .4, 1, lean[1] * .4], fork], [.62, .46, .34, .33], 9);
  const limbs = 6;
  for (let i = 0; i < limbs; i++) { const a = (i + r(i, 3) * .6) / limbs * 6.283, l = 2.6 + r(i, 4) * .9, end = [fork[0] + Math.cos(a) * l, 3.9 + r(i, 5) * .8, fork[2] + Math.sin(a) * l];
    tube([fork.map((c, k) => k === 1 ? c - .15 : c), [fork[0] + Math.cos(a + .15) * l * .45, 2.9 + r(i, 6) * .3, fork[2] + Math.sin(a + .15) * l * .45], end], [.21, .14, .06], 6); clumps.push([end[0], end[1] + .55, end[2], 1.75 + r(i, 7) * .4]); }
  tube([fork, [fork[0] * .6, 3.5, fork[2] * .6], [0, 4.9, 0]], [.24, .15, .06], 6);
  for (let i = 0; i < 4; i++) { const a = i * 1.571 + r(i, 8), d = i ? 1.3 : .2; clumps.push([Math.cos(a) * d, 5.7 + r(i, 9) * .5, Math.sin(a) * d, 1.8 + r(i, 10) * .3]); }
  const crown = [], pos = [], nor = [], uv = [], col = [], ico = new THREE.IcosahedronGeometry(1, 1).toNonIndexed().attributes.position;
  const shade = (x, y, z) => .34 + .5 * Math.min(1, Math.max(0, (y - 3) / 3.6)) + .22 * Math.min(1, Math.hypot(x, z) / 4.6);
  for (const [cx, cy, cz, cr] of clumps) for (let i = 0; i < ico.count; i++) { const n = [ico.getX(i), ico.getY(i), ico.getZ(i)], p = [cx + n[0] * cr * .7, cy + n[1] * cr * .52, cz + n[2] * cr * .7], k = shade(...p) * (.42 + rand(Math.round(n[0] * 9), Math.round(n[1] * 9), Math.round(n[2] * 9)) * .22); crown.push([...p, ...n, k, k, k * .9]); }
  // sprigs on the clumps' outside only; the dark inside is the solid above, so few cards look full
  for (let i = 0; i < cards; i++) { const [cx, cy, cz, cr] = clumps[i % clumps.length], m = Math.floor(i / clumps.length), a = m * 2.39996 + r(i, 11) * .5, y = .98 - 1.6 * (m + r(i, 12)) / (cards / clumps.length), q = Math.sqrt(Math.max(0, 1 - y * y)), n = [Math.cos(a) * q, y, Math.sin(a) * q], d = .8 + r(i, 13) * .28;
    const p = [cx + n[0] * cr * d, cy + n[1] * cr * .78 * d, cz + n[2] * cr * d]; if (clumps.some(([x, yy, z, R], j) => j !== i % clumps.length && Math.hypot(p[0] - x, (p[1] - yy) * 1.28, p[2] - z) < R * .62)) continue;
    const face = unit(n.map((c, k) => c + (r(i, 14 + k) - .5) * 1.1)), up = unit([r(i, 17) - .5, 1, r(i, 18) - .5]), u = unit([up[1] * face[2] - up[2] * face[1], up[2] * face[0] - up[0] * face[2], up[0] * face[1] - up[1] * face[0]]), v = [face[1] * u[2] - face[2] * u[1], face[2] * u[0] - face[0] * u[2], face[0] * u[1] - face[1] * u[0]];
    const s = .5 + r(i, 19) * .2, out = unit([p[0] * .5 + n[0], (p[1] - 4) * .6 + n[1] + .35, p[2] * .5 + n[2]]), k = shade(...p) * (.85 + r(i, 20) * .35);
    for (const [e, f] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) { pos.push(...p.map((c, j) => c + u[j] * e * s + v[j] * f * s)); nor.push(...out); uv.push(e * .5 + .5, f * .5 + .5); col.push(k, k, k * .9); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  return { wood: geometry(THREE, wood), inside: geometry(THREE, crown), leaves: g };
}
/** The far tree: the same silhouette from lumps only. */
function farOak(THREE, seed) {
  const t = [], ico = new THREE.IcosahedronGeometry(1, 1).toNonIndexed().attributes.position;
  for (let c = 0; c < 4; c++) { const a = c * 2.1 + seed, d = c ? 2.1 : 0, x = Math.cos(a) * d, z = Math.sin(a) * d, y = c ? 4.4 : 5.4, R = c ? 2.6 : 2.7;
    for (let i = 0; i < ico.count; i++) { const n = [ico.getX(i), ico.getY(i), ico.getZ(i)], w = .84 + rand(Math.round(n[0] * 40), Math.round(n[1] * 40) + 97 * Math.round(n[2] * 40), c + seed) * .3, p = [x + n[0] * R * w, y + n[1] * R * .68 * w, z + n[2] * R * w], k = .4 + .55 * Math.min(1, Math.max(0, (p[1] - 2.8) / 4)); t.push([...p, ...n, k, k, k * .9]); } }
  for (let s = 0; s < 5; s++) { const a = s * 1.2566, b = a + 1.2566, q = (an, h, w) => [Math.cos(an) * w, h, Math.sin(an) * w, Math.cos(an), 0, Math.sin(an), .5, .42, .34]; t.push(q(a, -.4, .42), q(b, -.4, .42), q(a, 3.4, .28), q(b, -.4, .42), q(b, 3.4, .28), q(a, 3.4, .28)); }
  return geometry(THREE, t);
}
/** A sprig of small oak leaves, many to a card, drawn once. */
function sprigTexture(THREE) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); x.translate(128, 128);
  for (let i = 0; i < 95; i++) { const a = rand(i, 1) * 6.283, d = Math.sqrt(rand(i, 2)) * 106, l = 15 + rand(i, 3) * 11, g = 150 + rand(i, 4) * 105; x.save(); x.translate(Math.cos(a) * d, Math.sin(a) * d); x.rotate(rand(i, 5) * 6.283);
    x.fillStyle = `rgb(${g * .93},${g},${g * .74})`; x.beginPath(); x.moveTo(-l, 0); x.bezierCurveTo(-l * .4, -l * .62, l * .5, -l * .55, l, 0); x.bezierCurveTo(l * .5, l * .55, -l * .4, l * .62, -l, 0); x.fill(); x.strokeStyle = 'rgba(60,70,30,.35)'; x.lineWidth = 1.4; x.beginPath(); x.moveTo(-l, 0); x.lineTo(l, 0); x.stroke(); x.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

/**
 * host: {THREE, scene, camera, renderer, sun, sky, heightAt(x,y), S(x,y), terrainMaterial, terrain, trees, treeHidden(i), hideFar(i,on), bare(x,y), compact}
 * Returns {setActive(on), update(x, y, z, dt), refresh(), trunk(x, y), terrainPatch(shader), planting(list)}.
 */
export function createNature(host) {
  const { THREE, scene, S, heightAt, compact } = host, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const U = { uTime: { value: 0 }, uEye: { value: new THREE.Vector3(0, -1e6, 0) }, uWalk: { value: 0 }, uGrain: { value: noiseTexture(THREE) } };
  const root = new THREE.Group(); root.visible = false; scene.add(root);
  const breeze = still ? 0 : 1;

  // plants shrink into the ground towards the edge of their field, so nothing pops up in front of the walker
  const plant = (options, radius, bend, tag, solid = false, push = 0) => { const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: solid ? THREE.FrontSide : THREE.DoubleSide, ...options });
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U);
      sh.vertexShader = 'uniform float uTime;uniform vec3 uEye;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec3 c=instanceMatrix[3].xyz; ${radius ? `transformed*=1.-smoothstep(${(radius * .72).toFixed(1)},${radius.toFixed(1)},distance(c.xz,uEye.xz));` : ''}
  float w=sin(uTime*1.5+c.x*.21+c.z*.17)+.5*sin(uTime*3.3+c.x*.9${bend < .05 ? '+position.x*1.7+position.z*1.3' : ''}); float b=${bend.toFixed(3)}*max(0.,position.y)*position.y*w*${breeze.toFixed(1)}; transformed.x+=b; transformed.z+=b*.45;${push ? `
  vec2 dp=c.xz-uEye.xz; float dd=length(dp)+1e-4, pk=(1.-smoothstep(.15,1.1,dd))*${push.toFixed(2)}*max(0.,position.y); vec3 ld=vec3(dp.x/dd,0.,dp.y/dd)*mat3(instanceMatrix); transformed.xz+=ld.xz*pk; transformed.y-=pk*.4;` : ''} }`);   // the walker's legs part the grass
      if (!solid) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize(vNormal);'); };   // both sides of a blade take the light of its upper side
    m.customProgramCacheKey = () => 'plant' + tag; return m; };

  // ---- fields: a square of cells that wraps around the walker; only cells that changed are written again
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), P = new THREE.Vector3(), K = new THREE.Vector3(), C = new THREE.Color(), fields = [];
  function field({ geo, material, cell, radius, keep, size, colour, seed, shadow = false }) {
    const n = Math.ceil(radius * 2 / cell), few = n < 40, mesh = new THREE.InstancedMesh(geo, material, n * n), at = new Int32Array(n * n * 2).fill(1 << 30); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.castShadow = shadow; root.add(mesh);
    mesh.setColorAt(0, C.set('#fff')); let lx = null, ly = null;
    const f = { reset() { at.fill(1 << 30); lx = null; }, update(x, y, budget = 1e9) { const cx = Math.floor(x / cell), cy = Math.floor(y / cell); if (cx === lx && cy === ly) return 0; lx = cx; ly = cy; let changed = few, count = 0, wrote = 0;
      // past the budget the rest is planted on the next frames
      cells: for (let j = cy - (n >> 1); j < cy - (n >> 1) + n; j++) for (let i = cx - (n >> 1); i < cx - (n >> 1) + n; i++) { let k = mod(j, n) * n + mod(i, n); if (!few) { if (at[k * 2] === i && at[k * 2 + 1] === j) continue; if (wrote >= budget) { lx = null; break cells; } at[k * 2] = i; at[k * 2 + 1] = j; changed = true; }
        wrote++; const px = (i + rand(i, j, seed)) * cell, py = (j + rand(i, j, seed + 1)) * cell, on = rand(i, j, seed + 2) < keep(px, py) && !host.bare(px, py); if (few) { if (!on) continue; k = count++; }   // sparse fields are packed, so empty cells cost nothing
        const s = on ? size(i, j) : 0, [sx, sz] = S(px, py);
        M4.compose(P.set(sx, on ? heightAt(px, py) : -9999, sz), Q.setFromAxisAngle(Y, rand(i, j, seed + 3) * 6.283), K.set(s, s * (.8 + rand(i, j, seed + 4) * .45), s)); mesh.setMatrixAt(k, M4); if (on) mesh.setColorAt(k, colour(C, px, py, rand(i, j, seed + 5))); }
      if (few) mesh.count = count;
      if (changed) { mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true; } return wrote; } };
    fields.push(f); return f;
  }
  const patch = (x, y) => { const f = (a, b) => rand(a, b, 77), u = x / 19, v = y / 19, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j; return (f(i, j) * (1 - a) + f(i + 1, j) * a) * (1 - b) + (f(i, j + 1) * (1 - a) + f(i + 1, j + 1) * a) * b; };
  const straw = (c, x, y, k) => { const p = patch(x, y); return c.setRGB(.60 + k * .10 - p * .06, .47 + k * .08 - p * .01, .235 + k * .05 - p * .03); };
  { const near = compact ? 9 : 14, far = compact ? 28 : 46;
    field({ geo: tuft(THREE, 10, .24, 1), material: plant({}, near, .07, 'g1', false, 1.6), cell: compact ? .5 : .44, radius: near, keep: (x, y) => .5 + patch(x, y) * .5, size: (i, j) => .3 + rand(i, j, 21) * .3, colour: straw, seed: 1 });
    field({ geo: tuft(THREE, 10, .5, 2), material: plant({}, far, .05, 'g2', false, 1.1), cell: compact ? 1.1 : 1, radius: far, keep: (x, y) => .45 + patch(x, y) * .55, size: (i, j) => .5 + rand(i, j, 22) * .35, colour: straw, seed: 11 });
    field({ geo: stone(THREE, 3), material: plant({}, 45, 0, 'st', true), cell: 5.5, radius: 45, keep: () => .3, size: (i, j) => .06 + rand(i, j, 23) ** 4 * .42, colour: (c, x, y, k) => c.setRGB(.5 + k * .12, .46 + k * .1, .39 + k * .08), seed: 31, shadow: true });
    field({ geo: shrub(THREE, compact ? 90 : 150, 5), material: plant({}, compact ? 60 : 95, .012, 'sh', false, .12), cell: 8.5, radius: compact ? 60 : 95, keep: (x, y) => patch(x + 400, y) > .55 ? .55 : .1, size: (i, j) => .75 + rand(i, j, 24) * .9, colour: (c, x, y, k) => k > .6 ? c.setRGB(.30, .33, .20) : c.setRGB(.24 + k * .06, .27 + k * .05, .12), seed: 41, shadow: true }); }

  // ---- trees: full near the walker, lumps further out, the map's own blocks beyond
  const leafMat = plant({ map: sprigTexture(THREE), alphaTest: .42 }, 0, .0016, 'leaf'), solidMat = plant({}, 0, .0016, 'in', true), woodMat = plant({}, 0, .0004, 'wood', true), farMat = plant({}, 0, .0008, 'far', true);
  const nearMax = compact ? 10 : 26, midMax = compact ? 160 : 380, R1 = compact ? 55 : 85, R2 = compact ? 380 : 650, tiers = [];
  for (let v = 0; v < (compact ? 1 : 2); v++) { const parts = oakParts(THREE, 7 + v * 5, compact ? 420 : 780); tiers.push([[parts.wood, woodMat], [parts.inside, solidMat], [parts.leaves, leafMat]].map(([g, m]) => { const mesh = new THREE.InstancedMesh(g, m, nearMax); mesh.count = 0; mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; mesh.setColorAt(0, C.set('#fff')); root.add(mesh); return mesh; })); }
  const midMesh = new THREE.InstancedMesh(farOak(THREE, 1), farMat, midMax); midMesh.count = 0; midMesh.frustumCulled = false; midMesh.setColorAt(0, C.set('#fff')); root.add(midMesh);
  const chapMesh = new THREE.InstancedMesh(shrub(THREE, compact ? 120 : 220, 9), plant({}, 0, .008, 'chap'), compact ? 60 : 160); chapMesh.count = 0; chapMesh.frustumCulled = false; chapMesh.castShadow = chapMesh.receiveShadow = true; chapMesh.setColorAt(0, C.set('#fff')); root.add(chapMesh);
  let planted = [], swapped = [], trunks = [], tx = null, ty = null;
  const treeSize = t => Math.max(.82, t.s), tint = (t, c) => { const k = rand(Math.round(t.x), Math.round(t.y), 3); return t.v === 'riparian' ? c.setRGB(.27 + k * .07, .33 + k * .07, .16) : t.v === 'olive' ? c.setRGB(.42, .45, .33) : c.setRGB(.20 + k * .05, .235 + k * .05, .125 + k * .03); };
  function placeTrees(x, y) {
    tx = x; ty = y; for (const i of swapped) host.hideFar(i, false); swapped = []; trunks = [];
    const list = []; host.trees.forEach((t, i) => { const d = Math.hypot(t.x - x, t.y - y); if (d < R2 && !host.treeHidden(i)) list.push([d, t, i]); });
    for (const t of planted) { const d = Math.hypot(t.x - x, t.y - y); if (d < R2 && host.plantingOn()) list.push([d, t, -1]); }
    list.sort((a, b) => a[0] - b[0]); const used = tiers.map(() => 0); let near = 0, mid = 0, chap = 0;
    for (const [d, t, i] of list) { const s = treeSize(t), [sx, sz] = S(t.x, t.y), a = rand(Math.round(t.x), Math.round(t.y)) * 6.283; P.set(sx, heightAt(t.x, t.y) - .05, sz); Q.setFromAxisAngle(Y, a);
      if (t.v === 'chaparral') { if (d > 200 || chap >= chapMesh.instanceMatrix.count) continue; M4.compose(P, Q, K.set(3.1 * t.s, 2.6 * t.s, 3.1 * t.s)); chapMesh.setMatrixAt(chap, M4); chapMesh.setColorAt(chap++, C.setRGB(.27, .28, .15)); }
      else { const tall = t.v === 'riparian' ? 1.25 : 1, wide = t.v === 'riparian' ? .82 : 1; M4.compose(P, Q, K.set(s * wide, s * tall, s * wide));
        if (d < R1 && near < nearMax) { const k = near++ % tiers.length; for (const m of tiers[k]) { m.setMatrixAt(used[k], M4); m.setColorAt(used[k], m === tiers[k][0] ? C.setRGB(.33, .27, .2) : tint(t, C)); } used[k]++; trunks.push([t.x, t.y, .42 * s + .3]); }
        else if (mid < midMax) { midMesh.setMatrixAt(mid, M4); midMesh.setColorAt(mid++, tint(t, C)); } else continue; }
      if (i >= 0) { host.hideFar(i, true); swapped.push(i); } }
    tiers.forEach((ms, k) => { for (const m of ms) { m.count = used[k]; m.instanceMatrix.needsUpdate = m.instanceColor.needsUpdate = true; } });
    midMesh.count = mid; chapMesh.count = chap; for (const m of [midMesh, chapMesh]) m.instanceMatrix.needsUpdate = m.instanceColor.needsUpdate = true; host.farChanged();
  }

  // ---- light: a low sun from the west, one shadow square that travels with the walker, and a sky that ends in the haze
  const sunDir = new THREE.Vector3(-.80, .47, -.42).normalize(), HAZE = new THREE.Color('#dccdb0'), sun = host.sun, hemi = host.hemi, fly = { pos: sun.position.clone(), color: sun.color.clone(), intensity: sun.intensity, sky: hemi.color.clone(), ground: hemi.groundColor.clone(), hemi: hemi.intensity, fog: scene.fog.color.clone() };
  const span = compact ? 22 : 30, map = compact ? 1024 : 1536; scene.add(sun.target);
  Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 260 }); sun.shadow.mapSize.set(map, map); sun.shadow.bias = -.00025; sun.shadow.normalBias = .04; sun.shadow.autoUpdate = false;
  // the sun always casts: switching that on at the first step recompiled every lit shader (a 1 s freeze). From the air the map is redrawn once with nothing in reach, so it shades nothing.
  sun.castShadow = true;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(19000, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { uSun: { value: sunDir }, uHaze: { value: HAZE }, uTime: U.uTime, uGrain: U.uGrain },
    vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 d; uniform vec3 uSun,uHaze; uniform float uTime; uniform sampler2D uGrain;
void main(){ vec3 n=normalize(d); float h=max(0.,n.y), s=max(0.,dot(n,uSun));
  vec3 c=mix(uHaze,vec3(.50,.62,.72),smoothstep(.0,.22,h)); c=mix(c,vec3(.17,.33,.55),smoothstep(.12,.85,h));
  vec2 q=n.xz/(h+.12); float a=texture2D(uGrain,q*.055+uTime*.0004).g*.62+texture2D(uGrain,q*.17-uTime*.0003).g*.38; float cl=smoothstep(.52,.74,a)*smoothstep(.03,.2,h)*.55; c=mix(c,vec3(.98,.90,.78),cl);
  c+=vec3(1.,.72,.38)*(pow(s,5.)*.16+pow(s,60.)*.28)*smoothstep(.0,.12,h+.03)+vec3(1.,.9,.7)*smoothstep(.9992,.9996,s)*3.;
  gl_FragColor=vec4(c,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); dome.visible = false; dome.renderOrder = -1; scene.add(dome);
  const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), sunDir).normalize(), up = new THREE.Vector3().crossVectors(sunDir, right);
  let turn = 0, active = false;
  function light(on) {
    dome.visible = on; host.sky.visible = !on; sun.shadow.needsUpdate = true; U.uWalk.value = on ? 1 : 0;
    sun.color.set(on ? '#ffd9a3' : fly.color); sun.intensity = on ? 3.2 : fly.intensity; hemi.color.set(on ? '#c6d6e6' : fly.sky); hemi.groundColor.set(on ? '#a08762' : fly.ground); hemi.intensity = on ? 2.3 : fly.hemi;
    scene.fog.color.copy(on ? HAZE : fly.fog); if (!on) { sun.position.copy(fly.pos); sun.target.position.set(0, 0, 0); sun.target.updateMatrixWorld(); }
  }
  return {
    root, planting(list) { planted = list; },
    setActive(on) { if (on === active) return; active = on; root.visible = on; light(on); if (!on) { for (const i of swapped) host.hideFar(i, false); swapped = []; trunks = []; host.farChanged(); } tx = null; },
    /** After a phase change: other buildings, other hidden trees. */
    refresh() { swapped = []; tx = null; for (const f of fields) f.reset(); },
    trunk(x, y) { for (const [a, b, r] of trunks) if (Math.abs(x - a) < r && Math.hypot(x - a, y - b) < r) return true; return false; },
    update(x, y, z, dt) {
      if (!active) return; if (!host.still) U.uTime.value += dt; const [sx, sz] = S(x, y); U.uEye.value.set(sx, z, sz); let work = 2500; for (const f of fields) if (work > 0) work -= f.update(x, y, work);   // a fresh field is planted over a few frames, not in one long one if (tx === null || Math.hypot(x - tx, y - ty) > 9) placeTrees(x, y);
      // the shadow square moves in whole texels, otherwise every edge would crawl
      const px = span * 2 / map, c = P.set(sx, z, sz), a = Math.round(c.dot(right) / px) * px, b = Math.round(c.dot(up) / px) * px, along = c.dot(sunDir);
      if (turn++ % 2 === 0) { sun.target.position.copy(right).multiplyScalar(a).addScaledVector(up, b).addScaledVector(sunDir, along); sun.position.copy(sun.target.position).addScaledVector(sunDir, 130); sun.target.updateMatrixWorld(); sun.shadow.needsUpdate = true; }
      dome.position.set(sx, z, sz);
    },
    /** Grain and dry colours on the ground near the walker; the recorded picture stays what it is further out and from the air. */
    terrainPatch(sh) {
      Object.assign(sh.uniforms, U); sh.vertexShader = 'varying vec3 vGround;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvGround=position;');
      sh.fragmentShader = 'varying vec3 vGround;uniform vec3 uEye;uniform float uWalk;uniform sampler2D uGrain;\n' + sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
if(uWalk>.5){ float d=distance(vGround.xz,uEye.xz), near=1.-smoothstep(60.,420.,d), close=1.-smoothstep(12.,60.,d);
  float a=texture2D(uGrain,vGround.xz*.019).g, b=texture2D(uGrain,vGround.xz*.13).g, c=texture2D(uGrain,vGround.xz*.55).r, f=texture2D(uGrain,vGround.xz*1.9).r;
  float t=clamp(a*.75+b*.55-.15,0.,1.); vec3 dry=mix(vec3(.31,.215,.095),vec3(.50,.375,.18),t); dry=mix(dry,vec3(.30,.215,.125),smoothstep(.56,.72,b)*.6);
  float l=dot(diffuseColor.rgb,vec3(.3,.6,.1)); diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.05,.93,.82),dry*(.72+l*1.1),near*.86);
  diffuseColor.rgb*=1.+(c-.5)*.55*near+(f-.5)*.8*close; }`);
    },
    /** Drives on foot: gravel, two worn wheel tracks and an edge that frays into the grass. */
    gravelPatch(sh) {
      Object.assign(sh.uniforms, U); sh.vertexShader = 'varying vec3 vGround;varying float vSide;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvGround=position;vSide=uv.x;');
      sh.fragmentShader = 'varying vec3 vGround;varying float vSide;uniform vec3 uEye;uniform float uWalk;uniform sampler2D uGrain;\n' + sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
if(uWalk>.5){ float close=1.-smoothstep(12.,70.,distance(vGround.xz,uEye.xz)), a=texture2D(uGrain,vGround.xz*.11).g, c=texture2D(uGrain,vGround.xz*.6).r, f=texture2D(uGrain,vGround.xz*2.1).r, s=abs(vSide);
  if(s>.80+a*.3-(c-.5)*.3) discard;
  float track=1.-smoothstep(.06,.24,abs(s-.36-(a-.5)*.12)); diffuseColor.rgb=mix(vec3(.40,.31,.19),vec3(.55,.45,.31),clamp(track*.8+a*.35,0.,1.)); diffuseColor.rgb*=1.+(c-.5)*.35+(f-.5)*.75*close; }`);
    },
  };
}
