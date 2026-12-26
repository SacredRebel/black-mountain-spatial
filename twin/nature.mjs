// The living surface: trees where the lidar found them, ground detail, grass underfoot, the pond and the mountains around.
// Data: twin/data/nature.json (scripts/l63/build_nature.py). Everything degrades to the plain terrain if a file is missing.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {thinGrid,inSquares} from './thin-grid.mjs';
import {CLEAR_VIEW} from './walk-nature.mjs';
import {LAST} from './screen-size.mjs';

const KINDS = 3, VARIANTS = 2, ELEV = 5;                    // atlas: one row per kind and variant, one column per viewing height
export const TREE_STRIDE = 8;
export function readTrees(buf){ // → typed arrays in map metres
  const n = Math.floor(buf.byteLength/TREE_STRIDE), v = new DataView(buf), x=new Float32Array(n), y=new Float32Array(n), h=new Float32Array(n), r=new Float32Array(n), k=new Uint8Array(n), t=new Uint8Array(n);
  for (let i=0,o=0;i<n;i++,o+=8){ x[i]=v.getUint16(o,true)/10; y[i]=v.getUint16(o+2,true)/10; h[i]=v.getUint8(o+4)/8; r[i]=v.getUint8(o+5)/16; k[i]=v.getUint8(o+6); t[i]=v.getUint8(o+7); }
  return {n,x,y,h,r,k,t};
}
export function cellsOf(trees, size=500){ // index ranges per square; each square keeps the file's order, tallest first
  const m = new Map(); for (let i=0;i<trees.n;i++){ const c=Math.floor(trees.x[i]/size), r=Math.floor(trees.y[i]/size), k=c*100+r; (m.get(k)||m.set(k,{c,r,ids:[]}).get(k)).ids.push(i); }
  for (const c of m.values()) c.ids.sort((a,b)=>trees.h[b]-trees.h[a]); return [...m.values()];
}
export const minHeightAt = d => d<350?0:d<900?1.1+(d-350)/550*1.1:Math.min(3.4, 2.2+(d-900)/3500*1.2); // small brush stops being drawn far away
const mulberry = s => () => { s|=0; s=s+0x6D2B79F5|0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; };

// ------------------------------------------------------------------ painted textures (made here, nothing downloaded)
function canvas(px, draw){ const c=document.createElement('canvas'); c.width=c.height=px; draw(c.getContext('2d',{willReadFrequently:true}),px); return c; }
function leafTexture(){ // one bough: many small leaves, light on top
  const R=mulberry(7), c=canvas(512,(x,p)=>{ for (let i=0;i<1150;i++){ const a=R()*6.283, d=Math.sqrt(R())*.44*p*(.93+.07*Math.sin(a*5+1.3)), px=p/2+Math.cos(a)*d, py=p/2+Math.sin(a)*d, l=7+R()*8, g=.5+.5*(i/1150);
    x.save(); x.translate(px,py); x.rotate(R()*6.283); const s=Math.round(105+105*g+R()*44-22); x.fillStyle=`rgb(${s},${s},${Math.round(s*.92)})`; x.beginPath(); x.ellipse(0,0,l,l*.42,0,0,7); x.fill(); x.strokeStyle='rgba(60,60,50,.35)'; x.lineWidth=.8; x.beginPath(); x.moveTo(-l,0); x.lineTo(l,0); x.stroke(); x.restore(); } });
  const t=new THREE.CanvasTexture(c); t.colorSpace=THREE.SRGBColorSpace; t.anisotropy=4; return t;
}
function grassTexture(){
  const R=mulberry(11), c=canvas(256,(x,p)=>{ for (let i=0;i<95;i++){ const bx=p*(.12+.76*R()), h=p*(.35+.6*R()), lean=(R()-.5)*p*.42, w=2.2+R()*2.6, s=Math.round(150+R()*95); x.fillStyle=`rgb(${s},${s},${Math.round(s*.94)})`;
    x.beginPath(); x.moveTo(bx-w,p); x.quadraticCurveTo(bx-w*.4+lean*.3,p-h*.6,bx+lean,p-h); x.quadraticCurveTo(bx+w*.6+lean*.3,p-h*.6,bx+w,p); x.fill(); if (R()<.35){ x.beginPath(); x.ellipse(bx+lean,p-h+6,2.6,9,lean/p,0,7); x.fill(); } } });
  const t=new THREE.CanvasTexture(c); t.colorSpace=THREE.SRGBColorSpace; return t;
}
// Four tiling patterns in one picture: R grass, G earth and pebbles, B rock, A leaf litter. Used for tone and relief.
function detailTexture(px){
  const out=new Uint8Array(px*px*4), noise=seed=>{ const R=mulberry(seed), g={}; return (x,y,f)=>{ const G=g[f]||(g[f]=Float32Array.from({length:f*f},R)), u=x*f, v=y*f, i=Math.floor(u), j=Math.floor(v), a=u-i, b=v-j, s=a*a*(3-2*a), t=b*b*(3-2*b), q=(m,n)=>G[((n%f+f)%f)*f+((m%f+f)%f)]; return (q(i,j)*(1-s)+q(i+1,j)*s)*(1-t)+(q(i,j+1)*(1-s)+q(i+1,j+1)*s)*t; }; };
  const n1=noise(1), n2=noise(2), n3=noise(3), n4=noise(4), chan=[0,1,2,3].map(()=>new Float32Array(px*px));
  for (let j=0,k=0;j<px;j++) for (let i=0;i<px;i++,k++){ const x=i/px, y=j/px, f=(n,a,b,c,d)=>n(x,y,a)*.4+n(x,y,b)*.28+n(x,y,c)*.2+n(x,y,d)*.12;
    chan[0][k]=f(n1,8,32,128,256)*.7+Math.abs(n1(x,y,64)-.5)*.6; const peb=n2(x,y,96); chan[1][k]=f(n2,6,24,64,256)+(peb>.72?(peb-.72)*1.6:0); chan[2][k]=1-Math.abs(n3(x,y,8)-.5)*1.1-Math.abs(n3(x,y,28)-.5)*.8-Math.abs(n3(x,y,90)-.5)*.4; chan[3][k]=f(n4,12,64,128,256); }
  chan.forEach((c,ch)=>{ let a=1e9,b=-1e9; for (const v of c){ if(v<a)a=v; if(v>b)b=v; } let m=0; for (const v of c) m+=(v-a)/(b-a); m/=c.length; for (let k=0;k<c.length;k++) out[k*4+ch]=Math.max(0,Math.min(255,((c[k]-a)/(b-a)-m+.5)*255)); });
  const t=new THREE.DataTexture(out,px,px,THREE.RGBAFormat); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.magFilter=THREE.LinearFilter; t.minFilter=THREE.LinearMipmapLinearFilter; t.generateMipmaps=true; t.anisotropy=8; t.needsUpdate=true; return t;
}

// ------------------------------------------------------------------ ground material
// A photograph is already lit: bring it back toward the colour of the surface itself, and take off the blue haze.
const PHOTO = `vec3 surface(vec3 c){ c = max(c-vec3(.004,.007,.012),0.); float l = dot(c,vec3(.3,.59,.11)); return mix(vec3(l),c,1.06)*vec3(.62,.565,.49); }\n`;
export function groundMaterial(day, {ground, cover, overlay, phone, photo}){
  const uniforms = {coverMap:{value:cover}, detailMap:{value:detailTexture(phone?256:512)}, ovMap:{value:overlay}, ovOn:{value:1}, natural:{value:1}, photoFar:{value:null}, photoNear:{value:null}, photoSlot:{value:null}, photoOn:{value:0}};
  const m = new THREE.MeshLambertMaterial({map:ground});
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = 'varying vec3 vW;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvW = transformed;');
    sh.fragmentShader = `varying vec3 vW; uniform sampler2D coverMap, detailMap, ovMap; uniform float ovOn, natural;
${photo?'uniform sampler2D photoFar, photoSlot; uniform mediump sampler2DArray photoNear; uniform float photoOn;\n'+PHOTO:''}
float gBump = 0.; float gFade = 0.;
vec4 det(vec2 p){ return texture2D(detailMap, p); }\n` + sh.fragmentShader
      .replace('#include <map_fragment>', `#include <map_fragment>
  diffuseColor = vec4(diffuse, opacity); ${photo?'bool pictured = photoOn>.5 && natural>.999; vec3 base = vec3(0.); if (!pictured) base = texture2D(map, vMapUv).rgb;   /* under the photograph the drawn map is not seen, so it is not read */':'vec3 base = texture2D(map, vMapUv).rgb;'} vec3 cov = texture2D(coverMap, vMapUv).rgb; float dist = length(vViewPosition);
  { float slope = 1.-abs(normalize(cross(dFdx(vW), dFdy(vW))).y); float road = smoothstep(.25,.7,cov.b), rock = smoothstep(.22,.5,slope)*(1.-road)*(1.-cov.r*.7), soil = clamp(max(cov.g,road)*(1.-rock),0.,1.), lit = cov.r*(1.-rock)*(1.-road), gr = max(0.,1.-rock-soil-lit);
    vec4 w = vec4(gr, soil, rock, lit); w /= dot(w, vec4(1.));
    vec4 a = det(vW.xz/2.3), b = det(vW.zx/11.7+.37), c = det(vW.xz/67.+.71);
    float n1 = dot(a,w), n2 = dot(b,w), n3 = dot(c,w), f1 = 1.-smoothstep(25.,140.,dist), f2 = 1.-smoothstep(150.,900.,dist); gFade = f1;
    float tone = 1.+((n1-.5)*.95*f1+(n2-.5)*.7*f2+(n3-.5)*.42)*natural;
    vec3 warm = mix(vec3(1.), mix(vec3(.92,1.,.86), vec3(1.07,.99,.9), n2), .7*f2*gr);
    ${photo?`if (photoOn>.5){ vec3 ph = texture2D(photoFar, vMapUv).rgb; vec4 s = texelFetch(photoSlot, ivec2(vMapUv*PHOTO_GRID), 0); if (s.g>.5){ vec2 q = fract(vMapUv*PHOTO_GRID); ph = mix(ph, texture(photoNear, vec3(q, floor(s.r*255.+.5))).rgb, 1.); }
     
      ph = surface(ph); float leafy = smoothstep(.0,.014,ph.g-ph.r)*cov.r*(1.-smoothstep(500.,1500.,dist)); ph = mix(ph, vec3(.115,.092,.058), leafy*.85);
      base = mix(base, ph, natural); tone = mix(1., tone, .55*max(f1, .35*f2)); warm = vec3(1.); }`:''}
    gBump = (n1*.012*f1*(1.-smoothstep(4.,45.,dist)*.8) + n2*.07*f2 + n3*.5)*natural;
    diffuseColor.rgb *= base*tone*mix(vec3(1.), warm, natural)*mix(1., 1.-mix(.12,.42,smoothstep(500.,2400.,dist))*cov.r, natural);
    ${phone?'':`// High, after the calmer High of the Living Earth: past the single blades standing grass hides the soil, in clumps with dark feet and dry tops; between the blades it is shaded
    { float stand = gr*(1.-smoothstep(60.,170.,dist))*natural, feet = stand*(1.-smoothstep(7.,20.,dist)), tuft = mix(.5, a.r*.55+b.r*.45, 1.-smoothstep(40.,120.,dist)); float dry = smoothstep(.5,.72,b.a*.6+c.r*.4);
      diffuseColor.rgb *= mix(1., .70+.62*smoothstep(.3,.7,tuft), stand*.8)*mix(1., .80, feet); diffuseColor.rgb = mix(diffuseColor.rgb, dot(diffuseColor.rgb, vec3(.3,.59,.11))*vec3(1.42,1.0,.50), dry*stand*.30); }`} }`)
      .replace('#include <normal_fragment_maps>', `
  { vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition); vec2 dH = vec2(dFdx(gBump), dFdy(gBump)); vec3 r1 = cross(py, normal), r2 = cross(normal, px); float dt = dot(px, r1)*faceDirection;
    vec3 g = sign(dt)*(dH.x*r1+dH.y*r2); normal = normalize(abs(dt)*normal - g*1.1); }`)
      .replace('#include <tonemapping_fragment>', '{ vec4 ov = texture2D(ovMap, vMapUv); gl_FragColor.rgb = mix(gl_FragColor.rgb, ov.rgb*.8, ov.a*ovOn); }\n#include <tonemapping_fragment>'); };
  m.customProgramCacheKey = () => 'ground'+(photo?'-photo':''); if (photo) m.defines = {PHOTO_GRID:photo};
  day.adopt(m); return {material:m, uniforms};
}

// Leaves and grass are too fine to show how soft a shadow's edge is, so they look into the shadow picture four times instead of sixteen.
const LIGHT_SHADOW = '#ifdef SHADOWMAP_TYPE_PCF_SOFT\n#undef SHADOWMAP_TYPE_PCF_SOFT\n#define SHADOWMAP_TYPE_BASIC\n#endif\n';
const lightShadow = src => LIGHT_SHADOW+src.replace('#include <shadowmap_pars_fragment>', THREE.ShaderChunk.shadowmap_pars_fragment.replace('shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );',
  `vec2 st = shadowCoord.xy*shadowMapSize-.5, sf = fract(st), sp = 1./shadowMapSize, s0 = (floor(st)+.5)*sp; float sz = shadowCoord.z;
			shadow = mix(mix(texture2DCompare(shadowMap,s0,sz), texture2DCompare(shadowMap,s0+vec2(sp.x,0.),sz), sf.x), mix(texture2DCompare(shadowMap,s0+vec2(0.,sp.y),sz), texture2DCompare(shadowMap,s0+sp,sz), sf.x), sf.y);`));

// ------------------------------------------------------------------ tree models
const FOLIAGE = [ // kind: leaf colour, crown shape
  {col:'#5f6a42', trunk:'#6a5b4a', base:.1, lobes:9, cards:400, card:.25, flat:.78, spread:.5},   // coast live oak: low, wide, dense
  {col:'#78864f', trunk:'#9a8f7e', base:.26, lobes:8, cards:340, card:.23, flat:1.1, spread:.4},   // sycamore, willow, cottonwood
  {col:'#85855f', trunk:'#6d5f4c', base:.0, lobes:6, cards:120, card:.4, flat:.9, spread:.44},     // sage and chaparral
];
function treeGeometry(kind, seed, share=1){ // height 1, width 1; colour attribute carries shade, uv.x>=2 marks bark
  const K=FOLIAGE[kind], R=mulberry(seed*97+kind*13+5), pos=[], nor=[], uv=[], col=[], lobes=[];
  const c0=(K.base+1)/2, vy=(1-K.base)/2;
  for (let i=0;i<K.lobes;i++){ const a=i*2.4+R()*.7, d=(i===0?0:.18+.13*R())*(K.spread/.5), y=c0+(i===0?.1:(R()-.45)*vy*.75), r=.2+.09*R(); lobes.push([Math.cos(a)*d, Math.min(y,1-r*.8), Math.sin(a)*d, r]); }
  const n=Math.round(K.cards*share), size=K.card/Math.sqrt(share)*.92, v=new THREE.Vector3(), t=new THREE.Vector3(), b=new THREE.Vector3(), nn=new THREE.Vector3();
  for (let i=0;i<n;i++){ const L=lobes[i%lobes.length], u=R()*2-1, a=R()*6.283, s=Math.sqrt(1-u*u), q=.72+.3*R(); v.set(s*Math.cos(a), u, s*Math.sin(a)); if (v.y<-.55) v.y*=.4;
    const px=L[0]+v.x*L[3]*q, py=L[1]+v.y*L[3]*q*K.flat, pz=L[2]+v.z*L[3]*q, out=nn.set(px*1.2, (py-c0)*1.15+.12, pz*1.2).normalize().clone().lerp(v.clone().normalize(),.45).normalize();
    t.set(R()-.5,R()-.5,R()-.5).cross(v).normalize(); b.crossVectors(v,t).normalize(); const w=size*(.55+.45*R())*.5; b.multiplyScalar(w); t.multiplyScalar(w);
    const depth=Math.min(1,Math.hypot(px,(py-c0)*.9,pz)/.46), shade=(.46+.54*depth**1.6)*(.72+.28*Math.min(1,Math.max(0,(py-K.base)/(1-K.base)*1.3)))*(.9+.2*R()), P=[[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]];
    for (const [i1,j1] of P){ pos.push(px+t.x*i1+b.x*j1, Math.max(.01,py+t.y*i1+b.y*j1), pz+t.z*i1+b.z*j1); nor.push(out.x,out.y,out.z); uv.push((i1+1)/2,(j1+1)/2); col.push(shade,shade,shade); } }
  const stem=(x0,y0,z0,x1,y1,z1,r0,r1)=>{ const g=new THREE.CylinderGeometry(r1,r0,1,6,1,true).toNonIndexed(), A=new THREE.Vector3(x0,y0,z0), B=new THREE.Vector3(x1,y1,z1), d=B.clone().sub(A), len=d.length(), m=new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(.5), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0), d.normalize()), new THREE.Vector3(1,len,1)); g.applyMatrix4(m);
    const p=g.attributes.position, q=g.attributes.normal; for (let i=0;i<p.count;i++){ pos.push(p.getX(i),p.getY(i),p.getZ(i)); nor.push(q.getX(i),q.getY(i),q.getZ(i)); uv.push(2.5,.5); col.push(.8,.8,.8); } };
  if (kind<2){ stem(0,-.06,0,.01,K.base+.12,0,.045,.03); for (const L of lobes.slice(1,6)) stem(.01,K.base+.05,0,L[0]*.8,L[1]-.05,L[2]*.8,.024,.008); }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2)); g.setAttribute('color',new THREE.Float32BufferAttribute(col,3)); return g;
}
const LEAF_CUT = `
  float bark = step(1.9, vMapUv.x); vec4 leaf = texture2D(map, vMapUv); if (bark>.5) leaf = vec4(1.); diffuseColor.rgb *= leaf.rgb*mix(leafCol, barkCol, bark); diffuseColor.a = leaf.a;`;

function treeAtlas(renderer, models, leaf, px){ // photographs each model from five heights; far trees show these
  const W=px*ELEV, H=px*KINDS*VARIANTS, opts={minFilter:THREE.LinearMipmapLinearFilter, generateMipmaps:true, samples:4, anisotropy:4}, colour=new THREE.WebGLRenderTarget(W,H,opts), normal=new THREE.WebGLRenderTarget(W,H,opts);
  const cam=new THREE.OrthographicCamera(-.55,.55,.5,-.5,.01,10), old={t:renderer.getRenderTarget(), c:renderer.getClearColor(new THREE.Color()), a:renderer.getClearAlpha(), tm:renderer.toneMapping, sh:renderer.shadowMap.enabled, ac:renderer.autoClear}; renderer.toneMapping=THREE.NoToneMapping; renderer.shadowMap.enabled=false; renderer.autoClear=false;
  const mk=out=>new THREE.ShaderMaterial({side:THREE.DoubleSide, vertexColors:true, uniforms:{map:{value:leaf}, leafCol:{value:new THREE.Color()}, barkCol:{value:new THREE.Color()}}, vertexShader:'varying vec2 vMapUv; varying vec3 vN, vC; void main(){ vMapUv=uv; vC=color; vN=normalize(normalMatrix*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader:`uniform sampler2D map; uniform vec3 leafCol, barkCol; varying vec2 vMapUv; varying vec3 vN, vC; void main(){ vec4 diffuseColor=vec4(vC,1.); ${LEAF_CUT} if (diffuseColor.a<.42) discard; gl_FragColor=${out}; }`});
  const mats=[mk('vec4(sqrt(diffuseColor.rgb),1.)'), mk('vec4(normalize(vN)*.5+.5,1.)')], sc=new THREE.Scene(), mesh=new THREE.Mesh(models[0], mats[0]); mesh.frustumCulled=false; sc.add(mesh);
  [colour,normal].forEach((rt,pass)=>{ renderer.setRenderTarget(rt); const clear=new THREE.Color(pass?'#8080ff':'#000'); renderer.setClearColor(clear,0); rt.scissorTest=false; rt.viewport.set(0,0,W,H); renderer.clear(); mesh.material=mats[pass]; rt.scissorTest=true;
    for (let k=0;k<KINDS*VARIANTS;k++){ mesh.geometry=models[k]; const K=FOLIAGE[Math.floor(k/VARIANTS)]; mats[pass].uniforms.leafCol.value.set(K.col); mats[pass].uniforms.barkCol.value.set(K.trunk);
      for (let e=0;e<ELEV;e++){ const a=e/(ELEV-1)*Math.PI/2, hh=(Math.cos(a)+1.1*Math.sin(a))/2; cam.top=hh; cam.bottom=-hh; cam.updateProjectionMatrix(); cam.up.set(0,e===ELEV-1?0:1,e===ELEV-1?-1:0); cam.position.set(0,.5+Math.sin(a)*4,Math.cos(a)*4); cam.lookAt(0,.5,0);
        if (pass===0){ const col=new THREE.Color(K.col).multiplyScalar(.6); renderer.setClearColor(new THREE.Color(Math.sqrt(col.r),Math.sqrt(col.g),Math.sqrt(col.b)),0); }
        rt.viewport.set(e*px,k*px,px,px); rt.scissor.set(e*px,k*px,px,px); renderer.setRenderTarget(rt); renderer.clear(); renderer.render(sc,cam); } } });
  renderer.setRenderTarget(old.t); renderer.setClearColor(old.c,old.a); renderer.toneMapping=old.tm; renderer.shadowMap.enabled=old.sh; renderer.autoClear=old.ac; mats.forEach(m=>m.dispose());
  return {colour:colour.texture, normal:normal.texture};
}
const BILL_PARS = `attribute vec4 iA; attribute vec4 iB; uniform vec4 nearEye; varying vec2 vA0, vA1; varying float vMix, vTint; varying vec3 vR, vU, vT;
void billboard(out vec3 mv, bool ortho){
  vec4 c = viewMatrix*vec4(iA.x, iA.y+iB.x*.5, iA.z, 1.); vec3 upV = (viewMatrix*vec4(0.,1.,0.,0.)).xyz; vT = ortho ? vec3(0.,0.,1.) : normalize(-c.xyz);
  float s = clamp(dot(vT, upV), 0., .9999), co = sqrt(1.-s*s); vec3 r = cross(upV, vT); vR = length(r)>.01 ? normalize(r) : vec3(1.,0.,0.); vU = cross(vT, vR);
  float hw = iB.y*1.1, hh = .5*(iB.x*co+iB.y*2.2*s), e = asin(s)/1.5707963*${(ELEV-1).toFixed(1)}, e0 = min(floor(e), ${(ELEV-2).toFixed(1)}), row = iB.z; vMix = smoothstep(.15,.85,e-e0); vTint = iA.w;
  vec2 q = uv; if (iB.w>.5) q.x = 1.-q.x; q = q*.97+.015; vA0 = vec2((e0+q.x)/${ELEV.toFixed(1)}, (row+q.y)/${(KINDS*VARIANTS).toFixed(1)}); vA1 = vA0+vec2(1./${ELEV.toFixed(1)},0.);
  mv = c.xyz + vR*(uv.x*2.-1.)*hw + vU*(uv.y*2.-1.)*hh; if (distance(iA.xz, nearEye.xy)<nearEye.z || iB.x<.02) mv = vec3(0., 0., 9e5); }\n`;

const mobileShare = phone => phone?.25:.4;
export async function createNature({renderer, scene, camera, day, toScene, width, height, hAt, manifest, base, phone, cover, groundPixels, water, photo}){
  const U = day.shared, leaf = leafTexture(), trees = readTrees(await (await fetch(base+manifest.trees.file)).arrayBuffer()), cells = cellsOf(trees), hidden = new Uint8Array(trees.n), row = i => trees.k[i]*VARIANTS+(trees.t[i]&1);
  const models=[], near=[]; for (let k=0;k<KINDS;k++) for (let v=0;v<VARIANTS;v++) models.push(treeGeometry(k, v+1, phone?.4:1));
  const atlas = treeAtlas(renderer, models, leaf, phone?128:256), nearEye = {value:new THREE.Vector4(0,0,0,0)}, root = new THREE.Group(); root.name='trees'; scene.add(root);
  // ---- far trees
  const bill = new THREE.MeshLambertMaterial({map:atlas.colour, alphaToCoverage:!phone, side:THREE.DoubleSide});
  bill.onBeforeCompile = sh => { Object.assign(sh.uniforms, {nearEye, normalAtlas:{value:atlas.normal}, sunDir:U.sunDir, sunCol:U.sunCol, photoFar:photo?photo.photoFar:{value:null}, photoOn:photo?photo.photoOn:{value:0}});
    sh.vertexShader = BILL_PARS + sh.vertexShader.replace('#include <project_vertex>', 'vec3 bmv; billboard(bmv, false); vec4 mvPosition = vec4(bmv,1.); gl_Position = projectionMatrix*mvPosition;')
      .replace('#include <worldpos_vertex>', 'vec4 worldPosition = vec4(iA.x, iA.y+iB.x*(.3+.6*uv.y), iA.z, 1.) + vec4(U_SUN*(iB.y*.9+min(18.,distance(cameraPosition, iA.xyz)*.0045)), 0.);\nif (photoOn>.5 && distance(cameraPosition, iA.xyz)>140.){ vPhoto = vec4(surface(texture2D(photoFar, vec2(iA.x/SIZE.x+.5, .5-iA.z/SIZE.y)).rgb), 1.); } else vPhoto = vec4(0.);').replace('#include <shadowmap_vertex>', '#include <shadowmap_vertex>').replaceAll('U_SUN','sunDir').replace('void main() {',`uniform vec3 sunDir; uniform sampler2D photoFar; uniform float photoOn; varying vec4 vPhoto; const vec2 SIZE = vec2(${width.toFixed(1)}, ${height.toFixed(1)});\n${PHOTO}void main() {`);
    sh.fragmentShader = 'uniform sampler2D normalAtlas; uniform vec3 sunCol; varying vec4 vPhoto; varying vec2 vA0, vA1; varying float vMix, vTint; varying vec3 vR, vU, vT;\n' + sh.fragmentShader
      .replace('#include <map_fragment>', 'vec4 t = mix(texture2D(map, vA0), texture2D(map, vA1), vMix); float cut = .38; t.a = clamp((t.a-cut)/max(fwidth(t.a),.0001)+.5, 0., 1.); if (t.a<.5) discard; diffuseColor.rgb = t.rgb*t.rgb*(.72+.56*vTint)*mix(vec3(1.05,.97,.82), vec3(.92,1.03,.95), fract(vTint*7.3)); { float far = smoothstep(150.,900.,length(vViewPosition)); diffuseColor.rgb *= 1.15+.25*far*(1.-vPhoto.a); float l = dot(diffuseColor.rgb, vec3(.3,.59,.11)); vec3 seen = max(vPhoto.rgb, vec3(.012,.016,.008)); float leafy = smoothstep(-.006, .008, seen.g-seen.r); diffuseColor.rgb = mix(diffuseColor.rgb, seen*vec3(1.07,1.,.88)*clamp(l/.055,.55,1.8)*1.15, vPhoto.a*mix(.2,.62,leafy)*far); } diffuseColor.a = t.a;')
      .replace('#include <normal_fragment_maps>', 'vec3 an = mix(texture2D(normalAtlas, vA0), texture2D(normalAtlas, vA1), vMix).xyz*2.-1.; normal = normalize(vR*an.x+vU*an.y+vT*max(an.z,.3));'); sh.fragmentShader = lightShadow(sh.fragmentShader); };
  bill.customProgramCacheKey = () => 'far-trees'; day.adopt(bill);
  const depth = new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking, map:atlas.colour, side:THREE.DoubleSide});
  depth.onBeforeCompile = sh => { Object.assign(sh.uniforms, {nearEye}); sh.vertexShader = BILL_PARS + sh.vertexShader.replace('#include <project_vertex>', 'vec3 bmv; billboard(bmv, true); vec4 mvPosition = vec4(bmv,1.); gl_Position = projectionMatrix*mvPosition;');
    sh.fragmentShader = 'varying vec2 vA0, vA1; varying float vMix;\n' + sh.fragmentShader.replace('#include <map_fragment>', 'if (mix(texture2D(map, vA0).a, texture2D(map, vA1).a, vMix)<.4) discard;'); };
  const quad = new THREE.PlaneGeometry(1,1);
  for (const c of cells){ const n=c.ids.length, A=new Float32Array(n*4), B=new Float32Array(n*4), g=new THREE.InstancedBufferGeometry(); g.index=quad.index; g.setAttribute('position',quad.attributes.position); g.setAttribute('normal',quad.attributes.normal); g.setAttribute('uv',quad.attributes.uv);
    c.ids.forEach((i,k)=>{ const [sx,sz]=toScene(trees.x[i],trees.y[i]); A[k*4]=sx; A[k*4+2]=sz; A[k*4+3]=trees.t[i]/255; B[k*4]=trees.h[i]*1.04; B[k*4+1]=Math.min(Math.max(trees.r[i]*1.12, trees.h[i]*.2), trees.h[i]*(trees.k[i]===2?.95:.85)+.3); B[k*4+2]=row(i); B[k*4+3]=(trees.t[i]>>1)&1; });
    g.setAttribute('iA', c.a=new THREE.InstancedBufferAttribute(A,4)); g.setAttribute('iB', c.b=new THREE.InstancedBufferAttribute(B,4)); g.instanceCount=n; const [mx,mz]=toScene((c.c+.5)*500,(c.r+.5)*500); c.mid=new THREE.Vector3(mx,0,mz); g.boundingSphere=new THREE.Sphere(c.mid,430);
    c.mesh=new THREE.Mesh(g,bill); c.mesh.customDepthMaterial=depth; c.mesh.castShadow=c.mesh.receiveShadow=true; c.mesh.userData.nolight=1; c.mesh.raycast=()=>{}; root.add(c.mesh); }
  function lift(c){ let lo=1e9, hi=-1e9; c.ids.forEach((i,k)=>{ const z=hAt(trees.x[i],trees.y[i]); if(z<lo)lo=z; if(z>hi)hi=z; c.a.array[k*4+1]=z-.12; c.b.array[k*4]=hidden[i]?0:trees.h[i]*1.04; }); c.a.needsUpdate=c.b.needsUpdate=true; c.mid.y=(lo+hi)/2; c.mesh.geometry.boundingSphere.radius=Math.hypot(360,(hi-lo)/2+20); }

  // ---- near trees: the full model
  const NEAR = phone?{reach:55,cap:90}:{reach:150,cap:520};
  const wind = `float sway = sin(time*1.3+instanceMatrix[3].x*.13+position.y*3.)*.006+sin(time*2.9+position.x*9.+instanceMatrix[3].z)*.003; transformed.xz += sway*position.y*vec2(1.,.6);`;
  models.forEach((g,k)=>{ const K=FOLIAGE[Math.floor(k/VARIANTS)], m=new THREE.MeshLambertMaterial({map:leaf, vertexColors:true, side:THREE.DoubleSide, alphaToCoverage:!phone});
    const col={leafCol:{value:new THREE.Color(K.col)}, barkCol:{value:new THREE.Color(K.trunk)}};
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, col, {time:U.time, sunDir:U.sunDir, sunCol:U.sunCol}); sh.vertexShader='uniform float time;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+wind);
      sh.fragmentShader='uniform vec3 leafCol, barkCol, sunDir, sunCol;\n'+sh.fragmentShader.replace('#include <map_fragment>', LEAF_CUT+' diffuseColor.a = clamp((diffuseColor.a-.42)/max(fwidth(diffuseColor.a),.0001)+.5,0.,1.); if (diffuseColor.a<.5) discard; if (bark<.5) '+CLEAR_VIEW)
        .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal *= faceDirection;')
        .replace('#include <emissivemap_fragment>', '{ vec3 sv = (viewMatrix*vec4(sunDir,0.)).xyz; float back = pow(max(dot(normalize(vViewPosition), -sv),0.),3.); totalEmissiveRadiance += diffuseColor.rgb*sunCol*back*.3*(1.-bark); }'); sh.fragmentShader = lightShadow(sh.fragmentShader); };
    m.customProgramCacheKey=()=>'near-trees'; day.adopt(m);
    const im=new THREE.InstancedMesh(g,m,NEAR.cap); im.count=0; im.frustumCulled=false; im.castShadow=im.receiveShadow=true; im.userData.nolight=1; im.raycast=()=>{}; im.instanceColor=new THREE.InstancedBufferAttribute(new Float32Array(NEAR.cap*3).fill(1),3);
    const dm=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking, map:leaf, side:THREE.DoubleSide}); dm.onBeforeCompile=sh=>{ sh.uniforms.time=U.time; sh.fragmentShader=sh.fragmentShader.replace('#include <map_fragment>','if (vMapUv.x<1.9 && texture2D(map,vMapUv).a<.42) discard;'); }; im.customDepthMaterial=dm; near.push(im); root.add(im); });
  const _m=new THREE.Matrix4(), _q=new THREE.Quaternion(), _s=new THREE.Vector3(), _p=new THREE.Vector3(), Y=new THREE.Vector3(0,1,0), _c=new THREE.Color();
  function fillNear(){ const {x:ex,z:ez,y:ey}=camera.position, found=[], R=NEAR.reach;
    for (const c of cells){ if (Math.abs(c.mid.x-ex)>250+R || Math.abs(c.mid.z-ez)>250+R) continue; const a=c.a.array; for (let k=0;k<c.ids.length;k++){ if (hidden[c.ids[k]]) continue; const d=Math.hypot(a[k*4]-ex, a[k*4+2]-ez); if (d<R && ey-a[k*4+1]<R*.8) found.push([d,c,k]); } }
    found.sort((a,b)=>a[0]-b[0]); const over=found.length>NEAR.cap, use=over?found.slice(0,NEAR.cap):found, reach=over?found[NEAR.cap][0]:(use.length?R:0), n=near.map(()=>0);
    for (const [,c,k] of use){ const i=c.ids[k], a=c.a.array, b=c.b.array, q=row(i), im=near[q], j=n[q]++; _p.set(a[k*4],a[k*4+1],a[k*4+2]); _q.setFromAxisAngle(Y, trees.t[i]*.61); _s.set(b[k*4+1]*2,b[k*4],b[k*4+1]*2); im.setMatrixAt(j,_m.compose(_p,_q,_s)); const t=trees.t[i]/255, w=(t*7.3)%1; _c.setRGB((1.05-.13*w)*(.72+.56*t),(.97+.06*w)*(.72+.56*t),(.82+.13*w)*(.72+.56*t)); im.setColorAt(j,_c); }
    near.forEach((im,q)=>{ im.count=n[q]; im.visible=n[q]>0; im.instanceMatrix.needsUpdate=im.instanceColor.needsUpdate=true; }); nearEye.value.set(ex,ez,reach,0); day.touch(); }

  // ---- grass around the visitor
  const GR = phone?{reach:18,step:.75}:{reach:46,step:.52}, gmax=Math.ceil((GR.reach*2/GR.step)**2*.8);
  const blade=mergeGeometries([0,1,2].map(i=>{ const g=new THREE.PlaneGeometry(.62,.46); g.translate(0,.21,0); g.rotateY(i*Math.PI/3); return g; })); { const q=blade.attributes.normal; for (let i=0;i<q.count;i++) q.setXYZ(i,0,1,0); }
  const gm=new THREE.MeshLambertMaterial({map:grassTexture(), side:THREE.DoubleSide, alphaToCoverage:!phone});
  gm.onBeforeCompile=sh=>{ sh.uniforms.time=U.time; sh.vertexShader='uniform float time; varying float vY;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvY=uv.y; { float g = sin(time*1.7+instanceMatrix[3].x*.35+instanceMatrix[3].z*.21)*.09+sin(time*4.1+instanceMatrix[3].x*2.)*.025; transformed.x += g*uv.y*uv.y; transformed.z += g*.5*uv.y*uv.y; }');
    sh.fragmentShader='varying float vY;\n'+sh.fragmentShader.replace('#include <map_fragment>','vec4 g=texture2D(map,vMapUv); g.a=clamp((g.a-.4)/max(fwidth(g.a),.0001)+.5,0.,1.); if(g.a<.5) discard; diffuseColor.rgb*=g.rgb*mix(.8,1.9,vY); diffuseColor.a=g.a;').replace('#include <normal_fragment_begin>','#include <normal_fragment_begin>\n normal*=faceDirection;'); sh.fragmentShader = lightShadow(sh.fragmentShader); };
  gm.customProgramCacheKey=()=>'grass'; day.adopt(gm);
  const grass=new THREE.InstancedMesh(blade,gm,gmax); grass.count=0; grass.frustumCulled=false; grass.receiveShadow=true; grass.userData.nolight=1; grass.raycast=()=>{}; grass.instanceColor=new THREE.InstancedBufferAttribute(new Float32Array(gmax*3),3); scene.add(grass);
  let ownGrass=true, blocked=()=>false; const gEye=new THREE.Vector3(1e9,0,0), hash=(a,b)=>{ const s=Math.sin(a*127.1+b*311.7)*43758.5453; return s-Math.floor(s); };
  function fillGrass(){ const ex=camera.position.x, ez=camera.position.z; let n=0; const R=GR.reach, S=GR.step, i0=Math.floor((ex-R)/S), i1=Math.ceil((ex+R)/S), j0=Math.floor((ez-R)/S), j1=Math.ceil((ez+R)/S);
    for (let i=i0;i<=i1;i++) for (let j=j0;j<=j1;j++){ if (n>=gmax) break; const r1=hash(i,j), r2=hash(j,i+17), x=(i+r1)*S, z=(j+r2)*S, d=Math.hypot(x-ex,z-ez); if (d>R || (d>R*.55 && r1*.999<(d/R-.55)*1.6)) continue; const mx=x+width/2, my=height/2-z; if (mx<1||my<1||mx>width-1||my>height-1) continue;
      const g=groundPixels(mx,my), keep=(1-g.bare*.85)*(1-g.road*1.3)*(1-g.cover*.45); if (r2>keep || blocked(mx,my)) continue;
      const s=(.65+.8*hash(i+3,j+9))*(1-.5*Math.max(0,d/R-.6)); _p.set(x,hAt(mx,my)-.02,z); _q.setFromAxisAngle(Y,r1*6.28); _s.set(s*1.15,s*(.75+.5*r2),s*1.15); grass.setMatrixAt(n,_m.compose(_p,_q,_s)); const l=.92+.36*r2; grass.setColorAt(n,_c.setRGB(g.r*l,g.g*l,g.b*l)); n++; }
    grass.count=n; grass.instanceMatrix.needsUpdate=grass.instanceColor.needsUpdate=true; gEye.copy(camera.position); }

  // ---- pond: the recorded outline, level from the lidar
  const ponds=[]; for (const w of water){ const pts=w.ring.map(([x,y])=>{ const [a,b]=toScene(x,y); return new THREE.Vector2(a,-b); }), g=new THREE.ShapeGeometry(new THREE.Shape(pts)); g.rotateX(-Math.PI/2);
    const m=new THREE.MeshStandardMaterial({color:'#16302f', roughness:.07, metalness:0, envMapIntensity:1.7}); m.onBeforeCompile=sh=>{ sh.uniforms.time=U.time; sh.vertexShader='varying vec3 vP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvP=(modelMatrix*vec4(position,1.)).xyz;');
      sh.fragmentShader='uniform float time; varying vec3 vP;\nfloat wv(vec2 p){ return sin(p.x*1.7+time*1.1)*.5+sin(p.y*2.3-time*.9+p.x*.8)*.4+sin((p.x+p.y)*4.1+time*2.1)*.22+sin((p.x*.7-p.y)*7.3-time*2.7)*.12; }\n'+sh.fragmentShader.replace('#include <normal_fragment_maps>','{ vec2 p=vP.xz*.8; float e=.05, fade=1./(1.+length(vViewPosition)*.006), a=wv(p), dx=(wv(p+vec2(e,0.))-a)/e, dz=(wv(p+vec2(0.,e))-a)/e; normal=normalize((viewMatrix*vec4(normalize(vec3(-dx*.022*fade,1.,-dz*.022*fade)),0.)).xyz); }'); };
    m.customProgramCacheKey=()=>'pond'; day.adopt(m); const mesh=new THREE.Mesh(g,m); mesh.position.y=w.level+.12; mesh.receiveShadow=true; mesh.name='pond'; mesh.raycast=()=>{}; scene.add(mesh); ponds.push(mesh); }

  const garden={geometry:treeGeometry(0,3,mobileShare(phone)), material:near[0].material, depth:near[0].customDepthMaterial};
  const nEye=new THREE.Vector3(1e9,0,0); let stale=true;
  return {
    root, trees, grass, ponds, atlas, garden,
    setBlocked(fn, hiddenBy){ blocked=fn; for (let i=0;i<trees.n;i++) hidden[i]=hiddenBy(trees.x[i],trees.y[i],trees.r[i])?1:0; cells.forEach(lift); stale=true; gEye.x=1e9; day.touch(); },
    relift(squares){ for (const c of cells) if (squares.some(r=>r.x<(c.c+1)*500+1&&r.x+r.w>c.c*500-1&&r.y<(c.r+1)*500+1&&r.y+r.h>c.r*500-1)) lift(c); stale=true; gEye.x=1e9; day.touch(); },
    regrass(){ gEye.x=1e9; },
    update(){ const p=camera.position; for (const c of cells){ const d=Math.max(0,Math.hypot(c.mid.x-p.x,(c.mid.y-p.y),c.mid.z-p.z)-300), t=minHeightAt(phone?d*1.8:d); let lo=0,hi=c.ids.length; if (t) while(lo<hi){ const m=(lo+hi)>>1; trees.h[c.ids[m]]>=t?lo=m+1:hi=m; } else lo=hi; c.mesh.geometry.instanceCount=lo; c.mesh.visible=lo>0; }
      if (stale || nEye.distanceTo(p)>(phone?6:14)){ stale=false; nEye.copy(p); fillNear(); }
      const [mx,my]=[p.x+width/2,height/2-p.z], up=p.y-hAt(mx,my); grass.visible=ownGrass&&up<30; if (grass.visible && gEye.distanceTo(p)>(phone?2.5:4)) fillGrass(); },
    setGrass(on){ ownGrass=on; if (!on) grass.visible=false; },
    isHidden:i=>!!hidden[i],
    get stats(){ return {plants:trees.n, hidden:hidden.reduce((a,b)=>a+b,0), near:near.reduce((a,m)=>a+m.count,0), grass:grass.visible?grass.count:0}; },
  };
}

// ------------------------------------------------------------------ the mountains around the map, so the land does not end in a cut edge
/** The ball round what an index really uses, when many geometries share their points. */
export function ballOf(THREE,g){ const p=g.attributes.position, b=new THREE.Box3(), v=new THREE.Vector3(); for (const i of g.index.array) b.expandByPoint(v.fromBufferAttribute(p,i)); g.boundingBox=b; g.boundingSphere=b.getBoundingSphere(new THREE.Sphere()); }
export function surroundings({scene, day, detail, H, meta, width, height, edge, phone, colours}){
  const st=meta.step, N=meta.n, pos=[], col=[], id=new Int32Array(N*N).fill(-1), z=(i,j)=>H[i*N+j]/65535*meta.zmax, nor=[], c=new THREE.Color(), R=mulberry(5);
  const inX=x=>x>0&&x<width, inY=y=>y>0&&y<height, dry=new THREE.Color(colours.dry), brush=new THREE.Color(colours.brush), rock=new THREE.Color(colours.rock), sea=new THREE.Color('#2c4f63');
  const vert=(i,j)=>{ if (id[i*N+j]>=0) return id[i*N+j]; let x=meta.x0+j*st, y=meta.ytop-i*st, h=z(i,j);
    if (inX(x)&&inY(y)){ const d=[x,width-x,y,height-y], m=d.indexOf(Math.min(...d)); const E=9; if (m===0) x=E; else if (m===1) x=width-E; if (m>1||x<E*2&&y<E*3||0){ if (m===2) y=E; else if (m===3) y=height-E; } h=edge(x,y)-2.5; }
    const a=Math.max(1,Math.min(N-2,i)), b=Math.max(1,Math.min(N-2,j)), gx=(z(a,b+1)-z(a,b-1))/(2*st), gy=(z(a-1,b)-z(a+1,b))/(2*st), s=Math.hypot(gx,gy), L=Math.hypot(s,1), north=-gy/Math.max(s,.05), t=Math.max(0,Math.min(1,.38+north*.34+(h>500?.18:0)+(R()-.5)*.35));
    c.copy(dry).lerp(brush,t).lerp(rock,Math.max(0,Math.min(.6,(s-.55)*1.4))); if (h<1.5) c.copy(sea); id[i*N+j]=pos.length/3; pos.push(x-width/2,h,height/2-y); col.push(c.r,c.g,c.b); nor.push(-gx/L,1/L,gy/L); return id[i*N+j]; };
  // Q2: the hills are drawn as finely as they can be told apart from the ranch (about a pixel and a half), whole around the ranch, and in squares so that those behind the camera are left out
  const away=(i,j)=>{ const x=meta.x0+j*st, y=meta.ytop-i*st; return Math.hypot(Math.max(-x,0,x-width),Math.max(-y,0,y-height)); }, all=thinGrid(N,z,(i,j)=>{ const d=away(i,j); return d<st*4?(phone?6:0):Math.max(d,1500)*(phone?.003:.0015); });
  const inside=k=>inX(meta.x0+(k%N)*st)&&inY(meta.ytop-(k/N|0)*st), seen=[]; for (let t=0;t<all.length;t+=3) if (!(inside(all[t])&&inside(all[t+1])&&inside(all[t+2]))) seen.push(all[t],all[t+1],all[t+2]);
  const squares=[...inSquares(seen,N,84).values()].map(l=>l.map(k=>vert(k/N|0,k%N))), P=new THREE.Float32BufferAttribute(pos,3), C=new THREE.Float32BufferAttribute(col,3), NN=new THREE.Float32BufferAttribute(nor,3), root=new THREE.Group(); root.name='surroundings';
  const blank=new THREE.DataTexture(new Uint8Array(4),1,1); blank.needsUpdate=true; const uniforms={ringMap:{value:blank}, ringOn:{value:0}}, box=[meta.x0,meta.ytop-(N-1)*st,(N-1)*st,(N-1)*st];
  const m=new THREE.MeshLambertMaterial({vertexColors:true}); m.onBeforeCompile=sh=>{ Object.assign(sh.uniforms,uniforms); sh.uniforms.detailMap=detail; sh.uniforms.brushCol={value:brush}; sh.vertexShader='varying vec3 vW;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvW=transformed;');
    sh.fragmentShader='varying vec3 vW; uniform sampler2D detailMap, ringMap; uniform vec3 brushCol; uniform float ringOn;\n'+PHOTO+sh.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
  { float d=length(vViewPosition), a=texture2D(detailMap,vW.xz/1900.).r, b=texture2D(detailMap,vW.zx/410.).a, c=texture2D(detailMap,vW.xz/93.).a, land=step(1.5,vW.y), f=1.-smoothstep(1500.,7000.,d);
    float k=smoothstep(.46,.58,a*.4+b*.35+mix(.5,c,f)*.25+(1.-dot(diffuseColor.rgb,vec3(1.2)))*.16); diffuseColor.rgb=mix(diffuseColor.rgb, mix(diffuseColor.rgb*1.1, brushCol*(.62+.5*c), k), land*.62);
    if (ringOn>.5){ vec2 q=vec2((vW.x+${(width/2).toFixed(1)}-(${box[0].toFixed(1)}))/${box[2].toFixed(1)}, (${(height/2).toFixed(1)}-vW.z-(${box[1].toFixed(1)}))/${box[3].toFixed(1)}); diffuseColor.rgb=surface(texture2D(ringMap,q).rgb)*(.86+.28*mix(.5,c,f)); } }`); }; m.customProgramCacheKey=()=>'far-hills'; day.adopt(m); for (const l of squares){ const g=new THREE.BufferGeometry(); g.setAttribute('position',P); g.setAttribute('color',C); g.setAttribute('normal',NN); g.setIndex(new THREE.BufferAttribute(new Uint32Array(l),1)); ballOf(THREE,g); const mesh=new THREE.Mesh(g,m); mesh.name='far hills'; mesh.renderOrder=LAST.hills; mesh.raycast=()=>{}; mesh.receiveShadow=true; root.add(mesh); }
  scene.add(root); return {mesh:root, uniforms, box};
}
