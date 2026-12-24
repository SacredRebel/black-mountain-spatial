// One fingerprint over the five shared files of the menu: twin/menu here and app/src/menu in lemuria-worlds must have the same.
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
const dir = new URL('../../twin/menu/', import.meta.url), files = ['icons.mjs', 'geometry.mjs', 'keys.mjs', 'menu.mjs', 'menu.css'];
const sha256 = createHash('sha256').update(files.map(f => readFileSync(new URL(f, dir), 'utf8')).join('\n')).digest('hex');
writeFileSync(new URL('fingerprint.json', dir), JSON.stringify({files, sha256}, null, 1) + '\n'); console.log(sha256);
