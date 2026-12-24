// The page's own ground (10 m squares, 580 thousand triangles) drawn no finer than it can be seen. Each tile gets coarser copies of its
// index, made one at a time after the first picture; they share the tile's points and keep its rim whole, so tiles always meet.
// Light and rock follow the full grid through a small picture of its slopes, so a coarser tile looks the same.
import {thinGrid} from './thin-grid.mjs';

/** Largest miss in metres of each coarser copy. */
export const MISS = [1.2, 3, 8];
/** One coarser index of a tile: `y(k)` height of point k of a grid `nx` wide; the tile spans these rows and columns. */
export function coarser(y, nx, [row,rowEnd,col,colEnd], miss){
  const R=rowEnd-row, C=colEnd-col, n=Math.max(R,C)+1, t=thinGrid(n,(i,j)=>y(Math.min(row+i,rowEnd)*nx+Math.min(col+j,colEnd)),(i,j)=>i>R||j>C?1e9:i===0||j===0||i===R||j===C?0:miss), out=[];
  for (let q=0;q<t.length;q+=3){ if ([0,1,2].some(w=>(t[q+w]/n|0)>R||t[q+w]%n>C)) continue; for (let w=0;w<3;w++) out.push((row+(t[q+w]/n|0))*nx+col+t[q+w]%n); }
  return new Uint32Array(out);
}
/** Which copy to draw at `dist` metres: the coarsest whose miss stays under `px` pixels. `perRadian`: pixels to a radian. `was`: the one drawn now, kept a little longer so nothing flickers. */
export function levelAt(dist, perRadian, px=1.3, was=0, misses=MISS){ let l=0; for (let i=0;i<misses.length;i++) if (misses[i]/Math.max(dist,1)*perRadian<px*(i+1<=was?1.2:1)) l=i+1; return l; }

/** Slopes of the whole grid as a picture, half floats, one texel to a grid point. */
export function slopePicture(THREE, y, nx, ny, step){ const d=new Uint16Array(nx*ny*4), half=THREE.DataUtils.toHalfFloat;
  for (let i=0;i<ny;i++) for (let j=0;j<nx;j++){ const k=i*nx+j, w=j?1:0, e=j<nx-1?1:0, n=i?1:0, s=i<ny-1?1:0, gx=(y(k+e)-y(k-w))/((w+e)*step), gz=(y(k+s*nx)-y(k-n*nx))/((n+s)*step), l=1/Math.hypot(gx,1,gz); d[k*4]=half(-gx*l); d[k*4+1]=half(l); d[k*4+2]=half(-gz*l); d[k*4+3]=15360; }
  const t=new THREE.DataTexture(d,nx,ny,THREE.RGBAFormat,THREE.HalfFloatType); t.minFilter=THREE.LinearMipmapLinearFilter; t.magFilter=THREE.LinearFilter; t.generateMipmaps=true; t.needsUpdate=true; return t; }
/** The page's ground reads its slopes from that picture. Call after the finer ground took its copy of the material. */
export function readSlopes(material, picture, {width,height,x0,ytop,step,nx,ny}){ const before=material.onBeforeCompile, key=material.customProgramCacheKey(), f=x=>Number(x).toFixed(3);
  material.onBeforeCompile=(sh,r)=>{ before(sh,r); sh.uniforms.pageSlope={value:picture};
    const face='normalize(cross(dFdx(vW), dFdy(vW))).y'; if (!sh.fragmentShader.includes(face)) throw Error('the ground no longer works out its slope as expected');
    sh.fragmentShader='uniform sampler2D pageSlope;\nvec3 pageN;\n'+sh.fragmentShader.replace(face,'pageN.y')
      .replace('#include <map_fragment>',`{ vec2 q=(vMapUv*vec2(${f(width)},${f(height)})-vec2(${f(x0)},${f(ytop)}))*vec2(1.,-1.)/${f(step)}+.5; pageN=normalize(texture2D(pageSlope,q/vec2(${f(nx)},${f(ny)})).xyz); }\n#include <map_fragment>`)
      .replace('#include <normal_fragment_begin>','#include <normal_fragment_begin>\nnormal=normalize((viewMatrix*vec4(pageN,0.)).xyz);'); };
  material.customProgramCacheKey=()=>key+'-slopes'; material.needsUpdate=true; }

/** `tiles`: [{mesh, span:[row,rowEnd,col,colEnd], bounds}] of one grid. Returns {step(), update(eye, perRadian, covered), stats}. */
export function createTerrainLOD({THREE, tiles, nx, depth, onReady=()=>{}}){
  const y=tiles[0].mesh.geometry.attributes.position, h=k=>y.getY(k), jobs=[]; let ready=false;
  const copy=(t,index)=>{ const g=new THREE.BufferGeometry(), full=t.levels[0]; for (const [n,a] of Object.entries(full.attributes)) g.setAttribute(n,a); g.setIndex(new THREE.BufferAttribute(index,1)); g.boundingBox=full.boundingBox; g.boundingSphere=full.boundingSphere; return g; };
  for (const t of tiles){ t.levels=[t.mesh.geometry]; t.now=0; MISS.forEach((m,i)=>jobs.push([i,()=>{ t.levels[i+1]=copy(t,coarser(h,nx,t.span,m)); }])); }
  jobs.sort((a,b)=>b[0]-a[0]);   // the coarsest first, they save the most
  // hills throw their shadows from a coarse copy that is only there for the shadow pictures
  function casters(){ for (const t of tiles){ const g=new THREE.BufferGeometry(); g.setIndex(t.levels[2].index); for (const [n,a] of Object.entries(t.levels[2].attributes)) g.setAttribute(n,a); g.boundingBox=t.mesh.geometry.boundingBox; g.boundingSphere=t.mesh.geometry.boundingSphere;
      const m=new THREE.Mesh(g,t.mesh.material); m.name='hill shadow'; m.castShadow=true; m.receiveShadow=true; m.customDepthMaterial=depth; m.raycast=()=>{}; g.setDrawRange(0,0); m.onBeforeShadow=()=>g.setDrawRange(0,Infinity); m.onAfterShadow=()=>g.setDrawRange(0,0); t.mesh.castShadow=false; t.mesh.parent.add(m); t.caster=m; } }
  return { get ready(){ return ready; },
    /** One tile's copy per call; true while there is more to do. */
    step(){ const j=jobs.shift(); if (j){ j[1](); return true; } if (!ready){ casters(); ready=true; onReady(); } return false; },
    /** `covered(span)`: finer ground lies over the whole tile, so it need not be drawn. */
    update(eye, perRadian, covered=()=>false){ for (const t of tiles){ const d=t.bounds.distanceToPoint(eye); let l=levelAt(d,perRadian,1.3,t.now); while (l&&!t.levels[l]) l--; if (l!==t.now){ t.now=l; t.mesh.geometry=t.levels[l]; } t.mesh.visible=!(ready&&covered(t)); } },
    get stats(){ return {ready, levels:tiles.map(t=>t.now), hidden:tiles.filter(t=>!t.mesh.visible).length, triangles:tiles.reduce((n,t)=>n+(t.mesh.visible?t.mesh.geometry.index.count/3:0),0)}; } };
}
