export function validateBundle(d) {
  const id = s => typeof s === "string" && /^[a-z0-9][a-z0-9_-]{0,79}$/.test(s);
  const label = s => typeof s === "string" && s.trim().length > 0 && s.length <= 240;
  if (!d || d.schema !== 1 || !id(d.id) || !label(d.name) ||
      typeof d.generated !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(d.generated) ||
      !Array.isArray(d.scenarios) || d.scenarios.length < 1 || d.scenarios.length > 32 ||
      !Array.isArray(d.buildings) || d.buildings.length > 20000) throw Error("Unsupported community bundle");
  const order = d.scenarios.map(s => s?.id);
  if (order[0] !== "existing" || new Set(order).size !== order.length ||
      d.scenarios.some(s => !id(s?.id) || !label(s.name))) throw Error("Invalid scenario order");
  const ids = new Set();
  for (const b of d.buildings) {
    if (!b || !id(b.id) || ids.has(b.id) || !label(b.type) || !label(b.label) ||
        order.indexOf(b.scenario) < 1 || (b.rooms != null && (!Array.isArray(b.rooms) || b.rooms.some(r => typeof r !== "string")))) throw Error("Invalid conceptual object");
    ids.add(b.id);
  }
  for (const [i,s] of d.scenarios.entries()) {
    const count = d.buildings.filter(b => order.indexOf(b.scenario) <= i).length;
    if (s.metrics?.buildings !== count) throw Error("Inconsistent scenario object count");
  }
  for (const field of ["sources","uncertain"]) if (d[field] != null && (!Array.isArray(d[field]) || d[field].some(x => !x || typeof x !== "object"))) throw Error("Invalid optional data");
  return d;
}

export function visibleObjects(d, scenario, query = "") {
  const order = d.scenarios.map(s => s.id);
  const i = order.indexOf(scenario);
  if (i < 0) throw Error("Unknown scenario");
  const q = String(query).trim().toLowerCase();
  return d.buildings.filter(b => order.indexOf(b.scenario) > 0 && order.indexOf(b.scenario) <= i &&
    [b.label,b.type,b.territory,b.territory_name,b.id].join(" ").toLowerCase().includes(q));
}

export function localProposal(d, scenario, objectId, idea, snapshot, createdAt) {
  if (typeof idea !== "string" || !idea.trim() || idea.trim().length > 1200) throw Error("Invalid idea");
  if (typeof snapshot !== "string" || !/^[0-9a-f]{64}$/.test(snapshot)) throw Error("Missing source digest");
  const available = visibleObjects(d, scenario);
  const b = objectId ? available.find(b => b.id === objectId) : null;
  if (objectId && !b) throw Error("Object unavailable in selected scenario");
  return {schema:1,kind:"local-design-proposal",authority:"proposal",property:d.id,source_generated:d.generated,
    source_sha256:snapshot,scenario,object:b?{id:b.id,type:b.type,scenario:b.scenario}:null,
    object_scope:"snapshot-only; not a permanent registry reference",idea:idea.trim(),created_at:createdAt,status:"unsubmitted"};
}

export function scenarioLabel(s) {
  return s.id === "existing" ? "Recorded landscape" : s.name + " — concept";
}
