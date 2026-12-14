import * as THREE from 'three';

const PATTERNS = [
  [/pond|lagoon|\bwater\b/i, 'water'],
  [/\boak\b|timber/i, 'wood'],
  [/travertine|limestone|concrete|basalt|plaster|paving|gypsum|mineral|stone/i, 'mineral'],
  [/felt|upholstery|linen|flax|textile/i, 'fabric'],
  [/meadow|gravel|mulch|soil|\bearth\b/i, 'ground']
];

const SIZE = 128;
const tiles = new Map();
const SETTINGS = {
  wood: {octaves:[4, 16, 64], grain:3, frequency:1.2, amplitude:.0018, contrast:.28},
  mineral: {octaves:[4, 20, 64], grain:1, frequency:1.9, amplitude:.003, contrast:.24},
  fabric: {octaves:[12, 40, 64], grain:1, frequency:5, amplitude:.001, contrast:.18},
  ground: {octaves:[3, 12, 52], grain:1, frequency:.67, amplitude:.012, contrast:.33}
};

function createTile({octaves, grain}) {
  const data = new Uint8Array(SIZE * SIZE);
  let random = 1789;
  const grids = octaves.map(frequency =>
    Array.from({length: frequency * frequency}, () => {
      random = (Math.imul(random, 1664525) + 1013904223) >>> 0;
      return random / 2 ** 32;
    })
  );
  const curve = f => f * f * (3 - 2 * f);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const result = grids.reduce((value, grid, octave) => {
        const n = octaves[octave];
        const u = x * n / SIZE;
        // Make the stretched grain seamless by wrapping its coarser Y grid.
        const rows = Math.max(1, Math.floor(n / grain));
        const vy = y * rows / SIZE;
        const i = Math.floor(u), j = Math.floor(vy);
        const a = curve(u - i), b = curve(vy - j);
        const next = (j + 1) % rows;
        const left = grid[j * n + i] * (1 - b) + grid[next * n + i] * b;
        const right = grid[j * n + (i + 1) % n] * (1 - b) + grid[next * n + (i + 1) % n] * b;
        return value + (left * (1 - a) + right * a) * [.50, .32, .18][octave];
      }, 0);
      data[y * SIZE + x] = Math.round(result * 255);
    }
  }
  const tile = new THREE.DataTexture(data, SIZE, SIZE, THREE.RedFormat);
  tile.wrapS = tile.wrapT = THREE.RepeatWrapping;
  tile.magFilter = THREE.LinearFilter;
  tile.minFilter = THREE.LinearMipmapLinearFilter;
  tile.generateMipmaps = true;
  tile.needsUpdate = true;
  return tile;
}

const COMMON = `
varying vec3 studyPosition;
uniform float studyTime;
uniform sampler2D studyTile;

vec3 studyBump(vec3 n, vec3 p, float h) {
  vec3 dx = dFdx(p), dy = dFdy(p);
  vec3 tx = cross(dy, n), ty = cross(n, dx);
  float det = dot(dx, tx);
  vec3 gradient = sign(det) * (dFdx(h)*tx + dFdy(h)*ty);
  return normalize(max(abs(det), 1e-10)*n - gradient);
}
`;

function surfaceCode(surface) {
  if (surface === 'water') return `
    vec2 q = studyPosition.xz;
    float a = sin(dot(q, vec2(8.1, 4.6)) + studyTime*1.6);
    float b = sin(dot(q, vec2(-5.7, 11.3)) - studyTime*2.1);
    float detail = .5 + .26*a + .19*b;
    float amplitude = .012;
    float contrast = .1;
  `;
  const {frequency, amplitude, contrast} = SETTINGS[surface];
  return `
    vec3 axis = abs(cross(dFdx(studyPosition), dFdy(studyPosition)));
    // Compute the gradients before selecting a projection at mesh edges.
    vec3 p = studyPosition * ${frequency.toFixed(4)};
    vec3 dx = dFdx(p), dy = dFdy(p);
    float detail;
    if (axis.y >= max(axis.x, axis.z)) detail = textureGrad(studyTile, p.xz, dx.xz, dy.xz).r;
    else if (axis.x >= axis.z) detail = textureGrad(studyTile, p.zy, dx.zy, dy.zy).r;
    else detail = textureGrad(studyTile, p.xy, dx.xy, dy.xy).r;
    float amplitude = ${amplitude.toFixed(4)};
    float contrast = ${contrast.toFixed(4)};
  `;
}

export function shadeStudySurfaces(visual, compact, time) {
  const materials = new Set();
  visual.traverse(mesh => {
    if (mesh.isMesh) for (const material of [mesh.material].flat()) materials.add(material);
  });
  for (const material of materials) {
    if (!material.isMeshStandardMaterial) continue;
    const match = PATTERNS.find(([pattern]) => pattern.test(material.name));
    if (!match || /canopy|live oak|oak leaf|reeds|bark/i.test(material.name)) continue;
    const surface = match[1];
    if (compact && surface !== 'water') continue;
    if (surface === 'water') material.roughness = .19;
    else if (!tiles.has(surface)) tiles.set(surface, createTile(SETTINGS[surface]));
    material.onBeforeCompile = shader => {
      shader.uniforms.studyTime = time;
      shader.uniforms.studyTile = {value: tiles.get(surface) ?? null};
      shader.vertexShader = 'varying vec3 studyPosition;\n' + shader.vertexShader.replace(
        '#include <project_vertex>',
        'studyPosition = (modelMatrix * vec4(transformed, 1.0)).xyz;\n#include <project_vertex>'
      );
      shader.fragmentShader = COMMON + shader.fragmentShader.replace(
        '#include <color_fragment>',
        '#include <color_fragment>\n' + surfaceCode(surface) +
        'diffuseColor.rgb *= 1.0 + contrast * (detail - 0.5);'
      ).replace(
        '#include <normal_fragment_maps>',
        '#include <normal_fragment_maps>\nnormal = studyBump(normal, -vViewPosition, (detail - 0.5) * amplitude);'
      );
    };
    material.customProgramCacheKey = () => 'study-surface-' + surface;
  }
}
