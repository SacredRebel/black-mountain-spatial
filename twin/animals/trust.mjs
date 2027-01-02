// How an animal comes to trust: three steps (0 shy, 1 curious, 2 friend). Nothing here takes anything away, and no clock:
// being away or frightening it loses nothing. One number an animal: a bit for every (kind act, part of the day), so the same
// act counts once in each part of the day and two records join by adding.
import {PARTS} from './day.mjs';

export const KEY = 'lemuria-animals-v1';
export const DEEDS = ['quiet', 'food', 'stroke', 'brush', 'good']; // saved by position: only ever add at the end
const ACT = {feed: 'food', food: 'food', quiet: 'quiet', stroke: 'stroke', brush: 'brush', good: 'good'};

export const emptyTrust = () => ({v: 1, a: {}});
const bits = (n) => { let c = 0; for (; n; n &= n - 1) c++; return c; };
const byDeed = (n) => DEEDS.map((_, i) => (n >>> (i * PARTS.length)) & 63);

export function stepOf(record, id) {
  const deeds = byDeed(record?.a?.[id] ?? 0), kinds = deeds.filter(Boolean).length;
  const count = deeds.reduce((s, m) => s + bits(m), 0), parts = bits(deeds.reduce((s, m) => s | m, 0));
  return kinds >= 2 && count >= 5 && parts >= 2 ? 2 : kinds >= 2 ? 1 : 0;
}
const bit = (act, part) => { const d = DEEDS.indexOf(ACT[act]), p = PARTS.indexOf(part); return d < 0 || p < 0 ? 0 : 1 << (d * PARTS.length + p); };
export const done = (record, id, act, part) => !!((record?.a?.[id] ?? 0) & bit(act, part));

/** A kind act -> {ok: true, record, step} or {ok: false, why: 'unknown' | 'newer' | 'already'}. */
export function act(record, id, what, part) {
  const b = bit(what, part);
  if (!b) return {ok: false, why: 'unknown'};
  if (record.v !== 1) return {ok: false, why: 'newer'};
  if (done(record, id, what, part)) return {ok: false, why: 'already'};
  const next = {v: 1, a: {...record.a, [id]: (record.a[id] ?? 0) | b}};
  return {ok: true, record: next, step: stepOf(next, id)};
}
/** Everything both know. */
export function join(a, b) {
  if (a.v !== 1) return a;
  if (b.v !== 1) return b;
  const all = {...a.a};
  for (const [id, n] of Object.entries(b.a)) all[id] = (all[id] ?? 0) | n;
  return {v: 1, a: all};
}
/** What is on the device. A record of a newer version comes back as it is and is never written over (see `save`). */
export function load(text) {
  let raw;
  try { raw = JSON.parse(text); } catch { return emptyTrust(); }
  if (raw?.v > 1) return raw;
  const a = {};
  for (const [id, n] of Object.entries(raw?.a ?? {})) if (Number.isInteger(n) && n > 0 && n < 2 ** 30) a[id] = n;
  return {v: 1, a};
}
/** The text to keep, or null: keep what is there. */
export const save = (record) => record.v === 1 ? JSON.stringify(record) : null;
