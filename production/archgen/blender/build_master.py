"""Assemble the editable master from the engine's model.json: one named object per wall, door, window and piece of furniture,
live bevels, real trees, scattered planting, lamps, the ranch's own terrain, cameras and the film path.
  python build_master.py model.json site.json TEXTURE_DIR OUT.blend"""
import math, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from PIL import Image
REPO = HERE.parents[2]


def terrain(site, model):
    """The ranch's 10 m lidar terrain round the candidate spot. The ground inside the pad is levelled and eased back over 22 m: an assumption, not a grading design."""
    T = json.load(open(REPO / "twin/data/twin.json"))["terrain"]; a = np.asarray(Image.open(REPO / "twin/data" / T["file10"]).convert("RGB")).astype(float); z = T["zmin"] + (a[..., 0] * 256 + a[..., 1]) / 65535 * (T["zmax"] - T["zmin"])
    def h(x, y):
        fi = np.clip((T["ytop"] - y) / T["step"], 0, z.shape[0] - 1.001); fj = np.clip((x - T["x0"]) / T["step"], 0, z.shape[1] - 1.001); i, j = fi.astype(int), fj.astype(int); u, v = fi - i, fj - j
        return z[i, j] * (1 - u) * (1 - v) + z[i, j + 1] * (1 - u) * v + z[i + 1, j] * u * (1 - v) + z[i + 1, j + 1] * u * v
    x0, y0, z0 = site["x"], site["y"], float(h(np.array([site["x"]]), np.array([site["y"]]))[0]); s = model["interaction"]["site"]; pad = max(s["x1"] - s["x0"], s["z1"] - s["z0"]) / 2 + 3
    def ground(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); k = np.clip((np.hypot(x, y) - pad) / 22, 0, 1); k = k * k * (3 - 2 * k); return (h(x0 + x, y0 + y) - z0) * k - .02
    r = np.unique(np.r_[0.01, np.linspace(1, pad + 30, 60), (pad + 30) * 1.05 ** np.arange(1, 74)]); n = 200; t = np.linspace(0, 2 * math.pi, n, endpoint=False); X, Y = np.outer(r, np.cos(t)), np.outer(r, np.sin(t)); V = np.dstack([X, Y, ground(X, Y)]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(r) - 1), np.arange(n), indexing="ij"); F = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Ranch terrain (10 m lidar, pad levelled)"); me.from_pydata(V.tolist(), [], F.tolist()); me.shade_smooth(); return me, ground, pad


def ground_material(tex):
    m = bpy.data.materials.new("Dry grassland"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = principled(m); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = .1; g = N.new("ShaderNodeNewGeometry")
    def noise(sc, de=6): n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = de; L.new(g.outputs["Position"], n.inputs["Vector"]); return n.outputs[0]
    def ramp(f, st):
        r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for q, (p, c) in zip(e, st): q.position = p; q.color = (*PL.hexrgb(c), 1)
        L.new(f, r.inputs[0]); return r.outputs[0]
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; i = [q for q in mx.inputs if q.enabled]; L.new(ramp(noise(.03), [(.45, "#000000"), (.58, "#ffffff")]), i[0]); L.new(ramp(noise(.6, 9), [(.3, "#8f8250"), (.5, "#a89a60"), (.72, "#7d8049")]), i[1]); L.new(ramp(noise(1.8), [(.35, "#4b5530"), (.65, "#6f7746")]), i[2]); L.new(next(q for q in mx.outputs if q.enabled), b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5; bp.inputs["Distance"].default_value = .12; L.new(noise(5, 9), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); return m


def main(model, site, tex, out):
    d, si = json.load(open(model)), json.load(open(site)); textures(tex); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = "METRIC"; b = d["brief"]
    root = coll(b["name"]); s["status"] = d["status"]; s["archgen_brief"] = json.dumps(b); s["archgen_engine"] = d["engine"]
    for o in d["objects"]:
        if o["kind"] == "foliage-game": continue
        pot = o["props"].get("piece") == "pot"   # the live model's leaf lumps give way to a real plant
        if pot: keep = [i for i, m in enumerate(o["m"]) if o["mats"][m] != "oak_leaf"]; o = {**o, **{k: [o[k][i] for i in keep] if o[k] else o[k] for k in ("f", "m", "uv", "smooth")}}
        me = mesh_of(o["name"], [o], tex)
        if o["bevel"] or o["smooth"]: weld(me)
        ob = bpy.data.objects.new(o["name"], me); coll(o["coll"], root).objects.link(ob); ob["kind"] = o["kind"]
        for k, v in o["props"].items(): ob[k] = v
        if pot: c = np.array([me.vertices[v].co for p in me.polygons for v in p.vertices]); leaf = bpy.data.objects.new(o["name"] + " · plant", bpy.data.meshes.get("plant indoor") or PL.mound("indoor", .34, .85, "#4f6236", 31, .13, 420, aspect=.3)); leaf.location = (*c[:, :2].mean(0), c[:, 2].max() - .04); coll(o["coll"], root).objects.link(leaf)
        if o["bevel"]: q = ob.modifiers.new("Soft edge", "BEVEL"); q.width = o["bevel"]; q.segments = 2; q.limit_method = "ANGLE"; q.angle_limit = math.radians(38); q.harden_normals = True
    land = coll("Landscape", root); g, ground, pad = terrain(si, d); me = g; me.materials.append(ground_material(tex)); context = coll("Site context"); context.objects.link(bpy.data.objects.new(me.name, me)); bark = bpy.data.materials.new("bark"); bark.use_nodes = True; principled(bark).inputs["Base Color"].default_value = (*PL.hexrgb("#6d6052"), 1); principled(bark).inputs["Roughness"].default_value = .95
    for i, t in enumerate(d["trees"]): o = bpy.data.objects.new(f"Tree {i + 1} · {t['species']}", PL.tree_mesh(t["species"], t["h"], t["r"], 670 + i, bark)); land.objects.link(o); o.location = (t["x"], -t["z"], -.03)
    kinds = {}; [kinds.setdefault((q["plant"], q["color"]), []).append(q) for q in d["shrubs"]]; FL = {"coreopsis": "#e0b02a", "marigold": "#e08a24", "weld": "#d3c65c", "lavender": "#8c80b8", "yarrow": "#efe9d6", "buckwheat": "#d8b8a0"}
    for i, ((n, c), q) in enumerate(kinds.items()): leaf = c if n not in FL else "#66793f"; src = [bpy.data.objects.new(f"SRC {n} {k}", PL.mound(f"{n} {k}", .3, .42, leaf, 90 + 7 * i + k, .05, 520, FL.get(n), 0)) for k in range(3)]; PL.scatter(f"Planting · {n}", [(p["x"], -p["z"], p["y"] - .02) for p in q], [p["r"] / .3 for p in q], src, land, i)
    # meadow and chaparral stand clear of the plinth, the path, the beds and the cameras
    rng = np.random.default_rng(67); rp = [r for r in d["interaction"]["raised"]]; bx = [o for o in d["interaction"]["obstacles"] if o["kind"] == "planting"]; cams = [c for c in d["cameras"] if c.get("pos")]
    def clear(x, y, m): z = -y; return not any(r["x0"] - m < x < r["x1"] + m and r["z0"] - m < z < r["z1"] + m for r in rp) and not any(o["min"][0] - .1 < x < o["max"][0] + .1 and o["min"][2] - .1 < z < o["max"][2] + .1 for o in bx) and all(math.hypot(x - c["pos"][0], z - c["pos"][2]) > 1.6 for c in cams)
    P = [(x, y) for x, y in zip(*(rng.uniform(-pad - 16, pad + 16, 21000) for _ in (0, 1))) if math.hypot(x, y) < pad + 16 and clear(x, y, .12)]; z = ground([p[0] for p in P], [p[1] for p in P]); src = [bpy.data.objects.new(f"SRC meadow {i}", PL.tuft(f"meadow {i}", h, .42, c, 60 + i, 110, .006, .55)) for i, (h, c) in enumerate(((.24, "#a89a5c"), (.18, "#8f8f4e"), (.3, "#b5a56a"), (.16, "#76843f")))]
    PL.scatter("Meadow", [(*p, q) for p, q in zip(P, z)], rng.uniform(.6, 1.25, len(P)), src, context, 21)
    far = lambda n, a, e, k: [(q * math.cos(t), q * math.sin(t)) for q, t in zip(a + (e - a) * rng.random(n) ** k, rng.random(n) * 2 * math.pi)]; view = lambda p, w: not any(abs((math.degrees(math.atan2(p[1] + c["pos"][2], p[0] - c["pos"][0])) - math.degrees(math.atan2(c["pos"][2] - c["look"][2], c["look"][0] - c["pos"][0])) + 540) % 360 - 180) < w and math.hypot(p[0] - c["pos"][0], p[1] + c["pos"][2]) < 24 for c in cams if c["kind"] != "interior")
    Q = [p for p in far(46, pad + 9, pad + 70, 1.2) if view(p, 34)] + far(330, pad + 70, 820, 1.3); PL.scatter("Oaks on the hillside", [(*p, q) for p, q in zip(Q, ground([p[0] for p in Q], [p[1] for p in Q]))], rng.uniform(.8, 1.4, len(Q)), [bpy.data.objects.new(f"SRC oak {i}", PL.tree_mesh("coast-live-oak", 8, 4.4, 900 + i, bark, .22 if i else .5)) for i in range(3)], context, 3)
    Q = [p for p in far(700, pad + 3, 170, 1.4) if view(p, 26)] + far(3600, 120, 700, 1.2); PL.scatter("Chaparral", [(*p, q) for p, q in zip(Q, ground([p[0] for p in Q], [p[1] for p in Q]))], rng.uniform(.6, 1.9, len(Q)), [bpy.data.objects.new(f"SRC brush {i}", PL.mound(f"brush {i}", .75, .95, c, 5 + i, .11, 520)) for i, c in enumerate(("#5a6338", "#7f8a63"))], context, 5)
    lamps = coll("Lamps", root)
    for i, l in enumerate(d["lamps"]): q = bpy.data.lights.new(f"Lamp light {i + 1}", "POINT"); q.energy = 38; q.color = PL.hexrgb("#ffcf9a"); q.shadow_soft_size = .14; o = bpy.data.objects.new(q.name, q); o.location = b3((l["x"], l["y"] - .1, l["z"])); lamps.objects.link(o)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); s.collection.objects.link(sun); w = bpy.data.worlds.new("Sky"); s.world = w; w.use_nodes = True; k = w.node_tree.nodes.new("ShaderNodeTexSky"); k.name = "Sky"; k.sky_type = "MULTIPLE_SCATTERING"; k.sun_disc = False; k.altitude = 450; k.aerosol_density = 1.2; w.node_tree.links.new(k.outputs[0], next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0])
    cc = coll("Cameras")
    for c in d["cameras"]:
        if c["kind"] == "path": s["film_path"] = json.dumps(c); continue
        q = bpy.data.cameras.new("CAM " + c["name"]); q.lens = c["lens"]; q.sensor_width = 36; q.clip_end = 3000; o = bpy.data.objects.new(q.name, q); p, t = Vector(b3(c["pos"])), Vector(b3(c["look"])); o.location = p
        if c["kind"] != "interior": o.location.z = max(p.z, float(ground(p.x, p.y)) + 1.5)
        o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler(); o["kind"] = c["kind"]; cc.objects.link(o)
        if c["kind"] == "interior": o.rotation_euler.x = math.pi / 2; q.shift_y = -.02
    s.camera = bpy.data.objects["CAM arrival"]
    for im in bpy.data.images:
        if im.filepath: im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True); print(json.dumps({"master": out, "objects": len(bpy.data.objects), "sha256": sha(out), "blender": bpy.app.version_string}))


if __name__ == "__main__": main(*sys.argv[1:])
