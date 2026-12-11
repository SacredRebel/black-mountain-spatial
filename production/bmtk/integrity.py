"""Geometry quality checks (runs inside Blender). Each check returns plain finding dicts:
{"check", "severity": "error"|"warning"|"info", "object", "detail"}.
"""
from __future__ import annotations

import math
import re

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import scene as sc


def _finding(check, severity, obj, detail, **extra):
    return {"check": check, "severity": severity, "object": obj, "detail": detail, **extra}


def mesh_integrity(objects, area_eps=1e-8, length_eps=1e-6) -> tuple[list, dict]:
    """Degenerate triangles/faces, zero-length edges, loose vertices, non-finite coordinates,
    inconsistent winding and inverted closed shells, on the evaluated (exported) geometry."""
    findings, stats = [], {"objects": 0, "faces": 0, "triangles": 0}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        bm = sc.evaluated_bmesh(obj, depsgraph)
        stats["objects"] += 1
        stats["faces"] += len(bm.faces)
        stats["triangles"] += sum(len(f.verts) - 2 for f in bm.faces)
        bad_coords = sum(1 for v in bm.verts if not all(math.isfinite(c) for c in v.co))
        degenerate = sum(1 for f in bm.faces if f.calc_area() < area_eps)
        short = sum(1 for e in bm.edges if e.calc_length() < length_eps)
        loose = sum(1 for v in bm.verts if not v.link_edges)
        boundary = sum(1 for e in bm.edges if e.is_boundary)
        nonmanifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        flipped = sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous)
        if bad_coords:
            findings.append(_finding("non-finite-coordinates", "error", obj.name, f"{bad_coords} vertices"))
        if degenerate:
            findings.append(_finding("degenerate-faces", "error", obj.name, f"{degenerate} faces below {area_eps} m²"))
        if short:
            findings.append(_finding("zero-length-edges", "warning", obj.name, f"{short} edges below {length_eps} m"))
        if loose:
            findings.append(_finding("loose-vertices", "warning", obj.name, f"{loose} vertices without edges"))
        if nonmanifold:
            findings.append(_finding("non-manifold-edges", "warning", obj.name, f"{nonmanifold} edges with >2 faces"))
        if flipped:
            findings.append(_finding("inconsistent-normals", "error", obj.name,
                                     f"{flipped} manifold edges join faces with opposite winding"))
        if bm.faces and boundary == 0 and nonmanifold == 0 and not flipped:
            volume = bm.calc_volume(signed=True)
            if volume < -1e-9:
                findings.append(_finding("inverted-normals", "error", obj.name,
                                         f"closed shell has negative signed volume {volume:.4f} m³"))
        bm.free()
    return findings, stats


def _scene_bvh(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    verts, polys, owner = [], [], []
    for obj in objects:
        bm = sc.evaluated_bmesh(obj, depsgraph)
        offset = len(verts)
        verts.extend(v.co.copy() for v in bm.verts)
        for f in bm.faces:
            polys.append(tuple(v.index + offset for v in f.verts))
            owner.append(obj.name)
        bm.free()
    return (BVHTree.FromPolygons(verts, polys) if polys else None), owner


def floating_objects(candidates, supports, tolerance=0.05, allow=()) -> list:
    """Objects whose underside has nothing within `tolerance` below it.

    Rays start just above each object's lowest point and skip the object's own faces, so
    a slab resting exactly on the ground, or a wall standing on a slab, counts as supported.
    `allow` lists regex patterns for intentionally suspended elements (luminaires,
    canopies, tree crowns), which are reported as info instead.
    """
    tree, owner = _scene_bvh(supports)
    if tree is None:
        return []
    allowed = [re.compile(p) for p in allow]
    out = []
    down = Vector((0, 0, -1))
    for obj in candidates:
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        zmin = min(c.z for c in corners)
        xs = [c.x for c in corners]
        ys = [c.y for c in corners]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        dx, dy = (max(xs) - min(xs)) * .4, (max(ys) - min(ys)) * .4
        probes = [(cx, cy), (cx - dx, cy - dy), (cx + dx, cy - dy), (cx - dx, cy + dy), (cx + dx, cy + dy)]
        gaps = []
        for x, y in probes:
            origin = Vector((x, y, zmin + 0.01))
            gap = math.inf
            for _ in range(64):
                hit, _, index, _ = tree.ray_cast(origin, down)
                if hit is None:
                    break
                if owner[index] != obj.name:
                    gap = max(0.0, zmin - hit.z)
                    break
                origin = hit + down * 1e-4
            gaps.append(gap)
        gap = min(gaps)
        if gap > tolerance:
            suspended = any(p.search(obj.name) for p in allowed)
            out.append(_finding("floating-object", "info" if suspended else "warning", obj.name,
                                "intentionally suspended (allow-list)" if suspended else
                                f"lowest point z={zmin:.3f} m; nearest support below "
                                + ("none" if math.isinf(gap) else f"{gap:.3f} m"), gap_m=None if math.isinf(gap) else round(gap, 4)))
    return out


def intersections(objects, ignore_pairs=(), max_report=50) -> tuple[list, int]:
    """Pairs of distinct objects whose triangles cross (BVH overlap). Touching coplanar
    faces can register; findings are warnings for human review, not automatic errors."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    trees = []
    for obj in objects:
        bm = sc.evaluated_bmesh(obj, depsgraph)
        if bm.faces:
            trees.append((obj.name, BVHTree.FromBMesh(bm), sc.world_bounds([obj])))
        bm.free()
    ignore = [(re.compile(a), re.compile(b)) for a, b in ignore_pairs]
    pairs = []
    for i in range(len(trees)):
        name_a, tree_a, (lo_a, hi_a) = trees[i]
        for j in range(i + 1, len(trees)):
            name_b, tree_b, (lo_b, hi_b) = trees[j]
            if any(lo_a[k] > hi_b[k] or lo_b[k] > hi_a[k] for k in range(3)):
                continue
            if any((a.search(name_a) and b.search(name_b)) or (a.search(name_b) and b.search(name_a)) for a, b in ignore):
                continue
            hits = tree_a.overlap(tree_b)
            if hits:
                pairs.append((name_a, name_b, len(hits)))
    pairs.sort(key=lambda p: -p[2])
    findings = [_finding("intersecting-components", "warning", f"{a} × {b}", f"{n} crossing triangle pairs")
                for a, b, n in pairs[:max_report]]
    return findings, len(pairs)


def camera_checks(cameras, geometry, near_margin=0.05, blocked_distance=0.6) -> list:
    """Camera inside solid geometry, near-plane clipping, and immediately blocked views."""
    tree, owner = _scene_bvh(geometry)
    out = []
    if tree is None:
        return out
    directions = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    for cam in cameras:
        origin = cam.matrix_world.translation.copy()
        inside = 0
        for d in directions:
            hit, normal, index, dist = tree.ray_cast(origin, d)
            if hit is not None and normal.dot(d) > 0:
                inside += 1
        if inside >= 5:
            out.append(_finding("camera-inside-geometry", "error", cam.name, f"{inside}/6 rays exit through back faces"))
        nearest = tree.find_nearest(origin)
        if nearest[0] is not None and nearest[3] < cam.data.clip_start + near_margin:
            out.append(_finding("camera-near-clip", "warning", cam.name,
                                f"geometry {nearest[3]:.3f} m away (clip_start {cam.data.clip_start} m): {owner[nearest[2]]}"))
        forward = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        hit, normal, index, dist = tree.ray_cast(origin, forward)
        if hit is not None and dist < blocked_distance:
            out.append(_finding("camera-view-blocked", "error", cam.name,
                                f"{owner[index]} is {dist:.2f} m in front of the lens"))
    return out


def route_obstructions(routes: dict, obstacles, heights=(0.3, 1.0, 1.7), radius=0.0) -> list:
    """Walk each polyline route (Blender Z-up, floor-level points) and report any segment
    blocked at body heights: detects blocked openings and inaccessible routes."""
    tree, owner = _scene_bvh(obstacles)
    out = []
    if tree is None:
        return out
    for name, points in routes.items():
        for i in range(len(points) - 1):
            a, b = Vector(points[i]), Vector(points[i + 1])
            seg = b - a
            length = seg.length
            if length < 1e-6:
                continue
            for h in heights:
                origin = a + Vector((0, 0, h))
                hit, normal, index, dist = tree.ray_cast(origin, seg.normalized(), length)
                if hit is not None:
                    out.append(_finding("route-blocked", "error", owner[index],
                                        f"route '{name}' segment {i} at {h} m height blocked {dist:.2f} m from "
                                        f"({a.x:.2f}, {a.y:.2f}, {a.z:.2f})", route=name, segment=i, height=h))
                    break
    return out


def materials_audit(objects) -> tuple[list, dict]:
    """Empty material slots, objects with no material, image textures with missing files,
    packed vs. external images and other external file dependencies."""
    findings = []
    used = {}
    for obj in objects:
        slots = obj.material_slots
        if not slots:
            findings.append(_finding("missing-material", "error", obj.name, "no material slots"))
        for i, slot in enumerate(slots):
            if slot.material is None:
                findings.append(_finding("missing-material", "error", obj.name, f"slot {i} is empty"))
            else:
                used.setdefault(slot.material.name, set()).add(obj.name)
    images = []
    for image in bpy.data.images:
        if image.source not in {"FILE", "SEQUENCE", "TILED"}:
            continue
        path = bpy.path.abspath(image.filepath)
        packed = image.packed_file is not None
        import os
        exists = packed or os.path.isfile(path)
        images.append({"image": image.name, "path": image.filepath, "packed": packed, "exists": exists})
        if not exists:
            findings.append(_finding("missing-texture", "error", image.name, f"file not found: {image.filepath}"))
    deps = []
    for path in bpy.utils.blend_paths(absolute=True, packed=False, local=False):
        import os
        ok = os.path.exists(path)
        deps.append({"path": path, "exists": ok})
        if not ok:
            findings.append(_finding("broken-external-dependency", "error", path, "referenced file missing"))
    procedural = []
    for name in used:
        mat = bpy.data.materials[name]
        nodes = mat.node_tree.nodes if mat.node_tree else []
        kinds = sorted({n.bl_idname for n in nodes if n.bl_idname.startswith("ShaderNodeTex")})
        procedural.append({"material": name, "objects": len(used[name]), "texture_nodes": kinds,
                           "principled": any(n.bl_idname == "ShaderNodeBsdfPrincipled" for n in nodes)})
    return findings, {"materials": sorted(procedural, key=lambda m: m["material"]), "images": images,
                      "external_dependencies": deps}
