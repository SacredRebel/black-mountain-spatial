# Majestic Studios V41-A

- **Defect fixed: the north suite had no opening.** The room is at x 7.2–12, y 9–15, about 27 m². `c91ca45_enclosure.json` shows it unreachable; `v41_enclosure.json` shows it reachable. V41 adds a 1.0 m doorway from the staff corridor, with an oak header.
- **Enclosed floors.** A hidden `Enclosed floors` collection has one upward plane per room, so `floor_areas()` measures area from geometry. Seven rooms total **1,271.99 m²**.
- **Room and opening data.** `program.v41.json` is a copy of what the generator writes. It holds 7 rooms (with uses where the source had none, marked as proposed) and 8 openings.
- **Engine configuration.** The change for V34-B is proposed in `docs/master-plan/asset-handoffs-v41.json`; this branch does not edit `production/**`. It would remove the waiver, add the area range and rooms, and add the edit-suite route.
- **Not run:** Blender regeneration, the geometry gate and GLB export. These need `bpy`.

## V42-A

- **Façade defects fixed.**
  - The 48 sun fins cut through the stone rainscreen panels, and the signage frieze cut through the fins. Together that was 239 of the 322 intersecting pairs.
  - The fins also hung 2 m above grade with nothing under them.
  - The fins now stand 5 mm in front of the panel face, on a cantilevered stone bearing lintel, and rise to the cap recess. The frieze and its lettering sit in front of the fins.
- **Smaller fixes.** The cap was sunk 13 mm into its recess. The reception top, the sofa back and the meeting-chair backs were sunk into or floating off their supports. All now bear on their supports.
- **Measurement planes.** The planes now carry a material, which clears the 7 missing-slot audit errors from V42-B.

`v42_findings.json` uses the production's own geometry parameters (`qa_analyse.py`):

| | c91ca45 | V42 |
|---|---:|---:|
| floating warnings | 61 | 3 (classified, not defects) |
| intersecting pairs | 322 | 179 (all accepted: 98 bearing contacts, 81 assembly joints) |

For comparison, Blender V42-B (bevel evaluated) reported 317 pairs on V41.
