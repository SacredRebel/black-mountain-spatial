// Getting the walk ready while the map is still being looked at, a little at a time. A graphics driver finishes a shader on its first
// draw, so everything a walk needs is drawn once beforehand, into a picture nobody sees. That used to be one
// hidden frame with all of it, a freeze of seconds on a weak PC. Here it is many small ones, each about as long as `slice` allows.
const LAYER = 9;   // only what is being prepared stands on it, so everything else is skipped while the lights stay

/** What decides whether two things share a finished shader and a set of buffers' formats. */
export function kindOf(o){ const m=[].concat(o.material).map(x=>x?.uuid).join(), g=o.geometry;
  return [m, o.type, !!o.instanceColor, !!o.isSkinnedMesh, !!o.isInstancedMesh, o.receiveShadow, o.castShadow, o.customDepthMaterial?.uuid, g?Object.keys(g.attributes).join():'', g?.index?1:0].join('|'); }
/** One of each kind first (their shaders are what takes long), then, of the `own` things a walk shows at once, the rest (for their buffers). */
export function queueOf(things, own=()=>false){ const seen=new Set(), first=[], rest=[]; for (const o of things){ const k=kindOf(o); if (!seen.has(k)){ seen.add(k); first.push(o); } else if (own(o)) rest.push(o); } return {first,rest}; }
/** How many to take next, from how long the last ones took. */
export const nextCount=(n,ms,slice)=>Math.max(1,Math.min(24,ms>slice*1.5?Math.floor(n*slice/ms):ms<slice*.5?n*2:n));
/** Where even the smallest step takes longer than `slice`, one thing at a time would never come to an end: the step itself is what costs, so more goes into each. */
export const roomFor=(slice,least)=>Math.max(slice,Math.min(250,least*3));

/** A tiny picture with the same edges and colours as the screen, so what is finished for it is finished for the screen as well. The screen keeps the picture it has. */
export function hiddenPicture(THREE, renderer){ const t=new THREE.WebGLRenderTarget(4,4,{samples:renderer.getContext().getContextAttributes()?.antialias?4:0}); t.isXRRenderTarget=true; t.texture.colorSpace=renderer.outputColorSpace; return t; }

/** Resolves once the graphics card has finished everything it was given, without making the page wait for it meanwhile. A new shader's first use
 *  waits for all of that; on a slow device a picture of the whole map may still be in the queue, and the page would stand still for as long. */
export function drained(gl, {patience=20000, now=()=>performance.now()}={}){ return new Promise(done=>{ if (!gl?.fenceSync) return done(); const sync=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0), t0=now(); if (!sync) return done(); gl.flush();
  (function look(){ if (gl.getSyncParameter(sync,gl.SYNC_STATUS)===gl.SIGNALED||gl.isContextLost?.()||now()-t0>patience){ gl.deleteSync(sync); done(); } else setTimeout(look,6); })(); }); }

/** `things`: meshes, sprites and points, wherever they hang and whether shown or not. `go()` false stops it (someone started to walk). Resolves to true when all of it ran. */
export async function warmUp({renderer, scene, camera, things, own, go, ahead=false, slice=60, patience=20000, target=null, before=()=>{}, after=()=>{}, now=()=>performance.now(), rest=()=>new Promise(r=>requestAnimationFrame(()=>setTimeout(r,0)))}){
  // The real shadow pictures stay as they are: while something is prepared, its shadow goes into a tiny picture of the same kind. Otherwise
  // the map would have to draw all its shadows again after every one of these small steps.
  const small=[]; scene.traverse(o=>{ if (!o.isLight) return; o.layers.enable(LAYER); if (o.castShadow&&o.shadow?.map){ const map=o.shadow.map.clone(); map.setSize(8,8); small.push({shadow:o.shadow,map}); } });
  try{ return await steps(); }finally{ for (const s of small) s.map.dispose(); target?.dispose(); }
  async function steps(){
  const {first,rest:others}=queueOf(things,own), queue=[...first,...others], idle=()=>drained(renderer.getContext?.(),{patience,now}); let n=1, i=0, least=Infinity;
  if (ahead){ n=now(); for (const o of first){ renderer.compileAsync(o,camera,scene).catch(()=>{}); if (now()-n>12){ renderer.getContext?.()?.flush?.(); await rest(); n=now(); } } n=3; }   // someone is waiting: all shaders are ordered together, the driver works on them side by side
  await idle();
  while (i<queue.length){ if (!go()) return false; const some=queue.slice(i,i+n); i+=some.length;
    // compiled off to the side first, where the driver can, however long that takes; the draw below then only has to pick the result up.
    // Drawing sooner would make the page wait for the driver, which is the freeze this is here to avoid.
    if (i<=first.length+n) { const made=some.map(o=>renderer.compileAsync(o,camera,scene).catch(()=>{})); renderer.getContext?.()?.flush?.(); await Promise.race([Promise.all(made), new Promise(r=>setTimeout(r,patience))]); if (!go()) return false; }
    const undo=[], t0=now();
    for (const o of some){ const mask=o.layers.mask, culled=o.frustumCulled, count=o.count, visible=o.visible; o.layers.set(LAYER); o.frustumCulled=false; o.visible=true; if (o.isInstancedMesh&&!count) o.count=1;
      undo.push(()=>{ o.layers.mask=mask; o.frustumCulled=culled; o.visible=visible; if (o.isInstancedMesh) o.count=count; });
      for (let p=o.parent;p;p=p.parent) if (!p.visible){ const q=p; q.visible=true; undo.push(()=>{ q.visible=false; }); } }
    const mask=camera.layers.mask; camera.layers.set(LAYER); before();
    if (target) renderer.setRenderTarget(target); else { renderer.setScissorTest(true); renderer.setScissor(0,0,1,1); }
    const due=renderer.shadowMap.needsUpdate, real=small.map(s=>{ const m=s.shadow.map; s.shadow.map=s.map; return m; });
    try{ renderer.shadowMap.needsUpdate=true; renderer.render(scene,camera); }catch(e){ console.warn('preparing the walk:',e.message); }
    small.forEach((s,k)=>{ s.shadow.map=real[k]; }); renderer.shadowMap.needsUpdate=due||!small.length;
    if (target) renderer.setRenderTarget(null); else { renderer.setScissorTest(false); renderer.setScissor(0,0,renderer.domElement.clientWidth||innerWidth,renderer.domElement.clientHeight||innerHeight); }   // three keeps the pixel's scissor after a shadow pass, so the rectangle goes back to the whole screen
    camera.layers.mask=mask; for (const f of undo.reverse()) f(); after(); await idle(); const ms=now()-t0; least=Math.min(least,ms); n=nextCount(some.length,ms,roomFor(slice,least)); await rest(); }
  return true; }
}
