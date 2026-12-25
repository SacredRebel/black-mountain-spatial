// The opening of the map: a flower of light, a spiral that keeps turning while the land is read, and a wave that uncovers the real land once its first picture is drawn.
// It costs the start nothing: the light has a thread of its own (wave-light.mjs), the land waits for nobody. Once per visit; any key or tap ends it; less motion gets a calm fade.
import {comfortFrom} from './ways-out.mjs';
import {flower} from './menu/geometry.mjs';

const LATER = 350;   // ms: the signs fade in this long after the land is there (index.html, html.waved #menu). The browser is told at once and does it by itself: the page is busy just then
const ELSEWHERE = /^(building|enter|place|portal|walk|welcome|destination|community|open|kind|worlds|map-.*)$/;   // these addresses lead somewhere else than the start
/** Whether it plays: 'wave', 'calm' (less motion), or null. ?wave=1 shows it again. */
export function howToOpen({search = '', seen = false, still = false}){
  const q = new URLSearchParams(search); if ([...q.keys()].some(k => ELSEWHERE.test(k)) || seen && q.get('wave') !== '1' || q.get('wave') === '0') return null; return still ? 'calm' : 'wave';
}

export function openWave(){
  const page = document.documentElement, box = document.createElement('div'); let session = null, kept = null; try { session = sessionStorage; kept = JSON.parse(localStorage.getItem('bmr-settings')); } catch {}
  const way = howToOpen({search:location.search, seen:session?.getItem('bmr-wave') === '1', still:!!(comfortFrom(location.search).calm ?? kept?.calm) || matchMedia('(prefers-reduced-motion:reduce)').matches}); if (!way) return void page.classList.remove('waving');
  const phone = matchMedia('(max-width:760px), (pointer:coarse)').matches, size = () => [innerWidth, innerHeight, devicePixelRatio || 1]; let light = null, opened = false, over = false, shown = false, limit = 0;
  box.id = 'wave'; box.className = way; box.innerHTML = `${way === 'calm' ? `<svg viewBox="-50 -50 100 100" aria-hidden="true">${flower(15)}</svg>` : '<canvas aria-hidden="true"></canvas>'}<p role="status">The land is waking up<small>${phone ? 'Tap to skip' : 'Any key or click skips'}</small></p>`; document.body.append(box);
  const resize = () => light?.postMessage({size:size()}), skip = e => { if (e.type === 'keydown' && (e.ctrlKey || e.metaKey || e.altKey)) return; if (!shown){ e.preventDefault(); e.stopImmediatePropagation(); } end(true); };   // once the signs are to be seen, a key or tap is meant for them
  /** The start stands there. `land`: over the real land, else over the start picture, as without the wave. */
  // A tap at once, or a device that cannot draw the light, ends the wave before the menu has begun to load: it is waited for, or the start would never be seen.
  const menuUp = async () => { if (!window.__menuUp) await new Promise(r => addEventListener('DOMContentLoaded', r, {once:true})); return window.__menuUp; };
  const signs = land => { if (!page.classList.contains('waving')) return; void menuUp().then(m => { if (land) m.overLand(); page.classList.remove('waving'); m.menu.root.focus({preventScroll:true}); void getComputedStyle(document.getElementById('menu')).opacity; }).catch(() => page.classList.remove('waving')); };
  function end(quick){ if (over) return; over = true; if (quick) page.classList.remove('waved'); clearTimeout(limit); try { session?.setItem('bmr-wave', '1'); } catch {} removeEventListener('resize', resize); for (const k of ['keydown', 'pointerdown']) removeEventListener(k, skip, true); api.sweeping = false; signs(opened); light?.postMessage({stop:quick}); if (quick) box.classList.add('go'); setTimeout(() => { light?.terminate(); box.remove(); }, quick ? 220 : 0); }
  const api = {sweeping:false, get over(){ return over; }, report:null,
    /** The heights are read and the first camera stands: the light learns the ground it will run over. */
    land(ground, view){ light?.postMessage({land:ground, view}, [ground.H.buffer]); },
    /** The first picture is being drawn now: the wave sets out. */
    near(){ if (!over) light?.postMessage({near:true}); },
    /** The first picture of the land is there, behind the light. */
    open(){ if (over || opened) return; opened = true; box.querySelector('p').classList.add('go'); if (!light){ signs(true); box.classList.add('slow'); limit = setTimeout(() => end(false), 520); return; } api.sweeping = true; page.classList.add('waved'); light.postMessage({open:true}); signs(true); setTimeout(() => { shown = true; box.style.pointerEvents = 'none'; }, LATER+140); limit = setTimeout(() => end(true), 6000); },
    /** The land did not come, or something led away from the start. */
    leave(){ end(true); }};
  if (way === 'wave') try { const canvas = box.querySelector('canvas').transferControlToOffscreen(); light = new Worker(new URL('./wave-light.mjs', import.meta.url), {type:'module'}); light.onerror = () => end(true); light.onmessage = ({data}) => { api.report = data; end(data.say === 'none'); }; light.postMessage({canvas, phone, force:new URLSearchParams(location.search).get('wave') === '1', size:size()}, [canvas]); } catch { end(true); return api; }
  addEventListener('resize', resize); for (const k of ['keydown', 'pointerdown']) addEventListener(k, skip, true); return api;
}
