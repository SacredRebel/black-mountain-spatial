// The recorded moves that Paul chose by eye on 28 December 2026: the standard of everybody who walks on the kit. They stand in for the
// library's own by name, so whoever asks for a walk gets the chosen one. The earlier slide and ladder stay. (`classic` bodies keep the library's: person.mjs.)
// There are two sets with the same names: the chosen one, and one made only from free recordings and free tools, to compare
// (assets/source/moves-free-2026-12-29/README.md). STANDARD is the one place that says which of them the game plays.
export const STANDARD = 'chosen', SETS = ['chosen', 'free'];
/** The set that is worn now; turn counts the changes, so that a body notices one (useSet in moves.mjs). */
export const SET = { now: STANDARD, turn: 0 };
/** The activities and ways of moving that the sets do not share; every other one is free already. */
export const APART = ['belly_dance', 'belly_dance_groove', 'blow_a_kiss', 'bored_idle', 'breakdance_footwork', 'cartwheel', 'casting_spell', 'cheering', 'clapping', 'excited', 'fireball', 'flexing_muscles', 'formal_bow', 'front_flip', 'happy_idle', 'hip_hop_side_step', 'hip_hop_slide', 'house_dance', 'jazz_dance', 'laughing', 'macarena_dance', 'magic_1h_forward', 'magic_1h_sweep', 'magic_1h_upward', 'magic_2h_beam', 'magic_2h_blast', 'magic_heal', 'magic_idle', 'magic_spell_casting', 'northern_soul_spin', 'rumba_dance', 'running_man', 'salsa_dance', 'samba_dance', 'silly_dance', 'summon_spell', 'swing_dance', 'thankful', 'twist_dance', 'two_hand_wave'].map(n => 'acts/act-' + n).concat('ways/mx-happy_walk', 'ways/mx-swagger_walk');
/** Where a file of the other set lies: beside the standard one, in a folder of its own. */
export const setPath = (path, set = SET.now) => set !== STANDARD && (APART.includes(path) || !/^(acts|ways)\//.test(path)) ? `set-${set}/${path}` : path;
/** What a body asks for → the recording that is played. */
export const CHOSEN = { stroll: 'laf-b', walk: 'laf-b', jog: 'rb', run: 'sa', 'tightrope-walk': 'bm' };
/** They come with the first steps, in the same small file; the others when somebody first climbs, swims or falls far. */
export const FIRST = ['laf-b', 'rb', 'sa', 'jr', 'jg', 'jh', 'jb', 'js', 'jm', 'jl'], LATER = ['rl', 'br', 'bm', 'vt', 'vh', 'up', 'hi', 'sh', 'gr', 'hu', 'hr', 'hc', 'wc'];
/** The jumps, one after the other where there are two: running, sprinting, from standing, and the landing on the spot. */
export const JUMPS = { run: ['jr', 'jg'], sprint: ['jh'], still: ['jb', 'js'], land: ['jm', 'jl'] };
/** From where to where a jump is off the ground (s). */
export const AIR = {
  chosen: { jr: [1 / 30, .5], jg: [1 / 30, 14 / 30], jh: [2 / 30, 19 / 30], jb: [.1, 19 / 30], js: [.1, .5] },
  free: { jr: [1 / 30, .5], jg: [1 / 30, .5], jh: [2 / 30, 17 / 30], jb: [4 / 30, 20 / 30], js: [.1, 20 / 30] },
};
/** Rolling and going over the hands: the whole body touches the ground, not only the soles. */
export const LOW = ['rl', 'ninja-cartwheel'];
/** The way of the body and of the hands in each climb, from real.json; of the set that is worn; filled when those moves have come. */
export const PATHS = {};
