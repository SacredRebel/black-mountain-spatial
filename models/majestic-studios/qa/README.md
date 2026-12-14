# Majestic Studios V41-A

- **Defect fixed: the north suite had no opening.** The room is at x 7.2–12, y 9–15, about 27 m². `c91ca45_enclosure.json` shows it unreachable; `v41_enclosure.json` shows it reachable. V41 adds a 1.0 m doorway from the staff corridor, with an oak header.
- **Enclosed floors.** A hidden `Enclosed floors` collection has one upward plane per room, so `floor_areas()` measures area from geometry. Seven rooms total **1,271.99 m²**.
- **Room and opening data.** `program.v41.json` is a copy of what the generator writes. It holds 7 rooms (with uses where the source had none, marked as proposed) and 8 openings.
- **Engine configuration.** The change for V34-B is proposed in `docs/master-plan/asset-handoffs-v41.json`; this branch does not edit `production/**`. It would remove the waiver, add the area range and rooms, and add the edit-suite route.
- **Not run:** Blender regeneration, the geometry gate and GLB export. These need `bpy`.
