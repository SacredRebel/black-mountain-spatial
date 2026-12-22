"""Corrected plans and DXF drawn straight from production-l61.json: drawings/<package>/<building>/A-11x.svg + corrected.dxf.
They supersede the L60 plan only where a correction is marked (red). Everything drawn comes from the JSON Codex builds."""
from __future__ import annotations
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MP = HERE.parent
for d in (MP / "l58", MP.parents[1] / "models" / "lemuria-language"): sys.path.insert(0, str(d))
sys.path.insert(0, str(HERE)); import drawing_engine as E, landscape_l61 as L  # noqa: E402
from interaction_l61 import item_poly  # noqa: E402
RED = "#c8322b"


def draw(p, lv):
    top = max(f["level"] for f in p["floors"]); f = next(f for f in p["floors"] if f["level"] == lv); m = {"name": (p["identity"].get("founder_name") or p["id"].split("/", 1)[1]) + (f" ({p['identity']['alternative']})" if p["identity"]["alternative"] else ""), "id": p["identity"]["type_id"] + " · " + p["id"]}
    sh = E.Sheet(f"Corrected plan, level {lv} (FFL {f['ffl_z_m']:+.2f} m), from production-l61.json", f"A-11{lv}", m); q = [v for r in f["rooms"] for v in r["poly_m"]] + [v[:2] for r in p["roof_faces"] for v in r["pts3"]]; a, b, c, d = L.bb(q); sh.fit(a - 1, b - 1, c + 1, d + 1, area=(10, 10, 300, 245)); fix = {x["element"] for x in p["corrections"]}
    col = {"wet": "#dbe8ea", "circulation": "#f2ede2", "service": "#e6e1d6", "stair": "#eee4d2"}
    for r in f["rooms"]:
        if r["kind"] == "void": sh.poly(r["poly_m"], fill="#fff", stroke="#999", sw=.1, dash="1,1"); continue
        sh.poly(r["poly_m"], fill=col.get(r["kind"], "#f8f1e2"), stroke="none")
    for it in p["furniture_items"]:
        if it["level"] == lv and item_poly(it): sh.poly(item_poly(it), fill="#fff", stroke=RED if it["id"] in fix else "#9a917f", sw=.35 if it["id"] in fix else .12)
    for s in p["stairs"]:
        new = s["room"] in fix
        for fl in s["flights"]:
            sh.poly(fl["outline"], fill="none", stroke=RED if new else "#555", sw=.3 if new else .15); (x0, y0), (x1, y1) = fl["from"], fl["to"]; D = math.dist(fl["from"], fl["to"]); ux, uy = (x1 - x0) / D, (y1 - y0) / D; h = fl["width_m"] / 2
            for k in range(1, fl["risers"]): t = D * k / max(1, fl["risers"] - 1) if fl["risers"] > 1 else 0; sh.line((x0 + ux * t - uy * h, y0 + uy * t + ux * h), (x0 + ux * t + uy * h, y0 + uy * t - ux * h), stroke="#777", sw=.08)
            sh.line(fl["from"], fl["to"], stroke="#333", sw=.2)
        for la in s["landings"]: sh.poly(la["outline"], fill="none", stroke=RED if new else "#777", sw=.2)
    for w in p["walls"]:
        if w["level"] == lv and math.dist(w["a"], w["b"]) > .02: sh.line(w["a"], w["b"], stroke="#2d2a26" if w["type"] != "guard" else "#888", sw=max(.2, sh.L(w["thickness_m"])))
    for o in p["openings"]:
        if o["level"] != lv: continue
        c_ = RED if o["id"].rstrip("ab") in fix or o["id"] in fix else "#2f7f93"
        if o["type"] == "roof-window": x, y = o["c_xy"]; h = o["width_m"] / 2; sh.poly(L.rect(x - h, y - .5, x + h, y + .5), fill="#cfe6ec", stroke=c_, sw=.3); continue
        if "at_xy" not in o: continue
        n = o["normal"]; t = (-n[1], n[0]); h = o["width_m"] / 2; x, y = o["at_xy"]; A, B = (x - t[0] * h, y - t[1] * h), (x + t[0] * h, y + t[1] * h)
        sh.line(A, B, stroke="#fff", sw=max(.4, sh.L(.38))); sh.line(A, B, stroke=c_ if o["type"] == "window" else (RED if c_ == RED else "#b98a4a"), sw=.5 if o["type"] == "window" else .28)
        if o["type"] == "door" and o.get("leaf") == "hinged": P = (A[0] - n[0] * o["width_m"], A[1] - n[1] * o["width_m"]); sh.line(A, P, stroke="#b98a4a", sw=.18)
    for r in p["roof_faces"]:
        if lv == top: sh.poly([v[:2] for v in r["pts3"]], stroke="#8a8173", sw=.12, dash="1.4,0.8")
    for e in p["envelope_faces"]:
        if e["role"] in ("roof-glazing", "oculus") and lv == top: sh.poly([v[:2] for v in e["pts3"]], fill="#bfe0e8", op=.35, stroke="#2f7f93", sw=.12)
    small = sh.scale > 260
    for r in f["rooms"]:
        if r["kind"] != "void" and L.parea(r["poly_m"]) > (12 if small else 3): rr = next(x for x in p["rooms"] if x["id"] == r["id"]); c = L.centroid(r["poly_m"]); sh.text(c, rr["name"][:26], 1.7, weight="bold"); X, Y = sh.P(*c); sh.text((X, Y + 2.4), f"{rr['area_m2']:.1f} m²", 1.5, model=False)
    y = 16; T = lambda s, z=1.75, w="normal", c="#222": sh.text((306, y), s, z, anchor="start", model=False, weight=w, fill=c); T("L61 CORRECTIONS (red on plan)", 2.4, "bold", RED); y += 4.5
    import textwrap
    for x in p["corrections"]:
        for i, ln in enumerate(textwrap.wrap(f"{x['rule']} {x['element']}: {x['was']} -> {x['now']}", 92)):
            if y < 246: T(ln if i == 0 else "    " + ln, 1.55); y += 2.6
        y += .8
    if y >= 246: y = 249; T("Full list: production-l61.json, corrections[]", 1.6)
    return sh.svg(["Drawn from production-l61.json: the same walls, openings, stairs and roofs a 3D build reads. Room areas unchanged from L60.", "Red: changed in L61. Dashed: roof edges. Blue: glazing.", "Supersedes the L60 plan only where red. Elevations and sections of L60 stay valid except at corrected roofs and openings.", ""], "sheets_l61.py")


def dxf(p):
    d = E.DXF()
    for f in p["floors"]:
        for r in f["rooms"]: d.poly(r["poly_m"], f"A-ROOM-L{f['level']}"); d.text(L.centroid(r["poly_m"]), r["id"], .2, f"A-ANNO-L{f['level']}")
    for w in p["walls"]:
        if math.dist(w["a"], w["b"]) > .02: d.poly(L.band([w["a"], w["b"]], w["thickness_m"]), f"A-WALL-L{w['level']}")
    for o in p["openings"]:
        if "at_xy" in o: n = o["normal"]; h = o["width_m"] / 2; d.line((o["at_xy"][0] + n[1] * h, o["at_xy"][1] - n[0] * h), (o["at_xy"][0] - n[1] * h, o["at_xy"][1] + n[0] * h), f"A-{'DOOR' if o['type'] == 'door' else 'GLAZ'}-L{o['level']}")
    for s in p["stairs"]:
        for x in s["flights"] + s["landings"]: d.poly(x["outline"], "A-STAIR")
    for it in p["furniture_items"]:
        if item_poly(it): d.poly(item_poly(it), f"I-FURN-L{it['level']}")
    for r in p["roof_faces"]: d.poly([v[:2] for v in r["pts3"]], "A-ROOF")
    return d.dumps()


def main():
    E.REV = "L61"; n = 0
    for r in json.loads((HERE / "production-index-l61.json").read_text())["rows"]:
        f = HERE / r["production"]; p = json.loads(f.read_text()); o = HERE / "drawings" / "buildings" / f.parent.relative_to(HERE / "production"); o.mkdir(parents=True, exist_ok=True); (o / "corrected.dxf").write_text(dxf(p))
        for fl in p["floors"]: (o / f"A-11{fl['level']}.svg").write_text(draw(p, fl["level"])); n += 1
    return n


if __name__ == "__main__": print(main(), "sheets")
