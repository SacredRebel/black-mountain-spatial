"""Cinematic stills from a finished master.  python cinematic.py MASTER.blend CONTEXT_DIR OUT_DIR [--views day,dusk,interior] [--px 1920] [--spp 48]
Opens the master (never saves it), swaps in 4K surfaces, adds CC0 sky and planting for the picture only."""
import argparse, json, math, os, random, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import bl, bpy
from mathutils import Vector, Matrix
TREES = {"island_tree_02": (1.0, 9), "jacaranda_tree": (1.0, 7)}; LOW = {"shrub_02": 1.2, "shrub_04": 1.1, "searsia_lucida": 1.3}
def load(ctx, n):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ctx / n / f"{n}.gltf")); new = [o for o in bpy.data.objects if o not in old]; c = bpy.data.collections.new("src_" + n); m = [o for o in new if o.type == "MESH"]; m = m if n not in ("shrub_02", "shrub_04", "grass_medium_01", "grass_bermuda_01") else m[:6]; h = 0; parts = []
    for o in m:
        M = o.matrix_world.copy(); parts.append((o.data, M)); h = max(h, max((M @ Vector(v)).z for v in o.bound_box))
    for o in new: bpy.data.objects.remove(o)
    return parts, h
def main():
    a = argparse.ArgumentParser(); a.add_argument("master"); a.add_argument("ctx"); a.add_argument("out"); a.add_argument("--views", default="day,dusk,interior"); a.add_argument("--px", type=int, default=1920); a.add_argument("--spp", type=int, default=48); a.add_argument("--tex", default="4k"); a.add_argument("--dist", type=float, default=.86); x = a.parse_args(); ctx, out = Path(x.ctx), Path(x.out); out.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False; bpy.ops.wm.open_mainfile(filepath=str(Path(x.master).resolve())); s = bpy.context.scene; aid = s["asset_id"]; up = 0
    for i in bpy.data.images:
        p = Path(bpy.path.abspath(i.filepath)); m = re.search(r"(1k|2k|512)\.(webp|jpg)$", p.name)
        if m:
            q = next((q for q in (p.with_name(p.name[:m.start()] + x.tex + e) for e in (".jpg", ".webp")) if q.exists()), None)
            if q: i.filepath = str(q); i.reload(); up += 1
    arch = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and "ground" not in o.name]; P = np.array([o.matrix_world @ Vector(c) for o in arch for c in o.bound_box]); lo, hi = P.min(0), P.max(0); ce = (lo + hi) / 2; g = next((o for o in bpy.data.objects if "ground" in o.name), None)
    day = next(o for o in bpy.data.objects if o.type == "CAMERA" and o.name.startswith("cam_day")); inn = next((o for o in bpy.data.objects if o.type == "CAMERA" and o.name.startswith("cam_interior")), None)
    t = np.array([ce[0], ce[1], lo[2] + (hi[2] - lo[2]) * .42]); e = np.array(day.location); e = t + (e - t) * x.dist; e[2] = max(1.9, lo[2] + (hi[2] - lo[2]) * .42); hero = bl.camera("cam_cine", tuple(e), tuple(t), 32)
    rnd = random.Random(aid); col = bpy.data.collections.new("Planting"); s.collection.children.link(col); v = (t - e)[:2]; L = np.linalg.norm(v); v = v / L; R = np.linalg.norm((hi - lo)[:2]) / 2
    def put(src, x_, y_, k):
        M = Matrix.Translation((x_, y_, -.02)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(k, 4)
        for d, m in src: o = bpy.data.objects.new("p", d); o.matrix_world = M @ m; col.objects.link(o)
    def clear(x_, y_, pad): return not (lo[0] - pad < x_ < hi[0] + pad and lo[1] - pad < y_ < hi[1] + pad)
    def sight(x_, y_, w): r = np.array([x_, y_]) - e[:2]; al = r @ v; return -2 < al < L + R and abs(r @ np.array([-v[1], v[0]])) < w + al * .56
    T = [(load(ctx, n), h) for n, (_, h) in TREES.items()]; Sh = [(load(ctx, n), h) for n, h in LOW.items()]; Gr = load(ctx, "grass_medium_01"); n = 0
    for _ in range(900):      # trees behind and to the sides, never across the view
        if n >= 26: break
        an = rnd.uniform(0, 6.28); r = R + rnd.uniform(4, 55); X, Y = ce[0] + math.cos(an) * r, ce[1] + math.sin(an) * r
        if clear(X, Y, 4.5) and not sight(X, Y, 3.5): (src, h0), h = rnd.choice(T); put(src, X, Y, h * rnd.uniform(.75, 1.15) / h0); n += 1
    for _ in range(140):
        X, Y = rnd.uniform(lo[0] - 5, hi[0] + 5), rnd.uniform(lo[1] - 5, hi[1] + 5); fr = (np.array([X, Y]) - ce[:2]) @ v
        if clear(X, Y, 1.6) and fr > -R * .2: (src, h0), h = rnd.choice(Sh); put(src, X, Y, h * rnd.uniform(.5, .95) / max(h0, .05))
    for _ in range(420):
        al = L * rnd.uniform(.12, 1.25) ** .8; w = rnd.uniform(-1, 1) * al * .62; X, Y = e[:2] + v * al + np.array([-v[1], v[0]]) * w
        if clear(X, Y, 2.4): put(Gr[0], X, Y, rnd.uniform(.55, .95))
    coll = lambda n_, h: [setattr(o, "hide_render", h) for o in bpy.data.collections[n_].objects]
    def sky(f, k, rot):
        w = bpy.data.worlds.new("cine"); w.use_nodes = True; nt = w.node_tree; bg = next(q for q in nt.nodes if q.type == "BACKGROUND"); en = nt.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(str(ctx / "hdri" / f)); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value = (0, 0, rot); nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], en.inputs[0]); nt.links.new(en.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = k; s.world = w
    for vw in x.views.split(","):
        n_ = vw == "dusk"; coll("DayRig", n_); coll("NightRig", not n_)
        if vw == "interior" and inn is None: continue
        sky(*(("belfast_sunset.hdr", .35, .6) if n_ else ("dry_orchard_meadow.hdr", .8, .6))); f = out / f"{aid}-cinematic-{vw}.webp"; bl.render(inn if vw == "interior" else hero, f, x.px, x.px * 9 // 16, x.spp, {"interior": 1.0, "dusk": .6}.get(vw, -.1)); print("CINE", f.name, up, "images at", x.tex, flush=True)
if __name__ == "__main__": main()
