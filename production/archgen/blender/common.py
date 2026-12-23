"""Shared by the Blender stages of the architectural creation pipeline. Lengths in metres.
The engine writes y up with the front toward +z; Blender is z up, so (x, y, z) becomes (x, -z, y)."""
import hashlib, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "vendor")]
import bpy
import numpy as np
from PIL import Image
import plants_l66 as PL
import textures_l66 as TX

# engine material -> texture set; anything else is a plain surface
TEXTURE = {"rammed_earth": "rammed-earth", "limestone": "limestone", "timber": "oak", "plaster": "plaster", "paving": "paving", "travertine": "travertine", "oak": "oak", "limecrete": "limecrete",
           "ceiling_oak": "ceiling-oak", "seam": "bronze", "bronze": "bronze", "linen": "linen", "rug": "rug", "soil": "soil", "corten": "corten", "shingle": "oak-boards", "yarn_madder": "wool", "yarn_weld": "wool", "yarn_indigo": "wool", "yarn_sage": "wool", "yarn_cream": "wool"}
TILE = {**TX.TILE, "rammed-earth": 3.0}
TINT = {"yarn_madder": "#a4492f", "yarn_weld": "#d0a53a", "yarn_indigo": "#38506e", "yarn_sage": "#8b9776", "yarn_cream": "#e6dcc4", "timber": "#8a6240", "shingle": "#94795a", "seam": "#7d5c3c"}
PLAIN = {"ceramic": ("#f1eee7", .12, 0), "copper": ("#b06a42", .3, 1), "terracotta": ("#b0704c", .85, 0), "planted": ("#6d7a42", 1, 0), "oak_leaf": ("#5b6f36", .9, 0), "bark": ("#6d6052", .95, 0)}
METAL = {"bronze", "seam"}
b3 = lambda p: (p[0], -p[2], p[1])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rammed_earth(n):
    """Compacted lifts 9 to 15 cm deep, each its own mix, with a sandy face and a few aggregate fines."""
    rng = np.random.default_rng(67); y = (np.arange(n) + .5) / n * 3.0; cuts = [0.]
    while cuts[-1] < 2.88: cuts.append(cuts[-1] + rng.uniform(.09, .15))
    cuts[-1] = 3.0; wob = TX.noise(n, 1.8, 1, (4, .5)) * .012; yy = (y[:, None] + wob) % 3.0
    k = np.clip(np.searchsorted(cuts, yy.ravel()) - 1, 0, len(cuts) - 2).reshape(n, n); tone = rng.random(len(cuts)); f = (yy - np.array(cuts)[k]) / (np.array(cuts)[k + 1] - np.array(cuts)[k])
    big, fine, grit = TX.noise(n, 1.6, 2), TX.noise(n, .5, 3, lo=30), TX.noise(n, .7, 4, lo=12)
    c = TX.mix(TX.srgb("#b98c63"), TX.srgb("#9a6a45"), tone[k] * .9 + .12 * big + .18 * (1 - f)); c = TX.mix(c, TX.srgb("#d3b48c"), .25 * (tone[k] > .72) + .05 * fine)
    return c * (1 + .035 * fine + .02 * grit)[..., None], .93 * np.ones((n, n)), .0012 * fine + .0015 * grit - .004 * np.exp(-(f * 12) ** 2) + .0016 * big


def textures(out, n=2048):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); make = TX.make
    TX.TILE["rammed-earth"] = 3.0; TX.make = lambda name, k: rammed_earth(k) if name == "rammed-earth" else make(name, k)
    for name in sorted(set(TEXTURE.values()) | {"bark", "grass-ground"}):
        if (out / f"{name}_n.jpg").exists(): continue
        TX.write(name, out, n); f = out / f"{name}_n.png"; Image.open(f).save(out / f"{name}_n.jpg", quality=93, subsampling=0); f.unlink()   # a tenth of the size, so the master stays shareable
    TX.make = make


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def material(name, tex, game=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = principled(m); N, L = nt.nodes, nt.links; rgb = PL.hexrgb
    if name in TEXTURE:
        t = TEXTURE[name]; uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
        def img(k, data):
            q = N.new("ShaderNodeTexImage"); q.image = bpy.data.images.load(str(Path(tex) / f"{t}_{k}.jpg"), check_existing=True); q.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; L.new(uv.outputs[0], q.inputs[0]); return q
        c = img("c", False)
        if name in TINT and not game:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; i = [s for s in mx.inputs if s.enabled]; i[0].default_value = 1; L.new(c.outputs[0], i[1]); base = rgb({"wool": "#bfb098", "oak": "#b58a5c", "oak-boards": "#b58a5c", "bronze": "#4d3b28"}[t]); i[2].default_value = (*[min(1.6, a / max(.02, d)) for a, d in zip(rgb(TINT[name]), base)], 1); L.new(next(s for s in mx.outputs if s.enabled), b.inputs["Base Color"])
        else: L.new(c.outputs[0], b.inputs["Base Color"])
        if not game:
            L.new(img("r", True).outputs[0], b.inputs["Roughness"]); nm = N.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; L.new(img("n", True).outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
        else: b.inputs["Roughness"].default_value = {"seam": .5, "bronze": .45, "travertine": .5}.get(name, .85)
        if name in METAL: b.inputs["Metallic"].default_value = .9 if not game else .5
        if name.startswith("yarn") or name in ("linen", "rug"): b.inputs["Sheen Weight"].default_value = 0 if game else .25
        if name in TINT: m.diffuse_color = (*rgb(TINT[name]), 1)
    elif name in PLAIN:
        c, r, k = PLAIN[name]; b.inputs["Base Color"].default_value = (*rgb(c), 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = k; m.diffuse_color = (*rgb(c), 1)
    elif name in ("glass", "water"):
        w = name == "water"; b.inputs["Base Color"].default_value = (*(rgb("#5f9d9c") if game and w else (.62, .86, .84) if w else (.96, .985, .975)), 1); b.inputs["Roughness"].default_value = .03 if w else .02 if game else 0
        if game: b.inputs["Alpha"].default_value = .85 if w else .22; m.surface_render_method = "BLENDED"
        else:
            b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.333 if w else 1.45
            lp, tr, mx, mt = (N.new(q) for q in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath")); mt.operation = "MAXIMUM"; tr.inputs[0].default_value = (.93, .96, .95, 1)
            L.new(lp.outputs["Is Shadow Ray"], mt.inputs[0]); L.new(lp.outputs["Is Diffuse Ray"], mt.inputs[1]); L.new(mt.outputs[0], mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(n for n in N if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
            if w: n, bp, tc = (N.new(q) for q in ("ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeTexCoord")); n.inputs["Scale"].default_value = 3; bp.inputs["Strength"].default_value = .08; bp.inputs["Distance"].default_value = .04; L.new(tc.outputs["Object"], n.inputs["Vector"]); L.new(n.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    elif name == "paper":
        b.inputs["Base Color"].default_value = (*rgb("#ffe9c4"), 1); b.inputs["Emission Color"].default_value = (*rgb("#ffcf94"), 1); b.inputs["Emission Strength"].default_value = .6 if game else 2.2
    else: raise KeyError(name)
    return m


GRAIN = {"oak", "oak-boards"}   # these pictures run along u, so u follows the longest edge of each face


def mesh_of(name, objs, tex, game=False, only=None):
    """One Blender mesh from one or more engine objects, with UVs in metres divided by each texture's real tile size."""
    V, F, M, S, UV, names = [], [], [], [], [], []
    for o in objs:
        at = len(V); V += [b3(p) for p in o["v"]]
        for i, f in enumerate(o["f"]):
            k = o["mats"][o["m"][i]]
            if only and k != only: continue
            if k not in names: names.append(k)
            F.append([at + j for j in f]); M.append(names.index(k)); S.append(bool(o["smooth"] and o["smooth"][i])); UV.append(o["uv"][i] if o["uv"] else None)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); [me.materials.append(material(k, tex, game)) for k in names]
    me.polygons.foreach_set("material_index", M); me.polygons.foreach_set("use_smooth", S); uv = me.uv_layers.new(name="UVMap"); me.update(); data = np.empty(len(me.loops) * 2, np.float32)
    for p, mi, u in zip(me.polygons, M, UV):
        t = TILE.get(TEXTURE.get(names[mi]), 1.0)
        if u:
            for li, q in zip(p.loop_indices, u): data[li * 2:li * 2 + 2] = q[0] / t, q[1] / t
        else:
            n = np.array(p.normal); a = np.array([1., 0, 0]) if abs(n[2]) > .7 else np.cross([0, 0, 1.], n)
            if TEXTURE.get(names[mi]) in GRAIN: q = [np.array(me.vertices[v].co) for v in p.vertices]; e = [q[(k + 1) % len(q)] - q[k] for k in range(len(q))]; a = max(e, key=lambda v: v.dot(v))
            a = a - n * a.dot(n); a /= np.linalg.norm(a) + 1e-9; w = np.cross(n, a)
            for li in p.loop_indices: co = np.array(me.vertices[me.loops[li].vertex_index].co); data[li * 2:li * 2 + 2] = co.dot(a) / t, co.dot(w) / t
    uv.data.foreach_set("uv", data); return me


def weld(me):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
