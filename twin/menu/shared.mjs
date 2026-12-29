// What a player chose, kept once for every world and the Black Mountain map: text size, less motion, contrast, keys, sound, look speed,
// quality, the way of moving and the world they were in last. One small record on this device; the newest choice counts. Under one
// address both games read the same record. Between two addresses it travels in the link (carry, arrive), as the character does.
import {KEYS, allowed} from './keys.mjs';
export const SHARED = 'lemuria-shared-v1';
const device = () => { try { return globalThis.localStorage ?? null; } catch { return null; } }, num = (v, a = 0, b = 100) => typeof v === 'number' && Number.isFinite(v) ? Math.max(a, Math.min(b, Math.round(v))) : undefined, bool = v => typeof v === 'boolean' ? v : undefined, id = v => typeof v === 'string' && /^[a-z0-9-]{1,40}$/.test(v) ? v : undefined;
/** Only what this record knows, each value in its bounds. Anything else is as if it were not there. */
export function clean(v){ v = v && typeof v === 'object' && !Array.isArray(v) ? v : {}; const keys = v.keys && typeof v.keys === 'object' ? Object.fromEntries(KEYS.map(([k]) => [k, v.keys[k]]).filter(([, c]) => allowed(c))) : null;
  const out = {text:[1, 1.15, 1.3].includes(v.text) ? v.text : undefined, calm:bool(v.calm), strong:bool(v.strong), sound:num(v.sound), look:num(v.look), invert:bool(v.invert), quality:['auto', 'light', 'full'].includes(v.quality) ? v.quality : undefined, way:id(v.way), last:id(v.last), keys:keys && Object.keys(keys).length ? keys : undefined};
  return Object.fromEntries(Object.entries(out).filter(([, x]) => x !== undefined)); }
export function readShared(store = device()){ try { return clean(JSON.parse(store?.getItem(SHARED) || '{}')); } catch { return {}; } }
/** Keeps what was just chosen. A value of null forgets it, so that the usual one holds again. */
export function writeShared(patch, store = device()){ const now = {...readShared(store), ...clean(patch)}; for (const k in patch) if (patch[k] === null) delete now[k]; try { store?.setItem(SHARED, JSON.stringify(now)); } catch { /* lasts for this page */ } return now; }
/** Look speed: 0 to 100 here, 50 is the usual; the worlds count it as a factor around 1. */
export const lookFactor = n => .4+n*.012, lookPart = f => Math.round((f-.4)/.012);

/** Values from before this record, moved over once. What is already in the record is newer and stays. */
export function adoptOld(store = device()){
  const json = k => { try { return JSON.parse(store?.getItem(k) ?? 'null') || {}; } catch { return {}; } }; let done = null; try { done = store?.getItem(SHARED+'-moved'); } catch { return {}; } if (done || !store) return readShared(store);
  const map = json('bmr-settings'), menu = json('lemuria-menu-comfort'), set = k => k in map; let way; try { way = store.getItem('lemuria-way-v1') ?? undefined; } catch { /* none */ }
  const old = clean({text:map.text, calm:map.calm || undefined, strong:map.strong || undefined, sound:set('sound') && map.sound !== 80 ? map.sound : undefined, look:set('look') && map.look !== 50 ? map.look : undefined, invert:map.invert || undefined, quality:{compact:'light', detailed:'full'}[map.quality], keys:json('bmr-keys'), ...clean({text:menu.text, calm:menu.calm || undefined, strong:menu.strong || undefined}), way});
  const now = {...old, ...readShared(store)}; try { store.setItem(SHARED, JSON.stringify(now)); store.setItem(SHARED+'-moved', '1'); } catch { /* lasts for this page */ } return now; }

// ---- between two addresses ----------------------------------------------------------------------------------------------------------------
const pack = o => btoa(JSON.stringify(o)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), open = s => JSON.parse(atob(s.replace(/-/g, '+').replace(/_/g, '/')));
/** The same choices in a link to the other site. A link that stays on this site needs none. */
export function carry(href, store = device(), here = globalThis.location?.origin){ let u; try { u = new URL(href, globalThis.location?.href); } catch { return href; } if (u.origin === here) return href; const s = readShared(store); if (Object.keys(s).length) u.searchParams.set('set', pack(s)); return u.href; }
/** On arrival: what the link brought is the newest. Returns the address without it, or null when it brought nothing. */
export function arrive(href, store = device()){ const u = new URL(href), s = u.searchParams.get('set'); if (!s) return null; u.searchParams.delete('set'); if (/^[A-Za-z0-9_-]{2,1200}$/.test(s)) try { writeShared(clean(open(s)), store); } catch { /* not ours */ } return u.href; }
