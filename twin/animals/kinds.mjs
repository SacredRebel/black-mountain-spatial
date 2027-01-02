// Every kind of animal: body, size, speeds, distances, clips and which acts fit. Data only, no imports outside this folder.
// Units: metres and metres a second. `flee` is the distance at which it leaves a player who runs, walks, creeps.
// `body` names a file of animal-bodies.mjs; the young are the grown body made smaller with a bigger head.
// `walk`/`run` are how fast it goes in the game. `pace`/`stride` are how fast the clip's feet stand still: the file's own
// numbers win (asset.extras); the ones here serve only for fox and bear, whose files carry none. Measured on the clips, feet against
// the ground, before `scale`: the fox trots (2.0, all four feet alike), because in its and the bear's Walk the feet differ by half.
// `turn` is how fast it turns, radians a second. No clip is played much faster than it was made: run stays near 1.6 times the clip's.

const FARM = ['stroke', 'feed'], BIG = ['stroke', 'feed', 'brush'];
const k = (body, life, radius, walk, run, flee, acts, more = {}) => ({body, life, radius, walk, run, flee, acts, wild: false, turn: 2, ...more});
const young = (of, scale, more = {}) => ({...of, scale: (of.scale ?? 1) * scale, head: 1.25, radius: of.radius * Math.max(scale, .5), ...more});

// Resting on its feet: folded up, the hind legs of these bodies cut through the flank, and the deer's hang over the ground.
const STANDS = {clips: {lie: 'Idle', sleep: 'Idle'}};

const hen = k('hen', 'farm', .22, .35, 1.6, [5, 2, .8], FARM, {small: true, turn: 4, food: 'grain'});
const duck = k('duck', 'farm', .24, .3, .9, [6, 2.5, 1], FARM, {small: true, turn: 3, swims: true, food: 'grain'});
const sheep = k('sheep', 'farm', .6, .6, 2.4, [6, 2, 0], FARM, {food: 'hay'});
const goat = k('goat', 'farm', .5, .7, 2.6, [4, 1.5, 0], FARM, {food: 'leaves'});
const cow = k('cow', 'farm', 1.05, .7, 2.5, [3, 0, 0], BIG, {...STANDS, turn: 1, food: 'hay'});
const deer = k('deer', 'deer', .6, .8, 4, [34, 18, 5], FARM, {...STANDS, wild: true, food: 'leaves'});
const bear = k('bear', 'bear', .8, .8, 3, [20, 14, 9], [], {wild: true, scale: .85, turn: 1.2, pace: 1.1, stride: 5, clips: {graze: 'Scratch', lie: 'Sit'}});

export const KINDS = {
  hen,
  'hen-white': {...hen, body: 'hen-white'},
  rooster: {...hen, body: 'rooster'},
  chick: young(hen, .42, {body: 'hen-white', tint: 0xffe27a}),
  duck,
  drake: {...duck, body: 'drake'},
  duckling: young(duck, .45, {tint: 0xe8d27a}),
  goose: {...duck, body: 'goose', radius: .34, walk: .45, flee: [4, 1.5, .6]},
  pig: k('pig', 'farm', .55, .5, 1.3, [4, 1.5, 0], FARM, {food: 'apples'}),
  sheep,
  lamb: young(sheep, .55),
  goat,
  kid: young(goat, .55),
  cow,
  'cow-black': {...cow, body: 'cow-black'},
  calf: young(cow, .55),
  donkey: k('donkey', 'farm', .8, .8, 3.5, [3, 0, 0], BIG, {...STANDS, turn: 1.4, food: 'carrots'}),
  horse: k('horse', 'farm', 1, 1.1, 6, [5, 2, 0], BIG, {...STANDS, turn: 1.4, food: 'apples'}),
  dog: k('dog', 'farm', .45, 1, 5, [0, 0, 0], FARM, {turn: 3, food: 'bread'}),
  deer,
  fawn: young(deer, .55),
  fox: k('fox', 'dusk', .3, .7, 3, [26, 16, 7], ['feed'], {wild: true, scale: .3, pace: 2, stride: 6, food: 'berries', clips: {walk: 'Trot', graze: 'Idle_2', lie: 'Sit'}}),
  bear,
  cub: young(bear, .5),
};
// clips a body really has (animal-bodies.mjs): the deer does not call, only the dog, fox and bear sit (the dog's Sit puts its tail end
// into the ground and its paws in the air, so it is not used).
export const CLIPS = {idle: 'Idle', idle2: 'Idle_2', walk: 'Walk', run: 'Run', graze: 'Eating', lie: 'Lie', sleep: 'Sleep'};

/** What may be done with this kind at this step of trust (0 shy, 1 curious, 2 friend). */
export function actsFor(kind, step = 0) {
  const s = KINDS[kind];
  if (!s) return [];
  const acts = s.acts.filter((a) => a !== 'stroke' || !s.wild || (step >= 2 && s.body === 'deer'));
  return step >= 2 && s.acts.length ? [...acts, 'call'] : acts;
}
/** The player's move that goes with an act. */
export const moveFor = (kind, act) => act === 'feed' ? 'feed-hand' : act === 'call' ? 'wave' : act === 'stroke' && KINDS[kind]?.small ? 'kneel' : 'pet-animal';
