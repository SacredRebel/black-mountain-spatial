"""L61 production geometry: production-l61.json for all 47 types = the L60 file plus corrections found by the audit.

L59 and L60 files are read and never changed. Room ids, areas, doors and plans are unchanged. What changes:
  C1 envelope_faces   the L59 / L60 export kept only faces of kind roof and porch. The model's gable ends, fascias,
                      sloped and vertical roof glazing, oculi and porch posts are exported here.
  C2 wall_closures    vertical closure from each wall head up to the roof underside where a gap is left.
  C3 openings         a window that overlaps a door on the same wall is split around the door (0.15 m jamb each side);
                      a piece under 0.6 m is dropped. A duplicate door in one opening is merged into the wider one.
                      Loft windows drawn above the eave wall become roof windows in the slope, same id.
                      A door taller than its wall and roof allow is lowered to fit.
  C4 roofs            Sacred Geometry: both courts open to the sky, eaves added. Crystal Light: the upper gallery is
                      roofed at the upper level and the low roof no longer passes through it. Mountain Panorama: the plinth roof
                      no longer runs into the upper bar.
  C5 furniture        five pieces moved where they blocked or pinched the way to a bath.
  C6 stairs           six stairs whose foot or head faced away from the doors are turned inside the same room; four doors
                      slide along their own walls. Two narrower Forest stairs stay as an open decision.
Every change is listed in corrections[] with the old and new value, and the original record is kept.
"""
from __future__ import annotations
import copy, csv, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MP = HERE.parent
for d in ("l58", "l59", "l60"): sys.path.insert(0, str(MP / d))
sys.path.insert(0, str(HERE))
import build_all_l60 as B60, engine_l60 as L60, drawing_engine as E, estates_l60 as ES, geometry_audit_l61 as A  # noqa: E402

JAMB = 0.15; MIN_LIGHT = 0.6
MOVE = {"crystal-light-residence": [("CL-GS1:wardrobe", [-2.49, -10.9, -1.89, -9.1], "the bed and wardrobe left 0.57 m; the guest bath door could not be reached at 0.85 m"), ("CL-SPA:rest-lounger", [-4.2, 10.35, -2.2, 11.05], "stood 0.60 m in front of the bath door")],
        "forest-sanctuary": [("FS-PRI:armchair:5", [-11.5, 2.45, -10.7, 3.25], "stood in front of the moved bedroom door")],
        "chalet": [("CH-LND:armchair:3", [3.5, 1.08, 4.3, 1.88], "stood in front of the moved landing door")],
        "lemuria-signature-estate": [("LS-GS3:armchair", [20.95, 14.45, 21.7, 15.2], "pinched the way past the bed to the bath to 0.86 m")]}
R3 = lambda P: [[round(v, 4) for v in q] for q in P]


def models():
    for e, m in ES.models():
        L60.apply_solar_overhang(m); yield m, MP / "l60" / "drawings" / "estates" / B60.slug(e["id"]) / "house" / "production-l60.json", None
    for t in B60.existing_types(): yield t["model"], MP / "l60" / "production" / B60.slug(t["package"]) / B60.slug(t["model"]["id"]) / "production-l60.json", t["alt"]


# ------------------------------------------------------------------ roofs
def tier(rects, cuts, z, fascia_from, item):
    """Flat roof tier = union of rects minus cuts, as rectangles plus one fascia face per boundary edge."""
    xs = sorted({v for r in rects + cuts for v in (r[0], r[2])}); ys = sorted({v for r in rects + cuts for v in (r[1], r[3])}); IN = lambda R, x, y: any(a < x < c and b < y < d for a, b, c, d in R)
    cell = {(i, j) for i in range(len(xs) - 1) for j in range(len(ys) - 1) if IN(rects, (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) and not IN(cuts, (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)}
    F, seen = [], set()
    for (i, j) in sorted(cell, key=lambda c: (c[1], c[0])):
        if (i, j) in seen: continue
        i1 = i
        while (i1 + 1, j) in cell and (i1 + 1, j) not in seen: i1 += 1
        j1 = j
        while all((k, j1 + 1) in cell and (k, j1 + 1) not in seen for k in range(i, i1 + 1)): j1 += 1
        seen |= {(a, b) for a in range(i, i1 + 1) for b in range(j, j1 + 1)}
        F.append({"kind": "roof", "item": item, "planted": False, "pts3": [[xs[i], ys[j], z], [xs[i1 + 1], ys[j], z], [xs[i1 + 1], ys[j1 + 1], z], [xs[i], ys[j1 + 1], z]]})
    if fascia_from is not None:
        for (i, j) in cell:
            for (di, dj, a, b) in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                if (i + di, j + dj) not in cell: p, q = (xs[a[0]], ys[a[1]]), (xs[b[0]], ys[b[1]]); F.append({"kind": "wall", "item": item, "role": "fascia", "pts3": [[*p, fascia_from], [*q, fascia_from], [*q, z], [*p, z]]})
    return F


def corrected_roof(m, log):
    F = [dict(f, pts3=R3(f["pts3"])) for f in E.roof_faces(m)]; mid = m["id"]
    if mid.endswith("sacred-geometry-estate"):
        o = m.get("overhang_m") or E.OVERHANG; H = 14.55; nw, se = (-H, 8.8235, -7.0, H), (4.85, -H, H, -4.85); room = (4.85, -7.0, 7.0, -4.85)      # room = cloister corner inside the court rectangle
        F = [f for f in F if f.get("item") not in ("R-T1", "R-T2", "R-T2b") and not (f["kind"] == "wall" and max(q[2] for q in f["pts3"]) < 5.5)]
        full = [(-H - o, -H - o, H + o, H + o)]; cutnw = [(-H - o, nw[1] + o, nw[2] - o, H + o)]; cutse = [(room[2] + o, -H - o, H + o, se[3] - o), (se[0] + o, -H - o, H + o, room[1] - o)]
        F += tier(full, cutnw + cutse, 3.6, 3.2, "R-T1") + tier([(-7.0, -H, 7.0, H), (-H, -7.0, H, 7.0)], [(room[2], -H, H, se[3]), (se[0], -H, H, room[1])], 5.4, 3.6, "R-T2")
        log.append({"rule": "C4", "element": "R-T1, R-T2, R-T2b", "was": "square tiers over the whole footprint: both courts roofed, no eaves", "now": f"tiers follow the rooms; courts open to the sky; {o:.2f} m eaves on tier 1"})
    if mid.endswith("mountain-panorama"):
        o = m.get("overhang_m") or E.OVERHANG; F = [f for f in F if f.get("item") != "R-PLINTH"] + [dict(f, planted=True) if f["kind"] == "roof" else f for f in tier([(3.6828, -19.7722 - o, 4.9828 + o, 13.5999 + o)], [], 3.7, 3.4, "R-PLINTH")]
        log.append({"rule": "C4", "element": "R-PLINTH", "was": "the planted plinth roof ran 0.60 m into the upper bar", "now": "stops at the upper bar's wall; eave kept on the three open sides"})
    if mid.endswith("crystal-light-residence"):
        o = m.get("overhang_m") or E.OVERHANG; F = [f for f in F if f.get("item") not in ("R-W", "R-N")]
        F += tier([(-10.8333 - o, -5.6539, -4.5 + o, 1.4006)], [], 3.9, 3.2, "R-W") + tier([(-10.8333 - o, 3.3461, 10.8333 + o, 11.2615 + o), (-10.8333 - o, 1.4006 - o, 4.5, 3.3461)], [], 7.4, 7.0, "R-N")
        log.append({"rule": "C4", "element": "R-W, R-N", "was": "the low west roof (+3.9) passed through the upper gallery (FFL +3.5) and 9.0 m2 of the gallery had no roof", "now": "low roof stops at y = 1.40; the upper roof (+7.4) covers the whole gallery"})
    return F


def roof_z(F, x, y):
    """Lowest roof underside over (x, y), or None."""
    z = []
    for f in F:
        if f["kind"] not in ("roof", "glass"): continue
        n, _ = A.newell(f["pts3"])
        if abs(n[2]) < .02 or not L60._inside((x, y), f["pts3"] and [q[:2] for q in f["pts3"]]): continue
        c = f["pts3"][0]; z.append(c[2] - (n[0] * (x - c[0]) + n[1] * (y - c[1])) / n[2])
    return min(z) if z else None


# ------------------------------------------------------------------ openings
def host(p, o):
    best = None
    for i, w in enumerate(p["walls"]):
        L = math.dist(w["a"], w["b"])
        if w["level"] != o["level"] or L < .05: continue
        ux, uy = (w["b"][0] - w["a"][0]) / L, (w["b"][1] - w["a"][1]) / L; dx, dy = o["at_xy"][0] - w["a"][0], o["at_xy"][1] - w["a"][1]; t = dx * ux + dy * uy
        if abs(dx * uy - dy * ux) < .05 and -.05 <= t <= L + .05 and (best is None or min(t, L - t) > best[3]): best = (i, t, (ux, uy), min(t, L - t))
    return best


def fix_openings(p, F, log):
    O = copy.deepcopy(p["openings"]); old = []; H = {o["id"]: host(p, o) for o in O if "at_xy" in o}
    doors = [o for o in O if o["type"] == "door"]; drop = set()
    for i, a in enumerate(doors):
        for b in doors[i + 1:]:
            if H[a["id"]] and H[b["id"]] and a["level"] == b["level"] and H[a["id"]][0] == H[b["id"]][0] and abs(H[a["id"]][1] - H[b["id"]][1]) < (a["width_m"] + b["width_m"]) / 2 - .02 and set(a["between"]) == set(b["between"]):
                s, k = sorted((a, b), key=lambda d: d["width_m"]); drop.add(s["id"]); old.append(s); log.append({"rule": "C3", "element": s["id"], "was": f"{s['width_m']} m door inside the {k['width_m']} m door {k['id']}", "now": f"merged into {k['id']}"})
    O = [o for o in O if o["id"] not in drop]; doors = [o for o in O if o["type"] == "door"]; out = []
    for o in O:
        if o["type"] == "skylight" or "at_xy" not in o or not H[o["id"]]: out.append(o); continue
        i, t, u, _ = H[o["id"]]; w = p["walls"][i]
        if o["z1_m"] > w["z1_m"] + .02:                                       # taller than its wall
            lim = roof_limit(F, w, u, t, o, o["width_m"])
            if o["z1_m"] > lim + .02 and abs(o["normal"][0] * u[0] + o["normal"][1] * u[1]) < .1:              # try sliding along the same wall, then narrowing (windows only)
                L = math.dist(w["a"], w["b"]); fit = None
                for W in ([o["width_m"]] if o["type"] == "door" else [o["width_m"] * k for k in (1, .8, .65, .5)]):
                    cand = sorted((abs(c - t), c) for c in [W / 2 + .1 + .05 * k for k in range(int(max(0, L - W - .2) / .05) + 1)])
                    fit = next(((c, W) for _, c in cand if roof_limit(F, w, u, c, o, W) >= o["z1_m"]), None)
                    if fit: break
                if fit:
                    old.append(copy.deepcopy(o)); c, W = fit; o = dict(o, at_xy=[round(w["a"][0] + u[0] * c, 4), round(w["a"][1] + u[1] * c, 4)], width_m=round(W, 3)); log.append({"rule": "C3", "element": o["id"], "was": f"{o['type']} head {o['z1_m']:.2f} m cut by the roof slope", "now": f"moved {abs(c - t):.2f} m along its wall toward the ridge, {W:.2f} m wide"}); H[o["id"]] = host(p, o); out.append(o); continue
            if o["z1_m"] > lim + .02:
                old.append(copy.deepcopy(o))
                if o["type"] == "window":
                    n = o["normal"]; W = min(o["width_m"], 1.4); run = 1.1
                    a, b = (o["at_xy"][0] - n[0] * .15, o["at_xy"][1] - n[1] * .15), (o["at_xy"][0] - n[0] * (.15 + run), o["at_xy"][1] - n[1] * (.15 + run)); za, zb = roof_z(F, *a), roof_z(F, *b)
                    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); ln = math.hypot(run, zb - za)
                    out.append({"id": o["id"], "type": "roof-window", "level": o["level"], "c_xy": [round(c[0], 4), round(c[1], 4)], "slope_dir": [-n[0], -n[1]], "width_m": round(W, 3), "slope_length_m": round(ln, 3), "z0_m": round(za, 3), "z1_m": round(zb, 3), "source_id": o.get("source_id"),
                                "note": "in the roof slope; opening sash; laminated inner pane; egress size to be confirmed for bedrooms"})
                    log.append({"rule": "C3", "element": o["id"], "was": f"window {o['z0_m']:.2f}-{o['z1_m']:.2f} m in a wall that ends at {w['z1_m']:.2f} m", "now": f"roof window {W:.2f} x {ln:.2f} m, sill {za:.2f} m, head {zb:.2f} m"}); continue
                o = dict(o, z1_m=round(math.floor(lim * 20) / 20, 3)); log.append({"rule": "C3", "element": o["id"], "was": f"door head {old[-1]['z1_m']:.2f} m above the eave wall and roof", "now": f"door head {o['z1_m']:.2f} m; a taller vehicle door belongs in a gable end"})
        if o["type"] == "window":
            seg = [(t - o["width_m"] / 2, t + o["width_m"] / 2)]; hit = []
            for d in doors:
                h = H.get(d["id"])
                if not h or h[0] != i or d["level"] != o["level"] or min(d["z1_m"], o["z1_m"]) <= max(d["z0_m"], o["z0_m"]): continue
                a, b = h[1] - d["width_m"] / 2 - JAMB, h[1] + d["width_m"] / 2 + JAMB
                if any(x < b - .01 and y > a + .01 for x, y in seg): hit.append(d["id"]); seg = [q for x, y in seg for q in ((x, min(y, a)), (max(x, b), y)) if q[1] - q[0] > 1e-6]
            if hit:
                keep = [q for q in seg if q[1] - q[0] >= MIN_LIGHT]; old.append(copy.deepcopy(o)); parts = []; L = math.dist(w["a"], w["b"])
                if sum(y - x for x, y in keep) < .6 * o["width_m"]:                       # little left beside the door: use free wall of the same room
                    busy = sorted([(H[d["id"]][1] - d["width_m"] / 2 - JAMB, H[d["id"]][1] + d["width_m"] / 2 + JAMB) for d in O if d["id"] != o["id"] and d["type"] in ("door", "window") and d["level"] == o["level"] and H.get(d["id"]) and H[d["id"]][0] == i]); gaps, x = [], .2
                    for a, b in busy + [(L - .2, L)]:
                        if a - x >= MIN_LIGHT: gaps.append((x, a))
                        x = max(x, b)
                    if gaps:
                        g = max(gaps, key=lambda g: g[1] - g[0]); W = min(o["width_m"], g[1] - g[0])
                        if W > sum(y - x for x, y in keep) + .05: c = min(max(t, g[0] + W / 2), g[1] - W / 2); keep = [(c - W / 2, c + W / 2)]; H[o["id"]] = (i, c, u, 0)
                for k, (x, y) in enumerate(keep):
                    c = (x + y) / 2; q = dict(o, id=o["id"] if len(keep) == 1 else o["id"] + "ab"[k] if k < 2 else f"{o['id']}{k}", at_xy=[round(w["a"][0] + u[0] * c, 4), round(w["a"][1] + u[1] * c, 4)], width_m=round(y - x, 3)); parts.append(q)
                out += parts; log.append({"rule": "C3", "element": o["id"], "was": f"{o['width_m']:.2f} m window overlapping door {', '.join(hit)}", "now": " + ".join(f"{q['id']} {q['width_m']:.2f} m" for q in parts) or "removed: the wall has no free 0.6 m; daylight of the room to be rechecked"}); continue
        out.append(o)
    return out, old


def roof_limit(F, w, u, t, o, W):
    """Highest opening head that stays 0.12 m under the roof over the opening's full width."""
    n = o["normal"]; z = [roof_z(F, w["a"][0] + u[0] * (t + W * s) - n[0] * .05, w["a"][1] + u[1] * (t + W * s) - n[1] * .05) for s in (-.5, -.25, 0, .25, .5)]
    return min((v for v in z if v is not None), default=w["z1_m"] + .12) - .12


# ------------------------------------------------------------------ closures
def closures(p, F, extra):
    """Vertical faces from wall heads to the roof underside. One polygon per wall, following the roof."""
    out = []; top = {}
    for f in p["floors"]:
        for r in f["rooms"]: top[r["id"]] = (f["level"], r["kind"], r["poly_m"])
    inf = [f["pts3"] for f in extra if f["kind"] in ("wall", "glass") and abs(A.newell(f["pts3"])[0][2]) < .02]; mids = ["exterior", "interior"]
    for i, w in enumerate(p["walls"]):
        L = math.dist(w["a"], w["b"])
        if w["type"] not in mids or L < .3: continue
        if any(l > w["level"] and k != "void" and all(L60._inside((w["a"][0] + (w["b"][0] - w["a"][0]) * t + ox, w["a"][1] + (w["b"][1] - w["a"][1]) * t + oy), P) for t in (.25, .75)) for l, k, P in top.values() for ox, oy in ((.05, .05), (-.05, -.05))): continue
        nx, ny = (w["b"][1] - w["a"][1]) / L, -(w["b"][0] - w["a"][0]) / L; N = max(2, int(L / .25)); prof = []
        for k in range(N + 1):
            t = min(max(k / N, .002), .998); q = (w["a"][0] + (w["b"][0] - w["a"][0]) * t, w["a"][1] + (w["b"][1] - w["a"][1]) * t); z = [v for v in (roof_z(F, q[0] + nx * s, q[1] + ny * s) for s in (.06, -.06)) if v is not None]; prof.append((k / N, min(z) if z else None))
        if any(z is None for _, z in prof) or max(z for _, z in prof) - w["z1_m"] < .06: continue
        mid = (w["a"][0] + w["b"][0]) / 2, (w["a"][1] + w["b"][1]) / 2; zm = max(z for _, z in prof)
        if any(min(v[2] for v in P) <= w["z1_m"] + .1 and max(v[2] for v in P) >= zm - .35 and all(A._d((w["a"][0] + (w["b"][0] - w["a"][0]) * t, w["a"][1] + (w["b"][1] - w["a"][1]) * t), min(P, key=lambda v: (v[0], v[1])), max(P, key=lambda v: (v[0], v[1]))) < .72 for t in (.1, .5, .9)) for P in inf): continue
        s = [prof[0]]                                                                  # keep only slope changes
        for a, b, c in zip(prof, prof[1:], prof[2:]):
            if abs((b[1] - a[1]) - (c[1] - b[1])) > .004: s.append(b)
        s.append(prof[-1]); P = lambda t, z: [round(w["a"][0] + (w["b"][0] - w["a"][0]) * t, 4), round(w["a"][1] + (w["b"][1] - w["a"][1]) * t, 4), round(z, 4)]
        out.append({"id": f"WC-{i:03d}", "wall": i, "type": w["type"], "rooms": w["rooms"], "thickness_m": w["thickness_m"], "material": w["material"] if zm - w["z1_m"] > .45 else "roof edge build-up and fascia", "max_height_m": round(zm - w["z1_m"], 3),
                    "pts3": [P(0, w["z1_m"]), P(1, w["z1_m"])] + [P(t, max(z, w["z1_m"])) for t, z in reversed(s)]})
    return out


def half_turn(room, z0, ftf, old, edge, toward, axis="x", going=None, pad=None):
    """Half-turn stair (foot and head at x = edge, landing `toward` +1 / -1 in x) inside a stair room rectangle."""
    if axis == "y":                                               # same construction with x and y swapped
        t = half_turn([[b, a] for a, b in room], z0, ftf, old, edge, toward, "x", going, pad); sw = lambda P: [[b, a] for a, b in P]
        for f in t["flights"]: f["from"], f["to"], f["outline"] = f["from"][::-1], f["to"][::-1], sw(f["outline"])
        for l in t["landings"]: l["outline"] = sw(l["outline"])
        return t
    if going: old = dict(old, going_m=going, blondel_m=round(2 * old["riser_m"] + going, 3))
    y0, y1 = min(q[1] for q in room) + pad[0], max(q[1] for q in room) - pad[1]; n = old["risers"]; rh = ftf / n; go = old["going_m"]; n1, n2 = n // 2, n - n // 2; ww = round(min(1.1, (y1 - y0 - .08) / 2), 3); r1, r2 = (n1 - 1) * go, (n2 - 1) * go; R = max(r1, r2); X = lambda u: round(edge + toward * u, 3); zm = round(z0 + n1 * rh, 3)
    box = lambda a, b, c, d: [[X(a), round(c, 3)], [X(b), round(c, 3)], [X(b), round(d, 3)], [X(a), round(d, 3)]]
    end = max(q[0] for q in room) - pad[2] if toward > 0 else min(q[0] for q in room) + pad[2]; ld = min(ww, abs(end - X(R)))
    if ld < .9: raise ValueError(f"{old['room']}: landing {ld:.2f} m")
    f = [{"id": f"{old['room']}:F1", "from": [X(R - r1), round(y0 + ww / 2, 3)], "to": [X(R), round(y0 + ww / 2, 3)], "width_m": ww, "risers": n1, "riser_m": round(rh, 4), "going_m": go, "z0_m": round(z0, 3), "z1_m": zm, "outline": box(R - r1, R, y0, y0 + ww)},
         {"id": f"{old['room']}:F2", "from": [X(R), round(y1 - ww / 2, 3)], "to": [X(R - r2), round(y1 - ww / 2, 3)], "width_m": ww, "risers": n2, "riser_m": round(rh, 4), "going_m": go, "z0_m": zm, "z1_m": round(z0 + ftf, 3), "outline": box(R - r2, R, y1 - ww, y1)}]
    return dict(old, form="half-turn", flights=f, landings=[{"id": f"{old['room']}:L-mid", "z_m": zm, "outline": box(R, R + ld, y0, y1)}])


# room: (x or y of foot and head, direction of the mid landing, axis, going or None, {door: new position along its wall})
STAIRS = {"mountain-panorama": {"MP-STAIR": (-2.4, 1, "x", None, {})}, "forest-sanctuary": {"FS-STAIR": (-13.9, -1, "x", None, {"D08": -13.2, "D01": -12.9, "D02": -14.4})},
          "support": {"SS-ST": (-2.2, -1, "y", None, {})}, "hall": {"PH-ST": (-2.2, -1, "y", None, {})}, "chalet": {"CH-ST": (3.1, 1, "x", None, {"D06": 2.4})}, "crystal-light-residence": {"CL-STAIR": (7.05, 1, "x", .28, {})}}


def fix_stairs(m, q, log):
    for rid, (edge, tw, ax, go, move) in STAIRS.get(m["id"].split("/")[-1], {}).items():
        k = next((i for i, s in enumerate(q["stairs"]) if s["room"] == rid), None)
        if k is None: continue                                    # e.g. the retreat hall shares the name "hall"
        def half(ax_, v):                                         # half the thickness of the thickest wall on that side of the room, either storey
            return max([w["thickness_m"] / 2 for w in q["walls"] if any(x.startswith(rid) for x in w["rooms"]) and abs(w["a"][ax_] - v) < .01 and abs(w["b"][ax_] - v) < .01] or [.06])
        form = q["stairs"][k]["form"]; room = next(r["poly_m"] for f in q["floors"] for r in f["rooms"] if r["id"] == rid); a, c = (0, 1) if ax == "x" else (1, 0); q["stairs"][k] = half_turn(room, 0.0, m["floor_to_floor"], q["stairs"][k], edge, tw, ax, go, (half(c, min(v[c] for v in room)), half(c, max(v[c] for v in room)), half(a, (max if tw > 0 else min)(v[a] for v in room))))
        for d, x in move.items():
            o = next(o for o in q["openings"] if o["id"] == d); log.append({"rule": "C6", "element": d, "was": f"x = {o['at_xy'][0]:.2f} m", "now": f"x = {x:.2f} m on the same wall, clear of the new flights"}); o["at_xy"] = [x, o["at_xy"][1]]
        log.append({"rule": "C6", "element": rid, "was": "straight flight arriving at the far end from the upper door" if form == "straight" else "half-turn stair whose foot and head face away from the doors, so its landing blocks the way", "now": f"half-turn stair, {q['stairs'][k]['risers']} risers, going {q['stairs'][k]['going_m']} m, foot and head on the door side"})


def correct(m, p):
    keep = E.OVERHANG
    if m.get("overhang_m"): E.OVERHANG = m["overhang_m"]
    try:
        log = []; F = corrected_roof(m, log); posts = [dict(f, pts3=R3(f["pts3"])) for f in E.faces(m) if f["kind"] == "post"]
    finally: E.OVERHANG = keep
    q = copy.deepcopy(p); porch = [f for f in p["roof_faces"] if f["kind"] == "porch"]
    q["roof_faces"] = [{k: v for k, v in f.items() if v is not None} for f in F if f["kind"] == "roof"] + porch
    ex = []
    for k, f in enumerate([f for f in F if f["kind"] not in ("roof", "post")] + posts):
        n, ar = A.newell(f["pts3"]); role = f.get("role") or ("post" if f["kind"] == "post" else ("oculus" if len(f["pts3"]) > 8 else "roof-glazing" if abs(n[2]) > .02 else "vertical-glazing") if f["kind"] == "glass" else "gable-or-high-wall")
        ex.append({"id": f"EF-{k + 1:03d}", "kind": f["kind"], "role": role, "item": f.get("item"), "pts3": f["pts3"], "area_m2": round(ar, 2), "material": {"glass": "insulated safety glass", "post": "timber or steel post"}.get(f["kind"], q["materials"]["roof"] if role == "fascia" else q["materials"]["exterior_wall"])})
    q["envelope_faces"] = ex; q["openings"], old = fix_openings(q, F, log); q["wall_closures"] = closures(q, F, ex)
    if ex: log.append({"rule": "C1", "element": "envelope_faces", "was": "absent from the L59 / L60 export", "now": ", ".join(f"{n} {r}" for r, n in sorted({r: sum(e['role'] == r for e in ex) for r in {e['role'] for e in ex}}.items()))})
    if q["wall_closures"]: log.append({"rule": "C2", "element": "wall_closures", "was": "wall heads stop short of the roof", "now": f"{len(q['wall_closures'])} closures, tallest {max(c['max_height_m'] for c in q['wall_closures']):.2f} m"})
    fix_stairs(m, q, log)
    for iid, bb, why in MOVE.get(m["id"].split("/")[-1], []):
        it = next(i for i in q["furniture_items"] if i["id"] == iid or (iid.count(":") == 1 and (i["room"], i["kind"]) == tuple(iid.split(":")))); log.append({"rule": "C5", "element": it["id"], "was": f"at {it['bbox_m']}", "now": f"at {bb}: {why}"}); it["bbox_m"] = bb
    P = {o["id"]: o for o in q["openings"]}
    for t in q["transitions"]:
        o = P.get(t["door"])
        if o and o["at_xy"] != t["sequence"][2]["at_m"][:2]:
            d = [o["at_xy"][i] - t["sequence"][2]["at_m"][i] for i in (0, 1)]
            for st in t["sequence"]: st["at_m"] = [round(st["at_m"][0] + d[0], 3), round(st["at_m"][1] + d[1], 3), st["at_m"][2]]
    for e in q["navigation"]["edges"]:
        if e.get("door") in P: e["at_m"][:2] = P[e["door"]]["at_xy"]
    ids = {o["id"] for o in q["openings"]}
    q["entrances"] = [e for e in q["entrances"] if e["door"] in ids]; q["navigation"]["edges"] = [e for e in q["navigation"]["edges"] if "door" not in e or e["door"] in ids]
    for e in q["navigation"]["edges"]:
        o = next((o for o in q["openings"] if o["id"] == e.get("door")), None)
        if o: e["clear_height_m"] = round(o["z1_m"] - o["z0_m"], 3)
    q.update({"extension": "l61", "revision": "L61", "corrections": log, "superseded_openings": old, "source_production": "production-l60.json (unchanged)"}); return q


def merged(q):
    """View for the audit: envelope faces and closures count as built geometry."""
    v = copy.deepcopy(q); v["roof_faces"] = q["roof_faces"] + [{"kind": e["kind"], "item": e["item"], "pts3": e["pts3"]} for e in q["envelope_faces"] if e["kind"] != "post"] + [{"kind": "wall", "pts3": c["pts3"]} for c in q["wall_closures"]]
    H = {c["wall"]: max(z[2] for z in c["pts3"]) for c in q["wall_closures"]}
    for i, w in enumerate(q["walls"]):
        for e in q["envelope_faces"]:
            P = e["pts3"]
            if e["role"] == "gable-or-high-wall" and all(A._d(t, min(P, key=lambda k: (k[0], k[1])), max(P, key=lambda k: (k[0], k[1]))) < .1 for t in (w["a"], w["b"])): H[i] = max(H.get(i, 0), max(z[2] for z in P))
    v["_closed"] = H; v["openings"] = [o for o in q["openings"] if o["type"] != "roof-window"]; return v


def path_for(src): return HERE / "production" / src.parent.parent.name / ("" if src.parent.name == "house" else src.parent.name) / "production-l61.json"


def main():
    rows, take = [], []
    for m, src, alt in models():
        p = json.loads(src.read_text()); assert p["identity"]["model_id"] == m["id"], (p["identity"], m["id"]); q = correct(m, p); out = path_for(src); out.parent.mkdir(parents=True, exist_ok=True)
        F, t = A.audit(merged(q)); q["audit_l61"] = {"errors": sum(f["severity"] == "error" for f in F), "review": [f for f in F if f["severity"] == "review"], "error_list": [f for f in F if f["severity"] == "error"]}
        out.write_text(json.dumps(q, separators=(",", ":"))); tid = m["id"] + ("@" + alt if alt else "")
        rows.append({"type": tid, "type_id": q["identity"]["type_id"], "instances": q["identity"]["instances"], "alternative": alt, "production": str(out.relative_to(HERE)), "source": str(src.relative_to(MP)), "corrections": q["corrections"], "errors_after": q["audit_l61"]["errors"], "review_after": len(q["audit_l61"]["review"])})
        t["gable_and_closure_m2"] = round(sum(A.newell(c["pts3"])[1] for c in q["wall_closures"] if c["type"] == "exterior") + sum(e["area_m2"] for e in q["envelope_faces"] if e["role"] == "gable-or-high-wall"), 1); take.append({"type": tid, "instances": len(q["identity"]["instances"]), **t})
        for f in F: 
            if f["severity"] == "error": print("  ERR", tid, f["code"], f["element"], f["message"])
    before = A.main(write=True); d = {"schema": "bm-arch-production-index/1", "revision": "L61", "types": len(rows), "instances": sum(len(r["instances"]) for r in rows), "errors_before": before["errors"], "errors_after": sum(r["errors_after"] for r in rows), "review_after": sum(r["review_after"] for r in rows), "corrections": sum(len(r["corrections"]) for r in rows), "rows": rows}
    (HERE / "production-index-l61.json").write_text(json.dumps(d, indent=1))
    with open(HERE / "takeoff-l61.csv", "w", newline="") as f: w = csv.DictWriter(f, take[0].keys()); w.writeheader(); w.writerows(take)
    print({k: v for k, v in d.items() if k != "rows"}); return d


if __name__ == "__main__": sys.exit(1 if main()["errors_after"] else 0)
