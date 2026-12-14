"""Stage: geometry validation of an architectural master (metric scale, floor areas,
mesh integrity, floating objects, intersections, cameras, routes, collision, rooms)."""
import json
from pathlib import Path

import bpy

from bmprod import navigation

from bmtk import integrity, scene as sc, stagekit
from bmtk import docs as d

p = stagekit.params()
findings = []
units = sc.unit_report()
if not units["metric"]:
    findings.append({"check": "metric-scale", "severity": "error", "object": "scene",
                     "detail": f"units {units['system']} scale_length {units['scale_length']}"})
for item in units["problem_scales"]:
    findings.append({"check": "object-scale", "severity": "error", "object": item["object"], "detail": item["issue"]})

areas = sc.floor_areas(p.get("enclosed_collection", sc.ENCLOSED_FLOORS))
if not areas["found"]:
    findings.append({"check": "missing-floor-definitions", "severity": "error", "object": "scene",
                     "detail": "no enclosed floor collection; floor area cannot be measured"})
exp = p.get("expected", {})
if "enclosed_area_m2" in exp:
    lo, hi = exp["enclosed_area_m2"]
    if not lo <= areas["enclosed_total_m2"] <= hi:
        findings.append({"check": "enclosed-area-out-of-program", "severity": "error", "object": "Enclosed floors",
                         "detail": f"{areas['enclosed_total_m2']} m² outside approved {lo}-{hi} m²"})
arch = sc.objects_in(p.get("architecture", [sc.ARCHITECTURE]))
env = d.envelope(arch) if arch else None
for key, (lo, hi) in exp.get("envelope_m", {}).items():
    value = env.get(key) if env else None
    if value is None or not lo <= value <= hi:
        findings.append({"check": "unexpected-scale", "severity": "error", "object": "Architecture",
                         "detail": f"{key} = {value} m outside expected {lo}-{hi} m (possible rescaling)"})

integrity_targets = sc.objects_in(p.get("integrity_collections", [sc.ARCHITECTURE, sc.INTERIORS]))
mesh_findings, mesh_stats = integrity.mesh_integrity(integrity_targets)
findings += mesh_findings

fl = p.get("floating", {})
if fl.get("enabled", True):
    candidates = sc.objects_in(fl.get("collections", [sc.ARCHITECTURE, sc.INTERIORS]))
    supports = sc.mesh_objects(visible_only=False)
    findings += integrity.floating_objects(candidates, supports, fl.get("tolerance", 0.05), fl.get("allow", []))

ix = p.get("intersections", {})
pair_count = None
if ix.get("enabled", True):
    found, pair_count = integrity.intersections(sc.objects_in(ix.get("collections", [sc.ARCHITECTURE])),
                                                ix.get("ignore", []), ix.get("max_report", 40))
    findings += found

cams = [o for o in bpy.context.scene.objects if o.type == "CAMERA"]
findings += integrity.camera_checks(cams, sc.mesh_objects(visible_only=True))

routes_report = None
if p.get("routes_file") and Path(p["routes_file"]).is_file():
    nav = json.loads(Path(p["routes_file"]).read_text())
    routes = {k: [stagekit.gltf_to_blender(pt) for pt in v]
              for k, v in navigation.routes(nav, p.get("route_paths")).items()}
    obstacles = sc.objects_in(p.get("route_obstacles", [sc.ARCHITECTURE]))
    route_findings = integrity.route_obstructions(routes, obstacles, p.get("route_heights", [0.3, 1.0, 1.7]))
    findings += route_findings
    routes_report = {"routes": len(routes), "segments": sum(len(v) - 1 for v in routes.values()),
                     "blocked": len(route_findings)}
elif p.get("routes_file"):
    findings.append({"check": "missing-route-data", "severity": "warning", "object": p["routes_file"],
                     "detail": "routes file not found"})

for name in p.get("require_collision", []):
    if not sc.objects_in(name):
        findings.append({"check": "missing-collision-geometry", "severity": "error", "object": name,
                         "detail": "required collision collection is empty or missing"})

if not p.get("rooms"):
    findings.append({"check": "missing-room-definitions", "severity": p.get("rooms_severity", "warning"),
                     "object": "program", "detail": "the master defines no named rooms; room schedule cannot be produced"})

stagekit.finish(p, {
    "master": bpy.data.filepath,
    "units": units,
    "floor_areas": areas,
    "envelope": env,
    "mesh_statistics": mesh_stats,
    "intersecting_pairs": pair_count,
    "routes": routes_report,
    "cameras": [c.name for c in cams],
    "objects": len(bpy.context.scene.objects),
}, findings)
