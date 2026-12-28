// A closer look at one place: the retreat and wellness bench (territory C) as someone on foot sees it.
// Concept pictures laid over the same recorded buildings: ids, positions, sizes, phases and labels stay in twin.json and are only read.
// Local frame of a building: x along its length, y up from its pad, +z out of its front door.
import { BENCH, FLOOR, FORECOURT, LODGE, POOL, SPA, decksOf, pathLines } from './retreat-plan.mjs';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const T = .25;
const random = (i, k) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
/** Middles of equal pieces between a and b, each about `want` long. */
const spread = (a, b, want) => { const n = Math.max(1, Math.round((b - a) / want)), g = (b - a) / n; return Array.from({ length: n }, (_, i) => a + g * (i + .5)); };

function textures(THREE) {
  const make = (px, draw) => { const c = document.createElement('canvas'); c.width = c.height = px; draw(c.getContext('2d'), px); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  let n = 9; const r = () => (n = n * 16807 % 2147483647) / 2147483647;
  const speck = (x, p, k, a) => { for (let i = 0; i < k; i++) { x.fillStyle = `rgba(${r() < .5 ? '255,250,235' : '60,45,30'},${r() * a})`; const s = 1 + r() * 2.5; x.fillRect(r() * p, r() * p, s, s); } };
  return {
    plaster: make(256, (x, p) => { x.fillStyle = '#efe4cd'; x.fillRect(0, 0, p, p); for (let i = 0; i < 90; i++) { x.fillStyle = `rgba(${r() < .5 ? '255,248,230' : '190,165,125'},.07)`; x.beginPath(); x.ellipse(r() * p, r() * p, 14 + r() * 40, 5 + r() * 14, r() * 3, 0, 7); x.fill(); } speck(x, p, 900, .08); }),
    stone: make(512, (x, p) => { x.fillStyle = '#6f6353'; x.fillRect(0, 0, p, p); const rows = 9, h = p / rows;
      for (let j = 0; j < rows; j++) { const cuts = [0]; while (cuts.at(-1) < p - 90) cuts.push(cuts.at(-1) + 40 + r() * 60); cuts.push(p); const o = r() * 60;
        for (let i = 0; i < cuts.length - 1; i++) { const k = r(), w = cuts[i + 1] - cuts[i], l = 46 + r() * 18; for (const s of [0, -p]) { x.fillStyle = `hsl(${32 + k * 10},${14 + k * 13}%,${l}%)`; x.beginPath(); x.roundRect(cuts[i] + o + s + 2, j * h + 2, w - 4, h - 4, 7); x.fill(); x.fillStyle = 'rgba(255,240,210,.16)'; x.fillRect(cuts[i] + o + s + 8, j * h + 5, w - 16, 4); } } }
      speck(x, p, 5000, .16); }),
    boards: make(256, (x, p) => { for (let i = 0; i < 8; i++) { const k = r(); x.fillStyle = `hsl(${25 + k * 5},${33 + k * 8}%,${43 + k * 11}%)`; x.fillRect(i * 32, 0, 32, p); for (let g = 0; g < 14; g++) { x.fillStyle = `rgba(50,28,12,${.05 + r() * .13})`; x.fillRect(i * 32 + 2 + r() * 28, 0, .8 + r() * 1.4, p); } x.fillStyle = 'rgba(25,14,8,.75)'; x.fillRect(i * 32, 0, 2, p); } }),
    tiles: make(256, (x, p) => { for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) { const k = r(), l = 40 + k * 15, g = x.createLinearGradient(i * 32, 0, i * 32 + 32, 0); g.addColorStop(0, `hsl(${15 + k * 9},34%,${l * .45}%)`); g.addColorStop(.45, `hsl(${17 + k * 9},40%,${l + 9}%)`); g.addColorStop(1, `hsl(${15 + k * 9},36%,${l * .55}%)`); x.fillStyle = g; x.fillRect(i * 32, j * 32, 32, 32); x.fillStyle = 'rgba(30,14,8,.55)'; x.fillRect(i * 32, j * 32 + 28, 32, 4); } speck(x, p, 700, .12); }),
    flags: make(512, (x, p) => { x.fillStyle = '#a28e6e'; x.fillRect(0, 0, p, p); for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { const o = j % 2 * 64, k = r(); for (const w of [0, -p]) { x.fillStyle = `hsl(${34 + k * 8},${22 + k * 8}%,${66 + k * 10}%)`; x.beginPath(); x.roundRect(i * 128 + o + w + 3, j * 128 + 3, 122, 122, 5); x.fill(); } } speck(x, p, 5200, .12); }),
    gravel: make(256, (x, p) => { x.fillStyle = '#cdb68c'; x.fillRect(0, 0, p, p); for (let i = 0; i < 2600; i++) { const k = r(); x.fillStyle = `hsla(${32 + k * 10},${20 + k * 20}%,${50 + r() * 34}%,.75)`; x.beginPath(); x.arc(r() * p, r() * p, .8 + r() * 2, 0, 7); x.fill(); } }),
  };
}

/** host: {THREE, scene, S(x,y), heightAt(x,y), buildings, compact}. build() runs on the first walk; before that this costs nothing. */
export function createBench(host) {
  const { THREE, S, heightAt } = host, root = new THREE.Group(); root.visible = false; host.scene.add(root);
  const list = BENCH.map(id => host.buildings.find(b => b.id === id)).filter(Boolean), lines = pathLines();
  const parts = new Map(), frame = new THREE.Matrix4(), M = new THREE.Matrix4(), E = new THREE.Euler();
  let mat = null, water = null, seed = 0, solids = [], walks = [], fresh = null, work = null;
  function materials() {
    const tex = textures(THREE), lam = (o, m) => { const x = new THREE.MeshLambertMaterial(o); x.userData.m = m; return x; }, one = m => { m.userData.m = 1; return m; };
    return {   // userData.m: metres one picture covers
      plaster: lam({ map: tex.plaster }, 3), stone: lam({ map: tex.stone }, 2.4), boards: lam({ map: tex.boards }, 1.5), tiles: lam({ map: tex.tiles }, 2.2), flags: lam({ map: tex.flags }, 3),
      beam: lam({ color: '#5b3d25' }, 1), dark: lam({ color: '#2d2925' }, 1), linen: lam({ color: '#e9dfca' }, 1), clay: lam({ color: '#a35f3d' }, 1), earth: lam({ color: '#4a3826' }, 1),
      glass: one(new THREE.MeshStandardMaterial({ color: '#33454a', roughness: .12, metalness: .55, transparent: true, opacity: .52, emissive: '#ffb45e', emissiveIntensity: .16 })),
      glow: one(new THREE.MeshBasicMaterial({ color: '#ffdca0' })),
      gravel: lam({ map: tex.gravel, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }, 2.5),
      leaf: lam({ vertexColors: true, side: THREE.DoubleSide }, 1),
    };
  }
  const push = (m, g, world) => { if (g.index) g = g.toNonIndexed(); if (!world) g.applyMatrix4(frame); for (const a of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', m === 'leaf' ? 'color' : ''].includes(a)) g.deleteAttribute(a); (parts.get(m) ?? parts.set(m, []).get(m)).push(g); };
  /** A box from centre and size, its picture in real metres. */
  const box = (m, w, h, d, x, y, z, rx = 0, ry = 0, rz = 0) => { const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv, k = mat[m].userData.m, span = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    for (let f = 0; f < 6; f++) for (let i = f * 4; i < f * 4 + 4; i++) uv.setXY(i, (uv.getX(i) * span[f][0] + x + z) / k, (uv.getY(i) * span[f][1] + (f === 2 || f === 3 ? 0 : y - h / 2)) / k);
    g.applyMatrix4(M.makeRotationFromEuler(E.set(rx, ry, rz)).setPosition(x, y, z)); push(m, g); };
  const cyl = (m, r0, r1, h, x, y, z, n = 10) => { const g = new THREE.CylinderGeometry(r0, r1, h, n); g.translate(x, y, z); push(m, g); };

  /** A wall from p0 to p1 (local x,z) with openings [{at, w, y0, y1, door}] measured along it; stone up to `foot`. */
  function wall(m, x0, z0, x1, z1, y0, y1, holes, foot) {
    const len = Math.hypot(x1 - x0, z1 - z0), a = Math.atan2(-(z1 - z0), x1 - x0), dx = (x1 - x0) / len, dz = (z1 - z0) / len;
    const bit = (mm, s0, s1, h0, h1, t = T) => { if (s1 - s0 > .01 && h1 - h0 > .01) { const c = (s0 + s1) / 2; box(mm, s1 - s0, h1 - h0, t, x0 + dx * c, (h0 + h1) / 2, z0 + dz * c, 0, a); } };
    const solid = (s0, s1, h0, h1) => { if (foot > h0) { bit('stone', s0, s1, h0, Math.min(foot, h1), T + .1); bit(m, s0, s1, foot, h1); } else bit(m, s0, s1, h0, h1); };
    let s = 0;
    for (const o of [...holes].sort((p, q) => p.at - q.at)) { const l = o.at - o.w / 2, r = o.at + o.w / 2, f = .09, deep = T + .12; solid(s, l, y0, y1); solid(l, r, y0, o.y0); solid(l, r, o.y1, y1);
      bit('beam', l - f, l + .02, o.y0, o.y1 + f, deep); bit('beam', r - .02, r + f, o.y0, o.y1 + f, deep); bit('beam', l - f, r + f, o.y1 - .02, o.y1 + .16, deep + .04);
      if (!o.door) { const bar = o.y0 + (o.y1 - o.y0) * .72, n = Math.max(1, Math.round(o.w / .9)); bit('beam', l - f, r + f, o.y0 - .08, o.y0 + .02, deep + .16); bit('glass', l, r, o.y0, o.y1, .03); for (let i = 1; i < n; i++) bit('dark', l + o.w * i / n - .025, l + o.w * i / n + .025, o.y0, o.y1, .07); bit('dark', l, r, bar - .02, bar + .02, .07); }
      s = r; }
    solid(s, len, y0, y1);
  }
  /** Pitched roof with a real thickness, overhang and rafter ends; ridge along x. */
  function gable(w, d, y, rise, over) {
    const half = d / 2 + over, pitch = Math.atan2(rise, d / 2), slope = half / Math.cos(pitch), low = y - over * Math.tan(pitch), top = y + rise, end = over + .5;
    for (const s of [-1, 1]) { const h = (low + top) / 2, z = s * half / 2; box('beam', w + over * 2 - .1, .1, slope, 0, h + .03, z, s * pitch); box('tiles', w + over * 2, .12, slope + .06, 0, h + .15, z, s * pitch);
      for (const x of spread(-w / 2 - over, w / 2 + over, 1.5)) box('beam', .11, .17, end, x, low + end / 2 * Math.sin(pitch) - .06, s * (half - end / 2 * Math.cos(pitch)), s * pitch);
      for (const e of [-1, 1]) box('beam', .08, .3, slope + .04, e * (w / 2 + over), h + .04, z, s * pitch); }
    box('tiles', w + over * 2 + .05, .16, .34, 0, top + .2, 0);
  }
  /** The triangle under a gable, closed with boards. */
  function pediment(x, d, y, rise) { const s = new THREE.Shape(); s.moveTo(-d / 2, 0); s.lineTo(d / 2, 0); s.lineTo(0, rise); const g = new THREE.ExtrudeGeometry(s, { depth: T, bevelEnabled: false }), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / 1.5, uv.getY(i) / 1.5); g.translate(0, 0, -T / 2); g.rotateY(Math.PI / 2); g.translate(x, y, 0); push('boards', g); }
  const lampAt = (x, y, z) => { box('dark', .22, .05, .22, x, y + .32, z); box('dark', .16, .04, .16, x, y, z); cyl('glow', .055, .055, .24, x, y + .15, z, 6); for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) box('dark', .018, .3, .018, x + i * .08, y + .16, z + j * .08); };
  /** Plants made of leaves: kind 0 agave, 1 lavender, 2 low sage. */
  function plant(kind, x, y, z, size) {
    const id = ++seed, pos = [], nor = [], col = [], n = kind ? (host.compact ? 20 : 36) : 22;
    for (let i = 0; i < n; i++) { const a = kind ? random(i, id) * 6.283 : i * 2.4, q = kind ? Math.sqrt(random(i, id + .3)) : 0, tilt = kind ? .15 + q * .85 : .28 + i / n, l = (kind === 1 ? .62 + random(i, id + .5) * .3 : kind === 2 ? .3 + random(i, id + .5) * .2 : .62) * size, w = (kind ? .019 : .062) * size * (kind === 2 ? 2.2 : 1), bx = x + Math.cos(a) * q * .2 * size, bz = z + Math.sin(a) * q * .2 * size;
      const c = Math.cos(a), s = Math.sin(a), k = .8 + random(i, id + .7) * .4, at = (t, side) => [bx + c * Math.sin(tilt) * l * t - s * w * side, y + Math.cos(tilt) * l * t, bz + s * Math.sin(tilt) * l * t + c * w * side];
      const foot = (kind ? [.17, .21, .1] : [.16, .24, .17]).map(v => v * k), tip = [[.34, .44, .33], [.34, .24, .47], [.33, .37, .23]][kind].map(v => v * k), A = at(0, -1), B = at(0, 1), C = at(.6, -1.25), D = at(.6, 1.25), P = at(1, 0);
      for (const [p, cc] of [[A, foot], [B, foot], [C, tip], [B, foot], [D, tip], [C, tip], [C, tip], [D, tip], [P, tip]]) { pos.push(...p); nor.push(c * .4, .9, s * .4); col.push(...cc); } }
    const g = new THREE.BufferGeometry(); for (const [k, v, c] of [['position', pos, 3], ['normal', nor, 3], ['color', col, 3], ['uv', new Array(pos.length / 3 * 2).fill(0), 2]]) g.setAttribute(k, new THREE.Float32BufferAttribute(v, c)); push('leaf', g);
  }
  const pot = (x, y, z, s) => { cyl('clay', .34 * s, .24 * s, .56 * s, x, y + .28 * s, z, 12); cyl('clay', .38 * s, .38 * s, .07 * s, x, y + .56 * s, z, 12); cyl('earth', .3 * s, .3 * s, .02, x, y + .6 * s, z, 12); plant(0, x, y + .57 * s, z, .95 * s); };
  function chair(x, y, z, ry) {
    const c = Math.cos(ry), s = Math.sin(ry), bit = (m, w, h, d, a, up, e) => box(m, w, h, d, x + a * c + e * s, y + up, z - a * s + e * c, 0, ry);
    bit('beam', .62, .05, .6, 0, .36, 0); bit('linen', .56, .11, .54, 0, .43, .01); bit('beam', .62, .62, .05, 0, .66, -.29); bit('linen', .54, .46, .1, 0, .7, -.23);
    for (const e of [-1, 1]) { bit('beam', .06, .56, .06, e * .3, .28, .27); bit('beam', .06, .56, .06, e * .3, .28, -.27); bit('beam', .08, .05, .64, e * .3, .57, 0); }
  }

  function poolside(b, W, D, half, low, stop) {
    const e = .5, top = .45, l = low(-W, W, -D, D);
    for (const [w, d, x, z] of [[b.w, e, 0, D - e / 2], [b.w, e, 0, -D + e / 2], [e, b.d - 2 * e, W - e / 2, 0], [e, b.d - 2 * e, -W + e / 2, 0]]) { box('stone', w, top - .08 - l, d, x, (top - .08 + l) / 2, z); box('flags', w + .1, .08, d + .1, x, top - .04, z); }
    for (const x of [-W + 1.6, -W + 4.2, W - 4.2, W - 1.6]) { const z = D + 3.1; box('beam', .72, .07, 1.95, x, .3, z); box('linen', .66, .1, 1.3, x, .385, z + .3); box('linen', .66, .1, .8, x, .56, z - .66, .6); for (const i of [-1, 1]) for (const j of [-.8, .8]) box('beam', .07, .28, .07, x + i * .3, .14, z + j); stop.push([x - .36, x + .36, z - 1, z + 1]); }
    for (const x of [-W + 2.9, W - 2.9]) { cyl('beam', .035, .035, 2.7, x, 1.35, D + 3, 8); const g = new THREE.ConeGeometry(1.75, .55, 10, 1); g.translate(x, 2.75, D + 3); push('linen', g); cyl('dark', .26, .26, .08, x, .04, D + 3, 12); stop.push([x - .08, x + .08, D + 2.92, D + 3.08, true]); }
    for (const [x, z] of [[-W - 3.2, D + 4.2], [W + 3.2, D + 4.2], [-W - 3.2, -D - 2.2], [W + 3.2, -D - 2.2]]) { pot(x, 0, z, 1.25); stop.push([x - .45, x + .45, z - .45, z + .45]); }
    // a low wall where the terrace stands above the hill
    for (const [x0, x1, z0, z1] of [[-W - 4, -W - 3.7, -D - 3, D + 5], [W + 3.7, W + 4, -D - 3, D + 5], [-W - 4, W + 4, -D - 3, -D - 2.7], [-W - 4, -half - .45, D + 4.7, D + 5], [half + .45, W + 4, D + 4.7, D + 5]]) { box('stone', x1 - x0, .5, z1 - z0, (x0 + x1) / 2, .25, (z0 + z1) / 2); box('flags', x1 - x0 + .1, .07, z1 - z0 + .1, (x0 + x1) / 2, .53, (z0 + z1) / 2); stop.push([x0, x1, z0, z1]); }
  }
  /** Outer walls with real openings, placed room by room so no window meets an inner wall. */
  function shell(b, W, D, lodge, spa, skin) {
    const per = Math.ceil(b.rooms.length / b.storeys), big = lodge ? 1.9 : spa ? 1.5 : 1.25, main = lodge || spa;
    for (let s = 0; s < b.storeys; s++) {
      const base = s * b.storey_h + FLOOR, y0 = s ? base - FLOOR : FLOOR, y1 = (s + 1) * b.storey_h, rooms = Math.min(per, b.rooms.length - s * per), rw = (b.w - 2 * T) / rooms, foot = s ? 0 : lodge ? 1 : spa ? 1.2 : .55, top = Math.min(y1 - .45, base + (spa ? 3.1 : 2.35)), sill = base + (s ? .75 : main ? .5 : .8);
      const rows = Array.from({ length: rooms }, (_, k) => spread(T + k * rw + .35, T + (k + 1) * rw - .35, lodge ? 3.6 : 3.2)).flat(), open = at => ({ at, w: big, y0: sill, y1: top });
      const front = (b.d >= 11 ? spread(1.2, b.w - 1.2, lodge ? 4 : 3.7) : rows).filter(a => s || Math.abs(a - W) > 1.1 + big / 2).map(at => ({ ...open(at), y0: s || !main ? sill : base + .12 }));
      if (!s) front.push({ at: W, w: 1.6, y0: base, y1: base + 2.35, door: true });
      const sides = spread(1, b.d - 1, lodge ? 4.6 : spa ? 4.4 : 4).map(open);
      wall(skin, -W, D - T / 2, W, D - T / 2, y0, y1, front, foot); wall(skin, W, -D + T / 2, -W, -D + T / 2, y0, y1, rows.map(at => open(b.w - at)), foot);
      wall(skin, W - T / 2, D - T, W - T / 2, -D + T, y0, y1, sides, foot); wall(skin, -W + T / 2, -D + T, -W + T / 2, D - T, y0, y1, sides, foot);
      for (const x of [-W + .06, W - .06]) for (const z of [-D + .06, D - .06]) box('beam', .3, y1 - y0, .3, x, (y0 + y1) / 2, z);
      if (lodge) for (const z of [-D - .02, D + .02]) box('beam', b.w + .3, .26, .16, 0, y1 - .13, z);
    }
  }
  /** Porch posts, beam, roof and furniture. Returns nothing; adds what a body can meet to stop. */
  function porch(p, W, D, H, half, lodge, spa, stop) {
    const zp = p.z1 - .28, deep = p.z1 - p.z0, ph = lodge ? 2.95 : spa ? H - .1 : 2.55, pr = lodge ? .15 : spa ? .16 : .09, thing = (x, w, z0, z1, tall) => stop.push([x - w, x + w, D + z0, D + z1, tall]);
    for (const x of lodge ? [-W + .4, -20.4, -13.8, -7.2, 7.2, 13.8, 20.4, W - .4] : spa ? spread(-W, W, 4.2) : [-2.45, 2.45]) { box('beam', pr * 2, ph - .45, pr * 2, x, FLOOR + .45 + (ph - .45) / 2, zp); box('stone', pr * 2 + .22, .45, pr * 2 + .22, x, FLOOR + .22, zp); stop.push([x - pr - .1, x + pr + .1, zp - pr - .1, zp + pr + .1, true]);
      if (!spa) for (const e of [-1, 1]) if (Math.abs(x + e) < p.x1) box('beam', .1, .9, .1, x + e * .3, FLOOR + ph - .3, zp, 0, 0, -e * .785); }
    if (!spa) box('beam', p.x1 - p.x0 + .3, .26, .2, 0, FLOOR + ph + .06, zp);
    const pair = (sl, a, x, y, z, d, skin) => { for (const e of [-1, 1]) { box('beam', sl, skin, d, e * x, y, z, 0, 0, -e * a); box('tiles', sl + .06, skin + .02, d + .08, e * x, y + .11, z, 0, 0, -e * a); } };
    if (lodge) {
      const tilt = .16, y = FLOOR + ph + .5, run = (deep + .7) / Math.cos(tilt), z = D + (deep + .7) / 2 - .05, w = W - 3;
      for (const e of [-1, 1]) { const x = e * (W / 2 + 1.9); box('beam', w, .08, run, x, y - .02, z, tilt); box('tiles', w + .1, .12, run + .05, x, y + .09, z, tilt); for (const q of spread(x - w / 2, x + w / 2, 1.3)) box('beam', .1, .15, run, q, y - .13, z, tilt); }
      // the entrance: a tall timber gable in the middle of the front
      const gy = FLOOR + 4.9, z1 = D + 3.7, rise = 2.5, a = Math.atan2(rise, 4.1), sl = 4.9 / Math.cos(a), t = Math.tan(a);
      for (const x of [-3.6, 3.6]) { box('stone', .8, 1.3, .8, x, FLOOR + .65, D + 3); box('beam', .36, 3.6, .36, x, FLOOR + 3.1, D + 3); thing(x, .4, 2.6, 3.4, true); box('beam', .24, .28, 3.9, x, gy - .12, z1 - 2); }
      pair(sl, a, 2.45, gy + rise - 2.45 * t + .02, z1 - 1.95, 4.4, .1);
      for (const q of [z1 - .7, z1 - 2.2]) { box('beam', 7.4, .28, .22, 0, gy - .02, q); box('beam', .2, rise - .2, .2, 0, gy + rise / 2, q); for (const e of [-1, 1]) { box('beam', 1.9, .16, .16, e * .85, gy + .62, q, 0, 0, e * .6); box('beam', sl - .5, .24, .2, e * 2.3, gy + rise - 2.3 * t - .16, q, 0, 0, -e * a); } }
      for (const x of [-2.3, 2.3]) { pot(x, FLOOR, D + .75, 1.2); thing(x, .45, .3, 1.2); lampAt(x * .54, FLOOR + 1.9, D + .12); }
      for (const x of [-22.5, -17, -10.6, 10.6, 17, 22.5]) { chair(x - .75, FLOOR, D + 1, .22); chair(x + .75, FLOOR, D + 1, -.22); cyl('beam', .24, .2, .42, x, FLOOR + .21, D + 1.15, 10); thing(x, 1.15, .5, 1.45); }
    } else if (spa) {
      for (const x of spread(-W, W, 1.05)) box('beam', .09, .16, deep - .1, x, H - .1, D + deep / 2);
      for (const x of [-3.2, 3.2]) { pot(x, FLOOR, D + .8, 1.3); thing(x, .5, .3, 1.3); lampAt(x * .42, FLOOR + 2, D + .12); }
      for (const x of [-10.4, 10.4]) { box('beam', 3.2, .09, .6, x, FLOOR + .45, D + .62); for (const e of [-1.3, 1.3]) box('stone', .3, .42, .5, x + e, FLOOR + .21, D + .62); thing(x, 1.6, .3, .95); }
    } else {
      const rise = 1.1, a = Math.atan2(rise, 2.75), y = FLOOR + ph + .22; pair(3.15 / Math.cos(a), a, 1.57, y + rise - 1.57 * Math.tan(a), D + deep / 2 + .15, deep + .5, .07); box('beam', .12, rise - .1, .12, 0, y + rise / 2 - .05, zp);
      chair(-1.85, FLOOR, D + .8, .5); thing(-1.85, .4, .4, 1.2); pot(1.95, FLOOR, D + .55, .8); thing(1.95, .3, .25, .85); lampAt(1.05, FLOOR + 1.75, D + .1);
    }
    // a rail wherever the porch is not open to its steps
    const rail = (x0, z0, x1, z1) => { const len = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(len / 1.6)), a = Math.atan2(-(z1 - z0), x1 - x0); box('beam', len, .09, .12, (x0 + x1) / 2, FLOOR + .95, (z0 + z1) / 2, 0, a); box('beam', len, .05, .05, (x0 + x1) / 2, FLOOR + .5, (z0 + z1) / 2, 0, a);
      for (let i = 0; i <= n; i++) box('beam', .07, .95, .07, x0 + (x1 - x0) * i / n, FLOOR + .47, z0 + (z1 - z0) * i / n); stop.push([Math.min(x0, x1) - .05, Math.max(x0, x1) + .05, Math.min(z0, z1) - .05, Math.max(z0, z1) + .05]); };
    for (const e of [-1, 1]) { rail(e * (half + .3), zp, e * (p.x1 - .12), zp); rail(e * (p.x1 - .12), D + .1, e * (p.x1 - .12), zp); }
  }

  function dress(b) {
    const W = b.w / 2, D = b.d / 2, H = b.storeys * b.storey_h, [sx, sz] = S(b.x, b.y), stop = [], c = Math.cos(b.rot), s = Math.sin(b.rot);
    const drop = (x, z) => heightAt(b.x + x * c + z * s, b.y + x * s - z * c) - b.pad_z, lodge = b.id === LODGE, spa = b.id === SPA, pool = b.id === POOL;
    const low = (x0, x1, z0, z1) => { let m = 0; for (let i = 0; i <= 6; i++) for (let j = 0; j <= 4; j++) m = Math.min(m, drop(x0 + (x1 - x0) * i / 6, z0 + (z1 - z0) * j / 4)); return m - .35; };
    frame.makeRotationY(b.rot).setPosition(sx, b.pad_z, sz);
    const { decks, steps, half } = decksOf(b, drop), floor = lodge || spa || pool ? 'flags' : 'boards', p = decks[0];
    // ground works: every deck and step stands on stone that goes down into the hill, so nothing floats
    for (const d of decks) { const l = low(d.x0, d.x1, d.z0, d.z1), top = d.y - .08, x = (d.x0 + d.x1) / 2, z = (d.z0 + d.z1) / 2; box('stone', d.x1 - d.x0 - .06, top - l, d.z1 - d.z0 - .03, x, (top + l) / 2, z - .015); box(floor, d.x1 - d.x0, .08, d.z1 - d.z0, x, d.y - .04, z); }
    for (const q of steps) { const l = low(q.x0, q.x1, q.z0, q.z1), z = (q.z0 + q.z1) / 2; box('stone', half * 2, q.y - .05 - l, .34, 0, (q.y - .05 + l) / 2, z); box('flags', half * 2 + .06, .06, .38, 0, q.y - .03, z + .02); }
    if (steps.length > 2) for (const e of [-1, 1]) { const x = e * (half + .23), z0 = steps[0].z0, z1 = steps.at(-1).z1, l = low(x - .2, x + .2, z0, z1); for (let i = 0; i < steps.length; i += 2) { const q = steps[i], y = q.y + .5, d = Math.min(2, steps.length - i) * .34; box('stone', .4, y - l, d, x, (y + l) / 2, q.z0 + d / 2); box('flags', .5, .08, d + .02, x, y + .04, q.z0 + d / 2); } stop.push([x - .2, x + .2, z0, z1]); }
    if (pool) poolside(b, W, D, half, low, stop);
    else {
      const l = low(-W, W, -D, D); box('stone', b.w + .16, FLOOR - .01 - l, b.d + .16, 0, (FLOOR - .01 + l) / 2, 0);
      shell(b, W, D, lodge, spa, lodge || spa ? 'plaster' : 'boards');
      if (spa) {   // a wide flat roof with a planted edge, lifted over a band of light
        box('beam', b.w + 2.8, .34, b.d + 2.8, 0, H + .17, 0); box('dark', b.w + 2.9, .06, b.d + 2.9, 0, H + .37, 0); box('earth', b.w + 1.9, .16, b.d + 1.9, 0, H + .44, 0);
        const lw = b.w * .42, ld = b.d * .34; box('glass', lw, 1.1, ld, 0, H + 1, 0); for (const x of spread(-lw / 2, lw / 2, 1.5)) for (const z of [-1, 1]) box('beam', .12, 1.1, .12, x, H + 1, z * ld / 2); box('beam', lw + 1.6, .22, ld + 1.6, 0, H + 1.66, 0); box('dark', lw + 1.7, .05, ld + 1.7, 0, H + 1.79, 0);
        const n = host.compact ? 60 : 130; for (let i = 0; i < n; i++) { const q = i / n * 4, k = q % 1 * 2 - 1, e = Math.floor(q); plant(2, e < 2 ? k * (W + .6) : (e === 2 ? 1 : -1) * (W + .55), H + .5, e < 2 ? (e ? 1 : -1) * (D + .55) : k * (D + .6), 1 + random(i, 5) * .5); }
      } else { gable(b.w, b.d, H, b.d * .3, lodge ? 1.1 : .7); for (const e of [-1, 1]) pediment(e * (W - T / 2), b.d, H, b.d * .3); }
      if (lodge) for (const x of [-W * .55, W * .62]) { box('stone', 1.7, 4.6, 1.2, x, H + 3.4, -2.2); box('flags', 2, .16, 1.5, x, H + 5.75, -2.2); }
      if (!lodge && !spa) { cyl('dark', .1, .1, 1.7, -W * .5, H + 1.6, -1.2, 8); cyl('dark', .17, .17, .1, -W * .5, H + 2.5, -1.2, 8); }
      porch(p, W, D, H, half, lodge, spa, stop);
      // lavender, sage and agave along the porch and the back wall
      const bed = (x0, x1, z, step) => { for (const x of spread(x0, x1, step)) { const i = ++seed, xx = x + (random(i, 1) - .5) * .4, zz = z + (random(i, 2) - .5) * .7; plant(random(i, 3) < .62 ? 1 : random(i, 4) < .5 ? 2 : 0, xx, drop(xx, zz) - .03, zz, .75 + random(i, 5) * .5); } };
      const gap = half + 1, dense = host.compact ? 1.2 : .7; for (const row of lodge ? [.9, 1.7, 2.5] : spa ? [.9, 1.7] : [.75]) { bed(p.x0, -gap, p.z1 + row, dense); bed(gap, p.x1, p.z1 + row, dense); }
      if (!lodge && !spa) { bed(-W, p.x0 - .4, D + .7, dense); bed(p.x1 + .4, W, D + .7, dense); }
      bed(-W, W, -D - .9, dense * 1.6);
    }
    const r = Math.hypot(W + 6, D + 12); fresh.solids.push({ b, stop, r }); fresh.walks.push({ b, flat: [...decks, ...steps], r });
  }

  function* paths() {
    frame.identity();
    const at = (x, y, up) => { const [a, c] = S(x, y); return [a, heightAt(x, y) + up, c]; };
    const strip = (rows, up) => { const pos = [], uv = [], idx = [], n = rows[0].length; for (const row of rows) for (const [x, y] of row) { pos.push(...at(x, y, up)); uv.push(x / 2.5, y / 2.5); }
      for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, b = a + 1, c = a + n, d = c + 1; idx.push(a, b, c, b, d, c); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); push('gravel', g, true); };
    const [fx, fy, fr] = FORECOURT;
    for (const [k, [h, pts]] of lines.entries()) {
      const side = i => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; };
      strip(pts.map(([x, y], i) => { const [nx, ny] = side(i); return [1, .5, 0, -.5, -1].map(s => { const w = h * s * (.94 + random(i, k + s) * .1); return [x + nx * w, y + ny * w]; }); }), .035 + k * .001);
      for (let i = 2; i < pts.length - 2; i++) { if (Math.hypot(pts[i][0] - fx, pts[i][1] - fy) < fr + 1) continue; const [nx, ny] = side(i); for (const s of [-1, 1]) {
        if (random(i, s + k * 7) < .42) { const q = .09 + random(i, k * 3 + s) * .12, g = new THREE.IcosahedronGeometry(q, 0); g.scale(1.25, .8, 1); g.rotateY(random(i, k) * 6); g.translate(...at(pts[i][0] + nx * s * (h + .12), pts[i][1] + ny * s * (h + .12), q * .25)); push('stone', g, true); }
        if (i % 13 === 6 && s === (i % 26 < 13 ? 1 : -1)) { const x = pts[i][0] + nx * s * (h + .5), y = pts[i][1] + ny * s * (h + .5); if (Math.hypot(x - fx, y - fy) < fr + 1) continue; const [a, b, c] = at(x, y, 0); box('beam', .12, .95, .12, a, b + .4, c); lampAt(a, b + .88, c); } } } yield; }
    strip(Array.from({ length: 9 }, (_, j) => Array.from({ length: 49 }, (_, i) => { const a = -i / 48 * 6.28319, r = Math.max(.01, fr * j / 8); return [fx + Math.cos(a) * r, fy + Math.sin(a) * r]; })), .05);
    for (let i = 0; i < 60; i++) { const a = i / 60 * 6.283, x = fx + Math.cos(a) * (fr + .15), y = fy + Math.sin(a) * (fr + .15); if (!lines.some(([h, p]) => p.some(q => Math.hypot(q[0] - x, q[1] - y) < h + .3))) box('stone', .92, .34, .34, ...at(x, y, .06), 0, a + Math.PI / 2); }
  }

  /** Everything here, one building, one path and one material at a time. */
  function* pieces() {
    seed = 0; fresh = { solids: [], walks: [], meshes: [] };
    for (const b of list) { dress(b); yield; } yield* paths();
    for (const [k, geos] of parts) { const m = new THREE.Mesh(mergeGeometries(geos, false), mat[k]), clear = k === 'glass' || k === 'glow'; m.castShadow = !clear && k !== 'gravel'; m.receiveShadow = !clear; fresh.meshes.push(m); yield; }
    parts.clear();
  }
  function swap() {
    for (const c of [...root.children]) if (c !== water) { root.remove(c); c.geometry?.dispose(); }
    if (water) root.remove(water); for (const m of fresh.meshes) root.add(m); ({ solids, walks } = fresh); fresh = null;
    const b = list.find(q => q.id === POOL); if (b) { if (!water) { const [x, z] = S(b.x, b.y); water = new THREE.Mesh(new THREE.PlaneGeometry(b.w - 1, b.d - 1).rotateX(-Math.PI / 2), waterMaterial(THREE)); water.position.set(x, b.pad_z + .33, z); water.rotation.y = b.rot; } root.add(water); }
  }

  const extent = p => p.box ??= p.reduce((b, [x, y]) => [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)], [1e9, 1e9, -1e9, -1e9]);
  const onPath = (x, y, more) => lines.some(([h, p]) => { const b = extent(p), r = h + Math.max(1, more); return x > b[0] - r && x < b[2] + r && y > b[1] - r && y < b[3] + r && p.some(q => Math.abs(q[0] - x) < h + 1 && Math.abs(q[1] - y) < h + 1 && Math.hypot(q[0] - x, q[1] - y) < h + more); });
  const near = (set, x, y, hit) => { if (root.visible) for (const e of set) { const dx = x - e.b.x, dy = y - e.b.y; if (Math.abs(dx) > e.r || Math.abs(dy) > e.r) continue; const c = Math.cos(e.b.rot), s = Math.sin(e.b.rot); if (hit(e, dx * c + dy * s, dx * s - dy * c)) return true; } return false; };
  return {
    list, root, has: b => list.includes(b),
    build() { if (mat) return; mat = materials(); for (const _ of pieces()); swap(); },
    /** Build again on ground that changed (a streamed lidar tile came in): paths and steps lie on heightAt. It goes on piece by piece in tick(), so that
     * nobody who walks there waits for it; until then the old ones stand. `after` is called when the new ones do. */
    reground(after) { if (!mat) return; parts.clear(); work = { on: pieces(), after }; },
    /** Height of a porch, step, terrace or path at a map point, or null on open ground. */
    surface(x, y) { let top = null; near(walks, x, y, ({ b, flat }, u, v) => { for (const f of flat) if (u >= f.x0 && u <= f.x1 && v >= f.z0 && v <= f.z1) top = Math.max(top ?? -1e9, b.pad_z + f.y); });
      return top ?? (root.visible && Math.hypot(x - FORECOURT[0], y - FORECOURT[1]) < FORECOURT[2] ? heightAt(x, y) + .05 : root.visible && onPath(x, y, 0) ? heightAt(x, y) + .035 : null); },
    /** On a porch, a terrace or its steps: not for horses. */
    deck: (x, y) => near(walks, x, y, ({ flat }, u, v) => flat.some(f => u >= f.x0 && u <= f.x1 && v >= f.z0 && v <= f.z1)),
    solid: (x, y, r = .28, tall = false) => near(solids, x, y, ({ stop }, u, v) => stop.some(([x0, x1, z0, z1, t]) => (t || !tall) && u > x0 - r && u < x1 + r && v > z0 - r && v < z1 + r)),
    /** Is this point inside a porch roof? For the camera. */
    roofed: (x, y, z) => near(walks, x, y, ({ b, flat: [f] }, u, v) => b.id !== POOL && u > f.x0 - .3 && u < f.x1 + .3 && v > f.z0 && v < f.z1 + .5 && z > b.pad_z + 2.5 && z < b.pad_z + b.storeys * b.storey_h + 1),
    /** Where no wild grass grows: porches, steps, paths. */
    bare(x, y) {
      if (!root.visible) return false;
      return Math.hypot(x - FORECOURT[0], y - FORECOURT[1]) < FORECOURT[2] + .3 || near(walks, x, y, ({ flat }, u, v) => flat.some(f => u > f.x0 - .3 && u < f.x1 + .3 && v > f.z0 - .3 && v < f.z1 + .3))
        || onPath(x, y, .25);
    },
    tick(dt, most = 3) { if (water && root.visible) water.material.uniforms.uTime.value += dt;
      if (work) { const from = performance.now(); do if (work.on.next().done) { const { after } = work; work = null; swap(); after?.(); break; } while (performance.now() - from < most); } },
  };
}

function waterMaterial(THREE) {
  return new THREE.ShaderMaterial({ fog: true, uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uTime: { value: 0 } }]),
    vertexShader: `varying vec3 w; varying vec2 q;
#include <fog_pars_vertex>
void main(){ q=position.xz; w=(modelMatrix*vec4(position,1.)).xyz; vec4 mvPosition=viewMatrix*vec4(w,1.); gl_Position=projectionMatrix*mvPosition;
#include <fog_vertex>
}`,
    fragmentShader: `varying vec3 w; varying vec2 q; uniform float uTime;
#include <common>
#include <fog_pars_fragment>
vec2 wave(vec2 p,float t){ return vec2(cos(p.x*2.1+t*1.1+sin(p.y*1.3+t*.6))+.6*cos(p.x*4.7-p.y*2.2+t*1.7), cos(p.y*2.4-t*.9+sin(p.x*1.5-t*.5))+.6*cos(p.y*5.1+p.x*1.9-t*1.5)); }
void main(){ vec2 n=wave(q,uTime)*.028; vec3 v=normalize(cameraPosition-w), N=normalize(vec3(n.x,1.,n.y)), r=reflect(-v,N); float f=.03+.75*pow(1.-max(0.,dot(v,N)),5.);
  vec2 tile=abs(fract((q+n*3.+v.xz/max(.25,v.y)*.55)*1.6)-.5); float line=smoothstep(.44,.49,max(tile.x,tile.y));
  vec3 deep=mix(vec3(.035,.24,.25),vec3(.10,.42,.40),.5+.2*sin(q.x*.4+n.x*20.))*(1.-line*.18); vec2 c=wave(q*2.3+n*6.,uTime*1.3); deep+=vec3(.30,.36,.26)*pow(max(0.,1.-abs(c.x+c.y)*.62),5.)*.35;
  vec3 sky=mix(vec3(.50,.50,.44),vec3(.16,.31,.46),smoothstep(0.,.65,r.y)), sun=normalize(vec3(-.80,.47,-.42)); gl_FragColor=vec4(mix(deep,sky,f)+vec3(1.,.82,.55)*pow(max(0.,dot(r,sun)),220.)*1.6,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}` });
}
