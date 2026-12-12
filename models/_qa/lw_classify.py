"""Classify every Living Water floating-object and intersecting-pair finding (base vs V41)."""
import json, re, sys
from collections import Counter, defaultdict
base, v41 = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
fam = lambda n: re.sub(r"(_\d+)?(\.\d{3})?$", "", n)

FLOAT = {
 "Promenade | bronze cable": ("design-defect", "fixed", "1.08 m cable pieces centred on chords; bollard at every second chord only, so 87 of 174 pieces had no post; guard top 0.88 m above the +0.35 floor with 0.32 m openings. Replaced by a post at every chord vertex, laminated glass panel and oak cap, cap top 1.07 m above the floor."),
 "Radial oak rafter": ("suspended-by-design", "reclassified", "Rafters span oculus curb to eave. Renamed 'Roof | radial oak rafter' (roof assembly); still reported, as allow-list info. V41 adds the missing ring beam they bear on."),
 "Solid oak column": ("method-artifact", "open-classified", "Tilted column: its bound-box corner lies 13 mm below the true underside, so the probe starts inside the bronze shoe. Base: the column was also sunk 0.10 m into the shoe (fixed: bears on the shoe top)."),
 "Bench | oak seat": ("design-defect", "fixed", "Seat sunk 17 mm into its limestone base; now bears on the base top."),
 "Garden | low limestone seat": ("design-defect", "fixed", "Seats floated 0.09-0.19 m above grade and the east pair ran into the approach plaza; now set on grade from the basin field and spaced clear of the plaza."),
 "South bridge | foundation pier": ("design-defect", "fixed", "1.23 m pier regardless of grade, bottom below the pond bed and top 0.095 m up into the deck; now bed-to-deck-underside."),
 "East bridge | foundation pier": ("design-defect", "fixed", "As south piers."),
 "Approach plaza": ("method-artifact", "open-classified", "Paving base is below finished grade (correct construction); a downward ray from below grade finds no support. Engine proposal: treat terrain enclosing the base as support."),
 "South garden walk": ("method-artifact", "open-classified", "As approach plaza: base below grade."),
 "East garden walk": ("method-artifact", "open-classified", "As approach plaza: base below grade."),
 "Public promenade | finished floor 0.35m": ("design-defect", "fixed", "Slab sunk 0.15 m into the island foundation; now bears on the foundation top, finished floor unchanged at +0.35."),
 "South bridge | limestone deck": ("spanning-member", "open-classified", "Deck spans between plinth, piers and garden walk; the five probes fall between piers. Supported by design."),
 "East bridge | limestone deck": ("spanning-member", "open-classified", "As south deck."),
 "Plinth edge": ("design-defect", "fixed", "Coping band was sunk into the foundation (V41 intermediate only); now sits on the foundation top, flush with the floor."),
}
def pair_class(a, b):
    s = {fam(a), fam(b)}; j = " ".join(sorted(s))
    if "Promenade | bronze cable" in s: return ("design-defect", "fixed", "Overlapping cable pieces / cables through bollards: removed with the cable guard.")
    if re.search(r"baluster.*handrail|handrail.*baluster", j) and "base" == "base": return ("bearing-contact", "accepted", "Baluster head bears on the rail underside (base: poked 5 mm through the rail top; fixed).")
    if re.search(r"glulam ring beam", j): return ("bearing-contact", "accepted", "Column head / rafter birdsmouth on the ring beam.")
    if re.search(r"rafter", j) and re.search(r"soffit|rain lip", j): return ("intentional-embedment", "accepted", "Rafter top housed in the soffit boards / oculus curb; does not pass through the parapet.")
    if re.search(r"rafter", j) and "Solid oak column" in s: return ("design-defect", "fixed", "Column passed through the rafter, soffit and parapet; now stops under the ring beam.")
    if "Solid oak column" in s and re.search(r"soffit|parapet", j): return ("design-defect", "fixed", "Column head ran 0.12 m into the roof stone; now stops under the ring beam.")
    if "Solid oak column" in s and "Socket | bronze column base" in s: return ("bearing-contact", "accepted", "Column foot on the shoe (base: sunk 0.10 m; fixed).")
    if re.search(r"guard cap.*guard post|guard post.*guard cap", j): return ("bearing-contact", "accepted", "Cap rail bears on the posts.")
    if re.search(r"deck.*(baluster|pier)|(baluster|pier).*deck", j): return ("bearing-contact", "accepted", "Post/pier bears on or carries the deck.")
    if "Bench | oak seat" in s: return ("bearing-contact", "accepted", "Seat on base (base: sunk 17 mm; fixed).")
    if re.search(r"glass guard panel", j): return ("design-defect", "fixed", "Guard glass clashed with coping or promenade at the threshold (V41 intermediate).")
    if re.search(r"Approach plaza|garden walk|deck|Plinth edge|Public promenade", j) and len(s) == 2: return ("intentional-lap", "accepted", "Lapped threshold between slabs (generator comment: recessed 10 mm to avoid coplanar faces) or slab bearing on coping.")
    if re.search(r"parapet|soffit|rain lip|drip edge", j): return ("intentional-embedment", "accepted", "Layers of the one roof assembly meet at shared edges.")
    if re.search(r"seat wall", j): return ("bearing-contact", "accepted", "Seat wall on the floor slab.")
    if "Garden | low limestone seat" in s: return ("design-defect", "fixed", "Seat ran into the plaza / neighbour.")
    return ("unclassified", "open", "")

def summarise(d, tag):
    rows = []
    for f in d["floating"]:
        if f["severity"] != "warning": continue
        k = FLOAT.get(fam(f["object"]), ("unclassified", "open", ""))
        rows.append({"check": "floating-object", **f, "class": k[0], "disposition": k[1], "note": k[2]})
    for a, b, n in d["pairs"]:
        k = pair_class(a, b)
        if tag.startswith("base") and re.search(r"Bench \| oak seat|Socket \| bronze column base|baluster", a + b):
            k = ("design-defect", "fixed", k[2])
        rows.append({"check": "intersecting-components", "object": f"{a} × {b}", "crossing_triangle_pairs": n, "class": k[0], "disposition": k[1], "note": k[2]})
    return rows

out = {"schema": "bm-qa-classification/1", "asset": "bm-estate/living-water",
       "method": "models/_qa/geomqa.py: Blender-free re-implementation of bmtk.integrity.floating_objects and intersections (engine c91ca45), run on the generator's master state captured by models/_qa/mockbpy. Bevel modifiers not evaluated.",
       "calibration": "Base run reproduces the gate's 260 floating-object warnings exactly (V34-B #issuecomment-7655486556). The gate's '25 intersecting pairs' is its max_report cap; the full count is reported here.",
       "runs": {}}
for tag, d in (("base_c91ca45", base), ("v41", v41)):
    rows = summarise(d, tag)
    out["runs"][tag] = {
        "floating_warnings": sum(r["check"] == "floating-object" for r in rows),
        "floating_info_allow_listed": sum(1 for f in d["floating"] if f["severity"] == "info"),
        "intersecting_pairs": sum(r["check"] == "intersecting-components" for r in rows),
        "by_class": {f"{c}/{k}": n for (c, k), n in sorted(Counter((r["check"], r["class"]) for r in rows).items())},
        "by_disposition": dict(Counter(r["disposition"] for r in rows)),
        "families": [{"check": c, "family": f, "count": n, "class": cl, "disposition": dp, "note": nt}
                     for (c, f, cl, dp, nt), n in Counter((r["check"], fam(r["object"].split(" × ")[0]) + ((" × " + fam(r["object"].split(" × ")[1])) if " × " in r["object"] else ""), r["class"], r["disposition"], r["note"]) for r in rows).most_common()],
        "findings": rows}
json.dump(out, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
for t, r in out["runs"].items(): print(t, r["floating_warnings"], r["intersecting_pairs"], r["by_disposition"])
print([f for f in out["runs"]["v41"]["families"] if f["class"] == "unclassified"] + [f for f in out["runs"]["base_c91ca45"]["families"] if f["class"] == "unclassified"])
