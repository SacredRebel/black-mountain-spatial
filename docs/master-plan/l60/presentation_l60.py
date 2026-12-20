"""L60 P6: master presentation sheets for the founding estate collection (drawings, not renders).

  python3 docs/master-plan/l60/presentation_l60.py [--pdf]      (after build_all_l60.py)

E-001  the nine estate ground plans at one scale, furnished (collection comparison)
E-002  the nine axonometrics at one scale (computed line drawings)
E-003  schedule board: gross area vs V41 target, height vs the OS standard, entrances, open decisions
and, with --pdf, ESTATES-L60-presentation.pdf binding E-001..E-003 with each estate's axonometric, furnished plans,
front elevation, long section, wall-section and entrance details. Actual renders are L08's (Blender); camera
stations for them are in each production-l60.json `review_views`.
"""
from __future__ import annotations
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "l58"))
import engine_l60 as L  # noqa: E402
import estates_l60 as ES  # noqa: E402
import drawing_engine as E  # noqa: E402

E.REV = "L60"
FAKE = {"name": "Founding estate collection (L60 plan studies)", "id": "bm-l60/estates"}


def grid(models, cell_w, cell_h, cols=3):
    for k, (e, m) in enumerate(models):
        yield e, m, (k % cols) * cell_w, -(k // cols) * cell_h


def plans_sheet(models):
    cw = max(m["W"] for _, m in models) + 14; ch = max(m["D"] for _, m in models) + 16
    sh = E.Sheet("Founding estates: ground-floor plans at one scale (furnished)", "E-001", FAKE)
    sh.fit(-cw / 2, -2.5 * ch, 2.5 * cw, ch / 2)
    for e, m, ox, oy in grid(models, cw, ch):
        furn, _ = L.furnish_l60(m)
        for r in E.level_rooms(m, 0):
            sh.poly([(x + ox, y + oy) for x, y in r["poly"]], fill=E.KIND_FILL.get(r["kind"], "#eee"), stroke="#555", sw=0.12)
            for it in furn.get(r["id"], []):
                if "bb" in it: a, b, c, d = it["bb"]; sh.poly([(a + ox, b + oy), (c + ox, b + oy), (c + ox, d + oy), (a + ox, d + oy)], fill="#fff", stroke="#9a9182", sw=0.06)
                elif "poly" in it: sh.poly([(x + ox, y + oy) for x, y in it["poly"]], fill="#fff", stroke="#9a9182", sw=0.06)
        for w in E.walls(m, 0):
            sh.line((w["a"][0] + ox, w["a"][1] + oy), (w["b"][0] + ox, w["b"][1] + oy), stroke="#222", sw=0.35 if w["ext"] else 0.15)
        for d in [d for d in m["doors"] if d["level"] == 0 and d["between"][1].startswith("ext:") and "main" in d.get("note", "")]:
            sh.circle((d["at"][0] + ox, d["at"][1] + oy), 0.6, fill="#b5452a", stroke="#b5452a")
        sh.text((ox, oy - m["D"] / 2 - 4), m["founder_name"].split(" (")[0] if "Ceremonial" in m["founder_name"] else m["name"], size=2.4, weight="bold")
        g = sum(E.area(r["poly"]) for r in m["rooms"] if r["kind"] != "void")
        sh.text((ox, oy - m["D"] / 2 - 6.6), f"{m['design_language']['typology']} · {g:.0f} m² · {m['levels']} level{'s' if m['levels'] > 1 else ''} · top +{m['ridge']:.1f} m", size=1.7)
    return sh, ["Same scale for all nine; front (-Y) down; red dot: main entrance. Furniture is indicative layout, not specification.",
                "Oak Sanctuary (flagship) is not shown: lineage decision D1 is open and Codex owns its masters.",
                "Ceremonial Axis = V41 Lemuria Signature Estate (L60-D13). Plan studies only: D2 / D3 / D4 open; nothing placed or approved."]


def axon_sheet(models):
    a = math.radians(30)
    def pr(p, ox, oy): x, y, z = p; return (x * math.cos(a) - y * math.cos(a) + ox, (x + y) * math.sin(a) * 0.5 + z + oy)
    cw = max(m["W"] + m["D"] for _, m in models) * math.cos(a) + 6; ch = max((m["W"] + m["D"]) * 0.25 + m["ridge"] for _, m in models) + 10
    sh = E.Sheet("Founding estates: axonometrics at one scale (line drawings computed from the plan models)", "E-002", FAKE)
    sh.fit(-cw / 2, -2.5 * ch, 2.5 * cw, ch / 2)
    for e, m, ox, oy in grid(models, cw, ch):
        keep = E.OVERHANG
        if m.get("overhang_m"): E.OVERHANG = m["overhang_m"]
        try: F = [f for f in E.faces(m) if f["kind"] in ("wall", "roof", "glass", "door", "porch", "post", "greenhouse")]
        finally: E.OVERHANG = keep
        for f in sorted(F, key=lambda f: -(sum(p[0] + p[1] for p in f["pts3"]) / len(f["pts3"]))):
            sh.poly([pr(p, ox, oy) for p in f["pts3"]], fill=E.FACE_FILL.get(f["kind"], "#ddd"), stroke="#333", sw=0.08)
        sh.text((ox, oy - (m["W"] + m["D"]) * 0.25 - 4), m["name"], size=2.2, weight="bold")
    return sh, ["Painter-ordered parallel projections of the same faces as the elevations and sections. Not renders: L08 renders in Blender from review_views.",
                "Pavilion rotations (Forest), plinths (Aqua) and earth-sheltering (Earth) are shown in the building frame; grading is set at placement."]


def board_sheet(models, idx, dec):
    sh = E.Sheet("Founding estates: schedule board and open decisions", "E-003", FAKE)
    sh.fit(0, -120, 380, 0)
    rows = [("Estate", "Gross m² (V41)", "Top above grade", "OS height", "Doors / windows", "Skylights", "Furniture", "Open")]
    hs = {h["estate"]: h for h in next(d for d in dec["decisions"] if d["id"] == "L60-D14")["heights"]}
    for r in idx["estates"]:
        k = r["estate"].split("/")[-1]; h = hs[k]
        rows.append((r["founder_name"].split(" (")[0] if "Ceremonial" in r["founder_name"] else r["founder_name"], f"{r['gross_m2']:.0f} ({r['v41_target_m2']})", f"{h['top_above_grade_m']:.2f} m ({h['top_ft']} ft)",
                     "25 ft" if h["top_above_grade_m"] <= 7.62 else "35 ft exc.", f"{r['doors']} / {r['windows']}", str(r["skylights"]), str(r["furniture_items"]),
                     "D2 D4" + (" D14" if h["top_above_grade_m"] > 7.62 else "") + {"mountain-panorama": " D16", "forest-sanctuary": " D17", "aqua-sanctuary": " D18", "earth-sanctuary": " D19",
                                                                                   "golden-solar-estate": " D20", "lemuria-signature-estate": " D13"}.get(k, "")))
    xs = [0, 70, 120, 170, 210, 255, 285, 320]
    for i, row in enumerate(rows):
        y = -8 - i * 9
        for x, cell in zip(xs, row): sh.text((x + 2, y), cell, size=2.3, anchor="start", weight="bold" if i == 0 else "normal")
        sh.line((0, y - 3), (380, y - 3), stroke="#bbb", sw=0.1)
    return sh, ["Source: index-l60.json and decisions-l60.json (generated). Heights include the Aqua 1.2 m plinth.",
                "OS height: 25 ft principal; 35 ft with >= 15 ft side setbacks (l58 regulatory matrix, not legal advice).",
                "Every estate: unassigned; candidate twin slots b001-b010 listed in review-l60.json for D3 / D4 with L02."]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pdf", action="store_true"); a = ap.parse_args()
    out = HERE / "drawings" / "presentation"; out.mkdir(parents=True, exist_ok=True)
    models = ES.models()
    for _, m in models: L.apply_solar_overhang(m)
    idx = json.loads((HERE / "index-l60.json").read_text()); dec = json.loads((HERE / "decisions-l60.json").read_text())
    files = []
    for fn, args in ((plans_sheet, (models,)), (axon_sheet, (models,)), (board_sheet, (models, idx, dec))):
        sh, notes = fn(*args); p = out / f"{sh.number}.svg"; p.write_text(sh.svg(notes, "L60 presentation (generated)")); files.append(p)
    if a.pdf and shutil.which("rsvg-convert"):
        sel = ["A-050", "A-100", "A-101", "A-301", "A-401", "A-601", "A-602"]
        pages = [str(p) for p in files]
        for r in idx["estates"]:
            for s in sel:
                f = HERE / r["dir"] / "house" / f"{s}.svg"
                if f.exists(): pages.append(str(f))
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out / "ESTATES-L60-presentation.pdf")] + pages, check=True)
        print(f"presentation pages {len(pages)}")


if __name__ == "__main__":
    main()
