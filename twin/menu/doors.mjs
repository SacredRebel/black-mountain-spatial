// Which worlds this player has opened, known to both games: the keepers in the Sanctuary, the menu and the Black Mountain map go by this
// one rule. One small record on this device beside the saved progress: lemuria-doors-v1 = {v:1, open:{world:when}, part:{world:steps
// done}}. It is only ever joined by adding, so nothing that was open can close again. Whoever has been in a world before, or comes by an
// address or a gift, finds its door open: nobody is locked out. Every keeper can be asked from the first minute, in any order.
import {DOORS, HOME} from './worlds.mjs';
import {readShared} from './shared.mjs';
export const DOORS_KEY = 'lemuria-doors-v1', CAMPAIGN = 'playground:sanctuary-campaign:v1:';
const WHEN = /^\d{4}-\d\d-\d\dT[\d:.]+Z$/, device = () => { try { return globalThis.localStorage ?? null; } catch { return null; } };
/** Who keeps each door, by name. Future Earth stands open. */
export const KEEPERS = {'living-earth':'Mira', 'black-mountain':'Rook', skysea:'Alis', lyra:'Sol', 'infinite-dream':'Willa', 'seven-worlds':'Jory', masterworks:'Alder', sacred:'Coral', residences:'Reed', 'future-earth':'Wren'};
/** A good order to see the worlds in, for Elowen's word at home. A suggestion only: the big fantasy worlds come last. */
export const GOOD_NEXT = ['living-earth', 'black-mountain', 'skysea', 'seven-worlds', 'residences', 'masterworks', 'sacred', 'lyra', 'infinite-dream'];

export function cleanDoors(v){ const o = v && typeof v === 'object' && !Array.isArray(v) ? v : {}, out = {v:1, open:{}, part:{}};
  for (const id of DOORS){ const at = o.open?.[id], n = o.part?.[id]; if (typeof at === 'string' && WHEN.test(at)) out.open[id] = at; if (typeof n === 'number' && Number.isInteger(n) && n > 0 && n < 65536) out.part[id] = n; } return out; }
export function readDoors(store = device()){ try { return cleanDoors(JSON.parse(store?.getItem(DOORS_KEY) ?? 'null')); } catch { return cleanDoors(null); } }
/** Two records become one: open in either is open, the earlier day counts, every step done stays done. */
export function joinDoors(a, b){ const out = cleanDoors(a); for (const [id, at] of Object.entries(b.open)) if (!out.open[id] || at < out.open[id]) out.open[id] = at; for (const [id, n] of Object.entries(b.part)) out.part[id] = (out.part[id] ?? 0) | n; return out; }
export function addDoors(more, store = device()){ const now = joinDoors(readDoors(store), more); try { store?.setItem(DOORS_KEY, JSON.stringify(now)); } catch { /* open for this visit */ } return now; }
/** Somebody is in this world: its door is open from then on. */
export const beenIn = (id, store = device(), now = new Date()) => { if (DOORS.includes(id) && !readDoors(store).open[id]) addDoors({open:{[id]:now.toISOString()}, part:{}}, store); };

const STARTS = {'lemuria:living-earth:v1':'living-earth', 'lemuria:skysea:v1':'skysea', 'lemuria:lyra:v1':'lyra', 'lemuria-infinite-dream-v1':'infinite-dream', 'lemuria:masterworks:v1':'masterworks'};
/** The worlds whose own saves show that this player was there before there were doors. Without an account's name every one on this device counts. */
export function visitedBefore(scope, store = device()){ if (!store) return []; const out = new Set(), keys = [];
  try { for (let i = 0; i < (store.length ?? 0); i++){ const k = store.key?.(i); if (k) keys.push(k); }
    const last = readShared(store).last; if (last && DOORS.includes(last)) out.add(last);
    for (const k of keys){ for (const s in STARTS) if (k.startsWith(s)) out.add(STARTS[s]);
      if (!(scope === undefined ? k.startsWith(CAMPAIGN) : k === CAMPAIGN+scope)) continue; let j = null; try { const raw = store.getItem(k); j = raw && raw.length <= 8192 ? JSON.parse(raw)?.journey : null; } catch { /* a damaged one opens nothing */ }
      if (j?.blackMountain === true) out.add('black-mountain'); if (j?.residence === true) out.add('residences'); if (Array.isArray(j?.worlds) && j.worlds.length) out.add('seven-worlds'); }
  } catch { /* what cannot be read opens nothing */ } return [...out]; }
/** Every open world now: opened by a keeper, or visited before. */
export const openDoors = (scope, store = device()) => new Set([...Object.keys(readDoors(store).open), ...visitedBefore(scope, store)]);
/** Home and Future Earth have no lock, and what has no door in the Sanctuary cannot be closed. */
export const isOpenDoor = (id, open) => id === HOME || id === 'future-earth' || !DOORS.includes(id) || open.has(id);
/** The next good door for this player, never one that is open already; null when they have opened them all. */
export const nextDoor = open => GOOD_NEXT.find(id => !isOpenDoor(id, open)) ?? null;
