"""L59: rebuild every L58 drawing package with the L59 engine extension, add the lodge en-suite alternative,
and write the Codex production handoff.

  python3 docs/master-plan/l59/build_all_l59.py [--pdf]

Inputs (pinned, unchanged): phase1-massing-v46.json, phase2-designs-v46.json, prototypes_l58.py, the L58 engine,
models/living-water/living-water.floors.json, oak-lineages-v46.json. Output: l59/drawings/ and codex-handoff-l59.json.
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE))
import drawing_engine as E, prototypes_l58 as PR  # noqa: E402
import engine_l59 as X, lodge_l59 as LG  # noqa: E402
import os
try:
    if os.environ.get("L59_NO_FURN"): raise ImportError
    import furniture_l59 as FL  # noqa: E402
    FURNISH = FL.furnish_l59
except Exception:                                   # pragma: no cover - furniture lane optional
    FL = None; FURNISH = None

MP = HERE.parent; ROOT = HERE.parents[2]


def slug(s): return s.split("/")[-1]


def packages():
    out = []
    for f, src in (("phase1-massing-v46.json", "phase1-massing-v46.json @ 9b17b42"), ("phase2-designs-v46.json", "phase2-designs-v46.json @ 9b17b42")):
        for p in json.loads((MP / f).read_text())["packages"]: out.append((p, src))
    for p in PR.packages(): out.append((p, "prototypes_l58.py (L58)"))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(HERE / "drawings" / "packages")); ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args(); out = Path(a.out)
    if out.exists(): shutil.rmtree(out)
    E.REV = X.REV
    index = {"schema": "bm-arch-drawings-index/1", "revision": X.REV, "furniture": "furniture_l59.furnish_l59" if FURNISH else "L58 engine furnish", "packages": []}
    lodge_r1, lodge_rec = LG.model()
    for p, src in packages():
        pdir = out / slug(p["id"]); types = {}
        entry = {"id": p["id"], "name": p.get("element_name") or p.get("name"), "phase": p.get("phase"), "source": src, "buildings": [], "sheets": []}
        models = [(b["l58_model"] if "l58_model" in b else E.from_facility(b, p["id"]), src) for b in p.get("buildings", [])]
        if p["id"].endswith("c-retreat"): models.append((lodge_r1, "lodge_l59.py: V46 lodge + en-suite carve (alternative LG-R1)"))
        for m, s in models:
            k = E.type_key(m)
            if k in types:
                types[k]["instances"].append(m["id"]); entry["buildings"].append({"id": m["id"], "drawn_as": types[k]["id"]}); continue
            rec = X.build(m, pdir / slug(m["id"]), s, FURNISH)
            types[k] = {"id": m["id"], "instances": [m["id"]]}
            entry["buildings"].append({"id": m["id"], "drawn_as": m["id"], "dir": f"{slug(p['id'])}/{slug(m['id'])}", "sheets": rec["sheets"],
                                       "total_rooms_m2": rec["areas"]["total_rooms_m2"], "validation_ok": rec["validation"]["ok"], "errors": rec["validation"]["errors"],
                                       "furniture": {k2: v for k2, v in rec["furniture_check"].items() if k2 != "rows"}, "skylights": len(rec["skylight_schedule"]),
                                       "entrances": len(rec["entrance_schedule"]), "overhang_ok": (rec["overhang_check"] or {}).get("ok"),
                                       "alternative": "LG-R1" if m is lodge_r1 else None})
        if p.get("buildings"):
            sh, notes = E.landscape_sheet(p, None); pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "L-101.svg").write_text(sh.svg(notes, src)); entry["sheets"].append("L-101.svg")
        entry["types"] = [{"drawn": v["id"], "count": len(v["instances"]), "instances": v["instances"]} for v in types.values()]
        index["packages"].append(entry)
        if a.pdf and p.get("buildings") and shutil.which("rsvg-convert"):
            svgs = [str(pdir / "L-101.svg")] + [str(pdir / bb["dir"].split("/")[-1] / sn) for bb in entry["buildings"] if "dir" in bb for sn in bb["sheets"]]
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdir / f"{slug(p['id'])}-drawing-set-{X.REV}.pdf")] + svgs, check=True)
            entry["pdf"] = f"{slug(p['id'])}/{slug(p['id'])}-drawing-set-{X.REV}.pdf"
    (out / "index.json").write_text(json.dumps(index, indent=1))
    (HERE / "lodge-r1-l59.json").write_text(json.dumps(lodge_rec, indent=1))
    handoff(index)
    bad = [(b["id"], b["errors"]) for e in index["packages"] for b in e["buildings"] if b.get("errors")]
    n = sum(1 for e in index["packages"] for b in e["buildings"] if "dir" in b)
    fur = [b["furniture"] for e in index["packages"] for b in e["buildings"] if "furniture" in b]
    print(f"packages {len(index['packages'])}, building types drawn {n}, buildings {sum(len(e['buildings']) for e in index['packages'])}, "
          f"furniture items {sum(f.get('items', 0) for f in fur)}, door-zone conflicts {sum(f.get('door_zone_conflicts', 0) for f in fur)}, "
          f"skylights {sum(b.get('skylights', 0) for e in index['packages'] for b in e['buildings'])}, validation failures {len(bad)}")
    for x in bad: print("  FAIL", x)
    return 1 if bad else 0


def handoff(index):
    """codex-handoff-l59.json: what L08 Codex rebuilds from, plus the two open contracts (Partner Hall, Living Water)."""
    lw = json.loads((ROOT / "models" / "living-water" / "living-water.floors.json").read_text())
    oak = json.loads((MP / "oak-lineages-v46.json").read_text())
    ph = json.loads((HERE / "drawings" / "packages" / "j-partner" / "hall" / "production-l59.json").read_text())
    types = [{"package": p["id"], "type": t["drawn"], "count": t["count"], "instances": t["instances"],
              "production": next((f"drawings/packages/{b['dir']}/production-l59.json" for b in p["buildings"] if b.get("dir") and b["id"] == t["drawn"]), None),
              "drawings": next((f"drawings/packages/{b['dir']}/drawings.json" for b in p["buildings"] if b.get("dir") and b["id"] == t["drawn"]), None),
              "alternative": next((b.get("alternative") for b in p["buildings"] if b["id"] == t["drawn"]), None)}
             for p in index["packages"] for t in p.get("types", [])]
    doc = {"schema": "bm-arch-handoff/2", "revision": X.REV, "consumer": "L08 Codex (authoritative Blender production)", "integration_authority": "integration owner (per lemuria-life#33)",
           "do_not": ["overwrite Codex's authoritative Blender masters or production/**", "treat any package as placed, approved or permitted",
                      "choose Oak R4 vs R10 (founder decision D1)", "replace the V46 lodge with LG-R1 (alternative pending founder choice)"],
           "geometry_contract": {
               "file": "production-l59.json per type (schema bm-arch-production/1)",
               "frame": "building local, metres, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y); not georeferenced",
               "floors": "floors[].rooms[].poly_m at ffl_z_m; slab of slab_thickness_m below; is_floor false for voids",
               "walls": "walls[] centreline a-b, z0_m..z1_m, thickness_m centred on the line; type exterior | interior | guard",
               "openings": "doors and windows: at_xy on the wall centreline, normal outward (doors: from between[0] to between[1]), width_m, z0_m..z1_m; skylights: c_xy, size_m, z_m on the roof plane",
               "roof": "roof_faces[].pts3 (planar polygons); composite roofs include oculus glazing faces",
               "ids": "room ids and door source_id values are the V46 ids unchanged; L59 additions are suffixed (-B, -E, 'a', 'b')",
               "materials": "materials.exterior_wall / roof / interior_wall / floor + spec[] (assembly, WUI)"},
           "contracts": {
               "partner_hall_stacked_doors": {
                   "building": "bm-program/j-partner/hall", "status": "proposed to L08 for confirmation",
                   "pairs": ph["stacked_doors"],
                   "rule": "A door-probe hit counts only if z_m <= probe_z <= z_m + clear_height_m of that door (z_m = level x floor_to_floor). Probes run at FFL + 0.3 / 1.0 / 1.7 m of each level.",
                   "acceptance": "with the rule, the V47-B cross-floor false hit is 0 and all 8 pairs resolve to their own level; plan geometry unchanged"},
               "living_water_floors": {"building": lw["id"], "status": "proposed to L08 and V34-B", "frame": lw["frame"], "floor_definitions": lw["floor_definitions"],
                                       "not_floor": lw["not_floor"], "total_floor_m2": lw["total_floor_m2"], "enclosed_area_m2": 0.0,
                                       "acceptance": lw["proposed_production_change"]["change"]}},
           "oak_alternatives_preserved": {"decision": "D1 (founder)", "note": "R4 and R10 are preserved untouched; neither is chosen or rebuilt here",
                                          "lineages": list(oak.get("lineages", {}).keys()) if isinstance(oak.get("lineages"), dict) else [l.get("id", "") for l in oak.get("lineages", [])],
                                          "preserve_whichever_is_chosen": oak.get("preserve_whichever_is_chosen")},
           "acceptance": ["bounds equal envelope W/D within 0.05 m (prototypes: polygon extents)", "every opening in production-l59.json present at its z range and clear size",
                          "room polygons enclose floor area within 0.5 % of area_m2", "door probes use the stacked-door rule above",
                          "bmprod floating / intersection checks: 0 unclassified rows", "route test from each entrance at 0.3 / 1.0 / 1.7 m"],
           "atlas_and_blender_access": {"atlas": "World Labs Atlas connector not attached to this session; no inspection run", "blender": "not run by the L06 lane (Codex owns Blender)"},
           "types": types}
    (HERE / "codex-handoff-l59.json").write_text(json.dumps(doc, indent=1))


if __name__ == "__main__":
    sys.exit(main())
