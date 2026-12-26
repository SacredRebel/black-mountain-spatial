// Turns worlds that exist only as drawing code into model files, by calling the worlds' own builders. Nothing is redrawn here.
import * as THREE from 'three';
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';
import {mergeGeometries, mergeVertices} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {Land, PLACES, SPOTS} from '@worlds/skysea/plan';
import {buildGround, buildReef, buildTrees} from '@worlds/skysea/land';
import {buildPlaces} from '@worlds/skysea/places';
import {buildStag} from '@worlds/skysea/stag';
import {buildWhales} from '@worlds/skysea/sky';
import {buildTideDoor} from '@worlds/skysea/door';
import {WORKS} from '@worlds/living-earth/civic';
import {commonsGeometry, workGeometry} from '@worlds/living-earth/civic-models';
import {eveningGeometry, lessonGeometry, pavilionGeometry, siteGeometry} from '@worlds/living-earth/tale/models';
import {floraSteps, leafTexture, sprayTexture} from '@worlds/living-earth/flora';
import {isTree, PLANTS, SPECIES_OF, topOf} from '@worlds/living-earth/nature/species';

type Out = {id: string; family: string; lod: number; root: THREE.Object3D; clips?: THREE.AnimationClip[]; note?: string; name?: string};
const std = (name: string, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({name, vertexColors: true, roughness: .8, metalness: 0, ...o});
/** The worlds' own shaders cannot live in a model file; colour, glow, transparency and sidedness can. */
const known = new Map<string, THREE.Material>();
function plain(m: any): THREE.Material | null {
  if (m.isShaderMaterial) return null;
  const glow = m.isMeshBasicMaterial, key = [glow, m.color?.getHexString(), m.side, m.transparent, m.opacity, Boolean(m.map), m.vertexColors, m.map?.uuid].join();
  if (!known.has(key)) known.set(key, glow && !m.map ? new THREE.MeshStandardMaterial({name: 'glow-' + m.color.getHexString(), color: m.color, emissive: m.color, emissiveIntensity: 2, side: m.side, transparent: m.transparent, opacity: m.opacity, vertexColors: false}) : std(m.map ? 'pictured' : 'painted' + (m.side === THREE.DoubleSide ? '-two-sided' : ''), {color: m.color, side: m.side, map: m.map ?? null, vertexColors: m.vertexColors, transparent: m.transparent, opacity: m.opacity}));
  return known.get(key)!;
}
function clean(g: THREE.BufferGeometry, keepUv = false) { const o = g.index ? g.toNonIndexed() : g.clone(); for (const k of Object.keys(o.attributes)) if (!['position', 'normal', 'color', ...(keepUv ? ['uv'] : [])].includes(k)) o.deleteAttribute(k); if (!o.attributes.normal) o.computeVertexNormals(); o.morphAttributes = {}; return o; }
/** Drops triangles without area and welds what is left. */
function tidy(g: THREE.BufferGeometry) { const p = g.attributes.position, a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), keep: number[] = []; for (let i = 0; i < p.count; i += 3) { a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2); if (b.sub(a).cross(c.sub(a)).length() > 1e-8) keep.push(i, i + 1, i + 2); }
  const o = new THREE.BufferGeometry(); for (const [k, v] of Object.entries(g.attributes)) { const n = v.itemSize, d = new Float32Array(keep.length * n); keep.forEach((q, i) => { for (let j = 0; j < n; j++) d[i * n + j] = v.getComponent(q, j); }); if (k === 'normal') for (let i = 0; i < keep.length; i++) { const l = Math.hypot(d[i * 3], d[i * 3 + 1], d[i * 3 + 2]); if (l > 1e-6) { d[i * 3] /= l; d[i * 3 + 1] /= l; d[i * 3 + 2] /= l; } else d[i * 3 + 1] = 1; } o.setAttribute(k, new THREE.BufferAttribute(d, n)); } return keep.length ? mergeVertices(o, 1e-4) : o; }
/** Every mesh and instance under `root`, in world space, by material. */
function flat(root: THREE.Object3D, each: (g: THREE.BufferGeometry, m: THREE.Material) => void) {
  root.updateMatrixWorld(true); root.traverse((o: any) => { if (!o.isMesh) return; const m = plain(Array.isArray(o.material) ? o.material[0] : o.material); if (!m) return; const base = clean(o.geometry, Boolean((m as any).map)), t = new THREE.Matrix4();
    if ((m as any).vertexColors && !base.attributes.color) base.setAttribute('color', new THREE.BufferAttribute(new Float32Array(base.attributes.position.count * 3).fill(1), 3));
    if (o.isInstancedMesh) for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, t); each(base.clone().applyMatrix4(t.premultiply(o.matrixWorld)), m); } else each(base.applyMatrix4(o.matrixWorld), m); });
}
const model = (id: string, parts: Map<THREE.Material, THREE.BufferGeometry[]>) => { const r = new THREE.Group(); r.name = id; for (const [m, l] of parts) { const names = Object.keys(l[0].attributes), g = tidy(mergeGeometries(l.map((q) => { for (const k of Object.keys(q.attributes)) if (!names.includes(k)) q.deleteAttribute(k); return q; }))!); if (!g.attributes.position.count) continue; const o = new THREE.Mesh(g, m); o.name = id + '-' + m.name; r.add(o); } return r; };
const put = (M: Map<THREE.Material, THREE.BufferGeometry[]>, m: THREE.Material, g: THREE.BufferGeometry) => { if (!M.has(m)) M.set(m, []); M.get(m)!.push(g); };

function skysea(): Out[] {
  const out: Out[] = [], land = new Land(), trees = buildTrees(land), world: any = buildPlaces(land, trees.trees), at = {...PLACES, ...SPOTS} as Record<string, {x: number; z: number; name?: string}>, sets = Object.fromEntries(Object.keys(at).map((k) => [k, new Map()])) as Record<string, Map<THREE.Material, THREE.BufferGeometry[]>>;
  // The world joins several places into one mesh; each triangle goes back to the place it stands nearest, whole pieces together.
  flat(world.group, (g, m) => { const p = g.attributes.position, n = p.count / 3, key = new Map<string, number>(), up: number[] = []; const top = (i: number): number => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, id = (i: number) => { const k = [p.getX(i), p.getY(i), p.getZ(i)].map((v) => Math.round(v * 500)).join(); if (!key.has(k)) { key.set(k, up.length); up.push(up.length); } return key.get(k)!; };
    const tri = Array.from({length: n}, (_, i) => { const a = id(i * 3), b = id(i * 3 + 1), c = id(i * 3 + 2); up[top(b)] = top(a); up[top(c)] = top(a); return a; }), low = new Map<number, [number, number, number]>();
    for (let i = 0; i < n; i++) { const q = top(tri[i]); for (let j = 0; j < 3; j++) { const y = p.getY(i * 3 + j), v = low.get(q); if (!v || y < v[0]) low.set(q, [y, p.getX(i * 3 + j), p.getZ(i * 3 + j)]); } }
    const home = new Map([...low].map(([q, [, x, z]]) => [q, Object.entries(at).map(([k, v]) => [k, Math.hypot(v.x - x, v.z - z)] as const).sort((a, b) => a[1] - b[1])[0][0]])), pick: Record<string, number[]> = {}; for (let i = 0; i < n; i++) (pick[home.get(top(tri[i]))!] ??= []).push(i);
    for (const [k, l] of Object.entries(pick)) { const o = new THREE.BufferGeometry(); for (const [a, v] of Object.entries(g.attributes)) { const s = v.itemSize, d = new Float32Array(l.length * 3 * s); l.forEach((t, i) => d.set((v.array as Float32Array).subarray(t * 3 * s, (t * 3 + 3) * s), i * 3 * s)); o.setAttribute(a, new THREE.BufferAttribute(d, s)); } o.translate(-at[k].x, -land.height(at[k].x, at[k].z), -at[k].z); put(sets[k], m, o); } });
  for (const [k, M] of Object.entries(sets)) if (M.size) out.push({id: 'skysea-' + k, family: 'sky-sea', lod: 0, root: model('skysea-' + k, M), name: at[k].name, note: `stands at x ${at[k].x}, z ${at[k].z} in Skysea`});
  const G = new Map(); flat(buildGround(land), (g, m) => put(G, m, g)); out.push({id: 'skysea-land', family: 'sky-sea', lod: 0, root: model('skysea-land', G), name: 'The land of Skysea'});
  const kinds = trees.group.children.filter((o: any) => o.isInstancedMesh) as THREE.InstancedMesh[]; kinds.forEach((o, i) => { const kind = Math.floor(i / 3), lod = i % 3, id = 'skysea-coral-tree-' + (kind + 1), M = new Map(); put(M, plain(o.material)!, clean(o.geometry)); out.push({id, family: 'sky-sea', lod, root: model(id, M)}); });
  (buildReef(land).group.children as THREE.InstancedMesh[]).forEach((o, i) => { const id = 'skysea-reef-' + ['fan', 'sponge', 'starfish', 'pebbles'][i], M = new Map(); put(M, plain(o.material)!, clean(o.geometry)); out.push({id, family: 'sky-sea', lod: 0, root: model(id, M)}); });
  const w = buildWhales().list[0].mesh, W = new Map(); put(W, plain(w.material)!, clean(w.geometry)); out.push({id: 'skysea-whale', family: 'sky-sea', lod: 0, root: model('skysea-whale', W), note: 'one unit is one metre at size 1; the world uses 0.7 to 2.3'});
  const d = new Map(); flat(buildTideDoor({}).root, (g, m) => put(d, m, g)); out.push({id: 'skysea-tide-door', family: 'portals', lod: 0, root: model('skysea-tide-door', d), name: 'Tide door', note: 'the moving water skin is a shader and stays in the world'});
  // The stag keeps its joints, and its own walk is written down as clips.
  for (const rider of [true, false]) { const id = rider ? 'skysea-stag-and-rider' : 'skysea-stag', flatLand = {height: () => 0} as any, clips: THREE.AnimationClip[] = [], bones = (s: any) => { const l: THREE.Object3D[] = []; s.root.traverse((o: any) => { if (!o.isMesh) { o.name = 'joint-' + l.length; l.push(o); } }); return l; };
    const show = buildStag({rider}); show.seed = 0; show.pose(1, 0, flatLand); const names = bones(show);
    for (const [name, speed] of [['stand', 0], ['walk', 1.8], ['trot', 5], ['gallop', 11]] as const) { const s = buildStag({rider}); s.seed = 0; s.speed = speed; const L = bones(s); for (let i = 0; i < 120; i++) s.pose(1 / 30, 0, flatLand); const before = s.phase; s.pose(1 / 240, 0, flatLand); const rate = ((s.phase - before + 1) % 1) * 240, len = speed ? 1 / rate : Math.PI * 2 / 1.4, n = speed ? 24 : 32, P = L.map(() => [] as number[]), Q = L.map(() => [] as number[]), T: number[] = []; for (let k = 0; k <= n; k++) { T.push(len * k / n); L.forEach((o, i) => { P[i].push(...o.position.toArray()); Q[i].push(...o.quaternion.toArray()); }); s.pose(len / n, speed ? 0 : len * (k + 1) / n, flatLand); }
      clips.push(new THREE.AnimationClip(name, len, L.flatMap((o, i) => i ? [new THREE.VectorKeyframeTrack(o.name + '.position', T, P[i]), new THREE.QuaternionKeyframeTrack(o.name + '.quaternion', T, Q[i])] : []))); }
    show.root.traverse((o: any) => { if (o.isMesh) { const g = clean(o.geometry); if (!g.attributes.color) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 3).fill(1), 3)); o.geometry = tidy(g); o.material = plain(o.material); } }); show.root.name = id; void names;
    const hold = new THREE.Group(); hold.name = id + '-asset'; hold.add(show.root); if (!rider) { const drop: THREE.Object3D[] = []; show.root.traverse((o) => { if (!o.visible) drop.push(o); }); drop.forEach((o) => o.removeFromParent()); for (const c of clips) c.tracks = c.tracks.filter((t) => show.root.getObjectByName(t.name.split('.')[0])); }
    out.push({id, family: 'characters', lod: 0, root: hold, clips, note: 'jointed parts, no skin; clips stand, walk, trot, gallop'}); }
  return out;
}
const shape = (id: string, g: THREE.BufferGeometry) => { const M = new Map(); put(M, std('painted'), clean(g)); return model(id, M); };
function earth(): Out[] {
  const out: Out[] = [], level = () => 0; for (const w of WORKS) for (const stage of [1, 2, 3]) out.push({id: `earth-${w.id}` + (stage < 3 ? `-stage-${stage}` : ''), family: 'agriculture-and-community', lod: 0, root: shape('earth-' + w.id, workGeometry(w.id, stage)), name: w.name, note: stage < 3 ? w.stages[stage - 1] : 'finished'});
  out.push({id: 'earth-commons', family: 'agriculture-and-community', lod: 0, root: shape('earth-commons', commonsGeometry(99)), name: 'The commons'}, {id: 'earth-evening-fire', family: 'agriculture-and-community', lod: 0, root: shape('earth-evening-fire', eveningGeometry())}, {id: 'earth-lesson-board', family: 'agriculture-and-community', lod: 0, root: shape('earth-lesson-board', lessonGeometry())});
  for (const k of ['spring', 'stream', 'ground', 'path'] as const) out.push({id: 'earth-mended-' + k, family: 'landscape', lod: 0, root: shape('earth-mended-' + k, siteGeometry(k, 3, level))});
  for (const [plan, wall, roof] of [['round', 'earth', 'cone'], ['square', 'timber', 'gable'], ['long', 'reed', 'garden']] as const) out.push({id: `earth-pavilion-${plan}`, family: 'agriculture-and-community', lod: 0, root: shape(`earth-pavilion-${plan}`, pavilionGeometry({plan, wall, roof, face: 'south', open: 2, trim: 'teal'} as any)), note: `one of the pavilions a player can build: ${wall} walls, ${roof} roof`});
  return out;
}
function plants(): Out[] {
  const S = floraSteps(true), out: Out[] = [], spray = sprayTexture(), fine = sprayTexture(true);
  for (const k of PLANTS) { const sp: any = SPECIES_OF[k], tall = isTree(k) ? sp.tall[1] : (sp.tall[0] + sp.tall[1]) / 2, map = isTree(k) ? leafTexture(k as any) : sp.fine ? fine : spray, leaf = std('leaves', {map, alphaTest: .42, side: THREE.DoubleSide, roughness: .7}), body = std(isTree(k) ? 'wood' : 'plant', {side: THREE.DoubleSide});
    for (const [lod, l] of S.levels[k].entries()) for (const [i, g0] of l.entries()) { const src = g0.index ? g0.toNonIndexed() : g0, uv = src.attributes.uv, lf = src.attributes.leaf, n = src.attributes.position.count / 3, sides: [number[], number[]] = [[], []]; for (let t = 0; t < n; t++) sides[lf && uv && lf.getX(t * 3) > .5 && uv.getX(t * 3) > -.5 ? 0 : 1].push(t);
      const M = new Map(); for (const [s, tr] of sides.entries()) { if (!tr.length) continue; const g = new THREE.BufferGeometry(); for (const a of s ? ['position', 'normal', 'color'] : ['position', 'normal', 'color', 'uv']) { const v = src.attributes[a]; if (!v) continue; const z = v.itemSize, d = new Float32Array(tr.length * 3 * z); tr.forEach((t, q) => { for (let j = 0; j < 3 * z; j++) d[q * 3 * z + j] = v.array[t * 3 * z + j]; }); g.setAttribute(a, new THREE.BufferAttribute(d, z)); } if (!g.attributes.color) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(tr.length * 9).fill(1), 3)); g.scale(tall, tall, tall); put(M, s ? body : leaf, g); }
      const id = `earth-${k}-${i + 1}`; out.push({id, family: 'landscape', lod, root: model(id, M), name: `${sp.name}${sp.latin ? ` (${sp.latin})` : ''}`, note: `${tall} m tall as drawn; the world grows it from ${sp.tall[0]} to ${sp.tall[1]} m`}); } }
  void topOf; return out;
}
let all: Out[] = [];
(window as any).__worlds = {
  list(which: string) { all = ({skysea, earth, plants} as any)[which](); return all.map((a, i) => ({i, id: a.id, family: a.family, lod: a.lod, note: a.note, name: a.name, clips: a.clips?.map((c) => c.name)})); },
  async glb(i: number) { const a = all[i], b = await new GLTFExporter().parseAsync(a.root, {binary: true, animations: a.clips ?? [], onlyVisible: true}) as ArrayBuffer, u = new Uint8Array(b); let s = ''; for (let k = 0; k < u.length; k += 32768) s += String.fromCharCode(...u.subarray(k, k + 32768)); return btoa(s); },
};
