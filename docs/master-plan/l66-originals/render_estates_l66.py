"""Review renders of the founding estates from their Lemuria Worlds models (GLB) and their L61 garden drawings.

The house is the shipped GLB, triangle for triangle; the garden is production-landscape-l61.json. Trees, hills and lamps
are render dressing. Uses the L06 CPU path tracer (../l63/render/pt.c). Not Blender. Nothing is placed on the land.
usage: python3 render_estates_l66.py <lemuria-worlds>/assets/export/worlds/estates <out dir> [--draft] [estate ...] [view ...]
"""
import json, math, pathlib, struct, subprocess, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; L63 = HERE.parent / "l63"; L61 = HERE.parent / "l61"; sys.path.insert(0, str(L63))
import kit_l63 as K
# Lamps nearer white and paler oak than the L63 kit, so rooms do not turn orange.
K.MATERIALS["warm_light"]["emit"] = (30, 24, 17)
K.MATERIALS["glulam"]["base"] = (.72, .60, .45)
# Joinery and cushions are plain: the kit's cedar and rammed-earth textures are for whole walls.
K.MATERIALS["thatch_reed"].update(tex=0, base=(.30, .19, .11), rough=.5, bump=0.); K.MATERIALS["terracotta"].update(tex=8, base=(.55, .30, .18), rough=.9, bump=.3)
MAP = {"rammed_earth": "rammed_earth", "limestone": "limestone", "fieldstone": "boulder", "plaster": "lime", "timber": "thatch_reed", "timber_light": "glulam", "glass": "glass", "roof_sod": "sedum",
       "roof_metal": "zinc", "bronze": "bronze", "linen": "linen", "oak_leaf": None, "chaparral": "meadow", "water": "water"}
PAVE = {"limestone-paving": "travertine", "stabilised-dg": "gravel", "stone-setts": "limestone"}
VIEWS = json.loads((HERE / "views-l66.json").read_text())


def load(path):
    b = path.read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); base = 28 + n
    def acc(i, c): a = j["accessors"][i]; return np.frombuffer(b, np.float32, a["count"] * c, base + j["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, c)
    return j, [(j["materials"][p["material"]]["name"], acc(p["attributes"]["POSITION"], 3), acc(p["attributes"]["NORMAL"], 3), acc(p["attributes"]["TEXCOORD_0"], 2)) for p in j["meshes"][0]["primitives"]]


def scene(short, glbs, lamps):
    j, parts = load(glbs / f"estate-{short}.glb"); ix = next(n for n in j["nodes"] if n["name"] == "interaction")["extras"]
    M = K.Mesh(); M.object("house")
    for name, P, N, UV in parts:
        m = "terracotta" if name == "rammed_earth" and short != "earth-sanctuary" else MAP[name]
        if m is None: continue
        base = len(M.P); M.P += [(p[0], -p[2], p[1]) for p in P.tolist()]; M.N += [(q[0], -q[2], q[1]) for q in N.tolist()]; M.UV += [tuple(q) for q in UV.tolist()]
        k = K.MAT_KEYS.index(m); M.T += [(base + i, base + i + 1, base + i + 2, k) for i in range(0, len(P), 3)]; M.O += [0] * (len(P) // 3)
    g = json.loads((L61 / f"drawings/{short}/production-landscape-l61.json").read_text()); s = ix["site"]
    near = lambda e: all(s["x0"] < x < s["x1"] and s["z0"] < -y < s["z1"] for x, y in e["poly_m"])
    M.object("ground"); M.slab([(-900, -900), (900, -900), (900, 900), (-900, 900)], -1, -.02, "meadow")
    M.object("garden"); rng = np.random.default_rng(66)
    for i, e in enumerate(g["elements"]):
        poly = e["poly_m"]; c = np.mean(poly, 0); k = e["kind"]; done = near(e)
        if k == "tree":
            r = max(p[0] for p in poly) - c[0]; h = max(4.2, min(11, e["z1_m"] * 1.05)); nm = e["name"].lower()
            M.tree(c[0], c[1], 0, h, 100 + i, "olive" if any(w in nm for w in ("citrus", "olive", "fruit", "apple", "fig", "pomegranate")) else "sycamore" if "sycamore" in nm or "alder" in nm else "oak", density=.45 if len(g["elements"]) < 100 else .3); continue
        if done or k == "meadow": continue
        if k == "paving": M.slab(poly, -.05, .015, PAVE.get(e["material"], "travertine"))
        elif k == "water": M.slab(poly, -.5, -.3, "poolbed"); M.face([(x, y, .01) for x, y in K.ccw(poly)], "water")
        elif k == "pergola":
            for p in e["posts_m"]: M.cyl(p[0], p[1], 0, e["z0_m"], .07, .07, "steel", 8)
            x0, y0 = np.min(poly, 0); x1, y1 = np.max(poly, 0)
            for q in np.arange(x0, x1 + .01, .6): M.slab(K.rect(q - .03, y0 - .3, q + .03, y1 + .3), e["z0_m"], e["z1_m"], "cedar")
        elif k in ("bed", "raised-bed"):
            h = .12 if k == "bed" else .6; M.slab(poly, 0, h, "meadow", "steel" if k == "raised-bed" else "gravel"); lo, hi = np.min(poly, 0), np.max(poly, 0)
            for _ in range(min(26, int(e.get("area_m2", 6) * .8))):
                p = lo + (hi - lo) * rng.random(2)
                if K.point_in(p, poly): M.shrub(p[0], p[1], .28 + .3 * rng.random(), int(rng.integers(1e6)), "leaf_olive" if rng.random() < .6 else "leaf_sycamore", h + .35 + .4 * rng.random())
        else: M.slab(poly, 0, max(.35, e["z1_m"]), "limestone" if k in ("seat", "wall", "fire") else "cedar")
    x0, y0, x1, y1 = g["extent_m"]
    for i in range(70):  # grasses and chaparral around the grounds
        a = rng.random() * 2 * math.pi; r = 1.05 + rng.random() * .8; p = ((x0 + x1) / 2 + math.cos(a) * (x1 - x0) / 2 * r, (y0 + y1) / 2 + math.sin(a) * (y1 - y0) / 2 * r)
        M.shrub(p[0], p[1], .6 + rng.random(), 900 + i, "leaf_oak", 1 + rng.random())
    M.object("hills")  # backdrop, not surveyed terrain
    n, R = 128, [260, 420, 640, 900]
    H = lambda a, q: q * 34 * (.55 + .25 * math.sin(3 * a + 1) + .2 * math.sin(7 * a) + .1 * math.sin(17 * a + 2)) * (1 if math.cos(a - math.pi / 2) > -.4 else .45)
    for u in range(n):
        for v in range(3):
            q = [(R[w] * math.cos(t), R[w] * math.sin(t), H(t, w) - .5) for w, t in ((v, u * 2 * math.pi / n), (v + 1, u * 2 * math.pi / n), (v + 1, (u + 1) * 2 * math.pi / n), (v, (u + 1) * 2 * math.pi / n))]
            M.quad(*[M.v(p, (0, 0, 0), (p[0], p[1])) for p in q], "hills")
    if lamps:
        M.object("lamps")
        for r in ix["rooms"]:
            if not r["spot"]: continue
            q = r["rect"]; nx, ny = max(1, round((q["x1"] - q["x0"]) / 4)), max(1, round((q["z1"] - q["z0"]) / 4)); y = r["spot"][1] + 2.52
            for a in range(nx):
                for b in range(ny):
                    cx, cz = q["x0"] + (a + .5) * (q["x1"] - q["x0"]) / nx, q["z0"] + (b + .5) * (q["z1"] - q["z0"]) / ny
                    if "parts" in r and not any(t["x0"] <= cx <= t["x1"] and t["z0"] <= cz <= t["z1"] for t in r["parts"]): continue
                    M.slab(K.rect(cx - .11, -cz - .11, cx + .11, -cz + .11), y, y + .05, "warm_light")
    return M


def main():
    glbs, out = map(pathlib.Path, sys.argv[1:3]); rest = [a for a in sys.argv[3:] if not a.startswith("--")]; draft = "--draft" in sys.argv; out.mkdir(parents=True, exist_ok=True)
    pt = out / "pt"
    if not pt.exists(): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", str(L63 / "render/pt.c"), "-o", str(pt), "-lm"], check=True)
    for short, views in VIEWS.items():
        want = {k: v for k, v in views.items() if not rest or ((short in rest or not any(a in VIEWS for a in rest)) and (k in rest or not any(a not in VIEWS for a in rest)))}
        for lamps in (False, True):
            todo = {k: v for k, v in want.items() if bool(v.get("lamps")) == lamps}
            if not todo: continue
            M = scene(short, glbs, lamps); M.write_scene(out / "scene.bin", out / "mats.txt")
            for k, v in todo.items():
                W, H = v.get("size", [1600, 1000]); q = 4 if draft else 1
                (out / "v.txt").write_text("pos %g %g %g\ntarget %g %g %g\n" % (*v["pos"], *v["target"]) + f"fov {v['fov']}\nsize {W // q} {H // q}\nsun {v['sun'][0]} {v['sun'][1]}\nsunI {v.get('sunI', 4.3)}\nskyI {v.get('skyI', 1)}\nfog 2400\nshift {v.get('shift', 1)}\n" + (f"cutz {v['cutz']}\n" if "cutz" in v else ""))
                subprocess.run([str(pt), str(out / "scene.bin"), str(out / "mats.txt"), str(out / "v.txt"), str(out / "a.raw"), str(6 if draft else v.get("spp", 48))], check=True, stderr=subprocess.DEVNULL)
                subprocess.run([sys.executable, str(L63 / "render/post.py"), str(out / "a.raw"), str(out / f"{short}-{k}.png"), str(v.get("exp", 1.12))], check=True)


if __name__ == "__main__": main()
