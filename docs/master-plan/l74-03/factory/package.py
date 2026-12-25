"""Zips with a hash list.  python package.py FACTORY_OUT INGEST_OUT TEX REGISTRY CINEMATIC DEST"""
import hashlib, json, sys, zipfile
from pathlib import Path
fo, io, tex, reg, cine, dest = map(Path, sys.argv[1:7]); dest.mkdir(parents=True, exist_ok=True); here = Path(__file__).resolve().parent; PRI = ("village", "sanctuary", "signature-estate"); LIM = 95e6; made = []
def pack(name, items):
    part, size, z, seen = 1, 0, None, []; items = sorted(items, key=lambda i: i[1]); total = sum(p.stat().st_size for p, _ in items)
    def opened(): return zipfile.ZipFile(dest / (f"{name}-{part}.zip" if total > LIM else f"{name}.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=5)
    z = opened()
    for p, a in items:
        n = p.stat().st_size
        if size and size + n > LIM: z.close(); made.append(Path(z.filename)); part += 1; size = 0; z = opened()
        z.write(p, a, zipfile.ZIP_STORED if p.suffix in (".webp", ".jpg", ".blend", ".glb") and n > 3e6 or p.suffix in (".webp", ".jpg") else None); size += n
    z.close(); made.append(Path(z.filename))
A = [p for p in fo.glob("*/*/*") if p.parent.parent.name != "logs"]; rel = lambda p, r: str(p.relative_to(r))
pack("L74-03-code-and-registry", [(p, "factory/" + p.name) for p in here.glob("*.py")] + [(p, p.name) for p in here.parent.glob("*.md")] + [(p, "registry/" + p.name) for p in reg.glob("*")])
pack("L74-03-runtime", [(p, "assets/" + rel(p, fo)) for p in A if p.suffix == ".json" or p.suffix == ".webp" or p.suffix == ".glb" and not p.name.endswith("-hero.glb")])
pack("L74-03-masters", [(p, "assets/" + rel(p, fo)) for p in A if p.suffix == ".blend"])
pack("L74-03-textures", [(p, "tex/" + rel(p, tex)) for p in tex.rglob("*") if p.is_file() and ("_8k" not in p.name)])
pack("L74-03-hero-priority", [(p, "assets/" + rel(p, fo)) for p in A if p.name.endswith("-hero.glb") and p.parent.parent.name in PRI])
pack("L74-03-hero-other", [(p, "assets/" + rel(p, fo)) for p in A if p.name.endswith("-hero.glb") and p.parent.parent.name not in PRI])
pack("L74-03-cinematic", [(p, "cinematic/" + p.name) for p in cine.glob("*.webp")])
if any(io.glob("*/*/*")): pack("L74-03-existing-models-as-blender", [(p, "existing/" + rel(p, io)) for p in io.glob("*/*/*") if "signature-1.2.0" not in str(p)])
(dest / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in made)); print("\n".join(f"{p.stat().st_size / 1e6:8.1f} MB {p.name}" for p in made))
