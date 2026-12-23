"""L66: mesh, material and furniture kit for the estate masters (runs inside Blender / bpy).

Parts are plain meshes with real-world UVs: a 0.6 m stone course measures 0.6 m on every object. All sizes in metres, Z up."""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import textures_l66 as TX
from plants_l66 import hexrgb

TEX = None            # folder with the texture sets, set by the builder
Z = Vector((0, 0, 1))
METAL = {"bronze", "seam"}


# ---------------------------------------------------------------- materials
def material(name):
    """A named material of the L66 palette. Textured sets come from textures_l66; the rest are plain PBR."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    if name in TX.TILE:
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        for key, sock in (("c", "Base Color"), ("r", "Roughness"), ("n", "Normal")):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(Path(TEX) / f"{name}_{key}.{'png' if key == 'n' else 'jpg'}"), check_existing=True)
            if key != "c":
                t.image.colorspace_settings.name = "Non-Color"
            nt.links.new(uv.outputs[0], t.inputs[0])
            if key == "n":
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nm.uv_map = "UVMap"
                nm.inputs["Strength"].default_value = 1.0
                nt.links.new(t.outputs[0], nm.inputs["Color"])
                nt.links.new(nm.outputs[0], b.inputs[sock])
            else:
                nt.links.new(t.outputs[0], b.inputs[sock])
        if name in METAL:
            b.inputs["Metallic"].default_value = 1.0
        if name in ("linen", "wool", "rug"):
            b.inputs["Sheen Weight"].default_value = .25
        m["tile_m"] = TX.TILE[name]
        return m
    P = {  # base, roughness, metallic, extra
        "ceramic": ("#f1eee7", .12, 0), "steel-dark": ("#2c2926", .42, 1), "brushed-bronze": ("#8a6a45", .28, 1), "leather": ("#7a5233", .5, 0),
        "book-a": ("#7c3f2c", .8, 0), "book-b": ("#39505a", .8, 0), "book-c": ("#c9b48a", .8, 0), "book-d": ("#56603f", .8, 0),
        "terracotta": ("#b0704c", .85, 0), "charcoal": ("#1b1a19", .9, 0), "mirror": ("#f4f4f4", .02, 1), "produce": ("#8fa04a", .5, 0),
        "wool-sage": ("#7f8a6d", .95, 0), "wool-clay": ("#a9694a", .95, 0), "candle": ("#f3ead6", .6, 0), "sedum": ("#7c8452", .9, 0)}
    if name in P:
        c, r, k = P[name]
        b.inputs["Base Color"].default_value = (*hexrgb(c), 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = r, k
        m.diffuse_color = (*hexrgb(c), 1)
    elif name == "glass":
        b.inputs["Base Color"].default_value = (.96, .985, .975, 1)
        b.inputs["Roughness"].default_value = 0
        b.inputs["Transmission Weight"].default_value = 1
        b.inputs["IOR"].default_value = 1.45
        # daylight passes through instead of turning into noisy caustics
        lp, tr, mx = (nt.nodes.new(x) for x in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        tr.inputs[0].default_value = (.93, .96, .95, 1)
        mt = nt.nodes.new("ShaderNodeMath")
        mt.operation = "MAXIMUM"
        nt.links.new(lp.outputs["Is Shadow Ray"], mt.inputs[0])
        nt.links.new(lp.outputs["Is Diffuse Ray"], mt.inputs[1])
        nt.links.new(mt.outputs[0], mx.inputs[0])
        nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    elif name == "water":
        b.inputs["Base Color"].default_value = (.62, .86, .84, 1)
        b.inputs["Roughness"].default_value = .02
        b.inputs["Transmission Weight"].default_value = 1
        b.inputs["IOR"].default_value = 1.333
        n, bp, tc = (nt.nodes.new(x) for x in ("ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeTexCoord"))
        n.inputs["Scale"].default_value = 3.2
        n.inputs["Detail"].default_value = 3
        bp.inputs["Strength"].default_value = .10
        bp.inputs["Distance"].default_value = .05
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], b.inputs["Normal"])
        lp, tr, mx = (nt.nodes.new(x) for x in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        tr.inputs[0].default_value = (.70, .90, .88, 1)
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    elif name.startswith("glow"):
        c, s = {"glow": ("#ffcf94", 9), "glow-soft": ("#ffd9a8", 3.2), "glow-fire": ("#ff8a35", 14)}[name]
        b.inputs["Base Color"].default_value = (*hexrgb(c), 1)
        b.inputs["Emission Color"].default_value = (*hexrgb(c), 1)
        b.inputs["Emission Strength"].default_value = s
    else:
        raise KeyError(name)
    return m


# ---------------------------------------------------------------- mesh parts
class Part:
    def __init__(self):
        self.v, self.f, self.m, self.g, self.s = [], [], [], [], []

    def face(self, pts, mat, grain=None, smooth=False):
        k = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(k, k + len(pts))))
        self.m.append(mat), self.g.append(grain), self.s.append(smooth)

    def box(self, lo, hi, mat, grain=None, skip=()):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        F = {"-x": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
             "-y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], "+y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
             "-z": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], "+z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
        for k, q in F.items():
            if k not in skip:
                self.face(q, mat[k] if isinstance(mat, dict) and k in mat else mat[""] if isinstance(mat, dict) else mat, grain)
        return self

    def prism(self, loops, frame, d0, d1, mats, grain=None):
        """Extrude a 2D outline with holes. loops[0] is the outline; frame maps (a, b, depth) -> xyz. mats = (cap d0, cap d1, side)."""
        import mathutils
        L3 = [[Vector((a, b, 0)) for a, b in l] for l in loops]
        flat = [p for l in loops for p in l]
        o, u, w = frame(0, 0, 0), frame(1, 0, 0), frame(0, 1, 0)
        n = (Vector(u) - Vector(o)).cross(Vector(w) - Vector(o))
        toward = n.dot(Vector(frame(0, 0, d1)) - Vector(frame(0, 0, d0))) > 0
        for a, b, c in tessellate_polygon(L3):
            A, B, C = flat[a], flat[b], flat[c]
            if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0:
                B, C = C, B
            hi, lo = [frame(*p, d1) for p in (A, B, C)], [frame(*p, d0) for p in (A, C, B)]
            if not toward:
                hi, lo = hi[::-1], lo[::-1]
            self.face(hi, mats[1], grain)
            self.face(lo, mats[0], grain)
        for i, l in enumerate(loops):
            area = sum(l[j - 1][0] * l[j][1] - l[j][0] * l[j - 1][1] for j in range(len(l)))
            ccw = (area > 0) == (i == 0)
            for j in range(len(l)):
                p, q = l[j - 1], l[j]
                quad = [frame(*p, d0), frame(*q, d0), frame(*q, d1), frame(*p, d1)]
                self.face(quad if ccw == toward else quad[::-1], mats[2], grain)
        return self

    def flat(self, loops, z0, z1, mats, grain=None):
        return self.prism(loops, lambda a, b, d: (a, b, d), z0, z1, mats, grain)

    def cyl(self, c, r, z0, z1, mat, n=24, r1=None, caps=True, axis=None):
        r1 = r if r1 is None else r1
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        M = axis or (lambda x, y, z: (c[0] + x, c[1] + y, z))
        a, b = [M(r * x, r * y, z0) for x, y in ring], [M(r1 * x, r1 * y, z1) for x, y in ring]
        for i in range(n):
            self.face([a[i - 1], a[i], b[i], b[i - 1]], mat, None, True)
        if caps:
            self.face(b, mat), self.face(a[::-1], mat)
        return self

    def tube(self, path, r, mat, n=8, closed=False):
        P = [Vector(p) for p in path]
        k, rings = len(P), []
        for i, p in enumerate(P):
            t = (P[(i + 1) % k] - P[i - 1]) if closed or 0 < i < k - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2])
            t.normalize()
            a = t.cross(Z if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
            b = t.cross(a)
            rings.append([p + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * r for j in range(n)])
        for i in range(k if closed else k - 1):
            A, B = rings[i], rings[(i + 1) % k]
            for j in range(n):
                self.face([A[j - 1], B[j - 1], B[j], A[j]], mat, None, True)
        if not closed:
            self.face(rings[0], mat), self.face(rings[-1][::-1], mat)
        return self

    def blob(self, c, size, mat, e=.35, n=20, m=10, sag=0.0):
        """Superellipsoid: cushions, pillows, basins, boulders."""
        sg = lambda x, p: math.copysign(abs(x) ** p, x)
        g = []
        for i in range(m + 1):
            ph = -math.pi / 2 + math.pi * i / m
            row = []
            for j in range(n):
                th = 2 * math.pi * j / n
                x, y, z = sg(math.cos(ph), e) * sg(math.cos(th), e), sg(math.cos(ph), e) * sg(math.sin(th), e), sg(math.sin(ph), .8)
                z *= 1 - sag * (x * x + y * y) * .5
                row.append((c[0] + x * size[0] / 2, c[1] + y * size[1] / 2, c[2] + z * size[2] / 2))
            g.append(row)
        for i in range(m):
            for j in range(n):
                q = [g[i][j - 1], g[i][j], g[i + 1][j], g[i + 1][j - 1]]
                if i == 0:
                    q = [g[0][j], g[1][j], g[1][j - 1]]
                elif i == m - 1:
                    q = [g[i][j - 1], g[i][j], g[m][j]]
                self.face(q, mat, None, True)
        return self

    def obj(self, name, coll, bevel=0.0, matrix=None, segments=2, props=None):
        def area(f):                                                       # zero-area slivers come from collinear window heads
            a, n = Vector(self.v[f[0]]), Vector()
            for i in range(1, len(f) - 1):
                n += (Vector(self.v[f[i]]) - a).cross(Vector(self.v[f[i + 1]]) - a)
            return n.length / 2
        ok = [i for i, f in enumerate(self.f) if area(f) > 1e-8]
        self.f, self.m, self.s, self.g = ([q[i] for i in ok] for q in (self.f, self.m, self.s, self.g))
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        names = list(dict.fromkeys(self.m))
        for n in names:
            me.materials.append(material(n))
        at = {n: i for i, n in enumerate(names)}
        me.polygons.foreach_set("material_index", [at[n] for n in self.m])
        me.polygons.foreach_set("use_smooth", self.s)
        uv = me.uv_layers.new(name="UVMap")
        me.update()
        data = np.empty(len(me.loops) * 2, np.float32)
        for p, mat, g in zip(me.polygons, self.m, self.g):
            n = p.normal
            t = TX.TILE.get(mat, 1.0)
            ax = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[g]) if g else None
            if ax is None or abs(n.dot(ax)) > .95:
                ax = Vector((1, 0, 0)) if abs(n.z) > .7 else Z.cross(n)
            u = (ax - n * n.dot(ax)).normalized()
            w = n.cross(u)
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                data[li * 2], data[li * 2 + 1] = co.dot(u) / t, co.dot(w) / t
        uv.data.foreach_set("uv", data)
        if bevel or any(self.s):
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bm.to_mesh(me)
            bm.free()
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        if matrix is not None:
            o.matrix_world = matrix
        if bevel:
            b = o.modifiers.new("edge", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit, b.harden_normals = bevel, segments, "ANGLE", math.radians(40), True
        for k, v in (props or {}).items():
            o[k] = v
        return o


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def light(name, loc, power, c, size=.12, kind="POINT", colour="#ffcf9a", rot=None, dims=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = power, hexrgb(colour)
    if kind == "AREA":
        d.shape, d.size, d.size_y = "RECTANGLE", *(dims or (1, 1))
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    if rot:
        o.rotation_euler = rot
    o.visible_camera = False
    c.objects.link(o)
    return o


# ---------------------------------------------------------------- furniture: local frame, centred, front towards -y, floor at 0
def sofa(p, w, d, h, seats=None, fabric="linen", throw=("wool-sage", "wool-clay")):
    n = seats or max(1, round((w - .3) / .8))
    a = .16 if n > 1 else .07
    p.box((-w / 2 + .05, -d / 2 + .06, .10), (w / 2 - .05, d / 2 - .04, .16), "oak", "x")
    for x in (-w / 2 + .09, w / 2 - .09):
        for y in (-d / 2 + .10, d / 2 - .09):
            p.cyl((x, y), .022, 0, .1, "brushed-bronze", 12)
    p.blob((0, .02, .25), (w - .04, d - .08, .2), fabric, .12, 32, 8)
    if n > 1:
        for s in (-1, 1):
            p.blob((s * (w / 2 - a / 2), 0, .39), (a, d - .02, .44), fabric, .22, 24, 10)
    else:
        for s in (-1, 1):
            p.box((s * (w / 2 - .02) - .02, -d / 2 + .06, .10), (s * (w / 2 - .02) + .02, -d / 2 + .11, .58), "oak", "z")
            p.box((s * (w / 2 - .02) - .02, d / 2 - .12, .10), (s * (w / 2 - .02) + .02, d / 2 - .07, .70), "oak", "z")
            p.box((s * (w / 2 - .02) - .03, -d / 2 + .04, .56), (s * (w / 2 - .02) + .03, d / 2 - .05, .59), "oak", "y")
    p.blob((0, d / 2 - .13, .52), (w - 2 * a + .02, .18, .56), fabric, .2, 32, 10)
    sw = (w - 2 * a) / n
    for i in range(n):
        x = -w / 2 + a + sw * (i + .5)
        p.blob((x, -.08, .40), (sw - .008, d - .30, .17), fabric, .22, 24, 10)
        p.blob((x, d / 2 - .27, .62), (sw - .02, .19, .42), fabric, .34, 24, 10)
    if n > 1:
        for s, t in zip((-1, 1), throw):
            p.blob((s * (w / 2 - a - .22), d / 2 - .40, .64), (.42, .16, .40), t, .45, 20, 10)


def bed(p, w, d, h):
    hd = d / 2
    p.box((-w / 2, -hd + .02, .12), (w / 2, hd - .06, .28), "oak", "x")
    p.box((-w / 2 + .12, -hd + .16, 0), (w / 2 - .12, hd - .2, .12), "charcoal")
    p.box((-w / 2 - .30, hd - .06, .10), (w / 2 + .30, hd - .005, 1.12), "oak", "x")
    for i in range(4):
        x = -w / 2 + w / 4 * (i + .5)
        p.blob((x, hd - .10, .78), (w / 4 - .006, .11, .60), "linen", .2, 20, 10)
    p.blob((0, -.03, .40), (w - .04, d - .14, .26), "linen", .12, 32, 8)
    p.blob((0, -.27, .50), (w + .07, d - .66, .17), "linen", .2, 40, 10)
    p.blob((0, -hd + .38, .555), (w + .10, .62, .11), "wool-sage", .18, 40, 8)
    for s in (-1, 1):
        p.blob((s * w / 4, hd - .32, .62), (w / 2 - .06, .42, .20), "linen", .45, 24, 10)
        p.blob((s * w / 4.6, hd - .50, .66), (.46, .20, .38), "wool-clay" if s > 0 else "linen", .45, 20, 10)


def nightstand(p, w, d, h):
    p.box((-w / 2, -d / 2, .14), (w / 2, d / 2, h), "oak", "x")
    p.box((-w / 2 + .01, -d / 2 - .012, .16), (w / 2 - .01, -d / 2, .335), "oak", "x")
    p.box((-w / 2 + .01, -d / 2 - .012, .345), (w / 2 - .01, -d / 2, h - .02), "oak", "x")
    for x in (-1, 1):
        for y in (-1, 1):
            p.cyl((x * (w / 2 - .04), y * (d / 2 - .04)), .013, 0, .14, "brushed-bronze", 10)
    p.cyl((0, .04), .07, h, h + .02, "brushed-bronze"), p.cyl((0, .04), .010, h + .02, h + .22, "brushed-bronze", 10)
    p.blob((0, .04, h + .31), (.24, .24, .20), "glow-soft", .9, 24, 12)


def cabinet(p, w, d, h, top=None, kick=.08, door=.6, pulls=True):
    p.box((-w / 2 + .01, -d / 2 + .05, 0), (w / 2 - .01, d / 2, kick), "charcoal")
    p.box((-w / 2, -d / 2 + .02, kick), (w / 2, d / 2, h - (.03 if top else 0)), "oak", "z")
    n = max(1, round(w / door))
    for i in range(n):
        a, b = -w / 2 + w / n * i + .002, -w / 2 + w / n * (i + 1) - .002
        p.box((a, -d / 2, kick + .004), (b, -d / 2 + .021, h - (.05 if top else .004)), "oak", "z")
        if pulls:
            x = b - .045 if i % 2 == 0 else a + .045
            z = min(h * .55, 1.15)
            p.box((x - .006, -d / 2 - .028, z - (.18 if h > 1.4 else .07)), (x + .006, -d / 2 - .016, z + (.18 if h > 1.4 else .07)), "brushed-bronze")
            p.box((x - .004, -d / 2 - .018, z), (x + .004, -d / 2, z + .012), "brushed-bronze")
    if top:
        p.box((-w / 2 - .01, -d / 2 - .02, h - .03), (w / 2 + .01, d / 2, h), top)


def tap(p, x, y, z, reach=.18, h=.30, toward=-1):
    path = [(x, y, z)] + [(x, y + toward * reach / 2 * (1 - math.cos(t)), z + h - reach / 2 + math.sin(t) * reach / 2) for t in np.linspace(0, math.pi, 10)] + [(x, y + toward * reach, z + h - reach / 2 - .04)]
    p.tube(path, .011, "brushed-bronze", 10)


def island(p, w, d, h):
    p.box((-w / 2 + .1, -d / 2 + .32, 0), (w / 2 - .1, d / 2 - .06, .08), "charcoal")
    p.box((-w / 2 + .04, -d / 2 + .28, .08), (w / 2 - .04, d / 2 - .02, h - .06), "oak", "z")
    n = 4
    for i in range(n):
        a = -w / 2 + .04 + (w - .08) / n * i
        p.box((a + .002, d / 2 - .02, .084), (a + (w - .08) / n - .002, d / 2, h - .08), "oak", "z")
    p.box((-w / 2, -d / 2, h - .06), (w / 2, d / 2, h), "stone-solid")
    p.box((-w / 2, -d / 2, 0), (-w / 2 + .06, d / 2, h - .06), "stone-solid"), p.box((w / 2 - .06, -d / 2, 0), (w / 2, d / 2, h - .06), "stone-solid")
    p.cyl((-.55, 0), .19, h, h + .09, "terracotta", 32, .21)
    for i in range(7):
        a = i * 2.4
        p.blob((-.55 + math.cos(a) * .09, math.sin(a) * .09, h + .10), (.085, .085, .085), "produce", .95, 14, 8)


def stool(p):
    p.blob((0, 0, .655), (.40, .38, .08), "leather", .5, 24, 8)
    for x in (-1, 1):
        for y in (-1, 1):
            p.tube([(x * .19, y * .18, 0), (x * .14, y * .13, .63)], .014, "oak", 8)
    p.tube([(-.176, -.165, .22), (.176, -.165, .22)], .009, "brushed-bronze", 8), p.tube([(-.176, .165, .22), (.176, .165, .22)], .009, "brushed-bronze", 8)


def chair(p):
    p.blob((0, -.01, .445), (.47, .46, .07), "linen", .35, 24, 8)
    p.box((-.22, -.21, .38), (.22, .21, .415), "oak", "x")
    for s in (-1, 1):
        p.tube([(s * .20, -.19, 0), (s * .20, -.19, .40)], .016, "oak", 8)
        p.tube([(s * .20, .20, 0), (s * .20, .19, .42), (s * .21, .25, .80)], .015, "oak", 8)
    arc = [(-.21 + .42 * t, .25 + .05 * math.sin(math.pi * t), .74) for t in np.linspace(0, 1, 9)]
    for dz in (0, .035, .07):
        p.tube([(x, y, z + dz) for x, y, z in arc], .019, "oak", 8)


def table(p, w, d, h=.74, top="oak"):
    r = d / 2
    pts = [(math.copysign(w / 2 - r, math.cos(t)) + r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    p.flat([pts], h - .045, h, (top, top, top), "x")
    for s in (-1, 1):
        x = s * (w / 2 - r * 1.1)
        p.cyl((x, 0), .24, 0, h - .045, "stone-solid" if top == "oak" else "oak", 32, .17)


def bowl(p, x, y, z, r=.16, mat="terracotta"):
    prof = [(0, .012), (.5, .0), (.8, .25), (1, .6), (.94, .6), (.72, .28), (0, .06)]
    n = 28
    for (a, b), (c, e) in zip(prof, prof[1:]):
        for i in range(n):
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            q = [(x + r * a * math.cos(t0), y + r * a * math.sin(t0), z + r * b), (x + r * c * math.cos(t0), y + r * c * math.sin(t0), z + r * e),
                 (x + r * c * math.cos(t1), y + r * c * math.sin(t1), z + r * e), (x + r * a * math.cos(t1), y + r * a * math.sin(t1), z + r * b)]
            p.face([v for k, v in enumerate(q) if k == 0 or (Vector(v) - Vector(q[k - 1])).length > 1e-6][:4][::-1], mat, None, True)


def coffee(p, r=.45, h=.34):
    p.cyl((0, 0), r, h - .05, h, "stone-solid", 48), p.cyl((0, 0), r * .55, 0, h - .05, "oak", 40, r * .62)
    bowl(p, .12, .05, h, .13)
    p.box((-.30, -.16, h), (-.04, .03, h + .028), "book-b"), p.box((-.28, -.14, h + .028), (-.05, .02, h + .052), "book-c")


def shelves(p, w, d, h, seed=1, books=True):
    rng = np.random.default_rng(seed)
    n, m = max(1, round(w / .8)), max(2, round(h / .38))
    p.box((-w / 2, d / 2 - .015, 0), (w / 2, d / 2, h), "oak", "x")
    for i in range(n + 1):
        x = -w / 2 + (w - .03) * i / n
        p.box((x, -d / 2, 0), (x + .03, d / 2 - .015, h), "oak", "z")
    for j in range(m + 1):
        z = (h - .03) * j / m
        p.box((-w / 2 + .03, -d / 2 + .005, z), (w / 2 - .03, d / 2 - .015, z + .03), "oak", "x")
        if books and j < m:
            for i in range(n):
                x, end = -w / 2 + w * i / n + .05, -w / 2 + w * (i + 1) / n - .03
                if rng.random() < .22:
                    bowl(p, (x + end) / 2, 0, z + .03, .11, "ceramic" if rng.random() < .5 else "terracotta")
                    continue
                stop = x + (end - x) * rng.uniform(.5, 1)
                while x < stop - .05:
                    t = rng.uniform(.018, .045)
                    p.box((x, -d / 2 + .05, z + .03), (x + t - .001, d / 2 - .06, z + .03 + rng.uniform(.2, .30)), f"book-{'abcd'[rng.integers(4)]}")
                    x += t


def wc(p, w, d, h):
    p.box((-w / 2, d / 2 - .12, 0), (w / 2, d / 2, 1.0), "stone-solid")
    p.blob((0, -.05, .27), (.36, .54, .30), "ceramic", .55, 28, 12), p.blob((0, -.05, .425), (.37, .47, .04), "ceramic", .6, 28, 6)


def lavatory(p, w, d, h):
    p.box((-w / 2 - .1, -d / 2, h - .20), (w / 2 + .1, d / 2, h - .06), "oak", "x")
    p.box((-w / 2 - .1, -d / 2, h - .06), (w / 2 + .1, d / 2, h - .03), "stone-solid")
    bowl(p, 0, -.02, h - .03, .20, "ceramic")
    tap(p, 0, d / 2 - .06, h - .03, .16, .30)
    ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    p.prism([[(.36 * a, 1.55 + .36 * b) for a, b in ring]], lambda a, b, q: (a, d / 2 - .03 + q, b), 0, .012, ("mirror", "mirror", "brushed-bronze"))
    p.tube([(.365 * a, d / 2 - .03, 1.55 + .365 * b) for a, b in ring], .009, "brushed-bronze", 8, True)


def shower(p, w, d, h):
    p.box((-w / 2, -d / 2, 0), (w / 2, d / 2, .012), "travertine")
    p.box((-w / 2, -d / 2, .012), (w / 2, -d / 2 + .010, 2.1), "glass")
    p.box((-w / 2, -d / 2 - .004, 2.1), (w / 2, -d / 2 + .014, 2.12), "brushed-bronze")
    p.cyl((0, .05), .15, 2.24, 2.255, "brushed-bronze", 32), p.tube([(0, d / 2, 2.28), (0, .05, 2.28), (0, .05, 2.25)], .011, "brushed-bronze", 8)


def tub(p, w, d):
    prof = [(.80, 0), (.90, .06), (1, .56), (.985, .575), (.94, .56), (.84, .16), (0, .14)]
    n = 48
    for (a, z0), (c, z1) in zip(prof, prof[1:]):
        for i in range(n):
            P = lambda r, t, z: (r * w / 2 * math.cos(t), r * d / 2 * math.sin(t), z)
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            q = [P(a, t0, z0), P(a, t1, z0), P(c, t1, z1), P(c, t0, z1)]
            p.face(q if c > 0 else q[:3], "ceramic", None, True)


def lounger(p, w, d, h):
    p.box((-w / 2, -d / 2, .16), (w / 2, d / 2, .22), "oak", "y")
    for y in (-d / 2 + .15, d / 2 - .15):
        p.box((-w / 2 + .03, y - .03, 0), (w / 2 - .03, y + .03, .16), "oak", "x")
    p.blob((0, -.28, .28), (w - .04, d - .62, .13), "linen", .25, 28, 8)
    p.blob((0, d / 2 - .34, .40), (w - .04, .58, .22), "linen", .3, 28, 8)


def bench(p, w, d, h):
    p.box((-w / 2, -d / 2, h - .07), (w / 2, d / 2, h), "oak", "x")
    for s in (-1, 1):
        p.box((s * (w / 2 - .22) - .04, -d / 2 + .03, 0), (s * (w / 2 - .22) + .04, d / 2 - .03, h - .07), "oak", "z")


def pendant(p, z_top, z, r=.22):
    p.tube([(0, 0, z_top), (0, 0, z + r * .8)], .005, "steel-dark", 6)
    p.cyl((0, 0), r, z, z + r * .75, "brushed-bronze", 36, r * .25, False)
    p.blob((0, 0, z + r * .22), (r * 1.1, r * 1.1, r * .8), "glow", 1, 20, 10)


def rings(p, z_top, z, radii):
    """Suspended rings at Fibonacci diameters (L58 language: 1.2, 1.8, 3.0 m)."""
    for k, r in enumerate(radii):
        zz = z + k * .28
        c = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
        i = [(x * (r - .035) / r, y * (r - .035) / r) for x, y in c]
        p.flat([c, i], zz, zz + .06, ("glow-soft", "brushed-bronze", "brushed-bronze"))
        for a in range(3):
            t = 2 * math.pi * a / 3 + k
            p.tube([(r * math.cos(t), r * math.sin(t), zz + .05), (.05 * math.cos(t), .05 * math.sin(t), z_top)], .003, "steel-dark", 5)


def circle_lines(p, c, circles, z, width, mat, lift=.002, n=96):
    """Flat ring inlays: circles = [(cx, cy, r)], drawn as thin strips on the floor."""
    for idx, (cx, cy, r) in enumerate(circles):
        z += .0003 if idx else 0                                          # crossing rings never share a plane
        o = [(c[0] + cx + (r + width / 2) * math.cos(t), c[1] + cy + (r + width / 2) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        i = [(c[0] + cx + (r - width / 2) * math.cos(t), c[1] + cy + (r - width / 2) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        for k in range(n):
            q = (k + 1) % n
            p.face([(*o[k], z + lift), (*o[q], z + lift), (*i[q], z + lift), (*i[k], z + lift)], mat)


def seed_of_life(R):
    """Seven equal circles, radius R/2, in a bounding circle R: the L58 'seed of life' figure."""
    r = R / 2
    return [(0, 0, r)] + [(r * math.cos(math.pi / 3 * k), r * math.sin(math.pi / 3 * k), r) for k in range(6)] + [(0, 0, R)]
