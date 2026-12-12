# Blender-free architectural QA (V41-A, architecture lane)

These tools are for sessions without `bpy`. They do not replace the engine's gates. They only let architecture fixes be checked before a Blender session runs `bmprod`.

- `mockbpy/` is a record-only stand-in for `bpy`, `bmesh` and `mathutils`. A generator runs until `save_as_mainfile`, so what gets captured is the **master state** the engine inspects. Modifiers such as bevel are recorded but not applied.
- `geomqa.py` re-implements `bmtk.integrity.floating_objects` and `intersections` (engine `c91ca45`), with the same probes, tolerance and allow-list semantics. It also includes the route segment test.
  - **Calibration:** on Living Water at `c91ca45` it reproduces the gate's **260** floating-object warnings exactly.
- `enclosure.py` rasterises everything that occupies the 0.3–2.0 m body band, dilates it by the agent radius and flood-fills from the entrance. A room the fill cannot reach has no opening.

```sh
cd models/_qa
python3 lw_analyse.py ../living-water/build_living_water.py /tmp/lw.json        # floating + intersections
python3 lw_routes.py  ../living-water/build_living_water.py                     # route obstructions
python3 lw_classify.py /tmp/lw_base.json /tmp/lw_v41.json ../living-water/qa/v41_findings.json
python3 majestic_enclosure.py ../majestic-studios/build_majestic.py             # room reachability
```

Note: `build_majestic.py` writes its navigation and program JSON next to itself. Those files are git-ignored; delete them after a mock run.
