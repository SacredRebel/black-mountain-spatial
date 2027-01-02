// Where an animal is and what it does at each part of the day. Pure: the hour and the animal's number come in.
export const PARTS = ['first-light', 'morning', 'midday', 'afternoon', 'golden', 'night'];
const STARTS = [5, 7, 11, 14.5, 17.2, 20];

export function partOf(hour) {
  const h = ((hour % 24) + 24) % 24;
  for (let i = STARTS.length - 1; i >= 0; i--) if (h >= STARTS[i]) return PARTS[i];
  return 'night';
}
/** The same number in every browser for the same words: 0 <= n < 1. All chance in the kit comes from here. */
export function chance(...of) {
  let h = 2166136261;
  for (const c of of.join('|')) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  h = Math.imul(h ^ (h >>> 16), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
// part -> [place, doing], in the order of PARTS. Section 5 of the plan.
const LIFE = {
  farm: [['home', 'graze'], ['home', 'graze'], ['shade', 'lie'], ['home', 'graze'], ['house', 'idle'], ['house', 'sleep']],
  deer: [['open', 'graze'], ['trees', 'idle'], ['shade', 'lie'], ['shade', 'lie'], ['open', 'graze'], ['open', 'graze']],
  bear: [['stream', 'idle'], ['berries', 'graze'], ['den', 'sleep'], ['home', 'graze'], ['stream', 'idle'], ['den', 'sleep']],
  dusk: [['den', 'idle'], ['den', 'hidden'], ['den', 'sleep'], ['den', 'hidden'], ['home', 'idle'], ['home', 'idle']],
};
/**
 * The plan of one animal: {part, doing, at: [x, y], r}.
 * entry: a line of the list ({id, home, r?, pen?, day?}); places: the list's places; id: the animal's own name, which makes it
 * up to 12 minutes early or late.
 */
export function planOf(entry, life, hour, id, places = {}) {
  const part = partOf(hour + (chance(id, 'late') - .5) * .4), i = PARTS.indexOf(part);
  const [name, doing] = entry.day?.[part] ?? (LIFE[life] ?? LIFE.farm)[i];
  const place = places[name] ?? places[entry.pen] ?? {at: entry.home, r: entry.r ?? 8};
  return {part, doing, at: place.at, r: place.r ?? 8};
}
