// M2: one small picture of every real model in twin/data/placements.json, taken once from the model itself.
// Renders each near model at a three-quarter view, 360 × 240, and prints it as "THUMB <file> <base64 webp>" for the
// branch to store under twin/data/thumbs/. Same pinned Playwright and three as the other browser checks.
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,statSync,existsSync} from 'node:fs';
import {join,resolve,extname} from 'node:path';
import {thumbOf} from '../twin/collection.mjs';
const deps=process.env.PW_ROOT; if(!deps)throw Error('PW_ROOT required');
const {chromium}=createRequire(join(deps,'package.json'))('playwright');
const three=resolve(deps,'node_modules/three');
let PAGE='';
const server=createServer((req,res)=>{ try{ const path=decodeURIComponent(new URL(req.url,'http://localhost').pathname); if (path==='/'){ res.writeHead(200,{'Content-Type':'text/html'}); res.end(PAGE); return; } const repo=resolve(new URL('..',import.meta.url).pathname), file=path.startsWith('/three/')?resolve(three,'.'+path.slice(6)):resolve(repo,'.'+path);
  if(!(file.startsWith(three+'/')||file.startsWith(repo+'/'))||!statSync(file).isFile())throw 0; res.writeHead(200,{'Content-Type':/\.m?js$/.test(file)?'text/javascript':'application/octet-stream'}); res.end(readFileSync(file)); }catch{ res.writeHead(404); res.end(); } });
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port;
const rows=JSON.parse(readFileSync(new URL('../twin/data/placements.json',import.meta.url),'utf8')).placements;
// A model that Lemuria Worlds has not published yet is read from the delivery folder of its lane, the same bytes (manifest.json there).
const here=url=>{ const p='docs/master-plan/l70-residences/models/'+url.split('/').pop(); return existsSync(new URL('../'+p,import.meta.url))?'/'+p:null; };
const seen=new Set(), jobs=rows.filter(r=>r.model&&!seen.has(r.model)&&seen.add(r.model)).map(r=>({file:thumbOf(r.model).split('/').pop(), url:here(r.file)||(/^https:/.test(r.file)?r.file:'/twin/'+r.file), turn:r.turn||0})).filter(j=>!process.env.ONLY_MISSING||!existsSync(new URL('../twin/data/thumbs/'+j.file,import.meta.url)));
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const page=await browser.newPage({viewport:{width:360,height:240}});
PAGE=`<!doctype html><body style="margin:0"><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); r.setSize(360,240); r.outputColorSpace=THREE.SRGBColorSpace; r.toneMapping=THREE.ACESFilmicToneMapping; document.body.append(r.domElement);
const scene=new THREE.Scene(); scene.background=new THREE.Color('#17403a');
scene.add(new THREE.HemisphereLight('#fff6e0','#3b4a32',1.4)); const sun=new THREE.DirectionalLight('#fff1d6',2.4); sun.position.set(-40,60,50); scene.add(sun);
const cam=new THREE.PerspectiveCamera(30,1.5,.1,5000), load=new GLTFLoader();
window.shoot=async(url,turn)=>{ const g=(await load.loadAsync(url)).scene; g.rotation.y=turn*Math.PI/180; scene.add(g);
  const box=new THREE.Box3().setFromObject(g), c=box.getCenter(new THREE.Vector3()), s=box.getSize(new THREE.Vector3()), d=Math.max(s.x,s.y*1.5,s.z)*1.55+2;
  cam.position.set(c.x+d*.62,c.y+d*.48,c.z+d*.62); cam.lookAt(c.x,c.y-s.y*.05,c.z); r.render(scene,cam);
  const out=r.domElement.toDataURL('image/webp',.78); scene.remove(g); g.traverse(o=>{ o.geometry?.dispose(); [].concat(o.material||[]).forEach(m=>m.dispose()); }); return out; };
window.ready=true;
</script>`;
await page.goto(base+'/');
await page.waitForFunction(()=>window.ready,null,{timeout:60000});
let ok=0; const failed=[];
for (const j of jobs){ try{ const url=await page.evaluate(([u,t])=>window.shoot(u,t),[j.url,j.turn]); console.log('THUMB',j.file,url.split(',')[1]); ok++; }catch(e){ failed.push(j.file+': '+e.message.slice(0,120)); } }
console.log(`thumbs: ${ok} of ${jobs.length}`); for (const f of failed) console.log('THUMB-FAILED',f);
await browser.close(); server.close();
