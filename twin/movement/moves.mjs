// Fetches moves and keeps them. The first steps come as one small file; every other move is fetched when it is first asked for,
// so a library of hundreds costs a visitor nothing. Everyone of one sex shares what has arrived.
import { CORE } from './core.mjs';
import { LIBRARY } from './library.mjs';
import { unpack } from './move-file.mjs';
import { Track } from './track.mjs';

let home = '/assets/moves/';
/** Where the files are, if not on this site. Call before the first person appears. */
export const movesFrom = (url) => { home = url.endsWith('/') ? url : url + '/'; };
export const moveFile = (name, sex, base = home) => `${base}${LIBRARY[name]?.from === 'R' ? sex[0] + '-' : ''}${name}.move`;

const stores = new Map();
/** The moves for 'masculine' or 'feminine'. rig: any body of that sex (only its proportions are used). any: also moves that are not marked good (the page that shows them all). */
export function movesFor(sex, rig, { base = home, any = false, get: load = (u) => fetch(u).then(r => { if (!r.ok) throw Error('Move not found: ' + u); return r.arrayBuffer(); }) } = {}) {
  sex = sex === 'feminine' || sex === 'f' ? 'f' : 'm'; const key = base + sex; let s = stores.get(key);
  if (!s) stores.set(key, s = { tracks: new Map(), asked: new Map(), core: null });
  const keep = (name, move) => { if (!s.tracks.has(name)) s.tracks.set(name, new Track(move, rig)); };
  const core = () => s.core ??= load(`${base}core-${sex}.moves`).then(b => { const v = new DataView(b), long = v.getUint32(4, true); for (const [n, at] of JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, long)))) keep(n, unpack(b, 8 + long + at)); }).catch(e => { s.core = null; throw e; });
  const need = (name) => {
    if (s.tracks.has(name)) return Promise.resolve(s.tracks.get(name)); const l = LIBRARY[name]; if (!l || !any && l.is !== 'good') return Promise.reject(Error(l ? `"${name}" is not ready for a world: ${l.is}` : `No move called "${name}"`));
    let p = s.asked.get(name); if (!p) { p = CORE.includes(name) ? core().then(() => s.tracks.get(name)) : load(moveFile(name, sex, base)).then(b => { keep(name, unpack(b)); return s.tracks.get(name); }); s.asked.set(name, p); p.catch(() => { s.asked.delete(name); }); } return p;
  };
  return {
    /** The move, or null while it is being fetched. */
    get(name) { const t = s.tracks.get(name); if (t) return t; const l = LIBRARY[name]; if (l && (any || l.is === 'good')) need(name).catch(e => { if (!s.told) { s.told = true; console.warn(e.message); } }); return null; },
    has: (name) => s.tracks.has(name), need, /** The first steps. */ core,
    /** Fetches moves ahead of their use. */ ahead: (...names) => Promise.all(names.map(n => need(n).catch(() => null))),
  };
}
/** The moves a world may use, by group: { climb: ['climb-ladder', …], … }. */
export function moveNames(all = false) { const g = {}; for (const [n, l] of Object.entries(LIBRARY)) if (all || l.is === 'good') (g[l.group] ??= []).push(n); return g; }
