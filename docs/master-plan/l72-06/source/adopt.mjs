// Takes a finished build into the published folder and its list. node make.mjs out && node route.mjs && node adopt.mjs out
// It refuses a build whose walls to walk into differ from walk-l72.json, or whose routes were not checked.
import fs from 'node:fs';const out=process.argv[2]||'out',at=p=>new URL('../'+p,import.meta.url),J=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const rep=J(out+'/report.json'),routes=J(out+'/routes.json'),walk=J(at('walk-l72.json')).models,file=at('models-l72.json'),list=J(file),r3=v=>+v.toFixed(3);
for(const [s,m] of Object.entries(rep)){const boxes=J(`${out}/${s}.solid.json`).map(b=>[b.x,b.z,b.w,b.d,b.yaw,b.min,b.max]),was=walk[s];
 if(boxes.length!==was.length||boxes.some((b,i)=>b.some((v,e)=>Math.abs(r3(v)-was[i][e])>.0011)))throw Error(s+': the walls to walk into changed');if(routes[s].includes(false))throw Error(s+': a step-free route is blocked');
 const row=list.models[s];Object.assign(row,{lights:m.lights,lod0:m.lod0,lod1:m.lod1});if(row.w!==m.w||row.d!==m.d||row.colliders!==m.colliders)throw Error(s+': size changed');
 for(const f of [s,s+'-lod1'])fs.copyFileSync(`${out}/${s}/${f}.glb`,at(`concepts/${s}/${f}.glb`));console.log(s,m.lod0.triangles,m.lod0.draws,m.lod0.bytes);}
fs.writeFileSync(file,JSON.stringify(list,null,1)+(fs.readFileSync(file,'utf8').endsWith('\n')?'\n':''));
