"""L60: estate drawing sets, production contracts for every authorised building type, reconciliation and handoff.

  python3 docs/master-plan/l60/build_all_l60.py [--pdf]

Inputs (pinned, unchanged): the L58 engine, the L59 extension and its package sources (phase1-massing-v46.json,
phase2-designs-v46.json, prototypes_l58.py, lodge_l59.py), estate_designs_v41.json, education-topics-v46.json.
Outputs under docs/master-plan/l60/:
  drawings/estates/<estate>/...           nine estate drawing sets (SVG, DXF, schedules, production-l59 + -l60 JSON, PDF)
  production/<package>/<type>/production-l60.json   38 L59 types (+ LG-R1) with the L60 extension (no redraw)
  index-l60.json, codex-handoff-l60.json (bm-arch-handoff/2, extension l60)
"""
from __future__ import annotations
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "l59")); sys.path.insert(0, str(HERE.parent / "l58"))
import engine_l60 as L  # noqa: E402
import estates_l60 as ES  # noqa: E402
import drawing_engine as E  # noqa: E402
import engine_l59 as X  # noqa: E402
import build_all_l59 as B59  # noqa: E402
import lodge_l59 as LG  # noqa: E402

MP = HERE.parent; ROOT = HERE.parents[2]


def slug(s): return s.split("/")[-1]


# ------------------------------------------------------------------ existing types (production only)
def overhang_alternative(m):
    """OH-R1: the eave overhang each failing type needs (L59 check), rounded up to 0.05 m, with the roof faces
    recomputed at that overhang. Composite roofs carry their own per-item overhang and are re-checked with it."""
    oc = X.overhang_check(m)
    if not oc: return None
    if m["roof"]["type"] == "composite":
        own = max((it.get("overhang", E.OVERHANG) for it in m["roof"]["items"] if it["type"] == "pyramid"), default=E.OVERHANG)
        return {"id": "OH-R1", "status": "check corrected", "drawn_overhang_m": own, "required_m": oc["required_overhang_m"], "ok_with_own_overhang": own >= oc["required_overhang_m"],
                "note": "L59 checked composite roofs against the 0.60 m default; this roof's own pyramid overhang is used instead"}
    if oc["ok"]: return None
    need = math.ceil(oc["required_overhang_m"] / 0.05 - 1e-9) * 0.05
    keep = E.OVERHANG; E.OVERHANG = need
    try: F = E.faces(m)
    finally: E.OVERHANG = keep
    return {"id": "OH-R1", "status": "proposed alternative (L60); V46 roof unchanged", "drawn_overhang_m": keep, "required_m": oc["required_overhang_m"], "proposed_m": round(need, 2),
            "window": oc["window"], "rule": oc["rule"], "roof_faces_alt": [{"kind": f["kind"], "pts3": [[round(c, 4) for c in p] for p in f["pts3"]]} for f in F if f["kind"] in ("roof", "porch")],
            "consequence": f"eave line moves {need - keep:.2f} m out on every side; fascia and gutter positions change; plan, walls and openings unchanged"}


LODGE_SERVICE = {"id": "LG-R1-SZ", "status": "proposed (L60) for L08 and the MEP consultant",
                 "rule": "every upper en-suite in LG-R1 that sits over a public room gets a 0.25 m raised service floor inside the bath outline (drain falls, trap access) and an acoustic ceiling below (STC 55 / IIC 55 objective)",
                 "z_m": {"raised_floor_top_above_upper_ffl": 0.25, "ceiling_drop_below_m": 0.3}}


def existing_types():
    """Every drawn L59 type with its instances (same grouping as build_all_l59), plus the lodge alternative."""
    out = []
    lodge_r1, _ = LG.model()
    for p, src in B59.packages():
        models = [(b["l58_model"] if "l58_model" in b else E.from_facility(b, p["id"]), src) for b in p.get("buildings", [])]
        if p["id"].endswith("c-retreat"): models.append((lodge_r1, "lodge_l59.py (LG-R1)"))
        types = {}
        for m, s in models:
            k = E.type_key(m)
            if k in types: types[k]["instances"].append(m["id"]); continue
            types[k] = {"model": m, "src": s, "instances": [m["id"]], "package": p["id"], "alt": "LG-R1" if m is lodge_r1 else None}
        out += list(types.values())
    return out


def build_existing(outdir):
    rows = []
    for t in existing_types():
        m = t["model"]; F = E.faces(m); sk = X.skylights(m, F); ents = X.entrances(m); furn, frep = L.furnish_l60(m)
        extra = {}
        oh = overhang_alternative(m)
        if oh: extra["overhang_alternative"] = oh
        if t["alt"] == "LG-R1":
            lr = json.loads((MP / "l59" / "lodge-r1-l59.json").read_text())
            extra["service_zones"] = dict(LODGE_SERVICE, baths=lr.get("upper_baths_over_public_rooms"))
        if m["id"].endswith("j-partner/hall"):
            extra["contract_partner_hall_stacked_doors"] = {"status": "proposed in L59 to L08; awaiting confirmation", "pairs": E.stacked_doors(m)}
        prod = L.production_l60(m, F, sk, ents, furn, t["instances"], t["alt"], extra)
        d = outdir / slug(t["package"]) / slug(m["id"]); d.mkdir(parents=True, exist_ok=True)
        (d / "production-l60.json").write_text(json.dumps(prod, indent=1))
        rows.append({"package": t["package"], "type": m["id"], "type_id": prod["identity"]["type_id"], "instances": t["instances"], "alternative": t["alt"],
                     "production": f"production/{slug(t['package'])}/{slug(m['id'])}/production-l60.json", "source": t["src"],
                     "stairs": len(prod["stairs"]), "furniture_items": len(prod["furniture_items"]), "anchors": len(prod["education_anchors"]),
                     "unreached": prod["navigation"]["unreached_from_main_entrance"], "overhang_alternative": (oh or {}).get("proposed_m") or (oh or {}).get("status"),
                     "stair_checks_ok": all(all(s["checks"].values()) for s in prod["stairs"])})
    return rows


# ------------------------------------------------------------------ estates (full drawing sets)
def build_estates(outdir, pdf):
    rows = []
    for e, m in ES.models():
        L.apply_solar_overhang(m)
        pkg = ES.base_package(e, m); pdir = outdir / slug(e["id"]); pdir.mkdir(parents=True, exist_ok=True)
        rec, prod = L.build(m, pdir / "house", ES.SRC, [m["id"]], extra={"estate": {"v41_id": e["id"], "founder_name": m["founder_name"], "v41_targets": m["v41_targets"],
                                                                                    "design_language": m["design_language"], "placement": "unassigned (D3 / D4; siting with L02)"}})
        sh, notes = E.landscape_sheet(pkg, None); (pdir / "L-101.svg").write_text(sh.svg(notes, ES.SRC))
        sheets = ["L-101.svg"] + [f"house/{s}" for s in rec["sheets"]]
        if pdf and shutil.which("rsvg-convert"):
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdir / f"{slug(e['id'])}-drawing-set-L60.pdf")] + [str(pdir / s) for s in sheets], check=True)
        sch = [r for r in m["rooms"] if r.get("schedule_m2")]
        rows.append({"estate": e["id"], "founder_name": m["founder_name"], "model": m["id"], "type_id": prod["identity"]["type_id"], "dir": f"drawings/estates/{slug(e['id'])}",
                     "sheets": sheets, "pdf": f"drawings/estates/{slug(e['id'])}/{slug(e['id'])}-drawing-set-L60.pdf" if pdf else None,
                     "levels": m["levels"], "rooms": len(m["rooms"]), "scheduled_rooms": len(sch), "doors": len(m["doors"]), "windows": len(m["windows"]),
                     "gross_m2": round(sum(E.area(r["poly"]) for r in m["rooms"] if r["kind"] != "void"), 1), "v41_target_m2": e["conceptual_dimensions"]["target_enclosed_m2"],
                     "l60_additions_m2": round(sum(E.area(r["poly"]) for r in m["rooms"] if r.get("l60_addition") and r["kind"] != "void"), 1),
                     "max_schedule_dev_pct": round(max(abs(E.area(r["poly"]) / r["schedule_m2"] - 1) for r in sch) * 100, 2),
                     "validation_errors": rec["validation"]["errors"], "door_errors": m.get("l60_door_errors", []), "skylights": len(rec["skylight_schedule"]),
                     "overhang_ok": (rec["overhang_check"] or {}).get("ok"), "furniture_items": len(prod["furniture_items"]), "stairs": len(prod["stairs"]),
                     "stair_checks_ok": all(all(s["checks"].values()) for s in prod["stairs"]), "unreached": prod["navigation"]["unreached_from_main_entrance"],
                     "top_m": m["ridge"], "deviations": m.get("deviations", [])})
    return rows


def handoff(est, ex):
    h59 = json.loads((MP / "l59" / "codex-handoff-l59.json").read_text())
    doc = {"schema": "bm-arch-handoff/2", "extension": "l60", "revision": "L60", "supersedes_for_l60": "codex-handoff-l59.json (kept unchanged; every /2 key below is carried)",
           "consumer": "L08 Codex (authoritative Blender production)", "integration_authority": "integration owner (per lemuria-life#33)",
           "do_not": h59["do_not"] + ["treat estate plan studies as founder-approved (D2 / D4 open)", "assign an estate to a twin slot or parcel (siting with L02, founder D3 / D4)",
                                      "apply OH-R1 overhangs without the founder's D-decision on alternatives"],
           "geometry_contract": dict(h59["geometry_contract"], file="production-l60.json per type (bm-arch-production/1 + extension l60; all L59 keys unchanged)",
                                     l60_additions={"identity": "type_id = bmt:<model id>@<type_key>; instances = stable building ids; alternative = LG-R1 | null",
                                                    "rooms": "id, name, kind, level, ffl_z_m, ceiling_z_m, area_m2, schedule_m2, l60_addition, use, finishes",
                                                    "stairs": "flights (outline, from/to, risers, riser_m, going_m, z0/z1), landings (outline, z), checks",
                                                    "furniture_items": "id room:kind:n, bbox_m | poly_m | c_m + r_m, z0_m..z1_m, material",
                                                    "education_anchors": "topic id (education-topics-v46.json), room or envelope, at_m (x, y, z)",
                                                    "transitions": "per exterior door: approach / landing / threshold / room points with z; canopy; plinth ramp",
                                                    "navigation": "rooms as nodes, doors as portals (z-filtered probe rule), stairs as rise edges; unreached list must be empty",
                                                    "review_views": "camera stations, local and glTF (x, z, -y); for L08 renders and Atlas view sets",
                                                    "roof assembly": "roof.type 'assembly': items pitched (gable / shed / butterfly / sawtooth), flat (planted), oculus; faces already in roof_faces"}),
           "contracts": h59["contracts"],
           "oak_alternatives_preserved": h59["oak_alternatives_preserved"],
           "estates": [{"estate": r["estate"], "founder_name": r["founder_name"], "type_id": r["type_id"], "production": f"{r['dir']}/house/production-l60.json",
                        "drawings": f"{r['dir']}/house/drawings.json", "status": "L60 plan study; D2 / D4 open"} for r in est],
           "types": [{k: r[k] for k in ("package", "type", "type_id", "instances", "alternative", "production")} for r in ex],
           "acceptance": h59["acceptance"] + ["every room in production-l60 rooms[] present as a floor at ffl_z_m with its id",
                                              "stair flights built from stairs[] with the riser count and going given; headroom >= 2.05 m",
                                              "navigation.unreached_from_main_entrance is empty for every type before a Worlds release",
                                              "furniture placed from furniture_items with z ranges; pools and plunges as recesses (negative z)"],
           "atlas_and_blender_access": {"atlas": "L08 adapter on production/atlas-review @ caec14e9 (bmprod atlas); L06 supplies review_views per type, runs nothing",
                                        "blender": "not run by the L06 lane (Codex owns Blender and the masters)"}}
    (HERE / "codex-handoff-l60.json").write_text(json.dumps(doc, indent=1))
    return doc


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pdf", action="store_true"); a = ap.parse_args()
    for d in (HERE / "drawings" / "estates", HERE / "production"):
        if d.exists(): shutil.rmtree(d)
    est = build_estates(HERE / "drawings" / "estates", a.pdf)
    ex = build_existing(HERE / "production")
    idx = {"schema": "bm-arch-drawings-index/1+l60", "revision": "L60", "estates": est, "existing_types": ex,
           "counts": {"estates_drawn": len(est), "existing_types": len(ex), "existing_instances": sum(len(r["instances"]) for r in ex),
                      "estate_sheets": sum(len(r["sheets"]) for r in est)}}
    (HERE / "index-l60.json").write_text(json.dumps(idx, indent=1))
    handoff(est, ex)
    bad = [(r["estate"], r["validation_errors"], r["door_errors"]) for r in est if r["validation_errors"] or r["door_errors"]]
    print(f"estates {len(est)} (sheets {idx['counts']['estate_sheets']}), existing types {len(ex)} / instances {idx['counts']['existing_instances']}, "
          f"validation failures {len(bad)}, unreached rooms {sum(len(r['unreached']) for r in est + ex)}")
    for x in bad: print("  FAIL", x)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
