// Every move of the animals (Mesh2Motion, CC0): each file holds its own skeleton and one clip, for a body with the same bones.
//   const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);   // the files are packed
//   const { scene, animations } = await loader.loadAsync(animalFile('horse', 'trot'))
// 1 goes on, 0 plays once.
export const ANIMALS = {
  bird: { death: 0, flap: 1, glide: 1, hop: 0, idle: 1, land: 0, 'take-off': 0, walk: 1 },
  dragon: { attack: 0, death: 0, 'fire-breath': 0, 'fly-flap': 1, 'fly-glide': 1, hurt: 0, idle: 1, land: 0, roar: 0, 'take-off': 0, walk: 1 },
  fox: { bark: 0, bite: 0, death: 0, fall: 0, fetch: 0, flip: 0, howl: 0, 'idle-alert': 1, idle: 1, jump: 0, 'play-bow': 0, run: 1, 'scratch-ear': 0, 'shake-off': 0, sit: 1, sleep: 1, sneak: 1, swim: 1, trot: 1, walk: 1 },
  horse: { death: 0, eating: 1, headbut: 0, idle: 1, kick: 0, 'lay-to-idle': 0, rear: 0, run: 1, sleep: 1, trot: 1, 'turn-left': 1, 'turn-right': 1, walk: 1 },
  kaiju: { attack: 0, death: 0, hit: 0, idle: 1, roar: 0, swim: 1, 'tail-attack': 0, 'walk-rm': 1, walk: 1 },
  shark: { bite: 0, 'dead-floating': 1, hit: 0, idle: 1, 'swim-horizontal': 1, 'swim-vertical': 1 },
  snake: { bite: 0, coiled: 1, dance: 1, death: 0, hit: 0, idle: 1, sidewinding: 1 },
  spider: { attack: 0, bite: 0, 'death-2': 0, death: 0, eating: 1, hit: 0, idle: 1, jump: 0, 'threat-display': 0, walk: 1 },
};
export const animalFile = (animal, move, base = '/assets/moves/') => `${base}animals/${animal}-${move}.glb`;
