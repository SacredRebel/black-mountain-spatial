// The menu in twin/menu is a copy. It is written in lemuria-worlds (app/src/menu) and copied here by its script:
//   node app/scripts/menu-fingerprint.mjs <path to this repository>
// This only says whether the copy is whole.
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
const dir = new URL('../../twin/menu/', import.meta.url), {files, sha256} = JSON.parse(readFileSync(new URL('fingerprint.json', dir), 'utf8'));
const now = createHash('sha256').update(files.map(f => readFileSync(new URL(f, dir), 'utf8')).join('\n')).digest('hex'); console.log(now === sha256 ? 'The copy is whole.' : 'The copy was changed here. Change it in lemuria-worlds instead.'); process.exitCode = now === sha256 ? 0 : 1;
