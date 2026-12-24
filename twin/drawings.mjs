// Buildings that exist only as Mark's drawings, shown with the walls, openings and roofs the drawings give them.
// scripts/l71/build_drawings.py runs his drawing program and writes the files read here. All of them share one material and,
// from afar, one mesh: 33 buildings in one draw call. The detailed copy of one building is fetched when it is big on screen.
import * as THREE from 'three';

/** Colour, roughness, metalness and pattern of each material number, in the order of drawings.json `materials`. Colours are the drawing kit's own (linear). */
export const LOOK = {
  rammed_earth:[[.70,.53,.38],.92,0,1], limestone:[[.68,.58,.45],.85,0,2], lime:[[.86,.81,.71],.9,0,0], cob:[[.72,.58,.43],.95,0,0],
  cedar:[[.50,.31,.17],.65,0,3], terracotta:[[.66,.40,.26],.7,0,4], zinc:[[.46,.48,.49],.42,.45,5], copper:[[.34,.52,.45],.5,.3,5],
  sedum:[[.30,.32,.16],.96,0,6], glass:[[.055,.085,.095],.05,.1,7], polycarb:[[.62,.70,.68],.18,0,8], bronze:[[.17,.12,.075],.4,.6,0],
  travertine:[[.80,.71,.57],.6,0,9], water:[[.05,.20,.22],.04,0,10], gravel:[[.62,.53,.39],.95,0,6], glulam:[[.66,.48,.30],.55,0,3]};

/** One building out of a file: `[offset, vertices, indices]` -> typed views, no copies. */
export function part(buffer, [at, nv, ni]){
  const pad=n=>(n+3)&~3, pos=new Int16Array(buffer,at,nv*3), nrm=new Int8Array(buffer,at+=pad(nv*6),nv*4), uv=new Int16Array(buffer,at+=nv*4,nv*2), idx=new Uint16Array(buffer,at+=nv*4,ni);
  return {pos,nrm,uv,idx,nv,ni};
}
/** Many placed parts as one geometry, in the scene's own metres. `placed`: [{part, x, y, z, rot}]. Returns the geometry and, per building, its first index and index count. */
export function mergeParts(placed, step=.002, uvStep=.01){
  const nv=placed.reduce((n,p)=>n+p.part.nv,0), ni=placed.reduce((n,p)=>n+p.part.ni,0), pos=new Float32Array(nv*3), nrm=new Int8Array(nv*4), uv=new Float32Array(nv*2), idx=new Uint32Array(ni), ranges=[]; let v=0, i=0;
  for (const q of placed){ const p=q.part, c=Math.cos(q.rot), s=Math.sin(q.rot);
    for (let k=0;k<p.nv;k++){ const x=p.pos[k*3]*step, y=p.pos[k*3+1]*step, z=p.pos[k*3+2]*step, a=p.nrm[k*4], b=p.nrm[k*4+2], o=(v+k)*3, m=(v+k)*4, u=(v+k)*2;
      pos[o]=q.x+c*x+s*z; pos[o+1]=q.y+y; pos[o+2]=q.z-s*x+c*z; nrm[m]=Math.round(c*a+s*b); nrm[m+1]=p.nrm[k*4+1]; nrm[m+2]=Math.round(-s*a+c*b); nrm[m+3]=p.nrm[k*4+3]; uv[u]=p.uv[k*2]*uvStep; uv[u+1]=p.uv[k*2+1]*uvStep; }
    for (let k=0;k<p.ni;k++) idx[i+k]=p.idx[k]+v;
    ranges.push([i,p.ni]); v+=p.nv; i+=p.ni; }
  const g=new THREE.BufferGeometry(), both=new THREE.InterleavedBuffer(nrm,4); g.setAttribute('position',new THREE.BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.InterleavedBufferAttribute(both,3,0,true));
  g.setAttribute('finish',new THREE.InterleavedBufferAttribute(both,1,3,false)); g.setAttribute('uv',new THREE.BufferAttribute(uv,2)); g.setIndex(new THREE.BufferAttribute(idx,1)); g.computeBoundingSphere(); g.computeBoundingBox();
  return {geometry:g, ranges};
}
/** Which building a triangle belongs to. */
export function ownerOf(ranges, face){ const i=face*3; let a=0, b=ranges.length-1; while (a<b){ const m=(a+b+1)>>1; if (ranges[m][0]<=i) a=m; else b=m-1; } return a; }

/** The one material. Patterns (strata, courses, boards, tiles, seams) are drawn from the metres along the surface and fade out before they get finer than a pixel. */
export function drawnMaterial(materials){
  const look=materials.map(k=>LOOK[k]), n=look.length, m=new THREE.MeshStandardMaterial({color:'#fff', roughness:1, metalness:1, side:THREE.DoubleSide});
  const list=(type,a)=>`${type}[${n}](${a.join(',')})`, f=x=>Number(x).toFixed(4);
  m.onBeforeCompile=sh=>{
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nattribute float finish; varying float vFinish; varying vec2 vMetres;').replace('#include <begin_vertex>','#include <begin_vertex>\nvFinish=finish; vMetres=uv;');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>',`#include <common>
varying float vFinish; varying vec2 vMetres;
const vec3 LOOK_C[${n}]=${list('vec3',look.map(l=>`vec3(${l[0].map(f)})`))};
const vec3 LOOK_R[${n}]=${list('vec3',look.map(l=>`vec3(${f(l[1])},${f(l[2])},${f(l[3])})`))};
float dh(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float dn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(dh(i),dh(i+vec2(1,0)),f.x),mix(dh(i+vec2(0,1)),dh(i+vec2(1,1)),f.x),f.y); }
// a joint every "size" metres, "w" wide; gone once a joint is thinner than the pixel it falls in
float joint(float x,float size,float w){ float d=abs(fract(x/size)-.5)*size, p=fwidth(x); return (1.-smoothstep(w*.5,w*.5+p,size*.5-d))*clamp(1.6*w/max(p,1e-5)-.2,0.,1.); }
vec3 drawn(int k,vec2 q,out vec2 rm){ vec3 c=LOOK_C[k], r=LOOK_R[k]; int t=int(r.z+.5); rm=r.xy; float far=smoothstep(.02,.6,max(fwidth(q.x),fwidth(q.y))), e=dn(q*.35+7.), g=mix(dn(q*9.),.5,far);
  c*=.9+.14*e+.08*(g-.5);
  if(t==1){ float s=dn(vec2(q.x*.18,q.y*5.5)); c*=mix(.80+.36*s,1.,far*.7); c=mix(c,c*vec3(1.07,.96,.86),dn(vec2(q.x*.1,q.y*1.7))); }
  else if(t==2){ float row=floor(q.y/.3); vec2 s=vec2(q.x+.31*row,q.y); c*=mix(.88+.24*dh(vec2(floor(s.x/.62),row)),1.,far); c*=1.-.38*max(joint(s.x,.62,.012),joint(s.y,.3,.012)); }
  else if(t==3){ c*=mix(.8+.36*dh(vec2(floor(q.x/.14),3.)),.98,far)*(.92+.16*mix(dn(vec2(q.x*40.,q.y*1.3)),.5,far)); c*=1.-.45*joint(q.x,.14,.01); }
  else if(t==4){ float row=floor(q.y/.34); c*=mix(.8+.34*dh(vec2(floor(q.x/.22),row)),1.,far); c*=1.-.5*max(joint(q.x,.22,.03),joint(q.y,.34,.03)); }
  else if(t==5){ float s=joint(q.x,.43,.035); c*=mix(.93+.12*dh(vec2(floor(q.x/.43),1.)),1.,far)*(1.-.35*s); rm.x+=.12*g; }
  else if(t==6){ c*=.72+.42*dn(q*1.6)+.26*(g-.5); c=mix(c,c*vec3(1.25,1.12,.8),smoothstep(.55,.8,dn(q*.22+3.))); }
  else if(t==7){ c*=.8+.5*dn(q*.4); }
  else if(t==8){ c*=1.-.45*max(joint(q.x,1.2,.06),joint(q.y,1.2,.06)); }
  else if(t==9){ c*=1.-.3*max(joint(q.x,.6,.01),joint(q.y,.4,.01)); }
  return c; }`)
      .replace('#include <color_fragment>','#include <color_fragment>\nvec2 rm; diffuseColor.rgb*=drawn(int(vFinish+.5),vMetres,rm);')
      .replace('#include <roughnessmap_fragment>','float roughnessFactor=rm.x;').replace('#include <metalnessmap_fragment>','float metalnessFactor=rm.y;'); };
  m.customProgramCacheKey=()=>'drawn'; m.name='drawn'; return m;
}

/** The drawings on the land. `sites`: [{asset_id, x, y, z, rot}] in scene axes. Resolves to null for a building the files do not hold. */
export async function loadDrawings(base, get=u=>fetch(u).then(r=>{ if (!r.ok) throw new Error(u+' '+r.status); return r; })){
  const [head, far]=await Promise.all([get(base+'drawings.json').then(r=>r.json()), get(base+'drawings-far.bin').then(r=>r.arrayBuffer())]), material=drawnMaterial(head.materials); let near=null;
  return {head, material, has:id=>!!head.buildings[id], top:id=>head.buildings[id].top,
    far(sites){ const {geometry,ranges}=mergeParts(sites.map(s=>({...s, part:part(far,head.buildings[s.asset_id].far)})),head.step,head.uv_step), mesh=new THREE.Mesh(geometry,material), whole=geometry.index.array.slice(), away=new Set();
      mesh.name='drawn buildings'; mesh.userData.ranges=ranges;
      // a building whose detailed copy stands there leaves the shared mesh: its triangles shrink to nothing
      mesh.userData.hide=(i,on)=>{ if (away.has(i)===on) return false; on?away.add(i):away.delete(i); const [a,n]=ranges[i], x=geometry.index; if (on) x.array.fill(whole[a],a,a+n); else x.array.set(whole.subarray(a,a+n),a); x.addUpdateRange(a,n); x.needsUpdate=true; return true; };
      return mesh; },
    async near(site){ const b=await (near??=get(base+'drawings-near.bin').then(r=>r.arrayBuffer()).catch(e=>{ near=null; throw e; })); const {geometry}=mergeParts([{part:part(b,head.buildings[site.asset_id].near),x:0,y:0,z:0,rot:0}],head.step,head.uv_step), mesh=new THREE.Mesh(geometry,material);
      mesh.position.set(site.x,site.y,site.z); mesh.rotation.y=site.rot; return mesh; }};
}
