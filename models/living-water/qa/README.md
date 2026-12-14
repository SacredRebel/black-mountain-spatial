# Living Water V41-A findings

`v41_findings.json` classifies every floating-object warning and every intersecting pair. It covers the engine head `c91ca45` and this branch. The method is in `models/_qa`, and its base run matches the gate's 260 warnings.

| | c91ca45 | V41 |
|---|---:|---:|
| floating-object warnings | 260 | 17 |
| intersecting pairs (complete count; the gate caps its report at 25) | 476 | 393 |
| defects fixed | 547 rows | – |
| open, classified as not defects | – | 17 |
| accepted (bearing contact, intentional lap or embedment) | 124 | 393 |

**Design defects fixed:**

- **Cable guard.**
  - 87 of the 174 cable pieces had no post.
  - The guard top was 0.88 m above the floor, with 0.32 m openings.
  - It is replaced by bronze posts at every chord, laminated glass and an oak cap at 1.07 m.
- **Bridge guards.** The 2 m bays between posts were open; they now have glass infill. The balusters poked through the rail.
- **Columns.**
  - Each column was sunk into its shoe and ran through a rafter, the soffit and the parapet.
  - There was no ring beam: 36 of the 48 rafters had no bearing at the column line.
  - A glulam ring beam is added.
- **Seats and piers.** Bench seats were sunk into their bases. Garden seats floated 0.09–0.19 m and ran into the plaza. Bridge piers ignored grade and pierced the deck.
- **Promenade slab.** It was sunk into the foundation.

**Still open, but not defects (17):**

- **12 tilted columns.** The bound-box corner sits 13 mm below the true underside, so the probe starts inside the shoe.
- **4 slabs embedded in grade.** A downward ray from below grade finds nothing beneath them.
- **1 spanning bridge deck.**

The rafters are now named `Roof | radial oak rafter`. They are still reported, as allow-list info.

Routes are clear before and after.
