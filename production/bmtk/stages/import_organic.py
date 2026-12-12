"""Stage: build the editable Blender master for the V34-ARCH organic Oak from its build plan.

Geometry comes from scene.bin, the exact triangles pt.c rendered, split into the generator's
named components (OBJ group order), with metric units, the generator's UVs and its shading
normals as custom split normals. Materials are Principled node graphs from bmprod/pbr.py.
Cameras and the sun reproduce the pt.c view files. Every object, material and camera carries
its source provenance. The new master is written once to the job workspace; an existing master
with different content is never overwritten (the stage fails instead).
"""
import json
import os
from pathlib import Path

import bpy
import numpy as np

from bmtk import pbr_build, scene as sc, stagekit, lighting

p = stagekit.params()
import hashlib
plan_bytes = Path(p["plan"]).read_bytes()
plan = json.loads(plan_bytes)
p["plan_sha256"] = hashlib.sha256(plan_bytes).hexdigest()
target = Path(p["master"])
findings = []

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
us = scn.unit_settings
us.system, us.scale_length, us.length_unit = "METRIC", 1.0, "METERS"
scn["bm_build_plan"] = {"sha256": p.get("plan_sha256"), "schema": plan["schema"], "generation": plan.get("generation")}
scn["bm_provenance"] = plan["provenance"]

# -- materials -------------------------------------------------------------------------------
mats = [pbr_build.build(spec, provenance={"mats_sha256": plan["mats"]["sha256"]}) for spec in plan["materials"]]

# -- geometry --------------------------------------------------------------------------------
path = plan["scene"]["file"]
with open(path, "rb") as f:
    magic, nv, nt, nm = np.frombuffer(f.read(16), np.int32)
P = np.fromfile(path, np.float32, nv * 3, offset=16).reshape(nv, 3)
N = np.fromfile(path, np.float32, nv * 3, offset=16 + nv * 12).reshape(nv, 3)
UV = np.fromfile(path, np.float32, nv * 2, offset=16 + nv * 24).reshape(nv, 2)
T = np.fromfile(path, np.int32, nt * 4, offset=16 + nv * 32).reshape(nt, 4)

colls = {}


def coll(primary, sub=None):
    """Top-level collection (Architecture, Interiors, Landscape, ...) and an optional
    component sub-collection named '<primary> | <component>'."""
    if primary not in colls:
        colls[primary] = bpy.data.collections.new(primary)
        scn.collection.children.link(colls[primary])
    if not sub or sub == primary:
        return colls[primary]
    key = f"{primary} | {sub}"
    if key not in colls:
        colls[key] = bpy.data.collections.new(key)
        colls[primary].children.link(colls[key])
    return colls[key]


built_tris = 0
for comp in plan["components"]:
    tri = T[comp["tri_start"]:comp["tri_start"] + comp["tri_count"]]
    used, inv = np.unique(tri[:, :3], return_inverse=True)
    faces = inv.reshape(-1, 3)
    mesh = bpy.data.meshes.new(comp["name"])
    mesh.from_pydata(P[used].tolist(), [], faces.tolist())
    local = {int(m): i for i, m in enumerate(sorted(set(int(x) for x in tri[:, 3])))}
    for m in sorted(local, key=local.get):
        mesh.materials.append(mats[m])
    mesh.polygons.foreach_set("material_index", np.array([local[int(m)] for m in tri[:, 3]], np.int32))
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", UV[tri[:, :3]].reshape(-1).astype(np.float32))
    loop_normals = N[tri[:, :3]].reshape(-1, 3)
    if np.abs(loop_normals).sum() > 0:
        if hasattr(mesh, "use_auto_smooth"):
            mesh.use_auto_smooth = True  # Blender < 4.1
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        mesh.normals_split_custom_set([tuple(n) for n in loop_normals])  # zero vectors keep the face normal
    mesh.validate(clean_customdata=False)
    mesh.update()
    obj = bpy.data.objects.new(comp["name"], mesh)
    primary = comp["collections"][0]
    sub = None if comp["component"] == comp["name"] else comp["component"]
    coll(primary, sub).objects.link(obj)
    for extra in comp["collections"][1:]:
        coll(extra).objects.link(obj)
    obj["bm_component"] = comp["name"]
    obj["bm_source"] = {"generator_group": comp["obj_name"], "tri_start": comp["tri_start"], "tri_count": comp["tri_count"],
                        "scene_sha256": plan["scene"]["sha256"], **plan["provenance"]}
    built_tris += len(faces)

if built_tris != plan["scene"]["triangles"]:
    findings.append({"check": "triangle-count", "severity": "error", "object": "scene",
                     "detail": f"built {built_tris} vs plan {plan['scene']['triangles']}"})

# -- cameras and sun -------------------------------------------------------------------------
cam_coll = coll("Cameras")
for c in plan["cameras"]:
    data = bpy.data.cameras.new(c["name"])
    data.sensor_fit = c["sensor_fit"]
    data.angle_y = c["angle_y_rad"]
    data.shift_y = c["shift_y"]
    data.clip_start, data.clip_end = c["clip_start"], c["clip_end"]
    obj = bpy.data.objects.new(c["name"], data)
    obj.location = c["location"]
    obj.rotation_euler = c["rotation_euler"]
    obj["bm_camera"] = {"target": c["target"], "two_point": c["two_point"], "resolution": c["resolution"],
                        "view_file": c["view_file"], "view_sha256": c["view_sha256"]}
    cam_coll.objects.link(obj)
if plan["cameras"]:
    first = plan["cameras"][0]
    scn.camera = bpy.data.objects[first["name"]]
    scn.render.resolution_x, scn.render.resolution_y = first["resolution"]
    sun = first["sun"]
    light = bpy.data.lights.new("V34 | Sun (from pt.c view)", "SUN")
    light.energy = sun["pt_intensity"]
    light.angle = 0.0093  # ~0.53 deg solar disc
    lobj = bpy.data.objects.new(light.name, light)
    lobj.rotation_euler = sun["rotation_euler"]
    lobj["bm_sun"] = sun
    coll("Lighting").objects.link(lobj)
    lighting._sky_world(scn, sun["elevation_deg"], sun["azimuth_deg"], 1.0)
    scn.world["bm_sky_note"] = "sky sun_rotation set from pt.c azimuth; alignment with the sun lamp needs a visual check"

# -- verification inside Blender -------------------------------------------------------------
areas = sc.floor_areas()
expected = plan["program"]["upward_slab_area_m2_numpy"]
if abs(areas["enclosed_total_m2"] - expected) > 0.05:
    findings.append({"check": "enclosed-area-blender-vs-generator", "severity": "error", "object": "Enclosed floors",
                     "detail": f"Blender {areas['enclosed_total_m2']} m2 vs generator {expected} m2"})
units = sc.unit_report()
if not units["metric"]:
    findings.append({"check": "metric-scale", "severity": "error", "object": "scene", "detail": str(units)})
bounds = sc.world_bounds(sc.mesh_objects(visible_only=False))
pb = plan["scene"]["bounds_m"]
drift = max(abs(bounds[0][i] - pb[0][i]) for i in range(3)) + max(abs(bounds[1][i] - pb[1][i]) for i in range(3))
if drift > 0.01:
    findings.append({"check": "bounds-drift", "severity": "error", "object": "scene",
                     "detail": f"bounds differ from scene.bin by {drift:.4f} m (rescaled or offset)"})

# -- save without overwriting a different master ---------------------------------------------
target.parent.mkdir(parents=True, exist_ok=True)
tmp = target.with_name(target.stem + ".building.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True)
stamp = target.with_name(target.name + ".plan-sha256")
same_plan = stamp.is_file() and stamp.read_text().strip() == p.get("plan_sha256")
if target.exists() and not same_plan:
    findings.append({"check": "master-exists", "severity": "error", "object": target.name,
                     "detail": "an earlier master exists; versioned masters are never overwritten. New build kept as " + tmp.name})
else:  # first build, or an interrupted rebuild of the identical plan
    os.replace(tmp, target)
    stamp.write_text(str(p.get("plan_sha256")) + "\n")
stagekit.finish(p, {"master": str(target), "objects": len(scn.objects), "materials": len(mats), "triangles": built_tris,
                    "floor_areas": areas, "units": units, "blender": bpy.app.version_string}, findings)
