"""Deterministic vegetation instancing (runs inside Blender).

Scatters collection instances (not copies) on a ground object inside an outline, with
Poisson-disc spacing and exclusion zones (buildings, pools, paths). Same seed, same result.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from .scene import bvh_for


def _inside(pt, poly):
    x, y = pt
    inside = False
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0:
            inside = not inside
    return inside


def poisson_disc(outline, spacing, seed=1, exclusions=(), attempts=30, limit=5000):
    rng = random.Random(seed)
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    cell = spacing / math.sqrt(2)
    grid = {}
    points = []

    def ok(p):
        if not _inside(p, outline) or any(_inside(p, ex) for ex in exclusions):
            return False
        gx, gy = int(p[0] // cell), int(p[1] // cell)
        for i in range(gx - 2, gx + 3):
            for j in range(gy - 2, gy + 3):
                q = grid.get((i, j))
                if q and (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 < spacing ** 2:
                    return False
        return True

    active = []
    for _ in range(200):
        p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
        if ok(p):
            points.append(p)
            active.append(p)
            grid[(int(p[0] // cell), int(p[1] // cell))] = p
            break
    while active and len(points) < limit:
        base = active[rng.randrange(len(active))]
        for _ in range(attempts):
            r = rng.uniform(spacing, 2 * spacing)
            a = rng.uniform(0, 2 * math.pi)
            p = (base[0] + r * math.cos(a), base[1] + r * math.sin(a))
            if ok(p):
                points.append(p)
                active.append(p)
                grid[(int(p[0] // cell), int(p[1] // cell))] = p
                break
        else:
            active.remove(base)
    return points


def scatter(name, source_collection, ground_objects, outline, spacing, seed=1, exclusions=(),
            scale_range=(0.8, 1.2), target_collection=None, limit=5000):
    """Place instances of `source_collection` on the ground surface. Returns instance count."""
    src = bpy.data.collections[source_collection] if isinstance(source_collection, str) else source_collection
    tree = bvh_for(ground_objects)
    if tree is None:
        raise ValueError("scatter needs ground geometry")
    target = target_collection or bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if target not in bpy.context.scene.collection.children_recursive:
        bpy.context.scene.collection.children.link(target)
    rng = random.Random(seed * 7919)
    count = 0
    for x, y in poisson_disc(outline, spacing, seed, exclusions, limit=limit):
        hit, normal, _, _ = tree.ray_cast(Vector((x, y, 1e4)), Vector((0, 0, -1)))
        if hit is None:
            continue
        inst = bpy.data.objects.new(f"{name} {count:04d}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = src
        inst.location = hit
        inst.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi))
        inst.scale = (rng.uniform(*scale_range),) * 3
        target.objects.link(inst)
        count += 1
    target["bm_scatter"] = {"seed": seed, "spacing_m": spacing, "source": src.name, "count": count}
    return count
