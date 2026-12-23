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

const KEPT = 'bmr-character-v1';
/** The same card as an address fragment, for the way back to Lemuria Worlds. */
export const characterHash = card => card ? '#character=' + btoa(JSON.stringify(card)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') : '';

/** The person's own character: the card in the address wins and is kept on this device (appearance only, never sent),
    so the next visit, a reload or a bare link walks as the same person. */
export function chosenCharacter(hash, store) {
  const brought = characterFromHash(hash);
  try { if (brought) store?.setItem(KEPT, JSON.stringify(brought)); else return parseCharacterCard(JSON.parse(store?.getItem(KEPT) ?? 'null')); } catch { /* storage blocked: the card lasts for this page */ }
  return brought;
}

/** Which body to load and how to dye it, as Lemuria Worlds decides it (LemurianAvatarBootstrap): the linen looks are worn
    undyed, no choice is Aarav in his own colours. null: the person chose the simple figure. */
export function visitorModel(card) {
  if (card?.body === 'figure') return null;
  if (/^lemurian-linen-(feminine|masculine)$/.test(card?.outfit ?? '')) return { id: card.outfit, colors: {} };
  return { id: card?.body ?? 'aarav', colors: card?.colors ?? {} };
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

/** A jointed figure about 1.78 m tall, standing at the origin and facing -z: no model download. poseVisitor moves it. */
export function buildVisitor(THREE, look) {
  const g = new THREE.Group(); g.name = 'visitor'; g.userData.body = look.body;
  const mat = (hex, roughness = .85) => new THREE.MeshStandardMaterial({ color: hex, roughness }), shade = k => new THREE.Color(look.outfit).multiplyScalar(k);
  const top = mat(look.outfit), skin = mat(look.skin, .65), cloth = mat(look.legs ?? shade(.5)), dark = mat('#2c241d');
  const joint = (parent, x, y, z) => { const o = new THREE.Group(); o.position.set(x, y, z); parent.add(o); return o; };
  const add = (parent, geo, m, x = 0, y = 0, z = 0, sx = 1, sy = 1, sz = 1) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.scale.set(sx, sy, sz); parent.add(o); return o; };
  const ball = new THREE.SphereGeometry(1, 14, 10), limb = (r0, r1, len) => { const c = new THREE.CylinderGeometry(r0, r1, len, 10); c.translate(0, -len / 2, 0); return c; };
  const w = look.shoulders, hips = joint(g, 0, .95, 0), spine = joint(hips, 0, .04, 0), j = { hips, spine };
  add(hips, ball, cloth, 0, -.01, 0, .155 * Math.sqrt(1 / w), .115, .105);
  // chest, waist and hem from one profile, flattened front to back
  const profile = [[.198, -.14], [.174, -.04], [.136, .10], [.146, .22], [.176, .34], [.186, .40], [.180, .44], [.150, .48], [.100, .51], [.060, .545], [.050, .56]].map(([r, y]) => new THREE.Vector2(r * (y > .15 ? w : 1), y));
  add(spine, new THREE.LatheGeometry(profile, 18), top, 0, 0, 0, 1, 1, .66).material.side = THREE.DoubleSide;
  add(spine, limb(.046, .05, .12), skin, 0, .64, .004);
  const head = joint(spine, 0, .64, 0); j.head = head;
  add(head, ball, skin, 0, .10, 0, .078, .105, .095); add(head, ball, skin, 0, .045, -.018, .058, .062, .07);
  add(head, ball, skin, 0, .085, -.095, .013, .022, .018);
  for (const s of [-1, 1]) add(head, ball, skin, s * .079, .09, .008, .012, .026, .018);
  if (look.hair) {
    const hair = mat(look.hair, .95);
    add(head, new THREE.SphereGeometry(1, 16, 10, 0, Math.PI * 2, 0, Math.PI * .56), hair, 0, .108, .010, .088, .112, .106).rotation.x = .28;
    if (look.longHair) add(head, ball, hair, 0, -.01, .062, .082, .17, .05);
  }
  if (look.eyes) for (const s of [-1, 1]) add(head, ball, mat(look.eyes, .3), s * .031, .108, -.084, .010, .008, .008);
  for (const [side, s] of [['L', -1], ['R', 1]]) {
    const thigh = joint(hips, s * .088, 0, 0), shin = joint(thigh, 0, -.43, 0), foot = joint(shin, 0, -.45, 0);
    add(thigh, limb(.086, .058, .43), cloth); add(shin, ball, cloth, 0, 0, 0, .058, .058, .058); add(shin, limb(.058, .042, .42), cloth);
    add(foot, ball, dark, 0, -.028, -.045, .046, .042, .125);
    const arm = joint(spine, s * (.168 * w + .004), .415, 0), fore = joint(arm, 0, -.28, 0);
    add(arm, ball, top, 0, 0, 0, .060, .058, .060); add(arm, limb(.056, .046, .28), top); add(fore, ball, top, 0, 0, 0, .045, .045, .045);
    add(fore, limb(.040, .029, .24), skin); add(fore, ball, skin, 0, -.285, -.006, .022, .055, .036); arm.rotation.z = s * .1;
    Object.assign(j, { ['thigh' + side]: thigh, ['shin' + side]: shin, ['foot' + side]: foot, ['arm' + side]: arm, ['fore' + side]: fore });
  }
  g.userData.joints = j; g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return g;
}

/** Sets the joints from walk-motion's gait(). */
export function poseVisitor(g, p) {
  const j = g.userData.joints; if (!j) return;
  for (const [side, leg, arm] of [['L', p.left, p.armL], ['R', p.right, p.armR]]) {
    j['thigh' + side].rotation.x = leg.hip; j['shin' + side].rotation.x = -leg.knee; j['foot' + side].rotation.x = leg.ankle;
    const out = (side === 'L' ? -1 : 1) * (p.spread || 0); j['thigh' + side].rotation.z = out; j['shin' + side].rotation.z = -out * .8;   // astride: knees apart, shins hanging
    j['arm' + side].rotation.x = arm; j['fore' + side].rotation.x = p.elbow;
  }
  j.hips.position.y = .95 - p.drop; j.spine.rotation.set(-p.lean, p.twist, 0); j.head.rotation.set(p.lean, -p.twist, 0);
}
