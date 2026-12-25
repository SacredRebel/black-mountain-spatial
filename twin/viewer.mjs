// A page inside the game for what used to open in another tab: floor plans and drawings (zoom, drag), a building's spec, the map as text.
import {ic} from './menu/icons.mjs';
import {corners} from './menu/geometry.mjs';
import {openWindow, closeWindow} from './window.mjs';

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const plain = k => k.replace(/_/g, ' ').replace(/ (m|m2)$/, (_, u) => u === 'm' ? ', m' : ', m²').replace(/^./, c => c.toUpperCase());
/** A spec to read: names as words, lists of numbers on one line, an outline as its number of points (the file itself has them all). */
export function specHTML(v, depth = 0){ const flat = x => x === null || typeof x !== 'object';
  if (flat(v)) return esc(v === true ? 'yes' : v === false ? 'no' : v === null || v === '' ? 'not given' : v);
  if (Array.isArray(v)) return !v.length ? 'none' : v.every(flat) ? esc(v.join(v.every(Number.isFinite) ? ' × ' : ', ')) : v.every(x => Array.isArray(x) && x.every(Number.isFinite)) ? `outline of ${v.length} points` : `<ol>${v.map(x => `<li>${specHTML(x, depth+1)}</li>`).join('')}</ol>`;
  const rows = Object.entries(v); if (!rows.length) return 'none';
  return depth ? `<dl>${rows.map(([k, x]) => `<dt>${esc(plain(k))}</dt><dd>${specHTML(x, depth+1)}</dd>`).join('')}</dl>` : rows.map(([k, x]) => flat(x) ? `<p><b>${esc(plain(k))}</b> ${specHTML(x)}</p>` : `<details${k === 'summary' ? ' open' : ''}><summary>${esc(plain(k))}</summary>${specHTML(x, 1)}</details>`).join(''); }

/** The CAD plan as a picture. shortcut: lines, outlines, circles and words, which is all these files hold; other shapes stay in the file. */
export function dxfPicture(text){ const t = text.split(/\r?\n/), out = [], box = [1e9, 1e9, -1e9, -1e9]; let e = null, line = null;
  const at = (x, y) => { box[0] = Math.min(box[0], x); box[1] = Math.min(box[1], -y); box[2] = Math.max(box[2], x); box[3] = Math.max(box[3], -y); return `${x},${-y}`; }, n = k => Number(e[k]) || 0;
  const done = () => { if (!e) return; const k = e[0];
    if (k === 'LINE') out.push(`<polyline points="${at(n(10), n(20))} ${at(n(11), n(21))}"/>`); else if (k === 'POLYLINE') line = {closed:n(70)&1, p:[]}; else if (k === 'VERTEX') line?.p.push(at(n(10), n(20)));
    else if (k === 'SEQEND' && line){ if (line.p.length > 1) out.push(`<${line.closed ? 'polygon' : 'polyline'} points="${line.p.join(' ')}"/>`); line = null; }
    else if (k === 'CIRCLE'){ const r = n(40); at(n(10)-r, n(20)-r); at(n(10)+r, n(20)+r); out.push(`<circle cx="${n(10)}" cy="${-n(20)}" r="${r}"/>`); }
    else if (k === 'TEXT'){ at(n(10), n(20)); out.push(`<text x="${n(10)}" y="${-n(20)}" font-size="${n(40) || .2}">${esc(e[1])}</text>`); } };
  for (let i = 0; i+1 < t.length; i += 2){ const c = +t[i], v = t[i+1].trim(); if (c === 0){ done(); e = {0:v}; } else if (e && !(c in e)) e[c] = v; } done();
  if (!out.length) return null; const w = box[2]-box[0] || 1, h = box[3]-box[1] || 1, m = Math.max(w, h)*.04;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box[0]-m} ${box[1]-m} ${w+2*m} ${h+2*m}" width="${w+2*m}" height="${h+2*m}"><g fill="none" stroke="#1d2b27" stroke-width="${Math.max(w, h)/900}">${out.filter(o => !o.startsWith('<text')).join('')}</g><g fill="#1d2b27" font-family="sans-serif">${out.filter(o => o.startsWith('<text')).join('')}</g></svg>`; }

/** url: the file. name, line: what stands above it. note: the proposal line. link(a): a link inside a page was pressed. */
export function openSheet({url, name, line = '', note = '', link}){
  const file = new URL(url, location.href), kind = /\.html$/.test(file.pathname) ? 'page' : /\.json$/i.test(file.pathname) ? 'spec' : 'picture', stop = new AbortController(), el = document.createElement('section');
  el.id = 'sheet'; el.tabIndex = -1; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-label', name);
  el.innerHTML = `<header><button type="button" class="btn" data-do="back">${ic('prev')}Back<kbd>Esc</kbd></button><div class="name"><h2>${esc(name)}</h2>${line ? `<p>${esc(line)}</p>` : ''}</div><div class="tools">${kind === 'picture' ? `<button type="button" class="btn" data-do="out" aria-label="Smaller">−</button><button type="button" class="btn" data-do="fit">Fit</button><button type="button" class="btn" data-do="in" aria-label="Larger">+</button>` : ''}${kind === 'page' ? '' : `<a class="btn gold" download href="${esc(file.href)}">${ic('down')}Save the file</a>`}</div></header><div class="stage ${kind}"${kind === 'page' ? '' : ' tabindex="0"'}${kind === 'picture' ? ` role="img" aria-label="${esc(name)}. Drag to move, plus and minus to come closer"` : ''}></div>${note ? `<p class="note">${esc(note)}</p>` : ''}${corners}`;
  const stage = el.querySelector('.stage'), v = {k:1, x:0, y:0, w:1, h:1, fit:1}; let paper = null, pads = 0;
  const say = (text, again) => { stage.innerHTML = `<p class="state" role="${again ? 'alert' : 'status'}">${esc(text)}${again ? '<button type="button" class="btn" data-do="again">Try again</button>' : ''}</p>`; };
  const put = () => { const W = stage.clientWidth, H = stage.clientHeight, w = v.w*v.k, h = v.h*v.k, keep = (p, a, A) => a <= A ? (A-a)/2 : Math.min(40, Math.max(A-a-40, p)); v.x = keep(v.x, w, W); v.y = keep(v.y, h, H); if (paper) paper.style.transform = `translate(${v.x.toFixed(1)}px,${v.y.toFixed(1)}px) scale(${v.k})`; };
  const fit = () => { v.fit = v.k = Math.min(stage.clientWidth/v.w, stage.clientHeight/v.h)*.97; put(); };
  const zoom = (f, X = stage.clientWidth/2, Y = stage.clientHeight/2) => { const k = Math.min(v.fit*14, Math.max(v.fit, v.k*f)), g = k/v.k; v.x = X-(X-v.x)*g; v.y = Y-(Y-v.y)*g; v.k = k; put(); };
  const show = (img, w, h) => { v.w = 1000; v.h = 1000*h/w; img.style.width = v.w+'px'; img.style.height = v.h+'px'; img.className = 'paper'; img.draggable = false; stage.replaceChildren(paper = img); fit(); };
  const picture = src => new Promise((res, rej) => { const i = new Image(); i.alt = ''; i.onload = () => res(i); i.onerror = () => rej(Error('no picture')); i.src = src; });
  async function load(){ paper = null; say(kind === 'page' ? 'Opening the page' : 'Opening the drawing');
    try { if (kind === 'page'){ const f = document.createElement('iframe'); f.title = name; f.src = file.href; stage.append(f); f.addEventListener('load', () => { stage.querySelector('.state')?.remove(); const d = f.contentDocument; if (!d) return; d.documentElement.classList.add('in-game'); f.focus();
          d.addEventListener('keydown', e => { if (e.code === 'Escape'){ e.preventDefault(); closeWindow(); } }); d.addEventListener('click', e => { const a = e.target.closest?.('a[href]'); if (a && !a.hasAttribute('download') && link?.(a)) e.preventDefault(); }); }); return; }
      if (/\.(svg|png|jpe?g|webp)$/i.test(file.pathname)){ const i = await picture(file.href); if (el.isConnected) show(i, i.naturalWidth || 841, i.naturalHeight || 594); return; }
      const r = await fetch(file, {signal:stop.signal}); if (!r.ok) throw Error(r.status); const text = await r.text(); if (!el.isConnected) return;
      if (kind === 'spec'){ stage.innerHTML = `<div class="reading">${specHTML(JSON.parse(text))}</div>`; return; }
      const svg = dxfPicture(text); if (!svg) throw Error('nothing to draw'); const u = URL.createObjectURL(new Blob([svg], {type:'image/svg+xml'})); try { const i = await picture(u); if (el.isConnected) show(i, i.naturalWidth, i.naturalHeight); } finally { URL.revokeObjectURL(u); }
    } catch (e){ if (!stop.signal.aborted && el.isConnected) say('This file did not arrive.', true); } }
  el.addEventListener('click', e => ({back:() => closeWindow(), in:() => zoom(1.5), out:() => zoom(1/1.5), fit, again:load})[e.target.closest('[data-do]')?.dataset.do]?.());
  if (kind === 'picture'){ const at = new Map(); let gap = 0; const spot = e => { const r = stage.getBoundingClientRect(); return [e.clientX-r.left, e.clientY-r.top]; };
    stage.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(-Math.sign(e.deltaY)*.2), ...spot(e)); }, {passive:false}); stage.addEventListener('dblclick', e => v.k > v.fit*1.05 ? fit() : zoom(3, ...spot(e)));
    stage.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; at.set(e.pointerId, spot(e)); gap = 0; stage.setPointerCapture(e.pointerId); });
    stage.addEventListener('pointermove', e => { const p = at.get(e.pointerId); if (!p) return; const q = spot(e); at.set(e.pointerId, q); if (at.size === 1){ v.x += q[0]-p[0]; v.y += q[1]-p[1]; put(); } else { const [a, b] = [...at.values()], d = Math.hypot(a[0]-b[0], a[1]-b[1]); if (gap) zoom(d/gap, (a[0]+b[0])/2, (a[1]+b[1])/2); gap = d; } });
    for (const n of ['pointerup', 'pointercancel']) stage.addEventListener(n, e => { at.delete(e.pointerId); gap = 0; }); }
  const move = {ArrowLeft:[1, 0], ArrowRight:[-1, 0], ArrowUp:[0, 1], ArrowDown:[0, -1]};
  const key = e => { if (kind !== 'picture' || e.ctrlKey || e.metaKey || e.altKey) return; const m = move[e.code]; if (m){ v.x += m[0]*70; v.y += m[1]*70; put(); } else if (e.key === '+' || e.key === '=') zoom(1.25); else if (e.key === '-') zoom(1/1.25); else if (e.key === '0') fit(); else return; e.preventDefault(); };
  // the controller: sticks move, the triggers come closer and go back; B closes (window.mjs)
  const pad = () => { pads = requestAnimationFrame(pad); const g = [...(navigator.getGamepads?.() || [])].find(p => p?.connected); if (!g) return; const s = i => Math.abs(g.axes[i] || 0) > .18 ? g.axes[i] : 0, x = s(0)+s(2), y = s(1)+s(3), z = (g.buttons[7]?.value || +!!g.buttons[7]?.pressed)-(g.buttons[6]?.value || +!!g.buttons[6]?.pressed); if (kind === 'picture'){ if (x || y){ v.x -= x*14; v.y -= y*14; put(); } if (z) zoom(1+z*.03); } else if (y) (stage.querySelector('iframe')?.contentWindow || stage).scrollBy(0, y*16); };
  document.body.append(el); addEventListener('resize', fit, {signal:stop.signal}); openWindow({el, key, close:() => { stop.abort(); cancelAnimationFrame(pads); el.remove(); }}); pads = requestAnimationFrame(pad); void load(); }
