// M3 in real Edge: every body walks on the clips, and goes on doing so after a ride, a menu movement and a jump.   node tests/m3-bodies-browser.mjs
// The private visitor is stood in for by a public linen look sealed with a throwaway key; the real sealed file is never opened.
import { readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { open, meadow, out } from './m3-walk-kit.mjs';
import { seal } from '../twin/welcome.mjs';
let bad = 0; const say = (name, ok, text = '') => { if (!ok) bad++; console.log(ok ? 'ok  ' : 'FAIL', name, text); };
/** The linen look with the parts and the clip names the welcome expects. */
function standIn() { const b = readFileSync(`${process.env.WORLDS_ROOT}/lemurian-linen-masculine.glb`), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), hand = j.nodes.find(x => x.name === 'RightHand');
  for (const name of ['Toy', 'Tee', 'Coat', 'Shoes1', 'Shoes2']) { j.nodes.push({ name }); (name === 'Toy' ? hand.children ||= [] : j.scenes[0].nodes).push(j.nodes.length - 1); }
  const names = { Idle: 'idle', Wave: 'sky', Listen: 'bow', Gesture: 'main', Speak: 'lean' }; for (const a of j.animations) a.name = names[a.name] || a.name;
  let t = Buffer.from(JSON.stringify(j)); t = Buffer.concat([t, Buffer.alloc((4 - t.length % 4) % 4, 32)]); const head = Buffer.from(b.subarray(0, 20)); head.writeUInt32LE(20 + t.length + b.length - 20 - n, 8); head.writeUInt32LE(t.length, 12); return Buffer.concat([head, t, b.subarray(20 + n)]); }
const id = randomBytes(8).toString('hex'), { file, key } = await seal(id, { name: 'Guest', greeting: 'Hello' }, new Uint8Array(standIn()));
const card = c => '#character=' + Buffer.from(JSON.stringify({ v: 1, body: null, colors: { skin: '#b97a57', hair: '#33251d', outfit: '#176b5b', eyes: '#493525' }, outfit: null, items: [], ...c })).toString('base64url');
for (const [who, query] of [['aarav', card({ body: 'aarav' })], ['ananya', card({ body: 'ananya' })], ['linen', card({ outfit: 'lemurian-linen-feminine' })], ['private visitor', `#welcome=${id}.${key}`]]) {
  const { page, map, errors, close } = await open({ query, before: p => p.route('**/data/welcome/*.bin', r => r.fulfill({ body: Buffer.from(file), contentType: 'application/octet-stream' })) }), wait = ms => page.waitForTimeout(ms);
  try {
    if (who === 'private visitor') await page.click('#wl-skip').catch(() => {});
    const spot = await meadow(map, 60), pad = (x, y, b = []) => map.evaluate(([x, y, b]) => { window.__pad = { connected: true, mapping: 'standard', axes: [x, y, 0, 0], buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: b.includes(i) })) }; }, [x, y, b]);
    await map.evaluate(([x, y]) => __twin.startWalk(x, y, 0), spot); await map.waitForFunction(() => __twin.visitor.userData.other?.userData.walk?.ready, null, { timeout: 90000 }); await wait(700);
    /** Worst slide of a planted toe over 3 s of a run, in cm; and how far the toes ever go below where they stand. */
    const run = async () => { await pad(0, -1); await wait(1300); const r = await map.evaluate(() => new Promise(done => { const v = __twin.visitor, f = ['LeftToeBase', 'RightToeBase'].map(n => v.userData.other.getObjectByName(n)), rows = [], t0 = performance.now(); const loop = () => { rows.push(f.map(o => { const e = o.matrixWorld.elements; return [e[12], e[13] - v.position.y, e[14]]; })); performance.now() - t0 < 3000 ? requestAnimationFrame(loop) : done(rows); }; loop(); })); await pad(0, 0); await wait(500);
      let worst = 0, steps = 0; for (const s of [0, 1]) { const low = Math.min(...r.map(x => x[s][1])); let a = null, k = 0; for (const x of r) if (x[s][1] < low + .02) { if (!a) { a = x[s]; k = 0; } if (++k === 3) steps++; worst = Math.max(worst, Math.hypot(x[s][0] - a[0], x[s][2] - a[2])); } else a = null; } return { worst: worst * 100, steps, low: Math.min(...r.flat().map(p => p[1])) * 100 }; };
    const judge = (name, r) => say(`${who}: ${name}`, r.steps > 5 && r.worst <= 2, `${r.steps} steps, worst slide ${r.worst.toFixed(1)} cm, lowest toe joint ${r.low.toFixed(1)} cm`);
    judge('run', await run());
    await pad(0, 0, [0]); await wait(260); await page.screenshot({ path: `${out}/jump-${who.replace(' ', '-')}.png` }); await pad(0, 0); await wait(420); await page.screenshot({ path: `${out}/land-${who.replace(' ', '-')}.png` }); await wait(600);
    const height = () => map.evaluate(() => { const v = __twin.visitor, o = v.userData.other, h = n => o.getObjectByName(n).matrixWorld.elements[13] - v.position.y; return [h('Hips'), h('LeftToeBase'), h('Head')].map(x => +x.toFixed(3)); });
    await map.evaluate(([x, y]) => __twin.startWalk(x, y, 0), spot); await wait(700); const before = await height();
    if (await map.evaluate(() => { __twin.world.travel.start('ride'); return __twin.world.travel.kind === 'ride'; })) { await wait(900); await page.screenshot({ path: `${out}/ride-${who.replace(' ', '-')}.png` }); await map.evaluate(() => __twin.world.travel.stop()); await wait(900); }
    const after = await height(); say(`${who}: stands the same after a ride`, before.every((v, i) => Math.abs(v - after[i]) < .03), `${before} / ${after}`); await map.evaluate(([x, y]) => __twin.startWalk(x, y, 0), spot); judge('run after the ride', await run());
    if (who === 'aarav') { const jerk = await map.evaluate(async () => { const THREE = await import('three'), { createMoves } = await import('/twin/moves.mjs'), p = __twin.visitor.userData.other, m = await createMoves(THREE, p, 'lemurian-linen-masculine'), hips = p.getObjectByName('Hips'), head = p.getObjectByName('Head'), at = o => { p.updateMatrixWorld(true); return new THREE.Vector3().setFromMatrixPosition(o.matrixWorld); };
      return new Promise(done => { let was = null, worst = 0, t0 = performance.now(), last = t0; m.play('Wave'); const loop = now => { m.step(Math.max(0, now - last) / 1000); last = now; const here = [at(hips), at(head)]; if (was) worst = Math.max(worst, ...here.map((h, i) => h.distanceTo(was[i]))); was = here; now - t0 > 1500 && m.stop(); now - t0 < 3500 ? requestAnimationFrame(loop) : done(worst * 100); }; requestAnimationFrame(loop); }); });
      say('aarav: a wave melts in and out', jerk < 2.5, `largest move of hips or head in one frame ${jerk.toFixed(1)} cm`); }
    if (errors.length) say(`${who}: page errors`, false, errors.slice(0, 3).join(' / '));
  } catch (e) { say(who, false, e.message.split('\n')[0]); } finally { await close(); }
}
process.exitCode = bad ? 1 : 0;
