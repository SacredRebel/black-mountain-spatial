// How a browser check uses the map: through the game menu, as a visitor does (Playwright reaches into its shadow root by itself).
export const WAIT = 120000;
export const ready = async p => { await p.waitForFunction(() => window.__twin?.menu, null, {timeout:WAIT}); await p.evaluate(() => window.__twin.conceptsReady); await p.waitForFunction(() => window.__twin.collection.length > 0, null, {timeout:WAIT}); };
/** Where the menu is: circle, hud, or part/tab. */
export const at = p => p.evaluate(() => { const m = window.__twin.menu.menu; return m.part+(m.tab ? '/'+m.tab : ''); });
export const show = (p, part, tab, id) => p.evaluate(([a, b, c]) => window.__twin.menu.menu.show(a, b ?? undefined, c ?? undefined), [part, tab, id]);
/** The rows of the list: id and name. */
export const rows = p => p.evaluate(() => [...window.__twin.menu.menu.root.querySelectorAll('main [data-pick]')].map(b => ({id:b.dataset.pick, name:(b.querySelector('b') || b).textContent.trim()})));
export const allRows = async p => { for (let i = 0; i < 40; i++){ const more = p.locator('#menu [data-more]'); if (!await more.count()) break; await more.evaluate(b => b.click()); } return rows(p); };
export const pick = (p, id) => p.evaluate(id => { const m = window.__twin.menu.menu; m.pick(id); if (innerWidth < 700) m.root.querySelector('.sheet')?.closest('#m')?.parentElement.classList.add('up'); }, id);   // on a phone the card of a row comes up over the list
export const text = (p, q = '#detail') => p.evaluate(q => [...window.__twin.menu.menu.root.querySelectorAll(q)].map(e => e.textContent).join(' ').replace(/\s+/g, ' ').trim(), q);
export const find = async (p, words) => { if (await at(p) !== 'map/places') await show(p, 'map', 'places'); await p.locator('#menu [data-find]').fill(words); await p.waitForTimeout(400); };
/** Waits until the card of a place (or world) says this. */
export const card = (p, name, ms = 30000) => p.waitForFunction(([n, f]) => { const m = window.__twin.menu.menu, d = m.root.querySelector('#detail'); return m.open && d && new RegExp(n, f).test(d.textContent); }, name instanceof RegExp ? [name.source, name.flags] : [name, ''], {timeout:ms});
export const button = (p, name) => p.locator('#menu main .btn, #menu #detail button, #menu #foot button').filter({hasText:name}).first();
/** Presses it as a click does, wherever the slow test machine has got to with its pictures. */
export const press = async (p, name) => { const b = button(p, name); await b.waitFor({state:'attached', timeout:30000}); await b.evaluate(e => e.click()); };
export const land = async (p, which) => { if (!/^map/.test(await at(p))) await show(p, 'map', 'places'); await p.locator(`#menu [data-side="${which}"]`).evaluate(e => e.click()); await p.waitForTimeout(600); };
export const which = p => p.evaluate(() => window.__twin.menu.menu.root.querySelector('[data-side][aria-pressed="true"]')?.dataset.side);
/** What the map knows about a spot, in the reading panel. */
export const reading = (p, tab = 'ins') => p.evaluate(t => window.__twin.menu.sheet('tools', t), tab);
export const walking = p => p.waitForFunction(() => window.__twin.menu.menu.part === 'hud', null, {timeout:30000});
