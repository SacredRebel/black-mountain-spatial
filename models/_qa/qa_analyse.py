"""Generic floating / intersection analysis for any bmtk production, driven by the production's
own validate-geometry params (so the collections and allow-list match the gate).
    python3 qa_analyse.py ../../production/productions/majestic-studios.json ../majestic-studios/build_majestic.py OUT.json
"""
import json, re, sys
from collections import Counter
import run_master, geomqa
prod, script, dst = sys.argv[1], sys.argv[2], sys.argv[3]
p = next(s["params"] for s in json.load(open(prod))["stages"] if s["id"] == "validate-geometry")
b = run_master.run(script)
coll = {c.name: c for c in b.data.collections}
objs = lambda names: [o for n in names for o in coll[n].objects if o.type == "MESH"]
fl = p.get("floating", {}); ix = p.get("intersections", {})
cand = objs(fl.get("collections", [])); sup = [o for o in b.data.objects if o.type == "MESH"]
floating = geomqa.floating(cand, geomqa.Scene(sup), fl.get("tolerance", .05), fl.get("allow", [])) if cand else []
pairs = geomqa.intersections(objs(ix.get("collections", []))) if ix else []
fam = lambda n: re.sub(r"(\.\d{3})?$", "", re.sub(r"\s+\d+$", "", n))
w = [f for f in floating if f["severity"] == "warning"]
summary = {"floating_warning": len(w), "floating_info": len(floating) - len(w), "warning_families": Counter(fam(f["object"]) for f in w).most_common(),
           "intersecting_pairs": len(pairs), "pair_families": Counter(tuple(sorted((fam(a), fam(c)))) for a, c, n in pairs).most_common()}
json.dump({"summary": summary, "floating": floating, "pairs": pairs}, open(dst, "w"), indent=1)
print(json.dumps(summary, indent=1))
