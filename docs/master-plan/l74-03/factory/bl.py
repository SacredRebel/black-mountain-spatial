"""Blender side: materials, scene, GLB export, day and night rigs, cameras. Building frame -> Blender Z-up, lifted so grade = 0."""
import json, math, os, struct
from pathlib import Path
import numpy as np
import bpy

TEX = Path(os.environ.get("L74_TEX", "/home/user/recovery/work/tex")); LIFT = .30
LIB = json.loads((TEX / "library.json").read_text())["materials"]
# name: base colour (sRGB 0-255), roughness, metal, extra
PLAIN = {"roof_metal": ((132, 134, 130), .62, .45), "roof_metal_dark": ((62, 62, 60), .45, .8), "bronze": ((92, 70, 48), .38, .9), "copper": ((150, 98, 70), .4, .9), "painted_steel": ((66, 68, 66), .5, .3), "steel_dark": ((38, 39, 40), .35, .6), "ceramic": ((236, 231, 220), .22, 0.),
         "glass": ((214, 228, 224), .04, 0., "glass"), "polycarbonate": ((232, 238, 234), .3, 0., "poly"), "water": ((52, 96, 98), .06, 0., "water"), "mirror": ((225, 228, 226), .03, 1.), "lamp": ((255, 226, 178), .5, 0., "lamp"), "leaf": ((86, 104, 62), .6, 0.), "bark": ((88, 72, 56), .9, 0.), "leather": ((112, 72, 46), .55, 0.), "timber_light_plain": ((196, 158, 112), .6, 0.)}
TINT = {"rammed_earth": (181, 137, 98), "limestone": (205, 188, 158), "fieldstone": (176, 160, 136), "plaster": (228, 218, 199), "earth_plaster": (196, 163, 125), "timber": (150, 107, 66), "timber_light": (196, 158, 112), "cedar": (148, 97, 60), "oak_floor": (178, 138, 94), "travertine": (212, 195, 166), "terracotta_tile": (178, 118, 84), "roof_terracotta": (168, 98, 68), "roof_slate": (92, 96, 99), "roof_sod": (104, 108, 62), "gravel": (188, 170, 142), "concrete": (168, 163, 154), "linen": (222, 208, 184), "wool": (142, 132, 108)}
lin = lambda c: tuple(round((x / 255) ** 2.2, 4) for x in c)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = "METRIC"; s.render.engine = "CYCLES"; return s

def material(name, size="1k", textured=True):
    key = f"{name}"; m = bpy.data.materials.get(key)
    if m: return m
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); L = nt.links.new
    if name in LIB:
        c = TINT[name]; m.diffuse_color = (*lin(c), 1); b.inputs["Base Color"].default_value = (*lin(c), 1); b.inputs["Roughness"].default_value = .8 if name not in ("oak_floor", "travertine") else .45
        if textured:
            uv = nt.nodes.new("ShaderNodeUVMap"); mp = nt.nodes.new("ShaderNodeMapping"); s = 1 / LIB[name]["metres_per_tile"]; mp.inputs["Scale"].default_value = (s, s, 1); L(uv.outputs[0], mp.inputs[0]); ext = "jpg" if size in ("4k", "8k") else "webp"
            def tex(kind, srgb=False):
                n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(TEX / name / f"{name}_{kind}_{size}.{ext}"), check_existing=True); n.image.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; L(mp.outputs[0], n.inputs[0]); return n
            L(tex("basecolor", True).outputs[0], b.inputs["Base Color"]); o = tex("orm"); sp = nt.nodes.new("ShaderNodeSeparateColor"); L(o.outputs[0], sp.inputs[0]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"])
            nm = nt.nodes.new("ShaderNodeNormalMap"); L(tex("normal").outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    else:
        c, r, mt, *x = PLAIN.get(name, ((200, 190, 170), .7, 0.)); m.diffuse_color = (*lin(c), 1); b.inputs["Base Color"].default_value = (*lin(c), 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = mt
        if x and x[0] == "lamp": b.inputs["Emission Color"].default_value = (1, .72, .40, 1); b.inputs["Emission Strength"].default_value = 4.
        if x and x[0] in ("glass", "poly", "water"): b.inputs["Alpha"].default_value = {"glass": .22, "poly": .62, "water": .86}[x[0]]; m.surface_render_method = "BLENDED"
    m.use_backface_culling = name not in ("leaf", "glass", "polycarbonate", "mirror"); return m

def mesh(name, mats, size="1k", textured=True, coll=None, smooth=True, lift=LIFT, parent=None):
    """{material: [(P, N, UV)]} -> one Blender object with welded vertices, custom normals and a UV map in metres."""
    F = [(P, N, U, i) for i, (m, L) in enumerate(mats.items()) for P, N, U in L]
    if not F: return None
    P = np.vstack([f[0] for f in F]); N = np.vstack([f[1] for f in F]); U = np.vstack([f[2] for f in F]); cnt = np.array([len(f[0]) for f in F]); P = P + [0, 0, lift]
    _, ix, inv = np.unique(np.round(P, 4), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); V = P[ix]; me = bpy.data.meshes.new(name); start = np.r_[0, np.cumsum(cnt)[:-1]]
    ok = np.array([len(set(inv[s:s + c])) == c for s, c in zip(start, cnt)])      # drop degenerate polygons
    if not ok.all(): keep = np.repeat(ok, cnt); inv, N, U = inv[keep], N[keep], U[keep]; cnt = cnt[ok]; F = [f for f, o in zip(F, ok) if o]; start = np.r_[0, np.cumsum(cnt)[:-1]]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(inv)); me.loops.foreach_set("vertex_index", inv.astype(np.int32)); me.polygons.add(len(cnt)); me.polygons.foreach_set("loop_start", start.astype(np.int32)); me.polygons.foreach_set("material_index", np.array([f[3] for f in F], np.int32))
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", U.astype(np.float32).ravel())
    for m in mats: me.materials.append(material(m, size, textured))
    me.update(calc_edges=True); n = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); me.normals_split_custom_set(n.astype(np.float32)); o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); o.parent = parent; return o

def coll(name): c = bpy.data.collections.get(name) or bpy.data.collections.new(name); (name in bpy.context.scene.collection.children) or bpy.context.scene.collection.children.link(c); return c

NODES = {"walls_ext": "Architecture", "walls_int": "Architecture", "base": "Architecture", "floors": "Architecture", "ceilings": "Architecture", "roof": "Architecture", "structure": "Architecture", "stairs": "Architecture", "joinery": "Architecture", "glass": "Architecture", "detail": "Architecture", "site": "Site", "planting": "Site", "furniture": "Interior", "interior": "Architecture", "lighting": "Lighting"}
def scene_from(g, out, size, textured=True, doors="closed", prefix=""):
    objs = []
    for node, M in g.groups.items(): o = mesh(prefix + node, M, size, textured, coll(NODES.get(node, "Architecture"))); o and objs.append(o)
    for d in out["doors"]:
        for i, lf in enumerate(d["leaves"]):
            o = mesh(f"door_{d['id']}_leaf{i + 1}", lf["geo"].groups["leaf"], size, textured, coll("Doors"), lift=0.)
            if not o: continue
            x, y, z = lf["pivot"]; o.location = (x, y, z + LIFT); o.rotation_euler = (0, 0, lf["yaw"]); o["closed_yaw"] = lf["yaw"]; o["open_deg"] = lf["open_deg"]
            if lf["slide"]: o["slide"] = lf["slide"]
            o["door"] = d["id"]; objs.append(o)
            if doors == "open": pose(o, 1.)
    return objs
def pose(o, f):
    if "slide" in o: o.location = [a + b * f for a, b in zip(o.location, o["slide"])]
    else: o.rotation_euler = (0, 0, o["closed_yaw"] + math.radians(o["open_deg"]) * f)

def export(objs, path, uv=True):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_image_format="AUTO", export_texcoords=uv, export_normals=True, export_tangents=False, export_materials="EXPORT", export_cameras=False, export_lights=False, export_extras=True, export_animations=False, export_skins=False, export_morph=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False)

def read_glb(p):
    b = Path(p).read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); o = 20 + n; return j, b[o + 8:o + 8 + struct.unpack_from("<I", b, o)[0]] if o < len(b) else b""
def write_glb(p, j, bin_):
    s = json.dumps(j, separators=(",", ":")).encode(); s += b" " * (-len(s) % 4); bin_ += b"\0" * (-len(bin_) % 4); t = 12 + 8 + len(s) + (8 + len(bin_) if bin_ else 0)
    Path(p).write_bytes(struct.pack("<4sII", b"glTF", 2, t) + struct.pack("<I4s", len(s), b"JSON") + s + (struct.pack("<I4s", len(bin_), b"BIN\0") + bin_ if bin_ else b""))

# ------------------------------------------------------------------ rigs
def ground(r=160, m="gravel"):
    g = {}; s = r; P = np.array([(-s, -s, -LIFT - .004), (s, -s, -LIFT - .004), (s, s, -LIFT - .004), (-s, s, -LIFT - .004)], float); o = mesh("render_ground", {"roof_sod": [(P, np.tile([0, 0, 1.], (4, 1)), P[:, :2] * .8)]}, "2k", True, coll("RenderContext")); mt = o.data.materials[0]
    o.data.materials[0] = mt.copy(); nt = o.data.materials[0].node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); l = b.inputs["Base Color"].links[0]; src = l.from_socket; h = nt.nodes.new("ShaderNodeMix"); h.data_type = "RGBA"; h.blend_type = "MULTIPLY"; h.inputs[0].default_value = 1.; nt.links.new(src, h.inputs[6]); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = .12; nz.inputs["Detail"].default_value = 6; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs[0]); cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[0].color = (.75, .9, .7, 1); cr.color_ramp.elements[1].position = .65; cr.color_ramp.elements[1].color = (2.2, 1.55, 1.05, 1); nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], h.inputs[7]); nt.links.new(h.outputs[2], b.inputs["Base Color"]); return o

def world(day=True):
    s = bpy.context.scene; w = bpy.data.worlds.new("day" if day else "night"); w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    if day:
        sk = nt.nodes.new("ShaderNodeTexSky"); types = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(t for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", types[0]) if t in types); sk.sun_disc = False; sk.sun_elevation = math.radians(34); sk.sun_rotation = math.radians(130); nt.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .16
    else: bg.inputs[0].default_value = (.018, .034, .085, 1); bg.inputs[1].default_value = .55
    s.world = w; return w

def rig(out, front, day=True):
    c = coll("DayRig" if day else "NightRig")
    if day:
        l = bpy.data.lights.new("sun_day", "SUN"); l.energy = 2.6; l.angle = .009; l.color = (1, .93, .82); o = bpy.data.objects.new("sun_day", l); a = math.atan2(front[1], front[0]) + .75; o.rotation_euler = (math.radians(54), 0, a + math.pi / 2); c.objects.link(o)
    else:
        l = bpy.data.lights.new("moon", "SUN"); l.energy = .10; l.color = (.62, .74, 1); o = bpy.data.objects.new("moon", l); o.rotation_euler = (math.radians(38), 0, math.radians(200)); c.objects.link(o)
    for i, q in enumerate(out["lights"]):
        l = bpy.data.lights.new(f"lamp_{'d' if day else 'n'}{i}", "POINT"); l.energy = q["lm"] / 683 * 4 * math.pi * (1.6 if q["kind"] != "sconce" else 1.2) * (.8 if day else 1.); l.color = (1, .76, .50); l.shadow_soft_size = .07; o = bpy.data.objects.new(l.name, l); o.location = np.array(q["position"]) + [0, 0, LIFT - .06]; c.objects.link(o)
    return c

def camera(name, eye, tgt, lens=28):
    from mathutils import Vector
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_start = .05; c.clip_end = 900; o = bpy.data.objects.new(name, c); coll("Cameras").objects.link(o); o.location = eye; o.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); return o

def render(cam, path, w=960, h=540, spp=48, exposure=0.):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = spp; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .04; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 7; s.cycles.transparent_max_bounces = 12; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles.sample_clamp_indirect = 6
    s.render.threads_mode = "FIXED"; s.render.threads = int(os.environ.get("L74_THREADS", "4")); s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = exposure; s.render.resolution_x, s.render.resolution_y = w, h; s.render.image_settings.file_format = "WEBP" if str(path).endswith("webp") else "PNG"; s.render.image_settings.quality = 88; s.camera = cam; s.render.filepath = str(path); bpy.ops.render.render(write_still=True)

def cams(q, g, out):
    """Exterior three-quarter view from the main entrance side, a rear view, and an eye-level view of the principal room."""
    from shapely.geometry import Point
    lo, hi = g.bounds([n for n in g.groups if n in ("walls_ext", "roof", "structure", "base", "floors", "detail")]); c = (lo + hi) / 2; n = np.array(out["entry"]["normal"]); r = np.array([-n[1], n[0]]); W = abs((hi - lo)[:2] @ np.abs(r)); D = abs((hi - lo)[:2] @ np.abs(n)); H = hi[2]
    d = max(W * .62 + D * .35, H * 1.7, 5) + D / 2; C = {}
    for nm, sg, sd, up in (("day", 1, .72, .30), ("rear", -1, -.72, .55)): e = c[:2] + n * d * sg + r * d * sd; C[nm] = camera("cam_" + nm, (*e, LIFT + 1.7 + max(H, 3) * up + d * .05), (*c[:2], LIFT + H * .36), 30)
    R = [r_ for r_ in q["rooms"] if r_["enclosed"] and r_["solid"] and r_["kind"] == "room"] or [r_ for r_ in q["rooms"] if r_["solid"]]
    want = lambda r_: (3 if __import__("re").search("living|great|hall|lounge|kitchen|dining|studio|sanct|lodge|class|reading", r_["use"].lower()) else 1) * min(r_["area"], 90) ** .5; r_ = max(R, key=want); P = out["RP"][r_["id"]]; inn = P.buffer(-.55); inn = inn if not inn.is_empty else P; best = None
    if inn.geom_type != "Polygon": inn = max(inn.geoms, key=lambda p: p.area)
    obs = [f["poly"] for f in out["furniture"] if f["room"] == r_["id"] and f.get("h", 0) > .3]; cc = np.array([P.centroid.x, P.centroid.y])
    for x, y in inn.exterior.segmentize(.5).coords:
        s = math.dist((x, y), cc) - 3 * any(o.distance(Point(x, y)) < .35 for o in obs) - 2 * any(math.dist((x, y), d_["position"][:2]) < .7 for d_ in out["doors"])
        if best is None or s > best[0]: best = (s, x, y)
    e = np.array(best[1:]); t = cc + (cc - e) * .35; C["interior"] = camera("cam_interior", (*e, r_["z"] + LIFT + 1.55), (*t, r_["z"] + LIFT + 1.12), 19); out["interior_room"] = r_["id"]; return C
