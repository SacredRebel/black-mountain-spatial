"""Geometry and navigation of the whole catalogue without Blender output.  python navcheck.py [PART OF]"""
import sys, traceback
import ir, assemble, factory
if __name__ == "__main__":
    i, n = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1); bad = 0
    for k, r in ir.catalogue()[i::n]:
        try:
            q = ir.load(k, r); g, o = assemble.build(q, 1); c, reach, miss, links = factory.nav(q, o); d = len(o["doors"]); ok = not miss and all(l["joined"] for l in links); bad += not ok
            if not ok or d != q["drawn"]["doors"]: print(q["id"], "missed", miss, "stairs", [l["joined"] for l in links], "doors", d, q["drawn"]["doors"], "entry", o["entry"]["id"], [round(x, 1) for x in o["entry"].get("outside", [])], flush=True)
        except Exception as e: bad += 1; print("FAIL", r, repr(e), traceback.format_exc().splitlines()[-3:], flush=True)
    print("part", i, "problems", bad)
