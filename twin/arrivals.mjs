// New versions of buildings arrive here without anything around them having to change.
// 1. A concept drawing steps aside by itself when a finished model for its site stands on the land, also when that model came under another name.
// 2. A picture inside a model is read at the size this device can show. The file keeps its full size, up to 8K or more; a phone never holds that.

/** Does one of the placed models take this concept's place? By its site, its number (L63-SG-05), or because it stands on the same spot. */
export function takenBy(site, placed){ const no=String(site.asset_id||'').toLowerCase(), near=Math.min(site.w||0,site.d||0)/2;
  return placed.find(b=>{ const row=b.model?.row||{}, model=String(row.model||'').toLowerCase();
    return b.id===site.id || (site.model_site && b.id===site.model_site) || (no && (model===no || model.startsWith(no+'-') || String(row.asset_id||'').toLowerCase()===no)) || Math.hypot(b.x-site.x,b.y-site.y)<near; }) || null; }

/** Longest side of a picture in a model, in pixels. `far`: the light copy, only ever seen small. */
export function pictureLimit({phone=false, weak=false, chip=16384, memory=8, far=false, ask=0}={}){ const most=ask||(phone?1024:weak?2048:memory>=8?4096:2048); return Math.min(chip, far&&!ask?Math.max(512,most/4):most); }

/** Width and height from the first bytes of a PNG, JPEG or WebP file; null for anything else. */
export function pictureSize(b){ const v=new DataView(b.buffer,b.byteOffset,b.byteLength), is=(at,s)=>[...s].every((c,i)=>b[at+i]===c.charCodeAt(0));
  if (b.length>24 && b[0]===0x89 && is(1,'PNG')) return [v.getUint32(16),v.getUint32(20)];
  if (b.length>30 && is(0,'RIFF') && is(8,'WEBP')){ if (is(12,'VP8X')) return [1+(v.getUint32(24,true)&0xffffff), 1+(v.getUint32(26,true)>>>8)]; if (is(12,'VP8L')){ const n=v.getUint32(21,true); return [1+(n&0x3fff),1+(n>>>14&0x3fff)]; } return [v.getUint16(26,true)&0x3fff,v.getUint16(28,true)&0x3fff]; }
  if (b[0]===0xff && b[1]===0xd8) for (let i=2;i+9<b.length;){ if (b[i]!==0xff){ i++; continue; } const m=b[i+1]; if (m===0xff){ i++; continue; } if (m>=0xc0&&m<=0xcf&&m!==0xc4&&m!==0xc8&&m!==0xcc) return [v.getUint16(i+7),v.getUint16(i+5)]; i+=2+(m>=0xd0&&m<=0xd9?0:v.getUint16(i+2)); }
  return null; }
/** The size to read it at: whole when it fits, else halved until it does, so its sides stay whole numbers of texels. */
export function fitPicture([w,h], limit){ while (Math.max(w,h)>limit){ w=Math.max(1,Math.round(w/2)); h=Math.max(1,Math.round(h/2)); } return [w,h]; }

/** For GLTFLoader.register(): reads every picture no larger than `limit()`. Where the browser cannot do that, the picture is read as before. */
export const picturesFor=(limit, {grab=(...a)=>fetch(...a), bitmap=(...a)=>createImageBitmap(...a)}={})=>parser=>{ const old=parser.textureLoader; if (old?.isImageBitmapLoader) parser.textureLoader={isImageBitmapLoader:true,
  load(url,done,_,failed){ grab(url).then(r=>{ if (r.ok===false) throw Error('HTTP '+r.status); return r.blob(); }).then(async blob=>{ const size=pictureSize(new Uint8Array(await blob.slice(0,262144).arrayBuffer())), plain={premultiplyAlpha:'none',colorSpaceConversion:'none'};
      if (size && Math.max(...size)>limit()){ const [w,h]=fitPicture(size,limit()); return bitmap(blob,{...plain,resizeWidth:w,resizeHeight:h,resizeQuality:'high'}); } return bitmap(blob,plain); }).then(done).catch(()=>old.load(url,done,_,failed)); }}; return {name:'bm_picture_size'}; };
