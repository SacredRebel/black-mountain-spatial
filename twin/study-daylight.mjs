import * as THREE from 'three';

const SKY_WIDTH = 128;
const SKY_HEIGHT = 64;
const SUN_OFFSET = new THREE.Vector3(-23, 27, 15);

function makeSky() {
  const data = new Float32Array(SKY_WIDTH * SKY_HEIGHT * 4);
  const sunDirection = SUN_OFFSET.clone().normalize();
  const zenith = new THREE.Color('#6598c3');
  const horizon = new THREE.Color('#f9e5c7');
  const ground = new THREE.Color('#574d3c');
  const color = new THREE.Color();
  for (let row = 0; row < SKY_HEIGHT; row++) {
    const latitude = Math.PI * ((row + .5) / SKY_HEIGHT - .5);
    const y = Math.sin(latitude);
    for (let col = 0; col < SKY_WIDTH; col++) {
      const longitude = 2 * Math.PI * ((col + .5) / SKY_WIDTH - .5);
      const x = Math.cos(latitude) * Math.cos(longitude);
      const z = Math.cos(latitude) * Math.sin(longitude);
      color.copy(horizon).lerp(y >= 0 ? zenith : ground, Math.abs(y) ** .38);
      const cosine = x * sunDirection.x + y * sunDirection.y + z * sunDirection.z;
      const glow = Math.max(0, cosine) ** 96 * .3;
      const offset = (row * SKY_WIDTH + col) * 4;
      data.set([color.r + glow, color.g + glow * .77, color.b + glow * .44, 1], offset);
    }
  }
  const sky = new THREE.DataTexture(data, SKY_WIDTH, SKY_HEIGHT, THREE.RGBAFormat, THREE.FloatType);
  sky.mapping = THREE.EquirectangularReflectionMapping;
  sky.needsUpdate = true;
  return sky;
}

export function createStudyDaylight(scene, renderer, layer) {
  const sun = new THREE.DirectionalLight('#fff1dc', 2.1);
  const bounce = new THREE.HemisphereLight('#dbe9fa', '#c6ab86', .46);
  sun.layers.set(layer);
  bounce.layers.set(layer);
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, {left:-17, right:17, top:17, bottom:-17, near:.5, far:85});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = .035;
  sun.shadow.bias = -.0002;
  sun.shadow.autoUpdate = false;
  scene.add(sun, sun.target, bounce);

  let previous = null;
  let sky = null;
  let environment = null;
  const shadowCenter = new THREE.Vector3(Infinity, Infinity, Infinity);

  function update(position) {
    if (!previous || !sun.castShadow || shadowCenter.distanceToSquared(position) < 16) return;
    shadowCenter.copy(position);
    sun.target.position.copy(position);
    sun.position.copy(position).add(SUN_OFFSET);
    sun.shadow.needsUpdate = true;
  }

  return {
    update,
    enter(visual, position, compact) {
      previous = {
        background:scene.background, environment:scene.environment,
        intensity:scene.environmentIntensity, shadowEnabled:renderer.shadowMap.enabled
      };
      sky ??= makeSky();
      if (!environment) {
        const generator = new THREE.PMREMGenerator(renderer);
        try {
          environment = generator.fromEquirectangular(sky);
        } finally {
          generator.dispose();
        }
      }
      scene.background = sky;
      scene.environment = environment.texture;
      scene.environmentIntensity = .65;
      bounce.intensity = compact ? .60 : .46;
      sun.castShadow = !compact;
      renderer.shadowMap.enabled = !compact;
      sun.target.position.copy(position);
      sun.position.copy(position).add(SUN_OFFSET);
      if (!compact) {
        visual.traverse(mesh => {
          if (!mesh.isMesh) return;
          mesh.receiveShadow = true;
          mesh.castShadow = [mesh.material].flat().every(material => !material.transparent);
        });
        shadowCenter.set(Infinity, Infinity, Infinity);
        update(position);
      }
    },
    clear() {
      if (!previous) return;
      scene.background = previous.background;
      scene.environment = previous.environment;
      scene.environmentIntensity = previous.intensity;
      renderer.shadowMap.enabled = previous.shadowEnabled;
      previous = null;
      sun.castShadow = false;
      sun.shadow.map?.dispose();
      sun.shadow.map = null;
    }
  };
}
