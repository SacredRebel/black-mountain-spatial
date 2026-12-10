// Runs the existing B1 preflight, pinned loader and study collision adapter against this asset.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {Box3} from 'three';
import {preflightGLB, validateCatalog} from '../../twin/asset-preflight.mjs';
import {createStudyCollision} from '../../twin/architecture-study.mjs';

const input = new URL('./', import.meta.url);
const nav = JSON.parse(await readFile(new URL('majestic-studios.navigation.json', input), 'utf8'));
const source = await readFile(new URL('majestic-studios.blend', input));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const loader = new GLTFLoader();
const measurements = {};
let physics;
for (const variant of ['desktop', 'mobile-vr', 'collision']) {
  const file = 'majestic-studios.' + variant + '.glb';
  const bytes = await readFile(new URL(file, input));
  const document = preflightGLB(bytes);
  const result = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  const bounds = new Box3().setFromObject(result.scene, true);
  const primitives = document.meshes.flatMap(mesh => mesh.primitives);
  measurements[variant] = {
    path: 'models/majestic-studios/' + file.replaceAll('.', '-').replace(/-glb$/, '.glb'),
    bytes: bytes.length,
    sha256: sha256(bytes),
    bounds: {min: bounds.min.toArray(), max: bounds.max.toArray()},
    triangles: primitives.reduce((sum, primitive) => sum + document.accessors[primitive.indices].count / 3, 0),
    meshPrimitives: primitives.length,
    materials: document.materials.length,
  };
  if (variant === 'collision') {
    assert.deepEqual(document.nodes.map(node => node.name).sort(), ['blocking', 'walkable']);
    physics = createStudyCollision(result.scene);
  }
}
const anchors = new Map(nav.anchors.map(point => [point.id, point.position]));
for (const [id, position] of anchors) assert(physics.place(position), id);
const traversed = [];
for (const [a, b] of nav.bidirectionalLinks) {
  for (const [from, to] of [[a, b], [b, a]]) {
    const start = physics.place(anchors.get(from));
    const finish = physics.place(anchors.get(to));
    physics.move(start, finish.x - start.x, finish.z - start.z);
    assert(start.distanceTo(finish) < .025, from + ' to ' + to + ' blocked at ' + start.toArray());
    traversed.push([from, to]);
  }
}
const wall = physics.place([-18, 0, 14.3]);
physics.move(wall, 0, 1.6);
assert(wall.z <= 14.63, 'Solid south soundstage wall must block movement');
const edge = physics.place(anchors.get('arrival'));
physics.move(edge, 0, 2);
assert(edge.z <= 18, 'Study floor must prevent departure off its collision boundary');
const registration = {
  id: nav.assetId, version: '1.0.0', source_sha256: sha256(source),
  authority: 'proposal', placement: null, units: 'm', axes: 'gltf-y-up',
  lods: [{level: 0, ...measurements.desktop}, {level: 1, ...measurements['mobile-vr']}],
  collision: measurements.collision,
  material_refs: ['limestone', 'oak', 'bronze', 'acoustic-felt'],
  navigation_anchors: [...anchors].map(([id, position_m]) => ({id, position_m})),
};
const catalog = validateCatalog({schema: 1, pack_id: 'majestic-study', assets: [registration]}, 'majestic-study');
assert.equal(catalog.length, 1);
await writeFile(new URL('majestic-studios.validation.json', input), JSON.stringify({
  sourceBytes: source.length, measurements, navigation: {
    anchorsPlaced: anchors.size, directedRoutesTraversed: traversed, wallBlockedAt: wall.toArray(),
    floorBoundaryBlockedAt: edge.toArray(),
  },
}, null, 2) + '\n');
await writeFile(new URL('majestic-studios.registration.json', input), JSON.stringify(registration, null, 2) + '\n');
console.log(JSON.stringify({measurements, anchorsPlaced: anchors.size, directedRoutesTraversed: traversed.length}, null, 2));
