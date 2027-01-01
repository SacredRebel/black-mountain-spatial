// Every speed, height and time of the play kit in one table. Metres, seconds, m/s, degrees for field of view.
import { TABLE } from '../movement/table.mjs';   // how fast a body goes is the same in every world
export const TUNE = {
  walk: TABLE.walk, run: TABLE.run, sprint: TABLE.sprint, crouch: TABLE.crouch,        // ground speeds; run is a stick pushed all the way, sprint is Shift, the Sprint button or a double tap forward
  dash: TABLE.dash, dashTime: TABLE.dashTime, dashCool: TABLE.dashCool,                // a short burst, then a cooldown
  jump: 4.9, doubleJump: 4.4, gravity: 15,              // 0.8 m first jump, about 0.65 m more for the second
  coyote: .12, buffer: .14, landTime: .12,              // a jump still counts just after leaving an edge or just before landing
  dipMax: .16, dipPer: .024,                            // the landing dip of the head
  eye: 1.62, crouchEye: 1.05, shoulder: 1.52,
  blend: .4,                                            // every camera change eases over this long
  fov: 55, fovRun: 6, fovDash: 10, fovKick: 2.5,
  thirdBack: 4.3, thirdBackTall: 4.8, thirdSide: .42,   // the spring arm behind the walker (a tall screen keeps the left shoulder, clear of the stick)
  birdHeight: 15, birdMin: 8, birdMax: 160,
  birdTilt: 1.12, orbitRadius: 11, orbitTilt: .36, orbitMin: 3.5,   // tilts: how high the view stands over you when you look level
  fly: 26, flyFast: 95, flyEase: 5,                     // near the ground .7 of it, high up twice as fast, so near things can still be seen
  doubleTap: .3,
  lookMouse: .0022, lookDrag: .005, lookPad: 2.4, lookUp: 1,       // lookUp -1 turns up and down around; radians per pixel locked, per pixel dragged, per second of a full stick
};
