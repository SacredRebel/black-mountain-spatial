// Seals a partner's welcome: node scripts/welcome/pack.mjs <private folder> [site]
// The private folder holds model.glb and welcome.json {"name","greeting"} and, for the opening film, {"open","film":[…]}; LINK.txt with the full link is written there, never here.
// Run it again to seal a new model under the same link; delete LINK.txt first for a new link (and remove the old .bin and -card.bin to end the old one).
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {linkFrom, seal, unseal} from '../../twin/welcome.mjs';

const [folder, site = 'https://black-mountain-spatial.vercel.app/twin/'] = process.argv.slice(2);
if (!folder) throw Error('Say where the private folder is.');
const repo = resolve(fileURLToPath(new URL('../..', import.meta.url))), at = resolve(folder); if (at.startsWith(repo)) throw Error('The private folder must lie outside the repository.');
const kept = join(at, 'LINK.txt'), old = existsSync(kept) ? linkFrom('#' + (readFileSync(kept, 'utf8').trim().split('#')[1] ?? '')) : null;
const id = old?.id ?? Array.from(crypto.getRandomValues(new Uint8Array(16)), b => 'abcdefghijklmnopqrstuvwxyz012345'[b & 31]).join('');
const {name, greeting, open, film} = JSON.parse(readFileSync(join(at, 'welcome.json'), 'utf8')), model = new Uint8Array(readFileSync(join(at, 'model.glb')));
const {file, key} = await seal(id, {v: 1, name, greeting, open, film}, model, old ? new Uint8Array(Buffer.from(old.key, 'base64url')) : undefined);
if ((await unseal(id, file, key)).model.length !== model.length) throw Error('The sealed file does not open.');
const dir = join(repo, 'twin/data/welcome'); mkdirSync(dir, {recursive: true}); writeFileSync(join(dir, id + '.bin'), file);
writeFileSync(join(dir, id + '-card.bin'), (await seal(id + '-card', {v: 1, name, greeting, open, film}, new Uint8Array(), new Uint8Array(Buffer.from(key, 'base64url')))).file);   // the words alone: the gift stands while the rest loads
writeFileSync(kept, `${site}#welcome=${id}.${key}\n`);
console.log(`Sealed ${file.length} bytes. The link is in LINK.txt in the private folder.`);
