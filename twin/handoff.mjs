// M3: going from the map into a building's rooms or another world, without leaving the game.
// Inside Lemuria Worlds (the map shown in its frame) the map asks the game to open the place, so the game's menu stays.
// Opened alone, the map follows the link in the same tab. Lane W receives the message (W4); the contract is in
// docs/m3-handoff.md and below.
import {WORLDS_ORIGINS, isWorldsLink} from './worlds-transition.mjs';
export const OPEN='lemuria:open', ACK='lemuria:open-ack', VERSION=1;
/** The Lemuria Worlds origin that frames this map, or null when the map is on its own or in anyone else's frame. */
export function framingWorlds(win){
  try{ if (win.top===win) return null; }catch(e){ /* a cross-origin top still counts as framed */ }
  let o=null; try{ o=win.location.ancestorOrigins?.[0]||null; }catch(e){}
  if (!o) try{ o=new URL(win.document.referrer).origin; }catch(e){}
  return WORLDS_ORIGINS.includes(o)?o:null;
}
/** The message for one hand-over. Only a Lemuria Worlds address is ever handed over; `from` says where the visitor stood. */
export function openMessage(url, from){
  let u; try{ u=new URL(url); }catch(e){ return null; }
  if (!isWorldsLink(u.href) || !/^\/(?!\/)/.test(u.pathname)) return null;
  const f={map:'black-mountain'};
  if (typeof from?.building==='string' && /^[a-z0-9-]{1,48}$/i.test(from.building)) f.building=from.building;
  if (typeof from?.portal==='string' && /^[a-z0-9-]{1,32}$/.test(from.portal)) f.portal=from.portal;
  if ([from?.x,from?.y,from?.heading].every(Number.isFinite)) Object.assign(f,{x:Math.round(from.x*10)/10, y:Math.round(from.y*10)/10, heading:Math.round(from.heading)});
  return {type:OPEN, v:VERSION, path:u.pathname+u.search+u.hash, from:f};
}
/** Hand the place to the game when it answers within `wait` ms; otherwise follow the link (the frame or the tab). */
export function handOff(win, url, from, {wait=700, follow=u=>win.open(u,'_top')}={}){
  const origin=framingWorlds(win), msg=openMessage(url, from);
  if (!origin || !msg){ follow(url); return Promise.resolve('link'); }
  return new Promise(done=>{
    const t=setTimeout(()=>{ win.removeEventListener('message', ack); follow(url); done('link'); }, wait);
    function ack(e){ if (e.origin!==origin || e.data?.type!==ACK || e.data.path!==msg.path) return; clearTimeout(t); win.removeEventListener('message', ack); done('game'); }
    win.addEventListener('message', ack);
    win.parent.postMessage(msg, origin);
  });
}
