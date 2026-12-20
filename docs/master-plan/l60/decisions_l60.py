"""L60 P7: founder decision register D1-D20 with specific alternatives and consequences.

  python3 docs/master-plan/l60/decisions_l60.py      (after build_all_l60.py)

D1-D12 are carried from decisions-l59.json unchanged in substance, with an `l60` note where L60 work changes the
facts. D13-D20 are new. Founder vision and the currently permissible track are kept side by side; nothing is
reduced, chosen or approved here. Heights use the OS standards in regulatory-matrix-l58.json (25 ft principal;
35 ft with >= 15 ft side setbacks; 15 ft accessory). Not legal advice; county planning and VCFD confirm.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; MP = HERE.parent
FT25, FT35 = 7.62, 10.668


def main():
    d59 = json.loads((MP / "l59" / "decisions-l59.json").read_text())
    idx = json.loads((HERE / "index-l60.json").read_text())
    est = {r["estate"].split("/")[-1]: r for r in idx["estates"]}
    ex = {r["type"]: r for r in idx["existing_types"]}
    plinth = {"aqua-sanctuary": 1.2}
    heights = []
    for k, r in est.items():
        top = round(r["top_m"] + plinth.get(k, 0.0), 2)
        heights.append({"estate": k, "founder_name": r["founder_name"], "top_above_grade_m": top, "top_ft": round(top / 0.3048, 1),
                        "status": "within 25 ft" if top <= FT25 else "needs the 35 ft exception (>= 15 ft side setbacks)" if top <= FT35 else "exceeds 35 ft"})
    l60 = {
        "D1": "L60 does not redraw Oak. Whichever line the founder chooses, the L60 engine can draw it from the chosen source in one pass (rooms, doors, stairs, furniture, production-l60) without touching Codex's masters.",
        "D2": "All nine non-Oak estates now have L60 plan studies (plans, furnished plans, roof, four elevations, two sections, wall and entrance details, axonometric). Review can be on drawings, not massing.",
        "D3": "Ten = Oak + the nine L60 studies. The twin has ten estate_home placeholder slots (b001-b010) in territory A; none is assigned.",
        "D4": "Ranking inputs per estate are in DECISIONS-L60.md table E (gross area, height, entrances, deviations).",
        "D9": "L60 corrects the L59 overhang check for the council house: its own pyramid overhang (1.2 m) satisfies the solar rule.",
    }
    carried = []
    for d in d59["decisions"]:
        x = dict(d)
        if d["id"] in l60: x["l60"] = l60[d["id"]]
        if d["id"] == "D1":
            x["options"] = d["options"][:2] + [
                {"id": "D1-c1", "label": "Codex V37 R4", "consequence": "Codex rebuilds from R4; R10 stays archived; L06 draws the plan set from R4 after Codex shares the R4 plan export"},
                {"id": "D1-c2", "label": "Codex V37 R10", "consequence": "R10 diff (P3) must be shared first; R4 stays archived; same drawing route"}]
            x["preserved"] = d.get("preserved")
        carried.append(x)
    new = [
        {"id": "L60-D13", "question": "Name and identity of the tenth founding estate", "status": "new",
         "options": [{"id": "D13-a", "label": "'Ceremonial Axis' (founder list) as the estate name; V41 id kept", "consequence": "display name changes only; ids, drawings and production unchanged"},
                     {"id": "D13-b", "label": "'Lemuria Signature Estate' (V41) with 'Ceremonial Axis' as its typology", "consequence": "no change to files"},
                     {"id": "D13-c", "label": "they are different designs", "consequence": "a tenth design brief is needed; the L60 study stays as the Signature Estate"}],
         "evidence": "massing_v42.json typology for bm-estate/lemuria-signature-estate is 'ceremonial processional axis'; concept register no. 10 is 'estate-ceremonial-axis'"},
        {"id": "L60-D14", "question": "Estate heights against the OS height standard", "status": "new", "heights": heights,
         "options": [{"id": "D14-a", "label": "keep the drawn heights; use the 35 ft exception where needed", "track": "vision", "consequence": ">= 15 ft side setbacks on those lots (lot shape permitting)"},
                     {"id": "D14-b", "label": "fit 25 ft everywhere", "track": "permissible-height", "consequence": "Forest Sanctuary gables to about 41 deg (D17-b); Crystal Light clerestory monitors replaced by flush skylights (roof +7.4 m); Sacred Geometry hall tier lowered from 7.4 to 7.2 m"}]},
        {"id": "L60-D15", "question": "Eave overhang alternatives (OH-R1) where the V46 roofs fail the solar rule", "status": "new",
         "types": [{"type": t, "proposed_m": r["overhang_alternative"]} for t, r in ex.items() if r.get("overhang_alternative")],
         "options": [{"id": "D15-a", "label": "deepen the eaves as OH-R1", "consequence": "roof faces in production-l60 overhang_alternative; eave line moves out, plans unchanged"},
                     {"id": "D15-b", "label": "keep 0.60 m and add external shading (brise-soleil / deeper canopy) on the equator-facing facade", "consequence": "a detail per facade at placement"},
                     {"id": "D15-c", "label": "accept summer gain on these buildings", "consequence": "cooling load to the energy consultant"}],
         "note": "The council house passes with its own 1.2 m overhang (L59 check corrected); the nine estates are drawn with the overhang the rule asks for (0.60-0.70 m)."},
        {"id": "L60-D16", "question": "Mountain Panorama roof pitch and vertical access", "status": "new",
         "options": [{"id": "D16-a", "label": "V41 shed 2.8 -> 4.2 m on the 39.5 m bar", "consequence": "2.0 deg: below the 3 deg standing-seam minimum; needs a membrane roof"},
                     {"id": "D16-b", "label": "raise the view end to 4.9 m", "consequence": "3.0 deg, standing seam works; top +8.3 m above the lower floor (needs the 35 ft exception on the downhill side)"},
                     {"id": "D16-c", "label": "add a platform lift beside the stair", "consequence": "both levels step-free from inside; about 2.5 m² per level"}]},
        {"id": "L60-D17", "question": "Forest Sanctuary gable pitch versus the V41 6.0 m living ridge", "status": "new",
         "options": [{"id": "D17-a", "label": "50 deg (V41 roof text): ridge 7.17 m on 7.5 m pavilions", "consequence": "steeper, more vertical character; loft pavilions top 8.67 m"},
                     {"id": "D17-b", "label": "41 deg to meet the V41 6.0 m living ridge", "consequence": "lofts lose about 0.9 m of headroom; all pavilions under 25 ft"}]},
        {"id": "L60-D18", "question": "Aqua Sanctuary pool length", "status": "new",
         "options": [{"id": "D18-a", "label": "4 x 18 m inside the court (drawn)", "consequence": "court enclosed by the three pavilions"},
                     {"id": "D18-b", "label": "4 x 26 m (V41): the pool runs 8 m past the entry bridges as a reflecting pool toward the arrival", "consequence": "the arrival crosses water twice; pool fencing at the arrival"}]},
        {"id": "L60-D19", "question": "Earth Sanctuary earth-sheltering where landslide deposits are mapped", "status": "new",
         "options": [{"id": "D19-a", "label": "earth-sheltered crescent as drawn", "consequence": "3.6 m retaining wall along the north; only on a geotechnically cleared bench"},
                     {"id": "D19-b", "label": "berm-only variant (planted roof, no retained earth on the north wall)", "consequence": "no retaining wall; the house is visible from uphill"}],
         "evidence": "twin_manifest: landslide deposits cover most mid-mountain benches; a geotechnical study comes before any siting"},
        {"id": "L60-D20", "question": "Golden Solar orientation constraint at placement", "status": "new",
         "options": [{"id": "D20-a", "label": "front faces true south +/- 15 deg (drawn)", "consequence": "the lot must allow an east-west bar of about 50 m"},
                     {"id": "D20-b", "label": "relax to +/- 30 deg", "consequence": "PV and north-light output drop (not quantified here)"}]},
    ]
    doc = {"schema": "bm-decisions/2", "revision": "L60", "authority": "founder decides; the integration owner retains integration authority; nothing here is approved, placed or permitted",
           "tracks": d59.get("tracks"), "decisions": carried + new, "height_studies": d59.get("height_studies")}
    (HERE / "decisions-l60.json").write_text(json.dumps(doc, indent=1))
    md = ["# L60 decisions: D1-D20", "", "Founder decisions with specific alternatives. Nothing is chosen, approved, placed or permitted here. the integration owner retains integration authority.",
          "Heights use the OS standard in `l58/regulatory-matrix-l58.json`: 25 ft principal, 35 ft with side setbacks of at least 15 ft. This is not legal advice.", ""]
    for d in carried + new:
        md += [f"## {d['id']}: {d['question']}", ""]
        if d.get("l60"): md += [f"L60: {d['l60']}", ""]
        for o in d.get("options", []):
            md.append(f"- **{o['id']}** {o['label']}: {o.get('consequence', '')}" + (f" ({o['track']} track)" if o.get("track") else ""))
        if d.get("note"): md += ["", d["note"]]
        if d.get("evidence"): md += ["", f"Evidence: {d['evidence']}"]
        md.append("")
    md += ["## Table E: founding estate ranking inputs (D2, D4, D14)", "", "| Estate | Founder name | Gross m² (V41 target) | Top above grade m (ft) | Height status | Entrances | Deviations from V41 text |", "|---|---|---|---|---|---|---|"]
    for h in heights:
        r = est[h["estate"]]
        prod = json.loads((HERE / r["dir"] / "house" / "production-l60.json").read_text())
        md.append(f"| {h['estate']} | {h['founder_name']} | {r['gross_m2']} ({r['v41_target_m2']}) | {h['top_above_grade_m']} ({h['top_ft']}) | {h['status']} | {len(prod['transitions'])} | {'; '.join(r['deviations']) or 'none'} |")
    md += ["", "Oak Sanctuary is the flagship and is not in this table: D1 is open and its masters belong to Codex."]
    (HERE / "DECISIONS-L60.md").write_text("\n".join(md) + "\n")
    print(f"decisions {len(carried) + len(new)}; heights over 25 ft: {[h['estate'] for h in heights if h['top_above_grade_m'] > FT25]}")


if __name__ == "__main__":
    main()
