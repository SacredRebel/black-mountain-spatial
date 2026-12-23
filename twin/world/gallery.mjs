// The architecture gallery: drawn designs that have no approved place, at true size, in a room of their own.
// It is a separate scene. Nothing here touches the land, and no design here has a position on the ranch.
import {shellMesh} from '../living-earth.mjs';

const SIDE = 7, GAP = 12;
/** Pure: where each design stands along the avenue. Rows with a drawing face it from both sides; the others are signs at the end. */
export function layout(designs){
  const run = [8, 8], out = []; for (const d of designs.filter(d => d.boxes)){ const s = run[0] <= run[1] ? 0 : 1, x = run[s]+d.W/2; run[s] += d.W+GAP; out.push({d, x, z:(s ? 1 : -1)*(SIDE+d.D/2), turn:s ? Math.PI : 0}); }
  const signs = designs.filter(d => !d.boxes), start = Math.max(...run)+4; signs.forEach((d, i) => out.push({d, x:start+Math.floor(i/2)*7, z:(i%2 ? 1 : -1)*6, turn:i%2 ? Math.PI : 0, sign:true}));
  return {items:out, length:start+Math.ceil(signs.length/2)*7+6};
}

export function createGallery(c, data){
  const {THREE, camera, renderer} = c, room = new THREE.Scene(), plan = layout(data.designs), pos = {x:2, z:0}; let yaw = -Math.PI/2, pitch = 0, near = null, on = false, vx = 0, vz = 0, was = null, last = 0;
  room.background = new THREE.Color('#c9cdd2'); room.fog = new THREE.Fog('#c9cdd2', 90, 260); room.add(new THREE.HemisphereLight('#ffffff', '#8a857c', 2.1)); const sun = new THREE.DirectionalLight('#fff3dc', 2.4); sun.position.set(-40, 80, 30); room.add(sun);
  const floor = (w, d, col, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI/2), new THREE.MeshLambertMaterial({color:col})); m.position.set(x, y, z); room.add(m); return m; };
  floor(plan.length+240, 320, '#aeb2b6', plan.length/2, -.02, 0); floor(plan.length+16, 12, '#8f949a', plan.length/2, 0, 0);
  const text = (lines, w = 5) => { const k = document.createElement('canvas'), g = k.getContext('2d'); k.width = 1024; k.height = 90+lines.length*78; g.fillStyle = '#18211b'; g.fillRect(0, 0, k.width, k.height); lines.forEach((t, i) => { let s = i ? 46 : 68; g.fillStyle = i ? '#e6c04a' : '#efe8d6'; do { g.font = `${i ? 600 : 700} ${s}px Manrope,system-ui,sans-serif`; s -= 2; } while (g.measureText(t).width > 950); g.fillText(t, 36, 96+i*76); });
    const t = new THREE.CanvasTexture(k); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, w*k.height/k.width), new THREE.MeshBasicMaterial({map:t, side:THREE.DoubleSide, fog:false, toneMapped:false})); return m; };
  for (const p of plan.items){ const {d} = p, g = new THREE.Group(); g.position.set(p.x, 0, p.z); g.rotation.y = p.turn; room.add(g); p.g = g;
    const s = text([d.name, d.boxes ? `${d.W.toFixed(1)} × ${d.D.toFixed(1)} m · concept, no approved place` : 'Concept · no drawing in this map'], d.boxes ? 4.2 : 5); s.position.set(d.boxes ? -d.W/2-1.2 : 0, d.boxes ? 1.5 : 1.7, d.boxes ? d.D/2+1.4 : 0); g.add(s);
    if (d.boxes){ const m = shellMesh(THREE, d, .12); m.position.y = .12; g.add(m); } }
  const head = text(['Architecture gallery', data.status], 8); head.position.set(-3, 3, 0); head.rotation.y = Math.PI/2; room.add(head);
  function enter(id){ if (!on){ was = {fov:camera.fov, near:camera.near, far:camera.far}; on = true; document.body.classList.add('in-gallery'); c.resetInput(); c.play.enabled = true; } const p = plan.items.find(p => p.d.id === id); if (p){ const s = p.turn ? 1 : -1; pos.x = p.sign ? p.x-2 : p.x-p.d.W*.5-9; pos.z = p.sign ? 0 : -s*5; yaw = Math.atan2(-(p.x-pos.x), -(p.z-s*(p.d.D||0)*.25-pos.z)); } else { pos.x = 2; pos.z = 0; yaw = -Math.PI/2; } pitch = .02; vx = vz = 0; }
  function leave(){ if (!on) return; on = false; near = null; document.body.classList.remove('in-gallery'); Object.assign(camera, was); camera.updateProjectionMatrix(); c.resetInput(); c.play.enabled = c.mode() !== 'fly'; c.day.touch(); }
  const solid = (x, z) => plan.items.some(p => !p.sign && Math.abs(x-p.x) < p.d.W/2+.5 && Math.abs(z-p.z) < p.d.D/2+.5);
  /** Draws the gallery in place of the land. true while it is open. */
  function frame(now){
    if (!on) return false; const dt = Math.min(.1, (now-last)/1000 || 0), a = c.input(dt); last = now; yaw -= a.look.dx; pitch = Math.max(-1.2, Math.min(1.2, pitch-a.look.dy));
    const v = a.sprint ? 7 : a.run ? 3.6 : 2.2, wx = (a.move.y*-Math.sin(yaw)+a.move.x*Math.cos(yaw))*v, wz = (a.move.y*-Math.cos(yaw)-a.move.x*Math.sin(yaw))*v, k = 1-Math.exp(-dt*9); vx += (wx-vx)*k; vz += (wz-vz)*k;
    const nx = Math.max(-6, Math.min(plan.length+4, pos.x+vx*dt)), nz = Math.max(-62, Math.min(62, pos.z+vz*dt)); if (!solid(nx, pos.z)) pos.x = nx; if (!solid(pos.x, nz)) pos.z = nz;
    if (camera.fov !== 60 || camera.near !== .1 || camera.far !== 600){ camera.fov = 60; camera.near = .1; camera.far = 600; camera.updateProjectionMatrix(); }
    camera.position.set(pos.x, 1.65, pos.z); camera.lookAt(pos.x-Math.sin(yaw)*Math.cos(pitch), 1.65+Math.sin(pitch), pos.z-Math.cos(yaw)*Math.cos(pitch));
    let best = null, bd = 24; for (const p of plan.items){ const d = Math.hypot(Math.max(0, Math.abs(pos.x-p.x)-(p.d.W||4)/2), Math.max(0, Math.abs(pos.z-p.z)-(p.d.D||1)/2)); if (d < bd){ bd = d; best = p; } } if (best !== near){ near = best; c.exhibit(near?.d || null); }
    renderer.render(room, camera); return true;
  }
  return {enter, leave, frame, plan, get open(){ return on; }, get near(){ return near?.d || null; }, get at(){ return {...pos, yaw}; }};
}
