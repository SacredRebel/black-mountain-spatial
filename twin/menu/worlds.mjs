// Every world of the game, once: the arches of the menu, the ten doors of the Sanctuary and the arches on the Black Mountain map read
// this one list. It is written here, in Lemuria Worlds, and copied to the map by scripts/menu-fingerprint.mjs; a test in each
// repository fails when the two differ. `path` is an address of Lemuria Worlds; Black Mountain is the place that has its own site.
const PLACES = [
  ['sanctuary', 'Sanctuary', 'Home. Ten doors, ten keepers', '#ecd08f', '/sanctuary', [['gem', 'The crystal temple'], ['worlds', 'A door to every world'], ['people', 'People to meet']]],
  ['living-earth', 'Living Earth', 'The living planet, walked on foot', '#8fd18a', '/worlds/living-earth', [['home', 'Village and farm'], ['leaf', 'Your garden'], ['people', 'Eight neighbours']]],
  ['black-mountain', 'Black Mountain', 'The land itself. A proposal', '#e9a06c', '', [['hill', 'The measured land'], ['home', 'Every building'], ['horse', 'On foot, by horse, in the air']]],
  ['skysea', 'Skysea', 'Sky and sea', '#7cc8e6', '/worlds/skysea', [['horse', 'Ride the stag'], ['wing', 'Whales in the sky'], ['journey', 'Calls to answer']]],
  ['lyra', 'Lyra', 'Seven worlds, seven keys. A fantasy world', '#f2c26b', '/worlds/lyra', [['sun', 'A golden city'], ['worlds', 'Seven star roads'], ['people', 'Ten peoples']]],
  ['infinite-dream', 'The Infinite Dream', 'Seven realms, seven keys. A fantasy world', '#c79bff', '/worlds/infinite-dream', [['worlds', 'Seven realms'], ['horse', 'Ride a unicorn'], ['people', 'Puzzles for two']]],
  ['seven-worlds', 'Seven Worlds', 'The gallery of the seven worlds', '#b49cff', '/worlds', [['worlds', 'Seven landscapes'], ['picture', 'Stations to visit'], ['sun', 'Every time of day']]],
  ['masterworks', 'Masterworks', 'Temples, gardens and lookouts. A proposal', '#5fd3b4', '/worlds/masterworks', [['sacred', 'Temples and quiet places'], ['leaf', 'Gardens and plants'], ['foot', 'A walk through each']], ['#eafff6', '#5fd3b4', '#8fe0c8', '#3fa58f', '#b9efd9', '#6cc4e8', '#ecd08f']],
  ['sacred', 'Sacred Collection', 'Homes drawn from proportion. A proposal', '#d9a7e8', '/worlds/sacred', [['sacred', 'Octagons and golden ratios'], ['home', 'Homes and houses of learning'], ['study', 'Every room']], ['#fdf0ff', '#d9a7e8', '#b49cff', '#ecd08f', '#f0b9c8', '#8f9cf0', '#ffe6a8']],
  ['residences', 'Residences', 'Ten homes to walk through. A proposal', '#e3b98a', '/worlds/residences', [['home', 'Ten founding homes'], ['foot', 'Up the path and inside'], ['study', 'Every room']], ['#fff3cf', '#e3b98a', '#c98f5e', '#ecd08f', '#a9b98a', '#d8a878', '#f0dcb4']],
  ['future-earth', 'Future Earth', 'The globe of tomorrow', '#7fc7b0', '/worlds/future-earth', [['map', 'The living globe'], ['leaf', 'Projects and places'], ['study', 'Phases']]],
];
export const WORLDS = PLACES.map(([id, name, line, colour, path, inside, seeds]) => ({id, name, line, colour, path, inside, ...(seeds && {seeds})}));
export const HOME = 'sanctuary';
export const worldOf = id => WORLDS.find(w => w.id === id) || null;
/** The ten doors of the Sanctuary, in the order of the ring: from the south-west, sunwise. */
export const DOORS = WORLDS.filter(w => w.id !== HOME).map(w => w.id);
