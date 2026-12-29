// Fetches moves and keeps them. The first steps come as one small file; every other move is fetched when it is first asked for,
// so a library of hundreds costs a visitor nothing. Everyone of one sex shares what has arrived.
import { CORE } from './core.mjs';
import { LIBRARY } from './library.mjs';
import { AIR, APART, CHOSEN, FIRST, LATER, LOW, PATHS, SET, SETS, STANDARD, setPath } from './real.mjs';
import { unpack } from './move-file.mjs';
import { Track } from './track.mjs';

let home = '/assets/moves/';
/** Where the files are, if not on this site. Call before the first person appears. */
export const movesFrom = (url) => { home = url.endsWith('/') ? url : url + '/'; };
export const moveFile = (name, sex, base = home) => `${base}${LIBRARY[name]?.from === 'R' ? sex[0] + '-' : ''}${name}.move`;

const stores = new Map(), ways = {};
const open = b => { const v = new DataView(b), long = v.getUint32(4, true); return JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, long))).map(([n, at]) => [n, unpack(b, 8 + long + at)]); };
/** What everyone of one sex shares: the library's moves that have come, and of each set of recorded moves what has come of it. */
function createStore(base, sex, rig, load) {
  const s = { tracks: new Map(), asked: new Map(), /** The recorded moves of the set that is worn, by their own names. */ real: {}, /** … and by the names they stand in for. */ as: new Map() }, sets = {}, get = (set, path) => load(base + setPath(path, set)); let core = null;
  const kit = set => sets[set] ??= { real: {}, as: new Map(), first: null, later: null };
  const into = (set, n, move) => { const t = new Track(move, rig), k = kit(set); t.real = true; t.low = LOW.includes(n); [t.t0, t.t1] = AIR[set][n] || [0, t.seconds]; k.real[n] = t; for (const as in CHOSEN) if (CHOSEN[as] === n) k.as.set(as, Object.create(t, { name: { value: as } })); if (SET.now === set) { s.real[n] = t; for (const [as, w] of k.as) s.as.set(as, w); } };
  s.keep = (name, move) => { if (!s.tracks.has(name)) s.tracks.set(name, new Track(move, rig)); };
  const all = () => core ??= load(`${base}core-${sex}.moves`).then(b => { for (const [n, m] of open(b)) if (FIRST.includes(n)) into(STANDARD, n, m); else s.keep(n, m); }).catch(e => { core = null; throw e; });
  /** The first steps, with the walk, run and jumps of the set that is worn. */
  s.first = (set = SET.now) => { if (set === STANDARD) return all(); const k = kit(set); return Promise.all([all(), k.first ??= get(set, 'first.moves').then(b => { for (const [n, m] of open(b)) into(set, n, m); }).catch(e => { k.first = null; throw e; })]).then(() => {}); };
  /** The recorded climbs, vaults, roll and stroke: two files, once. */
  s.more = (set) => { const k = kit(set); return k.later ??= Promise.all([get(set, 'real/real.json'), get(set, 'recorded.moves')]).then(([d, b]) => { ways[set] = JSON.parse(new TextDecoder().decode(d)); if (SET.now === set) Object.assign(PATHS, ways[set]); for (const [n, m] of open(b)) into(set, n, m); }).catch(e => { k.later = null; throw e; }); };
  s.later = () => s.more(SET.now).catch(e => console.warn('The recorded climbs did not come: ' + e.message));
  /** What this store needs before another set can be worn: as much of it as it has of the one now. */
  s.ahead = set => Promise.all([core && s.first(set), kit(SET.now).later && s.more(set)]);
  s.wear = () => { const k = kit(SET.now); for (const n in s.real) delete s.real[n]; Object.assign(s.real, k.real); s.as.clear(); for (const [as, t] of k.as) s.as.set(as, t); for (const p of APART) { const n = p.split('/')[1]; s.tracks.delete(n); s.asked.delete(n); } };
  return s;
}
let wanted = 0;
/** Everybody goes over to another set of recorded moves (see real.mjs), while they walk. True once it is worn. Bodies notice by themselves. */
export async function useSet(set) {
  if (!SETS.includes(set)) throw Error('No such set of moves: ' + set); const mine = ++wanted; if (set === SET.now) return true;
  await Promise.all([...stores.values()].map(s => s.ahead(set))); if (mine !== wanted) return false;
  SET.now = set; for (const n in PATHS) delete PATHS[n]; Object.assign(PATHS, ways[set]); for (const s of stores.values()) s.wear(); SET.turn++; return true;
}
/** The moves for 'masculine' or 'feminine'. rig: any body of that sex (only its proportions are used). classic: the library's own walk, run and jumps, without the recorded ones. any: also moves that are not marked good (the page that shows them all). */
export function movesFor(sex, rig, { base = home, any = false, classic = false, get: load = (u) => fetch(u).then(r => { if (!r.ok) throw Error('Move not found: ' + u); return r.arrayBuffer(); }) } = {}) {
  sex = sex === 'feminine' || sex === 'f' ? 'f' : 'm'; const key = base + sex; let s = stores.get(key);
  if (!s) stores.set(key, s = createStore(base, sex, rig, load));
  const { keep, first: core, later } = s;
  const chosen = name => classic ? null : CHOSEN[name];
  const need = (name) => {
    const c = chosen(name); if (c) return (FIRST.includes(c) ? core() : later()).then(() => { if (!s.as.has(name)) throw Error('Move not found: ' + c); return s.as.get(name); });
    if (s.tracks.has(name)) return Promise.resolve(s.tracks.get(name)); if (/^act-[\w-]+$/.test(name)) { let p = s.asked.get(name); if (!p) { const turn = SET.turn; p = fetchMove('acts/' + name).then(m => { if (turn !== SET.turn) return need(name); m.name = name; keep(name, m); return s.tracks.get(name); }); s.asked.set(name, p); p.catch(() => s.asked.delete(name)); } return p; } // an activity (acts: planting, tai chi, dances): recorded for our own skeleton
    const l = LIBRARY[name]; if (!l || !any && l.is !== 'good') return Promise.reject(Error(l ? `"${name}" is not ready for a world: ${l.is}` : `No move called "${name}"`));
    let p = s.asked.get(name); if (!p) { p = CORE.includes(name) ? core().then(() => s.tracks.get(name)) : load(moveFile(name, sex, base)).then(b => { keep(name, unpack(b)); return s.tracks.get(name); }); s.asked.set(name, p); p.catch(() => { s.asked.delete(name); }); } return p;
  };
  return {
    /** The move, or null while it is being fetched. */
    get(name) { const c = chosen(name); if (c) { const t = s.as.get(name); if (!t) void need(name).catch(() => {}); return t ?? null; } const t = s.tracks.get(name); if (t) return t; const l = LIBRARY[name]; if (l && (any || l.is === 'good') || name.startsWith('act-')) need(name).catch(e => { if (!s.told) { s.told = true; console.warn(e.message); } }); return null; },
    has: (name) => chosen(name) ? s.as.has(name) : s.tracks.has(name), need, /** The first steps. */ core: classic ? () => Promise.all([core(), ...['stroll', 'walk', 'jog', 'run'].map(need)]).then(() => {}) : core,
    /** The recorded moves of this store by their own names; null for a classic body. more(): the climbs and the rest. */ real: classic ? null : s.real, more: classic ? () => {} : later,
    /** Fetches moves ahead of their use. */ ahead: (...names) => Promise.all(names.map(n => need(n).catch(() => null))),
  };
}
/** The moves a world may use, by group: { climb: ['climb-ladder', …], … }. */
export function moveNames(all = false) { const g = {}; for (const [n, l] of Object.entries(LIBRARY)) if (all || l.is === 'good') (g[l.group] ??= []).push(n); return g; }

const others = new Map();
/** One move that no list of the library knows (a way of moving, an activity), by its path under the moves, from the set that is worn; shared by everyone. */
export const fetchMove = (path) => { const u = home + setPath(path) + '.move'; let p = others.get(u); if (!p) { p = fetch(u).then(r => { if (!r.ok) throw Error('Move not found: ' + path); return r.arrayBuffer(); }).then(b => unpack(b)); p.catch(() => others.delete(u)); others.set(u, p); } return p; };
