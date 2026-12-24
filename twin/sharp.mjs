// When the map stands still, one picture as sharp as the screen can show. While it moves the page draws what the device can keep up with;
// half a second after it stops, the same view is drawn again in tiles at the screen's own resolution (or finer, then scaled down, where
// the device is quick) onto a second canvas over the first. The first movement takes it away. The page never waits: a tile that takes
// longer than `slice` makes the next ones smaller, and between tiles the page is free. While it shows, nothing else has to be drawn.
export const WIDEST = 7680;
/** The size to draw: the whole screen, no wider than `widest` or what the graphics chip can hold, and no more pixels than `most`. */
export function sharpSize(cssW, cssH, ratio, {widest=WIDEST, chip=16384, most=34e6}={}){ const k=Math.min(ratio, widest/cssW, chip/cssW, chip/cssH, Math.sqrt(most/(cssW*cssH))); return [Math.max(1,Math.round(cssW*k)), Math.max(1,Math.round(cssH*k))]; }
/** The next tile's width and height after one that took `ms`; both even, so halves of a finer picture fall on whole pixels. */
export function nextTile([w,h], ms, slice, [maxW,maxH]){ const k=ms>slice?Math.max(.3,Math.sqrt(slice/ms)*.9):ms<slice*.35?1.5:1, even=(v,m)=>Math.max(128,Math.min(m,Math.round(v*k/2)*2)); return [even(w,maxW&~1), even(h,maxH&~1)]; }

/** Smaller tiles only help while pixels are what takes the time. A small tile that is still far too slow says the device has enough to do without this. */
export function hopeless([w,h], [W,H], ms, slice){ return w*h<=W*H/8 && ms>slice*2.5; }

/** Has the camera moved by more than a small part of a pixel? The controls glide out over seconds, long after anything can be seen of it. */
export function stirred(a, b){ const far=2e-5*Math.max(20,Math.abs(b[13])); for (let i=0;i<16;i++) if (Math.abs(a[i]-b[i])>(i>11?far:2e-5)) return true; return false; }

/** On a device that needs long for every picture, a view at rest keeps the picture it has, so the buttons and lists answer at once. Something that moved or arrived, or a
 *  new screen size, starts the wait again: names and near copies settle within `wait`, and one picture drawn after that is the one that stays. */
export function createRest({camera, host, wait=700}){ const seen=new Float64Array(16); let stamp=null, fov=0, size='', since=0, last=-1;
  return { /** Call once a frame before drawing. True: the picture on the screen is still right. */
    keeps(now, may, mark){ camera.updateMatrixWorld(); const s=host.width+'x'+host.height;
      if (!may||mark!==stamp||fov!==camera.fov||size!==s||stirred(seen,camera.matrixWorld.elements)){ seen.set(camera.matrixWorld.elements); stamp=mark; fov=camera.fov; size=s; since=now; return false; }
      return last>since+wait; },
    drawn(now){ last=now; } }; }

export function createSharp({renderer, scene, camera, before=()=>{}, after=()=>{}, slice=100, wait=500, most, fineBelow=22, force=false}){
  const gl=renderer.getContext(), host=renderer.domElement, over=document.createElement('canvas'), px=new Uint8Array(4), seen=new Float64Array(16); let x2=null, state='off', since=0, stamp='', fov=0, size='', job=null, tile=[1e5,1e5], fine=false, last=0, cost=null, tooSlow=false;
  over.id='gl-sharp'; over.setAttribute('aria-hidden','true'); Object.assign(over.style,{position:'absolute',inset:'0',width:'100%',height:'100%',pointerEvents:'none',display:'none'}); host.after(over);
  const stop=()=>{ if (state!=='off'){ over.style.display='none'; state='off'; job=null; } };
  function begin(now){ const W=host.clientWidth||innerWidth, H=host.clientHeight||innerHeight, [w,h]=sharpSize(W,H,devicePixelRatio,{chip:renderer.capabilities.maxTextureSize,most}), k=fine?2:1;
    if (state==='off'){ if (over.width!==w||over.height!==h){ over.width=w; over.height=h; x2=over.getContext('2d',{alpha:false}); if (!x2) return false; } x2.imageSmoothingQuality='high'; x2.drawImage(host,0,0,w,h); over.style.display='block'; }   // what was on screen until now, then the tiles over it
    job={w:over.width*k, h:over.height*k, k, x:0, y:0, row:0, t0:now, tiles:0, worst:0, whole:[]}; state='drawing'; return true; }
  function one(){ const pr=renderer.getPixelRatio(), j=job, tw=Math.min(tile[0],host.width&~1,j.w-j.x), th=j.x?Math.min(j.row,j.h-j.y):Math.min(tile[1],host.height&~1,j.h-j.y); j.row=th; const t0=performance.now();
    camera.setViewOffset(j.w,j.h,j.x,j.y,tw,th); renderer.setViewport(0,0,tw/pr,th/pr); renderer.setScissor(0,0,tw/pr,th/pr); renderer.setScissorTest(true);
    try{ renderer.render(scene,camera); gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px); x2.drawImage(host,0,host.height-th,tw,th,j.x/j.k,j.y/j.k,tw/j.k,th/j.k); }
    finally{ camera.clearViewOffset(); camera.updateProjectionMatrix(); renderer.setScissorTest(false); renderer.setViewport(0,0,host.width/pr,host.height/pr); renderer.setScissor(0,0,host.width/pr,host.height/pr); }
    const ms=last=performance.now()-t0; j.tiles++; if (tw>=(host.width&~1)&&th>=(host.height&~1)) j.whole.push(ms); j.worst=Math.max(j.worst,ms); if (!force&&hopeless([tw,th],[host.width,host.height],ms,slice)) tooSlow=true; j.x+=tw; if (j.x>=j.w){ j.x=0; j.y+=th; } tile=nextTile([Math.min(tile[0],host.width),Math.min(tile[1],host.height)],ms,slice,[host.width,host.height]); return j.y<j.h; }
  return {
    /** Call right after an ordinary picture was drawn: starts the sharp one when the view has rested long enough. */
    rendered(now){ if (!tooSlow && state==='off' && now-since>=wait && !begin(now)) since=Infinity; },
    /** Call once a frame, before drawing. `may`: the view could be left alone (map view, nothing flying or being dragged). `mark`: changes whenever something in the scene did. True: this frame needs no drawing. */
    tick(now, may, mark){ const s=host.clientWidth+'x'+host.clientHeight+'@'+devicePixelRatio, moved=stirred(seen,camera.matrixWorld.elements)||fov!==camera.fov||s!==size; if (moved){ seen.set(camera.matrixWorld.elements); fov=camera.fov; size=s; }
      if (moved||!may||tooSlow||document.hidden){ stop(); since=now; stamp=mark; return false; }
      if (state==='off'){ if (mark!==stamp){ stamp=mark; since=Math.max(since,now-wait*.5); } return false; }   // things still arriving: a moment longer
      if (mark!==stamp && now-job.t0>400){ stamp=mark; begin(now); }   // something arrived: drawn again over the picture, which stays
      if (state==='drawing'){ before(job.h); const t0=performance.now(); let more=true; try{ do more=one(); while (more&&performance.now()-t0+last<slice*.6); }catch(e){ console.warn('sharp picture:',e.message); stop(); since=Infinity; after(); return false; }
        after(); if (tooSlow){ stop(); return false; } if (!more){ state='shown'; job.took=now-job.t0; if (fine&&job.whole.length>2) cost=[...job.whole].sort((a,b)=>a-b)[job.whole.length>>1]; const quick=job.worst<fineBelow; if (quick&&!fine){ fine=true; begin(now); } else if (!quick&&job.worst>slice) fine=false; } }
      return true; },
    /** Milliseconds for one ordinary picture, measured while nothing moved; null until a quick device has shown it. */
    get cost(){ return cost; },
    stop, get stats(){ return {state, tooSlow, width:over.width, height:over.height, finer:job?.k||0, tiles:job?.tiles||0, worst:Math.round(job?.worst||0)}; }, canvas:over };
}
