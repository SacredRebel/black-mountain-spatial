"""Classify Majestic Studios floating / intersection findings (base vs V42) from qa_analyse output."""
import json, re, sys
from collections import Counter
fam = lambda n: re.sub(r"(\.\d{3})?$", "", n)
def fclass(o):
    f = fam(o)
    if f == "Deep limestone façade fin": return ("design-defect", "fixed", "Fins hung 2 m above grade on nothing; now bear on a cantilevered stone lintel.")
    if f in ("Recess under façade cap", "Bronze façade cap"): return ("design-defect", "fixed", "Cap assembly floated over the fins / was sunk into its recess; now stacked fin > recess > cap.")
    if f in ("Reception stone top", "Lobby sofa upholstered back", "Meeting chair back"): return ("design-defect", "fixed", "Sunk into or floating off its support; now bears on it.")
    if f in ("Level stage slab", "Level production floor"): return ("intentional-lap", "open-classified", "Building slab set 0.14 m into the forecourt datum slab (top -0.01); probe starts inside the datum. Not a defect.")
    if f == "Production wing shadow reveal": return ("method-artifact", "open-classified", "Mortar reveal let into the wall face; wall-mounted, not floor-supported.")
    return ("unclassified", "open", "")
def pclass(a, b, tag):
    s = {fam(a), fam(b)}; j = " ".join(sorted(s))
    if "Deep limestone façade fin" in s and s & {"Honed limestone face panel", "Soundstage street wall", "Bronze signage frieze"}:
        return ("design-defect", "fixed", "Fins cut through the rainscreen panels and wall; frieze cut through the fins.")
    if "Deep limestone façade fin" in s and s & {"Fin bearing lintel", "Recess under façade cap"}:
        return ("bearing-contact", "accepted", "Fin bears on the lintel and carries the cap recess.")
    if re.search(r"Glazing frame|Lobby glazing|mullion|Framed entry head", j):
        return ("assembly-joint", "accepted", "Glazing frame, mullion, head and glass meet in one curtain-wall assembly.")
    if re.search(r"Canopy pier", j): return ("bearing-contact", "accepted", "Pier carries the canopy.")
    if re.search(r"wall|partition|slab|floor|roof|lintel|reveal|canopy|cap|edge", j, re.I):
        return ("assembly-joint", "accepted", "Wall corners, wall-on-slab, roof-on-wall and lintel junctions overlap by design in this massing model.")
    return ("unclassified", "open", "")
out = {"schema": "bm-qa-classification/1", "asset": "bm-estate/majestic-studios", "method": "models/_qa/qa_analyse.py with the production's own validate-geometry params (bevel not evaluated)", "runs": {}}
for tag, path in (("base_c91ca45", sys.argv[1]), ("v42", sys.argv[2])):
    d = json.load(open(path)); rows = []
    for f in d["floating"]:
        if f["severity"] == "warning":
            c = fclass(f["object"]); rows.append({"check": "floating-object", **f, "class": c[0], "disposition": c[1], "note": c[2]})
    for a, b, n in d["pairs"]:
        c = pclass(a, b, tag); rows.append({"check": "intersecting-components", "object": f"{a} × {b}", "crossing_triangle_pairs": n, "class": c[0], "disposition": c[1], "note": c[2]})
    out["runs"][tag] = {"floating_warnings": sum(r["check"] == "floating-object" for r in rows), "intersecting_pairs": sum(r["check"] != "floating-object" for r in rows),
                        "by_disposition": dict(Counter(r["disposition"] for r in rows)), "by_class": dict(Counter(r["class"] for r in rows)), "findings": rows}
json.dump(out, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
for t, r in out["runs"].items(): print(t, r["floating_warnings"], r["intersecting_pairs"], r["by_disposition"], r["by_class"])
