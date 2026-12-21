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
 return 'https://lemuria-worlds.vercel.app/worlds/black-mountain?twin='+b.id+'&phase='+phase+'&type='+b.type+'&from='+from+(/^#character=[A-Za-z0-9_-]{1,4096}$/.test(appearance)?appearance:'');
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
