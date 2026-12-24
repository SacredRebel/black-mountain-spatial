// Which buildings get their detailed copy: by how big they are on the screen, not by a fixed distance. A large estate seen
// from the air gets it early, a shed only when someone stands before it. The biggest go first until the triangles run out.

/** How many pixels tall a ball of `size` metres is at `dist` metres, on a screen `height` pixels tall with this vertical field of view (degrees). */
export function pixels(size, dist, height, fov){ return size/Math.max(dist-size/2,1)*height/(2*Math.tan(fov*Math.PI/360)); }

/** `list`: [{size, dist, tris, near}] (near: shows its detailed copy now). Returns the Set of indices to show in detail.
 * A copy already shown stays until it is a fifth smaller than the limit, so nothing flickers at the edge. */
export function pickNear(list, {height, fov, limit=150, budget=1e6, reach=30}){
  const want=[]; list.forEach((b,i)=>{ const px=pixels(b.size,b.dist,height,fov), at=b.dist<reach+b.size/2; if (at || px>limit*(b.near?.8:1)) want.push([at?1e6+px:px,i]); });
  want.sort((a,b)=>b[0]-a[0]); const out=new Set(); let left=budget;
  for (const [px,i] of want){ const t=list[i].tris||0; if (px<1e6 && t>left) continue; left-=t; out.add(i); }   // what stands right before the eye is always detailed
  return out;
}

/** Drawn after everything that stands before it, in this order: the ground, the far hills, the sky. Their colours take the longest to work out for each
 *  pixel, and behind trees and buildings nobody sees them; drawn last, the graphics card skips every covered pixel by itself. */
export const LAST={ground:900, hills:950, sky:1000};
