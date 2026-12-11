"""Reusable architectural geometry builders (runs inside Blender, metres, Z up).

These build *new* components for future residences; they do not modify existing
generators. Every builder returns the created object and tags it with custom properties
(`bm_component`, dimensions) so documentation and QA can read it back without guessing.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector


def _object(name, bm, material=None, collection=None, props=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if material is not None:
        mesh.materials.append(material)
    (collection or bpy.context.scene.collection).objects.link(obj)
    for key, value in (props or {}).items():
        obj[key] = value
    return obj


def sample_curve(points, samples_per_segment=12, closed=False):
    """Centripetal Catmull-Rom through 2D/3D control points. Returns a dense polyline."""
    from bmprod.paths import catmull_rom
    return catmull_rom([tuple(p) for p in points], samples_per_segment, closed=closed)


def arc_points(center, radius, start_deg, end_deg, segments=24):
    cx, cy = center[:2]
    return [(cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a)))
            for a in (start_deg + (end_deg - start_deg) * i / segments for i in range(segments + 1))]


def curved_wall(name, path2d, height, thickness, base_z=0.0, material=None, collection=None,
                taper_top=0.0):
    """Extrude a wall of given thickness along a 2D centreline (polyline or sampled curve).

    Mitred offsets keep the thickness constant on curves. `taper_top` narrows the top
    for battered stone walls. Closed, outward-facing shell suitable for export and QA.
    """
    pts = [Vector((p[0], p[1])) for p in path2d]
    if len(pts) < 2:
        raise ValueError("curved_wall needs at least two points")

    def offsets(half):
        out = []
        for i, p in enumerate(pts):
            prev_dir = (p - pts[i - 1]).normalized() if i > 0 else None
            next_dir = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else None
            d = (prev_dir + next_dir).normalized() if prev_dir and next_dir else (prev_dir or next_dir)
            normal = Vector((-d.y, d.x))
            miter = half
            if prev_dir and next_dir:
                cos_half = max(normal.dot(Vector((-prev_dir.y, prev_dir.x))), 0.25)
                miter = half / cos_half
            out.append(p + normal * miter)
        return out

    half = thickness / 2
    bm = bmesh.new()
    rings = []
    for side, z, h in ((1, base_z, half), (-1, base_z, half), (-1, base_z + height, half - taper_top), (1, base_z + height, half - taper_top)):
        rings.append([bm.verts.new((q.x, q.y, z)) for q in offsets(side * h)])
    n = len(pts)
    for i in range(n - 1):
        for a, b in ((0, 3), (3, 2), (2, 1), (1, 0)):
            bm.faces.new((rings[a][i], rings[a][i + 1], rings[b][i + 1], rings[b][i]))
    bm.faces.new([rings[k][0] for k in (0, 1, 2, 3)])
    bm.faces.new([rings[k][-1] for k in (3, 2, 1, 0)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    length = sum((pts[i + 1] - pts[i]).length for i in range(n - 1))
    return _object(name, bm, material, collection, {
        "bm_component": "wall", "length_m": round(length, 3), "height_m": height, "thickness_m": thickness})


def spline_roof(name, outline2d, eave_z, ridge_rise, thickness=0.25, overhang=0.6, material=None,
                collection=None, rings=8):
    """A shell roof lofted from an outline (closed 2D curve) towards its centroid.

    The rise follows a sine profile, giving a soft vaulted or dome-like canopy over curved
    plans. `overhang` pushes the eave outward along the outline's radial direction.
    """
    pts = [Vector((p[0], p[1])) for p in outline2d]
    centre = sum(pts, Vector((0, 0))) / len(pts)
    pts = [centre + (p - centre) * (1 + overhang / max((p - centre).length, 1e-6)) for p in pts]
    bm = bmesh.new()
    top, bottom = [], []
    for r in range(rings + 1):
        t = r / rings
        scale = 1 - t * 0.999
        z = eave_z + ridge_rise * math.sin(t * math.pi / 2)
        top.append([bm.verts.new((*(centre + (p - centre) * scale), z + thickness)) for p in pts])
        bottom.append([bm.verts.new((*(centre + (p - centre) * scale), z)) for p in pts])
    n = len(pts)
    for r in range(rings):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((top[r][i], top[r][j], top[r + 1][j], top[r + 1][i]))
            bm.faces.new((bottom[r][j], bottom[r][i], bottom[r + 1][i], bottom[r + 1][j]))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[0][i], bottom[0][j], top[0][j], top[0][i]))
    bm.faces.new(top[-1])
    bm.faces.new(list(reversed(bottom[-1])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, material, collection, {
        "bm_component": "roof", "eave_z_m": eave_z, "rise_m": ridge_rise, "thickness_m": thickness})


def _box(bm, lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [bm.verts.new(c) for c in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])


def opening_assembly(name, kind, width, height, sill=0.0, frame=0.07, depth=0.16, mullions=0,
                     frame_material=None, glass_material=None, collection=None, location=(0, 0, 0),
                     rotation_z=0.0, leaf_open_deg=0.0):
    """Window or door: frame (jambs, head, sill), optional mullions and a glass or leaf panel.

    Built in local space with the opening in the XZ plane (Y is wall normal), placed at
    `location` (centre of opening at floor level) and rotated about Z. Creates two objects
    (frame, infill) parented to an empty so the assembly moves as one, and records
    clear width/height for the door and window schedule.
    """
    if kind not in ("window", "door"):
        raise ValueError("kind must be 'window' or 'door'")
    bm = bmesh.new()
    w2, d2 = width / 2, depth / 2
    z0, z1 = sill, sill + height
    _box(bm, (-w2 - frame, -d2, z0 - (frame if kind == "window" else 0)), (-w2, d2, z1 + frame))
    _box(bm, (w2, -d2, z0 - (frame if kind == "window" else 0)), (w2 + frame, d2, z1 + frame))
    _box(bm, (-w2, -d2, z1), (w2, d2, z1 + frame))
    if kind == "window":
        _box(bm, (-w2, -d2 - 0.03, z0 - frame), (w2, d2 + 0.03, z0))
    for m in range(mullions):
        x = -w2 + width * (m + 1) / (mullions + 1)
        _box(bm, (x - frame / 3, -d2 / 2, z0), (x + frame / 3, d2 / 2, z1))
    frame_obj = _object(f"{name} | frame", bm, frame_material, collection)
    bm = bmesh.new()
    panel = 0.012 if kind == "window" else 0.045
    _box(bm, (-w2, -panel / 2, z0), (w2, panel / 2, z1))
    infill = _object(f"{name} | {'glazing' if kind == 'window' else 'leaf'}", bm, glass_material, collection)
    if kind == "door" and leaf_open_deg:
        # swing the leaf about its hinge (left jamb) so the opening is passable
        infill.data.transform(__import__("mathutils").Matrix.Translation((w2, 0, 0)))
        infill.location = (-w2, 0, 0)
        infill.rotation_euler = (0, 0, math.radians(leaf_open_deg))
    root = bpy.data.objects.new(name, None)
    (collection or bpy.context.scene.collection).objects.link(root)
    root.location = location
    root.rotation_euler = (0, 0, rotation_z)
    for child in (frame_obj, infill):
        child.parent = root
    props = {"bm_component": kind, "clear_width_m": width, "clear_height_m": height, "sill_m": sill,
             "mullions": mullions, "leaf_open_deg": leaf_open_deg}
    for key, value in props.items():
        root[key] = value
    return root


def stair(name, rise_total, run_total, width, treads=None, material=None, collection=None, location=(0, 0, 0),
          rotation_z=0.0):
    """Straight solid stair: one sawtooth profile extruded across the width, so the result is
    a single closed manifold. Records riser/tread dimensions for the staircase schedule."""
    risers = treads or max(2, round(rise_total / 0.175))
    riser = rise_total / risers
    tread = run_total / risers
    profile = [(0.0, 0.0)]
    for i in range(risers):
        profile += [(i * tread, (i + 1) * riser), ((i + 1) * tread, (i + 1) * riser)]
    profile.append((run_total, 0.0))
    bm = bmesh.new()
    left = [bm.verts.new((-width / 2, y, z)) for y, z in profile]
    right = [bm.verts.new((width / 2, y, z)) for y, z in profile]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[j], left[i], right[i], right[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _object(name, bm, material, collection, {
        "bm_component": "stair", "risers": risers, "riser_m": round(riser, 4), "tread_m": round(tread, 4),
        "width_m": width, "rise_m": rise_total, "run_m": run_total,
        "blondel_2r_plus_t_m": round(2 * riser + tread, 4)})
    obj.location = location
    obj.rotation_euler = (0, 0, rotation_z)
    return obj


def floor_slab(name, outline2d, z, thickness=0.3, material=None, collection=None, enclosed=True):
    """A slab from any closed outline. `enclosed=True` links it to 'Enclosed floors' so the
    area tool counts it; terraces and courts must pass enclosed=False."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, z - thickness)) for x, y in outline2d]
    top = [bm.verts.new((x, y, z)) for x, y in outline2d]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))
    n = len(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _object(name, bm, material, collection, {"bm_component": "slab", "level_z_m": z, "enclosed": enclosed})
    if enclosed:
        from .scene import collection as coll, ENCLOSED_FLOORS
        coll(ENCLOSED_FLOORS).objects.link(obj)
    return obj


def polygon_area(outline2d) -> float:
    s = 0.0
    for i, (x0, y0) in enumerate(outline2d):
        x1, y1 = outline2d[(i + 1) % len(outline2d)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2
