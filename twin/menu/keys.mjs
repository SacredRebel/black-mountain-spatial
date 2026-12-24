// Every key of the game in one small list: shown in Settings, changed there, kept on the device. Pure, tested in tests/menu-keys.test.mjs.
// Shared with Lemuria Worlds, see icons.mjs. A row: id, icon, name, the standard key (a KeyboardEvent.code).
export const KEYS = [
  ['forward', 'foot', 'Walk forward', 'KeyW'], ['back', 'foot', 'Walk back', 'KeyS'], ['left', 'prev', 'Step left', 'KeyA'], ['right', 'next', 'Step right', 'KeyD'],
  ['sprint', 'wing', 'Run', 'ShiftLeft'], ['jump', 'hill', 'Jump', 'Space'], ['use', 'wave', 'Use, enter, talk', 'KeyE'],
  ['camera', 'eye', 'Change camera', 'KeyC'], ['rest', 'fire', 'Rest in the circle', 'KeyR'], ['menu', 'menu', 'Open the menu', 'Tab'],
];
export const standard = (rows = KEYS) => Object.fromEntries(rows.map(([id, , , code]) => [id, code]));
const TAKEN = /^(Escape|Enter|Meta|OS|F\d+|ContextMenu|PrintScreen|Arrow)/;   // these keep one meaning everywhere: back, open, the system, choosing
export const allowed = code => typeof code === 'string' && /^[A-Za-z][A-Za-z0-9]{0,24}$/.test(code) && !TAKEN.test(code);
/** What was kept on the device, repaired: unknown rows go, a row without a good key or with one used twice gets its standard back. */
export function readKeys(kept, rows = KEYS){
  const base = standard(rows), out = {...base}, k = kept && typeof kept === 'object' ? kept : {};
  for (const id in base) if (allowed(k[id])) out[id] = k[id];
  return new Set(Object.values(out)).size === Object.keys(out).length ? out : base;
}
/** A new key for one row. A key already in use swaps places with it. */
export function change(keys, id, code){
  if (!(id in keys) || !allowed(code)) return keys;
  const other = Object.keys(keys).find(k => keys[k] === code), next = {...keys, [id]: code}; if (other && other !== id) next[other] = keys[id];
  return next;
}
const NAMES = {ShiftLeft:'Shift', ShiftRight:'Shift', ControlLeft:'Ctrl', ControlRight:'Ctrl', AltLeft:'Alt', AltRight:'Alt', ArrowUp:'↑', ArrowDown:'↓', ArrowLeft:'←', ArrowRight:'→', Backquote:'`', Minus:'-', Equal:'=', BracketLeft:'[', BracketRight:']', Semicolon:';', Quote:"'", Comma:',', Period:'.', Slash:'/', Backslash:'\\', CapsLock:'Caps', Backspace:'⌫'};
export const nameOf = code => NAMES[code] || String(code || '').replace(/^(Key|Digit|Numpad(?=\d))/, '');
/** The same actions on a controller, for the labels when the last thing touched was a controller. */
export const PAD = {jump:'A', use:'RB', camera:'Y', sprint:'LB', rest:'View', menu:'Start', enter:'A', back:'B', prev:'LB', next:'RB'};
