# RELEASE. One finished branch per repository

Claude Duet. The finished branches of lemuria-worlds and black-mountain-spatial are on `main` since 24 December 2026, as `docs/tasks/NEW-INTERFACE.md` asks. This same report lies in each repository; the tags are in `LANDED.md` beside it.

## The result

Everything you listed is merged, tested as a whole and works as one visit: map, ranch gate, walking and riding, buildings, a door into Lemuria Worlds and back.

- **The map** starts calmer than today: on a computer without a graphics card the longest standstill while loading is 7.5 seconds instead of 11.5, at phone size 4 instead of 9. Walking and flying cost about the same as today; a few views where white blocks became real buildings cost up to 15 % more.
- **Worlds on Low** is as fast as today or faster. **Worlds on High is slower than you allowed**, see Times.

| Repository | Branch | Last commit before this report | Base (`main`) |
|---|---|---|---|
| lemuria-worlds | `duet/release` | 6fe139c (with the fix after it) | `5c1a3e4` |
| black-mountain-spatial | `duet/release` | 6c641f2 | `dcadb6e` |
| playground-app | `duet/release` | `main` itself, this report is the only commit, not on `main` | `11661ba` |
| lemuria-life | none | FINISH.md lists nothing for it and nothing here needs a change there | |

**On `main`:** first lemuria-worlds, then black-mountain-spatial, because the map asks Worlds for its models. Both moved forward to exactly the tested commit; no history was changed. Worlds is live by itself; **the map is still to be published by the architect**. Please merge there without squashing: Worlds names the map commits `c0a643c` and `35ed7c6` as the source of the nine homes and the Signature Estate.

**Back to before:** the branch `duet/before-release` in each repository is the old `main`.

**How it fits the new interface.** Nothing in this release changes how a menu looks. The new menu comes on top, step by step behind `?menu=new`, and it draws on what is here: the pictures of Places, Mark's routes, rides and gallery, the character that walks over, and the quiet land behind an open menu.

## What is inside

**Map (black-mountain-spatial)**

| Branch | Version | What it brings |
|---|---|---|
| `map/partner-welcome` | `3260f8d` | The ranch gate and the private entrance, unchanged. The sealed file was not opened, renamed or repacked. |
| `l70/open-world-engine` | `239d3e7` | Mark's Explore: search, routes, riding, compass, gallery |
| `duet/M6-light-doors` | `6af8df4` | Lighter portals |
| `duet/X2-residences` | `2ec4ac5` | Nine of Mark's homes |
| `duet/X3-signature` | `b13c38e` | Signature Estate 1.2.0, model files only |
| `duet/Q1-buildings` | `9d07c73` | Q0 patch, drawn buildings, near and far by size, the facade of the sound stages |
| `duet/Q2-lighter` | `0432588` | Fewer triangles and draw calls, the walk is got ready quietly |
| `duet/Q3-sharp` | `b85b9ea` | Sharp still picture at rest |

**Worlds (lemuria-worlds)**

| Branch | Version | What it brings |
|---|---|---|
| `worlds/L70-02-render-engine` | `66a8744` | Mark's light and materials, newest version, inside `duet/X1-light` |
| `worlds/L70-04-living-nature` | `fbd5fd7` | Nature |
| `worlds/L70-06-story` | `aac66cd` | The story |
| `worlds/L70-07-live` | `11de789` | Playing together. **The switch stays off**, as you asked |
| `worlds/L70-08-spatial` | `f5bf00d` | Tracked hands, the land on a table |
| `worlds/character-to-map` | `9ea53d3` | Your character walks over to the map |
| `duet/X1-light`, `X2`, `X3`, `X4` | `b117c47`, `a02d397`, `728c852`, `6aa2abc` | Light made fast, nine homes, Signature Estate, Temple of Resonance |

All of Mark's work came in by merging his commits. None of his branches was pushed to.

**The two characters.** With a private link the partner's own character is the visitor. Without a link Mark's rule holds: the character made in Lemuria Worlds.

**One menu.** Mark's Explore had a third way to choose what the map shows, "Existing", beside Today and Vision at the top. It is hidden; Explore keeps "Proposed" and "Future concepts".

## The Temple of Resonance can wait

You have not accepted it yet. It is on the list of Masterworks through one commit in lemuria-worlds, `4488ada`. To take it out: `git revert 4488ada`. I tried that: everything still builds and all tests pass (1,033). It has no place on the map either way.

## Left out, and why

- `duet/Q4-view-sphere`: an experiment, as the task says. Its result: today's far model wins, see `docs/tasks/done/Q4.md` there.
- `worlds/W2-one-control`: belongs to another agent.
- Vesica House (no model) and Spiral Ramp Observatory (its spot is not safe): both stay marked as early concepts.
- All `*-lab` branches: they only held measurements and are deleted.
- **Pushed by Mark but not on your list, so not in here:** map `l71-01/resonance-walkable-v02`, `l71-07/visual-reference-index`, `l67/architectural-engine`, `l67/creations-output`, `codex/l63-08-production`. His packages L71-02, 03, 05 and 06 are not on GitHub yet (issue 33, 23 December).

## Times

All from GitHub's computers, which have no graphics card: a real one is many times quicker, so **compare the columns only**. They also work out pixels that are hidden behind something, which a graphics card skips.

**Opening the map** (median of three loads)

| | Computer, main | release | Phone size, main | release |
|---|---|---|---|---|
| Opening picture gives way | 3.9 s | 11.8 s | 3.7 s | 12.5 s |
| First whole view really finished, seen from the page | 23.2 s | 11.8 s | 14.3 s | 12.5 s |
| Longest standstill | 11.5 s | 7.5 s | 9.2 s | 4.0 s |
| Standstill in total | 23.6 s | 18.5 s | 17.9 s | 10.1 s |
| Quiet after | 39.4 s | 40.7 s | 25.3 s | 22.1 s |
| Data on opening | 16.6 MB | 19.6 MB | 14.8 MB | 17.9 MB |

Two things to read with care. Today the opening picture leaves before there is anything to see; in the release it stays until the first view is finished, so it leaves later on a slow computer. And on main the page itself stands still for about ten seconds, so its first view may have been there earlier than the page could notice.

**One picture from the air, computer size**

| View | main | release | change |
|---|---|---|---|
| Ranch and vision, first view | 9.97 s | 9.29 s | −7 % |
| Ranch gate | 7.80 s | 7.23 s | −7 % |
| Estates | 5.67 s | 5.31 s | −6 % |
| Pentagram Court | 9.25 s | 8.85 s | −4 % |
| Courts | 9.61 s | 9.31 s | −3 % |
| Village | 5.77 s | 5.30 s | −8 % |
| Hamlet | 5.47 s | 4.96 s | −9 % |
| Longhouse | 8.23 s | 7.75 s | −6 % |
| Retreat | 4.21 s | 3.84 s | −9 % |
| Cabins | 3.58 s | 3.42 s | −4 % |
| Cluster homes | 3.26 s | 3.11 s | −5 % |
| The whole land | 5.11 s | 4.39 s | −14 % |

Measured side by side on the same machine, middle picture of each view at 1366×768. All twelve are faster, because fewer triangles and fewer separate drawings are needed: in the first view 1.71 million triangles instead of 2.05, and 255 drawings instead of 443.

**One picture on foot, computer size**

| View | main | release | change |
|---|---|---|---|
| Arrival | 9.16 s | 8.62 s | −6 % |
| Inside the ranch gate | 8.05 s | 7.33 s | −9 % |
| Outside the ranch gate | 6.92 s | 6.98 s | +1 % |
| Sound stages | 6.87 s | 7.06 s | +3 % |
| Courts | 8.36 s | 9.12 s | +9 % |

In the last three, main had already lowered its own picture to 1229×691 while the release still drew the full 1366×768, that is 1.24 times as many points in about the same time.

**Phone size:** from the air 6 of 13 views are faster (2 to 14 %), 7 are 1 to 12 % slower. On foot the arrival, the gate inside and the stages are 2 to 8 % faster, the gate from outside 5 % slower, the courts and the hamlet 15 % slower.

**One minute of flying about:** the middle picture takes 1.90 seconds in both; the mean is 1.95 instead of 1.82, because of two slow moments when detailed buildings arrive.

**Lemuria Worlds.** Low: as fast as today or faster in the five places I timed. High: 1.04 to 1.98 times as long as today. Your limit was 1.10, and only the vista keeps it. My estimate for your PC, from your own earlier numbers: architecture about 69 ms (today 66), terrain about 63 (today 54). The table is in `docs/tasks/done/X1.md` there. **Your call:** High stays like this, or Mark's light only on Ultra until it is faster. High is chosen by hand or by a computer that is quick enough; Low is what a phone gets.

## Pictures

In `docs/tasks/done` of black-mountain-spatial (lemuria-worlds takes no pictures):

- `RELEASE-map.jpg`: six views from the air, today and release
- `RELEASE-gate.jpg`: the ranch gate and the two sound stages behind it
- `RELEASE-worlds-high.jpg`: nine places in Lemuria Worlds on High, today and release
- `RELEASE-worlds-ultra.jpg`: the same nine on Ultra
- `RELEASE-signature-estate.jpg`, `RELEASE-temple.jpg`

## When Mark's better models come

His files are never edited. A new version is put in place, under any file name:

1. In lemuria-worlds: `cd app && node scripts/assets/swap.mjs <file.glb> --commit <sha> --path <path in the map repository>`, then `npm run assets` and `node scripts/structures.mjs <map checkout>`. The building is found by name, number or size; if that is not certain the command says so and asks for `--for <id>`.
2. On the map: nothing for a building that Worlds serves. `node scripts/l71/new_version.mjs <file.glb>` renews its picture in Places.
3. Check: `npm test`, `residence-check.mjs` or `drawn-check.mjs` (each room once), one look on Low at phone width and one on High.

Tried once with Pentagram Court under a new name and with an 8K picture: found, light copy made, rooms kept, all tests passed; then put back. The long version is `docs/design/new-version-of-an-asset.md` in lemuria-worlds.

**An 8K picture does not reach a weak device:** it is read at 1,024 on a phone, 2,048 on a headset or small computer, 4,096 elsewhere.

**What would have to be done again when his files come:** the picture in Places (one command), the baked room light (part of the build), and for a building with new rooms its walk check. Our light, placement, loading and sharpness do not depend on today's file sizes. The facade of the sound stages steps aside by itself when a model with its own pictures arrives.

## Good to know

- **I made a mistake on the way and corrected it:** for a while one line of mine hid the finished models on the map. I saw it in the pictures, fixed it, and all times above were measured after that, except the pictures `RELEASE-map.jpg`, which come from a version before it. A check now counts that all 116 stand. I also moved my own measuring branch once with a forced push; it held nothing but measurements.
- **Found on `main`, not changed:** in `twin/walk-nature.mjs`, line 171, the call that plants 15 oaks round the retreat bench sits behind a comment sign, so they never appear. A line break before `if (tx === null` brings them back.
- **Found on `main`, not changed:** the far trees were meant to take their colour from the aerial photo below them (`twin/nature.mjs`, line 130). The word `photo` there reaches the button "Aerial photo" on the page instead, so it has never worked. The new interface has no such button; there it is switched off by name, so the trees look exactly as today.
- Mark's story now opens a **first** Living Earth game with a short prologue (it can be skipped), and its keys for punch, kick and block are gone. Both are his decisions.
- L70-08 adds one address, `/worlds/tabletop`. It is his page, reached from the headset menu.
- The land stays a proposal everywhere, with its labels. No database, payment, token or multiplayer switch was touched.

## Checked

- **The full round of checks on GitHub** was green on exactly the commits that landed. On `main` it had never finished before: the homes, the drawn buildings and the land were cut off after 80 minutes, so I split them into parts. Thirteen civic and farm buildings were walked to the end for the first time; a dozen kinds of rooms have no written design idea yet.
- **All unit tests on the finished branches:** lemuria-worlds 1,038 passed and 1 skipped, black-mountain-spatial 198 passed. Playground has no change.
- **One visit from start to end, at 1366 and 375 px, in a real browser** (`tests/release-visit-browser.mjs`): without a private link nothing about a partner loads or shows; the gate stands on the ground (4 to 11 cm) in Vision and is not there Today; through the gate on foot both ways; all 116 finished models stand; into a building and out; every button once; a door into Lemuria Worlds and back; a wrong key opens the normal map and leaves the address.
- **Mark's Explore** at both sizes: search, routes, walk, ride, cycle, drive, wing, gallery, study layers, compass.
- **Lemuria Worlds in a real browser:** Living Earth played through at desktop, phone and gamepad; Mark's story from the first to the last of its twelve quests; the headset checks; the walker at 60 and 8 pictures a second; masterworks; estates and resort; every room of the Signature Estate; account save; phone input from Playground; the way to this finished map and back.
- **The start at Playground:** its own app did not change, so I did not walk that part again.

## Not checked

- **Your PC, a phone and a headset in the hand.** All times come from GitHub's computers, which have no graphics card.
- **The private entrance with a real key.** I have no key, as you said. Without a link nothing about a partner loads or shows, and a wrong key opens the normal map.
- **The gamepad part of the story check** fails on GitHub's slow computers, on Mark's own branch exactly as here. With a real gamepad on a normal computer I could not try it.
- **The live map.** The architect publishes it.
