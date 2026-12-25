// Real aerial photography on the ground, streamed from the publisher while you look and never stored in this repository.
// Source: USDA NAIP through the USGS National Map (public domain). Without it the page shows its own modelled ground.
import * as THREE from 'three';
export const NAIP = 'https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage';
export const TILES = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile';   // cached to level 16
export const CREDIT = 'Aerial photo: USDA NAIP, USGS National Map';
// The map frame is linear in longitude and latitude, so a picture asked for in EPSG:4326 lies on the ground without warping.
export function photoURL(frame, x, y, w, h, px, py){
  const lng=v=>frame.origin_lng+v/frame.metres_per_deg_lng, lat=v=>frame.origin_lat+v/frame.metres_per_deg_lat;
  return `${NAIP}?bbox=${[lng(x),lat(y),lng(x+w),lat(y+h)].map(v=>v.toFixed(8)).join(',')}&bboxSR=4326&imageSR=4326&size=${px},${py}&format=jpg&compressionQuality=88&interpolation=RSP_BilinearInterpolation&f=image`;
}
// Tiles that cover a box of the map frame, each with the part of the picture it fills (0..1, north at the top).
export function tilesFor(frame, x, y, w, h, z){
  const n=2**z, RAD=Math.PI/180, lng0=frame.origin_lng+x/frame.metres_per_deg_lng, lng1=lng0+w/frame.metres_per_deg_lng, lat0=frame.origin_lat+y/frame.metres_per_deg_lat, lat1=lat0+h/frame.metres_per_deg_lat;
  const tx=v=>(v+180)/360*n, ty=v=>(1-Math.asinh(Math.tan(v*RAD))/Math.PI)/2*n, lat=j=>Math.atan(Math.sinh(Math.PI*(1-2*j/n)))/RAD, out=[];
  for (let j=Math.floor(ty(lat1)); j<=Math.floor(ty(lat0)); j++) for (let i=Math.floor(tx(lng0)); i<=Math.floor(tx(lng1)); i++) out.push({url:`${TILES}/${z}/${j}/${i}`, u0:(i/n*360-180-lng0)/(lng1-lng0), u1:((i+1)/n*360-180-lng0)/(lng1-lng0), v0:(lat1-lat(j))/(lat1-lat0), v1:(lat1-lat(j+1))/(lat1-lat0)});
  return out;
}
export const SQUARE = 500;
export const photoGrid = (w,h) => `vec2(${(w/SQUARE).toFixed(5)}, ${(h/SQUARE).toFixed(5)})`;
// Nearest squares first; a square already held keeps its place until another is clearly nearer.
export function planPhotos(eye, w, h, slots, held=new Set()){
  const out=[]; for (let c=0;c<Math.ceil(w/SQUARE);c++) for (let r=0;r<Math.ceil(h/SQUARE);r++){ const x0=c*SQUARE, y0=r*SQUARE, d=Math.hypot(Math.max(x0-eye.x,0,eye.x-x0-SQUARE),Math.max(y0-eye.y,0,eye.y-y0-SQUARE)), k=c+','+r; out.push({k,c,r,d:held.has(k)?d*.8:d}); }
  return out.sort((a,b)=>a.d-b.d).slice(0,slots);
}

export function createAerial({renderer, uniforms, frame, width, height, phone, ring=null, onState=()=>{}, before=async()=>{}}){
  const px=phone?512:1024, C=Math.ceil(width/SQUARE), RW=Math.ceil(height/SQUARE), make=(data,n,sharp)=>{ const near=new THREE.DataArrayTexture(data,px,px,n); near.colorSpace=THREE.SRGBColorSpace; near.format=THREE.RGBAFormat; near.minFilter=THREE.LinearMipmapLinearFilter; near.magFilter=THREE.LinearFilter; near.generateMipmaps=true; near.anisotropy=sharp; near.needsUpdate=true; return near; };
  let slots=phone?4:16, data=new Uint8Array(px*px*4*slots), near=make(data,slots,phone?2:8);
  const table=new Uint8Array(C*RW*4), slot=new THREE.DataTexture(table,C,RW,THREE.RGBAFormat); slot.needsUpdate=true;
  const grey=new THREE.DataTexture(new Uint8Array([128,128,128,255]),1,1); grey.needsUpdate=true;
  uniforms.photoNear.value=near; uniforms.photoSlot.value=slot; uniforms.photoFar.value=grey;
  const held=new Map(), busy=new Map(), waiting=new Map(); let worker=null, jobs=0, state='off', on=false, ringReady=false, last=-1e9, fails=0, small=null, canvas=null;
  const say=s=>{ state=s; uniforms.photoOn.value=on&&s==='on'?1:0; if (ring) ring.uniforms.ringOn.value=on&&ringReady?1:0; onState(s); };
  const ask=job=>new Promise((ok,no)=>{ if (!worker){ worker=new Worker(new URL('./aerial-worker.mjs',import.meta.url),{type:'module'}); worker.onmessage=({data:{id,out,error}})=>{ const w=waiting.get(id); waiting.delete(id); error?w[1](Error(error)):w[0](out); }; worker.onerror=()=>{ for (const w of waiting.values()) w[1](Error('photo worker')); waiting.clear(); }; }
    waiting.set(++jobs,[ok,no]); worker.postMessage({id:jobs,job}); });
  const mosaic=(box,z,W,small=0)=>ask({tiles:tilesFor(frame,...box,z), W, H:Math.round(W*box[3]/box[2]), lanes:phone?6:12, small});
  const texture=im=>{ const t=new THREE.Texture(im); t.flipY=false; t.colorSpace=THREE.SRGBColorSpace; t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()); t.needsUpdate=true; return t; }; // the worker already turned it over
  async function start(){ say('loading');
    try { const m=await mosaic([0,0,width,height],phone?15:16,phone?1600:3200,phone?800:1600); uniforms.photoFar.value=texture(m.picture); small=m; canvas=document.createElement('canvas'); canvas.width=m.w; canvas.height=m.h; canvas.getContext('2d').putImageData(new ImageData(m.pixels,m.w,m.h),0,0); await before(); say('on'); }
    catch(e){ return say('unavailable'); }
    if (ring && !ringReady) try { const r=await mosaic(ring.box,phone?12:13,phone?1400:2800); ring.uniforms.ringMap.value=texture(r.picture); await before(); ringReady=true; say(state); } catch(e){} }
  async function load(p, s){ busy.set(p.k,s); try { const {pixels}=await ask({url:photoURL(frame,p.c*SQUARE,p.r*SQUARE,SQUARE,SQUARE,px,px), px}); data.set(pixels,s*px*px*4); near.addLayerUpdate(s); near.needsUpdate=true; const i=(p.r*C+p.c)*4; table[i]=s; table[i+1]=255; slot.needsUpdate=true; held.set(p.k,s); fails=0; } catch(e){ fails++; } finally { busy.delete(p.k); } }
  return {
    get state(){ return state; }, get canvas(){ return on&&state==='on'?canvas:null; }, get stats(){ return {state, held:held.size, loading:busy.size, slots, around:ringReady}; },
    pixel(x,y,o){ if (!on||state!=='on') return false; const {pixels:d,w,h}=small, k=(Math.max(0,Math.min(h-1,((height-y)/height*h)|0))*w+Math.max(0,Math.min(w-1,(x/width*w)|0)))*4, l=v=>(v/255)**2.2; o.r=l(d[k])*.55; o.g=l(d[k+1])*.53; o.b=l(d[k+2])*.46; return true; },
    /** Room for more squares of the closest photograph, for a device that has the speed for them. What is there stays. */
    grow(n){ if (n<=slots) return; let more; try{ more=new Uint8Array(px*px*4*n); }catch(e){ return; } more.set(data); const old=near; data=more; slots=n; near=make(data,n,renderer.capabilities.getMaxAnisotropy()); renderer.initTexture(near); /* whole, before a single new square is added to it */ uniforms.photoNear.value=near; old.dispose(); },
    set(v){ on=v; if (v && (state==='off'||state==='unavailable')) void start(); else say(state); },
    update(eye, up, now){ if (!on || state!=='on' || now-last<400 || fails>6 || up>(phone?500:1500)) return; last=now;
      const want=planPhotos(eye,width,height,slots,new Set(held.keys())), keep=new Set(want.map(p=>p.k)), used=new Set([...held.values(),...busy.values()]);
      for (const p of want){ if (busy.size>=(phone?2:5)) break; if (held.has(p.k)||busy.has(p.k)) continue;
        let s=0; while (used.has(s)) s++; if (s>=slots){ const old=[...held].find(([k])=>!keep.has(k)); if (!old) break; s=old[1]; const [c,r]=old[0].split(',').map(Number); table[(r*C+c)*4+1]=0; slot.needsUpdate=true; held.delete(old[0]); }
        used.add(s); void load(p,s); } },
  };
}
