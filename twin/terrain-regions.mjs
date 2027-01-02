// Streams finer ground around the camera, one 500 m square at a time. The 10 m / 20 m mesh of the page stays loaded
// everywhere; where a square has arrived the page mesh is masked out in its shader, so the ground is always continuous.
// Data: twin/data/regions.json (scripts/l63/build_ground.py).
import {LAST} from './screen-size.mjs';
export const BUDGET = {
  desktop: {near:[450, 8], mid:[2000, 36], parallel:4},   // [metres from the camera, most squares held]
  phone:   {near:[300, 3], mid:[1000, 9],  parallel:2},
};
const boxDistance = (r, x, y, up) => Math.hypot(Math.max(r.x-x, 0, x-r.x-r.w), Math.max(r.y-y, 0, y-r.y-r.h), up);

// Which squares should be held, at which level. `held` (id → level) gives 20 % hysteresis so nothing flickers at a limit.
export function planRegions(regions, eye, budget, held = new Map()){
  const near = regions.map(r => ({id:r.id, d:boxDistance(r, eye.x, eye.y, Math.max(0, eye.z-Math.max(r.z[1], 0))*.7)})).sort((a,b) => a.d-b.d || (a.id<b.id?-1:1));
  const want = new Map(); let fine = 0;
  for (const {id, d} of near){ const h = held.get(id)||0;
    if (want.size>=budget.near[1]+budget.mid[1]) break;
    if (fine<budget.near[1] && d < budget.near[0]*(h===2?1.2:1)){ want.set(id, 2); fine++; }
    else if (want.size<budget.near[1]+budget.mid[1] && d < budget.mid[0]*(h?1.2:1)) want.set(id, 1); }
  return want;
}
// A tile is north row first with one spare cell on every side.
export function sampleTile(t, x, y){
  const j = Math.min(Math.max((x-t.r.x)/t.cell+1, 0), t.nx-1.001), i = Math.min(Math.max((t.r.y+t.r.h-y)/t.cell+1, 0), t.ny-1.001);
  const i0=i|0, j0=j|0, a=i-i0, b=j-j0, k=i0*t.nx+j0, H=t.H;
  return t.z0 + t.q*((H[k]*(1-b)+H[k+1]*b)*(1-a) + (H[k+t.nx]*(1-b)+H[k+t.nx+1]*b)*a);
}

const FLARE = .25;
export function createRegions({THREE, manifest, baseURL, decode, scene, material, toScene, width, height, baseEdge, grade, onChange, phone, fetchFn=fetch}){
  const M = manifest, size = M.size, budget = phone?BUDGET.phone:BUDGET.desktop, byId = new Map(M.regions.map(r=>[r.id,r])), at = (c,r) => c<0||r<0||c>=M.cols||r>=M.rows?null:M.regions[r*M.cols+c];
  const root = new THREE.Group(); scene.add(root);
  const tiles = new Map(), busy = new Map(), failed = new Map(); let want = new Map(), last = -1e9, fetched = 0, enabled = true;
  const mask = new Uint8Array(M.cols*M.rows*4), maskTex = new THREE.DataTexture(mask, M.cols, M.rows, THREE.RGBAFormat); maskTex.needsUpdate = true;
  const detail = material.clone(); detail.onBeforeCompile = material.onBeforeCompile; detail.customProgramCacheKey = material.customProgramCacheKey; if (material.defines) detail.defines = {...material.defines}; // clone() leaves these behind
  // the page mesh reaches 30 cm under a square whose neighbour is not loaded, so rounding cannot open a hairline between them
  { const before = material.onBeforeCompile, key = material.customProgramCacheKey();
    material.onBeforeCompile = (sh, r) => { before(sh, r); sh.uniforms.regionMask = {value:maskTex};
      sh.fragmentShader = 'uniform sampler2D regionMask;\n' + sh.fragmentShader.replace('#include <map_fragment>',
        `{ vec2 rp = vMapUv*vec2(${width.toFixed(1)}, ${height.toFixed(1)}); if (rp.x<${M.extent[0].toFixed(1)} && rp.y<${M.extent[1].toFixed(1)} && min(texelFetch(regionMask, ivec2(max(rp-.3,0.)/${size.toFixed(1)}), 0).r, texelFetch(regionMask, clamp(ivec2((rp+.3)/${size.toFixed(1)}), ivec2(0), textureSize(regionMask, 0)-ivec2(1)), 0).r) > .5) discard; }\n#include <map_fragment>`); };
    material.customProgramCacheKey = () => key+'-regions'; material.needsUpdate = true; }

  const setMask = (r, on) => { mask[(r.r*M.cols+r.c)*4] = on?255:0; maskTex.needsUpdate = true; };
  // Height on a shared edge: the coarsest square touching the point decides, so both sides meet.
  function edgeZ(t, x, y){
    if (x<=0||y<=0||x>=M.extent[0]||y>=M.extent[1]) return baseEdge(x, y);
    let low = t; const cs = new Set([Math.floor((x-1e-6)/size), Math.floor((x+1e-6)/size)]), rs = new Set([Math.floor((y-1e-6)/size), Math.floor((y+1e-6)/size)]);
    for (const c of cs) for (const r of rs){ const n = at(c, r); if (!n) continue; const o = tiles.get(n.id); if (!o) return baseEdge(x, y); if (o.level<low.level || (o.level===low.level && o.r.id<low.r.id)) low = o; }
    return sampleTile(low, x, y);
  }
  function fill(t){ // heights into the mesh: ground, then shared edges, then the skirt that hides hairline gaps
    const {r, cell} = t, nx = t.nx-2, ny = t.ny-2, pos = t.mesh.geometry.attributes.position, drop = t.level===2?3:6; let s = nx*ny;
    const y = (i,j) => { const wx=r.x+j*cell, wy=r.y+r.h-i*cell, edge=i===0||j===0||i===ny-1||j===nx-1;
      return grade(wx, wy, edge ? edgeZ(t, wx, wy) : t.z0+t.q*t.H[(i+1)*t.nx+j+1]); };
    for (let i=0;i<ny;i++) for (let j=0;j<nx;j++) pos.setY(i*nx+j, y(i,j));
    for (const k of t.rim) pos.setY(s++, pos.getY(k)-drop);
    pos.needsUpdate = true;
  }
  function edges(t){ // only the rim changes when a neighbour comes or goes
    const {r, cell} = t, nx=t.nx-2, pos=t.mesh.geometry.attributes.position, drop=t.level===2?3:6; let s=nx*(t.ny-2);
    for (const k of t.rim){ const i=(k/nx)|0, j=k%nx, wx=r.x+j*cell, wy=r.y+r.h-i*cell, z=grade(wx, wy, edgeZ(t, wx, wy)); pos.setY(k, z); pos.setY(s++, z-drop); }
    pos.needsUpdate = true;
  }
  function build(r, level, H){
    const cell = M.levels[level], nx = r.w/cell+1, ny = r.h/cell+1, t = {r, level, cell, H, nx:nx+2, ny:ny+2, z0:r.z[level], q:M.quantum, rim:[]};
    for (let j=0;j<nx;j++) t.rim.push(j); for (let i=1;i<ny;i++) t.rim.push(i*nx+nx-1); for (let j=nx-2;j>=0;j--) t.rim.push((ny-1)*nx+j); for (let i=ny-2;i>=0;i--) t.rim.push(i*nx);
    const n = nx*ny+t.rim.length, pos = new Float32Array(n*3), nor = new Float32Array(n*3), uv = new Float32Array(n*2), idx = new Uint16Array(((nx-1)*(ny-1)+t.rim.length-1)*6);
    const put = (k, i, j) => { const x=r.x+j*cell, y=r.y+r.h-i*cell, [sx,sz]=toScene(x,y), c=(i+1)*t.nx+j+1, dx=(H[c+1]-H[c-1])*t.q/(2*cell), dy=(H[c-t.nx]-H[c+t.nx])*t.q/(2*cell), l=1/Math.hypot(dx,1,dy);
      pos[k*3]=sx; pos[k*3+1]=t.z0+t.q*H[c]; pos[k*3+2]=sz; nor[k*3]=-dx*l; nor[k*3+1]=l; nor[k*3+2]=dy*l; uv[k*2]=x/width; uv[k*2+1]=y/height; };
    for (let i=0;i<ny;i++) for (let j=0;j<nx;j++) put(i*nx+j, i, j);
    t.rim.forEach((k, s) => { const i=(k/nx)|0, j=k%nx, q=(nx*ny+s)*3; put(nx*ny+s, i, j); pos[q] += FLARE*((j===nx-1)-(j===0)); pos[q+2] += FLARE*((i===ny-1)-(i===0)); }); // leaning out a little, the skirt also covers a hairline seen from straight above
    let o=0; for (let i=0;i<ny-1;i++) for (let j=0;j<nx-1;j++){ const a=i*nx+j,b=a+1,c=a+nx,d=c+1; idx[o++]=a;idx[o++]=c;idx[o++]=b;idx[o++]=b;idx[o++]=c;idx[o++]=d; }
    for (let s=0;s<t.rim.length-1;s++){ const a=t.rim[s],b=t.rim[s+1],c=nx*ny+s,d=c+1; idx[o++]=a;idx[o++]=b;idx[o++]=c;idx[o++]=b;idx[o++]=d;idx[o++]=c; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos,3)); g.setAttribute('normal', new THREE.BufferAttribute(nor,3)); g.setAttribute('uv', new THREE.BufferAttribute(uv,2)); g.setIndex(new THREE.BufferAttribute(idx,1)); g.computeBoundingSphere();
    t.mesh = new THREE.Mesh(g, detail); t.mesh.renderOrder = LAST.ground; t.mesh.userData.region = r.id; t.mesh.receiveShadow = true; return t;
  }
  const around = r => { const out=[]; for (let c=-1;c<2;c++) for (let q=-1;q<2;q++) if (c||q){ const n=at(r.c+c, r.r+q), t=n&&tiles.get(n.id); if (t) out.push(t); } return out; };
  let dirty = [], flushAt = 0;
  function swap(r, t){ const old = tiles.get(r.id); if (old){ root.remove(old.mesh); old.mesh.geometry.dispose(); tiles.delete(r.id); }
    if (t){ tiles.set(r.id, t); fill(t); root.add(t.mesh); } setMask(r, !!t); around(r).forEach(edges); dirty.push(r); }
  async function load(id, level){
    const r = byId.get(id), key = id+'/'+level, abort = new AbortController(); busy.set(id, {level, abort});
    try { const res = await fetchFn(baseURL+M.path.replace('{level}', level).replace('{id}', id), {signal:abort.signal}); if (!res.ok) throw Error(res.status);
      const H = await decode(await res.arrayBuffer()); 
      if (abort.signal.aborted || !enabled || want.get(id)!==level) return;
      const cell=M.levels[level], expected=(r.w/cell+3)*(r.h/cell+3);
      if (!(H instanceof Uint16Array) || H.length!==expected) throw Error('invalid terrain tile '+key);
      fetched++; swap(r, build(r, level, H)); failed.delete(key);
    } catch (e) { if (!abort.signal.aborted) failed.set(key, performance.now()); }
    finally { busy.delete(id); pump(); }
  }
  function pump(now=performance.now()){ if (!enabled) return; // the next square starts as soon as one lands, whatever the frame rate
    for (const [id, level] of want){ if (busy.size>=budget.parallel) break; if (busy.has(id) || tiles.get(id)?.level===level) continue; const f = failed.get(id+'/'+level); if (f && now-f<15000) continue; void load(id, level); } }
  return {
    root,
    at(x, y){ const r = x>=0&&y>=0&&x<M.extent[0]&&y<M.extent[1] ? at(Math.floor(x/size), Math.floor(y/size)) : null, t = r&&tiles.get(r.id); return t?sampleTile(t, x, y):null; },
    /** The same square as its triangles draw it, cut to the pads and joined at its edges: what feet stand on. */
    drawn(x, y){ const r = x>=0&&y>=0&&x<M.extent[0]&&y<M.extent[1] ? at(Math.floor(x/size), Math.floor(y/size)) : null, t = r&&tiles.get(r.id); if (!t) return null;
      const nx=t.nx-2, p=t.mesh.geometry.attributes.position, i=Math.min((r.y+r.h-y)/t.cell, t.ny-3.001), j=Math.min((x-r.x)/t.cell, nx-1.001), k=(i|0)*nx+(j|0), a=i%1, b=j%1, B=p.getY(k+1), C=p.getY(k+nx);
      if (a+b<=1){ const A=p.getY(k); return A+(B-A)*b+(C-A)*a; } const D=p.getY(k+nx+1); return D+(C-D)*(1-b)+(B-D)*(1-a); },
    /** Every square under this rectangle (map metres) has arrived. */
    covers(x0, y0, x1, y1){ if (x0<0||y0<0||x1>M.extent[0]||y1>M.extent[1]) return false; for (let r=Math.floor(y0/size); r<=Math.floor((y1-1e-6)/size); r++) for (let c=Math.floor(x0/size); c<=Math.floor((x1-1e-6)/size); c++){ const q=at(c, r); if (!q || !tiles.has(q.id)) return false; } return true; },
    update(eye, now=performance.now()){
      if (dirty.length && now>flushAt){ const d=dirty; dirty=[]; flushAt=now+300; onChange(d); }
      if (!enabled || now-last<200) return; last = now;
      want = planRegions(M.regions, eye, budget, new Map([...tiles].map(([k,t])=>[k,t.level])));
      for (const [id, b] of busy) if (want.get(id)!==b.level) b.abort.abort();
      for (const id of [...tiles.keys()]) if (!want.has(id)) swap(byId.get(id), null);
      pump(now);
    },
    setMap(t){ detail.map = t; },
    refresh(){ for (const t of tiles.values()) fill(t); },     // after a scenario change: other pads are showing
    stop(){ enabled=false; want=new Map(); for (const b of busy.values()) b.abort.abort(); for (const id of [...tiles.keys()]) swap(byId.get(id), null); },
    get stats(){ let fine=0; for (const t of tiles.values()) fine += t.level===2; return {held:tiles.size, fine, mid:tiles.size-fine, wanted:want.size, loading:busy.size, fetched, failed:failed.size, settled:!busy.size && [...want].every(([k,l])=>tiles.get(k)?.level===l)}; },
  };
}
