// The ranch gate, made in code: two leaves of dark boards whose top swoops down to an iron ring, a beam and a hanging sign.
// It stands where the mapped "Black Mountain Ranch Drwy" meets the fence line, 25 m in from the highway. A study for the vision, not a survey.
// Own frame: x to the right of someone arriving, y up from the drive, z out towards the highway. Metres.

/** Map metres (x east, y north) and the way out, in degrees from north. */
export const GATE = {x: 4305.8, y: 3246, out: 4};
const HALF = 2.5, RING = {y: 1.46, r: .34}, a0 = GATE.out * Math.PI / 180, OUT = [Math.sin(a0), Math.cos(a0)], RIGHT = [-Math.cos(a0), Math.sin(a0)];
/** Map point → the gate's frame, and back. */
export const toGate = (x, y) => { const dx = x - GATE.x, dy = y - GATE.y; return [dx * RIGHT[0] + dy * RIGHT[1], dx * OUT[0] + dy * OUT[1]]; };
export const fromGate = (u, w) => [GATE.x + u * RIGHT[0] + w * OUT[0], GATE.y + u * RIGHT[1] + w * OUT[1]];
/** Ground kept free of trees: the gate itself, the drive through it, and the view towards it. */
export function clearOfTrees(x, y){ const [u, w] = toGate(x, y); return Math.abs(u) < 7 && Math.abs(w) < 5 || Math.abs(u) < 5 && w > -30 && w < 16; }
/** Height of a leaf's top edge at u metres from the middle. */
export const topAt = u => 1.48 + .86 * Math.min(1, Math.abs(u) / HALF) ** 1.7;

export function createRanchGate(THREE, {scene, S, heightAt, mergeGeometries}){
  const root = new THREE.Group(); root.name = 'ranch-gate'; root.visible = false; scene.add(root);
  const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const boards = canvas(512, 512, (x, w, h) => { x.fillStyle = '#3f4249'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 6; i++){ const l = i * w / 6; x.fillStyle = `rgba(${rnd() < .5 ? '0,0,0' : '190,200,220'},${.01 + rnd() * .04})`; x.fillRect(l, 0, w / 6, h); for (let k = 0; k < 34; k++){ x.fillStyle = `rgba(${rnd() < .6 ? '0,0,0' : '210,215,230'},${.03 + rnd() * .08})`; x.fillRect(l + 3 + rnd() * (w / 6 - 6), rnd() * h, 1, 60 + rnd() * 380); } x.fillStyle = 'rgba(8,9,12,.75)'; x.fillRect(l, 0, 3, h); } });
  boards.wrapS = boards.wrapT = THREE.RepeatWrapping; boards.repeat.set(1 / .9, 1 / 2.2);
  const wood = new THREE.MeshStandardMaterial({map: boards, roughness: .88}), trim = new THREE.MeshStandardMaterial({color: '#373a40', roughness: .85}), iron = new THREE.MeshStandardMaterial({color: '#4c3630', roughness: .6, metalness: .35});
  const mesh = (list, m, to) => { const o = new THREE.Mesh(mergeGeometries(list.map(g => g.index ? g.toNonIndexed() : g)), m); to.add(o); return o; };
  const box = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d).translate(x, y, z), plate = (shape, d, bevel = 0) => new THREE.ExtrudeGeometry(shape, {depth: d, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 1, curveSegments: 20}).translate(0, 0, -d / 2);
  const swoop = (sh, u0, u1, k = 0) => { for (let i = 0; i <= 14; i++){ const u = u0 + (u1 - u0) * i / 14; sh.lineTo(u, topAt(u) - k); } };

  // where a leaf's top edge meets the ring's collar
  const collar = RING.r + .17, meet = (() => { let u = 0; while (Math.hypot(u, topAt(u) - RING.y) < collar) u += .002; return u; })(), arcOf = (u, y) => Math.atan2(y - RING.y, u);
  const leaves = [1, -1].map(side => { const hinge = new THREE.Group(), g = new THREE.Group(); hinge.position.set(side * HALF, 0, 0); g.position.x = -side * HALF; hinge.add(g); root.add(hinge); hinge.userData.side = side;
    const cut = RING.r + .02, sh = new THREE.Shape(); sh.moveTo(.012, .07); sh.lineTo(HALF - .03, .07); swoop(sh, HALF - .03, meet); sh.absarc(0, RING.y, cut, arcOf(meet, topAt(meet)), -Math.PI / 2 + .036, true); sh.closePath();
    const band = new THREE.Shape(); band.moveTo(meet, topAt(meet) - .15); swoop(band, meet, HALF - .03, .15); swoop(band, HALF - .03, meet, -.012); band.closePath();
    const ringBand = new THREE.Shape(); ringBand.absarc(0, RING.y, collar, arcOf(meet, topAt(meet)), -Math.PI / 2 + .026, true); ringBand.absarc(0, RING.y, cut - .01, -Math.PI / 2 + .036, arcOf(meet, topAt(meet)), false); ringBand.closePath();
    const mirror = l => l.map(q => { if (side > 0) return q; if (q.index) q = q.toNonIndexed(); q.scale(-1, 1, 1); for (const n of ['position', 'normal', 'uv']){ const a = q.attributes[n], s = a.itemSize; for (let i = 0; i < a.count; i += 3) for (let k = 0; k < s; k++){ const v = a.array[(i + 1) * s + k]; a.array[(i + 1) * s + k] = a.array[(i + 2) * s + k]; a.array[(i + 2) * s + k] = v; } } return q; });   // a mirrored triangle is turned round again
    mesh(mirror([plate(sh, .05)]), wood, g); mesh(mirror([plate(band, .085), plate(ringBand, .085), box(.13, RING.y - collar - .05, .08, .078, (RING.y - collar + .09) / 2, 0), box(HALF - .2, .12, .03, HALF / 2 + .06, .28, -.04), box(HALF - .2, .12, .03, HALF / 2 + .06, 1.05, -.04)]), trim, g);
    // half the ring and two scrolls
    const flat = q => q.scale(1, 1, 1.9), tube = (pts, r) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(([a, b]) => new THREE.Vector3(a, b, 0))), pts.length * 5, r, 5);
    const curl = (cx, cy, r, from, turn, n = 15) => Array.from({length: n}, (_, i) => { const t = i / (n - 1), a = from + turn * t, k = r * (1 - .72 * t); return [cx + Math.cos(a) * k, cy + Math.sin(a) * k]; });
    const half = new THREE.TorusGeometry(RING.r, .017, 5, 28, Math.PI).rotateZ(-Math.PI / 2).translate(0, RING.y, 0);
    const long = [[.27, RING.y + .21], [.38, RING.y + .13], [.52, RING.y + .075], [.66, RING.y + .09], ...curl(.74, RING.y + .19, .085, -1.35, 5.6)], short = [[.22, RING.y + .26], ...curl(.315, RING.y + .315, .062, 3.6, -5.4)];
    mesh(mirror([flat(half), flat(tube(long, .015)), flat(tube(short, .013))]), iron, g); return hinge; });

  // posts, beam, short side fences: one mesh; everything upright goes 1.2 m into the ground
  const fence = s => { const sh = new THREE.Shape(); sh.moveTo(HALF + .3, -1.2); sh.lineTo(HALF + 2.5, -1.2); sh.lineTo(HALF + 2.5, 2.05); sh.lineTo(HALF + .3, 2.34); sh.closePath(); const g = plate(sh, .05); return s > 0 ? g : g.rotateY(Math.PI); };
  mesh([fence(1), fence(-1)], wood, root);
  mesh([...[-1, 1].flatMap(s => [box(.3, 5.95, .3, s * (HALF + .16), 1.775, 0), box(.2, 3.4, .2, s * (HALF + 2.55), .5, 0)]), box(7.4, .3, .26, 0, 4.86, 0)], trim, root);
  mesh([-1.35, 0, 1.35].map(x => new THREE.CylinderGeometry(.012, .012, .3, 6).translate(x, 4.58, 0)), iron, root);
  const W = 3.5, H = .74, n = .1, sg = new THREE.Shape(); sg.moveTo(-W / 2 + n, -H / 2); sg.lineTo(W / 2 - n, -H / 2); sg.absarc(W / 2, -H / 2, n, Math.PI, Math.PI / 2, true); sg.lineTo(W / 2, H / 2 - n); sg.absarc(W / 2, H / 2, n, -Math.PI / 2, -Math.PI, true); sg.lineTo(-W / 2 + n, H / 2); sg.absarc(-W / 2, H / 2, n, 0, -Math.PI / 2, true); sg.lineTo(-W / 2, -H / 2 + n); sg.absarc(-W / 2, -H / 2, n, Math.PI / 2, 0, true);
  const sign = new THREE.Group(); sign.position.y = 4.08; root.add(sign); mesh([plate(sg, .06, .012)], trim, sign);
  const words = canvas(1024, 196, (x, w, h) => { x.fillStyle = '#e6e3dc'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '600 100px "Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif'; x.fillText('BLACK MOUNTAIN RANCH', w / 2, h / 2 + 4, w - 40); });
  const face = new THREE.MeshStandardMaterial({map: words, transparent: true, roughness: .8, polygonOffset: true, polygonOffsetFactor: -2});
  for (const back of [0, 1]){ const p = new THREE.Mesh(new THREE.PlaneGeometry(3.2, .612), face); p.position.z = back ? -.046 : .046; p.rotation.y = back * Math.PI; sign.add(p); }

  let open = 1, on = false, z0 = null;
  const swing = () => { for (const l of leaves) l.rotation.y = l.userData.side * open * 1.72; };
  /** Onto the ground, again whenever finer ground has arrived. The leaves hang level just clear of the highest ground they pass. */
  function settle(){ let z = heightAt(GATE.x, GATE.y); for (let u = -2.4; u <= 2.4; u += .6) for (let w = -2.4; w <= .1; w += .6) z = Math.max(z, heightAt(...fromGate(u, w))); if (z0 !== null && Math.abs(z - z0) < .01) return false; z0 = z; const [x, zz] = S(GATE.x, GATE.y); root.position.set(x, z, zz); root.rotation.y = Math.PI - a0; root.updateMatrixWorld(true); return true; }
  swing();
  return {root, settle, get open(){ return open; },
    show(v){ on = v; root.visible = v; if (v) settle(); },
    set(v){ open = Math.max(0, Math.min(1, v)); swing(); },
    /** Posts, side fences and the leaves where they hang now. Open leaves stand along the drive, so the way through stays 4.6 m wide. */
    solid(x, y, r = .3){ if (!on) return false; const [u, w] = toGate(x, y), q = Math.abs(u); if (q > 6 || Math.abs(w) > 3.2) return false;
      if (q > HALF && q < HALF + 2.7 && Math.abs(w) < .1 + r) return true;
      const a = open * 1.72, du = q - HALF, t = Math.max(0, Math.min(HALF - .03, -du * Math.cos(a) - w * Math.sin(a))); return Math.hypot(du + t * Math.cos(a), w + t * Math.sin(a)) < .04 + r; }};
}
