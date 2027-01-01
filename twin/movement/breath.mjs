// Breath patterns for the player's person. A phase lasts `s` seconds and ends at the named levels (belly, chest, arms, lean: 0..1);
// what it does not name stays as it was. The first phase starts where the last one ended, so every pattern loops without a jump.
// base: the kit move held underneath. hands: where the hands are (avatar-pack/breath-body.ts).
const In = (s, to, word = 'In') => ({ word, s, ...to }), Out = (s, to, word = 'Out') => ({ word, s, ...to }), Hold = s => ({ word: 'Hold', s });
const many = (n, ...phases) => Array(n).fill(phases).flat();
export const CARE = 'Sit or lie down. Stop if you feel dizzy.';
const LIST = [
  { id: 'belly', name: 'Belly breath', base: 'meditate', hands: 'rest', phases: [In(4, { belly: 1, chest: 0 }), Hold(1), Out(6, { belly: 0 })] },
  { id: 'chest', name: 'Chest breath', base: 'meditate', hands: 'chest', phases: [In(4, { chest: 1, belly: 0 }), Hold(1), Out(5, { chest: 0 })] },
  { id: 'wave', name: 'Three-part wave', base: 'meditate', hands: 'both', phases: [In(2.5, { belly: 1, chest: 0 }, 'In: belly'), In(2.5, { chest: .55 }, 'In: ribs'), In(2, { chest: 1, arms: 1 }, 'In: upper chest'), Out(2.5, { chest: .5, arms: 0 }, 'Out: upper chest'), Out(2.5, { chest: 0 }, 'Out: ribs'), Out(3, { belly: 0 }, 'Out: belly')] },
  { id: 'box', name: 'Box breath 4-4-4-4', base: 'meditate', hands: 'rest', phases: [In(4, { belly: .9, chest: .8 }), Hold(4), Out(4, { belly: 0, chest: 0 }), Hold(4)] },
  { id: 'four-seven-eight', name: '4-7-8 breath', base: 'meditate', hands: 'rest', phases: [In(4, { belly: 1, chest: .6 }), Hold(7), Out(8, { belly: 0, chest: 0 })] },
  { id: 'nostril', name: 'Alternate nostril', base: 'meditate', hands: 'nose', eyes: true, phases: [['left', 'right'], ['right', 'left']].flatMap(([a, b]) => [{ ...In(4, { belly: .9, chest: .6 }, 'In ' + a), open: a }, { ...Hold(2), open: 'none' }, { ...Out(5, { belly: 0, chest: 0 }, 'Out ' + b), open: b }]) },
  { id: 'fire', name: 'Breath of fire', base: 'meditate', hands: 'rest', care: CARE, phases: [...many(18, Out(.22, { belly: 0, chest: .15 }), In(.42, { belly: .75 })), In(3, { belly: 1, chest: .7 }, 'In'), Out(4, { belly: 0, chest: 0 }, 'Rest')] },
  { id: 'humming', name: 'Humming breath', base: 'meditate', hands: 'ears', eyes: true, phases: [In(4, { belly: 1, chest: .5 }), Out(10, { belly: 0, chest: 0 }, 'Hum')] },
  { id: 'ocean', name: 'Ocean breath', base: 'meditate', hands: 'rest', eyes: true, tuck: .16, phases: [In(5, { belly: .8, chest: 1 }), Hold(1), Out(7, { belly: 0, chest: 0 })] },
  { id: 'lion', name: "Lion's breath", base: 'meditate', hands: 'knees', phases: [In(4, { belly: .7, chest: 1, lean: 0 }), Out(2, { belly: .25, chest: .2, lean: 1, mouth: 1 }, 'Out, big'), Out(3, { belly: 0, chest: 0 }, 'Out'), Out(2, { lean: 0, mouth: 0 }, 'Rest')] },
  { id: 'standing', name: 'Standing breath with arms', base: 'idle', hands: 'rise', phases: [In(5, { arms: 1, belly: .5, chest: 1 }), Hold(1), Out(6, { arms: 0, belly: 0, chest: 0 })] },
  { id: 'lying', name: 'Lying belly breath', base: 'laytoidle', hands: 'both', eyes: true, phases: [In(4, { belly: 1, chest: .1 }), Hold(1), Out(6, { belly: 0, chest: 0 })] },
  { id: 'rounds', name: 'Power rounds', base: 'meditate', hands: 'rest', care: CARE, phases: [...many(20, In(1.4, { belly: 1, chest: 1 }), Out(1.1, { belly: .1, chest: .05 })), Out(3, { belly: 0, chest: 0 }, 'Rest'), ...many(2, In(5, { belly: .35, chest: .15 }, 'Rest'), Out(6, { belly: 0, chest: 0 }, 'Rest'))] },
];
const KEYS = ['belly', 'chest', 'arms', 'lean', 'mouth'];
export const BREATHS = LIST.map(b => {
  const now = Object.fromEntries(KEYS.map(k => [k, 0])); let t = 0;
  for (const p of b.phases) for (const k of KEYS) if (p[k] !== undefined) now[k] = p[k];
  const phases = b.phases.map(p => { const from = { ...now }; for (const k of KEYS) if (p[k] !== undefined) now[k] = p[k]; const at = t; t += p.s; return { ...p, at, from, to: { ...now } }; });
  return { ...b, seconds: t, phases };
});
/** Where a pattern stands `t` seconds after it began. open: which nostril is open. */
export function breathAt(b, t) {
  const u = ((t % b.seconds) + b.seconds) % b.seconds, p = b.phases.findLast(x => x.at <= u), x = Math.min(1, (u - p.at) / p.s), e = x * x * (3 - 2 * x), o = { word: p.word, open: p.open ?? 'none' };
  for (const k of KEYS) o[k] = p.from[k] + (p.to[k] - p.from[k]) * e;
  return o;
}
