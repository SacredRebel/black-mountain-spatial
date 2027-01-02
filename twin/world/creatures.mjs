// The animals of the map: the shared kit (twin/animals, the same files as in Lemuria Worlds) with this map's ground, and the list of who lives where
// (twin/data/animals.json). Part of the Vision, a concept. Without the list, the kit or a body file the map runs on as before.
// One switch: "on" in the list, for everybody. ?animals=off or ?animals=on decides for one look.
import {createAnimals} from '../animals/index.mjs';
import {KEY} from '../animals/trust.mjs';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';

const BY_MODEL = 4, CELL = 16, WATER = .12;   // metres kept from a placed building: its steps and planted bank; squares the trees are sorted into; how high nature.mjs draws the pond over its bed

/** Whether the animals are there: the list's own word, unless the address says otherwise. */
export const wanted = (list, search = globalThis.location?.search ?? '') => { const v = new URLSearchParams(search).get('animals'); return v === 'on' || (v !== 'off' && list?.on === true); };

/** The trees of nature.mjs as a question: does a stem stand at x, y? Sorted once, so that animals far apart do not search them all. */
export function stems(land, cell = CELL){ const t = land?.trees, by = new Map(); if (!t) return () => false;
  for (let i = 0; i < t.n; i++) if (t.k[i] !== 2){ const k = Math.floor(t.x[i]/cell)*1e5+Math.floor(t.y[i]/cell); let l = by.get(k); if (!l) by.set(k, l = []); l.push(i); }
  return (x, y) => { const a = Math.floor(x/cell), b = Math.floor(y/cell); for (let i = a-1; i <= a+1; i++) for (let j = b-1; j <= b+1; j++) for (const n of by.get(i*1e5+j) ?? []) if (!land.isHidden(n) && Math.hypot(t.x[n]-x, t.y[n]-y) < .25+t.h[n]*.022) return true; return false; }; }

/** A hen house of boards on four legs, its door and ladder to the south. */
function henHouse(THREE, {at:[x, y], turn = 0}, c){
  const g = new THREE.Group(), boards = new THREE.MeshLambertMaterial({color:'#a9835a'}), roof = new THREE.MeshLambertMaterial({color:'#6d4a3a'}), dark = new THREE.MeshLambertMaterial({color:'#2a2019'});
  const box = (w, h, d, X, Y, Z, m, rx = 0, rz = 0) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(X, Y, Z); o.rotation.set(rx, 0, rz); g.add(o); };
  for (const X of [-1, 1]) for (const Z of [-.65, .65]) box(.12, 1.5, .12, X, -.25, Z, roof);   // the legs go well into the ground: it may slope
  box(2.3, 1.05, 1.6, 0, 1.02, 0, boards); for (let i = -4; i <= 4; i++) box(.03, 1.05, 1.63, i*.26, 1.02, 0, roof); box(2.3, .36, .9, 0, 1.66, 0, boards);
  for (const s of [-1, 1]) box(2.7, .06, 1.15, 0, 1.78, s*.5, roof, s*.5); box(.46, .55, .05, 0, .8, .82, dark); box(.42, .04, 1.25, 0, .27, 1.38, boards, .45); for (let i = 0; i < 5; i++) box(.42, .05, .04, 0, .06+i*.11, 1.84-i*.23, roof, .45);
  const [sx, sz] = c.S(x, y); g.position.set(sx, c.height(x, y), sz); g.rotation.y = turn; g.name = 'hen house'; c.day.adoptAll(g); return g; }

/** -> {step(dt, on), solid(x, y), bare(x, y), act, near, animals, world} or null when they are switched off. c: what the map hands in, see its last lines. */
export async function openCreatures(c){
  const list = await (await fetch(new URL('../data/animals.json', import.meta.url))).json(); if (!wanted(list)) return null;
  const root = new c.THREE.Group(), houses = list.houses ?? []; root.name = 'animals'; root.visible = false; c.scene.add(root); for (const h of houses) root.add(henHouse(c.THREE, h, c));
  const files = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), lasting = {}; let act = null, known = '', looked = 0, stem = null, shown = false, broken = false;
  // a body is given the map's light and made ready before it is first drawn
  const loader = {async loadAsync(url){ const g = await files.loadAsync(url); c.day.adoptAll(g.scene, {cast:false}); await c.prepare(g.scene); return g; }};
  const byModel = (x, y) => lasting.models.some(b => { const r = b.model.w+b.model.d; if (Math.abs(x-b.x) > r || Math.abs(y-b.y) > r) return false; const [u, v] = c.local(b, x, y); return Math.abs(u) < b.model.w/2+BY_MODEL && Math.abs(v) < b.model.d/2+BY_MODEL; });
  const byHouse = (x, y) => houses.some(({at}) => Math.hypot(x-at[0], y-at[1]) < 1.7);
  const world = {height:(x, y) => c.height(x, y)+(c.inPond(x, y) ? WATER : 0), open:c.onLand, water:c.inPond, busy:c.busy, solid:(x, y) => byHouse(x, y) || c.closed(x, y) || stem(x, y) || byModel(x, y),
    player:() => c.walkPos(), hour:() => c.day.hour, seen:(x, y) => { const p = c.walkPos(); return Math.hypot(x-p.x, y-p.y) < 165; },
    place(o, x, y, h){ const [sx, sz] = c.S(x, y); o.position.set(sx, h, sz); }, prompt:o => { act = o; },
    play:m => c.play({id:m, name:'', once:true, ...(m === 'kneel' ? {kit:m} : {file:'act-'+(m === 'wave' ? 'two_hand_wave' : m)})}),
    keep:{load:() => { try { return localStorage.getItem(KEY); } catch { return null; } }, save:t => { try { localStorage.setItem(KEY, t); } catch { /* storage blocked: it lasts for this page */ } }}};
  const kit = createAnimals({list, world, scene:root, base:new URL('../assets/animals/', import.meta.url).href, small:c.phone, loader});
  return {world, get act(){ return shown ? act : null; }, get near(){ return kit.near; }, get animals(){ return kit.animals; }, solid:(x, y) => shown && (kit.solid(x, y) || byHouse(x, y)),
    /** The yard the hens have scratched bare: no grass grows there, nor in the pond, so that they and the ducks are seen. */
    bare:(x, y) => shown && (c.inPond(x, y) || houses.some(({yard}) => { if (!yard) return false; const X = x-yard.at[0], Y = y-yard.at[1]; return Math.hypot(X, Y) < yard.r*(1+.1*Math.sin(5*Math.atan2(Y, X))); })),
    /** One frame on foot or riding. on: the Vision is shown and nobody is indoors. A fault in here hides the animals, never stops the map. */
    step(dt, on){ on &&= !broken; if (shown !== on){ root.visible = shown = on; c.regrass(); } if (!on) return;
      if ((looked -= dt) < 0){ looked = 1; const land = c.trees(), models = c.models(), now = `${models.length}|${!!land}`; if (now !== known){ known = now; lasting.models = models; stem = stems(land); kit.changed(); } }   // another building or the trees arrived
      try { kit.step(dt); } catch (e){ broken = true; console.warn('animals: switched off,', e.message); } } };
}
