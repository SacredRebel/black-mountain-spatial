// Lemuria's way of moving. docs/MOVEMENT.md says how a world joins, how a move is added and how a wall is marked for climbing.
export { TABLE, wayToStop } from './table.mjs';
export { createMover, place, stepMover } from './mover.mjs';
export { createClimber, stepPerson, findClimb, markClimb, WORDS } from './climb.mjs';
export { createPerson, ownMove, stand, detailFor, heard } from './person.mjs';
export { movesFor, movesFrom, moveNames, moveFile, fetchMove, useSet } from './moves.mjs';
export { LIBRARY } from './library.mjs';
export { CHOSEN, SET, SETS, STANDARD } from './real.mjs';
export { WAYS, wayOf, wearWay } from './ways.mjs';
export { ANIMALS, animalFile } from './animals.mjs';
export { carried, chase, towards } from './follow.mjs';
export { Robe, drape, Legs, bendLeg, strideAt, MANNERS } from './figure.mjs';
export { createCamera, stepCamera, look, VIEW, FEEL } from './camera.mjs';
export * from './breath.mjs';
export { Doer, goes } from './perform.mjs';
export { ACTIVITIES, LISTS } from './activities.mjs';
