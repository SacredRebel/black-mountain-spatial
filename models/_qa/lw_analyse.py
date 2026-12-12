import json, re, sys, time
from collections import Counter
import run_master, geomqa
src, dst = sys.argv[1], sys.argv[2]
b = run_master.run(src)
coll = {c.name: c for c in b.data.collections}
cand = [o for o in coll["01 | Limestone and oak pavilion"].objects if o.type == "MESH"]
supports = [o for o in b.data.objects if o.type == "MESH"]
scene = geomqa.Scene(supports)
allow = ["(?i)roof|canopy|oculus|ring|beam|lintel|fascia|soffit|light|lamp|luminaire|rail|guard|baluster|glass|glazing"]
fl = geomqa.floating(cand, scene, .05, allow)
pairs = geomqa.intersections(cand)
fam = lambda n: re.sub(r"(_\d+)?(\.\d{3})?$", "", n)
w = [f for f in fl if f["severity"] == "warning"]
print(json.dumps({"candidates": len(cand), "floating_warning": len(w), "floating_info": len(fl) - len(w),
                  "warning_families": Counter(fam(f["object"]) for f in w).most_common(),
                  "intersecting_pairs": len(pairs),
                  "pair_families": Counter((fam(a), fam(b)) for a, b, n in pairs).most_common()}, indent=1))
json.dump({"floating": fl, "pairs": pairs}, open(dst, "w"), indent=1)
