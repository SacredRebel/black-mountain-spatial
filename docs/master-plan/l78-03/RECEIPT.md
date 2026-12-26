# L78-03 receipt — 26 December 2026

**Result:** 474 designs are registered. All 19 designs in the first playable prototype can be walked or met in the game today. None is C7, because no acceptance record exists and the release is on hold.

## Stages reached
| | Designs | C1 | C2 | C3 | C4 | C5 | C6 | C7 | Stages passed |
|---|---|---|---|---|---|---|---|---|---|
| First playable | 19 | 19 | 19 | 19 | 19 | 19 | 19 | 0 | 85.7 % |
| Everything | 474 | 465 | 465 | 146 of 164 | 289 | 433 | 270 | 0 | 68.8 % |

The percentage is stages passed divided by stages that apply. C3 applies only to designs with rooms.

## What was done
| Kind | Count | What it is |
|---|---|---|
| Existing models finished | 330 designs | Shape unchanged. Added what was missing: Blender master, surface maps, lighter version, collision, walking surface, pictures |
| New models from recovered drawings | 103 designs | From L74-03, counted again here |
| New furniture arrangements | 27 | Made from the L74 furniture parts |
| New designs | 5 | From L74-03: three cluster homes, a garden dwelling, a hotel wing. **Not approved by Mark** |
| Concept only | 9 | See "Missing or held" |

## Sources
| Repository | Revision |
|---|---|
| lemuria-worlds `main` | `cbe6fa8` |
| black-mountain-spatial `main` | `1811c89` |
| Tools-skills `main` | `45a2d95` |
| Lyra models | black-mountain-spatial `l75-10/lyra-assets` |
| Issue 33 | read through L78-07B |

## The 163 buildings
76 have a model on the map, 85 have a candidate from L74-03, and 2 are held.

## Checks
| Check | Result |
|---|---|
| Every master and model file opened in Blender (`masters.py`) | 358 assets, 1,186 model files, 0 bad |
| Damage test (`test_production.py`) | 8 of 8 as expected |
| L74-03 models | 112 of 112 sound; unchanged since that receipt except Majestic Stage B, whose lamps were too weak |
| WebP-free copies | 19 written, none needs an extension. **Never opened in Unreal**: there is no Unreal here |

| L79-01 detail standard on the textured buildings ([report](registry/physical-detail-audit.json)) | 34 of 71 pass at all three scales. All 71 pass macro, 62 meso, 35 micro. Most micro gaps are surface names the standard has no entry for, or pictures under 256 pixels a metre |

## Missing or held
| What | State |
|---|---|
| `L71-02_Masterwork_v0.2.0.zip`, `L71-03-Lemuria-Sacred-Craft-Candidate.zip`, `L71-05-Resonance-Engine.zip`, `L71-06-Immersive-Game-Pack.zip` | Not in the repositories or on Drive. Expected in the chats that made them. Recorded hashes are in the registry; L71-06 has none |
| Atlantis, Kingdom of Eternal Nature | No design source found |
| Golden Kingdom of the Sun | Story text only; no drawing, size or plan |
| Temple of the White Buffalo, Indigenous Wisdom Center | Held. No written cultural permission is on record, so neither was modelled |
| Lost Star Calendar (the Maya-inspired fiction) | Models finished. No Maya reader has seen its text |

No replacements were made for any of these.

## Known faults
- **126 designs fail C4** because their worlds are painted with baked colour instead of surface maps: Sky Sea, Celestial Kingdom, Infinite Dream, Lyra and most people and animals. That may be the intended style. **29** have no furniture and **21** have plain materials.
- **18 designs fail C3.** In eight of them the plan itself cuts rooms off; these are listed in the L74-03 receipt.
- **10 are over budget:** four L74 buildings, four Infinite Dream plants and creatures, the Star Calendar caves, and the Lyra city (211,081 triangles in its lightest version).
- **22 have no lighter version.**
- **Weak pictures:** about ten landmark previews are framed from too far away. The path network cannot be seen in its picture. Three temple interiors (Central Sanctuary, Gathering Sanctuary, Temple of Sound) are too dark.
