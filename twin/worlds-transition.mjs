import {destinationFields} from './geographic-context.mjs';
// L60-07 consumer contract. No URL or account authority from caller data.
export const WORLDS_ORIGIN='https://worlds.lemuria.life';
// The first address keeps working: old links lead there, and visitors come back from it with the same return fields.
export const WORLDS_ORIGINS=[WORLDS_ORIGIN,'https://lemuria-worlds.vercel.app'];
export const isWorldsLink=url=>typeof url==='string'&&WORLDS_ORIGINS.some(o=>url.startsWith(o+'/'));
const idOK=id=>typeof id==='string'&&/^b\d{3,4}$/.test(id);
const phases=['phase1','phase2','phase3'];
export function worldsEntry(d,phase,id,context){
 if(d.id!=='black-mountain'||!idOK(id)||!phases.includes(phase)||!destinationFields(d,phase,id))return null;
 const b=d.buildings.find(o=>o.id===id);
 if(!/^[a-z_]{1,32}$/.test(b.type))return null;
 return {twin:b.id,phase,type:b.type,from:context==='inside'&&b.enterable?'inside':context==='walk'?'walk':'inspect'};
}
export function worldsReturn(d,pairs){
 if(d.id!=='black-mountain'||!Array.isArray(pairs)||pairs.length>16)return null;
 const keys=['building','scenario','enter'];
 if(pairs.some(([k])=>k.startsWith('map-')))return null;
 const values={};
 for(const k of keys){const v=pairs.filter(([key])=>key===k);if(v.length>1)return null;if(v.length)values[k]=v[0][1];}
 const {building,scenario,enter}=values;
 if(!idOK(building)||!phases.includes(scenario)||!destinationFields(d,scenario,building)||(enter!==undefined&&enter!=='1'))return null;
 const b=d.buildings.find(o=>o.id===building);
 return {building,scenario,enter:enter==='1'&&b.enterable===true};
}
// The reciprocal L02 version of the same contract (38a8659), kept beside it and tested; the page uses worldsEntry/worldsReturn above.
// Reciprocal L60-07 contract; no asset identity inference or authority change.
export function visibleTwinBuilding(d,phase,id){
 if(typeof id!=='string'||!/^b\d{3,4}$/.test(id)||!['phase1','phase2','phase3'].includes(phase))return null;
 const phases=d.scenarios.map(s=>s.id),index=phases.indexOf(phase);
 const b=d.buildings.find(x=>x.id===id);
 return b&&index>0&&phases.indexOf(b.scenario)>0&&phases.indexOf(b.scenario)<=index&&[b.x,b.y,b.pad_z].every(Number.isFinite)&&b.x>=0&&b.y>=0&&b.x<=d.terrain.width&&b.y<=d.terrain.height?b:null;
}
export function worldsDestination(d,phase,id,context,appearance=''){
 const b=visibleTwinBuilding(d,phase,id);
 if(!b||!['inspect','walk','inside'].includes(context)||!(/^[a-z_]{1,32}$/.test(b.type)))return null;
 const from=context==='inside'&&!b.enterable?'inspect':context;
 return WORLDS_ORIGIN+'/worlds/black-mountain?twin='+b.id+'&phase='+phase+'&type='+b.type+'&from='+from+(/^#character=[A-Za-z0-9_-]{1,4096}$/.test(appearance)?appearance:'');
}
export function resolveWorldsReturn(d,search){
 if(typeof search!=='string'||search.length>512||!search.startsWith('?'))return null;
 const fields=Object.create(null);
 for(const pair of search.slice(1).split('&')){
  const m=/^(building|scenario|enter)=([a-z0-9]+)$/.exec(pair);
  if(!m||Object.prototype.hasOwnProperty.call(fields,m[1]))return null;
  fields[m[1]]=m[2];
 }
 if(fields.enter!==undefined&&fields.enter!=='1')return null;
 const b=visibleTwinBuilding(d,fields.scenario,fields.building);
 return b?{building:b.id,scenario:fields.scenario,enter:fields.enter==='1'&&b.enterable===true}:null;
}
