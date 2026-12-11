"""Stage: conceptual plans, sections, elevations and measured schedules from the model."""
import json
from pathlib import Path

import bpy

from bmtk import cameras, docs, render, scene as sc, stagekit

p = stagekit.params()
out = Path(p["out"])
title = p.get("title", bpy.context.scene.name)
rev = (p.get("source") or {}).get("commit") or "unknown"
subtitle_base = f"{p['production']} · source {rev[:12]} · Blender {bpy.app.version_string}"
drawn = sc.objects_in(p.get("drawn_collections", [sc.ARCHITECTURE, sc.INTERIORS]))
arch = sc.objects_in(p.get("architecture", [sc.ARCHITECTURE]))
sheets, findings = [], []
for level in p.get("plan_levels", [{"name": "Ground floor", "cut_z": 1.2}]):
    svg, n = docs.plan(drawn, level["cut_z"], f"{title} — {level['name']} plan",
                       f"Cut at z = {level['cut_z']} m · {subtitle_base}", p.get("scale", 100))
    name = f"plan-{level['name'].lower().replace(' ', '-')}.svg"
    if svg:
        (out / name).write_text(svg)
        sheets.append({"file": name, "kind": "plan", "cut_z_m": level["cut_z"], "segments": n})
    else:
        findings.append({"check": "empty-plan", "severity": "error", "object": name, "detail": "no geometry at cut"})
for cut in p.get("sections", [{"name": "A", "axis": "y", "at": 0.0}]):
    svg, n = docs.section(drawn, cut["axis"], cut["at"], f"{title} — Section {cut['name']}",
                          f"Plane {cut['axis']} = {cut['at']} m · {subtitle_base}", p.get("scale", 100))
    name = f"section-{cut['name'].lower()}.svg"
    if svg:
        (out / name).write_text(svg)
        sheets.append({"file": name, "kind": "section", "axis": cut["axis"], "at_m": cut["at"], "segments": n})
if p.get("elevations"):
    bounds = sc.world_bounds(arch)
    level = int(p.get("elevation_level", 2))
    render.configure(level, overrides={"resolution": tuple(p.get("elevation_resolution", (1600, 900)))})
    for view in p["elevations"]:
        cam = cameras.orthographic(f"BM elevation {view}", bounds, view)
        bpy.context.scene.camera = cam
        path = out / f"elevation-{view}.png"
        bpy.context.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        sheets.append({"file": path.name, "kind": "elevation", "view": view, "ortho_scale_m": cam.data.ortho_scale,
                       "engine": bpy.context.scene.render.engine})
schedules = {
    "areas": sc.floor_areas(p.get("enclosed_collection", sc.ENCLOSED_FLOORS)),
    "exterior_areas": sc.classify_exterior_areas(),
    "envelope": docs.envelope(arch),
    "materials": docs.material_schedule(sc.mesh_objects()),
    "openings": docs.openings_inventory(sc.mesh_objects(visible_only=False)),
    "stairs": docs.stair_schedule(sc.mesh_objects(visible_only=False)),
    "landscape": docs.landscape_inventory(),
    "rooms": p.get("rooms") or None,
}
missing = []
if not schedules["rooms"]:
    missing.append("Named rooms and room boundaries are not defined in the master; no room schedule.")
if schedules["openings"]["inferred"]:
    missing.append("Door and window types and clear opening sizes are not modelled as data; inventory inferred from object names.")
if not schedules["stairs"]:
    missing.append("No staircase geometry identified by tag or name.")
elif all(s.get("inferred") for s in schedules["stairs"]):
    missing.append("Stair dimensions measured from tread top faces; no stair specification in the master.")
missing.append("Structure, MEP, insulation and code compliance are outside this model and are not assessed.")
(out / "schedules.json").write_text(json.dumps(schedules, indent=2, default=str) + "\n")
md = [f"# {title} — conceptual schedules", "", f"_{docs.DISCLAIMER}_", "", f"Source: {subtitle_base}", "",
      "## Floor area", "", "| Level top z (m) | Enclosed area (m²) | (ft²) |", "|---:|---:|---:|"]
md += [f"| {l['top_z_m']} | {l['area_m2']} | {l['area_ft2']} |" for l in schedules["areas"]["levels"]]
md += [f"| **Total enclosed** | **{schedules['areas']['enclosed_total_m2']}** | **{schedules['areas']['enclosed_total_ft2']}** |", "",
       f"Basis: {schedules['areas']['basis']}. Terraces, pools, courts and landscape are excluded and listed separately:", ""]
md += [f"- {k}: {v['upward_area_m2']} m² upward surface over {v['objects']} objects ({v['basis']})" for k, v in schedules["exterior_areas"].items()]
e = schedules["envelope"]
md += ["", "## Building envelope", "", f"{e['length_x_m']} m × {e['width_y_m']} m × {e['height_z_m']} m high. {e['basis']}.", "",
       "## Materials", "", "| Material | Objects | Surface area (m²) |", "|---|---:|---:|"]
md += [f"| {m['material']} | {m['objects']} | {m['surface_area_m2']} |" for m in schedules["materials"]]
md += ["", f"## Doors and windows ({schedules['openings']['basis']})", "", "| Element | Kind | Count | Bounding sizes (m) |", "|---|---|---:|---|"]
md += [f"| {i['name']} | {i['kind']} | {i.get('count', 1)} | {i.get('bounding_sizes_m', [i.get('clear_width_m'), i.get('clear_height_m')])} |" for i in schedules["openings"]["items"]]
md += ["", "## Stairs", ""] + [f"- {s['name']}: {json.dumps({k: v for k, v in s.items() if k != 'name'})}" for s in schedules["stairs"]]
md += ["", "## Water and landscape", ""] + [f"- {w['name']}: {w['size_m']} m, upward area {w['upward_area_m2']} m²" for w in schedules["landscape"]["water_bodies"]]
md += [f"- {k}: {v}" for k, v in list(schedules["landscape"]["landscape_elements"].items())[:25]]
md += ["", "## Missing architectural data", ""] + [f"- {m}" for m in missing]
(out / "schedules.md").write_text("\n".join(md) + "\n")
stagekit.finish(p, {"master": bpy.data.filepath, "sheets": sheets, "missing_data": missing,
                    "enclosed_total_m2": schedules["areas"]["enclosed_total_m2"]}, findings)
