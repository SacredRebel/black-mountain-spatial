import test from 'node:test';
import assert from 'node:assert/strict';
import {linkFrom, seal, unseal} from '../twin/welcome.mjs';
import {GATE, clearOfTrees, fromGate, toGate} from '../twin/ranch-gate.mjs';

test('a welcome opens with its key only, under its own id, unchanged', async () => {
  const id = 'abcdefghijklmnop', meta = {name: 'Tést', greeting: 'Hello'}, model = new Uint8Array(5000).map((_, i) => i * 7);
  const {file, key} = await seal(id, meta, model), back = await unseal(id, file, key);
  assert.deepEqual(back.meta, meta); assert.deepEqual(back.model, model);
  assert.ok(!Buffer.from(file).includes('Hello'));
  const other = (await seal(id, meta, model)).key; await assert.rejects(unseal(id, file, other)); await assert.rejects(unseal('ponmlkjihgfedcba', file, key));
  const bad = file.slice(); bad[400] ^= 1; await assert.rejects(unseal(id, bad, key));
  assert.deepEqual(linkFrom(`#welcome=${id}.${key}`), {id, key});
  for (const h of ['', '#welcome=', `#welcome=${id}`, `#welcome=../../secret.${key}`, `#character=${id}.${key}`, null]) assert.equal(linkFrom(h), null);
});

test('the gate frame goes there and back, and only its surroundings are cleared', () => {
  const [u, w] = toGate(...fromGate(1.5, -4)); assert.ok(Math.abs(u - 1.5) < 1e-9 && Math.abs(w + 4) < 1e-9);
  assert.ok(clearOfTrees(GATE.x, GATE.y)); assert.ok(!clearOfTrees(GATE.x + 40, GATE.y)); assert.ok(!clearOfTrees(GATE.x, GATE.y - 60));
});
