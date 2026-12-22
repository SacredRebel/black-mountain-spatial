// Draws sheet-components.svg: one A3 landscape board (420 x 297 mm) with every component in plan at its defaults.
// Run: node draw-components.mjs     View: rsvg-convert -w 1800 sheet-components.svg -o /tmp/sheet.png
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { COMPONENTS, LANGUAGE_NOTE } from './lemuria-components.mjs';

const W = 420, H = 297, M = 8, COLS = 6, ROWS = 4, TOP = 24;
const cw = (W - 2 * M) / COLS, ch = (H - TOP - M) / ROWS;
const FILL = { stone: '#d8cfba', soil: '#8a6a47', timber: '#b88a4e', water: '#8fc3cf', glass: '#c9e6ec', foliage: '#86a96b', metal: '#7a7a7a', roof: '#a99a80', 'rammed-earth': '#c99d6e' };
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const f = (v) => Number(v.toFixed(3));
const trunc = (s, n) => (s.length > n ? s.slice(0, n - 1) + '…' : s);
const fmt = (v) => (Math.round(v * 100) / 100).toString();

const shape = (s) => {
  const fill = FILL[s.material] ?? '#ccc', a = `fill="${fill}" stroke="#3b3326" stroke-width="0.12" vector-effect="non-scaling-stroke"`;
  if (s.type === 'box') return `<rect x="${f(s.cx - s.sx / 2)}" y="${f(s.cz - s.sz / 2)}" width="${s.sx}" height="${s.sz}" ${a}/>`;
  if (s.type === 'cylinder') return `<circle cx="${s.cx}" cy="${s.cz}" r="${s.r}" ${a}/>`;
  return `<polygon points="${s.pts.map((p) => p.join(',')).join(' ')}" ${a}/>`;
};

let body = '';
COMPONENTS.forEach((c, i) => {
  const g = c.generate(), col = i % COLS, row = Math.floor(i / COLS), x0 = M + col * cw, y0 = TOP + row * ch;
  const pw = cw - 12, ph = ch - 8 - 17 - 7; // plan box inside the cell (room for dimension lines)
  const s = Math.min(pw / g.footprint.width, ph / g.footprint.depth);
  const cx = x0 + cw / 2 - 2.5, cy = y0 + 9 + 2 + ph / 2;
  const sorted = [...g.solids].sort((a, b) => a.y1 - b.y1 || a.y0 - b.y0);
  const bars = [0.5, 1, 2, 5, 10].filter((L) => L * s <= 12), L = bars[bars.length - 1] ?? 0.5;
  const hw = (g.footprint.width * s) / 2, hd = (g.footprint.depth * s) / 2;
  const rules = g.checks.filter((k) => k.level === 'rule');
  body += `<g>
<rect x="${f(x0 + 0.8)}" y="${f(y0 + 0.8)}" width="${f(cw - 1.6)}" height="${f(ch - 1.6)}" fill="#fffdf8" stroke="#b9ad92" stroke-width="0.25"/>
<text x="${f(x0 + 3)}" y="${f(y0 + 5.2)}" font-size="2.8" font-weight="700" fill="#2f3b2a">${esc(trunc(c.name, 34))}</text>
<text x="${f(x0 + 3)}" y="${f(y0 + 8.4)}" font-size="2" fill="#6a6250">${esc(c.id)} · ${c.kind} · ${esc(c.topic)}</text>
<rect x="${f(x0 + cw - 4 - L * s)}" y="${f(y0 + 3.2)}" width="${f(L * s)}" height="1" fill="#3b3326"/>
<text x="${f(x0 + cw - 4 - L * s)}" y="${f(y0 + 2.7)}" font-size="1.8" fill="#3b3326">${L} m</text>
<g transform="translate(${f(cx)} ${f(cy)}) scale(${f(s)})">${sorted.map(shape).join('')}</g>
<g stroke="#a33" stroke-width="0.2" fill="none"><path d="M${f(cx - hw)} ${f(cy + hd + 2.5)}H${f(cx + hw)}M${f(cx - hw)} ${f(cy + hd + 1.5)}v2M${f(cx + hw)} ${f(cy + hd + 1.5)}v2"/><path d="M${f(cx + hw + 2.5)} ${f(cy - hd)}V${f(cy + hd)}M${f(cx + hw + 1.5)} ${f(cy - hd)}h2M${f(cx + hw + 1.5)} ${f(cy + hd)}h2"/></g>
<text x="${f(cx)}" y="${f(cy + hd + 5.2)}" font-size="2.2" fill="#a33" text-anchor="middle">${fmt(g.footprint.width)} m</text>
<text transform="translate(${f(cx + hw + 5.2)} ${f(cy)}) rotate(90)" font-size="2.2" fill="#a33" text-anchor="middle">${fmt(g.footprint.depth)} m</text>
<text x="${f(x0 + 3)}" y="${f(y0 + ch - 11.5)}" font-size="2.1" font-weight="700" fill="#2f3b2a">${fmt(g.footprint.width)} x ${fmt(g.footprint.depth)} m plan, ${fmt(g.height)} m high, scale 1:${Math.round(1000 / s)}</text>
${rules.slice(0, 3).map((k, j) => `<text x="${f(x0 + 3)}" y="${f(y0 + ch - 8 + j * 3)}" font-size="1.9" fill="#4a4435">${esc(trunc(k.text, 56))}</text>`).join('\n')}
</g>
`;
});

const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}mm" height="${H}mm" viewBox="0 0 ${W} ${H}" font-family="DejaVu Sans, Arial, sans-serif">
<rect width="${W}" height="${H}" fill="#f6f1e4"/>
<text x="${M}" y="11" font-size="7" font-weight="700" fill="#243020">Lemuria World Builder: parametric component library (L61 proposal)</text>
<text x="${M}" y="16.5" font-size="2.7" fill="#4a4435">24 components at default parameters, plan view, front (+Z) at the bottom of each drawing, roofed buildings drawn as roof plans, metres, each at its own scale (see scale bar). Footprints are the exact bounding boxes the builder would use.</text>
<text x="${M}" y="20.5" font-size="2.7" fill="#4a4435">${esc(LANGUAGE_NOTE)} Concept geometry for layout; not engineering, survey or construction documentation.</text>
<text x="${W - M}" y="11" font-size="3" text-anchor="end" fill="#6a6250">A3 landscape 1 of 1</text>
${body}</svg>
`;
writeFileSync(fileURLToPath(new URL('./sheet-components.svg', import.meta.url)), svg);
console.log('wrote sheet-components.svg');
