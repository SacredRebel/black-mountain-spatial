// What a body needs from its first step on, fetched as one file. The walk and the run themselves are
// the recorded ones (real.mjs, FIRST) and lie in the same file. Everything else in the library waits until it is asked for.
export const CORE = ['idle', 'walkStart', 'walkStop', 'runStart', 'runStop', 'turnLeft60Walk', 'turnRight60Walk', 'turnLeft120Walk', 'turnRight120Walk',
  'turnLeft180Walk', 'turnRight180Walk', 'jumpStart', 'jumpAir', 'jumpLand'];
