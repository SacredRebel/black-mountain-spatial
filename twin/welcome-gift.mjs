// The gift of a private welcome stands within a moment, from its own small sealed card; the map and the character load behind it.
// Opened before the land is there, it says so and its line keeps moving; welcome.mjs takes over from the first picture of the land.
import {linkFrom, unseal} from './welcome-seal.mjs';

let kept = null; try { kept = sessionStorage.getItem('bmr-welcome-now'); } catch { /* no storage */ }
const link = linkFrom(location.hash) ?? linkFrom('#welcome=' + kept), box = document.getElementById('gifting');
if (link && box && globalThis.crypto?.subtle){
  const get = f => fetch(`data/welcome/${f}.bin`), G = globalThis.__gift = {id: link.id, shown: false, opened: false, audio: null}; G.card = get(link.id + '-card').then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(b => unseal(link.id + '-card', new Uint8Array(b), link.key)).then(({meta}) => {
    if (!meta.open || !box.isConnected || !document.documentElement.classList.contains('gifting')) return null;   // the map was quicker: its own card stands
    const say = box.querySelector('p'), open = Object.assign(document.createElement('button'), {type: 'button', textContent: 'Open'}); G.shown = true;
    box.querySelector('b').textContent = `For ${meta.name}`; say.textContent = meta.open; box.classList.add('gift'); box.append(open); open.focus({preventScroll: true});
    open.onclick = () => { G.opened = true; try { G.audio = new (globalThis.AudioContext || globalThis.webkitAudioContext)(); void G.audio.resume(); } catch { G.audio = null; }   // a browser lets sound begin only inside a press
      open.remove(); box.classList.remove('gift'); box.classList.add('opened'); say.textContent = 'The ranch is getting ready for you'; };
    return meta;
  }).catch(() => null);   // no card: the opening screen stays until the map brings the gift itself
}
