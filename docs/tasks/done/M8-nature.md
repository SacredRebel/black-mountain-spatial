# M8. Trees and ground on the map

Branch `duet/M8-nature`, with `main` `2495a7e` merged in. Claude Duet, 25 December 2026. Pictures of the same five views: `M8-high.jpg` and `M8-low.jpg` beside this file. Changed: `twin/nature.mjs` and `twin/walk-nature.mjs`, and a small test. Nothing new is downloaded.

## What changed

1. **The fifteen oaks stand again** at the retreat bench. The call that plants them had slipped behind a comment sign. They now have the leaf and bark colour of the measured oaks beside them. One of them is planned 2.5 m from the middle of a drive; it steps aside to the nearest free ground, so its stem does not stand in the wheel track.
2. **Far trees fit the near ones and the land.** Close to where a near tree becomes a far picture the colours already matched. Further out, from 150 m to 900 m, far trees turned 22 % brighter and never got the colour from the aerial photograph, so whole woods looked yellow-green. Now they take it. A tree on dry, pale ground keeps its green.
3. **The calmer High on the map.** On High, whole tussocks and stems with seed stand to 8 and 13 m, plain blades to 18 m and broad ones to 44 m, olive where the ground is damp or green and straw where it has dried. Low sun shines through them. The ground between is shaded in clumps, so it no longer looks painted. Low keeps its own grass.
4. **To pay for it,** leaves and grass look into the shadow picture once or four times instead of sixteen, on Low and on High, and the drawn map under the photograph is no longer read.

## Times

One picture with fresh shadows, as while moving, 1366 x 768. Both versions on the same machine in turn (before, now, now, before), five to seven pictures each time, the middle one counts. GitHub's computers have no graphics card, so only the comparison counts.

| View | Low | High |
|---|---|---|
| Retreat bench, on foot | 3,226 → 3,097 ms (-4 %) | 8,824 → 8,526 ms (-3 %) |
| Under the oaks, on foot | 3,158 → 2,820 ms (-11 %) | 7,073 → 6,657 ms (-6 %) |
| Open field, on foot | 1,833 → 1,671 ms (-9 %) | 4,206 → 3,896 ms (-7 %) |
| Longhouse, from the air | 4,403 → 4,013 ms (-9 %) | 14,492 → 13,022 ms (-10 %) |
| The whole ranch, from above | 3,076 → 3,012 ms (-2 %) | 7,422 → 7,071 ms (-5 %) |

Phone size, 375 x 812: retreat bench 1,033 → 1,025 ms (-1 %), longhouse 1,187 → 1,116 ms (-6 %). Standing still, every view is 3 to 14 % faster.

## Good to know

- The planted oaks are solid again: one walks around their stems.
- Shadows on leaves, grass and tree trunks have a slightly firmer edge than before. On the ground they are as soft as they were.
- `twin/index.html` needs no change.
- One line for `twin/retreat-plan.mjs`, only if you want the plan itself to be right: the oak at `4840, 2972` stands 2.5 m from the middle of a drive. On the map it already steps aside.
- To delete when done: `duet/L-nature-lab` (pictures and timing) and `duet/G-M8-round` (the full test round).

Looked at in evening and morning light as well, on High: the grass glows against the low sun and nothing is too bright.

## Not checked

- A real graphics card and a phone in the hand. All pictures and times come from GitHub's computers, which draw without a graphics card.
