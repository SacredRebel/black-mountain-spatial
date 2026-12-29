// The recorded moves that Paul chose by eye on 28 December 2026: the standard of everybody who walks on the kit. They stand in for the
// library's own by name, so whoever asks for a walk gets the chosen one. The earlier slide and ladder stay. (`classic` bodies keep the library's: person.mjs.)
/** What a body asks for → the recording that is played. */
export const CHOSEN = { stroll: 'laf-b', walk: 'laf-b', jog: 'rb', run: 'sa', 'tightrope-walk': 'bm' };
/** They come with the first steps, in the same small file; the others when somebody first climbs, swims or falls far. */
export const FIRST = ['laf-b', 'rb', 'sa', 'jr', 'jg', 'jh', 'jb', 'js', 'jm', 'jl'], LATER = ['rl', 'br', 'bm', 'vt', 'vh', 'up', 'hi', 'sh', 'gr', 'hu', 'hr', 'hc', 'wc'];
/** The jumps, one after the other where there are two: running, sprinting, from standing, and the landing on the spot. */
export const JUMPS = { run: ['jr', 'jg'], sprint: ['jh'], still: ['jb', 'js'], land: ['jm', 'jl'] };
/** From where to where a jump is off the ground (s). */
export const AIR = { jr: [1 / 30, .5], jg: [1 / 30, 14 / 30], jh: [2 / 30, 19 / 30], jb: [.1, 19 / 30], js: [.1, .5] };
/** Rolling: the whole body touches the ground, not only the soles. */
export const LOW = ['rl'];
/** The way of the body and of the hands in each climb, from real.json; filled when those moves have come. */
export const PATHS = {};
