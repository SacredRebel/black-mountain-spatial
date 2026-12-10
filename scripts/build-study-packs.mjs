import {createHash} from 'node:crypto';
import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {Box3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {preflightGLB, validateCatalog} from '../twin/asset-preflight.mjs';
import {createStudyCollision} from '../twin/architecture-study.mjs';

const delivery = resolve(process.argv[2] || '../v21b-delivery');
const assetVersion = process.argv[3] || '1.0.0';
if (!/^\d{1,6}\.\d{1,6}\.\d{1,6}$/.test(assetVersion)) throw Error('Expected a numeric asset version');
const packRoot = resolve('models/study-packs');
const loader = new GLTFLoader();
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const definitions = [
  {
    id:'oak-sanctuary', name:'Oak Sanctuary Estate', heading:0,
    description:'Walk from the arrival path to the two-level residence. Follow the terrace to the gardens and natural pool.',
    source:'build_oak_estate.py', visual:['oak-sanctuary.glb','oak-sanctuary-mobile.glb'],
    collision:'oak-sanctuary-collision.glb',
    ground:['oak-estate-study-ground.glb','oak-estate-study-ground-collision.glb'],
    navigation:'navigation.json', arrival:'arrival'
  },
  {
    id:'majestic-studios', name:'Majestic Studios', heading:0,
    description:'Enter through the production wing and follow the corridor into the soundstage and curved LED volume.',
    source:'build_majestic.py', visual:['majestic-studios.desktop.glb','majestic-studios.mobile-vr.glb'],
    collision:'majestic-studios.collision.glb',
    navigation:'majestic-studios.navigation.json', arrival:'arrival'
  },
  {
    id:'living-water', name:'Living Water Sanctuary', heading:0,
    description:'Cross the arrival causeway into the water pavilion, then follow the bridges to the gardens.',
    source:'build_living_water.py', visual:['living-water.glb','living-water-mobile.glb'],
    collision:'living-water-collision.glb',
    navigation:'navigation.json', arrival:'south-plaza'
  }
];

async function ingest(site, name, role) {
  const src = join(delivery, site.id, name);
  const bytes = await readFile(src);
  const gltf = preflightGLB(bytes);
  const parsed = await loader.parseAsync(Uint8Array.from(bytes).buffer, '');
  const {scene} = parsed;
  scene.updateMatrixWorld(true);
  const box = new Box3().setFromObject(scene, true);
  const path = 'models/' + site.id + '/' + role + '.glb';
  const out = join(packRoot, path);
  await mkdir(join(packRoot,'models',site.id), {recursive:true});
  await copyFile(src,out);
  let triangles = 0, primitiveDraws = 0;
  scene.traverse(mesh => {
    if (!mesh.isMesh) return;
    triangles += (mesh.geometry.index?.count ?? mesh.geometry.attributes.position.count) / 3;
    primitiveDraws += Array.isArray(mesh.material) ? mesh.geometry.groups.length : 1;
  });
  return {
    scene, report:{asset:site.id,role,bytes:bytes.length,triangles,primitiveDraws,materials:gltf.materials?.length??0},
    entry:{path,bytes:bytes.length,sha256:hash(bytes),bounds:{min:box.min.toArray(),max:box.max.toArray()}}
  };
}

const prepared = [];
const reports = [];
for (const site of definitions) {
  try {
    const map=await Promise.all([
      ...site.visual.map((file, i)=>ingest(site,file,'lod-'+i)),
      ingest(site,site.collision,'collision'),
      ...(site.ground || []).map((file, i)=>ingest(site,file,i===0?'ground':'ground-collision'))
    ]);
    const [desktop,compact,collision,ground,groundCollision]=map;
    if (groundCollision) {
      collision.scene.add(groundCollision.scene);
      collision.scene.updateMatrixWorld(true);
    }
    const physics = createStudyCollision(collision.scene);
    const metadata=JSON.parse(await readFile(join(delivery,site.id,site.navigation),'utf8'));
    const anchors=Array.isArray(metadata.anchors)
      ? metadata.anchors.map(({id,position})=>[id,position])
      : Object.entries(metadata.anchors);
    const sourceFile = metadata.build_source || site.source;
    if (typeof sourceFile !== 'string' || !/^[a-z][a-z0-9_]*\.py$/.test(sourceFile)) {
      throw Error('Invalid Blender build source');
    }
    const navigation_anchors=anchors.map(([id,position_m])=>({id,position_m}));
    for (const anchor of navigation_anchors) {
      try { physics.place(anchor.position_m); }
      catch (error) { throw Error(anchor.id + ': ' + error.message); }
    }
    prepared.push({
      site:{id:site.id,name:site.name,description:site.description,heading:site.heading,arrival:site.arrival},
      asset:{id:site.id,version:assetVersion,authority:'proposal',placement:null,units:'m',axes:'gltf-y-up',
        source_sha256:hash(await readFile(join(delivery,site.id,sourceFile))),
        material_refs:[],navigation_anchors,lods:[desktop,compact].map(({entry},level)=>({level,...entry})),
        collision:collision.entry,
        ...(ground?{study_ground:{visual:ground.entry,collision:groundCollision.entry}}:{})}
    });
    reports.push(...map.map(x=>x.report));
  } catch (error) {
    if (process.env.STUDY_ALLOW_PARTIAL !== '1') throw error;
    console.warn(site.name + ' skipped: ' + error.message);
  }
}
if (!prepared.length) throw Error('No complete study destinations');
async function writePack(id,name,file,entries) {
  const pack={schema:1,id,name,authority:'synthetic',frame:'local-metres',
    destinations:entries.map(row=>row.site),
    architecture:{schema:1,pack_id:id,assets:entries.map(row=>row.asset)}};
  validateCatalog(pack.architecture,id);
  await writeFile(join(packRoot,file),JSON.stringify(pack,null,2)+'\n');
}
await writePack('black-mountain-studies','Black Mountain design studies','pack.json',prepared);
await writePack('synthetic-community','Second community study fixture','synthetic-pack.json',prepared.slice(-1));
await writeFile(join(delivery,'runtime-model-metrics.json'),JSON.stringify(reports,null,2)+'\n');
console.table(reports);
