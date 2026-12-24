// Getting about: car, bicycle, horse and wing, by hand or along a route. Plain shapes made in code, no downloads.
// The page owns the ground, the camera and the input; this moves them. Walking by hand stays with the play kit, untouched.
import {gait, stride, wrap} from '../walk-motion.mjs';

/** Speeds in m/s. half: how far from the middle of a way the wheels may be. */
export const RIDES = {
  drive: {name:'Car',      max:12,  back:3,  gain:3.2, brake:8, turn:1.5, half:2.6, seat:[-.4,.26,.06], cam:[8.5,3.1], eye:1.35, kinds:['road','track','drive','highway'], reach:900, follow:9},
  cycle: {name:'Bicycle',  max:9,   back:1,  gain:1.9, brake:5, turn:2.1, half:2.4, seat:[0,.06,.2],  cam:[5.2,2.3], eye:1.6,  kinds:['road','track','drive','trail','path'], reach:900, follow:5},
  ride:  {name:'Horse',    max:9.5, back:.8, gain:2.2, brake:4, turn:1.7, half:0,   seat:[0,.84,.02], cam:[7,3.2],   eye:2.5,  reach:0, follow:3.6, open:true},
  fly:   {name:'Wing',     max:42,  min:9,   gain:6,   turn:.9, seat:[0,-.82,0], cam:[11,3.4], eye:.4, air:true},
};
// Where hands and feet belong on each ride, in the ride's own metres (x right, y up, -z ahead); the joints follow from that.
const UPPER = .43, LOWER = .45, ARM = .28, FORE = .27, HIP = .95, SHOULDER = .455, clamp = v => Math.max(-1, Math.min(1, v));
const bend = (f, g, a, b) => { const d = Math.max(Math.abs(a-b)+.02, Math.min(a+b-.004, Math.hypot(f, g))), t = Math.atan2(f, g); return [t, Math.acos(clamp((a*a+d*d-b*b)/(2*a*d))), Math.PI-Math.acos(clamp((a*a+b*b-d*d)/(2*a*b)))]; };
/** Pure: the joints that sit someone on a ride. turn: how far the pedals or the stride have gone, in radians. */
export function poseFor(k, turn = 0){
  const R = RIDES[k], [, y, z] = R.seat, w = Math.sin(turn);
  const leg = (fy, fz, ankle = 0) => { const [t, h, knee] = bend(z-fz, y+HIP-fy, UPPER, LOWER); return {hip:t+h, knee, ankle:t+h-knee < -.2 ? -.1 : ankle}; };
  const arms = (hy, hz, lean) => { const [t, h, elbow] = bend(z-hz-SHOULDER*Math.sin(lean), y+HIP+SHOULDER*Math.cos(lean)-hy, ARM, FORE); return {armL:t-h, armR:t-h, elbow, lean}; };
  if (k === 'drive') return {left:{hip:1.45, knee:1, ankle:.1}, right:{hip:1.45, knee:.95, ankle:.1}, ...arms(1.3, -.36, .02), drop:0, twist:0};
  if (k === 'cycle') return {left:leg(.4-.165*Math.cos(turn), .05-.165*w), right:leg(.4+.165*Math.cos(turn), .05+.165*w), ...arms(1.045, -.42, .66), drop:0, twist:0};
  if (k === 'ride') return {left:{hip:.72, knee:.86, ankle:.12}, right:{hip:.72, knee:.86, ankle:.12}, ...arms(1.8, -.36, .05+.025*w), drop:0, twist:0, spread:.62};
  return {left:{hip:1.1, knee:.75, ankle:-.2}, right:{hip:1.2, knee:.85, ankle:-.2}, ...arms(.36, -.42, -.1), drop:0, twist:0};
}

/** Pure: one step of a wheeled or hoofed body. slope: rise over run ahead. Returns the new speed. */
export function pace(R, v, push, slope, dt){
  const goal = push > 0 ? R.max*push : push < 0 ? -R.back : 0, hill = Math.max(.35, 1-Math.max(0, slope)*2.2), top = goal*(goal > 0 ? hill : 1);
  const rate = push < 0 && v > .2 || Math.abs(top) < Math.abs(v) ? R.brake*(push ? 1 : .35) : R.gain; return v < top ? Math.min(top, v+rate*dt) : Math.max(top, v-rate*dt);
}
/** Pure: keep a body within `half` metres of the way it is on. */
export function keepTo(n, x, y, half){ if (!n || n.d <= half) return [x, y, false]; const k = half/n.d; return [n.x+(x-n.x)*k, n.y+(y-n.y)*k, true]; }

export function shapes(THREE){
  const mat = (c, r = .7, m = 0) => new THREE.MeshStandardMaterial({color:c, roughness:r, metalness:m}), paint = mat('#5d6f54', .45, .2), dark = mat('#23241f', .8), steel = mat('#8d9296', .4, .6), glass = Object.assign(mat('#cfe0e2', .1, .1), {transparent:true, opacity:.28}), hide = mat('#6b432a', .75), mane = mat('#2a1a12', .9), sail = new THREE.MeshStandardMaterial({color:'#e9dcc0', roughness:.8, side:THREE.DoubleSide}), leather = mat('#8a5a34', .7);
  const g = () => new THREE.Group(), add = (p, geo, m, x, y, z, rx = 0, ry = 0, rz = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); p.add(o); return o; }, box = (w, h, d) => new THREE.BoxGeometry(w, h, d), ball = (x, y, z) => new THREE.SphereGeometry(1, 14, 10).scale(x, y, z), rod = (a, b, l) => new THREE.CylinderGeometry(a, b, l, 10);
  const tube = (p, a, b, r, m) => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), o = new THREE.Mesh(rod(r, r, d.length()), m); o.position.copy(A).add(B).multiplyScalar(.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); p.add(o); return o; };
  return {
    drive(){ const o = g(), wheels = []; add(o, box(1.75, .5, 3.9), paint, 0, .72, 0); add(o, box(1.6, .28, 1.15), paint, 0, 1.08, -1.32); add(o, box(1.7, .32, 1.1), paint, 0, 1.05, 1.4);
      for (const x of [-.45, .45]){ add(o, box(.5, .16, .5), leather, x, 1.02, .12); add(o, box(.5, .55, .12), leather, x, 1.32, .42, -.15); } add(o, box(1.5, .5, .04), glass, 0, 1.45, -.72, -.35); for (const s of [-1, 1]){ tube(o, [s*.8,.95,.75], [s*.78,1.95,.6], .035, dark); tube(o, [s*.8,1.0,-.65], [s*.78,1.95,-.35], .035, dark); tube(o, [s*.78,1.95,.6], [s*.78,1.95,-.35], .035, dark); } tube(o, [-.78,1.95,.6], [.78,1.95,.6], .035, dark); tube(o, [-.78,1.95,-.35], [.78,1.95,-.35], .035, dark);
      add(o, new THREE.TorusGeometry(.18, .02, 8, 20), dark, -.42, 1.28, -.4, -.5); for (const x of [-.82, .82]) for (const z of [-1.25, 1.25]){ const w = g(); w.position.set(x, .4, z); add(w, rod(.4, .4, .26).rotateZ(Math.PI/2), dark, 0, 0, 0); add(w, box(.28, .5, .1), steel, 0, 0, 0); o.add(w); wheels.push(w); } for (const x of [-.6, .6]) add(o, rod(.12, .12, .05).rotateX(Math.PI/2), glass, x, .98, -1.92);
      o.userData.move = d => { for (const w of wheels) w.rotation.x -= d/.4; }; return o; },
    cycle(){ const o = g(), wheels = []; for (const z of [-.53, .53]){ const w = g(); w.position.set(0, .35, z); add(w, new THREE.TorusGeometry(.33, .025, 8, 28).rotateY(Math.PI/2), dark, 0, 0, 0); for (let i = 0; i < 6; i++) add(w, box(.008, .64, .008), steel, 0, 0, 0, i*Math.PI/6); o.add(w); wheels.push(w); }
      const f = [[0,.35,.53],[0,.33,.05],[0,.82,.2],[0,.84,-.36],[0,.35,-.53],[0,1.02,-.42]]; tube(o, f[0], f[1], .018, paint); tube(o, f[1], f[2], .02, paint); tube(o, f[0], f[2], .014, paint); tube(o, f[1], f[3], .022, paint); tube(o, f[2], f[3], .02, paint); tube(o, f[4], f[5], .018, steel); tube(o, [-.3,1.05,-.38], [.3,1.05,-.38], .014, dark); add(o, ball(.09, .04, .15), leather, 0, .93, .2);
      o.userData.move = d => { for (const w of wheels) w.rotation.x -= d/.35; }; return o; },
    ride(){ const o = g(), legs = [], hoof = mat('#2b2420', .6), strap = mat('#3a2416', .7), cloth = mat('#7d2f2b', .95);
      // one smooth skin through rings [y, z, half height, half width], squared to the line they follow
      const loft = (p, rings, m, n = 16) => { const v = [], q = []; rings.forEach(([y, z, h, w], i) => { const a = rings[Math.max(0, i-1)], b = rings[Math.min(rings.length-1, i+1)], l = Math.hypot(b[0]-a[0], b[1]-a[1]), ty = (b[0]-a[0])/l, tz = (b[1]-a[1])/l;
          for (let k = 0; k < n; k++){ const t = k/n*Math.PI*2, u = Math.cos(t)*h; v.push(Math.sin(t)*w, y-tz*u, z+ty*u); if (i) q.push((i-1)*n+k, (i-1)*n+(k+1)%n, i*n+k, (i-1)*n+(k+1)%n, i*n+(k+1)%n, i*n+k); } });
        const e = new THREE.BufferGeometry(); e.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); e.setIndex(q); e.computeVertexNormals(); return add(p, e, m, 0, 0, 0); };
      const taper = (p, y0, y1, r0, r1, m, z0 = 0, z1 = 0) => { const l = Math.hypot(y0-y1, z1-z0), c = add(p, new THREE.CylinderGeometry(r0, r1, l, 12), m, 0, (y0+y1)/2, (z0+z1)/2); c.rotation.x = -Math.atan2(z1-z0, y0-y1); return c; };
      const wrapped = (x, y, len, arc, m, cz) => { const c = new THREE.CylinderGeometry(1, 1, len, 28, 1, true, Math.PI-arc, arc*2).rotateX(Math.PI/2).scale(x, y, 1); add(o, c, m, 0, 1.31, cz).material.side = THREE.DoubleSide; };
      loft(o, [[1.42,.99,.01,.01],[1.41,.96,.12,.1],[1.36,.84,.27,.22],[1.335,.62,.34,.29],[1.32,.3,.33,.295],[1.31,0,.34,.3],[1.32,-.3,.355,.285],[1.4,-.56,.35,.24],[1.56,-.75,.27,.17],[1.76,-.92,.2,.118],[1.95,-1.07,.155,.092],[2.06,-1.16,.12,.08],[2.1,-1.19,.02,.02]], hide);
      loft(o, [[2.15,-1.07,.01,.01],[2.13,-1.09,.08,.065],[2.06,-1.17,.135,.1],[1.96,-1.28,.135,.095],[1.84,-1.4,.095,.066],[1.75,-1.49,.075,.06]], hide); loft(o, [[1.76,-1.48,.076,.061],[1.7,-1.54,.068,.056],[1.67,-1.57,.01,.01]], mane);
      loft(o, [[1.7,-.48,.01,.01],[1.75,-.56,.05,.03],[1.9,-.77,.075,.035],[2.07,-.96,.075,.035],[2.19,-1.07,.05,.035],[2.16,-1.17,.03,.03],[2.06,-1.27,.01,.02]], mane, 8);
      const tail = g(); tail.position.set(0, 1.5, .93); o.add(tail); loft(tail, [[.02,-.03,.02,.02],[0,.05,.04,.035],[-.16,.16,.06,.05],[-.5,.2,.075,.06],[-.78,.15,.05,.04],[-.9,.12,.01,.01]], mane, 10);
      for (const s of [-1, 1]){ add(o, new THREE.ConeGeometry(.036, .14, 8).scale(1, 1, .6), hide, s*.055, 2.215, -1.08, 0, 0, -s*.12); add(o, ball(.018, .02, .02), dark, s*.088, 2.0, -1.225);
        tube(o, [s*.085,2.1,-1.13], [s*.066,1.8,-1.44], .008, strap); tube(o, [s*.066,1.8,-1.44], [s*.19,1.89,-.33], .007, strap); tube(o, [s*.3,1.5,-.03], [s*.405,1.1,-.17], .014, strap); add(o, new THREE.TorusGeometry(.065, .009, 6, 16), steel, s*.405, 1.04, -.18); }
      wrapped(.312, .358, .68, 1.62, cloth, .04); wrapped(.32, .368, .34, 1.75, leather, 0); add(o, ball(.15, .055, .25), leather, 0, 1.69, .02); add(o, ball(.15, .075, .05), leather, 0, 1.735, .25); add(o, ball(.065, .085, .05), leather, 0, 1.745, -.22);
      for (const x of [-.135, .135]) for (const z of [-.46, .66]){ const back = z > 0, up = g(), low = g(); up.position.set(x, 1.12, z); add(up, back ? ball(.12, .3, .2) : ball(.095, .26, .16), hide, 0, back ? .06 : .05, 0); taper(up, 0, -.52, back ? .115 : .088, .052, hide); add(up, ball(.056, .066, .062), hide, 0, -.52, 0); low.position.y = -.52; taper(low, 0, -.4, .046, .036, hide); add(low, ball(.045, .05, .05), mane, 0, -.42, 0); taper(low, -.42, -.52, .04, .046, mane, 0, -.03); add(low, new THREE.CylinderGeometry(.048, .066, .085, 12), hoof, 0, -.557, -.035); up.add(low); o.add(up); legs.push({up, low, p:(x < 0 ? 0 : Math.PI)+(back ? Math.PI/2 : 0)}); }
      let t = 0; o.userData.move = (d, v) => { t += d/(1.1+Math.min(3, Math.abs(v))*.35)*Math.PI; const a = Math.min(.62, .16+Math.abs(v)*.09)*(Math.abs(v) > .1 ? 1 : 0); for (const l of legs){ const s = Math.sin(t+l.p); l.up.rotation.x = s*a; l.low.rotation.x = -Math.max(0, Math.cos(t+l.p))*a*1.4; } tail.rotation.set(a*.5, 0, Math.sin(t*.5)*.08); o.userData.bob = Math.abs(v) > .1 ? Math.sin(t*2)*.035*Math.min(2, Math.abs(v)/3) : 0; }; return o; },
    fly(){ const o = g(), s = new THREE.BufferGeometry(); s.setAttribute('position', new THREE.Float32BufferAttribute([0,.35,-1.9, -4.8,.1,1.2, 0,.42,.9, 0,.35,-1.9, 0,.42,.9, 4.8,.1,1.2], 3)); s.computeVertexNormals(); add(o, s, sail, 0, 1.1, 0); tube(o, [0,1.42,-1.85], [-4.75,1.2,1.15], .035, steel); tube(o, [0,1.42,-1.85], [4.75,1.2,1.15], .035, steel); tube(o, [0,1.45,-1.8], [0,1.5,1.0], .03, steel); tube(o, [0,1.45,-.3], [-.6,-.05,-.5], .02, steel); tube(o, [0,1.45,-.3], [.6,-.05,-.5], .02, steel); tube(o, [-.6,-.05,-.5], [.6,-.05,-.5], .02, steel); o.userData.move = () => {}; return o; },
  };
}

/** c: the page's hooks (see twin/index.html). net, grid: router.mjs. */
export function createTravel(c, net, grid){
  const {THREE, S, camera, visitor} = c, make = shapes(THREE), made = {}, eye = new THREE.Vector3(), look = new THREE.Vector3();
  let turn = 0, kind = null, R = null, body = null, v = 0, head = 0, off = 0, pitch = 0, z = 0, first = false, phase = 0, follow = null, warned = 0, travelled = 0, bank = 0, roll = 0;
  const pos = c.walkPos, onKind = e => e.ranch && R.kinds.includes(net.data.kinds[e.kind]) && e.s <= c.scenario(), nameOf = k => k === 'walk' || k === 'gentle' ? 'On foot' : RIDES[k].name;
  const warn = text => { if (performance.now()-warned > 3500){ warned = performance.now(); c.say(text, 3500); } };
  const compassYaw = h => -h*Math.PI/180;
  function show(k){ if (body) body.visible = false; body = null; kind = k; R = RIDES[k] || null; if (!R) return; if (!made[k]){ made[k] = make[k](); made[k].name = 'ride-'+k; c.scene.add(made[k]); c.day.adoptAll(made[k]); } body = made[k]; body.visible = true; c.day.touch(); }
  /** Get on, where the person stands or on the nearest way this ride may use. */
  function start(k){
    if (!RIDES[k]) return false; stop(true); if (c.mode() === 'fly'){ const [x, y] = c.under(); const at = grid.safe(x, y, c.onRanch); if (!at) return false; c.startWalk(...at); } else c.leaveInside();
    let {x, y} = pos(), h = c.yaw(); R = RIDES[k];
    if (R.kinds){ const n = net.nearest(x, y, onKind, R.reach); if (!n){ c.say(`No road or track within ${R.reach} m.`); R = null; return false; } if (n.d > 12) c.say(`The ${R.name.toLowerCase()} is on the nearest track, ${Math.round(n.d)} m from where you were.`); x = n.x; y = n.y; const a = Math.atan2(-n.dx, n.dy); h = Math.abs(wrap(a-h)) < Math.PI/2 ? a : a+Math.PI;
      // Never set off with a wall right in front: the way leads on the other side too.
      const shut = q => [1, 2, 3, 4].some(d => { const u = x-Math.sin(q)*d, w = y+Math.cos(q)*d; return c.blocked(u, w) && !c.trunk(u, w); }); if (shut(h) && !shut(h+Math.PI)) h += Math.PI; c.startWalk(x, y, 0); }
    else if (k === 'ride' && !grid.at(x, y)){ const at = grid.safe(x, y, c.onRanch); if (!at) return false; [x, y] = at; c.startWalk(x, y, 0); }
    begin(k, x, y, h); c.changed(); return true;
  }
  function begin(k, x, y, h){ show(k); head = h; v = k === 'fly' ? 14 : 0; off = 0; pitch = k === 'fly' ? .12 : 0; z = c.groundAt(x, y)+(k === 'fly' ? 45 : 0); travelled = 0; roll = 0; c.setPos(x, y, z); c.setYaw(h); eye.set(0, -1e6, 0); }
  /** Travel a route by itself. pace: how many times faster than life. */
  function along(route, {speed = 1} = {}){
    stop(true); const p = route.points, d = [0]; for (let i = 1; i < p.length; i++) d.push(d[i-1]+Math.hypot(p[i][0]-p[i-1][0], p[i][1]-p[i-1][1])); if (d.at(-1) < 1) return false;
    if (c.mode() === 'fly') c.startWalk(p[0][0], p[0][1], 0); else c.leaveInside();
    follow = {route, p, d, at:0, i:1, speed}; const h = Math.atan2(-(p[1][0]-p[0][0]), p[1][1]-p[0][1]); begin(rideAt(route, 0), p[0][0], p[0][1], h); c.changed(); return true;
  }
  const legAt = (route, i) => { let l = route.legs[0]; for (const q of route.legs) if (q.from <= i) l = q; return l; }, rideAt = (route, i) => legAt(route, i)?.foot || !RIDES[route.profile] ? 'walk' : route.profile;
  function stop(quiet){ if (!kind) return; const was = kind, {x, y} = pos(); show(null); kind = null; follow = null; v = 0; if (body) body.visible = false; body = null; visitor.rotation.x = 0; visitor.rotation.z = 0;
    if (c.mode() !== 'fly'){ let at = [x, y]; if (was === 'fly' || c.blocked(x, y) || !c.onRanch(x, y)) at = grid.safe(x, y, (a, b) => c.onRanch(a, b) && !c.blocked(a, b)) || c.arrival; else for (const s of [1.6, -1.6, 2.6, -2.6]){ const a = x+Math.cos(head)*s, b = y+Math.sin(head)*s; if (was !== 'walk' && !c.blocked(a, b) && c.onRanch(a, b)){ at = [a, b]; break; } } c.startWalk(at[0], at[1], -head*180/Math.PI); }
    if (!quiet) c.changed(); }
  /** One frame. true when this moved the person, so the page does not. */
  function step(dt){
    if (!kind || c.mode() === 'fly') return false; const a = c.input(dt); let {x, y} = pos(), moved = 0;
    if (a.camera) first = !first; if (a.use || a.jump && kind !== 'fly'){ stop(); return true; }
    off = off*Math.exp(-dt*(Math.abs(a.look.dx) > 0 ? 0 : .9))-a.look.dx; pitch = Math.max(-1.1, Math.min(.9, pitch-a.look.dy));
    if (follow && (Math.abs(a.move.y) > .5 || Math.abs(a.move.x) > .5) && kind !== 'walk'){ follow = null; c.say('You have the reins now.', 2500); c.changed(); } else if (follow && kind === 'walk' && a.amount > .5){ stop(); return true; }
    if (follow){ const f = follow, slow = R ? R.follow : 1.6; v += (slow*f.speed-v)*Math.min(1, dt*1.5); f.at = Math.min(f.d.at(-1), f.at+v*dt); while (f.i < f.d.length-1 && f.d[f.i] < f.at) f.i++; const q = f.d[f.i]-f.d[f.i-1], t = q ? (f.at-f.d[f.i-1])/q : 1, A = f.p[f.i-1], B = f.p[f.i], nx = A[0]+(B[0]-A[0])*t, ny = A[1]+(B[1]-A[1])*t; moved = Math.hypot(nx-x, ny-y); x = nx; y = ny;
      let j = f.i; while (j < f.p.length-1 && f.d[j] < f.at+4+v*.6) j++; const h = Math.atan2(-(f.p[j][0]-x), f.p[j][1]-y); if (Math.hypot(f.p[j][0]-x, f.p[j][1]-y) > .3) head += wrap(h-head)*Math.min(1, dt*3.5);
      const want = rideAt(f.route, f.i-1); if (want !== kind){ const keep = follow; show(want === 'walk' ? null : want); kind = want; follow = keep; c.say(want === 'walk' ? 'The last stretch is on foot.' : `${RIDES[want].name} from here.`, 3000); c.changed(); }
      if (f.at >= f.d.at(-1)-.01){ stop(); c.arrived(f.route); return true; } }
    else if (R.air){ v = Math.max(R.min, Math.min(R.max, v+a.move.y*R.gain*dt+(a.sprint ? R.gain*dt : 0))); head -= a.move.x*R.turn*dt+a.look.dx; off = 0; bank += (a.move.x*.55-bank)*Math.min(1, dt*3); const climb = Math.sin(pitch)*v; x -= Math.sin(head)*v*Math.cos(pitch)*dt; y += Math.cos(head)*v*Math.cos(pitch)*dt; z += climb*dt; moved = v*dt;
      const [mx, my] = [Math.max(30, Math.min(c.size[0]-30, x)), Math.max(30, Math.min(c.size[1]-30, y))]; if (mx !== x || my !== y){ x = mx; y = my; head += dt*1.4; warn('The mapped land ends here.'); } let floor = -1e9; for (const s of [0, 1, 2.2]) floor = Math.max(floor, c.meshAt(Math.max(5, Math.min(c.size[0]-5, x-Math.sin(head)*v*s)), Math.max(5, Math.min(c.size[1]-5, y+Math.cos(head)*v*s)))+24-s*4); if (z < floor) z += (floor-z)*Math.min(1, dt*2.5); z = Math.max(z, c.meshAt(x, y)+9); z = Math.min(z, 1900); }
    else { const ahead = [x-Math.sin(head)*3*Math.sign(v || 1), y+Math.cos(head)*3*Math.sign(v || 1)], slope = (c.meshAt(...ahead)-c.meshAt(x, y))/3; v = pace(R, v, a.move.y*(a.sprint || kind !== 'ride' ? 1 : .55), slope, dt); head -= a.move.x*R.turn*Math.min(1, Math.abs(v)/3+(kind === 'ride' ? .4 : 0))*Math.sign(v || 1)*dt;
      let nx = x-Math.sin(head)*v*dt, ny = y+Math.cos(head)*v*dt;
      if (R.half){ const n = net.nearest(nx, ny, onKind, 40); if (!n){ v = 0; nx = x; ny = y; } else { let hit; [nx, ny, hit] = keepTo(n, nx, ny, R.half); const t = Math.atan2(-n.dx, n.dy), w = Math.abs(wrap(t-head)) < Math.PI/2 ? wrap(t-head) : wrap(t+Math.PI-head); if (Math.abs(a.move.x) < .2) head += w*Math.min(1, dt*1.6*Math.min(1, Math.abs(v)/2)); if (hit){ head += w*Math.min(1, dt*3); if (Math.abs(a.move.x) > .4 && Math.abs(v) > 1) warn(`The ${R.name.toLowerCase()} keeps to roads and tracks.`); } }
        if (c.blocked(nx, ny) && !c.trunk(nx, ny)){ v = 0; nx = x; ny = y; warn('Something is in the way.'); } }
      else { const kept = grid.kept(nx, ny) && !net.nearest(nx, ny, e => e.s <= c.scenario(), 5), closed = !grid.open(nx, ny) || !c.onRanch(nx, ny); if ((kept || closed) && !(grid.kept(x, y) && kept)){ warn(kept ? 'Conservation or wet ground: horses keep to the track here.' : 'Too steep, wet or off the ranch for a horse.'); v = Math.min(v, .6)*0; nx = x; ny = y; } else if (c.blocked(nx, ny) && !c.blocked(x, y)){ if (!c.blocked(nx, y)) ny = y; else if (!c.blocked(x, ny)) nx = x; else { nx = x; ny = y; v = 0; } } }
      moved = Math.hypot(nx-x, ny-y); x = nx; y = ny; }
    x = Math.max(5, Math.min(c.size[0]-5, x)); y = Math.max(5, Math.min(c.size[1]-5, y)); travelled += moved;
    if (!R?.air){ const g = c.groundAt(x, y); z += (g-z)*Math.min(1, dt*12); z = Math.max(g-.08, Math.min(g+.4, z)); } c.setPos(x, y, z); c.setYaw(head+off);
    const [sx, sz] = S(x, y), fx = -Math.sin(head), fy = Math.cos(head);
    if (body){ const l = kind === 'fly' ? .01 : 1.2, up = c.groundAt(x+fx*l, y+fy*l), dn = c.groundAt(x-fx*l, y-fy*l), tip = kind === 'fly' ? pitch*.7 : Math.atan2(up-dn, 2*l), side = kind === 'fly' ? -bank : kind === 'cycle' ? -(a.move.x||0)*.12 : Math.atan2(c.groundAt(x+Math.cos(head)*.8, y+Math.sin(head)*.8)-c.groundAt(x-Math.cos(head)*.8, y-Math.sin(head)*.8), 1.6); roll += (Math.max(-.5, Math.min(.5, side))-roll)*Math.min(1, dt*6);
      body.position.set(sx, z+(body.userData.bob||0), sz); body.rotation.set(Math.max(-.6, Math.min(.6, tip)), head, roll, 'YXZ'); body.userData.move(moved*Math.sign(v || 1), v);
      if (kind === 'fly'){ visitor.position.set(sx, z+R.seat[1], sz); visitor.rotation.set(0, head, 0); } else { const q = R.seat; eye.set(q[0], q[1], q[2]).applyEuler(body.rotation); visitor.position.set(sx+eye.x, z+eye.y+(body.userData.bob||0), sz+eye.z); visitor.rotation.set(0, head, 0); } turn += kind === 'cycle' ? moved/.35*Math.sign(v)*.45 : moved*1.6; c.pose(poseFor(kind, turn)); }
    else { phase += moved/stride(Math.min(5, v))*Math.PI*2; visitor.position.set(sx, z, sz); visitor.rotation.set(0, head, 0); c.pose(gait(phase, Math.min(5, v))); }
    // the view: over the shoulder of the ride, never under the ground; C goes to the rider's own eyes
    const yaw = head+off, [back, high] = R ? R.cam : [4.4, 2.5], tilt = R?.air ? pitch*.5 : pitch, h = z+(R ? R.eye : 1.6); visitor.visible = !first;
    if (first){ camera.position.set(sx, h+(kind === 'ride' ? .1 : .25), sz); look.set(sx-Math.sin(yaw)*Math.cos(tilt), camera.position.y+Math.sin(tilt), sz-Math.cos(yaw)*Math.cos(tilt)); }
    else { const bx = x+Math.sin(yaw)*back*Math.cos(tilt), by = y-Math.cos(yaw)*back*Math.cos(tilt), [ax, az] = S(bx, by), want = Math.max(z+high-Math.sin(tilt)*back, c.meshAt(Math.max(5, Math.min(c.size[0]-5, bx)), Math.max(5, Math.min(c.size[1]-5, by)))+1); const e = camera.userData.ride ||= new THREE.Vector3(1e9, 0, 0); if (Math.hypot(e.x-ax, e.z-az) > 40) e.set(ax, want, az); else { const k = c.still ? 1 : 1-Math.exp(-dt*7); e.x += (ax-e.x)*k; e.y += (want-e.y)*k; e.z += (az-e.z)*k; } camera.position.copy(e); look.set(sx-Math.sin(yaw)*4, z+1.3, sz-Math.cos(yaw)*4); }
    camera.lookAt(look); return true;
  }
  return {start, along, stop, step, nameOf, setPace(k){ if (follow) follow.speed = k; }, get kind(){ return kind; }, get following(){ return follow && {route:follow.route, at:follow.at, of:follow.d.at(-1), speed:follow.speed}; }, get speed(){ return v; }, get heading(){ return head; }, get height(){ return z; }, get travelled(){ return travelled; }};
}
