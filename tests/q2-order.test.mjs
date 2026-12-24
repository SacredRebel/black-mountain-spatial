// The ground, the far hills and the sky are drawn after everything that hides them, so covered pixels are never worked out.
import test from 'node:test'; import assert from 'node:assert/strict'; import {readFileSync} from 'node:fs'; import {LAST} from '../twin/screen-size.mjs';
const read = f => readFileSync(new URL('../twin/'+f, import.meta.url), 'utf8');
test('ground, then far hills, then sky, and nothing solid after them', () => {
  assert.ok(0 < LAST.ground && LAST.ground < LAST.hills && LAST.hills < LAST.sky);
  for (const [f, k] of [['index.html', 'part.renderOrder=LAST.ground'], ['terrain-regions.mjs', 't.mesh.renderOrder = LAST.ground'], ['nature.mjs', 'mesh.renderOrder=LAST.hills'], ['daylight.mjs', 'dome.renderOrder=LAST.sky']]) assert.ok(read(f).includes(k), f);
  // the sky stands at the very back of the depth range, so that anything drawn before it stays in front
  assert.match(read('daylight.mjs'), /gl_Position=p\.xyww/);
});
