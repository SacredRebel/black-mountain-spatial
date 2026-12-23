// The design brief: what a person asked for, as data. Text and speech both arrive here as words.
// The parser is a fixed grammar, so it works offline and never invents: whatever it did not understand is listed back.
// A language model or an agent may write the brief instead; it passes the same validateBrief, so nothing downstream trusts its author.
export const SCHEMA = 'lemuria-arch-brief/1';
export const LIMITS = {sweep: [100, 300], roomDepth: [4.2, 8], gallery: [1.8, 3.2], area: [4, 220], rooms: 14, low: [2.7, 3.6], high: [3.4, 6.4], total: 1200, trees: 24};
/** use -> how the planner treats it. zone: active rooms go left of the door, calm ones right, service stays near it. */
export const USES = {
  entry: {zone: 'entry', area: 28, name: 'Entry hall', words: ['entry hall', 'entrance hall', 'entry', 'foyer', 'lobby', 'reception']},
  studio: {zone: 'active', area: 80, name: 'Studio', words: ['weaving studio', 'art studio', 'craft studio', 'studio', 'workshop', 'makers room', 'loom room']},
  kitchen: {zone: 'active', area: 40, name: 'Kitchen', words: ['dye kitchen', 'teaching kitchen', 'kitchen']},
  dining: {zone: 'active', area: 36, name: 'Dining room', words: ['dining room', 'dining hall', 'cafe']},
  library: {zone: 'calm', area: 34, name: 'Library', words: ['yarn library', 'seed library', 'reading room', 'library']},
  teaching: {zone: 'calm', area: 40, name: 'Teaching room', words: ['teaching room', 'classroom', 'class room', 'seminar room', 'meeting room']},
  quiet: {zone: 'calm', area: 20, name: 'Quiet room', words: ['quiet room', 'meditation room', 'retreat room']},
  lounge: {zone: 'calm', area: 36, name: 'Living room', words: ['living room', 'lounge', 'gathering room', 'sitting room']},
  bedroom: {zone: 'calm', area: 22, name: 'Bedroom', words: ['guest bedroom', 'guest room', 'bedroom']},
  office: {zone: 'service', area: 16, name: 'Office', words: ['office']},
  wc: {zone: 'service', area: 12, name: 'Accessible washroom', words: ['accessible washroom', 'washroom', 'bathroom', 'toilet', 'restroom', 'wc']},
  store: {zone: 'service', area: 14, name: 'Store', words: ['store room', 'storeroom', 'storage', 'store', 'pantry']},
};
export const FINISHES = {
  walls: {rammed_earth: ['rammed earth', 'earth walls', 'earthen'], limestone: ['limestone', 'stone walls', 'stone'], timber: ['timber walls', 'cedar walls', 'wood walls'], plaster: ['lime plaster', 'limewash', 'plaster']},
  roof: {seam: ['bronze roof', 'metal roof', 'standing seam'], shingle: ['shingle roof', 'cedar roof', 'timber roof', 'wooden roof'], planted: ['planted roof', 'green roof', 'living roof']},
  floor: {travertine: ['stone floor', 'travertine'], oak: ['oak floor', 'wood floor', 'timber floor'], limecrete: ['limecrete', 'lime floor', 'earth floor']},
};
export const DEFAULTS = {schema: SCHEMA, id: 'untitled', name: 'Untitled building', purpose: '', type: 'community', form: {kind: 'arc', sweep: 210, gallery: 2.2, roomDepth: 6}, rooms: [], roof: {low: 2.9, high: 5.6, covering: 'seam'},
  materials: {walls: 'rammed_earth', partition: 'plaster', floor: 'travertine'}, court: {water: true, garden: 'dye plants', trees: 7}, references: [], notes: []};
const num = '(\\d+(?:\\.\\d+)?)', clamp = (v, [a, b]) => Math.min(b, Math.max(a, v)), SQFT = 0.092903;
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
const COUNT = {a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6};
const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const allWords = Object.entries(USES).flatMap(([use, u]) => u.words.map((w) => [w, use])).sort((a, b) => b[0].length - a[0].length);
const roomWord = '(' + allWords.map(([w]) => esc(w)).join('|') + ')s?';
export const useOf = (w) => allWords.find(([k]) => k === w.replace(/s$/, '') || k === w)?.[1] ?? null;
const title = (t) => t.replace(/^./, (c) => c.toUpperCase());
const metres2 = (v, unit) => /ft|feet|foot/.test(unit) ? v * SQFT : v;
const AREA = num + '\\s*(square met(?:er|re)s|sq(?:uare)?\\.? ?(?:m|ft|feet)|m2|m²|square feet|ft2|sqm|sqft)';

export function freshId(brief, use) { let n = 1; const ids = new Set(brief.rooms.map((r) => r.id)); while (ids.has(use + (n > 1 ? '-' + n : ''))) n++; return use + (n > 1 ? '-' + n : ''); }
function addRoom(b, word, area, count = 1) {
  const use = useOf(word), made = [];
  for (let i = 0; i < count; i++) { const id = freshId(b, use), base = title(word.replace(/s$/, '')), name = b.rooms.some((r) => r.name === base) ? base + ' ' + (b.rooms.filter((r) => r.name.startsWith(base)).length + 1) : base;
    b.rooms.push({id, name, use, area: Math.round(clamp(area ?? USES[use].area, LIMITS.area) * 10) / 10}); made.push(name); }
  return made;
}
/** Longest phrase first, and each word is read once: “stone floor” is a floor, never also stone walls. */
const PHRASES = Object.entries(FINISHES).flatMap(([slot, set]) => Object.entries(set).flatMap(([key, words]) => words.map((w) => [slot, key, w]))).sort((a, b) => b[2].length - a[2].length);
const finishIn = (t) => { const hits = []; let rest = t; for (const [slot, key, w] of PHRASES) { const re = new RegExp('\\b' + esc(w) + '\\b'); if (re.test(rest) && !hits.some((h) => h[0] === slot)) { hits.push([slot, key, w]); rest = rest.replace(re, ' · '); } } return hits; };

/** A new building from a paragraph. Returns {brief, understood: [...], notUnderstood: [...]}. */
export function briefFromText(text, {name, id} = {}) {
  const raw = String(text ?? '').slice(0, 4000), t = ' ' + raw.toLowerCase().replace(/\s+/g, ' ') + ' ', b = structuredClone(DEFAULTS), ok = [], used = [];
  const take = (re, f) => { let m; const g = new RegExp(re, 'g'); while ((m = g.exec(t))) { if (used.some(([a, z]) => m.index < z && m.index + m[0].length > a)) continue; if (f(m) !== false) used.push([m.index, m.index + m[0].length]); } };
  const called = raw.match(/\b(?:called|named)\s+(?:the\s+)?["“]?([A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*){0,4})/); b.name = name ?? called?.[1] ?? 'New Lemuria building'; b.id = id ?? slug(b.name); b.purpose = raw.split(/(?<=[.!?])\s/)[0].slice(0, 240);
  if (called) ok.push('Name: ' + b.name);
  take('\\b(crescent|curved|arc|horseshoe)\\b', () => { b.form.kind = 'arc'; }); take('\\b(nearly closed ring|ring|circular|round)\\b(?! table)', () => { b.form.kind = 'arc'; b.form.sweep = 290; });
  take('\\b(longhouse|long house|straight|linear|bar building)\\b', () => { b.form.kind = 'bar'; });
  take(num + '\\s*(?:degree|°)s?', (m) => { b.form.sweep = clamp(+m[1], LIMITS.sweep); });
  ok.push(b.form.kind === 'bar' ? 'Form: a straight building along a terrace' : `Form: a curved building, ${b.form.sweep}° around a court`);
  // Rooms: "a weaving studio of 90 square metres", "two quiet rooms", "dye kitchen (45 m2)"
  take('\\b(a|an|one|two|three|four|five|six|\\d)?\\s*(?:(?:large|small|big|bright|calm|open)\\s+)?' + roomWord + '(?:\\s*(?:of|with|at|about|,|\\()?\\s*(?:about\\s*)?' + AREA + ')?', (m) => {
    const n = COUNT[m[1]] ?? (+m[1] || 1), area = m[3] ? metres2(+m[3], m[4]) : undefined, names = addRoom(b, m[2], area, Math.min(n, 6)); ok.push(`Room: ${names.join(', ')}${area ? ` (${Math.round(area)} m²)` : ` (${USES[useOf(m[2])].area} m², the usual size)`}`); });
  for (const [slot, key, w] of finishIn(t)) { if (slot === 'roof') b.roof.covering = key; else b.materials[slot] = key; ok.push(`${title(slot)}: ${w}`); const i = t.indexOf(w); used.push([i, i + w.length]); }
  take('roof (?:that )?(?:rises|rising|up|lifts)(?: up)? to (?:about )?' + num + '\\s*(m|met(?:er|re)s?|ft|feet)', (m) => { b.roof.high = clamp(/f/.test(m[2]) ? +m[1] * .3048 : +m[1], LIMITS.high); ok.push(`Roof: rises to ${b.roof.high} m inside`); });
  take('\\b(reflecting pool|pool|pond|water)\\b', () => { b.court.water = true; }); take('\\bno (?:pool|water|pond)\\b', () => { b.court.water = false; }); ok.push('Court: ' + (b.court.water ? 'with a reflecting pool' : 'no water'));
  take('\\b(dye garden|dye plants|herb garden|kitchen garden|native garden|orchard)\\b', (m) => { b.court.garden = m[1].replace('garden', 'plants').replace('dye plants plants', 'dye plants'); ok.push('Garden: ' + m[1]); });
  take(num + '\\s*(?:olive |oak |redbud )?trees?', (m) => { b.court.trees = clamp(+m[1], [0, LIMITS.trees]); ok.push('Trees: ' + b.court.trees); });
  if (!b.rooms.some((r) => r.use === 'entry')) { b.rooms.unshift({id: 'entry', name: 'Entry hall', use: 'entry', area: USES.entry.area}); b.notes.push('An entry hall was added: every building needs one.'); }
  if (!b.rooms.some((r) => r.use === 'wc')) { b.rooms.push({id: 'wc', name: 'Accessible washroom', use: 'wc', area: USES.wc.area}); b.notes.push('An accessible washroom was added.'); }
  const left = raw.slice(b.purpose.length).toLowerCase().split(/\.(?!\d)|[;,\n]|\band\b/).map((q) => q.trim()).filter((q) => q.split(' ').length > 2 && !used.some(([a, z]) => { const i = t.indexOf(q); return i >= 0 && a < i + q.length && z > i; }));
  b.source = {text: raw, parsedBy: 'archgen grammar 1'};
  return {brief: b, understood: ok, notUnderstood: left};
}

/** A spoken or typed change to an existing brief. Returns {kind: 'preview', brief, message} or {kind: 'unsupported', message}. Nothing is applied until the caller confirms. */
export function refine(brief, text) {
  if (typeof text !== 'string' || text.length > 240) return {kind: 'unsupported', message: 'Say one short change at a time.'};
  const t = text.toLowerCase().replace(/[?.!]+$/, '').replace(/\s+/g, ' ').trim(), b = structuredClone(brief), done = (message) => { const errors = validateBrief(b); return errors.length ? {kind: 'unsupported', message: errors[0]} : JSON.stringify(b) === JSON.stringify(brief) ? {kind: 'unsupported', message: 'That is already how it is.'} : {kind: 'preview', brief: b, message}; };
  const find = (w) => { const q = w.replace(/^the /, ''); return b.rooms.find((r) => r.name.toLowerCase() === q) ?? b.rooms.find((r) => r.name.toLowerCase().includes(q)) ?? b.rooms.find((r) => r.use === useOf(q)); };
  let m;
  if ((m = t.match(new RegExp('^add (a|an|one|two|three)?\\s*' + roomWord + '(?:\\s*(?:of|with|at)?\\s*' + AREA + ')?$')))) { if (b.rooms.length + (COUNT[m[1]] ?? 1) > LIMITS.rooms) return {kind: 'unsupported', message: `A building can have ${LIMITS.rooms} rooms at most here.`}; return done('Add ' + addRoom(b, m[2], m[3] ? metres2(+m[3], m[4]) : undefined, COUNT[m[1]] ?? 1).join(' and ')); }
  if ((m = t.match(/^(?:remove|delete|take out) (.+)$/)) && !/pool|water/.test(m[1])) { const r = find(m[1]); if (!r) return {kind: 'unsupported', message: `There is no “${m[1]}” in this building.`}; if (r.use === 'entry' || (r.use === 'wc' && b.rooms.filter((q) => q.use === 'wc').length === 1)) return {kind: 'unsupported', message: `${r.name} stays: the building needs one.`}; b.rooms = b.rooms.filter((q) => q !== r); return done('Remove ' + r.name); }
  if ((m = t.match(new RegExp('^(?:make|set|change) (.+?) (?:to )?' + AREA + '$')))) { const r = find(m[1]); if (!r) return {kind: 'unsupported', message: `There is no “${m[1]}” in this building.`}; const from = r.area; r.area = Math.round(clamp(metres2(+m[2], m[3]), LIMITS.area) * 10) / 10; return done(`${r.name}: ${from} to ${r.area} m²`); }
  if ((m = t.match(/^make (.+?) (?:(\d{1,3}) ?(?:%|percent) )?(much )?(bigger|larger|smaller)$/))) { const r = find(m[1]); if (!r) return {kind: 'unsupported', message: `There is no “${m[1]}” in this building.`}; const k = (m[2] ? +m[2] : m[3] ? 50 : 20) / 100, from = r.area; r.area = Math.round(clamp(r.area * (m[4] === 'smaller' ? 1 - Math.min(k, .8) : 1 + k), LIMITS.area) * 10) / 10; return done(`${r.name}: ${from} to ${r.area} m²`); }
  if ((m = t.match(/^(?:rename|call) (.+?) (?:to|as) (.+)$/))) { const r = find(m[1]); if (!r) return {kind: 'unsupported', message: `There is no “${m[1]}” in this building.`}; const from = r.name; r.name = title(m[2].replace(/[^a-z0-9' -]/g, '').slice(0, 40)); return done(`Rename ${from} to ${r.name}`); }
  if ((m = t.match(new RegExp('^(?:raise|lower|set|make) the roof (?:to|up to|rise to) ' + num + '\\s*(m|met(?:er|re)s?|ft|feet)$')))) { b.roof.high = Math.round(clamp(/f/.test(m[2]) ? +m[1] * .3048 : +m[1], LIMITS.high) * 100) / 100; return done(`Roof rises to ${b.roof.high} m inside`); }
  if (/^(raise|lift|lower) the roof$/.test(t)) { b.roof.high = Math.round(clamp(b.roof.high + (t.startsWith('lower') ? -.5 : .5), LIMITS.high) * 100) / 100; return done(`Roof rises to ${b.roof.high} m inside`); }
  if ((m = t.match(new RegExp('^(?:open|close|curve|bend|set|make) (?:it|the building|the curve)(?: to)? ' + num + ' ?(?:degrees|°)$')))) { b.form.kind = 'arc'; b.form.sweep = clamp(+m[1], LIMITS.sweep); return done(`Curve: ${b.form.sweep}° around the court`); }
  if (/^(make it |make the building )?(straight|a longhouse|a long house)$/.test(t)) { b.form.kind = 'bar'; return done('A straight building along a terrace'); }
  if (/^(make it |make the building )?(curved|a crescent|round)$/.test(t)) { b.form.kind = 'arc'; return done('A crescent around a court'); }
  if (/^(add|remove|no) (the |a )?(reflecting )?(pool|water)$/.test(t)) { b.court.water = t.startsWith('add'); return done(b.court.water ? 'Add the reflecting pool' : 'Remove the reflecting pool'); }
  if ((m = t.match(/^(?:plant|set|make it) (\d{1,2}) trees$/))) { b.court.trees = clamp(+m[1], [0, LIMITS.trees]); return done(b.court.trees + ' trees'); }
  if (/^(use|make|change|set|try|give it)\b/.test(t)) { const f = finishIn(t); if (f.length) { for (const [slot, key] of f) { if (slot === 'roof') b.roof.covering = key; else b.materials[slot] = key; } return done(f.map(([s, , w]) => `${title(s)}: ${w}`).join(', ')); } }
  return {kind: 'unsupported', message: 'I did not understand that. Try “make the weaving studio bigger”, “add a quiet room”, “use limestone walls”, “raise the roof to 6 metres” or “curve it 240 degrees”.'};
}

export function validateBrief(b) {
  const e = [], n = (v, [lo, hi]) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;
  if (!b || typeof b !== 'object' || b.schema !== SCHEMA) return ['This is not a Lemuria design brief.'];
  if (!/^[a-z0-9][a-z0-9-]{1,47}$/.test(b.id ?? '')) e.push('The id needs 2 to 48 lowercase letters, numbers or dashes.');
  if (typeof b.name !== 'string' || !b.name.trim() || b.name.length > 60 || /[<>\u0000-\u001f]/.test(b.name)) e.push('The building needs a plain name of up to 60 characters.');
  if (!['arc', 'bar'].includes(b.form?.kind) || !n(b.form.sweep, LIMITS.sweep) || !n(b.form.gallery, LIMITS.gallery) || !n(b.form.roomDepth, LIMITS.roomDepth)) e.push('The form is outside what this generator can draw.');
  if (!n(b.roof?.low, LIMITS.low) || !n(b.roof?.high, LIMITS.high) || b.roof.high < b.roof.low + .4 || !FINISHES.roof[b.roof.covering]) e.push('The roof is outside what this generator can draw.');
  if (!FINISHES.walls[b.materials?.walls] || !FINISHES.walls[b.materials?.partition] || !FINISHES.floor[b.materials?.floor]) e.push('A material is not in the catalogue.');
  if (!Array.isArray(b.rooms) || b.rooms.length < 2 || b.rooms.length > LIMITS.rooms) { e.push(`A building needs 2 to ${LIMITS.rooms} rooms.`); return e; }
  const ids = new Set(); for (const r of b.rooms) { if (!USES[r.use] || !n(r.area, LIMITS.area) || typeof r.name !== 'string' || !r.name || r.name.length > 40 || /[<>\u0000-\u001f]/.test(r.name) || ids.has(r.id)) e.push(`Room “${String(r.name).slice(0, 40)}” is not valid.`); ids.add(r.id); }
  if (new Set(b.rooms.map((r) => r.name)).size !== b.rooms.length) e.push('Two rooms have the same name.');
  if (b.rooms.filter((r) => r.use === 'entry').length !== 1) e.push('The building needs exactly one entry hall.');
  if (b.rooms.reduce((a, r) => a + r.area, 0) > LIMITS.total) e.push(`The rooms add up to more than ${LIMITS.total} m².`);
  for (const r of b.references ?? []) if (!r.sha256 || !r.rights) e.push('A reference picture has no recorded rights.');
  return e;
}
