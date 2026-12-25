// M3 in real Edge: how far a planted foot slides, at a stroll, a run and a sprint, and what a frame costs.   node tests/m3-foot-browser.mjs [desk|phone]
import { open, meadow, out } from './m3-walk-kit.mjs';
const wide = process.argv[2] !== 'phone', { page, map, errors, close } = await open({ wide, query: process.env.QUERY || '' }), wait = ms => page.waitForTimeout(ms); let bad = 0;
/** One planted stretch: from the toes coming down to the toes leaving. The slide is the farthest the toes get from where they came down, over the ground. */
const steps = rows => { const all = []; for (const s of [0, 1]) { const low = Math.min(...rows.map(r => r.t[s][1])); let run = []; const done = () => { if (run.length > 2) { const [a] = run; all.push(Math.max(...run.map(p => Math.hypot(p[0] - a[0], p[2] - a[2])))); } run = []; };
  for (const r of rows) if (r.t[s][1] < low + .02) run.push(r.t[s]); else done(); } return all.sort((a, b) => a - b); };
try {
  const spot = await meadow(map, wide ? 60 : 60); await map.evaluate(([x, y]) => __twin.startWalk(x, y, 0), spot);
  await map.waitForFunction(() => __twin.visitor.userData.other, null, { timeout: 90000 }); if (!process.env.FORMULA) await map.waitForFunction(() => __twin.visitor.userData.other.userData.walk?.ready, null, { timeout: 30000 }).catch(() => console.log('note: no motion clips on this body, the formula walks'));
  await wait(1500);
  await map.evaluate(() => { const v = __twin.visitor, get = n => v.userData.other.getObjectByName(n), feet = [get('LeftToeBase'), get('RightToeBase')]; window.__rows = null; let last = 0;
    const loop = now => { if (window.__rows) { const p = v.matrixWorld.elements; window.__rows.push({ now, ms: now - last, y: p[13], x: p[12], z: p[14], t: feet.map(f => { const e = f.matrixWorld.elements; return [e[12], e[13] - p[13], e[14]]; }) }); } last = now; requestAnimationFrame(loop); }; requestAnimationFrame(loop); });
  for (const [name, axis, sprint] of [['1.6 m/s', -.8, false], ['3.6 m/s', -1, false], ['7 m/s', -1, true]]) {
    await map.evaluate(([x, y]) => __twin.startWalk(x, y - 30, 0), spot);
    await map.evaluate(([a, s]) => { window.__pad = { connected: true, mapping: 'standard', axes: [0, a, 0, 0], buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: s && i === 4 })) }; }, [axis === -.8 ? -.94 : axis, sprint]);
    await wait(1600); await map.evaluate(() => { window.__rows = []; }); await wait(sprint ? 4200 : 6000);
    const rows = await map.evaluate(() => { const r = window.__rows; window.__rows = null; window.__pad = null; return r; }), s = steps(rows), v = Math.hypot(rows.at(-1).x - rows[0].x, rows.at(-1).z - rows[0].z) / (rows.at(-1).now - rows[0].now) * 1000, ms = rows.map(r => r.ms).sort((a, b) => a - b);
    const ok = s.length > 5 && s.at(-1) <= .02; if (!ok) bad++;
    console.log(ok ? 'ok  ' : 'FAIL', `${name} (measured ${v.toFixed(2)}): ${s.length} planted steps, slide middle ${(s[s.length >> 1] * 100).toFixed(1)} cm, worst ${(s.at(-1) * 100).toFixed(1)} cm; frame middle ${ms[ms.length >> 1].toFixed(1)} ms, slowest twentieth ${ms[Math.floor(ms.length * .95)].toFixed(1)} ms`);
    if (process.env.DUMP) console.log(JSON.stringify(rows.slice(0, 90).map(r => [+(r.now - rows[0].now).toFixed(0), ...r.t.flatMap(p => p.map(q => +q.toFixed(3)))])));
  }
  if (errors.length) { bad++; console.log('FAIL page errors', errors.slice(0, 3)); }
} finally { await close(); }
void out; process.exitCode = bad ? 1 : 0;
