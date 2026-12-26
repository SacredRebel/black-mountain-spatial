// Writes a plain copy of a meshopt-compressed or quantised GLB, float32 throughout, for tools that cannot read the packed one.
//   node unpack.mjs <app folder with node_modules> <in.glb> <out.glb>
import {createRequire} from 'node:module';import {pathToFileURL} from 'node:url';
const [app,from,to]=process.argv.slice(2),need=createRequire(app+'/package.json'),get=async n=>import(pathToFileURL(need.resolve(n)).href);
const {NodeIO}=await get('@gltf-transform/core'),{ALL_EXTENSIONS}=await get('@gltf-transform/extensions'),{dequantize}=await get('@gltf-transform/functions'),{MeshoptDecoder}=await get('meshoptimizer');
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder}),doc=await io.read(from);
await doc.transform(dequantize());for(const e of doc.getRoot().listExtensionsUsed())if(/meshopt|quantization/.test(e.extensionName))e.dispose();await io.write(to,doc);
