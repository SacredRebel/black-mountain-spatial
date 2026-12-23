// Checks the L66 runtime files with the same code Black Mountain Spatial uses to admit a study pack, and writes a measured catalog.
//   node --import ./hook verify_runtime_l66.mjs DELIVERY_DIR CATALOG_OUT      (three must be resolvable; see README-L66.md)
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {Box3, Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {preflightGLB, validateCatalog} from '../../../twin/asset-preflight.mjs';
import {createStudyCollision} from '../../../twin/architecture-study.mjs';

const [dir, out] = process.argv.slice(2), id = 'lemuria-signature-estate';
const sha = b => createHash('sha256').update(b).digest('hex');
async function file(name, role) {
  const bytes = await readFile(join(dir, name));
  preflightGLB(bytes);
  const {scene} = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
  scene.updateMatrixWorld(true);
  const b = new Box3().setFromObject(scene, true);
  let triangles = 0, draws = 0; const doors = [];
  scene.traverse(o => { if (o.isMesh) { triangles += o.geometry.index.count / 3; draws++; } if (o.userData.interactive === 'door') doors.push(o.name); });
  return {scene, doors, facts: {file: name, role, triangles, draws}, entry: {path: `models/${id}/${role}.glb`, bytes: bytes.length, sha256: sha(bytes), bounds: {min: b.min.toArray(), max: b.max.toArray()}}};
}
const [a, b, c] = [await file(`${id}.glb`, 'lod-0'), await file(`${id}-mobile.glb`, 'lod-1'), await file(`${id}-collision.glb`, 'collision')];
const nav = JSON.parse(await readFile(join(dir, 'navigation.json'), 'utf8')), physics = createStudyCollision(c.scene);
for (const n of nav.anchors) physics.place(n.position);                    // throws when an anchor has no floor or is obstructed
const walker = new Vector3(0, -.06, 48);                                    // walk the ceremonial axis with the real controller
for (let i = 0; i < 580; i++) physics.move(walker, 0, -.1);
const catalog = {schema: 1, pack_id: 'lemuria-masterworks', assets: [{id, version: '1.0.0', authority: 'proposal', placement: null, units: 'm', axes: 'gltf-y-up', source_sha256: sha(await readFile(join(dir, nav.build_source))),
  material_refs: [], navigation_anchors: nav.anchors.map(n => ({id: n.id, position_m: n.position})), lods: [{level: 0, ...a.entry}, {level: 1, ...b.entry}], collision: c.entry}]};
validateCatalog(catalog, 'lemuria-masterworks');
const pack = {schema: 1, id: 'lemuria-masterworks', name: 'Lemuria architectural masterworks', authority: 'synthetic', frame: 'local-metres',
  destinations: [{id, name: 'Lemuria Signature Estate', description: 'Enter through the gate, cross the ceremonial garden and arrive in the great room.', heading: 0, arrival: 'arrival'}], architecture: catalog};
await writeFile(out, JSON.stringify(pack, null, 1) + '\n');
console.log(JSON.stringify({files: [a, b, c].map(x => ({...x.facts, bytes: x.entry.bytes})), doors: a.doors.length, anchors_placed: nav.anchors.length, axis_walk_stops_at: walker.toArray().map(v => +v.toFixed(2)), preflight: 'passed', catalog: 'valid'}, null, 1));
