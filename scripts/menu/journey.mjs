// twin/data/journey.v1.json: the words of the story, the neighbours and the notes, exactly as Living Earth in Lemuria Worlds has them.
// The map only shows them and points the way; the story is played, and its progress kept, inside Living Earth.
//   node scripts/menu/journey.mjs <a lemuria-worlds checkout with app/node_modules>
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';
import {writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
const worlds = resolve(process.argv[2]), {buildSync} = createRequire(join(worlds, 'app/package.json'))('esbuild'), tale = join(worlds, 'app/src/worlds/living-earth/tale');
const {code} = Object.assign({}, {code:buildSync({stdin:{contents:`export {QUESTS} from ${JSON.stringify(join(tale, 'quests.ts'))}; export {PEOPLE, TONES} from ${JSON.stringify(join(tale, 'places.ts'))};`, resolveDir:tale}, bundle:true, format:'esm', write:false}).outputFiles[0].text});
const {QUESTS, PEOPLE, TONES} = await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const out = {schema:'bmr-journey/1', about:'Copied from lemuria-worlds, app/src/worlds/living-earth/tale. Do not edit here: run scripts/menu/journey.mjs.', source:execFileSync('git', ['-C', worlds, 'log', '-1', '--format=%H', '--', 'app/src/worlds/living-earth/tale'], {encoding:'utf8'}).trim(),
  notes:TONES.map(t => ({id:t.id, name:t.name, who:t.who, means:t.means})),
  people:PEOPLE.map(p => ({id:p.id, name:p.name, role:p.role, about:p.about, place:p.place, note:p.tone, body:p.body})),
  story:QUESTS.filter(q => q.line === 'story').map(q => ({id:q.id, title:q.title, by:q.by, why:q.why, learned:q.learned, steps:q.steps.map(s => s.text)}))};
writeFileSync(new URL('../../twin/data/journey.v1.json', import.meta.url), JSON.stringify(out, null, 1)+'\n'); console.log(out.story.length, 'quests,', out.people.length, 'people,', out.notes.length, 'notes');
