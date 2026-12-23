"""Cycles stills and film frames of a master. Never saves the .blend; each picture gets a sidecar that says exactly how it was made.
  python render.py MASTER.blend OUT still NAME WxH SAMPLES [LIGHT]
  python render.py MASTER.blend OUT film SHARD/SHARDS WxH SAMPLES"""
import math, sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
# sun height, compass bearing, sun strength, colour, sky strength, exposure, lamps
LIGHT = {"golden": (24, 236, 5.0, (1, .80, .60), .40, .15, 1.0), "morning": (30, 122, 4.4, (1, .90, .76), .42, .1, .5), "interior": (36, 205, 4.6, (1, .93, .85), .8, 1.0, .5), "gallery": (36, 205, 4.6, (1, .93, .85), .6, -.35, .8), "dusk": (-3, 250, 0, (1, .7, .5), 1.0, 1.4, 1.6)}
FPS, SECONDS = 24, 24


def light(s, key):
    el, az, power, col, sky, ex, lamps = LIGHT[key]; a, e = math.radians(az), math.radians(max(el, 1)); v = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e))); o = bpy.data.objects["Sun"]
    o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler(); o.data.energy, o.data.color, o.data.angle, o.hide_render = power, col, math.radians(.9), power <= 0; k = s.world.node_tree.nodes["Sky"]; k.sun_elevation, k.sun_rotation = math.radians(el), a
    next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = sky; s.view_settings.exposure = ex
    for q in s.objects:
        if q.type == "LIGHT" and q.data.type == "POINT": q.data.energy = 38 * lamps


def setup(s, size, spp):
    s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 9, 4, 4, 9, 14; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y = map(int, size.split("x")); s.render.resolution_percentage = 100; s.render.use_persistent_data = True; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.view_settings.view_transform = "AgX"
    try: s.view_settings.look = "AgX - Medium High Contrast"
    except TypeError: pass


def path(s):
    """The walk at eye height, smoothed, with gentle starts and stops, looking a few steps ahead."""
    c = json.loads(s["film_path"]); P = np.array(c["points"], float); Q = P.copy()
    for _ in range(4): Q = np.vstack([Q[:1], np.stack([Q[:-1] * .75 + Q[1:] * .25, Q[:-1] * .25 + Q[1:] * .75], 1).reshape(-1, 2), Q[-1:]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; at = lambda u: np.array([np.interp(u, d, Q[:, 0]), np.interp(u, d, Q[:, 1])]); n = FPS * SECONDS; u = np.linspace(0, 1, n); v = np.clip(np.minimum(u, 1 - u) / .06, 0, 1); v = v * v * (3 - 2 * v); ease = np.cumsum(v); ease = (ease - ease[0]) / (ease[-1] - ease[0]); L = d[-1]; end = np.array(c["end"]); F = []
    for e in ease:
        p = at(e * L); t = at(min(L, e * L + 3.2)); k = np.clip((e * L + 3.2 - L) / 3.2, 0, 1); t = t * (1 - k) + (end * k); t = p + (t - p) / max(1e-6, np.hypot(*(t - p))); F.append((p, t))
    D = np.array([[t[0] - p[0], t[1] - p[1]] for p, t in F]); w = 21; ker = np.hanning(w); ker /= ker.sum(); D = np.stack([np.convolve(np.pad(D[:, i], w // 2, mode="edge"), ker, "valid") for i in (0, 1)], 1); return [(p, q) for (p, _), q in zip(F, D)], c["eye"], P


def main(master, out, mode, what, size, spp, key=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=str(Path(master).resolve())); s = bpy.context.scene; setup(s, size, int(spp)); ms = sha(master); info = {"engine": "Cycles", "blender": bpy.app.version_string, "device": "CPU", "samples_max": int(spp), "denoiser": "OpenImageDenoise", "master_sha256": ms, "status": s["status"], "acceptance": "pending-human-visual-review"}
    if mode == "still":
        o = bpy.data.objects["CAM " + what]; key = key or ("gallery" if what == "gallery" else "interior" if o["kind"] == "interior" else "golden"); light(s, key); s.camera = o; f = out / f"{what.replace(' ', '-')}-{key}.png"; s.render.filepath = str(f); t = time.time(); bpy.ops.render.render(write_still=True)
        f.with_suffix(".json").write_text(json.dumps({"image": f.name, "sha256": sha(f), "resolution": size, "camera": o.name, "lens_mm": o.data.lens, "light": key, "render_s": round(time.time() - t, 1), "category": "geometry-render", **info}, indent=1) + "\n"); print("rendered", f.name, round(time.time() - t), "s", flush=True); return
    a, n = map(int, what.split("/")); F, eye, P = path(s); cam = bpy.data.objects.new("CAM film", bpy.data.cameras.new("CAM film")); s.collection.objects.link(cam); cam.data.lens = 21; cam.data.clip_end = 3000; s.camera = cam; rise = lambda z: .3 * min(1, max(0, (P[1][1] + .2 - z) / 4.2))
    for i in range(a, len(F), n):   # interleaved, so every shard does the same mix of outside and inside
        f = out / f"f{i:04d}.jpg"
        if f.exists(): continue
        p, q = F[i]; k = min(1, max(0, (i / len(F) - .5) / .12)); light(s, "golden"); s.view_settings.exposure = .15 + (.75 * k * k * (3 - 2 * k)); cam.location = (p[0], -p[1], rise(p[1]) + eye); cam.rotation_euler = Vector((q[0], -q[1], .01)).to_track_quat("-Z", "Y").to_euler(); s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 94; s.render.filepath = str(f); bpy.ops.render.render(write_still=True)
    (out / f"film-{a}.json").write_text(json.dumps({"shard": what, "fps": FPS, "frames": len(F), "resolution": size, "category": "walkthrough-film", **info}) + "\n")


if __name__ == "__main__": main(*sys.argv[1:])
