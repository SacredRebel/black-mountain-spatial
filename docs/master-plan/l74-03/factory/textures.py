"""PBR material library: CC0 Poly Haven scans, tinted to the drawn palette.  python textures.py OUT [--hero8k]

Every source file is checked against the MD5 that Poly Haven publishes; the sources and our own SHA-256 values are
written to library.json.  Maps: base colour (sRGB), normal (OpenGL, +Y), ORM (R occlusion, G roughness, B metal).
"""
import concurrent.futures as cf, hashlib, json, sys, time
from io import BytesIO
from pathlib import Path
import numpy as np
import requests
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

# key: (poly haven id, metres per tile, target mean sRGB or None, extra)
MATS = {
    "rammed_earth": ("sandstone_blocks_04", 3.0, (181, 137, 98), "strata"),
    "limestone": ("sandstone_blocks_08", 2.4, (205, 188, 158), None),
    "fieldstone": ("sandstone_blocks_05", 3.0, (176, 160, 136), None),
    "plaster": ("plastered_wall", 2.0, (228, 218, 199), None),
    "earth_plaster": ("grey_plaster_03", 2.5, (196, 163, 125), None),
    "timber": ("oak_veneer_01", 1.8, (150, 107, 66), None),
    "timber_light": ("oak_veneer_01", 1.8, (196, 158, 112), None),
    "cedar": ("hinoki_planks", 1.9, (148, 97, 60), None),
    "oak_floor": ("laminate_floor_02", 1.7, (178, 138, 94), None),
    "travertine": ("marble_01", 1.8, (212, 195, 166), None),
    "terracotta_tile": ("floor_tiles_08", 2.0, (178, 118, 84), None),
    "roof_terracotta": ("clay_roof_tiles_03", 2.2, (168, 98, 68), None),
    "roof_slate": ("roof_slates_03", 2.4, (92, 96, 99), None),
    "roof_sod": ("grass_ground", 2.0, (104, 108, 62), None),
    "gravel": ("stadium_limestone_gravel_floor", 2.0, (188, 170, 142), None),
    "concrete": ("brushed_concrete", 2.5, (168, 163, 154), None),
    "linen": ("rough_linen", .27, (222, 208, 184), None),
    "wool": ("poly_wool_herringbone", .4, (142, 132, 108), None),
}
SIZES = {"4k": 4096, "2k": 2048, "1k": 1024, "512": 512}
HERO8K = ("limestone", "rammed_earth", "oak_floor")
sha = lambda b: hashlib.sha256(b).hexdigest()


def get(url, md5=None, tries=4):
    for k in range(tries):
        try:
            r = requests.get(url, timeout=90); r.raise_for_status()
            if md5 and hashlib.md5(r.content).hexdigest() != md5: raise IOError("md5 mismatch " + url)
            return r.content
        except Exception:
            if k == tries - 1: raise
            time.sleep(2 ** k)


def tint(im, target, extra):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    lin = a ** 2.2
    if target:
        t = (np.array(target) / 255.) ** 2.2
        grey = lin.mean(2, keepdims=True); lin = .55 * lin * (grey.mean() / lin.mean((0, 1))) + .45 * grey   # calm the hue, keep the grain
        lin *= t / lin.mean((0, 1))
    if extra == "strata":   # rammed earth: compaction layers, periodic so that it tiles
        n = lin.shape[0]; v = np.arange(n) / n; r = np.random.default_rng(74); s = np.zeros(n)
        edges = np.sort(np.concatenate([[0], np.cumsum(r.uniform(.05, .09, 30))])); edges = edges[edges < .96]
        for i, e in enumerate(edges):
            top = edges[i + 1] if i + 1 < len(edges) else 1.
            m = (v >= e) & (v < top); s[m] = r.uniform(-.13, .13) - .16 * np.exp(-(v[m] - e) / .004)
        k = np.fft.irfft(np.fft.rfft(s) * np.exp(-(np.arange(n // 2 + 1) / (n * .16)) ** 2), n)
        lin *= (1 + k)[:, None, None]
    return Image.fromarray((np.clip(lin, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8))


def one(key, out, size="4k", only8=False):
    pid, metres, target, extra = MATS[key]
    f = json.loads(get(f"https://api.polyhaven.com/files/{pid}")); d = out / key; d.mkdir(parents=True, exist_ok=True); rec = {"source": pid, "url": f"https://polyhaven.com/a/{pid}", "licence": "CC0 1.0", "metres_per_tile": metres, "inputs": {}, "files": {}}
    for name, ph in (("basecolor", "Diffuse"), ("normal", "nor_gl"), ("orm", "arm")):
        e = f[ph][size]["jpg"]; b = get(e["url"], e["md5"]); rec["inputs"][name] = {"url": e["url"], "md5": e["md5"]}
        im = Image.open(BytesIO(b)).convert("RGB")
        if key == "roof_slate":      # the scan ends in a ridge course; a tiled roof must not repeat it up the slope
            a = np.asarray(im).copy(); h = len(a); a[:int(.08 * h)] = a[int(.5 * h):int(.5 * h) + int(.08 * h)]; im = Image.fromarray(a)
        if name == "basecolor": im = tint(im, target, extra)
        todo = {"8k": 8192} if only8 else SIZES
        for s, px in todo.items():
            q = im if im.size == (px, px) else im.resize((px, px), Image.LANCZOS)
            p = d / f"{key}_{name}_{s}.{'jpg' if s in ('4k', '8k') else 'webp'}"
            q.save(p, quality=90 if p.suffix == ".jpg" else (82 if name == "basecolor" else 86), **({"method": 4} if p.suffix == ".webp" else {}))
            rec["files"][p.name] = {"sha256": sha(p.read_bytes()), "bytes": p.stat().st_size}
    return key, rec


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); lib = out / "library.json"
    L = json.loads(lib.read_text()) if lib.exists() else {"schema": "lemuria-pbr-library/1", "licence": "CC0 1.0 (Poly Haven); tinted for Lemuria", "materials": {}}
    hero = "--hero8k" in sys.argv; keys = HERO8K if hero else [k for k in MATS if k not in L["materials"]]
    with cf.ThreadPoolExecutor(1 if hero else 3) as ex:
        for k, r in ex.map(lambda k: one(k, out, "8k" if hero else "4k", hero), keys):
            if hero: L["materials"][k]["files"].update(r["files"]); L["materials"][k]["inputs_8k"] = r["inputs"]
            else: L["materials"][k] = r
            lib.write_text(json.dumps(L, indent=1)); print(k, flush=True)
