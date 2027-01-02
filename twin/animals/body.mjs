// The animals one sees: loading, which clip at which speed, distance steps and soft shadows. Needs three and nothing else.
// The scene is taken as three's usual: x east, y up, z south. A world that differs gives `place(object, x, y, height)`.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {KINDS, CLIPS} from './kinds.mjs';
import {forward} from './herd.mjs';

export const STEPS = [25, 70, 160]; // full, ten times a second, frozen; beyond: not drawn
const CAPS = [[8, 4], [14, 8]]; // [PC, phone] bodies in the first two steps

/** For animals at these distances, the step of each: 0, 1, 2 or 3. The nearest get the few moving places. */
export function levelsOf(distances, small = false) {
  const out = distances.map(() => 3), used = [0, 0];
  for (const i of distances.map((_, i) => i).sort((a, b) => distances[a] - distances[b])) {
    let level = distances[i] <= STEPS[0] ? 0 : distances[i] <= STEPS[1] ? 1 : distances[i] <= STEPS[2] ? 2 : 3;
    while (level < 2 && used[level] >= CAPS[level][small ? 1 : 0]) level++;
    if (level < 2) used[level]++;
    out[i] = level;
  }
  return out;
}
/** Which clip, played how fast, so that no foot slides: speed / pace. `extras` is the file's asset.extras. */
export function clipFor(kind, doing, speed, extras = {}) {
  const s = KINDS[kind], names = {...CLIPS, ...s.clips}, scale = s.scale ?? 1;
  if (speed > .05) {
    const pace = (extras.pace ?? s.pace) * scale, run = (extras.run || s.stride) * scale;
    const running = run > 0 && speed > Math.sqrt(pace * run);
    return {clip: running ? names.run : names.walk, rate: speed / (running ? run : pace)};
  }
  return {clip: names[doing] ?? names.idle, rate: 1};
}

function shadowMesh(count) {
  const n = 32, data = new Uint8Array(n * n * 4);
  for (let i = 0; i < n * n; i++) data[i * 4 + 3] = 185 * Math.max(0, 1 - Math.hypot((i % n) / (n - 1) - .5, Math.floor(i / n) / (n - 1) - .5) * 2);
  const map = new THREE.DataTexture(data, n, n); map.needsUpdate = true; map.magFilter = THREE.LinearFilter;
  const mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2}), Math.max(1, count));
  mesh.count = 0; mesh.frustumCulled = false; mesh.name = 'animal shadows';
  return mesh;
}

/**
 * {scene, base: '…/assets/animals/', height(x, y), count, small?, place?, loader?, water?(x, y)} -> {update(animals, player, dt), dispose()}.
 * Nothing is fetched until the first update; then one file at a time, the nearest animal's first.
 */
export function createBodies({scene, base, height, count, small = false, water = () => false, place = (o, x, y, h) => o.position.set(x, h, -y), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)}) {
  const files = new Map(), bodies = new Map(), shadows = shadowMesh(count), dummy = new THREE.Object3D();
  let busy = false, gone = false;
  scene.add(shadows);

  function make(a, gltf) {
    const s = KINDS[a.kind], root = new THREE.Group(), model = clone(gltf.scene), own = [];
    model.scale.setScalar(s.scale ?? 1);
    model.traverse((o) => {
      if (o.isBone && o.name === 'Head' && s.head) o.scale.setScalar(s.head);
      if (o.isSkinnedMesh) o.frustumCulled = false; // the box of the still pose is not where a lying one is
      if (o.isMesh && s.tint) { const from = o.material; o.material = Object.assign(from.clone(), {onBeforeCompile: from.onBeforeCompile, customProgramCacheKey: from.customProgramCacheKey}); /* a clone forgets what the world's light added */ o.material.color.set(s.tint); own.push(o.material); }
    });
    root.add(model); root.rotation.order = 'YXZ'; scene.add(root);
    const mixer = new THREE.AnimationMixer(model);
    return {root, model, mixer, own, clip: null, action: null, wait: 0, extras: gltf.asset?.extras ?? {}, actions: new Map(gltf.animations.map((c) => [c.name, mixer.clipAction(c)]))};
  }
  function fetch(name) {
    busy = true;
    loader.loadAsync(`${base}${name}.glb`).then((gltf) => files.set(name, gltf), (e) => { files.set(name, null); console.warn('animal body', name, e); }).finally(() => { busy = false; });
  }
  // two ground points along and two across, for the four-legged
  function lean(b, a) {
    const s = KINDS[a.kind], [fx, fy] = forward(a.heading), half = a.radius * .7, h = (p, q) => height(a.x + p, a.y + q);
    if (s.small) return b.root.rotation.set(0, a.heading + Math.PI, 0);
    const pitch = Math.atan2(h(fx * half, fy * half) - h(-fx * half, -fy * half), 2 * half);
    const roll = Math.atan2(h(-fy * half, fx * half) - h(fy * half, -fx * half), 2 * half); // left minus right
    b.root.rotation.set(-pitch, a.heading + Math.PI, roll);
  }

  return {
    update(animals, player, dt) {
      if (gone) return;
      const far = animals.map((a) => a.hidden ? Infinity : Math.hypot(a.x - player.x, a.y - player.y)), levels = levelsOf(far, small);
      let n = 0, want = null, best = STEPS[2];
      for (let i = 0; i < animals.length; i++) {
        const a = animals[i], s = KINDS[a.kind], level = levels[i], file = files.get(s.body);
        let b = bodies.get(a.id);
        if (level === 3) { if (b) b.root.visible = false; continue; }
        if (!b) {
          if (file) bodies.set(a.id, b = make(a, file));
          else { if (file === undefined && far[i] < best) { best = far[i]; want = s.body; } continue; }
        }
        b.root.visible = true;
        const h = height(a.x, a.y);
        place(b.root, a.x, a.y, h); lean(b, a);
        const swims = s.swims && water(a.x, a.y), {clip, rate} = swims ? {clip: CLIPS.lie, rate: 1} /* legs folded, belly in the water */ : clipFor(a.kind, a.doing, a.speed, b.extras), next = b.actions.get(clip) ?? b.actions.get(CLIPS.idle);
        if (next && next !== b.action) { next.reset().play(); if (b.action) next.crossFadeFrom(b.action, .3, false); else b.mixer.update(Math.random() * next.getClip().duration); b.action = next; }
        if (b.action) b.action.timeScale = rate;
        b.wait += dt;
        if (level === 0 || (level === 1 && b.wait >= .1)) { b.mixer.update(b.wait); b.wait = 0; } else if (level === 2) b.wait = 0;
        if (!swims && n < shadows.instanceMatrix.count) {
          place(dummy, a.x, a.y, h + .02); dummy.rotation.copy(b.root.rotation); dummy.scale.set(a.radius * 1.1, 1, a.radius * 1.9); dummy.updateMatrix(); shadows.setMatrixAt(n++, dummy.matrix);
        }
      }
      shadows.count = n; shadows.instanceMatrix.needsUpdate = true;
      if (want && !busy) fetch(want);
    },
    dispose() {
      gone = true;
      for (const b of bodies.values()) { scene.remove(b.root); b.own.forEach((m) => m.dispose()); }
      for (const g of files.values()) g?.scene.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.map?.dispose(); o.material.dispose(); } });
      scene.remove(shadows); shadows.geometry.dispose(); shadows.material.map.dispose(); shadows.material.dispose(); bodies.clear(); files.clear();
    },
  };
}
