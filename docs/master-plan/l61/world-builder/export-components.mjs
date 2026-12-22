// Generates components-l61.json from lemuria-components.mjs. Run: node export-components.mjs
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { COMPONENTS, PHI, MODULE, SITE_LATITUDE_DEG, LIMITS, GOALS, fibDims, noonAltitudes, LANGUAGE_NOTE } from './lemuria-components.mjs';

const catalogue = {
  schema: 'lemuria-components/1',
  revision: 'L61',
  status: 'proposal-for-worlds-owner',
  note: LANGUAGE_NOTE,
  units: 'metres, Y up, front = +Z, origin at grade under the footprint centre',
  builderContract: { draft: 'v1 (unchanged)', pieceFields: ['id', 'kind', 'x', 'z', 'rotation', 'scale'], scale: 'always 1 for components; params are not stored in draft v1', limits: LIMITS },
  constants: { phi: PHI, module_m: MODULE, fibonacci_dimensions_m: fibDims(), site_latitude_deg: SITE_LATITUDE_DEG, noon_altitudes_deg: noonAltitudes() },
  adviceGoals: GOALS,
  components: COMPONENTS.map((c) => {
    const defaults = Object.fromEntries(Object.entries(c.params).map(([k, p]) => [k, p.default]));
    return { id: c.id, name: c.name, kind: c.kind, educationTopic: c.topic, principle: c.principle, constraints: c.constraints, params: c.params, defaults, defaultGeometry: c.generate(defaults) };
  }),
};
const out = fileURLToPath(new URL('./components-l61.json', import.meta.url));
writeFileSync(out, JSON.stringify(catalogue, null, 1) + '\n');
console.log(`wrote ${out} (${catalogue.components.length} components)`);
