// The open world on top of the twin: routes, travel, going inside and coming back. The menu (menu-map.mjs) is its only face.
// twin/index.html calls openWorld(c) once the map is up. c holds the page's own functions; this file changes none of them.
import {openNetwork, openGrid, findRoute, PROFILES, KINDS} from './router.mjs';
import {createTravel} from './travel.mjs';

/** The words for how certain a place is. */
export const STATUS = {existing:'Existing', proposed:'Proposed, not approved', concept:'Concept, not approved'};
const VIEWS = ['existing', 'proposed', 'concept'];

const read = async f => { const r = await fetch('data/'+f); if (!r.ok) throw Error(f+' '+r.status); return r.json(); };
async function gridBytes(meta){ const b = await createImageBitmap(await (await fetch('data/'+meta.file)).blob(), {colorSpaceConversion:'none', premultiplyAlpha:'none'}), k = document.createElement('canvas'); k.width = b.width; k.height = b.height; const g = k.getContext('2d', {willReadFrequently:true}); g.drawImage(b, 0, 0); const d = g.getImageData(0, 0, b.width, b.height).data, o = new Uint8Array(b.width*b.height); for (let i = 0; i < o.length; i++) o[i] = d[i*4]; return o; }

export async function openWorld(c){
  const data = await read('open-world.json'), net = openNetwork(data), grid = openGrid(data.grid, await gridBytes(data.grid)), places = data.places.map(p => ({...p, note:`${STATUS[p.status]}${p.kind === 'structure' ? ' · '+p.id : ''}`})), byId = net.places;
  const {THREE, T, S, M} = c, last = T.scenarios.length-1, W = c.size[0], H = c.size[1];
  let route = null, chosen = null, profile = 'walk', view = c.scenario() ? 'concept' : 'existing', level = {level:'ranch', id:null}, land = null, gallery = null, pace = 1;

  // ---- three ways to see the land: what is there, what is proposed, what is imagined ----------------------------------------------
  function setView(v){ if (v !== 'existing' && !VIEWS.includes(v)) return; view = v; c.sitesOff = v === 'proposed'; travelSafe(); c.applyScenario(v === 'existing' ? 0 : last); syncView(); }
  function syncView(){ view = !c.scenario() ? 'existing' : c.sitesOff ? 'proposed' : 'concept'; }
  const shows = p => p.status === 'existing' || p.kind === 'area' || (p.status === 'concept' ? view === 'concept' : view !== 'existing') && p.s <= c.scenario();
  function need(p){ if (!shows(p)) setView(p.status === 'concept' ? 'concept' : 'proposed'); }

  // ---- finding ----------------------------------------------------------------------------------------------------------------------
  const here = () => c.mode() === 'fly' ? M2(c.under()) : c.walkPos(), M2 = ([x, y]) => ({x, y});
  function choose(id){ const p = byId.get(id); if (!p) return null; chosen = p; plan(); return p; }
  function plan(){ if (!chosen) return null; const w = c.walkPos(), from = c.mode() === 'fly' ? 'stop-1' : {x:w.x, y:w.y}; route = findRoute(net, from, chosen.id, {profile, scenario:c.scenario(), height:c.meshAt}); showRoute(); return route; }
  const building = p => T.buildings.find(b => b.id === p.id) || c.placed.find(b => b.id === p.id) || c.concepts.list.find(b => b.id === p.id);
  function clear(){ chosen = null; route = null; showRoute(); }

  // ---- going ------------------------------------------------------------------------------------------------------------------------------
  function travelSafe(){ if (travel.kind) travel.stop(true); }
  function arrive(id){ const p = byId.get(id); if (!p) return false; travelSafe(); need(p); c.cutFlight(); c.leaveInside(); let [x, y] = c.atDoor?.(id) ?? p.at; if (c.blocked(x, y)){ const at = clearSpot(x, y); if (at) [x, y] = at; } c.startWalk(x, y, p.heading ?? 0); setLevel('place', p.id); return true; }
  function clearSpot(x, y){ for (let r = .8; r < 14; r += .8) for (let a = 0; a < 16; a++){ const X = x+Math.cos(a*Math.PI/8)*r, Y = y+Math.sin(a*Math.PI/8)*r; if (c.onRanch(X, Y) && grid.open(X, Y) && !c.blocked(X, Y)) return [X, Y]; } return null; }
  function above(id){ const p = byId.get(id); if (!p) return; travelSafe(); need(p); if (c.mode() !== 'fly') c.setMode('fly'); c.flyTo(p.x, p.y); const b = building(p); if (b) b.site ? c.inspectSite(b) : c.inspectBuilding(b); setLevel('place', p.id); }
  function goInside(id){ const p = byId.get(id), b = p && building(p); if (!b || !p.enter) return false; need(p); travelSafe(); setLevel('place', p.id); c.cutFlight(); if (b.floors && c.enterHere){ c.enterHere(b); return true; } c.enterBuilding(b); return c.inside() === b; }
  function takeMe(){ if (!route && !plan()) return false; const r = route; need(byId.get(r.to)); if (!travel.along(r, {speed:pace})) return arrive(r.to); setLevel('ranch', null); return true; }
  function guide(){ if (!route) return; const r = route; need(byId.get(r.to)); if (c.mode() === 'fly'){ const a = r.points[0], b = r.points[Math.min(2, r.points.length-1)]; let at = [a[0], a[1]]; if (c.blocked(...at)) at = clearSpot(...at) || at; c.startWalk(at[0], at[1], Math.atan2(b[0]-a[0], b[1]-a[1])*180/Math.PI); } if (r.profile in {drive:1, cycle:1, ride:1} && !travel.kind) travel.start(r.profile); }
  const travel = createTravel({...pick(c, ['THREE', 'S', 'scene', 'camera', 'visitor', 'day', 'size', 'still', 'arrival', 'meshAt', 'groundAt', 'blocked', 'trunk', 'onRanch', 'mode', 'scenario', 'startWalk', 'say', 'yaw', 'setYaw', 'walkPos', 'setPos', 'pose', 'input', 'leaveInside', 'under', 'rig', 'floor', 'solid', 'leafy']), groundAt:(x, y) => c.groundAt(x, y).z, changed, arrived:r => { const p = byId.get(r.to); route = null; showRoute(); c.say(`You have arrived: ${p.name}`, 5000); setLevel('place', p.id); }}, net, grid);
  const fromAir = () => c.fromAbove?.() ?? c.mode() === 'fly';   // seen from above: the first view, or the new menu's map while the walk waits
  function changed(){ document.body.classList.toggle('ow-riding', !!travel.kind); }

  // ---- what the menu's goal line reads: how far along the route the traveller is -----------------------------------------------------------
  let progress = null;
  function onRoute(){ if (!route) return null; const p = c.walkPos(), q = route.points; let best = 1e9, k = 0, along = 0, run = 0; for (let i = 1; i < q.length; i++){ const dx = q[i][0]-q[i-1][0], dy = q[i][1]-q[i-1][1], l = dx*dx+dy*dy, t = l ? Math.max(0, Math.min(1, ((p.x-q[i-1][0])*dx+(p.y-q[i-1][1])*dy)/l)) : 0, d = Math.hypot(p.x-q[i-1][0]-dx*t, p.y-q[i-1][1]-dy*t), L = Math.sqrt(l); if (d < best){ best = d; k = i; along = run+L*t; } run += L; }
    let leg = 0; route.legs.forEach((l, i) => { if (l.from < k) leg = i; }); return {off:best, i:k, left:run-along, leg}; }
  function tick(now){ const inside = c.inside();
    if (inside && level.level !== 'inside') setLevel('inside', inside.id); else if (!inside && level.level === 'inside') setLevel('place', level.id);
    syncView(); if (route && painted !== fromAir()) showRoute(); if (c.mode() === 'fly' && travel.kind) { travel.stop(true); changed(); }
    if (gallery?.open) return; const f = travel.following; arrows();
    if (route && c.mode() !== 'fly' && travel.kind !== 'fly'){ progress = onRoute(); if (!f && progress.off > 60 && !inside){ const to = route.to; route = findRoute(net, {x:c.walkPos().x, y:c.walkPos().y}, to, {profile:route.profile, scenario:c.scenario(), height:c.meshAt}); showRoute(); return; }
      if (!f && progress.left < 5 && progress.off < 6){ const p = byId.get(route.to); if (travel.kind && travel.kind !== 'fly' && travel.speed > .5) return; route = null; showRoute(); c.say(`You have arrived: ${p.name}`, 5000); setLevel('place', p.id); return; } } }

  // ---- the route on the ground and on the maps -------------------------------------------------------------------------------------------------
  const G = 'Open world'; const add = (id, name, col, draw, on = false) => { if (c.LMAP[id]) return; const l = {g:G, id, name, col, on, draw}; c.LAYERS.push(l); c.LMAP[id] = l; };
  add('ow_ways', 'Ways across the ranch: existing', '#ffe2b0', f => { if (f.s > c.scenario()) return; c.line(f, {stroke:'rgba(50,34,18,.7)', lw:4.4}); c.line(f, {stroke:f.k === 'track' ? '#ffd9a0' : f.k === 'drive' || f.k === 'path' ? '#ff9ed8' : '#ffffff', lw:2.3}); });
  add('ow_candidates', 'Possible old tracks (lidar, not verified)', '#c49bff', f => c.line(f, {stroke:'rgba(196,155,255,.95)', lw:2.4, dash:[3,6]})); add('ow_nhd', 'Streams that run part of the year (USGS)', '#46b4ff', f => c.line(f, {stroke:/^inter/.test(f.p.kind) ? 'rgba(70,180,255,.95)' : 'rgba(130,200,240,.7)', lw:/^inter/.test(f.p.kind) ? 2.8 : 1.4, dash:/^inter/.test(f.p.kind) ? [] : [5,4]}));
  add('ow_cliffs', 'Faces steeper than 45° (lidar)', '#d8b48a', f => c.poly(f, {fill:'rgba(216,150,90,.6)', stroke:'rgba(110,60,20,.9)', lw:.8})); add('ow_gullies', 'Gullies cut over 1 m deep (lidar)', '#e0567a', f => c.line(f, {stroke:'rgba(224,86,122,.85)', lw:1.4}));
  c.L.ow_ways = net.edges.filter(e => e.ranch && KINDS[e.kind] !== 'cross-country').map(e => ({g:'line', s:e.s, k:KINDS[e.kind], c:[Array.from({length:e.n}, (_, i) => [e.p[i*2], e.p[i*2+1]])]}));
  c.LMAP.ow_ways.name = 'Ways across the ranch (pink: proposed)';
  const routeLayer = {g:G, id:'ow_route', name:'Route', on:false, draw:f => { if (!fromAir()) return; c.line(f, {stroke:'rgba(20,16,4,.75)', lw:8}); c.line(f, {stroke:'#ffd34a', lw:4.6}); }}; c.LAYERS.push(routeLayer); c.LMAP.ow_route = routeLayer;
  async function loadLand(){ if (land) return land; land = read('open-world-land.json').then(d => { c.L.ow_candidates = d.layers.candidates; c.L.ow_nhd = d.layers.nhd; c.L.ow_cliffs = d.layers.cliffs; c.L.ow_gullies = d.layers.gullies; rocks(d.layers.rocks); c.redrawOverlay(); return d; }).catch(e => { land = null; console.warn('land features:', e.message); }); return land; }
  // on foot the arrows show the way and the ground keeps its own colour; the line is painted on the land only for the view from the air
  let painted = null;
  function showRoute(){ routeLayer.on = !!route; c.L.ow_route = route ? [{g:'line', c:[route.points]}] : []; painted = fromAir(); c.redrawOverlay(); arrowMesh.count = 0; }
  const chevron = new THREE.BufferGeometry(); chevron.setAttribute('position', new THREE.Float32BufferAttribute([0,0,-.7, .55,0,.35, 0,0,.05, 0,0,-.7, 0,0,.05, -.55,0,.35], 3)); chevron.computeVertexNormals();
  const arrowMesh = new THREE.InstancedMesh(chevron, new THREE.MeshBasicMaterial({color:'#ffd34a', side:THREE.DoubleSide, transparent:true, opacity:.9, polygonOffset:true, polygonOffsetFactor:-4}), 48); arrowMesh.count = 0; arrowMesh.frustumCulled = false; arrowMesh.name = 'route-arrows'; arrowMesh.raycast = () => {}; c.scene.add(arrowMesh); const m4 = new THREE.Matrix4(), qt = new THREE.Quaternion(), e3 = new THREE.Euler(), v3 = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  function arrows(){ if (!route || c.mode() === 'fly' || c.inside()){ arrowMesh.count = 0; return; } const at = onRoute(), q = route.points; let i = at.i, n = 0, left = 4, p = c.walkPos(), a = [p.x, p.y]; { const A = q[i-1], B = q[i], dx = B[0]-A[0], dy = B[1]-A[1], l = dx*dx+dy*dy || 1, t = Math.max(0, Math.min(1, ((p.x-A[0])*dx+(p.y-A[1])*dy)/l)); a = [A[0]+dx*t, A[1]+dy*t]; }
    while (i < q.length && n < 48){ const b = q[i], d = Math.hypot(b[0]-a[0], b[1]-a[1]); if (d < left){ left -= d; a = b; i++; continue; } const t = left/d, x = a[0]+(b[0]-a[0])*t, y = a[1]+(b[1]-a[1])*t, h = Math.atan2(-(b[0]-a[0]), b[1]-a[1]), z = c.groundAt(x, y).z, rise = (c.groundAt(x-Math.sin(h)*.7, y+Math.cos(h)*.7).z-c.groundAt(x+Math.sin(h)*.7, y-Math.cos(h)*.7).z)/1.4, [sx, sz] = S(x, y); m4.compose(v3.set(sx, z+.14, sz), qt.setFromEuler(e3.set(Math.atan(rise), h, 0, 'YXZ')), one); arrowMesh.setMatrixAt(n++, m4); a = [x, y]; left = 6; }
    arrowMesh.count = n; arrowMesh.instanceMatrix.needsUpdate = true; }

  // ---- rock: the ground already has the shape of each outcrop the lidar measured; half-buried stones, drawn by hand, show what it is ------------
  function rocks(rows){ const cap = c.phone ? 260 : 1100, reach = c.phone ? 130 : 300, EACH = 11, geo = new THREE.IcosahedronGeometry(1, 1), p = geo.attributes.position; for (let i = 0; i < p.count; i++){ const k = .74+.4*Math.abs(Math.sin(p.getX(i)*7.1+p.getY(i)*11.3+p.getZ(i)*5.7)); p.setXYZ(i, p.getX(i)*k, p.getY(i)*k, p.getZ(i)*k); } geo.computeVertexNormals();
    const mesh = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({color:'#ffffff', roughness:1, flatShading:true}), cap), tone = new THREE.Color(), size = new THREE.Vector3(); mesh.setColorAt(0, tone); mesh.count = 0; mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; mesh.name = 'rocks'; mesh.raycast = () => {}; c.day.adoptAll(mesh); c.scene.add(mesh); let ex = 1e9, ez = 1e9, t = 0, set = '';
    const chance = (r, i) => { const v = Math.sin(r[0]*12.9898+r[1]*78.233+i*37.719)*43758.5453; return v-Math.floor(v); };
    drawRocks = now => { const [x, y] = M(c.camera.position.x, c.camera.position.z); if (Math.hypot(x-ex, y-ez) < 40 && now-t < 4000) return; ex = x; ez = y; t = now; const near = []; for (const r of rows){ const d = Math.hypot(r[0]-x, r[1]-y); if (d < reach) near.push([d, r]); } near.sort((a, b) => a[0]-b[0]); let n = 0, sum = '';
      for (const [, r] of near.slice(0, Math.floor(cap/EACH))) for (let i = 0; i < EACH; i++){ const a = chance(r, i)*6.283, q = Math.sqrt(chance(r, i+20))*r[2]*.85, X = r[0]+Math.cos(a)*q, Y = r[1]+Math.sin(a)*q, k = .14+.5*chance(r, i+40)**2*Math.min(1.3, r[3]), z = c.meshAt(X, Y), [sx, sz] = S(X, Y); m4.compose(v3.set(sx, z-k*.1, sz), qt.setFromEuler(e3.set(chance(r, i+60)*6.283, a*3, chance(r, i+80)*.5)), size.set(k*1.15, k*.8, k)); mesh.setMatrixAt(n, m4); mesh.setColorAt(n++, tone.setHSL(.09+.02*chance(r, i+90), .45, .085+.07*chance(r, i+70))); if (!i) sum += z.toFixed(1)+r[0]; }
      if (sum !== set){ set = sum; mesh.count = n; mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true; c.day.touch(); } }; }
  let drawRocks = () => {};

  // ---- the journey: globe, ranch, place, inside, and back again -----------------------------------------------------------------------------------------
  const DEPTH = {ranch:0, place:1, inside:2, gallery:1}; let depth = 0, quiet = 0;
  function setLevel(l, id, silent){ if (level.level === l && level.id === id) return; const was = DEPTH[level.level]; level = {level:l, id}; if (silent) return; const d = DEPTH[l], state = {ow:level}; try { if (d > was){ history.pushState(state, ''); depth++; } else if (d < was && depth > 0){ quiet++; depth--; history.back(); } else history.replaceState(state, ''); } catch { /* a page without history still works */ } }
  /** Goes up or down to a step of the journey. */
  function goLevel(to, silent = false){ if (gallery?.open && to.level !== 'gallery') gallery.leave(); travelSafe(); if (to.level === 'inside'){ const b = T.buildings.find(b => b.id === to.id); if (b && c.inside() !== b) goInside(to.id); }
    else if (to.level === 'place'){ if (c.inside()) c.exitBuilding(); else if (level.id !== to.id || c.mode() === 'fly') arrive(to.id); } else if (to.level === 'gallery') return void openGallery(); else { c.leaveInside(); c.cutFlight(); if (c.mode() !== 'fly') c.setMode('fly'); c.flyTo(W/2+400, H/2+250); } setLevel(to.level, to.id, silent); changed(); }
  addEventListener('popstate', e => { if (quiet){ quiet--; return; } depth = Math.max(0, depth-1); goLevel(e.state?.ow || {level:'ranch', id:null}, true); });
  /** From the globe: a short descent to the ranch. */
  function descend(){ if (c.still || c.mode() !== 'fly') return; const t = c.fly.target.clone(), p = c.camera.position.clone(), t0 = performance.now(), from = new THREE.Vector3(t.x, 13500, t.z+3000); let live = true; const stop = () => { live = false; }; c.fly.addEventListener('start', stop); c.fly.enableDamping = false;
    const go = now => { const k = Math.min(1, (now-t0)/3600), e = 1-Math.pow(1-k, 3); if (live && c.mode() === 'fly'){ c.camera.position.lerpVectors(from, p, e); c.fly.update(); if (k < 1) return void requestAnimationFrame(go); } c.fly.enableDamping = true; c.fly.removeEventListener('start', stop); }; requestAnimationFrame(go); }

  // ---- gallery ---------------------------------------------------------------------------------------------------------------------------------------------
  async function openGallery(id){ try { if (!gallery){ const [m, d] = await Promise.all([import('./gallery.mjs'), read('open-world-gallery.json')]); gallery = m.createGallery({...pick(c, ['THREE', 'camera', 'renderer', 'day', 'input', 'resetInput', 'mode', 'play']), exhibit(){}}, d); gallery.data = d; } travelSafe(); gallery.enter(id); setLevel('gallery', null); } catch (e){ c.say('The gallery could not open.'); console.warn('gallery:', e.message); } }
  /** The map opens over the land, so the gallery is left first; you stand where you stood. */
  function quitGallery(){ if (!gallery?.open) return; gallery.leave(); setLevel('ranch', null); }
  function closeGallery(){ gallery?.leave(); goLevel({level:'ranch', id:null}); }
  function galleryList(){ const d = gallery.data.designs, i = (d.findIndex(x => x.id === gallery.near?.id)+1)%d.length; gallery.enter(d[i].id); }

  setInterval(() => { if (!document.hidden && !c.studying()) tick(); }, 250);
  syncView(); const idle = globalThis.requestIdleCallback || (f => setTimeout(f, 1200)); idle(() => { if (!c.compact) void loadLand(); }, {timeout:6000});
  if (new URLSearchParams(location.search).get('from') === 'globe') descend();
  return {clear, placeName:id => byId.get(id)?.name, nextDesign:galleryList, ride:dt => travel.step(dt), gallery:(now, rest) => { drawRocks(now); return !rest && gallery?.frame(now) || false; }, travel, net, grid, places:data.places, choose, plan, takeMe, guide, arrive, above, goInside, setView, openGallery, closeGallery, quitGallery, goLevel, loadLand, get view(){ return view; }, get route(){ return route; }, get level(){ return level; }, get progress(){ return progress; }, get exhibits(){ return gallery; }, set profile(v){ if (PROFILES[v]) profile = v; }, set pace(v){ pace = v; }};
}
const pick = (o, keys) => Object.fromEntries(keys.map(k => [k, o[k]]));
