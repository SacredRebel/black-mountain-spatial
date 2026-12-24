// The far copies of all placed buildings, and what they stand on, in a few meshes instead of two or three each. Each building keeps its
// own stretch of the index, which is emptied while its detailed copy stands there. The single pieces stay in the scene for the pointer
// to hit, on a layer that no camera draws.
export const HIT_LAYER = 3;
const same=m=>[m.type, m.color?.getHexString(), m.roughness, m.metalness, m.opacity, m.transparent, m.side, m.vertexColors, m.map?.uuid, m.emissive?.getHexString(), m.alphaTest, m.depthWrite].join('|');
/** `pieces`: [{mesh, owner}] with up-to-date world matrices, owners numbered from 0. Meshes that look alike and stand in the same square of `cell` metres become one. */
export function batchFar({THREE, pieces, cell=1250}){
  const groups=new Map(); for (const p of pieces){ const m=p.mesh, e=m.matrixWorld.elements, k=[same(m.material), Math.round(e[12]/cell), Math.round(e[14]/cell), !!m.geometry.attributes.uv&&!!m.material.map, m.castShadow].join('/'); (groups.get(k)||groups.set(k,[]).get(k)).push(p); }
  const root=new THREE.Group(), stretches=new Map(), v=new THREE.Vector3(), N=new THREE.Matrix3(); root.name='far buildings';
  for (const list of groups.values()){ const first=list[0].mesh, textured=!!first.material.map&&!!first.geometry.attributes.uv, coloured=!!first.material.vertexColors; let nv=0, ni=0; for (const {mesh:{geometry:g}} of list){ nv+=g.attributes.position.count; ni+=g.index?.count??g.attributes.position.count; }
    const pos=new Float32Array(nv*3), nor=new Int8Array(nv*4), col=coloured?new Uint16Array(nv*4):null, uv=textured?new Float32Array(nv*2):null, idx=new Uint32Array(ni); let o=0, i=0; const parts=[];
    for (const {mesh:m,owner} of list){ const g=m.geometry, P=g.attributes.position, A=g.attributes.normal, C=g.attributes.color, U=g.attributes.uv, flip=m.matrixWorld.determinant()<0; N.getNormalMatrix(m.matrixWorld);
      for (let k=0;k<P.count;k++){ const at=o+k; v.fromBufferAttribute(P,k).applyMatrix4(m.matrixWorld); pos[at*3]=v.x; pos[at*3+1]=v.y; pos[at*3+2]=v.z;
        if (A){ v.fromBufferAttribute(A,k).applyMatrix3(N).normalize(); nor[at*4]=v.x*127; nor[at*4+1]=v.y*127; nor[at*4+2]=v.z*127; }
        if (col){ const q=x=>Math.max(0,Math.min(65535,Math.round(x*65535))); col[at*4]=C?q(C.getX(k)):65535; col[at*4+1]=C?q(C.getY(k)):65535; col[at*4+2]=C?q(C.getZ(k)):65535; col[at*4+3]=C&&C.itemSize>3?q(C.getW(k)):65535; }
        if (uv){ uv[at*2]=U.getX(k); uv[at*2+1]=U.getY(k); } }
      const n=g.index?.count??P.count; for (let k=0;k<n;k++){ const j=flip?k-k%3+[0,2,1][k%3]:k; idx[i+k]=o+(g.index?g.index.getX(j):j); } parts.push([owner,i,n]); o+=P.count; i+=n; }
    const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.BufferAttribute(nor,4,true)); if (col) g.setAttribute('color',new THREE.BufferAttribute(col,4,true)); if (uv) g.setAttribute('uv',new THREE.BufferAttribute(uv,2)); g.setIndex(new THREE.BufferAttribute(idx,1)); g.computeBoundingBox(); g.computeBoundingSphere();
    const mesh=new THREE.Mesh(g,first.material), whole=idx.slice(); mesh.castShadow=first.castShadow; mesh.receiveShadow=first.receiveShadow; mesh.raycast=()=>{}; mesh.name='far buildings'; root.add(mesh);
    for (const [owner,a,n] of parts) (stretches.get(owner)||stretches.set(owner,[]).get(owner)).push({index:g.index,whole,a,n,mesh}); }
  for (const p of pieces) p.mesh.layers.set(HIT_LAYER);
  const shown=new Map(), full=new Map([...groups.values()].map((l,i)=>[root.children[i],l.length]));
  return {root, meshes:root.children.length,
    /** Show or empty one building's stretch. True when something changed. */
    show(owner, on){ if ((shown.get(owner)??true)===on) return false; shown.set(owner,on); for (const s of stretches.get(owner)||[]){ if (on) s.index.array.set(s.whole.subarray(s.a,s.a+s.n),s.a); else s.index.array.fill(s.whole[s.a],s.a,s.a+s.n); s.index.addUpdateRange(s.a,s.n); s.index.needsUpdate=true; full.set(s.mesh,full.get(s.mesh)+(on?1:-1)); s.mesh.visible=full.get(s.mesh)>0; } return true; },
    dispose(){ for (const m of root.children) m.geometry.dispose(); for (const p of pieces) p.mesh.layers.set(0); root.removeFromParent(); }};
}
