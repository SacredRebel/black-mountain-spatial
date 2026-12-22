// The living landscape layers, their status wording, the structure registry card and the architectural preview.
// Data: twin/data/living-earth.json, structure-registry.json, design-shells.json (scripts/l63/).
export const ZONE_COL = {conservation:'#5fae5a', residential:'#e6c04a', agricultural:'#b7c94c', hospitality:'#e07a9f', community:'#6fb3ff', 'production and energy':'#b08cff'};
export const SLOPE_KEY = [['0–10 %','#46a05a'],['10–20 %','#aac85a'],['20–30 %','#f0d25a'],['30–50 %','#f08c46'],['over 50 %','#be3c32']];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const n0 = (v, d=0) => Number(v).toLocaleString('en-US', {maximumFractionDigits:d, minimumFractionDigits:d});

export function livingLayers({poly, line, dot, hexA, image}){
  const g = 'Living landscape';
  return [
    {g, id:'slope_classes', name:'Slope classes (2018 lidar)', col:'#f0d25a', on:false, draw:f=>image(f)},
    {g, id:'zones', name:'Land-use zones: proposal, not approved', col:'#5fae5a', on:false, draw:f=>poly(f,{fill:hexA(ZONE_COL[f.p.zone]||'#cccccc',.34), stroke:hexA(ZONE_COL[f.p.zone]||'#cccccc',1), lw:2})},
    {g, id:'boundary', name:'Ranch boundary: 63 parcels, not surveyed', col:'#ffd76a', on:true, draw:f=>poly(f,{stroke:'rgba(255,215,106,1)', lw:4})},
    {g, id:'tracks', name:'Existing roads and tracks (public maps)', col:'#ffe2b0', on:false, draw:f=>{ line(f,{stroke:'rgba(60,40,20,.75)',lw:4.6}); line(f,{stroke:f.p.kind==='track'?'#ffd9a0':'#ffffff',lw:2.4,dash:f.p.kind==='track'?[9,5]:[]}); }},
    {g, id:'access_points', name:'Where roads meet the boundary (access unverified)', col:'#ffffff', on:false, draw:f=>dot(f,{fill:'#ffffff',stroke:'#7a3b12',r:7})},
    {g, id:'existing_buildings', name:'Existing buildings seen from the air (14)', col:'#ff7f50', on:true, draw:f=>poly(f,{fill:'rgba(255,127,80,.85)',stroke:'#5a1f0a',lw:1.5})},
    {g, id:'ridges', name:'Ridges (from lidar)', col:'#ffb36b', on:false, draw:f=>line(f,{stroke:'rgba(255,179,107,.95)',lw:2.2})},
    {g, id:'valleys', name:'Valleys (from lidar)', col:'#7fb9ff', on:false, draw:f=>line(f,{stroke:'rgba(127,185,255,.95)',lw:2.2})},
    {g, id:'watercourses', name:'Existing watercourses (seasonal flow unknown)', col:'#46b4ff', on:false, draw:f=>line(f,{stroke:'rgba(70,180,255,.95)',lw:2.8})},
    {g, id:'water_status', name:'Existing water, and one unidentified flat', col:'#2f8fff', on:false, draw:f=>poly(f,{fill:/^existing/.test(f.p.status)?'rgba(47,143,255,.75)':'rgba(220,220,220,.4)',stroke:'#ffffff',lw:2,dash:/^existing/.test(f.p.status)?[]:[4,4]})},
    {g, id:'water_proposed', name:'Water features: proposed only', col:'#b7e3ff', on:false, draw:f=>poly(f,{fill:'rgba(183,227,255,.5)',stroke:'#ff9ed8',lw:2.4,dash:[5,4]})},
  ];
}
export const slopeKeyHTML = () => `<p class="small" style="margin:8px 0 0">Slope: ${SLOPE_KEY.map(([n,c])=>`<span style="color:${c}">■</span> ${n}`).join(' ')}. Zones: ${Object.entries(ZONE_COL).map(([n,c])=>`<span style="color:${c}">■</span> ${n}`).join(' ')}.</p>`;

function segDistance(line, x, y){ let best=Infinity; for (let i=1;i<line.length;i++){ const [ax,ay]=line[i-1],[bx,by]=line[i], dx=bx-ax, dy=by-ay, t=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/((dx*dx+dy*dy)||1))), d=Math.hypot(x-ax-t*dx, y-ay-t*dy); if (d<best) best=d; } return best; }
// What the living layers say about one spot. `inside(layer, x, y)` returns the polygons there.
export function landFacts(layers, inside, x, y){
  const rows=[], near=(id, max)=>{ let hit=null, d=max; for (const f of layers[id]||[]) for (const l of f.c){ const q=segDistance(l,x,y); if (q<d){ d=q; hit=f; } } return hit&&{f:hit,d}; };
  for (const f of inside('existing_buildings',x,y)) rows.push(['Existing building', `${n0(f.p.footprint_sf)} sf footprint`, f.p.status]);
  for (const f of inside('water_status',x,y)) rows.push([f.p.name||'Water', f.p.acres?`${f.p.acres} ac`:'', f.p.status]);
  for (const f of inside('water_proposed',x,y)) rows.push([f.p.name, '', f.p.status]);
  for (const f of inside('zones',x,y)) rows.push(['Proposed use', f.p.zone, 'scenario only: not zoning, not approved']);
  const t=near('tracks',60); if (t) rows.push([t.f.p.kind==='track'?'Track':'Road', `${t.f.p.name||'unnamed'}, ${n0(t.d)} m away`, t.f.p.status]);
  for (const [id,n] of [['ridges','Ridge'],['valleys','Valley']]){ const r=near(id,40); if (r) rows.push([n, `${n0(r.f.p.low_m*3.28084)}–${n0(r.f.p.high_m*3.28084)} ft`, r.f.p.status]); }
  return rows;
}
export const factsHTML = rows => rows.length?`<div class="card"><h3>Living landscape here</h3>${rows.map(([a,b,c])=>`<p class="small" style="margin:4px 0"><b style="color:var(--ink)">${esc(a)}</b>${b?' · '+esc(b):''}<br>${esc(c)}</p>`).join('')}</div>`:'';

export function registryHTML(rec, designs=[]){
  if (!rec) return ''; const a=rec.asset, d=a.type_id;
  const drawn = a.drawing_size_m?`${a.drawing_size_m.join(' × ')} m drawn, ${a.record_size_m.join(' × ')} m here`:'';
  return `<div class="card" id="registry-card"><h3>Structure record</h3><dl class="kv"><dt>Identity</dt><dd>${esc(rec.uid)}</dd><dt>Location</dt><dd>${esc(rec.lat)}, ${esc(rec.lng)}</dd><dt>Parcel</dt><dd>${esc(rec.apn||'none')}${rec.crosses_parcels?` · crosses a parcel line`:''}</dd>
    <dt>Ground</dt><dd>${n0(rec.ground_z[0]*3.28084)}–${n0(rec.ground_z[1]*3.28084)} ft under the footprint${rec.pad_check==='clear'?'':' · '+esc(rec.pad_check)}</dd><dt>Design</dt><dd>${esc(a.status)}${d?`<br><span class="small">${esc(a.model_id)}${drawn?' · '+esc(drawn):''}</span>`:''}</dd></dl>
    ${rec.on_existing_building?`<p class="small" style="margin:4px 0"><span class="chip warn">conflict</span>This concept overlaps an existing building seen from the air (${esc(rec.on_existing_building.join(', '))}). It has not been moved.</p>`:''}
    ${a.note?`<p class="small" style="margin:4px 0">${esc(a.note)}</p>`:''}
    ${a.status==='unresolved'&&designs.length?`<details><summary class="small">Estate designs drawn, none assigned (${designs.length})</summary>${designs.map(e=>`<p class="small" style="margin:4px 0">${e.sheet?`<a style="color:var(--gold)" target="_blank" rel="noopener" href="../${esc(e.sheet)}">${esc(e.name)}</a> · ${e.size_m.join(' × ')} m`:esc(e.name)+' · no sheet here'}</p>`).join('')}</details>`:''}
    ${a.preview?'<button class="btn gold" id="b-preview" aria-pressed="false">Preview the drawn design here</button>':''}<span class="chip warn">No approval on record</span></div>`;
}
// Outside of a drawing type as one mesh: x right, y up from the ground floor, front toward +z, metres.
export function shellMesh(THREE, shell, plinthDepth=1){
  const pos=[], nor=[], col=[], c=new THREE.Color(), v=new THREE.Vector3(), nv=new THREE.Vector3(), roofCol=shell.materials[1];
  const box=(cx,cy,cz,w,h,d,turn,hex)=>{ const g=new THREE.BoxGeometry(w,h,d).toNonIndexed(); g.rotateY(turn); g.translate(cx,cy,cz); c.set(hex); const p=g.attributes.position,n=g.attributes.normal; for(let i=0;i<p.count;i++){ pos.push(p.getX(i),p.getY(i),p.getZ(i)); nor.push(n.getX(i),n.getY(i),n.getZ(i)); col.push(c.r,c.g,c.b); } g.dispose(); };
  for (const [u,w,z,len,th,h,turn,k] of shell.boxes) box(u, z+h/2, -w, len, h, th, turn, shell.palette[k]);
  box(0, -plinthDepth/2, 0, shell.W+1.2, plinthDepth, shell.D+1.2, 0, '#8c8172');
  c.set(/polycarbonate|hoops/i.test(roofCol+shell.materials[0])?'#d9ece8':/earth|planted/i.test(roofCol)?'#6f8a45':'#70767a');
  for (const face of shell.roof){ const q=face.map(([x,y,z])=>[x,z+.04,-y]); for (let i=1;i<q.length-1;i++){ const [a,b,d]=[q[0],q[i],q[i+1]]; v.set(b[0]-a[0],b[1]-a[1],b[2]-a[2]); nv.set(d[0]-a[0],d[1]-a[1],d[2]-a[2]); v.cross(nv).normalize(); if (v.y<0) v.negate(); for (const p of [a,b,d]){ pos.push(...p); nor.push(v.x,v.y,v.z); col.push(c.r,c.g,c.b); } } }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3)); g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));
  const m=new THREE.MeshStandardMaterial({vertexColors:true, roughness:.85, side:THREE.DoubleSide});
  m.onBeforeCompile=sh=>{ sh.fragmentShader=sh.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb*.2;'); }; // so the shaded side still reads as its material
  m.customProgramCacheKey=()=>'design-shell';
  return new THREE.Mesh(g, m);
}
