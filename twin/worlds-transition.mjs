import {destinationFields} from './geographic-context.mjs';
// L60-07 consumer contract. No URL or account authority from caller data.
export const WORLDS_ORIGIN='https://lemuria-worlds.vercel.app';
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
