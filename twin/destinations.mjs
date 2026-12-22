// Finding places: inside this land, and in other communities that publish the same small descriptor file.
// This is a list and a contract, not a second globe: the Lemuria globe stays the only world map. See docs/destination-discovery.md.
export const DESCRIPTOR = 'bmr-destination/1';
const text = (v, max) => typeof v==='string' && v.trim().length>0 && v.length<=max;
const https = u => { try { const x=new URL(u); return x.protocol==='https:' && !x.username && !x.password; } catch { return false; } };
export function checkDescriptor(d){
  const e=[]; if (!d || typeof d!=='object') return ['not an object'];
  if (d.schema!==DESCRIPTOR) e.push('schema'); if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(d.id||'') || d.id.length>60) e.push('id');
  if (!text(d.name,80)) e.push('name'); if (!text(d.status,160)) e.push('status'); if (!text(d.summary,400)) e.push('summary');
  const c=d.centre; if (!c || !(Math.abs(c.lng)<=180) || !(Math.abs(c.lat)<=90)) e.push('centre');
  const b=d.bounds; if (!Array.isArray(b) || b.length!==4 || !b.every(Number.isFinite) || b[0]>=b[2] || b[1]>=b[3] || (c && (c.lng<b[0]||c.lng>b[2]||c.lat<b[1]||c.lat>b[3]))) e.push('bounds');
  if (!Number.isFinite(d.acres) || d.acres<=0) e.push('acres');
  if (!d.links || !https(d.links.map)) e.push('links.map'); for (const k of ['globe','world','text']) if (d.links?.[k]!==undefined && !https(d.links[k])) e.push('links.'+k);
  return e;
}
export async function loadCommunities(indexURL, get=fetch){
  const r=await get(indexURL); if (!r.ok) throw Error('index '+r.status); const index=await r.json(), out=[], skipped=[], seen=new Set();
  if (index.schema!=='bmr-destination-index/1' || !Array.isArray(index.destinations)) throw Error('index schema');
  await Promise.all(index.destinations.slice(0,500).map(async (row,i)=>{ try { const q=await get(new URL(row.descriptor, indexURL).href); if (!q.ok) throw Error('HTTP '+q.status); const d=await q.json(), e=checkDescriptor(d); if (e.length || d.id!==row.id) throw Error(e.join(', ')||'id differs'); out.push([i,d]); } catch (e){ skipped.push({id:String(row?.id), why:e.message}); } }));
  return {communities:out.sort((a,b)=>a[0]-b[0]).map(x=>x[1]).filter(d=>!seen.has(d.id)&&seen.add(d.id)), skipped};
}
// Everything on this land that can be found by name. `scenario` index says when it first exists; 0 = today.
export function landPlaces(T, living, registry){
  const order=T.scenarios.map(s=>s.id), P=[];
  for (const v of T.vision) if (v.x!=null) P.push({id:'area-'+v.letter.toLowerCase(), name:v.letter+' · '+v.name, kind:'area', note:'Proposed area', x:v.x, y:v.y, scenario:0});
  T.tours.forEach((t,i)=>P.push({id:'stop-'+(i+1), name:t.name, kind:'viewpoint', note:'Viewpoint', x:t.at[0], y:t.at[1], scenario:0}));
  for (const f of living?.layers.water_status||[]) if (/^existing/.test(f.p.status)) P.push({id:'water-pond', name:f.p.name, kind:'landscape', note:`Existing, ${f.p.acres} ac`, ...middle(f.c[0][0]), scenario:0});
  const named=new Map(); for (const f of living?.layers.tracks||[]) if (f.p.name && f.p.length_m>(named.get(f.p.name)?.p.length_m||0)) named.set(f.p.name,f);
  for (const [name,f] of named){ const l=f.c[0], [x,y]=l[l.length>>1]; P.push({id:'road-'+name.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,''), name, kind:'landscape', note:'Existing road or track; access unverified', x, y, scenario:0}); }
  for (const f of living?.layers.existing_buildings||[]) P.push({id:f.p.id, name:'Existing building, '+Number(f.p.footprint_sf).toLocaleString('en-US')+' sf', kind:'landscape', note:'Seen from the air; use unknown', ...middle(f.c[0][0]), scenario:0});
  for (const b of T.buildings) P.push({id:b.id, name:b.label, kind:'structure', note:`${b.id} · ${b.territory} ${b.territory_name} · concept`, x:b.x, y:b.y, scenario:order.indexOf(b.scenario), building:b.id});
  for (const d of registry?.unplaced_designs||[]) P.push({id:d.uid.split(':').pop(), name:d.name, kind:'design', note:d.status, sheet:d.sheet||null});
  return P;
}
function middle(ring){ let x=0,y=0; const n=ring.length-1||1; for (let i=0;i<n;i++){ x+=ring[i][0]; y+=ring[i][1]; } return {x:x/n, y:y/n}; }
export function searchPlaces(places, query='', kind=''){
  const words=query.toLowerCase().split(/\s+/).filter(Boolean);
  return places.filter(p=>(!kind||p.kind===kind) && words.every(w=>(p.name+' '+p.id+' '+p.note).toLowerCase().includes(w)))
    .map((p,i)=>[words.length && p.name.toLowerCase().startsWith(words[0])?0:words.includes(p.id)?0:1, i, p]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(x=>x[2]);
}
export function placeFromQuery(places, search){ const v=new URLSearchParams(search).getAll('place'); return v.length===1 ? places.find(p=>p.id===v[0] && p.x!=null)||null : null; }
