// M2: one Places collection for everything that stands on the land, organised by district and kind.
// Pure functions: the page hands in its building records (twin buildings, placed models, concept sites) and gets back
// one list to show, filter and search. No data is created here; names, districts and phases come from the records.
export const KINDS = [['homes','Homes'],['stays','Stays'],['wellness','Wellness'],['sacred','Sacred'],['civic','Civic'],['farm','Farm'],['nature','Nature']];
const BY_TYPE = {estate_home:'homes', cluster_home:'homes', pod_home:'homes', adu:'homes', farmworker:'homes',
  chalet:'stays', cabin:'stays', lodge:'stays', hotel_wing:'stays', retreat_hall:'stays',
  spa:'wellness', pool:'wellness',
  temple:'sacred', wisdom:'sacred', masterwork:'sacred',
  village_shop:'civic', kitchen_hall:'civic', visitor:'civic', plaza:'civic', stage:'civic', studio_support:'civic', backlot:'civic', partner_hall:'civic', research:'civic', arena:'civic', boathouse:'civic', solar:'civic', tank:'civic', battery:'civic',
  greenhouse:'farm', barn:'farm', farm_stand:'farm', field:'farm', orchard:'farm', garden:'farm', stable:'farm',
  pavilion:'nature'};
const BY_CATEGORY = {sacred_residence:'homes', luxury_estate:'homes', eco_village:'homes', sanctuary:'sacred', wellness:'wellness', community:'civic', agriculture:'farm', landscape_pavilion:'nature'};
// L63 asset codes on the placed concept models: AG agriculture, CE community, LP landscape pavilion, WR wellness and retreat, SG sacred geometry
const BY_CODE = {AG:'farm', CE:'civic', LP:'nature', WR:'wellness', SG:'homes'};
export function kindOf(b){
  if (b.concept?.category) return BY_CATEGORY[b.concept.category] || 'civic';
  const code = /\bL63-([A-Z]{2})-\d/.exec(b.model?.row?.name || b.model?.row?.model || '');
  if (b.type==='concept' && code) return BY_CODE[code[1]] || 'civic';
  if (/lodge/i.test(b.label||'') && b.type==='concept') return 'stays';
  return BY_TYPE[b.type] || 'civic';
}
const plural = (name, n) => n>1 ? name.replace(/(home|cabin|shop|stage|field|tank|garden|orchard|hall|chalet|dwelling|unit|wing|barn|greenhouse|pavilion|pod home|array)$/i, m=>m+'s').replace(/(estate residence)$/i,'estate residences') : name;
const clean = s => String(s||'').replace(/\s*\((L6\d-[A-Z]+-\d+|R\d+ look)\)\s*$/,'').trim();
/** One entry per thing to find. Boxes without a model that repeat in one district (64 cluster homes) become one entry with a count. */
export function buildCollection(records, scenarioIds){
  const out=[], groups=new Map();
  for (const b of records){
    if (!b || b.x==null || b.ground) continue;
    const phase=Math.max(0, scenarioIds.indexOf(b.scenario)), kind=kindOf(b), row=b.model?.row;
    const item={id:b.id, name:clean(row?.name||b.label), kind, district:b.territory||'', districtName:b.territory_name||'', x:b.x, y:b.y, phase,
      model:row?.model&&!b.concept?String(row.model):null, walk:!!(row?.walkable||row?.walk||b.enterable), modelled:!!(row&&!b.concept), count:1, ids:[b.id], worlds:worldsPath(row)};
    if (!item.modelled && !b.concept){ const k=b.type+'|'+b.territory+'|'+phase, g=groups.get(k);
      if (g){ g.count++; g.ids.push(b.id); continue; } groups.set(k,item); }
    out.push(item);
  }
  for (const it of out) if (it.count>1) it.name=plural(it.name, it.count);
  // the real models first, then concept sites, then the plain blocks; inside each, by district then name
  const rank=it=>it.modelled?0:it.ids[0].startsWith('c-')?1:2;
  return out.sort((a,b)=>rank(a)-rank(b)||a.district.localeCompare(b.district)||a.name.localeCompare(b.name));
}
/** What a visitor sees for a choice: Today shows nothing planned; Vision shows every phase. */
export function filterCollection(items, {query='', kind='', district='', phase=0}={}){
  const words=query.toLowerCase().split(/\s+/).filter(Boolean);
  return items.filter(it=>it.phase<=phase && (!kind||it.kind===kind) && (!district||it.district===district)
    && words.every(w=>(it.name+' '+it.districtName+' '+it.district+' '+it.kind+' '+it.ids.join(' ')).toLowerCase().includes(w)));
}
export function districts(items){ const m=new Map(); for (const it of items) if (it.district && !m.has(it.district)) m.set(it.district, it.districtName); return [...m].sort((a,b)=>a[0].localeCompare(b[0])); }
/** The one line under a name: kind, district, how many when grouped. */
export function lineOf(it){ const k=(KINDS.find(([id])=>id===it.kind)||[,''])[1]; return [it.count>1?it.count+' of them':null, k, it.district?it.district+' · '+it.districtName:null].filter(Boolean).join(' · '); }
/** The stored picture of a real model: twin/data/thumbs/<model>.webp (see tests/m2-thumbs-browser.mjs). */
export const thumbOf = model => model ? 'data/thumbs/'+model.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')+'.webp' : null;

// M5: every Lemuria Worlds page of a building leads to the same building on this map.
/** The Worlds page of a placed model, as a path with its query: the row's own `worlds` address, or, for the village
 * models that carry none, /worlds/village?building=<short> from the model's file name (the form village-links.ts reads). */
export function worldsPath(row){
  if (!row) return null;
  const m=/^https:\/\/(?:worlds\.lemuria\.life|lemuria-worlds\.vercel\.app)(\/worlds\/[^#\s]*)$/.exec(String(row.worlds||''));
  if (m) return m[1];
  const v=/\/village-\d+-([a-z0-9-]+)\.glb$/i.exec(String(row.file||''));
  return v ? '/worlds/village?building='+v[1].toLowerCase() : null;
}
const worldsKey=p=>{ try{ const u=new URL(p,'https://worlds.lemuria.life');
  if (!/^\/worlds\//.test(u.pathname)) return null;
  return (u.pathname.replace(/\/+$/,'')+'?'+[...u.searchParams].map(([k,v])=>k+'='+v).sort().join('&')).toLowerCase(); }catch(e){ return null; } };
/** `?worlds=/worlds/residences?residence=oak-court` (or the whole Worlds address): the collection entry for that page, or null. */
export function findByWorlds(items, value){
  if (typeof value!=='string' || !value || value.length>200) return null;
  const k=worldsKey(value); if (!k) return null;
  return items.find(it=>it.worlds && worldsKey(it.worlds)===k) || null;
}
/** `?scenario=today` or `?scenario=vision`: the switch position, or -1 for anything else (phase ids go through worldsReturn). */
export function switchFromQuery(value, count){ return value==='today' ? 0 : value==='vision' ? count-1 : -1; }
