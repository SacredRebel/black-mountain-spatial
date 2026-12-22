// Reads the ten residences and three village buildings from the Lemuria Worlds generators (read-only) and prints measured facts.
//   WORLDS=/path tsx worlds-residences-l61.mts > worlds-residences-l61.json
import {join} from 'node:path'; import {pathToFileURL} from 'node:url';
const W = process.env.WORLDS ?? '/home/claude/sacredrebel/lemuria-worlds', out: any[] = [];
for (const [f, key] of [['residence', 'CONCEPTS'], ['village', 'VILLAGE']]) {
  const kit: any = await import(pathToFileURL(join(W, 'app/scripts/assets/residence-family-generator.mjs')).href), m: any = await import(pathToFileURL(join(W, `app/scripts/assets/${f}-family-generator.mjs`)).href);
  for (const c of m[key]) { const v = c.volumes, x0 = Math.min(...v.map((q: any) => q.x - q.w / 2)), x1 = Math.max(...v.map((q: any) => q.x + q.w / 2)), z0 = Math.min(...v.map((q: any) => q.z - q.d / 2)), z1 = Math.max(...v.map((q: any) => q.z + q.d / 2));
    out.push({id: c.id, name: c.name, family: f, idea: c.idea, volumes: v.length, width_m: +(x1 - x0).toFixed(2), depth_m: +(z1 - z0).toFixed(2), volume_plan_m2: +v.reduce((n: number, q: any) => n + q.w * q.d, 0).toFixed(1), storeys: v.some((q: any) => q.base > 1) || kit.stairOf(c) ? 2 : 1}); }
}
console.log(JSON.stringify({schema: 'bm-worlds-residence-facts/1', worlds_commit: process.env.WORLDS_COMMIT ?? null, buildings: out}, null, 1));
