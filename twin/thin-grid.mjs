// A square height grid drawn with as few triangles as the eye allows. Right-angled triangles are split in half until the ground
// they leave out is smaller than `allowed` metres at that spot, and never leave a gap, whatever the neighbour does.

/** `z(i,j)` height of row i, column j of an n × n grid; `allowed(i,j)` the largest miss in metres there (0 keeps every point).
 * Returns a flat list of grid points, three to a triangle, as i*n+j. Rows run south, columns east; triangles face up. */
export function thinGrid(n, z, allowed){
  let size=1; while (size<n-1) size*=2; const m=size+1, H=new Float32Array(m*m), miss=new Float32Array(m*m);
  for (let i=0;i<m;i++) for (let j=0;j<m;j++) H[i*m+j]=i<n&&j<n?z(i,j):0;
  const over=(i,j,e)=>{ if (i>n-1||j>n-1) return 0; if (i===n-1||j===n-1) return 1e9; const a=allowed(i,j); return a<=0?1e9:e/a; };   // the rim of the grid is kept whole, so nothing hangs over it
  // from the smallest triangles up, each middle point learns how much would be missed without it or anything finer
  const N=size*size*2-2, parents=N-size*size;
  for (let k=N-1;k>=0;k--){ let id=k+2, ax=0, ay=0, bx=0, by=0, cx=0, cy=0; if (id&1) bx=by=cx=size; else ax=ay=cy=size;
    while ((id>>=1)>1){ const mx=(ax+bx)>>1, my=(ay+by)>>1; if (id&1){ bx=ax; by=ay; ax=cx; ay=cy; } else { ax=bx; ay=by; bx=cx; by=cy; } cx=mx; cy=my; }
    const mx=(ax+bx)>>1, my=(ay+by)>>1, at=my*m+mx, e=over(my,mx,Math.abs((H[ay*m+ax]+H[by*m+bx])/2-H[at])); let w=Math.max(miss[at],e);
    if (k<parents){ w=Math.max(w, miss[((ay+cy)>>1)*m+((ax+cx)>>1)], miss[((by+cy)>>1)*m+((bx+cx)>>1)]); }
    miss[at]=w; }
  const out=[]; const put=(ax,ay,bx,by,cx,cy)=>{ const mx=(ax+bx)>>1, my=(ay+by)>>1;
    if (Math.abs(ax-cx)+Math.abs(ay-cy)>1 && miss[my*m+mx]>1){ put(cx,cy,ax,ay,mx,my); put(bx,by,cx,cy,mx,my); return; }
    if (Math.max(ax,bx,cx,ay,by,cy)<n) out.push(ay*n+ax, by*n+bx, cy*n+cx); };
  put(0,0,size,size,size,0); put(size,size,0,0,0,size); return out;
}
/** Triangles sorted into squares of `cells` grid cells, so that what stands behind the camera can be left out. Returns Map(square -> indices). */
export function inSquares(tris, n, cells){ const out=new Map(); for (let t=0;t<tris.length;t+=3){ let i=0, j=0; for (let k=0;k<3;k++){ i+=(tris[t+k]/n|0); j+=tris[t+k]%n; } const key=(i/3/cells|0)*1000+(j/3/cells|0); (out.get(key)||out.set(key,[]).get(key)).push(tris[t],tris[t+1],tris[t+2]); } return out; }
