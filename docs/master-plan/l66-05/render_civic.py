"""Review stills of the L66-05 runtime models: the exact GLBs Lemuria Worlds serves, path traced with the project's own
CPU renderer (l63/render/pt.c). Not Blender. Ground, hills and framing oaks are a neutral set, not the surveyed site.
Usage: python3 render_civic.py <lemuria-worlds checkout> <out dir> [short id ...]"""
import json, math, struct, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; L63 = HERE.parent / "l63"; sys.path.insert(0, str(L63)); sys.path.insert(0, str(HERE))
from kit_l63 import Mesh, rect
from plan_l63 import Design, add_site
MAT = dict(rammed_earth="rammed_earth", limestone="limestone", fieldstone="gravel", plaster="lime", timber="cedar", timber_light="glulam", glass="glass", roof_sod="sedum", roof_metal="zinc", bronze="bronze", linen="linen", oak_leaf="leaf_oak", chaparral="meadow", water="water")

def glb(path):
    b = path.read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); o = 28 + n
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = {"VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; return np.frombuffer(b, np.float32, a["count"] * k, o + v.get("byteOffset", 0)).reshape(-1, k)
    return j, [(j["materials"][p["material"]]["name"], acc(p["attributes"]["POSITION"]), acc(p["attributes"]["NORMAL"]), acc(p["attributes"]["TEXCOORD_0"])) for p in j["meshes"][0]["primitives"]]

def scene(path, seed):
    j, prims = glb(path); ix = j["nodes"][1]["extras"]; M = Mesh(); s = ix["site"]; D = Design("x", "x", "x"); r = ix["raised"][0]
    D.room("A", "A", rect(r["x0"], -r["z1"], r["x1"], -r["z0"])); add_site(M, D, seed)
    M.object("MODEL")
    for name, P, N, UV in prims:
        if name == "oak_leaf": continue   # drawn as real trees below
        ids = [M.v((p[0], -p[2], p[1] - .15), (n[0], -n[2], n[1]), tuple(u)) for p, n, u in zip(P, N, UV)]
        for k in range(0, len(ids), 3): M.tri(ids[k], ids[k + 1], ids[k + 2], MAT[name])
    for t in ix["obstacles"]:
        if t["kind"] == "tree": M.tree((t["min"][0] + t["max"][0]) / 2, -(t["min"][2] + t["max"][2]) / 2, .1, t["max"][1], seed, "oak", density=.8)
    return ix, M

def shoot(pt, o, name, pos, at, fov, sun, size, spp, ev):
    (o / f"{name}.txt").write_text("pos %.3f %.3f %.3f\ntarget %.3f %.3f %.3f\nfov %g\nsize %d %d\nsun %g %g\nsunI 4.3\nfog 2400\n" % (*pos, *at, fov, *size, *sun))
    subprocess.run([str(pt), str(o / "scene.bin"), str(o / "mats.txt"), str(o / f"{name}.txt"), str(o / f"{name}.raw"), str(spp)], check=True, stderr=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(L63 / "render/post.py"), str(o / f"{name}.raw"), str(o.parent / f"{o.name}-{name}.png"), str(ev)], check=True, stdout=subprocess.DEVNULL)

def main():
    worlds, out = Path(sys.argv[1]), Path(sys.argv[2]); only = sys.argv[3:]; out.mkdir(parents=True, exist_ok=True); pt = out / "pt"
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", str(L63 / "render/pt.c"), "-o", str(pt), "-lm"], check=True)
    for k, f in enumerate(sorted((HERE / "worlds-source").glob("*.json"))):
        if only and not any(q in f.stem for q in only): continue
        ix, M = scene(worlds / "assets/export/worlds/sacred" / (f.stem + ".glb"), k); o = out / f.stem; o.mkdir(exist_ok=True); M.write_scene(o / "scene.bin", o / "mats.txt")
        r = ix["raised"][0]; R = max(r["x1"] - r["x0"], r["z1"] - r["z0"]) / 2; h = max(c["max"][1] for c in ix["colliders"])
        d = max(14, R * 2.1); shoot(pt, o, "exterior", (-d * .62, -d * 1.05, max(3.2, R * .55)), (0, 0, h * .45), 46, (228, 34), (1280, 800), 10, 1.12)
        room = max((q for q in ix["rooms"] if q["use"] not in ("terrace", "core", "wc")), key=lambda q: (q["rect"]["x1"] - q["rect"]["x0"]) * (q["rect"]["z1"] - q["rect"]["z0"])); q = room["rect"]
        lx, lz = q["x1"] - q["x0"], q["z1"] - q["z0"]; a, b = ((q["x0"] + .3, q["z1"] - .3), (q["x1"], q["z0"])) if True else None
        shoot(pt, o, "interior", (a[0], -a[1], 1.85), (a[0] + (b[0] - a[0]) * .7, -(a[1] + (b[1] - a[1]) * .7), 1.15), 80, (205, 38), (1280, 800), 14, 1.9)
        for t in o.glob("*.raw*"): t.unlink()
        print(f.stem, room["name"], flush=True)

if __name__ == "__main__": main()
