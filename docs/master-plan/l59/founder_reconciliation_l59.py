"""L59: founder framework (program elements A-R, concept lots 01-63) vs the 34 L58 registered concepts vs drawn types.

  python3 docs/master-plan/l59/founder_reconciliation_l59.py   ->  concept-reconciliation-l59.json

Sources (read only): program.geojson, vision.geojson, structures.geojson (repo root);
docs/master-plan/l58/concept-register-l58.json, regulatory-matrix-l58.json, drawings/index.json;
docs/Black-Mountain-Ranch-Land-and-Program-Framework-2026-09-27.pdf (text: 'seventeen program elements across 63 conceptual lots').
Nothing here is a founder decision. L58-D7 (the agreed 30-concept list) stays open.
"""
from __future__ import annotations
import collections, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
L58 = HERE.parent / "l58"
REV = "L59"


def load(p): return json.loads(Path(p).read_text())


def element_of(concept):
    """Primary founder element for a registered concept (each concept is assigned exactly once)."""
    e = concept["element"]
    if e.startswith("unallocated"): return "unallocated", "no founder element: L58 geometric study (" + e.split(":", 1)[1].strip() + ")"
    if e == "O?": return "O", "register marks the element as uncertain (O?): Living Water is a named founder concept, placed with water by L58; identity/placement is D5"
    if "/" in e: a = [x.strip() for x in e.split("/")]; return a[0], f"spans {' and '.join(a)}; assigned to {a[0]} (healing campus) for counting"
    return e, ""


def drawn_types_by_letter(index):
    out = collections.defaultdict(list)
    for p in index["packages"]:
        if not p["id"].startswith("bm-program/"): continue
        letter = p["id"].split("/")[1][0].upper()
        for t in p.get("types", []):
            out[letter].append({"package": p["id"], "type": t["drawn"], "instances": t["count"], "phase": p["phase"] or 1})
    return out


def study_types(index):
    return {p["id"]: [{"package": p["id"], "type": t["drawn"], "instances": t["count"], "phase": "unplaced study"} for t in p.get("types", [])]
            for p in index["packages"] if p["id"].startswith("bm-l58/")}


STUDY_PKG = {"meditation-pavilion": "bm-l58/meditation", "healing-cluster": "bm-l58/healing", "council-house": "bm-l58/council"}

# What the founder framework asks for that the modelled program does not yet contain (from the register's
# ambition_vs_modelled table, its gate fields and the framework allocation table). Wording is descriptive only.
MISSING = {
    "A": "No estate is drawn: Oak Sanctuary lineage (D1), founder visual review (D2), 9 vs 10 estates (D3) and the estate A3 decision (D4) gate all ten.",
    "B": "One pod prototype for twelve 40-ac lots (concept lots 11-22); no per-lot siting or cluster layout.",
    "C": "36 keys modelled against a 300-room board (100-key alternative): a hotel is not an OS use (Tier 3).",
    "D": "Kitchen hall and 3 treatment pavilions modelled; medical clinic / residential care of 7+ is not an OS use.",
    "E": "Hall and 6 cabins on one model; the ridge-top -185 site and the -135 hollow are not differentiated.",
    "F": "Stage B and support drawn; stage A is a Blender study; the 100-acre / 10-stage complex is Tier 3 and stage B exceeds 35 ft (L58-D8).",
    "G": "No architecture by design: AB 52 / SB 18 tribal consultation comes first.",
    "H": "Market barn, packing shed and 3 greenhouses; orchards / food forest on -245 are landscape, not drawn.",
    "I": "4 farmworker units + shared building against a 150-worker ambition (more than 4 per lot is discretionary).",
    "J": "One hall prototype for four partner sites; partner headquarters (offices) are not an OS use.",
    "K": "Accessory enclosure and hub drawn; interconnection at the SCE 66 kV line is not designed.",
    "L": "Visitor centre, farm stand and trailhead; the commercial village and agrihood on -075 have no Tier 1 path.",
    "M": "One chalet prototype for three ridge lots; ridgeline / scenic review not applied.",
    "N": "Private stable, hay barn and covered arena; public equestrian centre is a CUP.",
    "O": "Boathouse on the existing 3.1-ac pond; Living Water identity and placement are open (D5). The board's central lake does not exist on the ranch.",
    "P": "Garden pavilion and 2 greenhouses; riparian boardwalk and restoration plantings are not drawn (CDFW streambed agreement).",
    "Q": "Research shed only; laboratories / offices are not an OS use.",
    "R": "Trail station prototype; the ~1,300-ac sanctuary is habitat and trails, not architecture.",
}


def build():
    prog = {f["properties"]["letter"]: f["properties"] for f in load(ROOT / "program.geojson")["features"]}
    vis = {f["properties"]["letter"]: f["properties"] for f in load(ROOT / "vision.geojson")["features"]}
    reg = load(L58 / "concept-register-l58.json"); regm = load(L58 / "regulatory-matrix-l58.json"); idx = load(L58 / "drawings" / "index.json")
    tiers = {c["concept"]: c for c in regm["concepts"]}
    struct = collections.Counter((f["properties"].get("territory"), f["properties"].get("scenario")) for f in load(ROOT / "structures.geojson")["features"]
                                 if f["properties"].get("layer") == "structure")
    drawn = drawn_types_by_letter(idx); studies = study_types(idx)
    amb = {a["item"]: a for a in reg["ambition_vs_modelled"]}

    by_el = collections.defaultdict(list); assignment = []
    for c in reg["concepts"]:
        el, note = element_of(c); by_el[el].append(c)
        assignment.append({"no": c["no"], "concept": c["id"], "element": el, "register_element": c["element"], "assignment_note": note})

    for L, cs_ in list(by_el.items()):   # studies assigned to an element (healing cluster -> D) are drawn, but unplaced
        if L == "unallocated": continue
        for c in cs_:
            if c["id"] in STUDY_PKG: drawn[L] = drawn[L] + studies.get(STUDY_PKG[c["id"]], [])
    elements = []
    for L in sorted(prog):
        p = prog[L]; cs = by_el.get(L, [])
        tset = sorted({t for c in cs for t in tiers.get(c["id"], {}).get("tiers", [])})
        permissible = [c["id"] for c in cs if any(t.strip().startswith(("1", "2")) for t in tiers.get(c["id"], {}).get("tiers", []))]
        tier3 = [c["id"] for c in cs if any("3" in t for t in tiers.get(c["id"], {}).get("tiers", []))]
        elements.append({
            "letter": L, "name": p["name"], "concept_lots": p["concept_lots"], "parcels": p["parcels"], "acres": p["acres"],
            "founder_intent": {"framework_allocation": p.get("why_here"), "permit_path_framework": p.get("permit_path"),
                               "register_founder_vision": sorted({c["founder_vision"] for c in cs})},
            "registered_concepts": [{"no": c["no"], "id": c["id"], "state": c["state"], "gate": c["gate_or_open_item"]} for c in cs],
            "drawn_types": drawn.get(L, []),
            "drawn_type_count": len(drawn.get(L, [])), "drawn_instance_count": sum(t["instances"] for t in drawn.get(L, [])),
            "twin_massing_structures": {s: n for (t, s), n in sorted(struct.items()) if t == L},
            "gated": [{"id": c["id"], "gate": c["gate_or_open_item"]} for c in cs if not c["independently_authorised_for_L58"] or c["gate_or_open_item"]],
            "missing": MISSING.get(L, ""),
            "vision_track": {"preserved": True, "how": "founder ambition kept verbatim in the register and in program/vision.geojson (mode=vision, authority=proposal); not reduced"},
            "permissible_track": {"tiers_from_l58_matrix": tset, "concepts_with_tier1_or_2_path": permissible, "concepts_with_tier3_component": tier3},
            "evidence": {"program.geojson": f"authority={p['authority']}, evidence={p['evidence']}, mode={p['mode']}",
                         "vision.geojson": f"anchor_parcel={vis.get(L, {}).get('anchor_parcel')}, authority={vis.get(L, {}).get('authority')}"},
        })
    unalloc = [{"no": c["no"], "id": c["id"], "name": c["name"], "drawn_types": studies.get(STUDY_PKG.get(c["id"]), []),
                "tiers": tiers.get(c["id"], {}).get("tiers", []), "placement": "unplaced"} for c in by_el.get("unallocated", [])]

    # proposals, not decisions
    letters_b_to_r = [e["letter"] for e in elements if e["letter"] != "A"]
    merges_p1 = {L: [c["id"] for c in by_el[L]] for L in letters_b_to_r if len([c for c in by_el[L] if c["id"] not in STUDY_PKG]) > 1}
    p1 = 10 + len(letters_b_to_r) + len(STUDY_PKG)
    founder_sourced = [c for c in reg["concepts"] if c["id"] not in STUDY_PKG]
    p2 = len(founder_sourced) - 1   # Living Water folded into O
    proposals = [
        {"id": "P1", "status": "proposal for L58-D7, not a decision", "count": p1,
         "rule": "the ten founding residences individually + one concept per remaining founder element B-R + the three L58 geometric studies",
         "merges": merges_p1, "reason": "mirrors the founder framework (A is ten named residences; every other element is one place) and keeps the three new geometry studies visible as their own concepts"},
        {"id": "P2", "status": "proposal for L58-D7, not a decision", "count": p2,
         "rule": "founder-sourced concepts only (drop the three L58 studies from the count, keep them as supporting studies) and fold Living Water into Water & Recreation (O)",
         "merges": {"O": ["boathouse", "living-water"]}, "reason": "the '30' predates L58, so the three L58 studies cannot be among the founder's 30; Living Water is the only register item without an element letter"},
    ]
    out = {"schema": "bm-concept-reconciliation/1", "revision": REV,
           "sources": ["program.geojson", "vision.geojson", "structures.geojson", "docs/program-allocation.md", "docs/concept-boards.md",
                       "docs/Black-Mountain-Ranch-Land-and-Program-Framework-2026-09-27.pdf (section 8)", "l58/concept-register-l58.json",
                       "l58/regulatory-matrix-l58.json", "l58/drawings/index.json"],
           "not_in_repositories": ["the four September 2026 Lemuria Life Network concept boards (docs/concept-boards.md: 'Nothing from the boards is reproduced in this repository')",
                                   "the founder's agreed 30-concept list (searched black-mountain-spatial and lemuria-life; not found) -> L58-D7 stays open"],
           "element_count_note": f"The framework text says 'seventeen program elements across 63 conceptual lots'; its allocation table and program.geojson carry {len(prog)} letters ({min(prog)}-{max(prog)}), with R (Conservation Sanctuary, lots 61-63) as the 18th. Which of the 18 the founder counted as one is not recorded.",
           "summary": {"elements": len(prog), "registered_concepts": len(reg["concepts"]), "assigned": len(assignment),
                       "unallocated_concepts": len(unalloc), "elements_with_drawings": sum(1 for e in elements if e["drawn_types"]),
                       "elements_without_drawings": [e["letter"] for e in elements if not e["drawn_types"]],
                       "drawn_types_in_elements": sum(e["drawn_type_count"] for e in elements), "drawn_instances_in_elements": sum(e["drawn_instance_count"] for e in elements)},
           "ambition_vs_modelled": reg["ambition_vs_modelled"],
           "elements": elements, "unallocated": unalloc, "concept_assignment": assignment,
           "d7_candidate_groupings": proposals,
           "decision": "L58-D7 open: founder confirms the 30 (or supplies the board list). Both groupings preserve every concept; neither drops program."}
    (HERE / "concept-reconciliation-l59.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return out


def markdown(rec):
    s = rec["summary"]
    L = ["## 1. Founder framework vs registered concepts vs drawings", "",
         f"{rec['element_count_note']}", "",
         f"**Not in either repository:** {rec['not_in_repositories'][0]}; {rec['not_in_repositories'][1]}.", "",
         f"{s['registered_concepts']} registered concepts are each assigned to exactly one element ({s['unallocated_concepts']} L58 studies have no founder element). "
         f"{s['elements_with_drawings']} of {s['elements']} elements have L58 drawing sets; none for {', '.join(s['elements_without_drawings'])}. "
         f"Elements hold {s['drawn_types_in_elements']} drawn types covering {s['drawn_instances_in_elements']} buildings (the healing-cluster study counted under D, unplaced).", "",
         "| El. | Element | Lots | Concepts | Drawn types / bldgs | Tiers (L58 matrix) | Missing vs founder intent |", "|---|---|---|---|---|---|---|"]
    for e in rec["elements"]:
        L.append(f"| {e['letter']} | {e['name']} | {e['concept_lots']} | {', '.join(c['id'] for c in e['registered_concepts']) or '-'} | "
                 f"{e['drawn_type_count']} / {e['drawn_instance_count']} | {'; '.join(e['permissible_track']['tiers_from_l58_matrix']) or '-'} | {e['missing']} |")
    L += ["", "Unallocated L58 studies (unplaced): " + ", ".join(f"{u['id']} (tiers {'; '.join(u['tiers'])})" for u in rec["unallocated"]) + ".", "",
          "**Two tracks.** Vision track: every element keeps its founder ambition verbatim (program/vision.geojson, mode=vision). "
          "Permissible track: the tier column above, from the L58 Ventura County matrix (research, not a determination).", "",
          "### L58-D7 candidate groupings (proposals, not decisions)", ""]
    for p in rec["d7_candidate_groupings"]:
        L.append(f"- **{p['id']} = {p['count']}:** {p['rule']}. Merges: " + "; ".join(f"{k}: {' + '.join(v)}" for k, v in p["merges"].items()) + f". Why: {p['reason']}.")
    L += ["", rec["decision"], ""]
    return "\n".join(L)


if __name__ == "__main__":
    r = build(); print(json.dumps(r["summary"]), [(p["id"], p["count"]) for p in r["d7_candidate_groupings"]])
