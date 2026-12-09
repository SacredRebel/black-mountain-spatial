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

// B2: bounded local guide over the existing scenario explorer. No AI provider,
// movement, private storage, network request or design mutation.
export function guideAnswer(d, context, question) {
 const no=message=>({kind:'unavailable',message});
 if(typeof question!=='string'||question.length>200||/[\x00-\x1f\x7f]/.test(question))return no('Ask a short question about the displayed concept.');
 const q=question.trim().toLowerCase().replace(/[?.!]$/,'').trim();
 const s=d.scenarios.find(s=>s.id===context?.scenario);
 if(!s)return no('Choose a valid scenario first.');
 const objects=visibleObjects(d,s.id), selected=objects.find(b=>b.id===context.objectId);
 if(context.objectId&&!selected)return no('The selected object is no longer available. Select it again.');
 const source={property:d.id,generated:d.generated,scenario:s.id,scope:'snapshot-only'};
 const answer=(message,extra={})=>({kind:'answer',message,source,...extra});
 const describe=b=>b.label+' — proposed '+b.type.replace(/_/g,' ')+'. First shown in '+scenarioLabel(d.scenarios.find(s=>s.id===b.scenario))+'. '+(b.rooms?.length?'Concept rooms: '+b.rooms.join(', ')+'. ':'')+'Not a surveyed or approved building.';
 if(/^(what already exists here|what is proposed here and what already exists|what exists here|compare scenarios)$/.test(q))
  return answer('Recorded landscape is separate from proposed development. Existing-structure inventory is incomplete. '+objects.length+' proposed objects are displayed; these are not built facilities or approvals. Scenario counts: '+d.scenarios.map(s=>scenarioLabel(s)+': '+s.metrics.buildings).join('; ')+'.');
 if(/^(what is this building|what am i looking at|describe this object)$/.test(q))
  return selected?answer(describe(selected)):answer('No building selected. '+scenarioLabel(s)+' displays '+objects.length+' proposed objects. Select a visible object to inspect its concept.');
 if(/^show me the primary (bedroom|suite)$/.test(q)){
  if(!selected)return no('Select a proposed residence first.');
  const room=selected.rooms?.find(s=>/primary (suite|bedroom)/i.test(s));
  return room?answer(room+' is listed in the selected concept. A reviewed room arrival point is not available in this explorer; no movement performed.',{room}):no('No primary suite or bedroom is listed for this object.');
 }
 if(/^how could we improve (this|the) garden$/.test(q)){
  if(!selected||!/(garden|orchard)/i.test(selected.type+' '+selected.label))return no('Select a visible garden or orchard.');
  return answer('Consider locally appropriate native planting, shade, accessible paths and water-efficient irrigation. Verify ecology, terrain, water and permissions first. Suggestions only, not measured conditions or modifications.',{draftSuggestion:'Review native planting, shade, accessible paths and water-efficient irrigation for this conceptual garden; verify ecology, water availability and approvals.'});
 }
 const target=q.match(/^(?:take me to|find|show me) (?:the )?(.+)$/)?.[1];
 if(target){
  const exact=objects.filter(b=>b.label.toLowerCase()===target||b.id===target);
  const match=b=>b.label.toLowerCase().includes(target)||b.type.replace(/_/g,' ').toLowerCase()===target;
  const matches=exact.length?exact:objects.filter(match);
  if(matches.length===1)return answer(describe(matches[0])+' You can inspect this object; no movement or automatic phase change.',{inspectId:matches[0].id});
  if(matches.length>1)return answer(matches.length+' visible concepts match. Choose one in the existing inspector.',{filter:target});
  return no(d.buildings.some(match)?'A matching concept is listed in another scenario. Select the relevant phase explicitly.':'No matching reviewed destination is registered in this bundle. A generic concept is not a substitute.');
 }
 return no('This local guide supports object identification, scenario comparisons, destination lookup, primary suite questions and garden suggestions. It cannot execute edits or navigate.');
}
