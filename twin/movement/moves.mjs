// Fetches moves and keeps them. The first steps come as one small file; every other move is fetched when it is first asked for,
// so a library of hundreds costs a visitor nothing. Everyone of one sex shares what has arrived.
import { CORE } from './core.mjs';
import { LIBRARY } from './library.mjs';
import { AIR, CHOSEN, FIRST, LATER, LOW, PATHS } from './real.mjs';
import { unpack } from './move-file.mjs';
import { Track } from './track.mjs';

let home = '/assets/moves/';
/** Where the files are, if not on this site. Call before the first person appears. */
export const movesFrom = (url) => { home = url.endsWith('/') ? url : url + '/'; };
export const moveFile = (name, sex, base = home) => `${base}${LIBRARY[name]?.from === 'R' ? sex[0] + '-' : ''}${name}.move`;

const stores = new Map();
/** The moves for 'masculine' or 'feminine'. rig: any body of that sex (only its proportions are used). classic: the library's own walk, run and jumps, without the recorded ones. any: also moves that are not marked good (the page that shows them all). */
export function movesFor(sex, rig, { base = home, any = false, classic = false, get: load = (u) => fetch(u).then(r => { if (!r.ok) throw Error('Move not found: ' + u); return r.arrayBuffer(); }) } = {}) {
  sex = sex === 'feminine' || sex === 'f' ? 'f' : 'm'; const key = base + sex; let s = stores.get(key);
  if (!s) stores.set(key, s = { tracks: new Map(), asked: new Map(), core: null, /** The recorded moves, by their own names. */ real: {}, /** … and by the names they stand in for. */ as: new Map(), later: null });
  const keep = (name, move) => { if (!s.tracks.has(name)) s.tracks.set(name, new Track(move, rig)); };
  const open = b => { const v = new DataView(b), long = v.getUint32(4, true); return JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, long))).map(([n, at]) => [n, unpack(b, 8 + long + at)]); };
  const real = (n, move) => { const t = s.real[n] = new Track(move, rig); t.real = true; t.low = LOW.includes(n); [t.t0, t.t1] = AIR[n] || [0, t.seconds]; for (const as in CHOSEN) if (CHOSEN[as] === n) s.as.set(as, Object.create(t, { name: { value: as } })); };
  const core = () => s.core ??= load(`${base}core-${sex}.moves`).then(b => { for (const [n, m] of open(b)) if (FIRST.includes(n)) real(n, m); else keep(n, m); }).catch(e => { s.core = null; throw e; });
  /** The recorded climbs, vaults, roll and stroke: two files, once. */
  const later = () => s.later ??= Promise.all([load(`${base}real/real.json`), load(`${base}recorded.moves`)]).then(([d, b]) => { Object.assign(PATHS, JSON.parse(new TextDecoder().decode(d))); for (const [n, m] of open(b)) real(n, m); }).catch(e => { s.later = null; console.warn('The recorded climbs did not come: ' + e.message); });
  const chosen = name => classic ? null : CHOSEN[name];
  const need = (name) => {
    const c = chosen(name); if (c) return (FIRST.includes(c) ? core() : later()).then(() => { if (!s.as.has(name)) throw Error('Move not found: ' + c); return s.as.get(name); });
    if (s.tracks.has(name)) return Promise.resolve(s.tracks.get(name)); if (/^act-[\w-]+$/.test(name)) { let p = s.asked.get(name); if (!p) { p = fetchMove('acts/' + name).then(m => { m.name = name; keep(name, m); return s.tracks.get(name); }); s.asked.set(name, p); p.catch(() => s.asked.delete(name)); } return p; } // an activity (acts: planting, tai chi, dances): recorded for our own skeleton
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
/** One move that no list of the library knows (a way of moving, an activity), by its path under the moves; shared by everyone. */
export const fetchMove = (path) => { const u = home + path + '.move'; let p = others.get(u); if (!p) { p = fetch(u).then(r => { if (!r.ok) throw Error('Move not found: ' + path); return r.arrayBuffer(); }).then(b => unpack(b)); p.catch(() => others.delete(u)); others.set(u, p); } return p; };
