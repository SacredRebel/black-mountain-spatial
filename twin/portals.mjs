// M3: portals to the other Lemuria worlds. One arch for all of them, each in its world's own colour; a world that does not
// open yet sleeps (no light inside) and says Concept. Game positions only: never part of the program, parcel or placement data.
// Light for a phone: per arch two pillars, one half ring, one veil and one ground ring, from five shared shapes.
export const PORTAL_W=4.2, PORTAL_H=6.2;
import {worldOf} from './menu/worlds.mjs';
/** The arches with their name, line, colour and address from the one list of worlds; an arch of a world that is not on it is left out. */
export const named=doc=>!doc||!Array.isArray(doc.portals)?doc:{...doc, portals:doc.portals.flatMap(p=>{ const w=worldOf(p.id); return w?.path?[{...p, name:w.name, line:w.line, colour:w.colour, address:'https://worlds.lemuria.life'+w.path}]:[]; })};
export function checkPortals(doc){
  const e=[]; if (doc?.schema!=='bmr-portals/1' || !Array.isArray(doc.portals)) return ['schema'];
  const ids=new Set();
  for (const p of doc.portals){
    if (!/^[a-z0-9-]{1,32}$/.test(p.id||'') || ids.has(p.id)) e.push('id '+p.id); ids.add(p.id);
    if (!(typeof p.name==='string' && p.name.length && p.name.length<=40)) e.push('name '+p.id);
    if (![p.x,p.y,p.heading].every(Number.isFinite)) e.push('spot '+p.id);
    if (!/^#[0-9a-f]{6}$/i.test(p.colour||'')) e.push('colour '+p.id);
    if (!['open','concept'].includes(p.status)) e.push('status '+p.id);
    if (!/^https:\/\/worlds\.lemuria\.life\/(?!\/)/.test(p.address||'')) e.push('address '+p.id);
    if (!(typeof p.line==='string' && p.line.length<=80)) e.push('line '+p.id);
  }
  return e;
}
/** The point `m` metres in front of a portal (the side you walk in from), and the heading that walks into it. */
export function before(p, m){ const a=p.heading*Math.PI/180; return [p.x-Math.sin(a)*m, p.y-Math.cos(a)*m]; }
/** Has a walker crossed the arch's plane going in? `prev` and `now` are [x,y]; true once, on the step that crosses inside the arch. */
export function crossed(p, prev, now){
  const a=p.heading*Math.PI/180, fx=Math.sin(a), fy=Math.cos(a), along=([x,y])=>(x-p.x)*fx+(y-p.y)*fy, side=([x,y])=>Math.abs((x-p.x)*fy-(y-p.y)*fx);
  return along(prev)<0 && along(now)>=0 && side(now)<PORTAL_W/2-.3 && Math.hypot(now[0]-prev[0],now[1]-prev[1])<5;   // longer than any step: set down somewhere, not walked
}
export function buildPortals(THREE, doc, {S, ground, tag, merge}){
  const root=new THREE.Group(), list=[];
  const stone=new THREE.MeshStandardMaterial({color:'#e8dcc2', roughness:.75});
  const pillar=new THREE.CylinderGeometry(.32,.38,PORTAL_H-PORTAL_W/2,10).translate(0,(PORTAL_H-PORTAL_W/2)/2,0);
  const arc=new THREE.TorusGeometry(PORTAL_W/2,.3,8,24,Math.PI);
  const veil=new THREE.CircleGeometry(PORTAL_W/2-.25,24,0,Math.PI), body=new THREE.PlaneGeometry(PORTAL_W-.5,PORTAL_H-PORTAL_W/2);
  const ring=new THREE.RingGeometry(PORTAL_W*.55,PORTAL_W*.75,32).rotateX(-Math.PI/2);
  for (const p of doc.portals){
    const g=new THREE.Group(), [sx,sz]=S(p.x,p.y), z=ground(p.x,p.y), open=p.status==='open', col=new THREE.Color(p.colour);
    g.position.set(sx,z,sz); g.rotation.y=-p.heading*Math.PI/180;
    const glow=new THREE.MeshBasicMaterial({color:col, transparent:true, opacity:open?.55:.12, side:THREE.DoubleSide, depthWrite:false});
    const trim=new THREE.MeshStandardMaterial({color:col, roughness:.4, emissive:col, emissiveIntensity:open?.6:.05});
    const top=new THREE.Mesh(arc, trim); top.position.y=PORTAL_H-PORTAL_W/2; g.add(top);
    if (merge){   // M6: one stone mesh and one glow mesh per door, so the five doors cost few draw calls
      const ps=merge([-1,1].map(s=>pillar.clone().translate(s*PORTAL_W/2,0,0))), m=new THREE.Mesh(ps, stone); m.castShadow=true; g.add(m);
      g.add(new THREE.Mesh(merge([veil.clone().translate(0,PORTAL_H-PORTAL_W/2,0), body.clone().translate(0,(PORTAL_H-PORTAL_W/2)/2,0), ring.clone().translate(0,.06,0)]), glow));
    } else {
      for (const s of [-1,1]){ const m=new THREE.Mesh(pillar, stone); m.position.x=s*PORTAL_W/2; m.castShadow=true; g.add(m); }
      const v1=new THREE.Mesh(veil, glow); v1.position.y=PORTAL_H-PORTAL_W/2; const v2=new THREE.Mesh(body, glow); v2.position.y=(PORTAL_H-PORTAL_W/2)/2; g.add(v1,v2);
      const r=new THREE.Mesh(ring, glow); r.position.y=.06; g.add(r);
    }
    const t=tag(p.name, open?'Portal · '+p.line:'Concept · this world does not open yet'); t.position.y=PORTAL_H+1.8; g.add(t);
    g.userData.portal=p; root.add(g); list.push({...p, g, glow, tag:t});
  }
  return {root, list};
}
