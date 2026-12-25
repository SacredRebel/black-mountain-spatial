// The opening wave: when it plays, that it ends whatever the loading takes, and that it lies exactly on the first picture of the map.
import test from 'node:test'; import assert from 'node:assert/strict'; import {readFileSync} from 'node:fs';
import {howToOpen, openWave} from '../twin/wave.mjs'; import {DRAW, RUN, course, groundUnder, stand} from '../twin/wave-light.mjs';
const near = (a, b, e = 1e-6) => assert.ok(Math.abs(a-b) <= e, `${a} is not ${b}`);

test('it plays once per visit, at the start only, and calmly for who asked for less motion', () => {
  assert.equal(howToOpen({}), 'wave'); assert.equal(howToOpen({still:true}), 'calm'); assert.equal(howToOpen({seen:true}), null); assert.equal(howToOpen({search:'?wave=1', seen:true}), 'wave'); assert.equal(howToOpen({search:'?wave=0'}), null);
  for (const q of ['building=b032', 'place=x', 'portal=x', 'walk=1', 'map-object=b001', 'open=places']) assert.equal(howToOpen({search:'?'+q}), null, q); assert.equal(howToOpen({search:'?quality=light&from=globe'}), 'wave');
});
test('the page asks the same question before anything is loaded', () => {
  const rule = /if\(!(\/\[\?&\].*?\/)\.test\(location\.search\)/.exec(readFileSync(new URL('../twin/index.html', import.meta.url), 'utf8'))[1], re = new RegExp(rule.slice(1, -1));
  for (const q of ['building=b', 'enter=1', 'place=x', 'portal=x', 'walk=1', 'welcome=1', 'destination=x', 'community=x', 'open=x', 'kind=x', 'worlds=x', 'map-object=x', 'quality=light', 'wave=1', '']) assert.equal(re.test('?'+q), !howToOpen({search:'?'+q}), q);
});
test('it waits as long as the land takes, and is over soon after it is there', () => {
  for (const t of [1, 5, 60, 600]){ const c = course(t, null, null); assert.equal(c.q, 0); assert.ok(!c.done); assert.ok(course(t+9, t, null).q < .26, 'it holds back until the picture is there'); }
  for (const near of [0, .5, 2, 3, 9, 90]) for (const draw of [0, .4, 1.5, 20]){ const open = near+draw, end = course(open+.46+RUN, near, open); assert.ok(end.done && end.glow === 0, `${near} ${open}`); assert.equal(course(near+.46, near, null).flower, 1); let last = null;
    for (let t = Math.max(0, near-.1); t < open+3; t += 1/60){ const c = course(t, t < near ? null : near, t < open ? null : open); if (last) assert.ok(c.flower >= last.flower-1e-9 && c.q >= last.q-1e-9 && c.flower-last.flower < .12 && c.q-last.q < .02, 'no jump at '+t); last = c; } }
  assert.ok(DRAW < 4);
});
test('its last picture is seen from the very place of the first picture of the land', () => {
  const eye = [1600, 2000, 2400]; for (const aspect of [.46, 1.8]){ const c = stand({eye}, 1, aspect); c.eye.forEach((v, i) => near(v, eye[i], 1e-9)); near(c.x[1], 0); near(c.x[0]*c.z[0]+c.x[2]*c.z[2], 0); near(Math.hypot(...c.y), 1); assert.ok(c.y[1] > 0); assert.ok(stand({eye}, 0, aspect).eye[1] > 1300); }
});
test('the ground under the screen is the measured one: the middle is the heart, a hill is met before the plain behind it', () => {
  const nx = 200, ny = 200, H = new Uint16Array(nx*ny), land = {H, nx, ny, x0:0, ytop:1990, step:10, zmin:0, range:1000, cx:1000, cy:1000}, cam = stand({eye:[0, 500, 800]}, 1, 1), look = () => groundUnder(land, [0, 0, 0], cam, .5, 1, 41, 41), mid = 20*41+20, flat = look();
  near(flat[mid*4], 0, 8); near(flat[mid*4+1], 0, 8); assert.ok(flat[(30*41+20)*4+1] < -100, 'further up the screen is further north');
  for (let i = 0; i < ny; i++) for (let j = 0; j < nx; j++) if (i > 80 && i < 95) H[i*nx+j] = 13107; const hill = look(); assert.ok(Math.max(...hill.filter((_, i) => i%4 === 2)) > 150); assert.ok([...hill].every(Number.isFinite));
});

test('ended before the menu has begun to load, it still lets the menu appear', async () => {
  const names = new Set(['waving']), later = [], node = () => ({style:{}, classList:{add(){}, remove(){}, contains:() => false}, querySelector:() => ({}), remove(){}, append(){}, opacity:1});   // no transferControlToOffscreen: the light cannot start
  const put = {document:{documentElement:{classList:{add:n => names.add(n), remove:n => names.delete(n), contains:n => names.has(n)}}, createElement:node, body:node(), getElementById:node}, window:{}, location:{search:''}, matchMedia:() => ({matches:false}), getComputedStyle:() => ({}), innerWidth:390, innerHeight:664, addEventListener:(k, f) => k === 'DOMContentLoaded' && later.push(f), removeEventListener(){}};
  const had = Object.fromEntries(Object.keys(put).map(k => [k, Object.getOwnPropertyDescriptor(globalThis, k)])); for (const k in put) Object.defineProperty(globalThis, k, {value:put[k], configurable:true, writable:true});
  try {
    openWave(); await new Promise(r => setTimeout(r)); assert.ok(names.has('waving'));
    put.window.__menuUp = Promise.resolve({overLand(){}, menu:{root:{focus(){}}}}); later.forEach(f => f()); await new Promise(r => setTimeout(r, 20)); assert.ok(!names.has('waving'), 'the start would never be seen');
  } finally { for (const k in put) had[k] ? Object.defineProperty(globalThis, k, had[k]) : delete globalThis[k]; }
});
