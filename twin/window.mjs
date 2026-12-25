// The page's own windows over the land or the open menu (the note form, the viewer). While one is up nothing behind it hears a key or a click:
// this file is read before the menu starts, so its listener comes first. Esc, the controller's B and the window's own button close the top one.
let up = null, menu = null;
export const useMenu = m => { menu = m; };
const over = () => menu?.root.querySelector('#over');
// the menu reads the controller by itself; a talk with no words keeps its hands off what lies behind and hands us the B
function hold(){ if (!menu) return; menu.talk({name:up.el.getAttribute('aria-label') || 'Window', text:'', answers:[], close:() => { if (!up) return; shut(); if (up) hold(); }}); over().style.visibility = 'hidden'; }

/** el: the window, already in the page. close(): what it does when it goes. key(e): keys of its own. first: where the focus goes. */
export function openWindow({el, close, key, first}){
  if (document.pointerLockElement) document.exitPointerLock();
  const from = document.activeElement?.shadowRoot?.activeElement || document.activeElement, still = [...document.body.children].filter(n => n !== el && !n.inert && !/^(SCRIPT|STYLE)$/.test(n.tagName)), under = up;
  up = {el, close, key, from, still, under}; for (const n of still) n.inert = true; if (!under) hold(); (first || el).focus({preventScroll:true}); }
function shut(){ const w = up; up = w.under; for (const n of w.still) n.inert = false; if (!up && menu) over().style.visibility = ''; w.close?.(); w.from?.focus?.({preventScroll:true}); }
/** all: also the windows under it. */
export function closeWindow(all){ if (!up) return; do shut(); while (all === true && up); if (!up) menu?.closeOver(); }

globalThis.addEventListener?.('keydown', e => { if (!up) return; if (e.code === 'Escape'){ e.preventDefault(); if (!e.repeat) closeWindow(); } else up.key?.(e); e.stopImmediatePropagation(); }, true);
