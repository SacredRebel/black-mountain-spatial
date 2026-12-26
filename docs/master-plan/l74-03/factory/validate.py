"""Checks finished asset folders from their files alone (no Blender).  python validate.py ASSETS [--json OUT]
FAIL = the file is wrong. FLAG = the file is sound, the drawing needs a decision. BUDGET = over the runtime budget."""
import hashlib, json, re, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
ALLOWED = {"KHR_materials_emissive_strength", "KHR_materials_transmission", "KHR_materials_ior", "KHR_materials_clearcoat", "KHR_materials_sheen", "KHR_materials_specular", "KHR_materials_unlit", "KHR_materials_volume", "KHR_texture_transform", "KHR_mesh_quantization", "KHR_lights_punctual", "EXT_texture_webp", "EXT_mesh_gpu_instancing"}
CANON = {"rammed_earth", "limestone", "fieldstone", "plaster", "timber", "timber_light", "glass", "roof_sod", "roof_metal", "roof_terracotta", "bronze", "linen", "oak_leaf", "water", "lamp"}
BUDGET = dict(runtime=(14000, 14, 1.4e6), lod1=(1600, 2, 140e3))
def glb(p):
    b = Path(p).read_bytes(); m, v, n = struct.unpack_from("<4sII", b)
    if m != b"glTF" or v != 2 or n != len(b): raise ValueError("bad GLB header")
    k = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + k]); o = 20 + k; return j, b[o + 8:o + 8 + struct.unpack_from("<I", b, o)[0]]
def acc(j, B, i):
    a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = CT[a["componentType"]]; c = NC[a["type"]]; s = v.get("byteStride") or np.dtype(t).itemsize * c; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    if o + s * (a["count"] - 1) + np.dtype(t).itemsize * c > len(B): raise ValueError(f"accessor {i} runs past the buffer")
    if s == np.dtype(t).itemsize * c: return np.frombuffer(B, t, a["count"] * c, o).reshape(-1, c)
    return np.stack([np.frombuffer(B, t, c, o + s * k) for k in range(a["count"])])
def check_glb(p, tier):
    E = []; j, B = glb(p); tri = dr = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    if set(j.get("extensionsUsed", [])) - ALLOWED: E.append(f"extensions {set(j['extensionsUsed']) - ALLOWED}")
    if any("uri" in x for x in j.get("buffers", []) + j.get("images", [])): E.append("points to an outside file")
    for n in j["nodes"]:
        if "mesh" not in n: continue
        t = np.array(n.get("translation", [0, 0, 0])); q = n.get("rotation", [0, 0, 0, 1]); x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        for pr in j["meshes"][n["mesh"]]["primitives"]:
            A = pr["attributes"]; V = acc(j, B, A["POSITION"]); I = acc(j, B, pr["indices"]).ravel() if "indices" in pr else np.arange(len(V)); tri += len(I) // 3; dr += 1
            if not np.isfinite(V).all(): E.append("position not finite"); continue
            if len(I) and I.max() >= len(V): E.append("index past the vertices"); continue
            N = acc(j, B, A["NORMAL"]) if "NORMAL" in A else None
            if N is None: E.append("no normals")
            elif (np.abs(np.linalg.norm(N, axis=1) - 1) > .02).mean() > .001: E.append("normals not unit length")
            if tier in ("hero", "runtime"):
                if "TEXCOORD_0" not in A: E.append("no UVs")
                elif not np.isfinite(acc(j, B, A["TEXCOORD_0"])).all(): E.append("UV not finite")
            W = V @ R.T + t; lo = np.minimum(lo, W.min(0)); hi = np.maximum(hi, W.max(0)); F = V[I.reshape(-1, 3)]; ar = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1)
            if len(ar) and (ar < 1e-9).mean() > .02 and tier != "lod1": E.append(f"{(ar < 1e-9).mean():.0%} zero-area triangles")
    return E, dict(j=j, tri=tri, draws=dr, bytes=Path(p).stat().st_size, lo=lo, hi=hi)
def check(folder):
    d = Path(folder); r = json.loads((d / (d.name + ".json")).read_text()); F, flag, bud = [], [], []; info = {}
    for k in ("hero", "runtime", "lod1", "collision", "nav", "master", "thumb_day", "thumb_night", "thumb_interior"):
        f = r["files"].get(k)
        if not f: F.append(f"{k} missing"); continue
        p = d / f["file"]
        if k == "hero" and "--no-hero" in sys.argv and not p.exists(): continue
        if not p.exists(): F.append(f"{f['file']} not on disk"); continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]: F.append(f"{f['file']} does not match its hash")
        if p.suffix == ".glb":
            try: e, i = check_glb(p, k)
            except Exception as x: F.append(f"{k}: {x}"); continue
            F += [f"{k}: {x}" for x in dict.fromkeys(e)]; info[k] = i
            if k in BUDGET: bud += [f"{k} {n} {v:,.0f} over {m:,.0f}" for n, v, m in zip(("triangles", "draws", "bytes"), (i["tri"], i["draws"], i["bytes"]), BUDGET[k]) if v > m]
        elif p.suffix == ".webp":
            a = np.asarray(Image.open(p).convert("L"), float)
            if (a < 2.5).mean() > .2: F.append(f"{k}: {(a < 2.5).mean():.0%} of the picture is pure black")
            if a.std() < 4 or a.mean() < 3: F.append(f"{k} is blank or black")
        elif p.suffix == ".blend" and p.read_bytes()[:4] not in (b"BLEN", b"\x28\xb5\x2f\xfd"): F.append("master is not a Blender file")
    if "runtime" in info:
        j = info["runtime"]["j"]; bad = {m["name"].split(".")[0] for m in j["materials"]} - CANON
        if bad: F.append(f"runtime materials outside the canon: {sorted(bad)}")
        ex = [n for n in j["nodes"] if n.get("name") == "interaction"]
        if len(ex) != 1: F.append("interaction node missing")
        else:
            x = ex[0]["extras"]
            if len(x["doors"]) != r["doors"]["built"]: F.append(f"{len(x['doors'])} door anchors for {r['doors']['built']} doors")
            for D in x["doors"]:      # a body at chest height must fit through every doorway
                px, py, pz = D["position"]; w = min(.2, D["width"] / 2 - .05)
                if D["width"] < .75: F.append(f"door {D['drawing']} is only {D['width']} m wide")
                for c in x["colliders"]:
                    if c["min"][0] < px + w and c["max"][0] > px - w and c["min"][2] < pz + w and c["max"][2] > pz - w and c["min"][1] < py + 1.6 and c["max"][1] > py + .3 and not (abs(D["normal"][0]) > .05 and abs(D["normal"][1]) > .05): F.append(f"door {D['drawing']} is blocked by a collider"); break
            if r["doors"]["built"] and not any(D["interaction"] == "enter" for D in x["doors"]): (flag if r["nav"]["rooms_missed"] else F).append("no entrance at ground level is drawn")
        lo, hi = info["runtime"]["lo"], info["runtime"]["hi"]; W, H, D_ = hi - lo; dw, dd = r["dimensions"]["width_m"], r["dimensions"]["depth_m"]
        lw, ld = (dw - 2.5, dd - 2.5) if r["windows"]["drawn"] else (dw * .5, dd * .5)      # open-air places are drawn with their planting ring
        if not (lw < W < dw + 16 and ld < D_ < dd + 16): F.append(f"size {W:.1f} x {D_:.1f} m against {dw} x {dd} m drawn")
        if abs(lo[1]) > .02 and lo[1] > -3.5 and lo[1] > .02: F.append(f"floats {lo[1]:.2f} m above grade")
        if "hero" in info and (np.abs(info["hero"]["hi"] - hi)[1] > .4): F.append("hero and runtime differ in height")
    dup = sum("merged with" in c["action"] for c in r["corrections"]); om = sum("omitted" in c["action"] for c in r["corrections"])
    if r["doors"]["built"] + dup != r["doors"]["drawn"]: F.append(f"doors built {r['doors']['built']}, drawn {r['doors']['drawn']}")
    if r["windows"]["built"] + om != r["windows"]["drawn"]: F.append(f"windows built {r['windows']['built']}, drawn {r['windows']['drawn']}")
    flag += [f"{c.get('door') or c.get('stair')}: {c['action']}" for c in r["corrections"] if c.get("open")]
    if r.get("hold"): flag.append(r["hold"])
    if r["nav"]["rooms_missed"]: flag.append("not reachable on foot from the front door: " + ", ".join(r["nav"]["rooms_missed"]))
    return dict(id=r["id"], family=r["family"], fail=F, flag=flag, budget=bud, tri={k: i["tri"] for k, i in info.items()}, bytes={k: i["bytes"] for k, i in info.items()})
if __name__ == "__main__":
    root = Path(sys.argv[1]); D = sorted(p.parent for p in root.glob("*/*/*.json") if p.stem == p.parent.name)
    with ProcessPoolExecutor(4) as e: R = list(e.map(check, D))
    for r in R:
        if r["fail"] or r["flag"] or r["budget"]: print(("FAIL " if r["fail"] else "flag " if r["flag"] else "over ") + r["id"], "|", "; ".join(r["fail"][:4]), "|", "; ".join(r["flag"])[:160], "|", "; ".join(r["budget"]))
    s = dict(assets=len(R), files_sound=sum(not r["fail"] for r in R), failed=sum(bool(r["fail"]) for r in R), drawing_flags=sum(bool(r["flag"]) for r in R), over_budget=sum(bool(r["budget"]) for r in R)); print(s)
    if "--json" in sys.argv: Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(dict(summary=s, assets=R), indent=1))
    sys.exit(1 if s["failed"] else 0)
