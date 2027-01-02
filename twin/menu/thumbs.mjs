// The buttons of a phone while one walks: which ones show, where they sit and how large they are. The same in every world and on the map.
// Usual: Run is the large one under the right thumb, Jump the small one beside it, one golden button does whatever stands in front of you,
// and Map, Bag, View and Rest are one tap away. Crouch waits in Settings: no way in the game needs it. A player may move, hide and show
// each of them; that is one small record on this device. Points are the middle of a button, in thousandths of the screen, upright and
// sideways apart, so that a turned phone keeps both layouts.
export const BUTTONS = 'lemuria-buttons-v1';
const device = () => { try { return globalThis.localStorage ?? null; } catch { return null; } };
/** The same button under two names in the worlds' own lists. */
const ONE = {sprint:'run'}, HIDDEN = ['crouch'], SIZES = [1, 1.15, 1.3];
export const buttonId = id => ONE[id] || id;
const word = id => typeof id === 'string' && /^[a-z]{2,12}$/.test(id), words = v => Array.isArray(v) ? [...new Set(v.filter(word))].slice(0, 24) : [];
const spots = v => Object.fromEntries(Object.entries(v && typeof v === 'object' && !Array.isArray(v) ? v : {}).filter(([k, p]) => word(k) && Array.isArray(p) && p.length === 2 && p.every(n => Number.isFinite(n) && n >= 0 && n <= 1000)).slice(0, 24).map(([k, p]) => [k, p.map(Math.round)]));
/** Only what this record knows. Anything else is as if it were not there. */
export function cleanButtons(v){ v = v && typeof v === 'object' && !Array.isArray(v) ? v : {}; const on = words(v.on); return {v:1, on, off:words(v.off).filter(i => !on.includes(i)), size:SIZES.includes(v.size) ? v.size : 1, at:{tall:spots(v.at?.tall), wide:spots(v.at?.wide)}}; }
export function readButtons(store = device()){ try { return cleanButtons(JSON.parse(store?.getItem(BUTTONS) || '{}')); } catch { return cleanButtons(); } }
export function writeButtons(v, store = device()){ const c = cleanButtons(v); try { const plain = !c.on.length && !c.off.length && c.size === 1 && !Object.keys(c.at.tall).length && !Object.keys(c.at.wide).length; if (plain) store?.removeItem(BUTTONS); else store?.setItem(BUTTONS, JSON.stringify(c)); } catch { /* lasts for this page */ } return c; }
export const shows = (kept, id) => { id = buttonId(id); return kept.on.includes(id) || !kept.off.includes(id) && !HIDDEN.includes(id); };
export function setShown(kept, id, yes){ id = buttonId(id); const usual = !HIDDEN.includes(id); return cleanButtons({...kept, on:[...kept.on.filter(x => x !== id), ...(yes && !usual ? [id] : [])], off:[...kept.off.filter(x => x !== id), ...(!yes && usual ? [id] : [])]}); }

// the arc of the right thumb, from the lower right corner: the large one, then the small ones round it
const ARC = [[58, 66, 84], [134, 48, 58], [126, 116, 56], [52, 142, 56], [190, 92, 56]];
/** How far down the Menu button reaches. */
const MENU = 60;
const side = [['more', 46], ['map', 46], ['bag', 46], ['view', 46], ['rest', 46]];
/**
 * Where every button sits: {id: {x, y, d, right}} in pixels of the screen, the middle and the width. `thumbs` are the world's own buttons in
 * its order, `tools` the small ones at the top, `edge` what a notch takes, `menu` how far the Menu button reaches in from the right, `mini` true where the round map already stands in the corner.
 */
export function layout({w, h, thumbs = [], tools = [], kept = cleanButtons(), edge = {}, mini = false, lift = 0, menu = 122, prompt = [0, 50]}){
  const wide = w > h, own = kept.at[wide ? 'wide' : 'tall'], e = {top:0, right:0, bottom:0, left:0, ...edge}, z = kept.size, out = {};
  const put = (id, x, y, d) => { const p = own[buttonId(id)]; if (p){ x = p[0]*w/1000; y = p[1]*h/1000; } const r = d/2+4; x = Math.max(e.left+r, Math.min(w-e.right-r, x)); y = Math.max(e.top+r, Math.min(h-e.bottom-r, y)); /* never on the Menu button: below it */ if (p && x+r > w-menu && y-r < e.top+MENU) y = e.top+MENU+r; out[id] = {x:Math.round(x), y:Math.round(y), d:Math.round(d), moved:!!p}; };
  const run = thumbs.findIndex(id => buttonId(id) === 'run'), order = run > 0 ? [thumbs[run], ...thumbs.filter((_, i) => i !== run)] : thumbs;
  order.forEach((id, i) => { const [x, y, d] = ARC[Math.min(i, ARC.length-1)]; put(id, w-e.right-x*z, h-e.bottom-lift-y*z, d*z); });
  // the golden button above the arc, its right edge on the edge of the thumb
  const top = Math.min(h, ...order.filter(id => !out[id].moved && out[id].x > w-250).map(id => out[id].y-out[id].d/2)), [pw, ph] = prompt, p = own.use;
  { const x = p ? p[0]*w/1000 : w-e.right-14-pw/2, y = p ? p[1]*h/1000 : (top < h ? top : h-e.bottom-lift)-10-ph/2; out.use = {x:Math.round(Math.max(e.left+8+pw/2, Math.min(w-e.right-8-pw/2, x))), y:Math.round(Math.max(e.top+8+ph/2, Math.min(h-e.bottom-8-ph/2, y))), d:ph, moved:!!p}; }
  let n = 0; for (const [id, d] of side){ if (!tools.includes(id)) continue; if (wide && h <= 500) put(id, w-menu-10-23*z-n*(z*46+6), e.top+35, d*z); else put(id, w-e.right-12-23, e.top+(mini ? 160 : 74)+23+n*(z*46+7), d*z); n++; }
  return out; }
/** A finger let go of a button there: kept for this way of holding the phone. */
export function moveButton(kept, id, x, y, w, h){ const k = w > h ? 'wide' : 'tall'; return cleanButtons({...kept, at:{...kept.at, [k]:{...kept.at[k], [buttonId(id)]:[Math.max(0, Math.min(1000, x/w*1000)), Math.max(0, Math.min(1000, y/h*1000))]}}}); }

// ---- how a page follows the hand: pure sums, used by menu.mjs -----------------------------------------------------------------------------
/** Where a flick would come to rest: `at` in pixels, `v` in pixels a second. */
export const flick = (at, v, rate = .994) => at+v/1000*rate/(1-rate);
/** Past the end the hand is followed less and less, never stopped short. */
export const rubber = (over, size) => over*size*.55/(size+.55*Math.abs(over));
/** One moment of a spring that does not swing over: {x, v} after `dt` seconds on the way to `to`. `response` is how long it takes, in seconds. */
export function spring(x, v, to, dt, response = .3){ const w = 2*Math.PI/response, a = x-to, b = v+w*a, e = Math.exp(-w*dt); return {x:to+(a+b*dt)*e, v:(v-w*b*dt)*e}; }
/** The resting place nearest to where the flick is going; never more than `reach` places from the one it started at. */
export const rest = (spots, at, v, from = null, reach = 1) => { const to = flick(at, v), all = from === null ? spots : spots.filter((_, i) => Math.abs(i-from) <= reach); return all.reduce((a, b) => Math.abs(b-to) < Math.abs(a-to) ? b : a); };
