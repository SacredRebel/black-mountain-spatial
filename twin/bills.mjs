// Play money: bills that fly out of a toy blaster, flutter down and lie on the ground for a while. One draw, drawn in code, no real currency.
const MANY = 260, LIES = 14, FADE = 1.2;

/** Pure: one step of one bill {p, v, age, rest, seed}. Thin paper: it slows down fast, then sways as it sinks at about 1 m/s. ground: height under it. */
export function fall(b, dt, ground) {
  b.age += dt; if (b.rest) { b.rest += dt; b.p[1] = ground + .02; return b; }
  const drag = Math.exp(-2.1 * dt), sway = Math.min(1, b.age * 1.4), w = b.age * 5 + b.seed * 9;
  b.v[0] = b.v[0] * drag + Math.sin(w) * 2.4 * sway * dt; b.v[2] = b.v[2] * drag + Math.cos(w * .8) * 2.4 * sway * dt; b.v[1] = b.v[1] * drag - 2.3 * dt;
  for (let i = 0; i < 3; i++) b.p[i] += b.v[i] * dt;
  if (b.p[1] <= ground + .02) { b.p[1] = ground + .02; b.rest = dt; }
  return b;
}

/** ground(x, z) in the scene. shoot(from, dir, carry): one bill from there, that way, with the speed of who holds the blaster. */
export function createBills(THREE, parent, ground) {
  const c = Object.assign(document.createElement('canvas'), { width: 256, height: 112 }), x = c.getContext('2d');
  x.fillStyle = '#7fae74'; x.fillRect(0, 0, 256, 112); x.strokeStyle = '#1c4a30'; x.lineWidth = 7; x.strokeRect(7, 7, 242, 98); x.lineWidth = 2; x.strokeRect(16, 16, 224, 80);
  for (const [a, b] of [[0, 0], ...[0, 1, 2, 3, 4, 5].map(i => [Math.cos(i * Math.PI / 3), Math.sin(i * Math.PI / 3)])]) { x.beginPath(); x.arc(128 + a * 17, 56 + b * 17, 17, 0, 7); x.stroke(); }
  x.beginPath(); x.arc(128, 56, 35, 0, 7); x.stroke(); x.fillStyle = '#123822'; x.font = '700 34px Georgia,serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; for (const u of [54, 202]) x.fillText('100', u, 58);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4;
  const geo = new THREE.PlaneGeometry(.36, .157, 4, 1), at = geo.attributes.position; for (let i = 0; i < at.count; i++) at.setZ(i, .022 * Math.cos(at.getX(i) * 14)); geo.rotateX(-Math.PI / 2); geo.computeVertexNormals();
  const mesh = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ map, side: THREE.DoubleSide, roughness: .85 }), MANY); mesh.name = 'bills'; mesh.frustumCulled = false; mesh.visible = false; parent.add(mesh);
  const list = [], m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3(); let next = 0;
  return {
    mesh, list,
    shoot(from, dir, carry = [0, 0, 0]) { const r = () => Math.random() - .5, v = 10.5 + Math.random() * 3; list[next] = { p: [...from], v: [dir[0] * v + r() * 2.2 + carry[0], dir[1] * v + 1 + r() * 1.6, dir[2] * v + r() * 2.2 + carry[2]], age: 0, rest: 0, seed: Math.random() * 6.28 }; next = (next + 1) % MANY; mesh.visible = true; },
    step(dt) {
      if (!mesh.visible) return; let live = 0;
      for (let i = 0; i < MANY; i++) { const b = list[i], gone = !b || b.rest > LIES + FADE; if (gone) { m.makeScale(0, 0, 0); mesh.setMatrixAt(i, m); continue; }
        live++; fall(b, dt, b.rest ? b.p[1] - .02 : ground(b.p[0], b.p[2])); const a = b.rest ? Math.max(0, 1 - b.rest * 6) : 1, w = Math.min(b.age, b.age - b.rest) * 6 + b.seed;
        q.setFromEuler(e.set(Math.sin(w * 1.3) * 1.1 * a, b.seed + w * .35, Math.cos(w) * .9 * a, 'YXZ')); mesh.setMatrixAt(i, m.compose(p.set(...b.p), q, s.setScalar(Math.min(1, .35 + b.age * 6) * Math.max(0, Math.min(1, (LIES + FADE - b.rest) / FADE))))); }
      mesh.instanceMatrix.needsUpdate = true; if (!live) mesh.visible = false;
    },
  };
}
