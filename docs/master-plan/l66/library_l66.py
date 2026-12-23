"""L66: writes library/library.v1.json, the shared versioned index of every delivered file (hash, bytes, role, readers), and
library/lemuria-signature-estate.placement.json. Usage: python library_l66.py DELIVERY_ROOT   (needs no Blender)"""
import hashlib
import json
import sys
from pathlib import Path

HERE, KEY = Path(__file__).resolve().parent, "lemuria-signature-estate"
L61 = HERE.parent / f"l61/production/{KEY}/production-l61.json"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(root):
    root, d = Path(root), json.loads(L61.read_text())
    dev = json.loads((HERE / "design-development-l66.json").read_text())
    pack = json.loads((HERE / "library/pack.json").read_text())["architecture"]["assets"][0]
    role = lambda p: {"blend": "editable-master", "mp4": "film", "pdf": "drawing-set", "svg": "drawing"}.get(p.suffix[1:]) or (
        {f"{KEY}.glb": "runtime-lod-0", f"{KEY}-mobile.glb": "runtime-lod-1", f"{KEY}-textured.glb": "runtime-textured", f"{KEY}-collision.glb": "runtime-collision", "navigation.json": "runtime-navigation"}.get(p.name)
        or ("still" if p.parent.name == "stills" and p.suffix == ".png" else None))
    files = []
    for p in sorted(root.rglob("*")):
        r = role(p) if p.is_file() else None
        if r and "frames" not in p.parts:
            row = {"role": r, "path": str(p.relative_to(root)), "bytes": p.stat().st_size, "sha256": sha(p)}
            if r == "still":
                m = json.loads(p.with_suffix(".json").read_text())
                assert m["sha256"] == row["sha256"]
                row |= {k: m[k] for k in ("resolution", "samples_max", "light", "camera", "master_sha256")}
            files.append(row)
    asset = {"id": KEY, "name": "Lemuria Signature Estate", "version": "1.0.0", "identity": d["id"],
             "class": "reconstruction", "class_note": "Rebuilt from the founder-approved L60/L61 drawings. It is not the L08 original: no original .blend, GLB or render of this estate has been found.",
             "new_in_l66": [a["what"] for a in dev["added"]], "changed_from_drawings": dev["changed_from_drawings"], "status": dev["status"],
             "source": {"drawing_contract": f"docs/master-plan/l61/production/{KEY}/production-l61.json", "sha256": sha(L61)},
             "readers": {"black-mountain-spatial": "library/pack.json is a study pack in the contract of twin/asset-preflight.mjs; the files copy to models/study-packs/models/<id>/",
                         "lemuria-worlds": "same GLBs through GLTFLoader (Y up, metres, front +Z); collision and navigation.json carry floors, walls and one anchor per room. Generate or fetch at build time: that repository takes no binaries"},
             "storage": {"in_git": "library/lemuria-signature-estate/ holds lod-0, lod-1, collision and navigation; drawings/ the PDF set; renders/ review JPGs",
                         "not_in_git": "the .blend master, textured GLB, 4K PNG stills and film (production/INTEGRATION.md keeps private binaries out). They go to the owner and must match these hashes. The master rebuilds with one command, see README-L66.md",
                         "fetch_for_worlds": "https://raw.githubusercontent.com/SacredRebel/black-mountain-spatial/<commit>/docs/master-plan/l66/library/lemuria-signature-estate/<file>, pinned to a commit and checked against sha256 at build time"}, "files": files}
    (HERE / "library/library.v1.json").write_text(json.dumps({"schema": "lemuria-asset-library/1", "revision": "L66", "frame": "glTF Y up, metres, building-local; finished floor y = 0; front +Z", "assets": [asset]}, indent=1) + "\n")
    v = dev["view_context"]
    x, y = [q for l in pack["lods"][:1] for q in (l["bounds"]["min"][0], l["bounds"]["max"][0])], [q for l in pack["lods"][:1] for q in (l["bounds"]["min"][2], l["bounds"]["max"][2])]
    (HERE / f"library/{KEY}.placement.json").write_text(json.dumps({"schema": "bm-l66-placement/1", "id": KEY, "placement": None, "authority": "proposal",
        "why_not_placed": "D3 (site) and D4 (ranch programme) are open decisions of the owner. Nothing in L66 writes to twin/data or to Lemuria Worlds.",
        "candidate": {"frame": "twin frame, metres (same as twin/data/placements.json)", "x": v["x"], "y": v["y"], "rot": v["rot"], "floor_datum_m": v["datum_m"], "use": "view context of the L66 renders only",
                      "screen": {"tool": "site_signature.mjs", "ground_fall_m": 3.9, "steepest_pct": 19, "nearest_twin_building_m": 604, "nearest_other_concept_m": 278, "mapped_archaeologically_sensitive": False, "note": "desk screen on mapped data; not a survey, geotechnical, cultural or biological clearance"}},
        "footprint_with_landscape_m": {"x": [round(q, 2) for q in x], "y": [round(-q, 2) for q in y][::-1]}, "to_place": "set x, y, rot and the floor datum, then world = place(local) as in localToPack() of twin/asset-preflight.mjs"}, indent=1) + "\n")
    print(len(files), "files indexed")


if __name__ == "__main__":
    main(sys.argv[1])
