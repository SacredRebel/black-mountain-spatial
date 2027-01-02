// Every number of how a person moves, in one table, for every world. Metres, seconds, metres a second, radians.
// A world never has its own: if a move looks better a little faster, it is changed here.
export const TABLE = {
  walk: 1.6, run: 3.6, sprint: 7, crouch: .9, swim: 1.5, swimFast: 2.6, climb: .75,
  start: [30, 8],        // at once (Paul, 1 January 2027: a key is pressed, the body goes): how fast the body gathers speed: m/s² at most, the second for every m/s it is going to
  gather: 25,             // … and how eagerly it closes the last of it
  stopWalk: .1, stopRun: .25, stopSprint: .45,     // the way it still goes when the keys are let go
  jump: .75, gravity: 15, late: .12, early: .14,    // height; a jump still counts just after an edge and just before the ground
  doubleJump: .65,       // only where a world allows it (the Black Mountain map)
  dash: 13, dashTime: .18, dashCool: .9,
  step: .42,             // the highest step a foot takes without climbing
  steep: 1.0,            // rise over run a person can still walk up (45°)
  turn: [.34, .46],      // looking round on the spot takes the first, plus the second for a half turn: 0.8 s; whoever walks off never waits for it
  bank: .3,              // a runner leans into a turn by this share
  steer: 18, steerFast: 14,   // how quickly a walking and a sprinting body comes round (radians a second)
  wet: .25, wade: .75, float: 1.15,   // from the first on nobody runs; from the second on the walk is slower; from here on you swim. The water stands `float` above the soles.
  highFall: 7.5, rollFall: 9.5, // m/s down: from here the landing is heavy; from here it is rolled off
  jumpArms: .6, // how far the arms of a jump hang down again: 0 as captured, level with the shoulders; 1 at the sides
  jumpLegs: .4, // the same for the legs, high in the air: 0 as captured, knees drawn up and wide; 1 hanging straight
  jumpKnees: .6, // how much of what points outward in a jumping leg is drawn in
  radius: .3, tall: 1.8,
};
/** The way a body still goes from speed v after the keys are let go. */
export function wayToStop(v, t = TABLE) {
  if (v <= t.walk) return t.stopWalk * v / t.walk; if (v <= t.run) return t.stopWalk + (t.stopRun - t.stopWalk) * (v - t.walk) / (t.run - t.walk);
  return t.stopRun + (t.stopSprint - t.stopRun) * Math.min(1.3, (v - t.run) / (t.sprint - t.run));
}
