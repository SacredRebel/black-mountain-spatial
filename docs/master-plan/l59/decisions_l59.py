"""L59 decision register D1-D12 and height-strategy studies for the 13 height-flagged building types.

Two tracks are kept side by side and never merged:
  * FOUNDER VISION  - the program and massing as intended (boards, framework, V41-V46). Nothing is reduced here.
  * PERMISSIBLE NOW - what fits the OS zone standards found by the L58 regulatory matrix (research, not a determination).
Each alternative states its architectural consequence in numbers computed from the drawing model.

Height limits (NCZO OS, L58 matrix): principal 25 ft, 35 ft with >= 15 ft side setbacks or as a permit specifies;
accessory 15 ft. Height is measured here from a flat finished grade to the highest point; the county definition of
grade on slopes (Sec. 8102) is NOT verified and must be confirmed.

Writes decisions-l59.json, DECISIONS-L59.md and, per flagged type, an A-410 height-strategy sheet into
drawings/heights/<type>.svg (bound into heights-L59.pdf).
"""
from __future__ import annotations
import copy, json, math, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE))
import drawing_engine as E, prototypes_l58 as PR  # noqa: E402
E.REV = "L59"

FT = 0.3048
LIM = {"15 ft accessory": 15 * FT, "25 ft": 25 * FT, "35 ft (15 ft side yards)": 35 * FT}
MP = HERE.parent
REG = json.loads((MP / "l58" / "regulatory-matrix-l58.json").read_text())


def all_models():
    out = {}
    for f in ("phase1-massing-v46.json", "phase2-designs-v46.json"):
        for p in json.loads((MP / f).read_text())["packages"]:
            for b in p.get("buildings", []): out[b["id"]] = E.from_facility(b, p["id"])
    for p in PR.packages():
        m = p["buildings"][0]["l58_model"]; out[m["id"]] = m
    return out


def _alias(t, models):
    """Regulatory matrix ids use package-style names for two farm types."""
    if t in models: return t
    tail = t.split("/")[-1]; head = t.split("/")[-2].split("-")[-1]
    return next(k for k in models if k.endswith("/" + tail) and head in k)


# ------------------------------------------------------------------ height strategies
def pitch_deg(m, e, r):
    if m["roof"]["type"] == "gable": return math.degrees(math.atan2(r - e, m["D"] / 2))
    if m["roof"]["type"] == "shed": return math.degrees(math.atan2(r - e, m["D"]))
    return None


def strategies(m, limit_name):
    """Concrete ways to bring top-of-building under `limit_name`, each with its consequence."""
    L = LIM[limit_name] - 0.05; e, r = m["eave"], m["ridge"]; out = []
    if r <= L: return [{"id": "as-drawn", "top_m": r, "eave_m": e, "sink_m": 0.0, "consequence": "fits without change"}]
    rt = m["roof"]["type"]; A = m["W"] * m["D"]
    if rt in ("gable", "shed") and e + 0.3 <= L:
        p0, p1 = pitch_deg(m, e, r), pitch_deg(m, e, L)
        out.append({"id": "lower-pitch", "top_m": round(L, 2), "eave_m": e, "sink_m": 0.0,
                    "consequence": f"roof pitch {p0:.0f} deg -> {p1:.1f} deg (standing seam stays >= 3 deg: {'yes' if p1 >= 3 else 'NO'}); roof-space volume -{100 * (r - L) / (r - e):.0f} %; plans unchanged"})
    if rt in ("gable", "shed") and e + 0.3 > L and m["levels"] == 1 and L - 0.6 >= 2.7:
        e2 = round(L - 0.6, 2)
        out.append({"id": "lower-eave", "top_m": round(L, 2), "eave_m": e2, "sink_m": 0.0,
                    "consequence": f"eave {e:.2f} -> {e2:.2f} m (clear height -{100 * (e - e2) / e:.0f} %, e.g. lower hay stacking or equipment clearance); roof pitch {pitch_deg(m, e2, L):.1f} deg"})
    if rt == "composite" and e + 0.3 <= L:
        out.append({"id": "lower-apex", "top_m": round(L, 2), "eave_m": e, "sink_m": 0.0,
                    "consequence": f"pyramid apex lowered {r - L:.2f} m (rise {r - e:.2f} -> {L - e:.2f} m); oculus and plan unchanged; interior volume under the roof -{100 * (r - L) / (r - e):.0f} %"})
    if m["levels"] > 1:
        f2 = round(m["floor_to_floor"] - (r - L) / (m["levels"]), 2)
        if f2 >= 3.0:
            out.append({"id": "lower-floor-to-floor", "top_m": round(L, 2), "eave_m": round(e - (r - L), 2), "sink_m": 0.0,
                        "consequence": f"floor-to-floor {m['floor_to_floor']:.2f} -> {f2:.2f} m and eave lowered {r - L:.2f} m; ceiling heights fall equally on each level"})
    s = round(r - L, 2)
    vol = A * (s + E.SLAB)
    out.append({"id": "sink-floor", "top_m": round(L, 2), "eave_m": e, "sink_m": s,
                "consequence": f"ground floor {s:.2f} m below finished grade; excavation ~{vol:,.0f} m3 and {2 * (m['W'] + m['D']):.0f} m of retaining wall; "
                               f"step-free entry needs a {s / 0.05 * 1.0:.0f} m ramp at 1:20 or a platform lift; geotech and drainage critical; "
                               "whether grade is measured from natural or finished grade must be confirmed with the county"})
    if m["levels"] > 1:
        foot = sum(E.area(x["poly"]) for x in m["rooms"] if x["level"] > 0 and x["kind"] != "void")
        out.append({"id": "single-storey-wings", "top_m": round(min(L, e / m["levels"] + 2.0), 2), "eave_m": round(e / m["levels"], 2), "sink_m": 0.0,
                    "consequence": f"upper level ({foot:.0f} m2) becomes ground-floor wings: footprint +{100 * foot / A:.0f} %, counts against the 5 % OVAP building coverage; "
                                   "more roof, more defensible-space perimeter"})
    return out


def zmap(e0, r0, e1, r1, sink):
    def f(z):
        if z <= e0 + 1e-6: return z * (e1 / e0 if e0 else 1) - sink
        return e1 + (z - e0) * ((r1 - e1) / (r0 - e0) if r0 - e0 > 1e-6 else 1) - sink
    return f


def silhouette(m, F, opt):
    f = (lambda z: z - opt["sink_m"]) if opt["sink_m"] else zmap(m["eave"], m["ridge"], opt["eave_m"], opt["top_m"], 0.0)
    G = [{"kind": x["kind"], "pts3": [[p[0], p[1], f(p[2])] for p in x["pts3"]]} for x in F]
    return E.elevation_prims(m, "front", G)


def height_sheet(m, opts, flag):
    F = E.faces(m); founder = {"id": "founder (as drawn)", "top_m": m["ridge"], "eave_m": m["eave"], "sink_m": 0.0, "consequence": ""}
    cols = [founder] + opts; gap = 6.0; w = max(m["W"], 8)
    sh = E.Sheet("A-410 Height strategy: founder massing vs ways to meet the OS limits", "A-410", m)
    span = len(cols) * (w + gap); top = max(m["ridge"], LIM["35 ft (15 ft side yards)"]) + 3
    bot = -max([c["sink_m"] for c in cols] + [0]) - 2.5
    sh.fit(-w / 2 - 3, bot, span - w / 2 + 6, top)
    for i, c in enumerate(cols):
        ox = i * (w + gap)
        if c["sink_m"]:
            s = c["sink_m"]; sh.poly([(ox - m["W"] / 2 - 0.8, 0), (ox + m["W"] / 2 + 0.8, 0), (ox + m["W"] / 2 + 0.8, -s - E.SLAB), (ox - m["W"] / 2 - 0.8, -s - E.SLAB)], fill="#e9e2d4", stroke="#8a8172", sw=0.2, dash="1,0.6")
        for k, ps in silhouette(m, F, c) if c is not founder else E.elevation_prims(m, "front", F):
            sh.poly([(p[0] + ox, p[1]) for p in ps], fill=E.FACE_FILL.get(k, "#ddd"), stroke="#333", sw=0.12)
        sh.text((ox, bot + 1.1), c["id"], size=2.0, weight="bold")
        sh.text((ox, bot + 0.2), f"top +{c['top_m']:.2f} m" + (f" · floor -{c['sink_m']:.2f}" if c["sink_m"] else ""), size=1.7)
    sh.line((-w / 2 - 3, 0), (span - w / 2 + 2, 0), sw=0.45)
    for (name, z), col in zip(LIM.items(), ("#5a7d3c", "#c08a1e", "#b5452a")):
        sh.line((-w / 2 - 3, z), (span - w / 2 + 2, z), stroke=col, sw=0.25, dash="2,1")
        sh.text((span - w / 2 + 2.3, z + 0.1), f"{name} = {z:.2f} m", size=1.6, anchor="start", fill=col)
    return sh, [f"Regulatory flag (L58): {flag}.", "Height from flat finished grade to highest point; grade definition on slopes (Sec. 8102) not verified.",
                "Left column is the founder massing, kept as the vision track; other columns are permissible-track alternatives.",
                "Research only: no entitlement, height exception or permit is claimed."]


# ------------------------------------------------------------------ decisions
def decisions(models, heights):
    H = {h["type"]: h for h in heights}
    stage = models["bm-program/f-majestic/stage-b"]; sA = stage["W"] * stage["D"]
    return [
        {"id": "D1", "question": "Canonical Oak Sanctuary lineage", "since": "V42", "status": "open",
         "options": [{"id": "D1-a", "label": "V41/V42 line (generator + plans + acceptance package)", "consequence": "A1 quality pass starts; L58/L59 drawing engine can draw Oak from the generator", "lane_view": "recommended by L06 and Codex in V42"},
                     {"id": "D1-b", "label": "V35-C organic line", "consequence": "organic massing kept; plan-level acceptance must be redone"},
                     {"id": "D1-c", "label": "Codex V37 R4 or R10 (private archives)", "consequence": "R4 vs R10 must be chosen first; R10 diff (P3) still to be shared; Codex owns the Blender masters"}],
         "preserved": "Oak R4 and R10 both preserved untouched pending founder selection"},
        {"id": "D2", "question": "Founder visual review of the estate and Oak massing", "status": "open",
         "options": [{"id": "D2-a", "label": "review the V42 nine-family massing as is", "consequence": "A3 (first two estates through the generator) can start after D4"},
                     {"id": "D2-b", "label": "request revised families", "consequence": "estate generator inputs change; drawings wait"}]},
        {"id": "D3", "question": "9 or 10 founding estates", "status": "open",
         "options": [{"id": "D3-a", "label": "10 (founder vision)", "consequence": "needs a tenth legal lot with a Certificate of Compliance; mapped acreage supports 9"},
                     {"id": "D3-b", "label": "9 (mapped acreage)", "consequence": "Oak + 8 estates or 9 estates; vision track still shows 10"}]},
        {"id": "D4", "question": "Order of the nine estate families", "status": "open", "options": [{"id": "D4-a", "label": "founder ranks the nine", "consequence": "first two go through the generator (A3)"}]},
        {"id": "D5", "question": "Living Water and Majestic identity", "status": "open",
         "options": [{"id": "D5-a", "label": "Living Water as the open water pavilion (L58 floor zones 13.3 / 230.5 / 106.2 m2)", "consequence": "waiver removal proposal goes to V34-B"},
                     {"id": "D5-b", "label": "Majestic stage A = existing study, stage B = V46", "consequence": "component consistency rows (P4) resolved by Codex"}]},
        {"id": "D6", "question": "Partner headquarters", "status": "open",
         "options": [{"id": "D6-a", "label": "four partner halls as retreat / interpretive accessory buildings (CUP)", "consequence": "offices are not an OS use: halls host teaching and gatherings, partner admin stays off-ranch"},
                     {"id": "D6-b", "label": "four HQs with offices (founder vision)", "consequence": "Tier 3 (GPA + SOAR vote)"},
                     {"id": "D6-c", "label": "one shared hall at the Village frontage", "consequence": "fewer buildings in oak woodland; tests one CUP first"}],
         "height": H.get("bm-program/j-partner/hall")},
        {"id": "D7", "question": "Which 30 concepts form the agreed collection (34 registered)", "status": "open",
         "options": [{"id": "D7-a", "label": "founder supplies the board list", "consequence": "register re-keyed to the founder's numbering"},
                     {"id": "D7-b", "label": "adopt a grouping proposal from concept-reconciliation-l59.json", "consequence": "proposal only; the founder confirms"}]},
        {"id": "D8", "question": "Majestic stage B height and studio campus scale", "status": "open", "with": "RV-STUDIOS-SCALE",
         "options": [{"id": "D8-a", "label": "founder vision: permanent campus, stage B 14.4 m", "track": "vision", "consequence": "permanent filming is not an OS use: Tier 3 (GPA + rezone + SOAR vote); height by that permit"},
                     {"id": "D8-b", "label": "35 ft with sunk stage floor", "track": "permissible-height", "consequence": H["bm-program/f-majestic/stage-b"]["strategies"]["35 ft (15 ft side yards)"][-1]["consequence"] + "; use itself still Tier 3"},
                     {"id": "D8-c", "label": "35 ft above grade, lower grid", "track": "permissible-height", "consequence": f"stage clear height {stage['eave']:.1f} -> {LIM['35 ft (15 ft side yards)'] - 0.45:.1f} m ({100 * (1 - (LIM['35 ft (15 ft side yards)'] - 0.45) / stage['eave']):.0f} % lower); smaller sets; use still Tier 3"},
                     {"id": "D8-d", "label": "temporary filming only (CUP)", "track": "permissible-use", "consequence": f"no permanent stage: demountable stage on the {sA:,.0f} m2 pad between productions; support building must justify itself under another use"},
                     {"id": "D8-e", "label": "off-ranch stages, ranch as location", "track": "permissible-use", "consequence": "F parcel returns to agriculture / open space; campus vision kept in the vision track"}]},
        {"id": "D9", "question": "Council house and meditation pavilion", "status": "open",
         "options": [{"id": "D9-a", "label": "accessory buildings inside a retreat CUP (C or E parcels)", "consequence": "they move to retreat parcels; use limited to retreat guests and programs", "height": [H.get("bm-l58/council/house"), H.get("bm-l58/meditation/pavilion")]},
                     {"id": "D9-b", "label": "meditation pavilion as a natural-park building (PD)", "consequence": "public access character; council house stays a study"},
                     {"id": "D9-c", "label": "community assembly (founder vision)", "consequence": "assembly and worship are not OS uses: Tier 3"},
                     {"id": "D9-d", "label": "remain unplaced studies", "consequence": "no change; geometry kept for later phases"}]},
        {"id": "L59-D10", "question": "Agricultural buildings over 15 ft: principal agricultural structures or accessory", "status": "new",
         "options": [{"id": "D10-a", "label": "principal agricultural structures", "consequence": "if Sec. 8106-7.4 allows: stable, hay barn and research shed keep their massing (25/35 ft limits)"},
                     {"id": "D10-b", "label": "accessory, fit 15 ft", "consequence": "; ".join(f"{h['type'].split('/')[-1]}: {h['strategies']['15 ft accessory'][0]['consequence']}" for h in heights if "15 ft accessory" in h["strategies"])}],
         "blocking": "read Sec. 8106-7.4 (not read in L58)"},
        {"id": "L59-D11", "question": "Fire apparatus access and water strategy (wildfire resilience)", "status": "new",
         "options": [{"id": "D11-a", "label": "road to every building", "consequence": "CFC Ch. 5 baseline (20 ft wide, 13 ft 6 in clear, turnarounds on dead ends over 150 ft) on every package: most grading and oak impact"},
                     {"id": "D11-b", "label": "package fire loop + hose-pull distances", "consequence": "one loop per package with turnaround at the arrival court; buildings within hose-pull distance; L-101 arrival courts sized as turnarounds"},
                     {"id": "D11-c", "label": "sprinklered buildings + on-site water storage to extend distances", "consequence": "needs VCFD approval; tanks sized at placement; least road"}],
         "blocking": "VCFD Standard 501 and Ordinance 34 not retrieved (404/403); each parcel's FHSZ class not verified"},
        {"id": "L59-D12", "question": "Tree protection stance for placement", "status": "new",
         "options": [{"id": "D12-a", "label": "no encroachment into protected oak / sycamore drip lines", "consequence": "placement driven by a tree survey (not in the repo); some benches lose usable area"},
                     {"id": "D12-b", "label": "arborist-permitted encroachment", "consequence": "Tree Protection permit per tree; mitigation planting"}],
         "evidence": "5 of 199 twin proposal structures are flagged 'oak' in structures.geojson; oaks and sycamores >= 9.5 in girth are protected (L58 matrix)"},
    ]


def main():
    models = all_models(); out = HERE / "drawings" / "heights"
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True); heights = []; svgs = []
    for fl in REG["height_flags"]:
        tid = _alias(fl["type"], models); m = models[tid]
        acc = "accessory" in fl["status"]
        lims = ["15 ft accessory", "25 ft", "35 ft (15 ft side yards)"] if acc else ["25 ft", "35 ft (15 ft side yards)"]
        st = {ln: strategies(m, ln) for ln in lims}
        rec = {"type": tid, "top_m": m["ridge"], "eave_m": m["eave"], "levels": m["levels"], "flag": fl["status"], "strategies": st}
        pick = [o for o in st[lims[0]] if o["id"] != "as-drawn"][:2] + [o for o in st[lims[-1]] if o["id"] != "as-drawn"][:1]
        sh, notes = height_sheet(m, pick or st[lims[-1]], fl["status"])
        fn = out / (tid.replace("/", "_") + ".svg"); fn.write_text(sh.svg(notes, "V46 / L58 model; L59 height study")); svgs.append(str(fn))
        rec["sheet"] = f"drawings/heights/{fn.name}"; heights.append(rec)
    if shutil.which("rsvg-convert"): subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out / "heights-L59.pdf")] + svgs, check=True)
    D = decisions(models, heights)
    doc = {"schema": "bm-decisions/1", "revision": "L59", "authority": "Founder decides; the integration owner holds integration authority. Research only, not legal advice.",
           "tracks": {"vision": "founder program as intended, preserved in full", "permissible": "fits OS standards per L58 matrix (unverified items listed there)"},
           "decisions": D, "height_studies": heights}
    (HERE / "decisions-l59.json").write_text(json.dumps(doc, indent=1))
    md = ["# L59 decision register (D1-D9 open, L59-D10 to D12 new)", "", "Founder decides; the integration owner holds integration authority. Research only; no entitlement or certification is claimed.",
          "Each option keeps the founder vision track intact; the permissible track is shown beside it, never in its place.", ""]
    for d in D:
        md += [f"## {d['id']}: {d['question']}", ""]
        for o in d["options"]:
            md.append(f"- **{o['id']} {o['label']}**{(' (' + o['track'] + ')') if o.get('track') else ''}: {o['consequence']}" + (f" *Lane view: {o['lane_view']}.*" if o.get("lane_view") else ""))
        for k in ("blocking", "evidence", "preserved"):
            if d.get(k): md.append(f"- {k.capitalize()}: {d[k]}")
        md.append("")
    md += ["## Height studies (A-410 sheets in drawings/heights/)", "", "| Type | Top m | Flag | First way under the lowest applicable limit | Under 35 ft (needs 15 ft side yards) |", "|---|---|---|---|---|"]
    for h in heights:
        lim0 = next(iter(h["strategies"])); s25 = dict(h["strategies"][lim0][0]); s25["id"] = f"{lim0}: {s25['id']}"; s35 = h["strategies"]["35 ft (15 ft side yards)"][0]
        md.append(f"| {h['type'].split('/', 1)[1]} | {h['top_m']:.2f} | {h['flag'][:40]} | {s25.get('id', '')}: {s25.get('consequence', '')[:90]} | {s35['id']} |")
    (HERE / "DECISIONS-L59.md").write_text("\n".join(md) + "\n")
    print(f"decisions {len(D)}, height studies {len(heights)}")


if __name__ == "__main__":
    main()
