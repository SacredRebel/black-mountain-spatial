import {validateCatalog} from './asset-preflight.mjs';

export function studyPackURL(params) {
  const name = params.get('community') === 'synthetic' ? 'synthetic-pack.json' : 'pack.json';
  return new URL('../models/study-packs/' + name, import.meta.url);
}

export async function readStudyPack(packURL) {
  const url = new URL(packURL, location.href);
  if (url.origin !== location.origin) throw Error('Study pack must be same-origin');
  const response = await fetch(url, {redirect: 'error'});
  if (!response.ok) throw Error('Study pack unavailable');
  const pack = await response.json();
  const catalog = validateCatalog(pack.architecture, pack.id);
  if (pack.authority !== 'synthetic' || pack.frame !== 'local-metres' || typeof pack.name !== 'string' ||
      !Array.isArray(pack.destinations) || pack.destinations.length !== catalog.length) throw Error('Invalid synthetic study pack');
  if (!catalog.length) throw Error('Study pack unavailable');   // the published pack is empty: the studies are built locally
  const seen = new Set();
  const destinations = pack.destinations.map(site => {
    const asset = catalog.find(candidate => candidate.id === site.id);
    const arrival = asset?.navigation_anchors.find(anchor => anchor.id === site.arrival);
    if (!asset?.collision || !arrival || seen.has(site.id) || typeof site.name !== 'string' ||
      typeof site.description !== 'string' || !Number.isFinite(site.heading)) throw Error('Invalid study destination');
    seen.add(site.id);
    return {asset, arrival, name: site.name, description: site.description, heading: site.heading};
  });
  return {name: pack.name, root: new URL('./', url), destinations};
}
