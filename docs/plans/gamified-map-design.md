# Gamified map design: the ranch as a game map

**Status: concept, prototyped in the twin as an optional layer.** The land is the board and its facts are the rules. Nothing on the map claims more than the record shows. No zone reads as proposed, approved or built until a dated public record says so.

**Every quest and mission happens inside the twin, never on the land.** Black Mountain Ranch is private land. The rule is playground-app `AGENTS.md` rule 7: no access missions on Black Mountain Ranch or other private land without written permission. A player can look, inspect, plan, compare and walk the 3D ground in the twin's walk mode. Nothing in this design asks a person to go onto the property, and no quest may ever be written to do so.

What exists now (this branch):
- the twin's **Game** tab;
- the layers **Siting study → Proposed anchors** and **Game zones and quest waypoints**;
- deep links;
- an arrival card for visitors from the Playground globe and Lemuria Worlds.

All of it is read from `twin/data/siting.json`, written by `scripts/siting_study.py`. Without that file the twin loads exactly as before.

![Arrival from the Playground globe](siting-shots/arrival-from-playground.jpg)

## 1. Zones

Each of the 18 program territories is a **zone** with a name, an icon id, a colour and a state.

| Zone | Icon id | State today |
|---|---|---|
| A Founders Estates | `estate` | concept |
| B Earth Village Pods | `pod` | concept |
| C Lemuria World Resort & Wellness | `lodge` | concept |
| D Healing Campus | `leaf` | concept |
| E Retreat Center | `lotus` | concept |
| F Majestic Studios | `camera` | concept |
| G White Buffalo Temple & Indigenous Wisdom Center | `lock` | **gated** (no asset, not scored, nothing placed) |
| H Regenerative Agriculture | `sprout` | concept |
| I Farm Community | `barn` | concept |
| J Partner Campuses | `campus` | concept |
| K Energy & Tech Infrastructure | `bolt` | concept |
| L Lemuria Village (arrival) | `gate` | concept |
| M Chalets / Ridge Retreat | `peak` | concept |
| N Equestrian & Ranch Life | `horse` | concept |
| O Water & Recreation | `water` | concept |
| P Healing Gardens | `garden` | concept |
| Q Research & Demonstration | `flask` | concept |
| R Conservation Sanctuary | `shield` | **protected** (stays conservation) |

The icon ids are names, not artwork. The twin draws a lettered badge in the zone's colour. The Playground app and Lemuria Worlds map each id to their own icon set.

### The state ladder

| State | Means | What moves a zone here | Zones now |
|---|---|---|---|
| Concept | a placement for discussion on the real ground | the siting study | 16 |
| Proposed | a site plan submitted to Ventura County Planning | a county case number | 0 |
| In review | the county is reviewing it (CEQA, hearings) | a dated notice or hearing | 0 |
| Building | permits issued, work on the ground | a permit number | 0 |
| Live | built, inspected and in use | a final inspection | 0 |

Two states sit outside the ladder: **gated** (G) and **protected** (R).

**The rule:** a state changes only when a dated public record is added to the pack. It never changes by script, by a quest or by a design decision. The twin shows the ladder with its real counts (16 / 0 / 0 / 0 / 0) on the Game tab.

![Game tab: the ladder, quests, chapters, zones](siting-shots/phone-game-tab.jpg)

### Zones on the twin's terrain

The **Game zones** layer paints each territory by state:
- a concept zone gets a dashed outline in its colour;
- G gets a grey hatch, with nothing in it;
- R gets a solid green edge.

The **Proposed anchors** layer shows the siting study's verdict for every zone:
- a ring in the verdict's colour (keep green, move cyan, flag amber) at the proposed anchor;
- for a move, a dashed arrow from the record's anchor (hollow ring) to the proposed one;
- small dots on the extra lots of dispersed programs (pods, halls, chalets).

The Game tab can also move the gold territory markers to the proposed anchors, so the study's layout can be walked.

![Proposed anchors over the valley](siting-shots/siting-anchors-overview.jpg)

![A zone opened from a deep link](siting-shots/zone-deeplink-I.jpg)

## 2. Quests on land facts

A quest is a walk inside the 3D twin, never on the real ranch (playground-app `AGENTS.md` rule 7: no access missions on Black Mountain Ranch or other private land without written permission). It goes to a real place on the twin's terrain and teaches one real fact. It completes when the walker comes within the waypoint's radius in the twin: walk mode (V), the guided walk or the phone joystick. Flying there does not count, and nothing is done on the land itself. Progress stays in the browser (`localStorage["bmr-quests"]`). **XP is a learning counter, nothing more.** It carries no reward, no token, no claim on land and no stake in the project.

| Quest | XP | Waypoint | The fact (computed from the pack on each run) |
|---|---:|---|---|
| Arrive at the gate | 10 | the arrival lot (pack spawn) | the arrival fronts SR-150 on one of the only OS-20 lots, in the scenic corridor |
| Inspect the healing campus bench | 20 | D's proposed site | 3.04 ac of building ground at 1,261 ft, 2.9 % mean slope, 0 % landslide, well 521 m |
| Find the water | 20 | the three active wells nearest the arrival | 10 active DWR wells on ranch parcels; yield and rights unknown |
| The pond, not a lake | 15 | the NWI pond nearest O | there is no central lake; the creek is steelhead critical habitat |
| Walk the steepest fire-access grade | 25 | the steepest 20 m+ road stretch | 41.8 % over 23 m (estimated from the terrain grid, not surveyed); 23.2 % of road length is steeper than the 10 % fire-apparatus default |
| Where the power comes in | 15 | the SCE 66 kV line | the line crosses only the south-west lots, 3.9 km from the arrival village's site |
| Stand at the sanctuary edge | 15 | the highest R site | 1,366 ac kept wild: trails, wildlife corridor, habitat credit |
| Find the chalet view | 15 | M's proposed pad | buildings stay below the mapped ridgeline, under Dark Sky rules |

Rules for adding quests:
- a quest happens in the twin only: look, inspect, plan, compare, or walk the 3D ground. It never asks anyone to visit the ranch, which is private land, and never sends anyone there without written permission;
- a quest leads to a land fact with a source in the pack;
- it never leads onto G's bench and never presents a concept as a promise;
- its fact text is generated, so it changes when the data does.

Candidates once the data exists:
- "walk the fire-access loop" in the twin's walk mode, after VCFD confirms its grade limit;
- "the survey corner", once a survey is transcribed (B7);
- "the oak line", once a canopy layer lands (B3).

![Walking a quest](siting-shots/quest-gate-walk.jpg)

## 3. Progression: phases as chapters

The twin's four scenarios are the chapters:

| Chapter | Opens with | Today |
|---|---|---|
| Today | — | open: the land as recorded |
| Phase 1 · Foundation | Tier 1 zoning clearances (by right) | locked: nothing filed, preview only |
| Phase 2 · Expansion | a Conditional Use Permit (Tier 2) | locked: nothing filed, preview only |
| Phase 3 · Full vision | a General Plan amendment and a SOAR vote (Tier 3) | locked: nothing filed, preview only |

A locked chapter can always be previewed: clicking it switches the scenario, as the top bar does. The chapter list never shows it as open. A chapter opens on the same rule as a zone's state: a dated record in the pack.

The pack has no field for that yet. The proposed addition is a `milestones` list in `pack.json`: `{id, chapter, zone?, record, date, source}`. `scripts/siting_study.py` would read it into `siting.json` (`states` counts and chapter locks). That is not built. Today every lock is hard-wired to "nothing filed", which is true.

## 4. Arrival from the Playground globe

1. On the Playground globe, the ranch's node (`/node/black-mountain-ranch`) links to `https://black-mountain-spatial.vercel.app/twin/#from=playground`. Lemuria Worlds links with `#from=worlds`, lemuria.life with `#from=lemuria`.
2. The twin loads the real ground and opens the **arrival card**. It says where the visitor came from and what this is: real terrain and the county record under a proposal, nothing surveyed, entitled or built.
3. **Start: arrive at the gate** puts the visitor in the twin's walk mode at the arrival lot. The first quest completes at once: *Quest complete: Arrive at the gate (+10 XP)*.
4. **Back to …** returns to the page they came from. **Look around** closes the card. The Game tab and the zones layer are already open.

![Phone arrival](siting-shots/phone-arrival.jpg)

## 5. What the Playground app and Lemuria Worlds need

**To link (works today, nothing else needed):**

| Link | Opens |
|---|---|
| `https://black-mountain-spatial.vercel.app/twin/#from=playground` | arrival card, Game tab, zones layer |
| `…/twin/#from=worlds` | the same, with "Back to Lemuria Worlds" |
| `…/twin/#zone=C` (any letter A–R) | the zone's card on the Game tab, the proposed-anchors layer, the view flies to its anchor. G opens its gated note and flies nowhere |
| `…/twin/#quest=water` (ids: `gate`, `healing-bench`, `water`, `pond`, `fire-grade`, `power`, `sanctuary`, `ridge`) | the quest's first open waypoint |
| `…/twin/#view=siting` or `#view=game` | the Game tab with that layer on |

The parameters combine: `#from=playground&zone=D`. The twin's return links are fixed in `twin/index.html`:
- `https://playground-app-main.vercel.app/node/black-mountain-ranch`
- `https://lemuria-worlds.vercel.app/worlds/black-mountain`
- `https://lemuria.life/black-mountain`

**To show zone states or quests on their own pages (read the data):**
- Read `twin/data/siting.json` (schema 1). It holds:
  - `states[]` `{id, name, what}`;
  - `zones[]` `{letter, name, icon, color, state, verdict, acres, permit, cur, rec, gain, cur_score, rec_score, rec_apn, flags[], needs, extra[]}`;
  - `quests[]` `{id, title, xp, stops[{at, r, name}], fact}`;
  - `budget`.
- Coordinates `cur`, `rec`, `extra` and `stops[].at` are **pack-frame metres** (x east, y north). Convert with `pack.json → frame`: lng = origin_lng + x / metres_per_deg_lng, lat = origin_lat + y / metres_per_deg_lat. Or take lng/lat from `analysis/siting/proposed-sites.geojson`.
- The site serves no CORS headers today (`vercel.json` holds only the root redirect). So either:
  - (a) the apps copy `siting.json` at build time from the repo, or
  - (b) `vercel.json` gains a header rule for `/twin/data/siting.json` naming the two app origins. That is a deploy-config change for the owner to approve. It is not in this branch.
- **Display rules:**
  - show a zone's state exactly as `state` says;
  - never draw an asset for G;
  - never present XP, a quest or a chapter as access, ownership, investment or approval;
  - never turn a quest into an invitation to visit the land. Missions stay virtual: the ranch is private, and access needs written permission.

## 6. Prototype scope and what was not built

Built:
- the two layers, the Game tab, quests with walk-in completion, chapters as previews, the arrival card, deep links;
- the option of markers at the proposed anchors.

All of it is additive in `twin/index.html`: no dependency, three.js as before.

Rendered in Edge (Playwright, `channel: "msedge"`) at 1440 × 900 and at 390 × 844 (phone), with no page errors. Checked:
- a quest completing on a walk;
- the twin loading with `siting.json` missing (Game tab hidden, 30 layers as before).

Not built:
- the `milestones` block that would open chapters and move states;
- per-account progress (it stays in this browser);
- quest audio and visuals beyond the waypoint rings;
- the siting layout as a full building scenario. That would mean `build_twin.py` reading `analysis/siting/placements.json` to re-site the massing, and it waits until the owner decides on the proposed moves.

![Zones and quest waypoints from above](siting-shots/game-zones-and-quests.jpg)
