// The visitor's figure in Walk mode.
// The Playground hands over an appearance card as #character=<base64url JSON>, the same v1 card
// lemuria-worlds reads (app/src/plugs/character-entry.ts): this is the same strict check.
// Appearance only: no name, account, token or session is read from it, and nothing is sent anywhere.

const color = v => typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v);
const id = v => typeof v === 'string' && /^[a-z0-9-]{1,64}$/.test(v);
const shape = (v, keys) => Boolean(v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length === keys.length && keys.every(k => Object.prototype.hasOwnProperty.call(v, k)));
const BODIES = ['aarav', 'ananya', 'figure', null];

/** The card object, or null when anything about it is off. */
export function parseCharacterCard(card) {
  if (!shape(card, ['v', 'body', 'colors', 'outfit', 'items']) || card.v !== 1 || !BODIES.includes(card.body) || !shape(card.colors, ['skin', 'hair', 'outfit', 'eyes'])) return null;
  const c = card.colors;
  if (!color(c.skin) || !color(c.hair) || !color(c.outfit) || (c.eyes !== null && !color(c.eyes))) return null;
  if (card.outfit !== null && !id(card.outfit)) return null;
  if (!Array.isArray(card.items) || card.items.length > 32 || !card.items.every(id)) return null;
  return { v: 1, body: card.body, colors: { skin: c.skin.toLowerCase(), hair: c.hair.toLowerCase(), outfit: c.outfit.toLowerCase(), eyes: c.eyes?.toLowerCase() ?? null }, outfit: card.outfit, items: card.items };
}

/** The card carried by a location.hash, or null (no card, broken, oversized). Never throws. */
export function characterFromHash(hash) {
  if (typeof hash !== 'string' || !/^#character=[A-Za-z0-9_-]{1,4096}$/.test(hash)) return null;
  try { return parseCharacterCard(JSON.parse(atob(hash.slice(11).replace(/-/g, '+').replace(/_/g, '/')))); } catch { return null; }
}

/** Colours and proportions for the figure; a plain neutral figure without a card. */
export function visitorLook(card) {
  const body = card?.body ?? null;
  if (!card || body === 'figure' || body === null) {
    const c = card?.colors;
    return { body: card ? 'figure' : 'neutral', skin: c?.skin ?? '#d9cfbf', hair: c ? c.hair : null, outfit: c?.outfit ?? '#9a9384', eyes: c?.eyes ?? null, shoulders: 1, longHair: false };
  }
  const c = card.colors;
  return { body, skin: c.skin, hair: c.hair, outfit: c.outfit, eyes: c.eyes, shoulders: body === 'aarav' ? 1.15 : 0.92, longHair: body === 'ananya' };
}

/** A low-poly figure about 1.78 m tall, standing at the origin and facing -z (a handful of meshes, no model download). */
export function buildVisitor(THREE, look) {
  const g = new THREE.Group(); g.name = 'visitor'; g.userData.body = look.body;
  const mat = hex => new THREE.MeshStandardMaterial({ color: hex, roughness: .85 });
  const outfit = mat(look.outfit), skin = mat(look.skin), legs = mat(new THREE.Color(look.outfit).multiplyScalar(.62));
  const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); g.add(o); return o; };
  const torso = add(new THREE.CapsuleGeometry(.19, .46, 3, 10), outfit, 0, 1.13, 0); torso.scale.set(look.shoulders, 1, .72);
  const legG = new THREE.CylinderGeometry(.075, .065, .74, 7);
  add(legG, legs, -.095, .37, 0); add(legG, legs, .095, .37, 0);
  const armG = new THREE.CapsuleGeometry(.055, .5, 2, 6), ax = .19 * look.shoulders + .07;
  add(armG, outfit, -ax, 1.12, 0).rotation.z = -.06; add(armG, outfit, ax, 1.12, 0).rotation.z = .06;
  add(new THREE.SphereGeometry(.12, 12, 9), skin, 0, 1.66, 0);
  if (look.hair) {
    add(new THREE.SphereGeometry(.128, 12, 7, 0, Math.PI * 2, 0, Math.PI * .52), mat(look.hair), 0, 1.675, .006);
    if (look.longHair) add(new THREE.BoxGeometry(.22, .3, .07), mat(look.hair), 0, 1.5, .09);
  }
  if (look.eyes) { const eG = new THREE.SphereGeometry(.018, 6, 4), eM = mat(look.eyes); add(eG, eM, -.042, 1.68, -.112); add(eG, eM, .042, 1.68, -.112); }
  g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return g;
}
