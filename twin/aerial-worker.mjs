// Fetches and assembles the aerial photograph away from the drawing thread, so the view never stutters while it loads.
const image = async url => { const r=await fetch(url,{signal:AbortSignal.timeout(45000),mode:'cors'}); if (!r.ok || !/^image\//.test(r.headers.get('content-type')||'')) throw Error('photo '+r.status); return createImageBitmap(await r.blob()); };
async function mosaic({tiles, W, H, lanes, small}){
  const c=new OffscreenCanvas(W,H), x=c.getContext('2d'); let next=0, got=0;
  await Promise.all(Array.from({length:lanes}, async()=>{ while (next<tiles.length){ const t=tiles[next++]; for (let k=0;k<3;k++) try { const im=await image(t.url), a=Math.round(t.u0*W), b=Math.round(t.v0*H); x.drawImage(im,a,b,Math.round(t.u1*W)-a,Math.round(t.v1*H)-b); im.close(); got++; break; } catch(e){} } }));
  if (got<tiles.length*.97) throw Error('photo incomplete');
  const out={picture:await createImageBitmap(c,{imageOrientation:'flipY'})}, move=[out.picture];
  if (small){ const h=Math.round(small*H/W), s=new OffscreenCanvas(small,h), y=s.getContext('2d',{willReadFrequently:true}); y.drawImage(c,0,0,small,h); const d=y.getImageData(0,0,small,h).data; Object.assign(out,{pixels:d, w:small, h}); move.push(d.buffer); }
  return [out,move];
}
async function square({url, px}){ const im=await image(url), c=new OffscreenCanvas(px,px), x=c.getContext('2d',{willReadFrequently:true}); x.setTransform(1,0,0,-1,0,px); x.drawImage(im,0,0,px,px); im.close(); const d=x.getImageData(0,0,px,px).data; return [{pixels:d},[d.buffer]]; }
onmessage = async ({data:{id,job}}) => { try { const [out,move]=await (job.tiles?mosaic(job):square(job)); postMessage({id,out},move); } catch(e){ postMessage({id,error:String(e.message||e)}); } };
