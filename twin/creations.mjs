// Which pipeline buildings the map shows. Everyone sees an approved one; a building in review shows only to someone who opens its review link.
export const GARDEN = new Set(['oak_leaf', 'bark', 'corten', 'soil']);   // the map keeps its own plants: the model's garden was drawn for level ground
const OURS = /^creations\/[a-z0-9-]+\/[a-z0-9.-]+\.glb$/;
export function creationRows(doc, search = '') {
  const review = new URLSearchParams(search).get('review'), sound = (c) => /^[a-z0-9][a-z0-9-]{1,47}$/.test(c?.id ?? '') && OURS.test(c.files?.model ?? '') && OURS.test(c.files?.far ?? '') && c.site && Array.isArray(c.footprint);
  return (doc?.creations ?? []).filter((c) => sound(c) && (c.state === 'approved' || (c.state === 'in-review' && c.id === review))).map((c) => ({site: c.site, type: c.type, model: c.id, name: c.name, file: 'architect/' + c.files.model, far: 'architect/' + c.files.far, worlds: 'https://lemuria-worlds.vercel.app/worlds/creations?building=' + c.id, footprint: c.footprint, offset: c.offset, near_on_approach: true, height: c.height, turn: 0, label: 'Concept', creation: c.id, review: c.state !== 'approved', source: 'the architectural creation pipeline (production/archgen)'}));
}
