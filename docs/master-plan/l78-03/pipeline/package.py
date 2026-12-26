"""Zips the finished folders, each with its own list of hashes.  python package.py WORK REGISTRY.json OUT [part-size-MB]"""
import csv, hashlib, io, json, sys, zipfile
from pathlib import Path
W, R, O = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3]); MAX = int(sys.argv[4] if len(sys.argv) > 4 else 90) * 2 ** 20; O.mkdir(parents=True, exist_ok=True)
def put(name, dirs):
    parts, cur, size = [], [], 0
    for d in dirs:
        s = sum(p.stat().st_size for p in d.rglob("*") if p.is_file())
        if cur and size + s > MAX: parts.append(cur); cur, size = [], 0
        cur.append(d); size += s
    parts.append(cur)
    for n, part in enumerate(parts, 1):
        z = O / (f"L78-03-{name}" + (f"-{n}of{len(parts)}" if len(parts) > 1 else "") + ".zip"); L = []
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as Z:
            for d in part:
                for p in sorted(d.rglob("*")):
                    if p.is_file(): b = p.read_bytes(); a = f"{d.parent.name}/{d.name}/{p.relative_to(d)}"; Z.writestr(a, b); L.append(f"{hashlib.sha256(b).hexdigest()}  {a}")
            Z.writestr("SHA256SUMS", "\n".join(L) + "\n"); ids = {d.name for d in part}; Z.writestr("assets.json", json.dumps([a for a in R["assets"] if a["id"] in ids], indent=1))
        with zipfile.ZipFile(z) as Z: assert Z.testzip() is None; ok = all(hashlib.sha256(Z.read(l[66:])).hexdigest() == l[:64] for l in L)
        print("ok  " if ok else "FAIL", z.name, len(part), "assets", len(L), "files", z.stat().st_size // 2 ** 20, "MB", flush=True)
A = [a for a in R["assets"] if a["folder"]]; loc = lambda a: next(p for r in ("enriched", "objects", "factory-out") for p in [W / r / a["folder"]] if (p / f"{a['id']}.json").exists())
root = {a["folder"]: loc(a) for a in A}; proto = [root[a["folder"]] for a in A if a["prototype"] and a["counted"]]; put("first-playable", proto)
rest = [root[a["folder"]] for a in A if root[a["folder"]] not in proto and "factory-out" not in root[a["folder"]].parts]; G = {}
NAME = {"prototype-village": "buildings", "prototype-resort": "buildings", "founding-residences": "residences", "sacred-masterworks": "sanctuaries", "sanctuary": "sanctuaries", "landmarks": "landmarks-and-estates", "original-estates": "landmarks-and-estates", "temple-of-resonance": "sanctuaries", "living-earth": "landscape", "landscape": "landscape", "plants": "landscape", "furniture": "furniture-instruments-portals", "instruments": "furniture-instruments-portals", "portals": "furniture-instruments-portals"}
for d in rest: G.setdefault(NAME.get(d.parent.name, d.parent.name), []).append(d)
for k, v in sorted(G.items()): put(k, v)
if (W / "unreal").exists(): put("webp-free-copies", [W / "unreal"])
