"""Damage tests: break a copy of a good asset and make sure the registry notices.  python test_production.py WORK WORLDS"""
import json, shutil, sys, tempfile
from pathlib import Path
import production as P
W, L = Path(sys.argv[1]), sys.argv[2]; SRC = [("enriched", "prototype-village/village-01-farm-stand"), ("objects", "sky-sea/skysea-lamp")]; bad = 0
def run(name, breakit, want):
    global bad
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for k, s in SRC: shutil.copytree(W / k / s, t / k / s)
        breakit(t); R = {r["id"]: r for r in P.rows(t, L)}; ok = want(R); bad += not ok; print("ok  " if ok else "FAIL", name, flush=True)
v = "enriched/prototype-village/village-01-farm-stand"; V = "village-01-farm-stand"
def js(t, f): p = t / v / f"{V}.json"; r = json.loads(p.read_text()); f(r); p.write_text(json.dumps(r))
if __name__ == "__main__":
    run("a whole asset reaches C6 and not C7", lambda t: None, lambda R: R[V]["reached"] == "C6")
    run("painted objects fail C4 only on maps", lambda t: None, lambda R: R["skysea-lamp"]["stages"]["C4"] == "fail" and R["skysea-lamp"]["reached"] == "C2")
    run("one changed byte in a master", lambda t: (t / v / f"{V}.blend").write_bytes((t / v / f"{V}.blend").read_bytes()[:-1] + b"x"), lambda R: R[V]["reached"] == "C0")
    run("a cut-off model", lambda t: (t / v / f"{V}.glb").write_bytes((t / v / f"{V}.glb").read_bytes()[:5000]), lambda R: R[V]["reached"] == "C0")
    run("a missing collision mesh", lambda t: js(t, lambda r: r["files"].pop("collision")), lambda R: R[V]["reached"] == "C4")
    run("a room nobody can reach", lambda t: js(t, lambda r: r["nav"]["rooms_missed"].append("Store")), lambda R: R[V]["reached"] == "C2")
    run("no furniture", lambda t: js(t, lambda r: r.update(furniture=0)), lambda R: R[V]["reached"] == "C3")
    run("geometry changed", lambda t: js(t, lambda r: r.update(geometry_identical=False)), lambda R: R[V]["reached"] == "C1")
    print("failed:", bad); sys.exit(bool(bad))
