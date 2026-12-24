// Sun, sky, haze and shadows for the whole land. The sun stands where it does at this latitude on a late-August day.
import * as THREE from 'three';
import {CSM} from 'three/addons/csm/CSM.js';
import {LAST} from './screen-size.mjs';

const RAD = Math.PI/180;
export const HOURS = {morning:8, midday:12.5, afternoon:16.2, golden:18.1};
// Unit vector toward the sun, scene axes (x east, y up, z south). hour = local solar time.
export function sunDirection(hour, lat=34.43, decl=11){
  const H=(hour-12)*15*RAD, p=lat*RAD, d=decl*RAD;
  const up=Math.sin(p)*Math.sin(d)+Math.cos(p)*Math.cos(d)*Math.cos(H), east=-Math.cos(d)*Math.sin(H), north=Math.cos(p)*Math.sin(d)-Math.sin(p)*Math.cos(d)*Math.cos(H);
  return [east, up, -north];
}
const SKY_FRAG = `
varying vec3 vDir; uniform vec3 sunDir, zenith, horizon, glow; uniform float clouds;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<6;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }
void main(){
  vec3 d=normalize(vDir); float y=max(d.y,0.), m=max(dot(d,sunDir),0.);
  vec3 c=mix(horizon, zenith, 1.-exp(-y*3.4)); c=mix(c, c*vec3(.72,.86,1.04), smoothstep(.25,1.,y)*.6);
  c+=glow*(pow(m,6.)*.16+pow(m,48.)*.4)*(1.-.5*y);
  if(d.y>.01){ vec2 q=d.xz/(d.y+.09)*1.05; float w=fbm(q*vec2(.9,1.7)+fbm(q*2.1)*1.1), k=smoothstep(.5,.86,w)*smoothstep(.02,.24,d.y)*clouds; c=mix(c, mix(vec3(1.),glow,.25)*1.12, k*.72); }
  c+=glow*smoothstep(.99988,.99996,m)*14.;
  gl_FragColor=vec4(mix(c,horizon,smoothstep(.015,-.01,d.y)),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const lerpC=(a,b,t)=>new THREE.Color(a).lerp(new THREE.Color(b),t);

export function createDaylight({renderer, scene, camera, phone}){
  const n = phone?2:3, csm = new CSM({camera, parent:scene, cascades:n, maxFar:1500, mode:'custom', customSplitsCallback:(c,near,far,out)=>out.push(...(n===2?[.28,1]:[.1,.34,1])),
    shadowMapSize:phone?1024:2048, lightDirection:new THREE.Vector3(-1,-1,-1).normalize(), lightIntensity:3, lightNear:1, lightFar:6000, lightMargin:900});
  const shared = {CSM_cascades:{value:[]}, cameraNear:{value:1}, shadowFar:{value:1500}, sunDir:{value:new THREE.Vector3(0,1,0)}, sunCol:{value:new THREE.Color()}, time:{value:0}};
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
  const hemi = new THREE.HemisphereLight('#bcd4ee','#6b5a40',1); scene.add(hemi);
  scene.fog = new THREE.FogExp2('#c9d6de', 6e-5); scene.background = null;
  const mat = new THREE.ShaderMaterial({side:THREE.BackSide, depthWrite:false, depthTest:true, fog:false, uniforms:{sunDir:shared.sunDir, zenith:{value:new THREE.Color()}, horizon:{value:new THREE.Color()}, glow:{value:new THREE.Color()}, clouds:{value:1}},
    vertexShader:'varying vec3 vDir; void main(){ vDir=position; vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.); gl_Position=p.xyww; }', fragmentShader:SKY_FRAG});
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1,48,24), mat); dome.frustumCulled=false; dome.renderOrder=LAST.sky; dome.name='sky'; scene.add(dome);
  const pmrem = new THREE.PMREMGenerator(renderer); let env = null;
  let far = 0, dirty = true, hour = 0; const last = new THREE.Matrix4();

  function setHour(h){
    hour = h; const s = sunDirection(h), v = new THREE.Vector3(...s).normalize(), low = Math.max(0, 1-v.y/.62);
    shared.sunDir.value.copy(v); csm.lightDirection.copy(v).negate();
    const sun = lerpC('#fff4e2','#ffb069',low**1.5); shared.sunCol.value.copy(sun);
    for (const l of csm.lights){ l.color.copy(sun); l.intensity = 7.2-1.6*low; }
    hemi.color.copy(lerpC('#b9d0ee','#b4bbdc',low)); hemi.groundColor.copy(lerpC('#87744f','#7c5f42',low)); hemi.intensity = 3.1-.2*low; renderer.toneMappingExposure = 1+.75*low;
    mat.uniforms.zenith.value.copy(lerpC('#2f6bb4','#3c5f9d',low)); mat.uniforms.horizon.value.copy(lerpC('#bdd2e2','#f0c79e',low**1.6)); mat.uniforms.glow.value.copy(lerpC('#fff3df','#ffb77a',low));
    scene.fog.color.copy(mat.uniforms.horizon.value).multiplyScalar(.94);
    const s2 = new THREE.Scene(), d2 = new THREE.Mesh(dome.geometry, mat.clone()); d2.material.uniforms.sunDir.value.copy(v); d2.frustumCulled=false; s2.add(d2);
    const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; const next = pmrem.fromScene(s2, .02, .1, 10); renderer.toneMapping = tm;
    env?.dispose(); env = next; scene.environment = env.texture; scene.environmentIntensity = .7; dirty = true;
  }
  // Every lit material goes through here once: shadows, and whatever else it already added to its shader.
  function adopt(m){
    if (!m || m.defines?.USE_CSM || !(m.isMeshStandardMaterial||m.isMeshLambertMaterial||m.isMeshPhongMaterial)) return m;
    const before = m.onBeforeCompile, key = m.customProgramCacheKey.call(m); 
    m.defines = {...m.defines, USE_CSM:1, CSM_CASCADES:n};
    m.onBeforeCompile = (sh, r) => { Object.assign(sh.uniforms, {CSM_cascades:shared.CSM_cascades, cameraNear:shared.cameraNear, shadowFar:shared.shadowFar}); before.call(m, sh, r); };
    m.customProgramCacheKey = () => 'day|'+key; m.needsUpdate = true; return m;
  }
  function adoptAll(root, {cast=true, receive=true}={}){ root.traverse(o => { if (!o.isMesh || o.userData.nolight) return; for (const m of [].concat(o.material)) adopt(m); if (o.material.isMeshBasicMaterial) return; if (cast && !o.material.transparent) o.castShadow = true; if (receive) o.receiveShadow = true; }); }
  // Anything drawn with a material that never went through adopt() is lit once per cascade and looks washed out.
  // New pieces arrive at any time (a rebuilt bench, a loaded person), so whatever is in view is checked, once a second and on request.
  let swept = -1e9;
  function sweep(){ scene.traverseVisible(o => { if (o.isMesh && !o.userData.nolight) for (const m of [].concat(o.material)) adopt(m); }); }
  function range(want){ // how far shadows reach follows the view; steps of a quarter keep the edges from crawling
    const f = 1.25**Math.round(Math.log(Math.min(Math.max(want, 160), phone?2500:5200))/Math.log(1.25)); if (f===far) return false; far = f; csm.maxFar = f; return true;
  }
  function update(distance, now){
    if (now-swept>1000){ swept = now; sweep(); } shared.time.value = now/1000; camera.updateMatrixWorld();
    const changed = range(distance*2.6), moved = !last.equals(camera.matrixWorld);
    if (changed || dirty){ csm.updateFrustums(); csm.getExtendedBreaks(shared.CSM_cascades.value); shared.cameraNear.value = camera.near; shared.shadowFar.value = Math.min(camera.far, csm.maxFar);
      for (const l of csm.lights){ const c = l.shadow.camera, texel = (c.right-c.left)/csm.shadowMapSize; l.shadow.normalBias = texel*1.6; l.shadow.bias = -.00025; l.shadow.radius = phone?1:1.6; c.far = far*2+3000; csm.lightMargin = Math.min(1500, 300+far*.5); c.updateProjectionMatrix(); } }
    if (moved || changed || dirty){ csm.update(); last.copy(camera.matrixWorld); renderer.shadowMap.needsUpdate = true; dirty = false; }
  }
  return {csm, shared, dome, setHour, adopt, adoptAll, sweep, update, touch:()=>{dirty=true;}, get hour(){return hour;}, get far(){return far;}};
}
