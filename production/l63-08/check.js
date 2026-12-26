const fs=require('fs'),v=require('gltf-validator');
(async()=>{let report={};for(let d of fs.readdirSync('models')){
for(let file of ['model','lod1','collision']){
 let p='models/'+d+'/'+file+'.glb';if(!fs.existsSync(p))continue;
 let r=await v.validateBytes(new Uint8Array(fs.readFileSync(p)),{maxIssues:5000});
 let {numErrors,numWarnings,messages}=r.issues;
 report[p]={numErrors,numWarnings,issues:[...new Set(messages.filter(x=>x.severity<=1).map(x=>x.code))],tris:r.info.totalTriangleCount}
 if(numErrors)console.log(p,numErrors,messages.filter(x=>x.severity===0)[0]);
}}
fs.writeFileSync('validation.json',JSON.stringify(report,null,2))})()
