// Going in and out of a building never turns the view (rule: only the player turns it). Runs the page's own walking code, from
// twin/index.html, over every enterable building of twin.json, one at a time on flat ground. No GPU or browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as motion from '../twin/walk-motion.mjs';
import * as play from '../twin/play/index.mjs';
import { createWalker } from '../twin/walk-kit.mjs';

const read = p => readFileSync(new URL(p, import.meta.url), 'utf8').replace(/\r\n/g, '\n'), source = read('../twin/index.html');
const twin = JSON.parse(read('../twin/data/twin.json')).buildings.filter(b => b.enterable);
const extract = name => { const i = source.indexOf(`function ${name}(`); assert.ok(i >= 0, name); const line = source.slice(i, source.indexOf('\n', i)); return line.trimEnd().endsWith('}') ? line : source.slice(i, source.indexOf('\n}', i) + 2); };
const page = ['local', 'blocked', 'groundAt', 'stopped', 'plan', 'camSolid', 'enterBuilding', 'exitBuilding', 'stepWalk', 'doorAt', 'beside'].map(extract).join('\n');
const walkerLine = source.match(/^const footfall=.*\nconst walker=.*$/m)[0], isDoor = source.match(/^const isDoor = .*$/m)[0], names = { ...motion, ...play, createWalker };
const world = new Function('kit', 'b', 'OLD_WALKER', `const {${Object.keys(names).join(',')}} = kit;
  const keys = {}, off = () => false, none = () => {}, el = { style: {}, classList: { add: none }, textContent: '' }, $ = () => el, document = {}, performance = { now: () => clock };
  let clock = 1e6, yaw = 0, pitch = 0, syaw = 0, spitch = 0, face = 0, phase = 0, speed = 0, dip = 0, fovNow = 55, routeYaw = null, duskV = 0, lastHere = 1e12, seated = false;
  let mode = 'walk', inside = null, floorN = 0, nearDoor = null, guide = null, studies = null, walkPos = { x: 0, y: 0, z: 0 }, door = [0, 0, 0, -1], seen = 0, scenIdx = 2;
  const input = createInput({ target: {} }), play = input, body = createMover(), rig = createRig(), vel = { x: 0, y: 0 }, still = false, mobile = false, EYE = 1.62, SITED = [], L = {}, TR = { width: 1e5, height: 1e5 };
  const placed = [], WALKED = [], ownInside = () => null, sited = () => [], sitedAt = () => undefined, aside = () => 0, dropAt = () => undefined, readShapes = none, settle = none; let stood = null;
  const T = { buildings: [b] }, inScen = () => true, bench = { solid: off, roofed: off, has: off, surface: () => undefined, root: { visible: false } }, trunk = off, inPond = off, gate = { solid: off }, onDrive = off, meshAt = () => 0, underfoot = meshAt, ranchHas = () => true;
  const S = (x, y) => [x, -y], M = (x, z) => [x, -z], sceneFloor = () => 0, lookAt3 = { set: (...p) => p }, fwd = {}, sound = { step: none }, say = none, pose = none, horses = null, creatures = null, visitor = { position: { set: none }, rotation: {}, userData: {} };
  const camera = { aspect: 1.6, position: { set: (...p) => { camera.at = p; } }, updateProjectionMatrix: none, lookAt: p => { seen = Math.atan2(camera.at[0] - p[0], camera.at[2] - p[2]); } };
  const endPreview = none, resetInput = () => input.reset(), clearDoor = () => { nearDoor = null; }, hide = none, renderFloor = none, inspectBuilding = none, guideObject = none, setMode = m => { mode = m; }, setStroll = none, drawAll = none;
  ${isDoor}\n${page}
  ${walkerLine}
  b.g = { add: none }; b.det = {}; b.plan = plan(b);
  return { get seen() { return seen; }, get inside() { return inside === b; }, get at() { return local(b, walkPos.x, walkPos.y); }, vel, /** the way the body is sent: against a wall the kit's body stands still, so its speed says nothing */ get way() { return walker ? walker.mover.aim - Math.PI : Math.atan2(-vel.x, vel.y); }, keys: input.keys, press: a => input.press(a), leave: () => exitBuilding(), set mode(m) { mode = m; },
    step(n = 1) { while (n--) { clock += 1000 / 30; stepWalk(1 / 30); } },
    put(u, v, y) { const c = Math.cos(b.rot), s = Math.sin(b.rot); input.reset(); inside = null; walkPos = { x: b.x + u * c - v * s, y: b.y + u * s + v * c, z: 0 }; yaw = syaw = face = y; vel.x = vel.y = 0; snapRig(rig); this.step(30); },
    look(y) { yaw = y; this.step(60); } };`);
const deg = (a, b) => Math.abs(motion.wrap(a - b)) * 180 / Math.PI, LIMIT = 5, make = (b, old) => world(names, { ...b, x: 5e4, y: 5e4, pad_z: 0 }, old);
/** Runs n frames and returns the most the drawn view turned from where it was. */
const turned = (w, n, stop = () => false) => { const from = w.seen; let most = 0; for (let i = 0; i < n && !stop(); i++) { w.step(); most = Math.max(most, deg(w.seen, from)); } return most; };
/** Forward goes where the camera looks and right goes right. */
const axes = (w, what) => { for (const [key, turn] of [['KeyW', 0], ['KeyD', -Math.PI / 2]]) { w.keys[key] = true; w.step(12); w.keys[key] = false; assert.ok(deg(w.way, w.seen + turn) < LIMIT, `${what}: ${key}`); w.step(24); } };
const outsideDoor = b => b.round ? [0, .25, .5, .75].map(q => [Math.sin(q * 2 * Math.PI) * (b.w / 2 + 2), -Math.cos(q * 2 * Math.PI) * (b.w / 2 + 2), q * 2 * Math.PI]) : [[0, -b.d / 2 - 2, 0], [1.5, -b.d / 2 - 2, 0]];
const bad = [], check = (ok, what) => { if (!ok) bad.push(what); }, report = () => { const n = bad.length, some = bad.splice(0).slice(0, 6); assert.equal(n, 0, `${n} times, such as ${some.join('; ')}`); };

test('there are buildings to go into, square, round and open-sided', () => { assert.ok(twin.length > 100 && twin.some(b => b.round) && twin.some(b => b.open_sides)); });

for (const [old, name] of [[false, 'the movement kit: '], [true, 'the old walker: ']]) {
test(name + 'E or the prompt, then E or Step outside: the view stays, and you come out where you went in', () => {
  for (const b of twin) { const w = make(b, old); for (const [u, v, side] of outsideDoor(b)) for (const turn of [0, 1, Math.PI, -2]) {
    const what = `${b.id} ${b.type} side ${side.toFixed(1)} heading ${turn.toFixed(1)}`; w.put(u, v, b.rot + side + turn); w.press('use'); const a = turned(w, 40);
    check(w.inside, what + ' not inside'); check(a <= LIMIT, `${what} in ${a.toFixed(0)}°`); axes(w, what + ' inside'); if (!w.inside) continue;
    w.look(b.rot + side + turn + 2.5); const by = turn > 0; if (by) w.press('use'); else w.leave(); const c = turned(w, 40), [x, y] = w.at;
    check(!w.inside, what + ' not outside'); check(c <= LIMIT, `${what} out ${c.toFixed(0)}°`); check(Math.hypot(x - u, y - v) < 3, `${what} came out ${Math.hypot(x - u, y - v).toFixed(0)} m away`); axes(w, what + ' outside'); } }
  report();
});

test(name + 'walking through the opening and back, straight and at a slant: the view stays', () => {
  for (const b of twin) { const w = make(b, old), back = b.round ? Math.PI : 0, f = b.round ? b.w / 2 : b.d / 2;   // the round temple's opening is on its far side
    for (const side of [null, 'KeyA']) { const slant = side ? Math.PI / 4 : 0, what = `${b.id} ${b.type}${side ? ' slant' : ''}`;   // W+A walks 45° left of the view: look 45° right of the door
      w.put(0, b.round ? f + 5 : -f - 5, b.rot + back - slant); w.keys.KeyW = true; if (side) w.keys[side] = true; let a = turned(w, 400, () => w.inside); a = Math.max(a, turned(w, 20)); w.keys.KeyW = w.keys.KeyA = false;
      check(w.inside, what + ' could not walk in'); check(a <= LIMIT, `${what} in ${a.toFixed(0)}°`); if (!w.inside) continue;
      w.put(0, b.round ? f - 1.2 : -f + 1.2, b.rot + back + Math.PI - slant); check(w.inside, what + ' stands inside'); w.keys.KeyW = true; if (side) w.keys[side] = true; let c = turned(w, 200, () => !w.inside); c = Math.max(c, turned(w, 30)); w.keys.KeyW = w.keys.KeyA = false;
      check(!w.inside, what + ' could not walk out'); check(c <= LIMIT, `${what} out ${c.toFixed(0)}°`); } }
  report();
});

test(name + 'from the air there is no heading to keep: you look into the building', () => {
  const b = twin[0], w = make(b, old); w.put(0, -b.d / 2 - 2, b.rot + 2); w.mode = 'fly'; w.press('use'); w.step(40); assert.ok(w.inside && deg(w.seen, b.rot) < LIMIT);
});
}
