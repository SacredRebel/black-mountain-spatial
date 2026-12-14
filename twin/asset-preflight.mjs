// V20-B1: opt-in preflight candidate; no registration or placement authority.
function invariant(ok,message){if(!ok) throw Error(message);}

function identifier(s){return typeof s==="string" && /^[a-z0-9][a-z0-9_-]{0,79}$/.test(s);}

function digest(s){return typeof s==="string" && /^[a-f0-9]{64}$/.test(s);}

function vec(v){return Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<=10000);}

function modelPath(s){return typeof s==="string"&&s.length<=240&&/^models\/(?:[a-z0-9][a-z0-9_-]*\/)*[a-z0-9][a-z0-9_-]*\.glb$/.test(s);}

function bounds(b){return b&&vec(b.min)&&vec(b.max)&&b.min.every((x,i)=>x<b.max[i]);}

function validateFile(f){invariant(f&&modelPath(f.path)&&digest(f.sha256)&&Number.isSafeInteger(f.bytes)&&f.bytes>=20&&f.bytes<=32*1024*1024&&bounds(f.bounds),"Invalid asset file");return Object.freeze({path:f.path,sha256:f.sha256,bytes:f.bytes,bounds:Object.freeze({min:Object.freeze([...f.bounds.min]),max:Object.freeze([...f.bounds.max])})});}

export function validateCatalog(c,packId){
 invariant(identifier(packId)&&c?.schema===1&&c.pack_id===packId&&Array.isArray(c.assets)&&c.assets.length<=2000,"Invalid asset catalog");
 const ids=new Set(), paths=new Map();
 function file(f){const v=validateFile(f);const previous=paths.get(v.path);const fingerprint=JSON.stringify(v);invariant(!previous||previous===fingerprint,"Conflicting asset file");paths.set(v.path,fingerprint);return v;}
 return Object.freeze(c.assets.map(a=>{
  invariant(a&&identifier(a.id)&&!ids.has(a.id)&&typeof a.version==="string"&&/^\d{1,6}\.\d{1,6}\.\d{1,6}$/.test(a.version)&&digest(a.source_sha256)&&a.authority==="proposal"&&a.placement===null&&a.units==="m"&&a.axes==="gltf-y-up","Invalid or assigned asset");
  ids.add(a.id);
  invariant(Array.isArray(a.lods)&&a.lods.length>0&&a.lods.length<=4,"Invalid LOD list");
  const levels=new Set();const lods=a.lods.map(l=>{invariant(l&&Number.isInteger(l.level)&&l.level>=0&&l.level<=3&&!levels.has(l.level),"Duplicate or invalid LOD");levels.add(l.level);return Object.freeze({level:l.level,...file(l)});}).sort((x,y)=>x.level-y.level);
  invariant(Array.isArray(a.material_refs)&&a.material_refs.length<=128&&a.material_refs.every(identifier)&&new Set(a.material_refs).size===a.material_refs.length,"Invalid material references");
  invariant(Array.isArray(a.navigation_anchors)&&a.navigation_anchors.length<=128,"Invalid navigation anchors");
  const names=new Set();const anchors=a.navigation_anchors.map(n=>{invariant(n&&identifier(n.id)&&!names.has(n.id)&&vec(n.position_m),"Invalid navigation anchor");names.add(n.id);return Object.freeze({id:n.id,position_m:Object.freeze([...n.position_m])});});
  invariant(a.collision===null||a.collision&&typeof a.collision==="object","Missing collision declaration");
  return Object.freeze({id:a.id,version:a.version,source_sha256:a.source_sha256,authority:"proposal",placement:null,units:"m",axes:"gltf-y-up",lods:Object.freeze(lods),collision:a.collision===null?null:file(a.collision),study_ground:a.study_ground==null?null:Object.freeze({visual:file(a.study_ground.visual),collision:file(a.study_ground.collision)}),material_refs:Object.freeze([...a.material_refs]),navigation_anchors:Object.freeze(anchors)});
 }));
}

export function selectLod(asset,preferred,maxBytes){
 invariant(Number.isInteger(preferred)&&preferred>=0&&preferred<=3&&Number.isSafeInteger(maxBytes)&&maxBytes>=0,"Invalid LOD policy");
 return asset.lods.find(l=>l.level>=preferred&&l.bytes<=maxBytes)??null;
}

export function sourceToGLTF(p){invariant(vec(p),"Invalid source anchor");return [p[0],p[2],-p[1]];}

export function localToPack(p,placement){invariant(vec(p)&&placement&&[placement.x,placement.y,placement.pad_z,placement.rot].every(Number.isFinite),"Invalid transform");const c=Math.cos(placement.rot),s=Math.sin(placement.rot);return [placement.x+p[0]*c+p[2]*s,placement.y+p[0]*s-p[2]*c,placement.pad_z+p[1]];}

export function preflightGLB(bytes,decode=b=>new TextDecoder("utf-8",{fatal:true}).decode(b)){
 invariant(bytes instanceof Uint8Array&&bytes.length>=20&&bytes.length<=32*1024*1024,"Invalid GLB size");
 const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 invariant(d.getUint32(0,true)===0x46546c67&&d.getUint32(4,true)===2&&d.getUint32(8,true)===bytes.length,"Invalid GLB header");
 let offset=12,doc=null,bin=null;
 while(offset<bytes.length){invariant(offset+8<=bytes.length,"Truncated chunk");const len=d.getUint32(offset,true),type=d.getUint32(offset+4,true);offset+=8;invariant(len%4===0&&len<=bytes.length-offset,"Invalid chunk length");
  if(doc===null){invariant(type===0x4e4f534a&&len<=2*1024*1024,"Invalid JSON chunk");doc=JSON.parse(decode(bytes.subarray(offset,offset+len)));invariant(doc&&typeof doc==="object"&&!Array.isArray(doc),"Invalid GLB document");}
  else{invariant(type===0x004e4942&&bin===null,"Unsupported GLB chunk");bin=len;}
  offset+=len;
 }
 invariant(doc?.asset?.version==="2.0","Unsupported glTF version");
 invariant(!doc.extensionsUsed?.length&&!doc.extensionsRequired?.length,"Extensions require separate review");
 const stack=[doc];let count=0;
 while(stack.length){const obj=stack.pop();invariant(++count<=150000,"GLB JSON complexity limit");if(!obj||typeof obj!=="object")continue;for(const [k,v] of Object.entries(obj)){invariant(k!=="uri"&&k!=="extensions"&&k!=="__proto__"&&k!=="constructor"&&k!=="prototype","External or unsupported GLB resource");if(v&&typeof v==="object")stack.push(v);}}
 invariant(Array.isArray(doc.buffers)&&doc.buffers.length===1&&bin!==null&&Number.isSafeInteger(doc.buffers[0]?.byteLength)&&doc.buffers[0].byteLength>0&&doc.buffers[0].byteLength<=bin&&bin-doc.buffers[0].byteLength<=3,"Invalid embedded buffer");
 invariant(!doc.images?.length,"Embedded images require separate decoded-memory review");
 invariant(Array.isArray(doc.bufferViews)&&doc.bufferViews.length<=20000&&doc.bufferViews.every(v=>v&&v.buffer===0&&Number.isSafeInteger(v.byteOffset??0)&&(v.byteOffset??0)>=0&&Number.isSafeInteger(v.byteLength)&&v.byteLength>0&&(v.byteOffset??0)+v.byteLength<=doc.buffers[0].byteLength),"Invalid buffer view");
 invariant(Array.isArray(doc.meshes)&&doc.meshes.length>0&&doc.meshes.length<=2000,"Invalid mesh count");
 invariant(Array.isArray(doc.nodes)&&doc.nodes.length<=4000,"Invalid node count");
 return doc;
}

export async function fetchVerifiedGLB(raw,packRoot,signal){
 const f=validateFile(raw);const root=new URL(packRoot,location.href);
 invariant(root.origin===location.origin&&root.pathname.endsWith("/")&&!root.search&&!root.hash&&!root.username&&!root.password,"Untrusted pack root");
 const url=new URL(f.path,root);
 invariant(url.origin===root.origin&&url.pathname.startsWith(root.pathname+"models/"),"Invalid model URL");
 const res=await fetch(url,{signal,redirect:"error",credentials:"same-origin"});
 invariant(res.ok&&res.body,"Asset unavailable");
 const reader=res.body.getReader(),bytes=new Uint8Array(f.bytes);let n=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;invariant(n+value.length<=bytes.length,"Asset exceeds declared size");bytes.set(value,n);n+=value.length;}}
 catch(e){try{await reader.cancel();}catch{}throw e;}finally{reader.releaseLock();}
 invariant(n===f.bytes,"Asset size mismatch");
 const sha=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
 invariant(sha===f.sha256,"Asset digest mismatch");
 preflightGLB(bytes);
 return bytes.buffer;
}

export function createAssetSlot(dispose){
 let generation=0,controller=null,current=null,state="fallback",error=null;
 function clear(){generation++;controller?.abort();controller=null;const old=current;current=null;state="fallback";error=null;if(old!==null)dispose(old);}
 return {get state(){return state;},get error(){return error;},get value(){return current;},clear,async load(load){
  clear();const ticket=generation;controller=new AbortController();const signal=controller.signal;state="loading";
  let result;
  try{result=await load(signal);invariant(result!=null,"Empty asset");}
  catch(e){if(ticket===generation){state="failed";error=e;controller=null;}return false;}
  if(ticket!==generation){dispose(result);return false;}
  current=result;state="ready";controller=null;return true;
 }};
}
