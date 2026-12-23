# Unchanged copy of docs/master-plan/l66/plants_l66.py at 4e6c364 (branch l66/arch-signature-master, L66-ARCH). Edit it there, not here.
"""L66: planting for the Blender masters. Trees are grown (branches reach for points inside the drawn crown), leaves are real
geometry, ground cover is instanced with Geometry Nodes so the .blend stays small and editable. Species, positions, heights
and crown radii come from the L61 landscape file; the shapes are illustrative."""
from __future__ import annotations

import math

import bpy
import numpy as np

# leaf colour, leaf length m, leaves per metre of crown radius squared, clumps, trunk share of the height, trunk radius per metre height
SPECIES = {
    "coast-live-oak": dict(leaf="#4d5a30", size=.075, dens=2600, clumps=260, bole=.22, stem=.030, droop=.10, stems=2),
    "olive": dict(leaf="#7c8768", size=.06, dens=7500, clumps=170, bole=.28, stem=.026, droop=.05, stems=2),
    "toyon": dict(leaf="#445528", size=.080, dens=6500, clumps=110, bole=.24, stem=.018, droop=.05, stems=3),
    "western-redbud": dict(leaf="#7f8a42", size=.085, dens=5200, clumps=100, bole=.24, stem=.016, droop=.08, stems=3),
    "fig": dict(leaf="#55682f", size=.15, dens=850, clumps=70, bole=.24, stem=.022, droop=.12, stems=2),
    "citrus": dict(leaf="#3d5a24", size=.09, dens=2500, clumps=80, bole=.25, stem=.018, droop=.05, stems=1),
    "fruit": dict(leaf="#5b7333", size=.085, dens=1900, clumps=80, bole=.28, stem=.018, droop=.08, stems=1),
}
AS = {"stone-fruit": "fruit", "apple": "fruit", "pomegranate": "fruit"}


def hexrgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def leaf_material(name, colour, translucency=.35):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    rgb = hexrgb(colour)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Color"].default_value = (*rgb, 1)
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "tone"
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = .62, 1.5
    nt.links.new(att.outputs["Fac"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], hsv.inputs["Value"])
    nt.links.new(hsv.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    b.inputs["Specular IOR Level"].default_value = .3
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(hsv.outputs["Color"], tr.inputs["Color"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = translucency
    out = nt.nodes["Material Output"]
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    m.diffuse_color = (*rgb, 1)
    return m


def quads_mesh(name, V, F, mats, midx, tone=None, uv=None):
    me = bpy.data.meshes.new(name)
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.asarray(midx, np.int32))
    if tone is not None:
        a = me.attributes.new("tone", "FLOAT", "FACE")
        a.data.foreach_set("value", np.asarray(tone, np.float32))
    if uv is not None:
        l = me.uv_layers.new(name="UVMap")
        l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    me.update(calc_edges=True)
    return me


def leaves(points, normals, size, rng, aspect=.42):
    """Folded quads (tip, side, stem, side) with random spin: returns V (n*4,3) and F (n,4)."""
    n = len(points)
    d = rng.normal(size=(n, 3)) * .55 + normals
    d[:, 2] -= .15
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, rng.normal(size=(n, 3)))
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    up = np.cross(d, s)
    L = size * rng.uniform(.7, 1.25, (n, 1))
    V = np.stack([points, points + d * L * .5 + s * L * aspect + up * L * .12, points + d * L, points + d * L * .5 - s * L * aspect + up * L * .12], 1)
    return V.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4)


def tubes(paths, sides=7):
    """paths: list of (points Nx3, radii N). One quad tube each; uv in metres (around, along)."""
    VV, FF, UV, base = [], [], [], 0
    for P, R in paths:
        P = np.asarray(P, float)
        k = sides if R[0] > .03 else 4
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        ref = np.array([1., 0, 0]) if abs(T[0][2]) > .7 else np.array([0, 0, 1.])
        A = np.cross(T, ref)
        A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        B = np.cross(T, A)
        th = np.linspace(0, 2 * np.pi, k, endpoint=False)
        ring = P[:, None] + (np.cos(th)[None, :, None] * A[:, None] + np.sin(th)[None, :, None] * B[:, None]) * np.asarray(R)[:, None, None]
        VV.append(ring.reshape(-1, 3))
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i in range(len(P) - 1):
            for j in range(k):
                q = (j + 1) % k
                FF.append([base + i * k + j, base + i * k + q, base + (i + 1) * k + q, base + (i + 1) * k + j])
                r = R[0] * 2 * np.pi / k
                UV += [[j * r / .8, along[i] / .8], [(j + 1) * r / .8, along[i] / .8], [(j + 1) * r / .8, along[i + 1] / .8], [j * r / .8, along[i + 1] / .8]]
        base += len(P) * k
    return np.concatenate(VV), np.array(FF), np.array(UV)


def tree_mesh(species, height, crown_r, seed, bark, dens=1.0, bole_share=None):
    sp = SPECIES[AS.get(species, species)]
    rng = np.random.default_rng(seed)
    bole = height * (bole_share or sp["bole"])
    c = np.array([0, 0, (height + bole) / 2])
    ax = np.array([crown_r, crown_r, (height - bole) / 2])
    lob = rng.normal(size=(9, 3))
    lob /= np.linalg.norm(lob, axis=1, keepdims=True)
    lob[:, 2] = np.abs(lob[:, 2]) * .9 - .15
    la = rng.uniform(.04, .30, 9)

    def crown(d):                                   # lumpy crown surface, so no tree is a ball
        return .78 + (np.clip(d @ lob.T - .45, 0, 1) * la * 2.1).sum(1)

    n = sp["clumps"]
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2], d[:, 2])
    rad = np.clip(crown(d), .5, 1.06) * rng.uniform(.62, 1.0, n) ** .5
    clump = c + d * ax * (rad * .86)[:, None]
    # limbs: every clump grows from the nearest node already on the tree
    stems, nodes, parent, kids = sp["stems"], [np.zeros(3)], [-1], [0]
    for s in range(stems):
        a = 2 * math.pi * s / stems + rng.uniform(0, 1)
        lean = np.array([math.cos(a), math.sin(a), 0]) * crown_r * (.22 if stems > 1 else .03)
        prev = 0
        for t in (.25, .55, .8, 1.0):
            nodes.append(np.array([0, 0, bole * 1.15 * t]) + lean * t ** 1.6 + rng.normal(size=3) * height * .008)
            parent.append(prev)
            prev = len(nodes) - 1
    first = len(nodes)
    order = np.argsort(np.linalg.norm(clump - [0, 0, bole], axis=1))
    tips = []
    for i in order:
        P = np.array(nodes)
        cand = np.linalg.norm(P - clump[i], axis=1) + np.where(P[:, 2] > clump[i][2] + .1, 1.2, 0) + np.where(np.arange(len(P)) < 1 + 0, 9, 0)
        k = int(np.argmin(cand))
        a, b = P[k], clump[i]
        m = max(2, int(np.linalg.norm(b - a) / (.09 * height)) + 1)
        prev = k
        for j in range(1, m + 1):
            t = j / m
            nodes.append(a + (b - a) * t + np.array([0, 0, 1]) * math.sin(t * math.pi) * .10 * np.linalg.norm(b - a) + rng.normal(size=3) * .012 * height * (t < 1))
            parent.append(prev)
            prev = len(nodes) - 1
        tips.append(prev)
    P = np.array(nodes)
    w = np.zeros(len(P))
    for t in tips:
        w[t] = 1
    for i in range(len(P) - 1, 0, -1):
        w[parent[i]] += w[i]
    r0 = height * sp["stem"]
    R = np.maximum(r0 * (w / w[0]) ** .46, .006)
    R[0] *= 1.45
    paths, used = [], set()
    children = [[] for _ in P]
    for i in range(1, len(P)):
        children[parent[i]].append(i)
    children = [[x for x in c if w[x] > 0] for c in children]      # a stem that carries nothing is not grown
    stack = [(0, x) for x in children[0]]
    while stack:
        a, b = stack.pop()
        line, rr = [P[a]], [min(R[a], R[b] * 1.25)]
        cur = b
        while True:
            line.append(P[cur])
            rr.append(R[cur])
            ch = sorted(children[cur], key=lambda x: -w[x])
            if not ch:
                break
            stack += [(cur, x) for x in ch[1:]]
            cur = ch[0]
        paths.append((np.array(line), np.array(rr)))
    Vt, Ft, Ut = tubes(paths)
    # leaves fill each clump, denser on the outside, and hang a little
    total = int(sp["dens"] * crown_r ** 2 * dens)
    per = max(8, total // n)
    size = crown_r * .27
    base = np.repeat(clump, per, 0)
    off = rng.normal(size=(n * per, 3))
    off /= np.linalg.norm(off, axis=1, keepdims=True)
    q = base + off * (size * rng.uniform(.15, 1, (n * per, 1)) ** .45) * [1.15, 1.15, .72]
    q[:, 2] -= sp["droop"] * np.linalg.norm(q[:, :2] - base[:, :2], axis=1)
    Vl, Fl = leaves(q, off, sp["size"] / math.sqrt(dens), rng, .30 if species == "olive" else .42)
    tone = rng.random(len(Fl)) * .6 + .4 * np.clip((q[:, 2] - bole) / (height - bole), 0, 1)
    V = np.concatenate([Vt, Vl])
    F = np.concatenate([Ft, Fl + len(Vt)])
    uv = np.concatenate([Ut.reshape(-1, 2), np.tile([[0, 0], [0, 1], [1, 1], [1, 0]], (len(Fl), 1))])
    lm = leaf_material(f"leaf {AS.get(species, species)}", sp["leaf"])
    me = quads_mesh(f"tree {species} {height:.1f}x{crown_r:.1f} #{seed}", V, F, [bark, lm], np.r_[np.zeros(len(Ft)), np.ones(len(Fl))], np.r_[np.zeros(len(Ft)), tone], uv)
    me.polygons.foreach_set("use_smooth", np.r_[np.ones(len(Ft)), np.zeros(len(Fl))].astype(bool))
    return me


def mound(name, r, h, colour, seed, leaf=.05, n=900, flower=None, spikes=0, aspect=.35):
    """A shrub or perennial: a dome of leaves, with flower heads or upright spikes above it."""
    rng = np.random.default_rng(seed)
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = np.abs(d[:, 2])
    p = d * [r, r, h * .85] * rng.uniform(.35, 1, (n, 1)) ** .4 * (1 + .12 * np.sin(d[:, :1] * 7 + seed) * np.cos(d[:, 1:2] * 6))
    V, F = leaves(p, d + [0, 0, .5], leaf, rng, aspect)
    mats, idx, tone = [leaf_material("leaf " + name, colour)], np.zeros(len(F)), rng.random(n) * .6 + .4 * p[:, 2] / h
    if flower:
        k = spikes or 60
        a = rng.normal(size=(k, 3))
        a[:, 2] = np.abs(a[:, 2]) + .6
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        tip = a * [r, r, h * 1.12]
        if spikes:                                   # flower spikes: stacked small petals along a stem
            m = 9
            q = np.repeat(tip, m, 0) * (.72 + .36 * np.tile(np.arange(m) / m, k))[:, None] + rng.normal(size=(k * m, 3)) * .008
        else:
            m = 8
            q = np.repeat(tip, m, 0) + rng.normal(size=(k * m, 3)) * [.03, .03, .006]
        V2, F2 = leaves(q, np.tile([0, 0, 1.], (k * m, 1)), .028, rng, .5)
        V, F = np.concatenate([V, V2]), np.concatenate([F, F2 + len(V)])
        mats.append(leaf_material("flower " + name, flower, .25))
        idx, tone = np.r_[idx, np.ones(len(F2))], np.r_[tone, rng.random(len(F2)) * .5 + .4]
    return quads_mesh("plant " + name, V, F, mats, idx, tone)


def tuft(name, h, spread, colour, seed, blades=60, width=.006, bend=.5):
    """Grass: blades of three quads, bending outward."""
    rng = np.random.default_rng(seed)
    V, F = [], []
    for i in range(blades):
        a, b = rng.uniform(0, 2 * math.pi), rng.uniform(.25, 1) * bend
        o = rng.normal(size=2) * spread * .35
        hh = h * rng.uniform(.55, 1.1)
        dx, dy = math.cos(a), math.sin(a)
        for j, t in enumerate((0, .4, .75, 1)):
            w = width * (1 - t * .85)
            x, y, z = o[0] + dx * b * hh * t * t, o[1] + dy * b * hh * t * t, hh * t * (1 - .18 * b * t)
            V += [(x - dy * w, y + dx * w, z), (x + dy * w, y - dx * w, z)]
        k = i * 8
        F += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(3)]
    tone = np.repeat(rng.random(blades), 3) * .7 + np.tile([0, .15, .3], blades)
    return quads_mesh("grass " + name, V, F, [leaf_material("blade " + name, colour, .3)], np.zeros(len(F)), tone)


def sock(node, name):
    return next(i for i in node.inputs if i.name == name and i.enabled)


def scatter(name, points, scales, sources, coll, seed=0, normals_up=True):
    """Instance `sources` (objects in a hidden collection) on points with Geometry Nodes. Editable, tiny on disk."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in points], [], [])
    a = me.attributes.new("size", "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(scales, np.float32))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    sc = bpy.data.collections.new("src " + name)
    for s in sources:
        sc.objects.link(s)
    ng = bpy.data.node_groups.new("scatter " + name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = sc
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    ip = N.new("GeometryNodeInstanceOnPoints")
    ip.inputs["Pick Instance"].default_value = True
    ri = N.new("FunctionNodeRandomValue")
    ri.data_type = "INT"
    sock(ri, "Min").default_value, sock(ri, "Max").default_value = 0, max(0, len(sources) - 1)
    ri.inputs["Seed"].default_value = seed
    rr = N.new("FunctionNodeRandomValue")
    rr.data_type = "FLOAT_VECTOR"
    sock(rr, "Min").default_value, sock(rr, "Max").default_value = (-.08, -.08, 0), (.08, .08, 6.283)
    rr.inputs["Seed"].default_value = seed + 1
    na = N.new("GeometryNodeInputNamedAttribute")
    na.data_type = "FLOAT"
    na.inputs["Name"].default_value = "size"
    L.new(gi.outputs[0], ip.inputs["Points"])
    L.new(ci.outputs[0], ip.inputs["Instance"])
    L.new([o for o in ri.outputs if o.enabled][0], ip.inputs["Instance Index"])
    L.new([o for o in rr.outputs if o.enabled][0], ip.inputs["Rotation"])
    L.new(na.outputs[0], ip.inputs["Scale"])
    L.new(ip.outputs[0], go.inputs[0])
    ob.modifiers.new("scatter", "NODES").node_group = ng
    return ob
