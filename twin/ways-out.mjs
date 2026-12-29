// Every link of the map, sorted: what stays in the game, what goes through a portal, and what asks first (menu-map.mjs acts on it).
import {isWorldsLink} from './worlds-transition.mjs';

/** 'here' this page, 'sheet' a file for the viewer, 'text' the map as text, 'page' another page of this map (the architecture studio),
 *  'world' another Lemuria world, 'outside' anything else; null: no address at all. */
export function wayOf(href, base){ let u, b; try { b = new URL(base); u = new URL(href, b); } catch { return null; } if (!/^https?:$/.test(u.protocol)) return null; const path = q => q.pathname.replace(/index\.html$/, '');
  if (isWorldsLink(u.href, b)) return 'world'; if (u.origin !== b.origin) return 'outside';
  if (path(u) === path(b)) return 'here';
  return /\/explore\.html$/.test(u.pathname) ? 'text' : /\.(svg|png|jpe?g|webp|json|dxf)$/i.test(u.pathname) ? 'sheet' : 'page'; }

/** What another Lemuria world says of the player's comfort in the address: larger text, less motion, strong contrast. Only values the settings know; anything else is as if it were not there. */
export function comfortFrom(search){ const q = new URLSearchParams(search), one = k => q.getAll(k).length === 1 ? q.get(k) : null, out = {}, text = [1.15, 1.3].find(v => String(v) === one('text'));
  if (text) out.text = text; if (one('calm') === '1') out.calm = true; if (one('contrast') === '1') out.strong = true; return out; }
/** The same three on the way to a Lemuria world, where they differ from the usual. */
export function withComfort(href, set){ if (!isWorldsLink(href)) return href; const u = new URL(href); if ([1.15, 1.3].includes(set.text)) u.searchParams.set('text', set.text); if (set.calm) u.searchParams.set('calm', 1); if (set.strong) u.searchParams.set('contrast', 1); return u.href; }

/** The question before an outside address. blank: it opens beside the game, else in its place. */
export function question(url, blank){ const host = new URL(url).hostname.replace(/^www\./, '');
  return {host, name:'This leads off the land', role:host, text:blank ? 'It opens in a new tab. The land waits here, with your place, your view and your route.' : 'You leave the game. When you come back you stand here again, with the same view and route.', open:`Open ${host}`, stay:'Stay on the land'}; }
