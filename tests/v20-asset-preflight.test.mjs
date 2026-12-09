import {validateCatalog,selectLod,sourceToGLTF,localToPack,preflightGLB,createAssetSlot} from '../twin/asset-preflight.mjs';
function checks(){
 const hash="a".repeat(64), file={path:"models/demo/model.glb",sha256:hash,bytes:100,bounds:{min:[-1,-1,-1],max:[1,1,1]}}, asset={id:"house",version:"0.1.0",source_sha256:hash,authority:"proposal",placement:null,units:"m",axes:"gltf-y-up",lods:[{level:0,...file}],collision:null,material_refs:["wood"],navigation_anchors:[{id:"door",position_m:[0,0,1]}]}, cat={schema:1,pack_id:"demo",assets:[asset]};
 let passed=0;const assert=(v)=>{if(!v)throw Error("Assertion failed");passed++;};const rejects=fn=>{let bad=false;try{fn();}catch{bad=true;}assert(bad);};
 const a=validateCatalog(cat,"demo")[0];
 assert(a.id==="house"&&Object.isFrozen(a.lods[0].bounds.min));assert(selectLod(a,0,100)?.level===0);assert(selectLod(a,1,100)===null);assert(selectLod(a,0,99)===null);
 rejects(()=>validateCatalog({...cat,assets:[asset,asset]},"demo"));
 rejects(()=>validateCatalog(cat,"other"));
 for(const path of ["https://example.com/a.glb","//evil/a.glb","models/../a.glb","models/%2e%2e/a.glb","models/a.glb?x","models/a\\b.glb","models//a.glb","models/a.glb#frag"])rejects(()=>validateCatalog({...cat,assets:[{...asset,lods:[{...asset.lods[0],path}]}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,placement:{x:0}}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,lods:[asset.lods[0],asset.lods[0]]}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,lods:[{...asset.lods[0],sha256:"bad"}]}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,collision:undefined}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,material_refs:["https://example.com"]}]},"demo"));
 rejects(()=>validateCatalog({...cat,assets:[{...asset,navigation_anchors:[{id:"door",position_m:[0,NaN,0]}]}]},"demo"));
 assert(JSON.stringify(sourceToGLTF([1,2,3]))==="[1,3,-2]");
 const p=localToPack([1,3,-2],{x:10,y:20,pad_z:30,rot:Math.PI/2});assert(Math.abs(p[0]-8)<1e-9&&Math.abs(p[1]-21)<1e-9&&p[2]===33);
 const b=validateCatalog({...cat,pack_id:"synthetic-community",assets:[{...asset,id:"other-house"}]},"synthetic-community");assert(b[0].id==="other-house");
 const doc={asset:{version:"2.0"},buffers:[{byteLength:4}],bufferViews:[{buffer:0,byteLength:4}],meshes:[{primitives:[]}],nodes:[]};
 function glb(d){const str=JSON.stringify(d),len=Math.ceil(str.length/4)*4,bytes=new Uint8Array(12+8+len+8+4),v=new DataView(bytes.buffer);v.setUint32(0,0x46546c67,true);v.setUint32(4,2,true);v.setUint32(8,bytes.length,true);v.setUint32(12,len,true);v.setUint32(16,0x4e4f534a,true);bytes.fill(32,20,20+len);for(let i=0;i<str.length;i++)bytes[20+i]=str.charCodeAt(i);v.setUint32(20+len,4,true);v.setUint32(24+len,0x004e4942,true);return bytes;}
 const decode=x=>String.fromCharCode(...x), valid=glb(doc);
 assert(preflightGLB(valid,decode).asset.version==="2.0");
 rejects(()=>preflightGLB(valid.slice(0,-1),decode));
 rejects(()=>preflightGLB(glb({...doc,buffers:[{byteLength:4,uri:"https://evil.test/a"}]}),decode));
 rejects(()=>preflightGLB(glb({...doc,extensionsUsed:["KHR_draco_mesh_compression"]}),decode));
 rejects(()=>preflightGLB(glb({...doc,images:[{bufferView:0}]}),decode));
 rejects(()=>preflightGLB(glb({...doc,bufferViews:[{buffer:0,byteLength:5}]}),decode));
 rejects(()=>preflightGLB(glb({...doc,extras:{nested:{uri:"data:a"}}}),decode));
 return passed;
}
async function lifecycleChecks(){
 let passed=0;const assert=v=>{if(!v)throw Error("Lifecycle assertion failed");passed++;};const disposed=[];const slot=createAssetSlot(x=>disposed.push(x));
 assert(slot.state==="fallback");
 assert(await slot.load(async()=>({id:1})));assert(slot.state==="ready");
 assert(!await slot.load(async()=>{throw Error("missing");}));assert(slot.state==="failed"&&disposed[0].id===1);
 let resolve;const pending=slot.load(()=>new Promise(r=>{resolve=r;}));slot.clear();resolve({id:2});assert(!await pending);assert(slot.state==="fallback"&&disposed[1].id===2);
 return passed;
}
console.log(`${checks()+await lifecycleChecks()} assertions passed`);
