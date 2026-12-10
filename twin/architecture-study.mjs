import * as THREE from 'three';
import {shadeStudySurfaces} from './study-surfaces.mjs';
import {createStudyDaylight} from './study-daylight.mjs';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createAssetSlot, fetchVerifiedGLB, selectLod} from './asset-preflight.mjs';

const STUDY_LAYER = 1;
const MAX_STEP = 0.25;
const MAX_DROP = 0.32;
const PLAYER_RADIUS = 0.24;
const MAX_BYTES = 32 * 1024 * 1024;
const loader = new GLTFLoader();

function dispose(root) {
  root?.removeFromParent();
  const geometries = new Set(), materials = new Set(), textures = new Set();
  root?.traverse(object => {
    if (object.geometry) geometries.add(object.geometry);
    if (object.material) {
      for (const material of [object.material].flat()) materials.add(material);
    }
  });
  for (const material of materials) {
    for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
    material.dispose();
  }
  for (const geometry of geometries) geometry.dispose();
  for (const texture of textures) texture.dispose();
}

function assertBounds(root, declared) {
  root.updateMatrixWorld(true);
  const bounds = new THREE.Box3().setFromObject(root, true);
  if (bounds.isEmpty() || [bounds.min, bounds.max].some((bound, side) =>
    bound.toArray().some((value, axis) => !Number.isFinite(value) ||
      Math.abs(value - declared[side ? 'max' : 'min'][axis]) > 0.03))) {
    throw Error('Model bounds differ from the verified manifest');
  }
}

export function createStudyCollision(root) {
  const walkable = [], blocking = [];
  root.traverse(object => {
    if (!object.isMesh) return;
    const role = object.userData.collision_role || object.name.toLowerCase().match(/^(?:col_)?(walkable|floor|walk|blocking|blocker|block|wall)(?:_|$)/)?.[1];
    if (role === 'walkable' || role === 'floor' || role === 'walk') walkable.push(object);
    else if (role === 'blocking' || role === 'blocker' || role === 'wall' || role === 'block') blocking.push(object);
    else throw Error('Unclassified study collision mesh: ' + object.name);
    for (const material of [object.material].flat()) material.side = THREE.DoubleSide;
  });
  if (!walkable.length || !blocking.length) throw Error('Study collision mesh is incomplete');

  const down = new THREE.Vector3(0, -1, 0), up = new THREE.Vector3(0, 1, 0);
  const origin = new THREE.Vector3(), direction = new THREE.Vector3();
  const ray = new THREE.Raycaster();
  function floor(x, height, z) {
    origin.set(x, height + MAX_STEP, z);
    ray.set(origin, down);
    ray.far = MAX_STEP + MAX_DROP;
    const hit = ray.intersectObjects(walkable, false)[0];
    return hit?.point.y;
  }
  function clear(a, b) {
    const dx = b.x - a.x, dz = b.z - a.z;
    const length = Math.hypot(dx, dz);
    if (!length) return true;
    direction.set(dx / length, 0, dz / length);
    ray.far = length + PLAYER_RADIUS;
    for (const height of [0.29, 0.9, 1.55, 1.8]) {
      for (const offset of [-PLAYER_RADIUS, 0, PLAYER_RADIUS]) {
        origin.set(a.x + direction.z * offset, Math.max(a.y, b.y) + height, a.z - direction.x * offset);
        ray.set(origin, direction);
        if (ray.intersectObjects(blocking, false).length) return false;
      }
    }
    if (b.y > a.y) {
      origin.set(b.x, a.y + 1.8, b.z);
      ray.far = b.y - a.y;
      ray.set(origin, up);
      if (ray.intersectObjects(blocking, false).length) return false;
    }
    return true;
  }
  function attempt(p, dx, dz) {
    const x = p.x + dx, z = p.z + dz;
    const y = floor(x, p.y, z);
    if (y === undefined || !clear(p, {x, y, z})) return false;
    p.set(x, y, z);
    return true;
  }
  return {
    place(anchor) {
      const [x, y, z] = anchor;
      const height = floor(x, y, z);
      if (height === undefined || Math.abs(height - y) > 0.2) throw Error('Navigation anchor has no floor');
      const p = new THREE.Vector3(x, height, z);
      if ([[1,0],[-1,0],[0,1],[0,-1]].some(([dx,dz]) => !clear(p, {x:x+dx*.03,y:height,z:z+dz*.03}))) {
        throw Error('Navigation anchor is obstructed');
      }
      return p;
    },
    move(p, dx, dz) {
      if (!dx && !dz) return;
      const steps = Math.ceil(Math.hypot(dx, dz) / 0.08);
      dx /= steps;
      dz /= steps;
      for (let step = 0; step < steps; step++) {
        if (!attempt(p, dx, dz) && !(dx && attempt(p, dx, 0)) && dz) attempt(p, 0, dz);
      }
    }
  };
}

export function createArchitectureStudy(scene, camera, renderer) {
  const daylight = createStudyDaylight(scene, renderer, STUDY_LAYER);
  const slot = createAssetSlot(value => {
    dispose(value.visual);
    dispose(value.collision);
  });
  let current = null;
  const surfaceTime = {value: 0};
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  return {
    get active() { return current; },
    updateLighting() {
      if (!current) return;
      surfaceTime.value = reducedMotion.matches ? 0 : performance.now() * .001;
      daylight.update(current.position);
    },
    goTo(id) {
      const anchor = current?.site.asset.navigation_anchors.find(point => point.id === id);
      if (!anchor) return false;
      current.position.copy(current.physics.place(anchor.position_m));
      return true;
    },
    clear() {
      current = null;
      slot.clear();
      daylight.clear();
      camera.layers.set(0);
    },
    async enter(pack, site, compact) {
      const lod = selectLod(site.asset, compact && site.asset.lods.length > 1 ? 1 : 0, MAX_BYTES);
      const ready = await slot.load(async signal => {
        if (!lod) throw Error('No compatible level of detail');
        const visual = new THREE.Group(), collision = new THREE.Group();
        try {
          const ground = site.asset.study_ground;
          const files = [[lod, visual], [site.asset.collision, collision]];
          if (ground) files.push([ground.visual, visual], [ground.collision, collision]);
          const buffers = await Promise.all(files.map(([file]) => fetchVerifiedGLB(file, pack.root, signal)));
          for (const [index, [file, group]] of files.entries()) {
            signal.throwIfAborted();
            const root = (await loader.parseAsync(buffers[index], '')).scene;
            group.add(root);
            assertBounds(root, file.bounds);
          }
          collision.updateMatrixWorld(true);
          const physics = createStudyCollision(collision);
          const position = physics.place(site.arrival.position_m);
          visual.traverse(object => object.layers.set(STUDY_LAYER));
          shadeStudySurfaces(visual, compact, surfaceTime);
          return {site, visual, collision, physics, position, lod: lod.level};
        } catch (error) {
          dispose(visual);
          dispose(collision);
          throw error;
        }
      });
      if (!ready) {
        if (slot.error) console.warn('Study load failed:', slot.error.message);
        return false;
      }
      current = slot.value;
      scene.add(current.visual);
      camera.layers.set(STUDY_LAYER);
      try {
        daylight.enter(current.visual, current.position, compact);
      } catch (error) {
        daylight.clear();
        console.warn('Study daylight unavailable:', error.message);
      }
      return true;
    }
  };
}
