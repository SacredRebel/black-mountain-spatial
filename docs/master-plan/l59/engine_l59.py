"""L59 drawing-engine extension. Wraps the L58 engine (unchanged) and adds, per building type:

* skylight schedule + A-201 roof plan with skylights (daylight-depth rule, Fibonacci sizes, z on the roof plane);
* entrance schedule + A-602 entrance detail (canopy, vesica-segment transom, step-free threshold);
* A-601 wall section and solar overhang detail (1:20) with summer / winter noon rays at 34.45 deg N;
* geometry-to-component record (which Lemuria principle sets which dimension of this building);
* an enriched DXF (skylights, canopies, details) and a machine-readable production record for Codex
  (`production-l59.json`: floors, wall solids, openings with z, room ids, materials by face).

Nothing here changes the L58 plans, sections or V46 ids. Frames as L58: building local, m, Z up, front -Y.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58")); sys.path.insert(0, str(HERE))
import drawing_engine as E  # noqa: E402
G = E.G
REV = "L59"
# L58 regulatory correction carried into the L59 specs: CBC Ch. 7A is replaced by Title 24 Part 7 (California WUI Code).
E.MATERIAL_SPEC = [(rx, {k: (v.replace("CBC Ch. 7A / CRC R337 compliant", "Title 24 Part 7 (WUI Code) compliant").replace("per Ch. 7A", "per Title 24 Part 7")
                         if isinstance(v, str) else v) for k, v in spec.items()}) for rx, spec in E.MATERIAL_SPEC]
SKY_SIZES = [(1.2, 1.2), (1.2, 1.8), (1.8, 1.8)]    # Fibonacci-module skylight openings (m)
NO_SKY = __import__("re").compile(r"stall|stage|sound|hay|battery|switchgear|inverter|cold|mix|edit|control|projection|dark", __import__("re").I)
DAYLIGHT_DEPTH = 2.5                                  # daylit depth = 2.5 x window head height (BRE / CIBSE rule of thumb)


# ------------------------------------------------------------------ helpers
def _pip(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c


def roof_z(F, xy):
    """Height of the highest roof face above plan point xy (plane through the face), or None."""
    best = None
    for f in F:
        if f["kind"] != "roof": continue
        p3 = f["pts3"]
        if not _pip(xy, [p[:2] for p in p3]): continue
        n = E._normal(p3)
        if abs(n[2]) < 1e-6: continue
        a = p3[0]; z = a[2] - (n[0] * (xy[0] - a[0]) + n[1] * (xy[1] - a[1])) / n[2]
        best = z if best is None else max(best, z)
    return best


def top_level(m): return m["levels"] - 1


# ------------------------------------------------------------------ skylights
def skylights(m, F):
    """Rooms on the top level whose far edge lies beyond the daylit depth of their windows, or with no window,
    get skylights on a 4.8 m (Fibonacci) grid. Stairs get one 1.2 m vent skylight (stack ventilation)."""
    if m["roof"]["type"] == "composite" or m.get("glazing") in ("none", "full"): return []   # oculi / acoustic box / glasshouse
    out = []; lv = top_level(m)
    for r in E.level_rooms(m, lv):
        if r["kind"] in ("void", "lift", "cold", "service") or NO_SKY.search(r["name"]): continue
        x0, y0, x1, y1 = E.bbox(r["poly"]); A = E.area(r["poly"])
        wins = [w for w in m["windows"] if w["room"] == r["id"]]
        if r["kind"] == "stair":
            c = [(x0 + x1) / 2, (y0 + y1) / 2]; z = roof_z(F, c)
            if z: out.append({"room": r["id"], "size_m": [1.2, 1.2], "c": c, "z_m": round(z, 3), "reason": "stair stack-ventilation vent", "operable": True})
            continue
        if A < 12: continue
        if wins:
            reach = max(DAYLIGHT_DEPTH * (w["head_m"]) for w in wins)
            far = 0.0
            for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
                far = max(far, min(abs((px - w["at"][0]) * w["normal"][0] + (py - w["at"][1]) * w["normal"][1]) for w in wins))
            if far <= reach: continue
            why = f"far edge {far:.1f} m from glazing > daylit depth {reach:.1f} m"
        else:
            why = "no window in this room"
        size = SKY_SIZES[0] if A < 40 else SKY_SIZES[1] if A < 150 else SKY_SIZES[2]
        nx, ny = max(1, round((x1 - x0) / 4.8)), max(1, round((y1 - y0) / 4.8))
        nx, ny = min(nx, 4), min(ny, 3)
        for i in range(nx):
            for j in range(ny):
                c = [x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny]
                z = roof_z(F, c)
                if z is None: continue
                out.append({"room": r["id"], "size_m": list(size), "c": [round(c[0], 3), round(c[1], 3)], "z_m": round(z, 3), "reason": why, "operable": False})
    for k, s in enumerate(out): s["id"] = f"SK{k + 1:02d}"
    return out


# ------------------------------------------------------------------ entrances
def entrances(m):
    out = []
    for d in m["doors"]:
        if not d["between"][1].startswith("ext:") or d["level"] != 0: continue
        span = d["width_m"]; r = span          # segmental vesica: arc of radius = span (the vesica's own radius) over the span
        rise = r - math.sqrt(r * r - (span / 2) ** 2)
        head_room = (m["floor_to_floor"] if m["levels"] > 1 else m["eave"]) - 0.45
        transom = d["height_m"] + rise <= head_room
        main = d["class"] in ("public", "double") or "main" in d.get("note", "")
        canopy = {"width_m": round(span + 2 * 0.6, 2), "depth_m": 1.8 if main else 1.2, "soffit_z_m": round(min(head_room, d["height_m"] + (rise if transom else 0) + 0.3), 2)}
        out.append({"door": d["id"], "room": d["between"][0], "main": main, "clear_width_m": span, "clear_height_m": d["height_m"],
                    "transom": {"type": "segmental arc, radius = span (vesica generating radius)", "rise_m": round(rise, 3), "fits": transom},
                    "canopy": canopy, "threshold": "step-free, max 13 mm bevelled (CBC 11B-404.2.5); 1.5 x 1.5 m level landing, <= 2 % slope",
                    "material": "heavy-timber posts and zinc canopy (WUI ignition-resistant); limestone threshold and landing"})
    return out


def entrance_sheet(m, ents):
    e = next((x for x in ents if x["main"]), ents[0] if ents else None)
    if not e: return None
    d = next(x for x in m["doors"] if x["id"] == e["door"]); sh = E.Sheet(f"Entrance detail · door {d['id']}", "A-602", m)
    w, h = d["width_m"], d["height_m"]; cw, cd, cz = e["canopy"]["width_m"], e["canopy"]["depth_m"], e["canopy"]["soffit_z_m"]
    top = max(cz + 0.6, h + e["transom"]["rise_m"] + 0.6)
    sh.fit(-cw / 2 - 1.5, -0.8, cw / 2 + 1.5 + cd + 4, top + 0.6)
    # elevation (left part)
    sh.poly([(-cw / 2 - 1.0, 0), (cw / 2 + 1.0, 0), (cw / 2 + 1.0, top), (-cw / 2 - 1.0, top)], fill=E.FACE_FILL["wall"], stroke="#333", sw=0.2)
    sh.poly([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], fill=E.FACE_FILL["door"], stroke="#222", sw=0.3)
    if e["transom"]["fits"]:
        r = w; cy = h + e["transom"]["rise_m"] - r
        a0 = math.degrees(math.asin((w / 2) / r)); pts = [(r * math.sin(math.radians(a)), cy + r * math.cos(math.radians(a))) for a in [-a0 + 2 * a0 * k / 24 for k in range(25)]]
        sh.poly(pts + [(w / 2, h), (-w / 2, h)], fill=E.FACE_FILL["glass"], stroke="#222", sw=0.25)
        sh.arc((0, cy), r, 90 - 2 * a0, 90 + 2 * a0, stroke="#c08a1e", sw=0.12, dash="0.8,0.6")
        sh.circle((0, cy), 0.04, fill="#c08a1e", stroke="#c08a1e")
    sh.poly([(-cw / 2, cz), (cw / 2, cz), (cw / 2, cz + 0.18), (-cw / 2, cz + 0.18)], fill="#8f8476", stroke="#222", sw=0.25)
    for x in (-cw / 2 + 0.1, cw / 2 - 0.3): sh.poly([(x, 0), (x + 0.2, 0), (x + 0.2, cz), (x, cz)], fill=E.FACE_FILL["post"], stroke="#222", sw=0.2)
    sh.line((-cw / 2 - 1.4, 0), (cw / 2 + 1.4, 0), sw=0.5)
    k = sh.scale / 100
    sh.dim((-w / 2, 0), (w / 2, 0), -0.5 * k); sh.dim((-cw / 2, cz + 0.18), (cw / 2, cz + 0.18), 0.5 * k)
    sh.dim((w / 2, 0), (w / 2, h), 0.6 * k, horizontal=False); sh.dim((cw / 2, 0), (cw / 2, cz), 1.6 * k, horizontal=False)
    # section through canopy (right part): wall line at X0
    X0 = cw / 2 + 2.5
    sh.poly([(X0, 0), (X0 + E.EXT_WALL, 0), (X0 + E.EXT_WALL, top), (X0, top)], fill="#bbb", stroke="#111", sw=0.3)
    sh.poly([(X0 - cd, cz), (X0, cz), (X0, cz + 0.18), (X0 - cd, cz + 0.18)], fill="#8f8476", stroke="#111", sw=0.3)
    sh.poly([(X0 - cd + 0.1, 0), (X0 - cd + 0.3, 0), (X0 - cd + 0.3, cz), (X0 - cd + 0.1, cz)], fill=E.FACE_FILL["post"], stroke="#222", sw=0.2)
    sh.poly([(X0 - 1.5, -0.05), (X0, -0.05), (X0, 0), (X0 - 1.5, 0)], fill="#d9d2c6", stroke="#222", sw=0.2)
    sh.dim((X0 - cd, cz + 0.18), (X0, cz + 0.18), 0.5 * k); sh.dim((X0 - 1.5, 0), (X0, 0), -0.5 * k, label="1.50 landing")
    sh.text((X0 - cd / 2, top + 0.2), "SECTION THROUGH CANOPY", size=1.8, weight="bold"); sh.text((0, top + 0.2), "ELEVATION", size=1.8, weight="bold")
    return sh, [f"Clear opening {w:.2f} x {h:.2f} m; canopy {cw:.2f} x {cd:.2f} m at soffit +{cz:.2f} (door width + 2 x 0.6 m module).",
                f"Transom: vesica segment (segmental arc whose radius equals the span, i.e. the vesica's generating radius; centre gold), rise {e['transom']['rise_m']:.2f} m" + ("" if e["transom"]["fits"] else " - omitted: no head room under the floor above") + ".",
                "Threshold step-free (<= 13 mm bevelled); 1.5 m level landing at <= 2 %; heavy-timber posts, zinc canopy (WUI).",
                "Proportion only: no performance or wellbeing effect is claimed for the vesica."]


# ------------------------------------------------------------------ wall section + overhang
def overhang_check(m):
    wins = [w for w in m["windows"] if w["level"] == top_level(m)] or m["windows"]
    if not wins: return None
    w = max(wins, key=lambda w: w["head_m"] - w["sill_m"]); z0 = w["level"] * m["floor_to_floor"]
    gap = max(0.05, m["eave"] - (z0 + w["head_m"]))
    need = G.south_overhang(w["head_m"] - w["sill_m"], gap_above_head_m=gap)
    return {"window": w["id"], "sill_m": w["sill_m"], "head_m": w["head_m"], "eave_m": m["eave"], "gap_head_to_eave_m": round(gap, 3),
            "required_overhang_m": need["overhang_depth_m"], "provided_overhang_m": E.OVERHANG, "winter_noon_sunlit_fraction": need["winter_noon_sunlit_fraction"],
            "ok": E.OVERHANG >= need["overhang_depth_m"] - 0.005,
            "rule": "equator-facing facade: overhang shades the full window at summer-solstice noon (78.99 deg) and admits winter-solstice noon sun (32.11 deg)"}


def wall_section_sheet(m, oc):
    if not oc: return None
    sh = E.Sheet("Wall section and solar overhang detail (equator-facing facade)", "A-601", m)
    z0 = (top_level(m) if any(w["level"] == top_level(m) for w in m["windows"]) else 0) * m["floor_to_floor"]
    sill, head, eave, ov, t = z0 + oc["sill_m"], z0 + oc["head_m"], m["eave"], E.OVERHANG, E.EXT_WALL
    sh.fit(-3.2, z0 - 0.8, 1.6, eave + 0.9)
    sh.poly([(-2.8, z0 - E.SLAB), (0, z0 - E.SLAB), (0, z0), (-2.8, z0)], fill="#bdb3a3", stroke="#111", sw=0.3)
    sh.poly([(0, z0 - E.SLAB), (t, z0 - E.SLAB), (t, sill), (0, sill)], fill="#e8dcc4", stroke="#111", sw=0.35)
    sh.poly([(0, head), (t, head), (t, eave), (0, eave)], fill="#e8dcc4", stroke="#111", sw=0.35)
    sh.poly([(t * 0.35, sill), (t * 0.65, sill), (t * 0.65, head), (t * 0.35, head)], fill=E.FACE_FILL["glass"], stroke="#222", sw=0.25)
    pitch = 0.25
    sh.poly([(t + ov, eave - pitch * ov), (-2.8, eave + pitch * 2.8), (-2.8, eave + pitch * 2.8 + 0.3), (t + ov, eave - pitch * ov + 0.3)], fill="#8f8476", stroke="#111", sw=0.3)
    tip = (t + ov, eave - pitch * ov)
    for ang, col, lab in ((78.99, "#b5452a", "summer noon 79.0°"), (32.11, "#c08a1e", "winter noon 32.1°")):
        L = 4.0; dx, dz = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        sh.line((tip[0] + dx * L, tip[1] + dz * L), (tip[0] - dx * (tip[1] - sill) / dz, sill), stroke=col, sw=0.25, dash="1.2,0.6")
        sh.text((tip[0] + dx * 1.6 + 0.15, tip[1] + dz * 1.6), lab, size=1.7, anchor="start", fill=col)
    k = sh.scale / 100
    sh.dim((t, eave), (t + ov, eave), 0.5 * k, label=f"{ov:.2f}")
    sh.dim((t, z0), (t, sill), 0.9 * k, horizontal=False); sh.dim((t, sill), (t, head), 0.9 * k, horizontal=False); sh.dim((t, head), (t, eave), 0.9 * k, horizontal=False)
    for z, s in ((z0, f"FFL +{z0:.2f}"), (eave, f"eave +{eave:.2f}")): sh.text((-2.9, z + 0.06), s, size=1.6, anchor="end")
    sh.text((-1.4, z0 + 0.4), "floor zone (slab on grade at L0)", size=1.5); sh.text((t / 2, (head + eave) / 2), "", size=1)
    return sh, [f"Window {oc['window']}: sill +{oc['sill_m']:.2f}, head +{oc['head_m']:.2f}; overhang needed {oc['required_overhang_m']:.2f} m, provided {ov:.2f} m: {'OK' if oc['ok'] else 'DEEPEN'}.",
                f"Winter-solstice noon sun reaches {oc['winter_noon_sunlit_fraction'] * 100:.0f} % of the glass. Applies to the facade that faces the equator once placed.",
                f"Wall {t:.2f} m (earth / timber with insulation, concept); slab {E.SLAB:.2f} m; roof drawn at 14° indicative pitch.",
                "Geometry for solar control only; energy performance is for the energy consultant."]


# ------------------------------------------------------------------ geometry -> component
def geometry_components(m, sk, ents, oc):
    rooms = [r for r in m["rooms"] if r["kind"] != "void"]
    rect = all(len(r["poly"]) == 4 for r in rooms)
    dims = [d for r in rooms if len(r["poly"]) == 4 for d in (E.bbox(r["poly"])[2] - E.bbox(r["poly"])[0], E.bbox(r["poly"])[3] - E.bbox(r["poly"])[1])]
    on = [d for d in dims if G.on_module(d)]
    x0, y0, x1, y1 = E.level_outline_bbox(m, 0); env = G.nearest_ratio(x1 - x0, y1 - y0)
    comps = [
        {"principle": "Fibonacci module (0.6 m x 1,2,3,5,8,13,21)", "component": "room dimensions, structural grid, skylight sizes",
         "value": {"room_dims_on_module_pct": round(100 * len(on) / max(1, len(dims)), 1), "skylights": sorted({tuple(s["size_m"]) for s in sk})},
         "status": "applied to skylights and canopies; V46 room dimensions carried unchanged (module conformance reported, not imposed)"},
        {"principle": "harmonic / golden proportion", "component": "building envelope", "value": env, "status": "descriptive"},
        {"principle": "vesica piscis", "component": "entrance transoms and archways", "value": [{"door": e["door"], "rise_m": e["transom"]["rise_m"], "fits": e["transom"]["fits"]} for e in ents],
         "status": "segmental vesica (arc radius = span) on every ground-floor exterior door that has head room"},
        {"principle": "solar orientation (34.45 deg N)", "component": "eave overhang over equator-facing glazing", "value": oc, "status": "checked per type"},
        {"principle": "mandala (Fibonacci radii 3.0/4.8/7.8/12.6 m, 8 spokes)", "component": "arrival court paving and planting (L-101)", "value": [3.0, 4.8, 7.8, 12.6], "status": "package landscape"},
    ]
    if m.get("geometry"): comps.append({"principle": "polygonal archetype (hexagon / octagon / seed of life)", "component": "plan, roof and seating", "value": {k: v for k, v in m["geometry"].items() if not isinstance(v, (list, dict))}, "status": "L58 prototype"})
    return {"rectilinear": rect, "components": comps}


# ------------------------------------------------------------------ production record for Codex
def production(m, F, sk, ents):
    ftf = m["floor_to_floor"]
    floors = [{"level": lv, "ffl_z_m": round(lv * ftf, 3), "slab_thickness_m": E.SLAB, "ceiling_z_m": round((m["eave"] if lv == top_level(m) else (lv + 1) * ftf) - E.SLAB, 3),
               "rooms": [{"id": r["id"], "kind": r["kind"], "poly_m": r["poly"], "area_m2": round(E.area(r["poly"]), 3), "is_floor": r["kind"] != "void"} for r in E.level_rooms(m, lv)]}
              for lv in range(m["levels"])]
    walls = []
    for lv in range(m["levels"]):
        zt = m["eave"] if lv == top_level(m) else (lv + 1) * ftf
        for w in E.walls(m, lv):
            walls.append({"level": lv, "a": w["a"], "b": w["b"], "z0_m": round(lv * ftf, 3), "z1_m": round(lv * ftf + 1.07, 3) if w["guard"] else round(zt, 3),
                          "thickness_m": E.EXT_WALL if w["ext"] else (0.05 if w["guard"] else E.INT_WALL), "type": "exterior" if w["ext"] else ("guard" if w["guard"] else "interior"),
                          "rooms": w["rooms"], "material": (m["materials"][0] if w["ext"] and m["materials"] else "clay plaster on timber stud")})
    openings = ([{"id": d["id"], "type": "door", "level": d["level"], "at_xy": d["at"], "normal": d["normal"], "width_m": d["width_m"], "z0_m": round(d["level"] * ftf, 3),
                  "z1_m": round(d["level"] * ftf + d["height_m"], 3), "leaf": d["leaf"], "between": d["between"], "source_id": d.get("source_id")} for d in m["doors"]] +
                [{"id": w["id"], "type": "window", "level": w["level"], "at_xy": w["at"], "normal": w["normal"], "width_m": w["width_m"],
                  "z0_m": round(w["level"] * ftf + w["sill_m"], 3), "z1_m": round(w["level"] * ftf + w["head_m"], 3), "room": w["room"]} for w in m["windows"]] +
                [{"id": s["id"], "type": "skylight", "level": top_level(m), "c_xy": s["c"], "size_m": s["size_m"], "z_m": s["z_m"], "room": s["room"], "operable": s["operable"]} for s in sk])
    roof = [{"kind": f["kind"], "pts3": [[round(c, 4) for c in p] for p in f["pts3"]]} for f in F if f["kind"] in ("roof", "porch")]
    mats = {"exterior_wall": next((x for x in m["materials"] if not any(k in x for k in ("zinc", "metal", "steel", "glass"))), "clay plaster"),
            "roof": next((x for x in m["materials"] if any(k in x for k in ("zinc", "metal", "copper", "steel"))), "zinc standing seam"),
            "interior_wall": "clay plaster on timber stud", "floor": "limecrete / oak, radiant", "spec": E.material_specs(m)}
    return {"schema": "bm-arch-production/1", "revision": REV, "id": m["id"], "frame": "building local, m, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y)",
            "floors": floors, "walls": walls, "openings": openings, "roof_faces": roof, "materials": mats, "entrances": ents, "stacked_doors": E.stacked_doors(m)}


# ------------------------------------------------------------------ build
def build(m, outdir, src, furnish=None):
    E.REV = REV
    outdir.mkdir(parents=True, exist_ok=True)
    errs, _ = E.validate(m)
    furn, frep = (furnish or E.furnish)(m)
    F = E.faces(m); sk = skylights(m, F); ents = entrances(m); oc = overhang_check(m)
    sheets = [E.plan_sheet(m, lv, furn) for lv in range(m["levels"])]
    rs = E.roof_sheet(m, F); sheets.append(rs)
    if sk:
        sh = E.Sheet("Roof plan with skylights", "A-201", m); pts = [p[:2] for f in F if f["kind"] in ("roof", "porch") for p in f["pts3"]]
        x0, y0, x1, y1 = E.bbox(pts); sh.fit(x0 - 4, y0 - 5, x1 + 4, y1 + 3)
        for f in sorted([f for f in F if f["kind"] in ("roof", "porch")], key=lambda f: max(p[2] for p in f["pts3"])):
            sh.poly([p[:2] for p in f["pts3"]], fill="#e9e4da", stroke="#555", sw=0.15)
        for s in sk:
            a, b = s["size_m"]; c = s["c"]; sh.poly([(c[0] - a / 2, c[1] - b / 2), (c[0] + a / 2, c[1] - b / 2), (c[0] + a / 2, c[1] + b / 2), (c[0] - a / 2, c[1] + b / 2)], fill=E.FACE_FILL["glass"], stroke="#1e4f55", sw=0.3)
            sh.text((c[0], c[1] - b / 2 - 0.5 * sh.scale / 100), s["id"], size=1.5, fill="#1e4f55")
        sheets.append((sh, [f"{len(sk)} skylights: rooms beyond {DAYLIGHT_DEPTH} x window-head daylit depth, or with no window; stairs get an operable vent.",
                            "Sizes on the Fibonacci module (1.2 x 1.2 / 1.2 x 1.8 / 1.8 x 1.8 m); z on the roof plane in the skylight schedule.",
                            "WUI: tempered, ember-resistant flashing; operable units with ember screens."]))
    for v in ("front", "back", "left", "right"): sheets.append(E.elevation_sheet(m, v, F))
    for ax in ("x", "y"):
        s = E.section_sheet(m, ax, F)
        if s[0]: sheets.append(s)
    for lv in range(m["levels"]): sheets.append(E.plan_sheet(m, lv, furn, overlay=True))
    for s in (wall_section_sheet(m, oc), entrance_sheet(m, ents)):
        if s: sheets.append(s)
    files = []
    for sh, notes in sheets:
        fn = outdir / f"{sh.number}.svg"; fn.write_text(sh.svg(notes, src)); files.append(fn.name)
    dx = E.dxf_building(m, furn, F)
    extra = E.DXF()
    ox = m["levels"] * (max(m["W"], 10) + 12)
    for s in sk:
        a, b = s["size_m"]; c = s["c"]; extra.poly([(c[0] - a / 2 + ox, c[1] - b / 2), (c[0] + a / 2 + ox, c[1] - b / 2), (c[0] + a / 2 + ox, c[1] + b / 2), (c[0] - a / 2 + ox, c[1] + b / 2)], "A-ROOF-SKYL")
        extra.text((c[0] + ox, c[1]), s["id"], 0.2, "A-ROOF-SKYL")
    for e in ents:
        d = next(x for x in m["doors"] if x["id"] == e["door"]); px, py = d["at"]; nx, ny = d["normal"]; tx, ty = -ny, nx; hw, dd = e["canopy"]["width_m"] / 2, e["canopy"]["depth_m"]
        extra.poly([(px - tx * hw, py - ty * hw), (px + tx * hw, py + ty * hw), (px + tx * hw + nx * dd, py + ty * hw + ny * dd), (px - tx * hw + nx * dd, py - ty * hw + ny * dd)], "A-CANOPY")
    ent = "\n".join(extra.e)
    if ent:
        dx = dx.replace("0\nENDSEC\n0\nEOF", ent + "\n0\nENDSEC\n0\nEOF")
        for l in sorted(extra.layers): dx = dx.replace("0\nENDTAB", f"0\nLAYER\n2\n{l}\n70\n0\n62\n4\n6\nCONTINUOUS\n0\nENDTAB", 1)
    (outdir / "model.dxf").write_text(dx)
    rooms, doors, wins, lvs = E.schedules(m)
    rec = {"schema": "bm-arch-drawings/1+l59", "revision": REV, "id": m["id"], "package": m["package"], "name": m["name"], "use": m["use"], "source": src,
           "frame": "building local, m, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y)",
           "envelope": {"W_m": m["W"], "D_m": m["D"], "levels": m["levels"], "floor_to_floor_m": m["floor_to_floor"], "eave_m": m["eave"], "top_m": m["ridge"], "roof": m["roof"]},
           "areas": {"by_level": lvs, "total_rooms_m2": round(sum(l["rooms_m2"] for l in lvs), 2), "roof_plan_m2": round(E.roof_plan_area(F), 2)},
           "room_schedule": rooms, "door_schedule": doors, "window_schedule": wins, "skylight_schedule": sk, "entrance_schedule": ents, "overhang_check": oc,
           "furniture": {k: [{"kind": i["kind"], **({"bbox_m": [round(v, 3) for v in i["bb"]]} if "bb" in i else {"c": i.get("c"), "r": i.get("r")} if "c" in i else {"poly": i.get("poly")})} for i in v] for k, v in furn.items() if v},
           "furniture_check": frep, "structure": E.structure(m), "services": E.services(m, F), "materials": E.material_specs(m),
           "geometry_components": geometry_components(m, sk, ents, oc), "stacked_doors": E.stacked_doors(m),
           "validation": {"errors": errs, "ok": not errs}, "sheets": files, "model_dxf": "model.dxf", "production": "production-l59.json"}
    (outdir / "drawings.json").write_text(json.dumps(rec, indent=1))
    (outdir / "production-l59.json").write_text(json.dumps(production(m, F, sk, ents), indent=1))
    for name, rows in (("rooms", rooms), ("doors", doors), ("windows", wins), ("skylights", sk)):
        if rows:
            keys = list(rows[0].keys())
            (outdir / f"schedule-{name}.csv").write_text(",".join(keys) + "\n" + "".join(",".join('"' + json.dumps(r.get(k)).strip('"').replace('"', "'") + '"' for k in keys) + "\n" for r in rows))
    return rec
