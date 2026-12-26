// The play kit: one camera and controls kit for every world. Plain ES modules, no framework, no dependency.
//   input.mjs   keyboard, mouse / pointer lock, gamepad and touch → one action map per frame
//   move.mjs    idle, walk, run, sprint, jump, double jump, fall, land, dash, crouch; coyote time and a jump buffer
//   camera.mjs  behind, first person, bird's-eye, fly-around and free fly; every change eased; double-jump shake, dash streak
//   tuning.mjs  every number
// A world calls input.frame() once a frame, feeds it to stepMover() for the body and stepRig() for the camera, and moves its own
// walker across its own ground (the kit never needs to know the world's terrain or walls: it asks through solid() and floor()).
export { TUNE } from './tuning.mjs';
export { KEYS, createInput, moveFrom, doubleTap, radial } from './input.mjs';
export { createMover, stepMover, dropBy } from './move.mjs';
export { MODES, MODE_NAMES, createRig, cycleCamera, snapRig, stepRig, feel, forward, springArm, pitchSpan } from './camera.mjs';
