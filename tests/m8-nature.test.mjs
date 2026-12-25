// M8: the planted oaks, the photograph on the far trees and the meadow of High. The shapes are built without a browser from the few parts of three.js they need.
import test from 'node:test'; import assert from 'node:assert/strict'; import {readFileSync} from 'node:fs';
const read=f=>readFileSync(new URL('../twin/'+f,import.meta.url),'utf8'), walk=read('walk-nature.mjs'), land=read('nature.mjs'), page=read('index.html');
const code=s=>s.replace(/(^|[\s;}])\/\/.*$/gm,'$1');   // without the remarks at the end of a line
test('walking plants the oaks: the call is code and not part of a remark', () => { assert.match(code(walk), /if \(tx === null \|\| Math\.hypot\(x - tx, y - ty\) > 9\) placeTrees\(x, y\);/); assert.match(page, /nature\.planting\(PLANTING\)/); });
test('the far trees get the photograph that the page hands over', () => { assert.match(page, /createLand\(\{photo:GU,/); assert.match(land, /export async function createNature\(\{[^}]*\bphoto\b[^}]*\}\)/); assert.doesNotMatch(land, /photoFar:\{value:null\}, photoOn:\{value:0\}\}\);\s*\/\/ off/); });
