"""Conceptual architectural documentation derived from the model (runs inside Blender).

Plans and sections are exact plane slices of the evaluated geometry, drawn as SVG at a
stated scale with overall dimensions. Schedules are measured from geometry. Anything the
model does not define (rooms, door types, structure) is listed as missing data, never
invented. Nothing here is an engineering calculation or construction certification.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from html import escape

import bpy
from mathutils import Vector

from . import scene as sc

DISCLAIMER = ("Conceptual documentation generated from a synthetic study model. Not surveyed, not engineered, "
              "not for construction or permitting. Asset-local axes; not georeferenced.")

STYLE = {
    sc.ARCHITECTURE: ("#1d1d1b", 1.6),
    sc.INTERIORS: ("#8a7f72", 0.6),
    sc.LANDSCAPE: ("#6f8f5a", 0.5),
    "other": ("#9a9a9a", 0.5),
}


def _category(obj):
    for name in (sc.ARCHITECTURE, sc.INTERIORS, sc.LANDSCAPE):
        coll = bpy.data.collections.get(name)
        if coll and obj.name in coll.all_objects:
            return name
    return "other"


def slice_segments(objects, origin, normal):
    """Intersect every evaluated triangle with a plane; return [(category, p, q)] in world space."""
    origin, normal = Vector(origin), Vector(normal).normalized()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    out = []
    for obj in objects:
        lo, hi = sc.world_bounds([obj])
        corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        sides = {math.copysign(1, (c - origin).dot(normal)) for c in corners}
        if len(sides) < 2:
            continue
        cat = _category(obj)
        bm = sc.evaluated_bmesh(obj, depsgraph)
        for face in bm.faces:
            verts = [v.co for v in face.verts]
            d = [(v - origin).dot(normal) for v in verts]
            pts = []
            for i in range(len(verts)):
                j = (i + 1) % len(verts)
                if (d[i] > 0) != (d[j] > 0):
                    t = d[i] / (d[i] - d[j])
                    pts.append(verts[i].lerp(verts[j], t))
            if len(pts) >= 2:
                out.append((cat, pts[0].copy(), pts[1].copy()))
        bm.free()
    return out


def _svg(segments2d, bounds2d, title, subtitle, scale=100, extra=None, axis_labels=("x", "y")):
    """segments2d: [(category, (x0,y0), (x1,y1))] in metres. Drawn at 1:scale on mm paper."""
    (x0, y0), (x1, y1) = bounds2d
    mm = 1000.0 / scale  # paper mm per metre
    pad = 28
    w = (x1 - x0) * mm + 2 * pad
    h = (y1 - y0) * mm + 2 * pad + 24

    def X(x):
        return pad + (x - x0) * mm

    def Y(y):
        return pad + (y1 - y) * mm

    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}mm" height="{h:.1f}mm" viewBox="0 0 {w:.2f} {h:.2f}">',
             '<rect width="100%" height="100%" fill="#fbfaf7"/>']
    for gx in range(math.floor(x0), math.ceil(x1) + 1):
        if gx % 5 == 0:
            lines.append(f'<line x1="{X(gx):.2f}" y1="{Y(y0):.2f}" x2="{X(gx):.2f}" y2="{Y(y1):.2f}" stroke="#e6e1d8" stroke-width="0.2"/>')
    for gy in range(math.floor(y0), math.ceil(y1) + 1):
        if gy % 5 == 0:
            lines.append(f'<line x1="{X(x0):.2f}" y1="{Y(gy):.2f}" x2="{X(x1):.2f}" y2="{Y(gy):.2f}" stroke="#e6e1d8" stroke-width="0.2"/>')
    by_cat = defaultdict(list)
    for cat, p, q in segments2d:
        by_cat[cat].append(f"M{X(p[0]):.2f} {Y(p[1]):.2f}L{X(q[0]):.2f} {Y(q[1]):.2f}")
    for cat in ("other", sc.LANDSCAPE, sc.INTERIORS, sc.ARCHITECTURE):
        if by_cat.get(cat):
            color, width = STYLE[cat]
            lines.append(f'<path d="{" ".join(by_cat[cat])}" stroke="{color}" stroke-width="{width * 0.25:.2f}" fill="none" stroke-linecap="round"/>')
    # overall dimension strings
    dy = Y(y0) + 8
    lines.append(f'<line x1="{X(x0):.2f}" y1="{dy:.2f}" x2="{X(x1):.2f}" y2="{dy:.2f}" stroke="#333" stroke-width="0.25"/>')
    lines.append(f'<text x="{(X(x0) + X(x1)) / 2:.2f}" y="{dy - 1.5:.2f}" font-size="3" text-anchor="middle" font-family="sans-serif">{x1 - x0:.2f} m ({axis_labels[0]})</text>')
    dx = X(x0) - 8
    lines.append(f'<line x1="{dx:.2f}" y1="{Y(y0):.2f}" x2="{dx:.2f}" y2="{Y(y1):.2f}" stroke="#333" stroke-width="0.25"/>')
    lines.append(f'<text x="{dx - 1.5:.2f}" y="{(Y(y0) + Y(y1)) / 2:.2f}" font-size="3" text-anchor="middle" font-family="sans-serif" transform="rotate(-90 {dx - 1.5:.2f} {(Y(y0) + Y(y1)) / 2:.2f})">{y1 - y0:.2f} m ({axis_labels[1]})</text>')
    # scale bar: 10 m
    sb = 10 * mm
    lines.append(f'<rect x="{pad:.2f}" y="{h - 14:.2f}" width="{sb:.2f}" height="1.5" fill="#333"/>')
    lines.append(f'<text x="{pad:.2f}" y="{h - 16:.2f}" font-size="2.6" font-family="sans-serif">0</text>')
    lines.append(f'<text x="{pad + sb:.2f}" y="{h - 16:.2f}" font-size="2.6" font-family="sans-serif" text-anchor="end">10 m · 1:{scale}</text>')
    lines.append(f'<text x="{pad + sb + 6:.2f}" y="{h - 11:.2f}" font-size="3.4" font-family="sans-serif" font-weight="bold">{escape(title)}</text>')
    lines.append(f'<text x="{pad + sb + 6:.2f}" y="{h - 6.5:.2f}" font-size="2.4" font-family="sans-serif">{escape(subtitle)}</text>')
    lines.append(f'<text x="{pad:.2f}" y="{h - 2.5:.2f}" font-size="2.1" font-family="sans-serif" fill="#7a2e1f">{escape(DISCLAIMER)}</text>')
    lines.extend(extra or [])
    lines.append("</svg>")
    return "\n".join(lines)


def plan(objects, cut_z, title, subtitle, scale=100, margin=2.0):
    segs = slice_segments(objects, (0, 0, cut_z), (0, 0, 1))
    if not segs:
        return None, 0
    xs = [c for _, p, q in segs for c in (p.x, q.x)]
    ys = [c for _, p, q in segs for c in (p.y, q.y)]
    bounds = ((min(xs) - margin, min(ys) - margin), (max(xs) + margin, max(ys) + margin))
    seg2 = [(cat, (p.x, p.y), (q.x, q.y)) for cat, p, q in segs]
    return _svg(seg2, bounds, title, subtitle, scale), len(segs)


def section(objects, axis, at, title, subtitle, scale=100, margin=2.0):
    """axis 'y': plane y=at viewed from -Y (x horizontal); axis 'x': plane x=at viewed from +X."""
    normal = (0, 1, 0) if axis == "y" else (1, 0, 0)
    origin = (0, at, 0) if axis == "y" else (at, 0, 0)
    segs = slice_segments(objects, origin, normal)
    if not segs:
        return None, 0
    h_of = (lambda v: v.x) if axis == "y" else (lambda v: v.y)
    hs = [h_of(v) for _, p, q in segs for v in (p, q)]
    zs = [v.z for _, p, q in segs for v in (p, q)]
    bounds = ((min(hs) - margin, min(zs) - margin), (max(hs) + margin, max(zs) + margin))
    seg2 = [(cat, (h_of(p), p.z), (h_of(q), q.z)) for cat, p, q in segs]
    return _svg(seg2, bounds, title, subtitle, scale, axis_labels=("x" if axis == "y" else "y", "z")), len(segs)


def material_schedule(objects):
    rows = defaultdict(lambda: {"objects": set(), "area_m2": 0.0})
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        bm = sc.evaluated_bmesh(obj, depsgraph)
        mats = obj.data.materials
        for face in bm.faces:
            mat = mats[face.material_index] if face.material_index < len(mats) else None
            key = mat.name if mat else "(no material)"
            rows[key]["objects"].add(obj.name)
            rows[key]["area_m2"] += face.calc_area()
        bm.free()
    return [{"material": k, "objects": len(v["objects"]), "surface_area_m2": round(v["area_m2"], 2)}
            for k, v in sorted(rows.items())]


def _stem(name):
    return re.sub(r"(\.\d{3}|\s+\d+)$", "", name.split("|")[0]).strip()


def openings_inventory(objects):
    """Doors and windows. Prefers explicit bm_component tags; falls back to names, flagged."""
    tagged = [o for o in bpy.data.objects if o.get("bm_component") in ("door", "window")]
    if tagged:
        return {"basis": "explicit bm_component tags", "inferred": False,
                "items": [{"name": o.name, "kind": o["bm_component"], "clear_width_m": o.get("clear_width_m"),
                           "clear_height_m": o.get("clear_height_m"), "sill_m": o.get("sill_m")} for o in tagged]}
    pattern = re.compile(r"(?i)(glazing|window|door|threshold|opening)")
    groups = defaultdict(list)
    for o in objects:
        if pattern.search(o.name) and not re.search(r"(?i)collision|blocking", o.name):
            groups[_stem(o.name)].append(o)
    items = []
    for stem, objs in sorted(groups.items()):
        dims = sorted({tuple(round(d, 2) for d in sorted(o.dimensions, reverse=True)[:2]) for o in objs})
        kind = "door" if re.search(r"(?i)door|threshold|opening", stem) else "window"
        items.append({"name": stem, "kind": kind, "count": len(objs),
                      "bounding_sizes_m": [list(d) for d in dims[:6]]})
    return {"basis": "object names (inferred); clear opening sizes not modelled as data", "inferred": True, "items": items}


def stair_schedule(objects):
    tagged = [o for o in bpy.data.objects if o.get("bm_component") == "stair"]
    if tagged:
        return [{"name": o.name, **{k: o.get(k) for k in ("risers", "riser_m", "tread_m", "width_m", "rise_m", "run_m",
                                                         "blondel_2r_plus_t_m")}, "inferred": False} for o in tagged]
    out = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for o in objects:
        if not re.search(r"(?i)\bstair|\btread", o.name) or re.search(r"(?i)balust|rail|guard", o.name):
            continue
        bm = sc.evaluated_bmesh(o, depsgraph)
        levels = sorted({round(f.calc_center_median().z, 3) for f in bm.faces if f.normal.z > 0.99})
        bm.free()
        if len(levels) >= 3:
            risers = [round(b - a, 3) for a, b in zip(levels, levels[1:])]
            out.append({"name": o.name, "top_surfaces": len(levels), "rise_m": round(levels[-1] - levels[0], 3),
                        "riser_heights_m": sorted(set(risers)), "plan_size_m": [round(o.dimensions.x, 2), round(o.dimensions.y, 2)],
                        "inferred": True})
    return out


def envelope(objects):
    lo, hi = sc.world_bounds(objects)
    return {"length_x_m": round(hi.x - lo.x, 3), "width_y_m": round(hi.y - lo.y, 3), "height_z_m": round(hi.z - lo.z, 3),
            "min": [round(c, 3) for c in lo], "max": [round(c, 3) for c in hi],
            "basis": "bounding box of the architecture collection (includes overhangs, colonnades and terraces)"}


def landscape_inventory():
    water = [o for o in sc.mesh_objects(visible_only=False) if re.search(r"(?i)pool|pond|water|basin|lagoon", o.name)]
    pools = []
    for o in water:
        lo, hi = sc.world_bounds([o])
        pools.append({"name": o.name, "size_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
                      "upward_area_m2": round(sc.upward_area([o]), 2)})
    plants = defaultdict(int)
    for o in sc.objects_in(sc.LANDSCAPE, types=("MESH", "EMPTY")):
        plants[_stem(o.name)] += 1
    return {"water_bodies": pools, "landscape_elements": dict(sorted(plants.items(), key=lambda kv: -kv[1]))}
