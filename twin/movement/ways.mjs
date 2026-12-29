// Ways of moving: a walk, a way of running and a way of standing that belong together, and that any person can take on. A way changes how
// somebody goes, never what they can do: jumps, climbs and the full sprint stay the same for everyone.
// The moves come from real people: 100STYLE by Ian Mason (CC BY 4.0) and Mixamo, made by scripts/movement/styles.mjs.
import { fetchMove } from './moves.mjs';
import { APART, SET } from './real.mjs';
import { Track } from './track.mjs';

/** walk, run, idle: files in assets/moves/ways; without a run or an idle the usual one of real.mjs is used. The first way is the usual one altogether. */
export const WAYS = [
 {id:'normal',name:'Normal',line:'Relaxed and natural',group:'Every day',walk:null,run:null,idle:null},
 {id:'pockets',name:'Hands in pockets',line:'Easy, nowhere to be',group:'Every day',walk:'st-HandsInPockets-walk',run:'st-HandsInPockets-run',idle:'st-HandsInPockets-idle'},
 {id:'thinker',name:'Thinker',line:'Hands behind the back, a head full of ideas',group:'Every day',walk:'st-ArmsBehindBack-walk',run:'st-ArmsBehindBack-run',idle:'st-ArmsBehindBack-idle'},
 {id:'folded',name:'Arms folded',line:'Wants to be convinced first',group:'Every day',walk:'st-ArmsFolded-walk',run:'st-ArmsFolded-run',idle:'st-ArmsFolded-idle'},
 {id:'cool',name:'Cool shoulders',line:'Loose, with a swing',group:'Every day',walk:'st-SwingShoulders-walk',run:'st-SwingShoulders-run',idle:'st-SwingShoulders-idle'},
 {id:'phone',name:'On the phone',line:'One hand at the ear',group:'Every day',walk:'st-OnPhoneLeft-walk',run:'st-OnPhoneLeft-run',idle:'st-OnPhoneLeft-idle'},
 {id:'proud',name:'Proud',line:'Chest up, eyes ahead',group:'Strong',walk:'st-Proud-walk',run:'st-Proud-run',idle:'st-Proud-idle'},
 {id:'swagger',name:'Swagger',line:'Owns the place',group:'Strong',walk:'mx-swagger_walk',run:null,idle:null},
 {id:'strut',name:'Strut',line:'Look who is here',group:'Strong',walk:'st-Strutting-walk',run:'st-Strutting-run',idle:'st-Strutting-idle'},
 {id:'hips',name:'Hands on hips',line:'In charge',group:'Strong',walk:'st-Akimbo-walk',run:'st-Akimbo-run',idle:'st-Akimbo-idle'},
 {id:'march',name:'March',line:'In step',group:'Strong',walk:'st-March-walk',run:null,idle:'st-March-idle'},
 {id:'steps',name:'Big steps',line:'Covers ground',group:'Strong',walk:'st-BigSteps-walk',run:'st-BigSteps-run',idle:'st-BigSteps-idle'},
 {id:'heavy',name:'Heavy',line:'Big and unhurried',group:'Strong',walk:'st-Heavyset-walk',run:'st-Heavyset-run',idle:'st-Heavyset-idle'},
 {id:'calm',name:'Calm',line:'A monk in the garden',group:'Gentle',walk:'st-Monk-walk',run:'st-Monk-run',idle:'st-Monk-idle'},
 {id:'graceful',name:'Graceful',line:'Arms like a dancer',group:'Gentle',walk:'st-GracefulArms-walk',run:'st-GracefulArms-run',idle:'st-GracefulArms-idle'},
 {id:'tiptoe',name:'On tiptoe',line:'Light as a feather',group:'Gentle',walk:'st-Tiptoe-walk',run:'st-Tiptoe-run',idle:'st-Tiptoe-idle'},
 {id:'sway',name:'Swaying',line:'The hips lead',group:'Gentle',walk:'st-WiggleHips-walk',run:'st-WiggleHips-run',idle:'st-WiggleHips-idle'},
 {id:'balance',name:'Balancing',line:'As if on a rope',group:'Gentle',walk:'st-Balance-walk',run:'st-Balance-run',idle:'st-Balance-idle'},
 {id:'dreamer',name:'Dreamer',line:'Eyes on the clouds',group:'Gentle',walk:'st-LookUp-walk',run:'st-LookUp-run',idle:'st-LookUp-idle'},
 {id:'happy',name:'Happy',line:'A good day',group:'Moods',walk:'mx-happy_walk',run:null,idle:null},
 {id:'bouncy',name:'Full of energy',line:'Cannot stand still',group:'Moods',walk:'st-Elated-walk',run:null,idle:'st-Elated-idle'},
 {id:'sad',name:'Sad',line:'A heavy heart',group:'Moods',walk:'st-Depressed-walk',run:'st-Depressed-run',idle:'st-Depressed-idle'},
 {id:'angry',name:'Angry',line:'Out of the way',group:'Moods',walk:'st-Angry-walk',run:'st-Angry-run',idle:'st-Angry-idle'},
 {id:'nervous',name:'Nervous',line:'Is somebody there?',group:'Moods',walk:'st-Followed-walk',run:'st-Followed-run',idle:'st-Followed-idle'},
 {id:'dizzy',name:'Dizzy',line:'The ground is moving',group:'Moods',walk:'st-Drunk-walk',run:'st-Drunk-run',idle:'st-Drunk-idle'},
 {id:'skip',name:'Skipping',line:'Like a child',group:'Playful',walk:'st-Skip-walk',run:null,idle:'st-Skip-idle'},
 {id:'knees',name:'High knees',line:'Up, up, up',group:'Playful',walk:'st-HighKnees-walk',run:'st-HighKnees-run',idle:'st-HighKnees-idle'},
 {id:'plane',name:'Aeroplane',line:'Wings out',group:'Playful',walk:'st-Aeroplane-walk',run:'st-Aeroplane-run',idle:'st-Aeroplane-idle'},
 {id:'folk',name:'Folk dancer',line:'Hop and turn',group:'Playful',walk:'st-Morris-walk',run:'st-Morris-run',idle:'st-Morris-idle'},
 {id:'runner',name:'Roadrunner',line:'All legs',group:'Playful',walk:'st-Roadrunner-walk',run:'st-Roadrunner-run',idle:'st-Roadrunner-idle'},
 {id:'hero',name:'Superhero',line:'One fist ahead',group:'Fantasy',walk:'st-Superman-walk',run:'st-Superman-run',idle:'st-Superman-idle'},
 {id:'cat',name:'Cat',line:'Soft paws',group:'Fantasy',walk:'st-Cat-walk',run:'st-Cat-run',idle:'st-Cat-idle'},
 {id:'bird',name:'Bird',line:'Flaps, does not fly',group:'Fantasy',walk:'st-Flapping-walk',run:'st-Flapping-run',idle:'st-Flapping-idle'},
 {id:'dinosaur',name:'Dinosaur',line:'Short arms, big teeth',group:'Fantasy',walk:'st-Dinosaur-walk',run:'st-Dinosaur-run',idle:'st-Dinosaur-idle'},
 {id:'gorilla',name:'Gorilla',line:'Beats the chest',group:'Fantasy',walk:'st-BeatChest-walk',run:'st-BeatChest-run',idle:'st-BeatChest-idle'},
 {id:'sneak',name:'Sneaking',line:'Low and quiet',group:'Fantasy',walk:'st-Crouched-walk',run:'st-Crouched-run',idle:'st-Crouched-idle'},
 {id:'dark',name:'In the dark',line:'Feels the way',group:'Fantasy',walk:'st-InTheDark-walk',run:'st-InTheDark-run',idle:'st-InTheDark-idle'},
 {id:'zombie',name:'Zombie',line:'Slow and hungry',group:'Fantasy',walk:'st-Zombie-walk',run:'st-Zombie-run',idle:'st-Zombie-idle'},
];
export const wayOf = (id) => WAYS.find(w => w.id === id) ?? WAYS[0];

const asked = new WeakMap();
/** Dresses a person in a way of moving. True once it is worn; what they do at that moment flows on. */
export async function wearWay(p, id) {
  const w = wayOf(id); if (asked.get(p) === w.id) return false; asked.set(p, w.id); const b = p.body; let got;
  try { got = await Promise.all([w.walk, w.run, w.idle].map(n => n ? fetchMove('ways/' + n) : null)); } catch (e) { if (asked.get(p) === w.id) asked.delete(p); console.warn(e.message); return false; }
  if (asked.get(p) !== w.id) return false; const [walk, run, idle] = got.map(m => m ? new Track(m, p.rig) : null);
  // Each stands in for the kit's own move and goes by its name, so everything that asks for a walk gets this one.
  const set = (name, t) => { if (t) b.own.set(name, Object.create(t, { name: { value: name } })); else b.own.delete(name); };
  set('walk', walk); set('stroll', walk); set('jog', run); set('idle', idle); b.styled = !!run;
  if (b.act) { const n = b.act.t.name; if (n === 'walk' || n === 'jog') p.play(n, { hold: false }); }
  else freshen(b);
  return true;
}
/** The same step in the moves that are worn from now on; what the body does flows on. */
function freshen(b) { if (!b.now || b.act || !['idle', 'settle', 'stop', 'start', 'turn', 'go'].includes(b.state)) return; const v = b.mspeed ?? 0; b.now = null; b.idleAt = undefined; if (v > .4) { b.enterGait(v, .2); b.state = 'go'; } else { b.state = ''; b.enterIdle(.25); } }
const turns = new WeakMap();
/** Looks whether another set of recorded moves is worn since the last frame (useSet), and goes over to it. */
export function followSet(p) {
  const was = turns.get(p); if (was === SET.turn) return; turns.set(p, SET.turn); if (was === undefined) return; const b = p.body; if (!b.recorded) return;
  const w = wayOf(asked.get(p)); if ([w.walk, w.run, w.idle].some(n => n && APART.includes('ways/' + n))) { asked.delete(p); void wearWay(p, w.id); } else freshen(b);
}
