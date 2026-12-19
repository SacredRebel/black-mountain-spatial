"""L59 Lemuria language -> components register, and the L-501 arrival-court detail.

Reads the L59 drawing records (drawings/packages/**/drawings.json) and states, per principle, the rule, the building
component it sets, and the buildings where the L59 drawings actually apply it ("applied") versus where it is only a
proposal ("proposed"). No energetic, healing or medical effect is claimed for any geometry.

  python3 docs/master-plan/l59/language_l59.py    (after build_all_l59.py)
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58"))
import drawing_engine as E  # noqa: E402
G = E.G
E.REV = "L59"


def records():
    return [json.loads(p.read_text()) for p in sorted((HERE / "drawings" / "packages").glob("*/*/drawings.json"))]


def register():
    R = records(); ids = lambda f: sorted(r["id"] for r in R if f(r))
    mod = {r["id"]: next(c for c in r["geometry_components"]["components"] if c["principle"].startswith("Fibonacci"))["value"]["room_dims_on_module_pct"] for r in R}
    over = [r["overhang_check"] for r in R if r.get("overhang_check")]
    rows = [
        {"principle": "Fibonacci module", "rule": "0.6 m x (1, 2, 3, 5, 8, 13, 21, 34) = 0.6 / 1.2 / 1.8 / 3.0 / 4.8 / 7.8 / 12.6 / 20.4 m",
         "components": ["skylight openings 1.2 x 1.2 / 1.2 x 1.8 / 1.8 x 1.8 m", "skylight grid 4.8 m", "canopy overhang 0.6 m each side of the door", "canopy depth 1.2 / 1.8 m",
                        "structural grid 4.8 / 7.8 m (structure concept)", "arrival-court rings 3.0 / 4.8 / 7.8 / 12.6 m", "prototype plans (hexagon side 4.8 m, octagon)"],
         "applied_in": ids(lambda r: r["skylight_schedule"] or r["entrance_schedule"]),
         "measured": {"v46_room_dims_on_module_pct_median": sorted(mod.values())[len(mod) // 2], "note": "V46 room dimensions are carried unchanged; conformance is reported, not imposed (changing them would break the V46 ids/areas contract)"},
         "status": "applied to L59 components; proposed for the next V46 revision of room grids"},
        {"principle": "Harmonic / golden proportion", "rule": "envelope and room ratios tested against 1:1, 1:sqrt2, 2:3, 1:phi, 1:sqrt3, 1:2; golden cuts as regulating lines",
         "components": ["envelope proportion", "partition positions on golden cuts (A-5xx overlays)"], "applied_in": ids(lambda r: True), "status": "descriptive overlay on every plan"},
        {"principle": "Vesica piscis", "rule": "arc radius = span (the generating radius of the vesica on that span); rise = r - sqrt(r^2 - (span/2)^2) = 0.134 x span",
         "components": ["entrance transoms (A-602)", "lodge LG-R1 key archways 1.5 m (rise 0.20 m)", "meditation pavilion gateway lens 2.4 x 4.16 m (L58)"],
         "applied_in": ids(lambda r: any(e["transom"]["fits"] for e in r["entrance_schedule"])), "status": "applied"},
        {"principle": "Seed / Flower of Life", "rule": "7 (seed) or 19 (flower) circles of equal radius on a hexagonal lattice",
         "components": ["healing cluster plan: 7 treatment rooms on seed-of-life centres (L58)", "proposed: courtyard paving joints and ember-resistant screen perforation pattern (not drawn)"],
         "applied_in": ids(lambda r: "healing" in r["id"] and "l58" in r["id"]), "status": "applied in plan; paving / screen use proposed"},
        {"principle": "Mandala", "rule": "concentric Fibonacci rings + 8 spokes + 6 vesica petals",
         "components": ["arrival courts on every package L-101", "L-501 detail: paving bands, falls, planting and Zone 0 rules"], "applied_in": ["all packages (L-101)"], "status": "applied"},
        {"principle": "Hexagonal form", "rule": "regular hexagon, side = circumradius = 4.8 m", "components": ["meditation pavilion plan, roof pyramid and seating rings"], "applied_in": ids(lambda r: "meditation" in r["id"]), "status": "applied (study)"},
        {"principle": "Octagonal form", "rule": "octagon cut from a square: side = s / (1 + sqrt2)", "components": ["council house plan, two exits >= half the diagonal apart"], "applied_in": ids(lambda r: "council" in r["id"]), "status": "applied (study)"},
        {"principle": "Solar orientation (34.45 deg N)", "rule": "noon altitude 79.0 deg (summer) / 55.6 (equinox) / 32.1 (winter); overhang shades the window at summer noon and admits winter noon",
         "components": ["eave overhang depth (A-601 per type)", "PV roof faces (services)", "equator-facing glazing once placed"],
         "applied_in": ids(lambda r: bool(r.get("overhang_check"))),
         "measured": {"types_checked": len(over), "overhang_ok": sum(1 for o in over if o["ok"]), "deepen": sorted({(round(o["required_overhang_m"], 2)) for o in over if not o["ok"]})},
         "status": "checked per type; types needing a deeper overhang are listed in their drawings.json"},
    ]
    return {"schema": "bm-language-components/1", "revision": "L59", "claims_policy": "proportion and solar geometry only; no energetic, healing or medical effect is claimed", "principles": rows}


def arrival_court_sheet():
    fake = {"name": "Arrival court (typical, all packages)", "id": "bm-l59/arrival-court"}
    sh = E.Sheet("L-501 Arrival-court mandala: paving, falls, planting and access", "L-501", fake)
    radii = [3.0, 4.8, 7.8, 12.6]; sh.fit(-16, -16, 16, 15)
    bands = [(12.6, "#e3ddd0", "decomposed granite, stabilised (permeable)"), (7.8, "#d9d2c6", "local stone setts on sand (permeable)"),
             (4.8, "#cfc5b3", "stone paving, honed (accessible <= 2 % cross fall)"), (3.0, "#eaf0de", "low native planting, irrigated")]
    for r, col, _ in bands: sh.circle((0, 0), r, fill=col, stroke="#8a8172", sw=0.2)
    md = G.mandala((0, 0), radii, 8, petals=6)
    for p in md["primitives"]: sh.prim(p, stroke="#c08a1e", sw=0.22)
    for k in range(8):
        a = math.radians(22.5 + 45 * k); sh.line((3.0 * math.cos(a), 3.0 * math.sin(a)), (12.6 * math.cos(a), 12.6 * math.sin(a)), stroke="#3c6e74", sw=0.18, dash="0.6,0.6")
    sh.text((0, 13.4), "fall 1.5 % outward to a planted swale beyond r 12.6 (blue dashed: joint / drain lines between spokes)", size=1.7, fill="#3c6e74")
    for r in radii: sh.dim((0, 0), (r, 0), -0.8 - radii.index(r) * 0.9, label=f"r {r:.1f}")
    sh.poly([(-0.9, -16), (0.9, -16), (0.9, -12.6), (-0.9, -12.6)], fill="#d8cde8", stroke="#7b5ea7", sw=0.2)
    sh.text((1.2, -14.5), "accessible route 1.8 m, <= 5 % running, <= 2 % cross", size=1.7, anchor="start", fill="#7b5ea7")
    for i, (r, col, lab) in enumerate(bands): sh.text((-15.5, 14 - i * 1.2), f"r <= {r:.1f} m: {lab}", size=1.7, anchor="start")
    return sh, ["Rings on the Fibonacci radii 3.0 / 4.8 / 7.8 / 12.6 m, 8 spokes, 6 vesica petals (gold); all surfaces non-combustible or irrigated low planting (Zone 0 / 1 compatible).",
                "Outer ring 25.2 m across: confirm against the VCFD turnaround standard at placement (not verified; see L59-D11).",
                "Seating walls of local stone may follow the 4.8 m ring; oak drip lines and grades override the geometry at placement.",
                "Landscape concept only; civil, drainage and fire-access design by licensed professionals."]


def main():
    reg = register(); (HERE / "language-components-l59.json").write_text(json.dumps(reg, indent=1))
    out = HERE / "drawings" / "landscape"; out.mkdir(parents=True, exist_ok=True)
    sh, notes = arrival_court_sheet(); (out / "L-501.svg").write_text(sh.svg(notes, "language_l59.py"))
    print(f"principles {len(reg['principles'])}; L-501 written")


if __name__ == "__main__":
    main()
