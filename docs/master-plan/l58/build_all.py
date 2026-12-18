"""L58: build drawing sets for every independently authorised concept package.

  python3 docs/master-plan/l58/build_all.py [--out DIR] [--pdf]

Sources (pinned, unchanged): phase1-massing-v46.json, phase2-designs-v46.json (V46 9b17b42) and the L58
geometric prototypes (prototypes_l58.py). Output: per package a folder of building drawing sets
(SVG sheets, model.dxf, drawings.json, schedule CSVs), a landscape sheet, and with --pdf one bound PDF.
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drawing_engine as E  # noqa: E402
import prototypes_l58 as PR  # noqa: E402

MP = HERE.parent


def slug(s): return s.split("/")[-1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(HERE / "drawings")); ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args(); out = Path(a.out)
    if out.exists(): shutil.rmtree(out)
    pkgs = []
    for f, src in (("phase1-massing-v46.json", "phase1-massing-v46.json @ 9b17b42"), ("phase2-designs-v46.json", "phase2-designs-v46.json @ 9b17b42")):
        for p in json.loads((MP / f).read_text())["packages"]: pkgs.append((p, src))
    for p in PR.packages(): pkgs.append((p, "prototypes_l58.py (L58)"))
    index = {"schema": "bm-arch-drawings-index/1", "revision": E.REV, "packages": []}
    for p, src in pkgs:
        pdir = out / slug(p["id"]); types = {}; entry = {"id": p["id"], "name": p.get("element_name") or p.get("name"), "phase": p.get("phase"), "source": src, "buildings": [], "sheets": []}
        for b in p.get("buildings", []):
            m = b["l58_model"] if "l58_model" in b else E.from_facility(b, p["id"])
            k = E.type_key(m)
            if k in types:
                types[k]["instances"].append(m["id"]); entry["buildings"].append({"id": m["id"], "drawn_as": types[k]["id"]}); continue
            rec = E.build(m, pdir / slug(m["id"]), src)
            types[k] = {"id": m["id"], "instances": [m["id"]]}
            entry["buildings"].append({"id": m["id"], "drawn_as": m["id"], "dir": f"{slug(p['id'])}/{slug(m['id'])}", "sheets": rec["sheets"],
                                       "total_rooms_m2": rec["areas"]["total_rooms_m2"], "validation_ok": rec["validation"]["ok"], "errors": rec["validation"]["errors"],
                                       "furniture": rec["furniture_check"]})
        if p.get("buildings"):
            sh, notes = E.landscape_sheet(p, None); pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "L-101.svg").write_text(sh.svg(notes, src)); entry["sheets"].append("L-101.svg")
        entry["types"] = [{"drawn": v["id"], "count": len(v["instances"]), "instances": v["instances"]} for v in types.values()]
        index["packages"].append(entry)
        if a.pdf and p.get("buildings") and shutil.which("rsvg-convert"):
            svgs = [str(pdir / "L-101.svg")] + [str(pdir / bb["dir"].split("/")[-1] / s) for bb in entry["buildings"] if "dir" in bb for s in bb["sheets"]]
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdir / f"{slug(p['id'])}-drawing-set-{E.REV}.pdf")] + svgs, check=True)
            entry["pdf"] = f"{slug(p['id'])}/{slug(p['id'])}-drawing-set-{E.REV}.pdf"
    (out / "index.json").write_text(json.dumps(index, indent=1))
    lang = dict(E.G.LANGUAGE); lang["south_overhang_examples"] = {f"window_{h}m": E.G.south_overhang(h) for h in (1.5, 2.1, 2.4)}
    lang["constructions"] = {"vesica_r2.4": {k: v for k, v in E.G.vesica((0, 0), 2.4).items() if k != "primitives"},
                             "seed_of_life_r2.4_centres": E.G.seed_of_life((0, 0), 2.4)["centres"], "octagon_from_14.49m_square": {k: v for k, v in E.G.octagon_from_square((0, 0), 14.4853).items() if k != "pts"},
                             "fibonacci_dimensions_m": E.G.fib_dims(), "phi_series_from_4.8m": E.G.phi_series(4.8)}
    (HERE.parents[2] / "models" / "lemuria-language" / "lemuria-language.json").write_text(json.dumps(lang, indent=1))
    handoff = {"schema": "bm-arch-handoff/1+l58", "revision": E.REV, "consumer": "L08 Codex (authoritative Blender production)", "do_not": ["overwrite production masters", "treat any package as placed or approved"],
               "build_rules": ["Rebuild each type from drawings/<pkg>/<type>/drawings.json: walls_by_level (centrelines, thickness_m), room_schedule, door_schedule (at_xy, z_m, normal, clear sizes), window_schedule (z_sill_m, head), envelope.roof.",
                               "Instances: index.json packages[].types[].instances share one type; place by package_position.",
                               "Prototypes (bm-l58/*) carry polygon rooms and a composite roof (pyramids with oculus, bands, flat); geometry parameters are in drawings.json.geometry.",
                               "Frame: building local, m, Z up, front -Y; glTF (x, z, -y). Not georeferenced."],
               "acceptance": ["bounds equal envelope W/D within 0.05 m (prototypes: polygon extents)", "every door in door_schedule present with clear width >= clear_width_m at z_m",
                              "door probes filtered by z (stacked_doors lists same-xy doors on different levels)", "bmprod floating / intersection checks: 0 unclassified rows", "route test from each experience entrance at 0.3 / 1.0 / 1.7 m"],
               "types": [{"package": p["id"], "type": t["drawn"], "count": t["count"], "instances": t["instances"]} for p in index["packages"] for t in p.get("types", [])]}
    (HERE / "codex-handoff-l58.json").write_text(json.dumps(handoff, indent=1))
    bad = [(b["id"], b["errors"]) for e in index["packages"] for b in e["buildings"] if b.get("errors")]
    n = sum(1 for e in index["packages"] for b in e["buildings"] if "dir" in b)
    print(f"packages {len(index['packages'])}, building types drawn {n}, buildings {sum(len(e['buildings']) for e in index['packages'])}, validation failures {len(bad)}")
    for x in bad: print("  FAIL", x)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
